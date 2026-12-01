# -*- coding: utf-8 -*-
"""PII 与真实主体扫描：确认评测集只含虚构数据。

检查项：
  - 手机号、邮箱、身份证号、银行卡号等个人敏感号码
  - 真实企业/机构名称黑名单命中
  - 带敬称的人名样式（如「张先生」「李女士」）
全部为 0 命中即通过。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PHONE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
ID18 = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
EMAIL = re.compile(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9-.]+")
CARD = re.compile(r"(?<!\d)\d{16,19}(?!\d)")
HONORIFIC = re.compile(r"[\u4e00-\u9fa5]{1,4}(?:先生|女士|同志|老师|经理|董事长)")

# 真实企业与机构名称黑名单（评测数据中不得出现）
REAL_ORGS = [
    "阿里巴巴", "腾讯", "华为", "字节跳动", "百度", "京东", "美团", "小米", "比亚迪",
    "网易", "新浪", "搜狐", "拼多多", "滴滴", "蚂蚁集团", "招商银行", "工商银行",
    "中国银行", "建设银行", "农业银行", "中国移动", "中国联通", "中国电信", "国家电网",
    "中石油", "中石化", "清华大学", "北京大学", "复旦大学", "浙江大学",
]

PATTERNS = [
    ("phone", PHONE),
    ("idcard", ID18),
    ("email", EMAIL),
    ("bankcard", CARD),
    ("honorific", HONORIFIC),
]


def iter_texts(path):
    if path.endswith(".jsonl"):
        with open(path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                yield i, json.dumps(obj, ensure_ascii=False)
    else:
        with open(path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                yield i, line


def scan_file(path):
    hits = []
    for lineno, text in iter_texts(path):
        for name, pat in PATTERNS:
            for m in pat.finditer(text):
                hits.append((os.path.basename(path), lineno, name, m.group(0)[:40]))
        for org in REAL_ORGS:
            if org in text:
                hits.append((os.path.basename(path), lineno, "real_org", org))
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser(description="PII 与真实主体扫描")
    ap.add_argument("--files", nargs="+", default=[os.path.join(ROOT, "data", "corpus.jsonl"),
                                                   os.path.join(ROOT, "data", "cases.jsonl")])
    args = ap.parse_args(argv)

    all_hits = []
    for p in args.files:
        all_hits.extend(scan_file(p))

    print("PII_SCAN files=%d hits=%d" % (len(args.files), len(all_hits)))
    for h in all_hits:
        print("HIT", h[0], "line", h[1], h[2], h[3])
    if not all_hits:
        print("PII_SCAN_PASS")
    return 0 if not all_hits else 1


if __name__ == "__main__":
    sys.exit(main())
