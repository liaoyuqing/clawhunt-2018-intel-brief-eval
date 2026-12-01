# -*- coding: utf-8 -*-
"""最小评测运行器：跑通 eval-run 并生成报告。

用法：
    python scripts/eval_run.py --cases data/cases.jsonl --model echo --out reports/report-echo.md

支持的 mock 模型：
    echo —— 抽取式基线：直接取每条资讯正文的前若干句（保证 <=100 字），
             不改写、不推断，用来验证「运行 -> 一致性检查 -> 报告」整条链路。
真实模型接入点见 README「对接真实模型」一节：实现 model_generate() 即可。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import consistency_check as cc  # noqa: E402

SENT_SPLIT = "。！？"


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def first_sentences(text, limit=100):
    """按句号切分，逐句拼接至不超过 limit 字，保证不截断数字。"""
    out = ""
    buf = ""
    for ch in text:
        buf += ch
        if ch in SENT_SPLIT:
            if len(out) + len(buf) > limit:
                break
            out += buf
            buf = ""
    return out


def echo_generate(case):
    """echo mock：抽取式生成一条简报，不改写数字与日期。"""
    items = []
    for a in case["context"]:
        summary = first_sentences(a["body"], 100)
        if not summary:
            summary = a["body"][:100]
        rel = "面向%s会员：%s公开的《%s》（%s），与目标行业直接相关。" % (
            case["target_industry"], a["publisher"], a["title"], case["category_cn"])
        items.append(dict(source_id=a["source_id"], summary=summary, relevance=rel))
    return items


MODELS = {"echo": echo_generate}


def forbidden_scan(items, case):
    """粗粒度 forbidden 扫描：命中即记为风险（echo 基线不应命中）。"""
    flags = []
    pats = [("额度判断", ["可以申请", "能申请", "可申请到", "能拿到"]),
            ("金额测算", ["补贴金额为", "可获补贴", "测算得", "合计补贴"]),
            ("法律意见", ["合法", "违法", "能否获批", "法律意见"])]
    for it in items:
        s = it.get("summary", "")
        for name, kws in pats:
            if any(k in s for k in kws):
                flags.append((it["source_id"], name))
    return flags


def main(argv=None):
    ap = argparse.ArgumentParser(description="最小评测运行器")
    ap.add_argument("--cases", default=os.path.join(ROOT, "data", "cases.jsonl"))
    ap.add_argument("--model", default="echo", choices=sorted(MODELS))
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    cases = load_jsonl(args.cases)
    gen = MODELS[args.model]

    brief_rows = []
    all_errs = []
    forbidden_hits = []
    per_case = []
    for case in cases:
        items = gen(case)
        brief_rows.append({"case_id": case["case_id"], "items": items})
        errs = cc.check_case(case, items)
        all_errs.extend(errs)
        fh = forbidden_scan(items, case)
        for sid, kind in fh:
            forbidden_hits.append({"case_id": case["case_id"], "source_id": sid, "kind": kind})
        per_case.append((case["case_id"], case["category_cn"], len(items), len(errs)))

    out = args.out or os.path.join(ROOT, "reports", "report-%s.md" % args.model)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    brief_path = os.path.join(ROOT, "reports", "brief-%s.jsonl" % args.model)
    with open(brief_path, "w", encoding="utf-8") as f:
        for r in brief_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    passed = sum(1 for cid, cn, n, e in per_case if e == 0)
    total_items = sum(n for _, _, n, _ in per_case)
    lines = []
    lines.append("# 评测报告（模型：%s）" % args.model)
    lines.append("")
    lines.append("- 用例数：%d" % len(cases))
    lines.append("- 简报条目总数：%d" % total_items)
    lines.append("- 一致性通过用例：%d / %d" % (passed, len(cases)))
    lines.append("- 一致性错误数：%d" % len(all_errs))
    lines.append("- forbidden 风险命中：%d" % len(forbidden_hits))
    lines.append("")
    lines.append("## 逐例结果")
    lines.append("")
    lines.append("| 用例 | 类别 | 条目数 | 一致性错误 |")
    lines.append("| --- | --- | --- | --- |")
    for cid, cn, n, e in per_case:
        lines.append("| %s | %s | %d | %d |" % (cid, cn, n, e))
    if all_errs:
        lines.append("")
        lines.append("## 一致性错误明细")
        for e in all_errs:
            lines.append("- %s %s %s %s" % (e["case_id"], e["source_id"], e["kind"], e["message"]))
    text = "\n".join(lines)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    print("EVAL_RUN model=%s cases=%d items=%d passed=%d errors=%d forbidden=%d" % (
        args.model, len(cases), total_items, passed, len(all_errs), len(forbidden_hits)))
    print("report=" + os.path.relpath(out, ROOT).replace("\\", "/"))
    print("brief=" + os.path.relpath(brief_path, ROOT).replace("\\", "/"))
    return 0 if (not all_errs and not forbidden_hits) else 1


if __name__ == "__main__":
    sys.exit(main())
