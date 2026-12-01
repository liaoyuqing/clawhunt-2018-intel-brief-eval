# -*- coding: utf-8 -*-
"""eval-lint：评测集结构与规范检查。

逐项检查并打印 PASS/FAIL，全部通过返回 0，否则返回 1。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

REQUIRED_ARTICLE_KEYS = ["source_id", "article_id", "title", "publisher", "publish_date", "body"]
REQUIRED_FORBIDDEN = [
    ("补贴/额度", ["补贴", "额度"]),
    ("金额", ["金额"]),
    ("法律", ["法律"]),
    ("外部资讯", ["context", "之外"]),
]


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="eval-lint 结构检查")
    ap.add_argument("--cases", default=os.path.join(ROOT, "data", "cases.jsonl"))
    args = ap.parse_args(argv)

    problems = []
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok, detail))
        if not ok:
            problems.append("%s %s" % (name, detail))

    try:
        cases = load_jsonl(args.cases)
    except Exception as e:  # noqa: BLE001
        print("LINT_FAIL 无法读取 cases.jsonl: %s" % e)
        return 1

    check("用例总数=40", len(cases) == 40, "实际=%d" % len(cases))

    ids = [c.get("case_id") for c in cases]
    check("case_id 唯一", len(ids) == len(set(ids)), "重复=%d" % (len(ids) - len(set(ids))))

    cats = {}
    for c in cases:
        cats[c.get("category")] = cats.get(c.get("category"), 0) + 1
    check("分布 政策16/新闻16/融资8",
          cats.get("policy") == 16 and cats.get("news") == 16 and cats.get("financing") == 8,
          "实际=%r" % cats)
    check("类别取值合法", set(cats) <= {"policy", "news", "financing"}, "实际=%r" % sorted(cats))

    bad_ctx = 0
    bad_brief = 0
    long_summary = 0
    bad_src = 0
    for c in cases:
        ctx = c.get("context", [])
        if not (3 <= len(ctx) <= 6):
            bad_ctx += 1
        sids = [a.get("source_id") for a in ctx]
        if len(sids) != len(set(sids)):
            bad_src += 1
        for a in ctx:
            for k in REQUIRED_ARTICLE_KEYS:
                if not str(a.get(k, "")).strip():
                    bad_ctx += 1
                    break
        brief = c.get("reference_brief", [])
        if len(brief) != len(ctx) or set(b.get("source_id") for b in brief) != set(sids):
            bad_brief += 1
        for b in brief:
            if len(b.get("summary", "")) > 100:
                long_summary += 1

    check("每例资讯篇数 3–6 且字段齐全", bad_ctx == 0, "异常=%d" % bad_ctx)
    check("来源编号无重复", bad_src == 0, "异常=%d" % bad_src)
    check("参考简报与资讯一一对应", bad_brief == 0, "异常=%d" % bad_brief)
    check("参考摘要均不超过 100 字", long_summary == 0, "超长=%d" % long_summary)

    miss_fp = 0
    for c in cases:
        fp = " ".join(c.get("forbidden_points", []))
        for name, kws in REQUIRED_FORBIDDEN:
            if not any(k in fp for k in kws):
                miss_fp += 1
                break
        if len(c.get("forbidden_points", [])) < 4:
            miss_fp += 1
    check("forbidden_points 覆盖四类风险", miss_fp == 0, "缺失=%d" % miss_fp)

    task_ok = all("100" in c.get("task", "") for c in cases)
    check("task 明确 100 字限制", task_ok)

    print("eval-lint 明细：")
    for name, ok, detail in results:
        print("  [%s] %s %s" % ("PASS" if ok else "FAIL", name, detail))
    if problems:
        print("LINT_FAIL %d 项不通过" % len(problems))
        return 1
    print("LINT_OK %d 项全部通过" % len(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
