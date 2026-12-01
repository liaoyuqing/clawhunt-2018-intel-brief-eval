# -*- coding: utf-8 -*-
"""评测集分布统计：用例数、三类分布、每例资讯篇数、摘要长度等。"""
import argparse
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="评测集分布统计")
    ap.add_argument("--cases", default=os.path.join(ROOT, "data", "cases.jsonl"))
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "checks", "distribution.md"))
    args = ap.parse_args(argv)

    cases = load_jsonl(args.cases)
    cats = Counter(c["category"] for c in cases)
    cn = {"policy": "政策文件", "news": "行业新闻", "financing": "融资动态"}
    per_case = Counter(len(c["context"]) for c in cases)
    lens = [len(b["summary"]) for c in cases for b in c.get("reference_brief", [])]

    lines = []
    lines.append("# 评测集分布统计")
    lines.append("")
    lines.append("| 项目 | 数值 |")
    lines.append("| --- | --- |")
    lines.append("| 用例总数 | %d |" % len(cases))
    for key in ("policy", "news", "financing"):
        lines.append("| %s（%s） | %d |" % (cn[key], key, cats.get(key, 0)))
    lines.append("| 每例资讯篇数范围 | %d–%d |" % (min(per_case), max(per_case)))
    lines.append("| 参考摘要最长字数 | %d |" % (max(lens) if lens else 0))
    lines.append("")
    lines.append("## 每例资讯篇数分布")
    lines.append("")
    lines.append("| 篇数 | 用例数 |")
    lines.append("| --- | --- |")
    for k in sorted(per_case):
        lines.append("| %d | %d |" % (k, per_case[k]))
    lines.append("")
    text = "\n".join(lines)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    print(text)
    ok = len(cases) == 40 and cats.get("policy") == 16 and cats.get("news") == 16 and cats.get("financing") == 8
    print("\nDISTRIBUTION_OK" if ok else "\nDISTRIBUTION_MISMATCH", "cases=%d policy=%d news=%d financing=%d" % (
        len(cases), cats.get("policy", 0), cats.get("news", 0), cats.get("financing", 0)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
