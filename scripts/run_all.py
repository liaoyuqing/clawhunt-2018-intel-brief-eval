# -*- coding: utf-8 -*-
"""一键复跑全部检查，写原始日志到 logs/，并生成 docs/checks/ac-states.log。

ac-states.log 每行固定格式：AC编号 | 状态项 | 期望值 | 实测值 | 证据文件
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOGS = os.path.join(ROOT, "logs")
CHECKS = os.path.join(ROOT, "docs", "checks")

PY = sys.executable


def run(args, logname):
    os.makedirs(LOGS, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run([PY] + args, cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    text = (proc.stdout or "") + (proc.stderr or "")
    path = os.path.join(LOGS, logname)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return proc.returncode, text, "logs/" + logname


def make_negative_brief(kind):
    """基于 echo 简报，故意改动 1 个数字或 1 个日期，生成负向简报。

    kind: 'number' 或 'date'。返回 (case_id, source_id, 原值)。
    """
    sys.path.insert(0, HERE)
    import consistency_check as cc
    brief_path = os.path.join(ROOT, "reports", "brief-echo.jsonl")
    rows = cc.load_jsonl(brief_path)
    changed = None
    for r in rows:
        items = r["items"]
        if not items:
            continue
        it = items[0]
        if kind == "number":
            m = cc.QTY_RE.search(it["summary"])
            if m:
                it["summary"] = it["summary"][:m.start(1)] + "135791" + it["summary"][m.end(1):]
                changed = (r["case_id"], it["source_id"], m.group(0))
                break
        else:
            m = cc.DATE_ISO.search(it["summary"])
            if m:
                it["summary"] = it["summary"][:m.start()] + "1999-01-01" + it["summary"][m.end():]
                changed = (r["case_id"], it["source_id"], m.group(0))
                break
    neg = os.path.join(ROOT, "reports", "brief-negative-%s.jsonl" % kind)
    with open(neg, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return changed


def main():
    os.makedirs(CHECKS, exist_ok=True)
    rows = []
    fails = []

    # AC1 分布
    rc, out, log = run(["scripts/stats.py"], "distribution.log")
    m = re.search(r"DISTRIBUTION_OK cases=(\d+) policy=(\d+) news=(\d+) financing=(\d+)", out)
    if m:
        total, p, n, fin = m.groups()
        rows.append(("AC1", "用例总数", "40", total, "docs/checks/distribution.md"))
        rows.append(("AC1", "政策文件条数", "16", p, "docs/checks/distribution.md"))
        rows.append(("AC1", "行业新闻条数", "16", n, "docs/checks/distribution.md"))
        rows.append(("AC1", "融资动态条数", "8", fin, "docs/checks/distribution.md"))
    else:
        fails.append("AC1")

    # AC2 eval-lint
    rc, out, log = run(["scripts/eval_lint.py"], "eval-lint.log")
    passed_cnt = out.count("[PASS]")
    rows.append(("AC2", "eval-lint 结果", "LINT_OK", "LINT_OK" if "LINT_OK" in out else "FAIL", log))
    rows.append(("AC2", "eval-lint 通过项", "10", str(passed_cnt), log))

    # AC2 eval-pii-scan
    rc, out, log = run(["scripts/pii_scan.py"], "pii-scan.log")
    hm = re.search(r"hits=(\d+)", out)
    rows.append(("AC2", "eval-pii-scan 结果", "PII_SCAN_PASS", "PII_SCAN_PASS" if "PII_SCAN_PASS" in out else "FAIL", log))
    rows.append(("AC2", "PII 命中数", "0", hm.group(1) if hm else "?", log))

    # 一致性自检
    rc, out, log = run(["scripts/consistency_check.py", "--cases", "data/cases.jsonl", "--selfcheck"],
                       "consistency-selfcheck.log")
    em = re.search(r"errors=(\d+)", out)
    rows.append(("AC3", "参考简报自检错误数", "0", em.group(1) if em else "?", log))

    # AC3 单元测试（含反向测试）
    rc, out, log = run(["tests/test_consistency.py"], "unit-tests.log")
    rm = re.search(r"Ran (\d+) tests", out)
    rows.append(("AC3", "单元测试通过", "OK", "OK" if re.search(r"\nOK\b", out) else "FAIL", log))
    rows.append(("AC3", "单元测试数量", ">=5", rm.group(1) if rm else "?", log))

    # AC3 负向演示：改动 1 个数字后脚本必须报错
    changed_num = make_negative_brief("number")
    rc, out, log = run(["scripts/consistency_check.py", "--cases", "data/cases.jsonl",
                        "--brief", "reports/brief-negative-number.jsonl"], "consistency-negative-number.log")
    nem = re.search(r"errors=(\d+)", out)
    nerr = int(nem.group(1)) if nem else 0
    rows.append(("AC3", "改动1个数字后报错数", ">0", str(nerr), log))
    if changed_num:
        rows.append(("AC3", "数字改动被识别条目", "指出用例/来源", "%s/%s 原值%s" % changed_num, log))

    # AC3 负向演示：改动 1 个日期后脚本也必须报错
    changed_date = make_negative_brief("date")
    rc, out, log = run(["scripts/consistency_check.py", "--cases", "data/cases.jsonl",
                        "--brief", "reports/brief-negative-date.jsonl"], "consistency-negative-date.log")
    dem = re.search(r"errors=(\d+)", out)
    derr = int(dem.group(1)) if dem else 0
    rows.append(("AC3", "改动1个日期后报错数", ">0", str(derr), log))
    if changed_date:
        rows.append(("AC3", "日期改动被识别条目", "指出用例/来源", "%s/%s 原值%s" % changed_date, log))

    # AC4 echo mock 跑通 eval-run
    rc, out, log = run(["scripts/eval_run.py", "--model", "echo"], "eval-run-echo.log")
    m = re.search(r"EVAL_RUN model=echo cases=(\d+) items=(\d+) passed=(\d+) errors=(\d+) forbidden=(\d+)", out)
    if m:
        cases, items, passed, errs, forb = m.groups()
        rows.append(("AC4", "eval-run 退出码", "0", str(rc), log))
        rows.append(("AC4", "跑通用例数", "40", cases, log))
        rows.append(("AC4", "生成报告", "reports/report-echo.md",
                     "存在" if os.path.exists(os.path.join(ROOT, "reports", "report-echo.md")) else "缺失", log))
        rows.append(("AC4", "echo 一致性错误", "0", errs, log))
    else:
        fails.append("AC4")

    # 写 ac-states.log
    lines = ["AC编号 | 状态项 | 期望值 | 实测值 | 证据文件"]
    for r in rows:
        lines.append(" | ".join(str(x) for x in r))
    with open(os.path.join(CHECKS, "ac-states.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("AC_STATES_WRITTEN rows=%d" % len(rows))
    for line in lines:
        print(line)
    if fails:
        print("FAILS:", ",".join(fails))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())