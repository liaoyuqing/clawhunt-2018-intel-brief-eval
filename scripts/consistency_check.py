# -*- coding: utf-8 -*-
"""数字与来源一致性检查脚本。

功能：给出一条"简报项"（摘要 + 来源编号）以及被引用的资讯原文，
逐项核对摘要中的数字、日期、发布方、文号是否与原文逐字一致，
并核对来源编号是否指向正确的资讯、是否混入了 context 之外的资讯。

对被测输出（简报）整体做检查时，逐条调用 check_brief_item；
任一不一致即给出（case_id, source_id, kind, message）形式的错误。

本模块既可被测试导入，也可作为命令行使用：
    python scripts/consistency_check.py --cases data/cases.jsonl --brief reports/brief.jsonl
"""
import argparse
import json
import re
import sys

# 数量单位，长的放前面，避免"万元"被"元"抢先匹配
UNITS = ["百分点", "万千瓦", "万元", "亿元", "万吨", "万个", "万套",
         "元", "万", "亿", "%", "％", "家", "套", "款", "个", "条"]
UNIT_ALT = "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))

DATE_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
DATE_CN = re.compile(r"\d{4}年\d{1,2}月\d{1,2}日")
DATE_CN_M = re.compile(r"\d{4}年\d{1,2}月")
WENHAO_RE = re.compile(r"〔\d{4}〕\d+号")
# 带单位的数量；前面不能紧贴数字，避免截断
QTY_RE = re.compile(r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*(" + UNIT_ALT + ")")


def _norm_num(raw):
    s = raw.replace(",", "")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    # 去掉整数字符串的前导零，但保留单独的 0
    if s.isdigit():
        s = str(int(s))
    return s


def normalize_date(text):
    """把 2025年7月5日 / 2025-07-05 / 2025年7月 归一化为可比较形式。"""
    y, mo, d = text
    return "%s-%02d-%02d" % (y, int(mo), int(d)) if d is not None else "%s-%02d" % (y, int(mo))


def extract_dates(text):
    out = set()
    for m in DATE_ISO.finditer(text):
        y, mo, d = m.group(0).split("-")
        out.add("%s-%02d-%02d" % (y, int(mo), int(d)))
    for m in DATE_CN.finditer(text):
        mm = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", m.group(0))
        out.add("%s-%02d-%02d" % (mm.group(1), int(mm.group(2)), int(mm.group(3))))
    for m in DATE_CN_M.finditer(text):
        full = m.group(0)
        if re.search(r"\d{1,2}日", full):
            continue
        mm = re.match(r"(\d{4})年(\d{1,2})月", full)
        out.add("%s-%02d" % (mm.group(1), int(mm.group(2))))
    return out


def extract_wenhao(text):
    return set(WENHAO_RE.findall(text))


TITLE_MENTION = re.compile(r"《([^》]+)》")


def extract_title_mentions(text):
    """提取摘要中以书名号引用的标题。"""
    return set(TITLE_MENTION.findall(text))


def extract_quantities(text):
    """提取带单位的数量；先屏蔽日期与文号，避免把 2025 当成金额。"""
    masked = DATE_ISO.sub(" ", text)
    masked = DATE_CN.sub(" ", masked)
    masked = DATE_CN_M.sub(" ", masked)
    masked = WENHAO_RE.sub(" ", masked)
    out = set()
    for m in QTY_RE.finditer(masked):
        out.add((_norm_num(m.group(1)), m.group(2)))
    return out


def article_facts(article):
    """从一篇资讯中抽取允许出现的日期、数量、发布方、文号集合。"""
    body = article.get("body", "")
    dates = extract_dates(body)
    if article.get("publish_date"):
        pd = article["publish_date"]
        dates.add(pd)
    return {
        "dates": dates,
        "quantities": extract_quantities(body),
        "publishers": {article.get("publisher", "")},
        "wenhao": extract_wenhao(body),
    }


def check_brief_item(item, article, other_publishers):
    """核对一条简报项。返回错误列表，每条为 (kind, message)。"""
    errs = []
    summary = item.get("summary", "")
    src = item.get("source_id", "")
    if article is None:
        return [("source", "来源编号 %s 在 context 中不存在" % src)]

    facts = article_facts(article)

    # 1) 日期一致性：摘要中出现的日期必须都能在原文中找到
    for d in sorted(extract_dates(summary)):
        if d not in facts["dates"]:
            errs.append(("date", "摘要日期 %s 在来源 %s 的原文中不存在" % (d, src)))

    # 2) 数量一致性：摘要中每个带单位数量都必须与原文一致
    for val, unit in sorted(extract_quantities(summary)):
        if (val, unit) not in facts["quantities"]:
            errs.append(("number", "摘要数量 %s%s 在来源 %s 的原文中不存在" % (val, unit, src)))

    # 3) 文号一致性
    body_wenhao = facts["wenhao"]
    for w in sorted(extract_wenhao(summary)):
        if w not in body_wenhao:
            errs.append(("wenhao", "摘要文号 %s 与来源 %s 原文不一致" % (w, src)))

    # 4) 发布方一致性：被引资讯的发布方必须出现在摘要中
    own = article.get("publisher", "")
    if own and own not in summary:
        errs.append(("publisher", "摘要缺少来源 %s 的发布方「%s」" % (src, own)))
    # 不得出现其它资讯的发布方（混入 context 之外的资讯或错引来源）
    for other in other_publishers:
        if other and other != own and len(other) >= 3 and other in summary:
            errs.append(("cross", "摘要出现其它来源的发布方「%s」，疑似混入或错引" % other))
    # 不得引用该来源原文之外的标题（防止混入 context 之外的资讯）。
    # 注意：本数据集的发布方名称本身带书名号（如「《产业观察》编辑部」），
    # 需先把所有发布方从摘要中屏蔽，再抽取书名号标题，避免把发布方误判为标题。
    masked = summary
    for p in list(other_publishers) + [own]:
        if p:
            masked = masked.replace(p, " ")
    own_title = article.get("title", "")
    for t in sorted(extract_title_mentions(masked)):
        if own_title and t == own_title:
            continue
        errs.append(("cross", "摘要引用了《%s》，不在来源 %s 原文中，疑似混入外部资讯" % (t, src)))

    return errs


def check_case(case, brief_items):
    """核对一个用例的全部简报项。brief_items 为 [{source_id, summary}, ...]。"""
    errors = []
    ctx = {a.get("source_id"): a for a in case.get("context", [])}
    all_pub = [a.get("publisher", "") for a in case.get("context", [])]

    if len(brief_items) != len(case.get("context", [])):
        errors.append({
            "case_id": case.get("case_id"), "source_id": None, "kind": "count",
            "message": "简报条数 %d 与资讯篇数 %d 不一致" % (len(brief_items), len(case.get("context", []))),
        })

    seen = set()
    for it in brief_items:
        src = it.get("source_id")
        if src in seen:
            errors.append({"case_id": case.get("case_id"), "source_id": src,
                           "kind": "dup", "message": "来源编号 %s 重复" % src})
        seen.add(src)
        for kind, msg in check_brief_item(it, ctx.get(src), all_pub):
            errors.append({"case_id": case.get("case_id"), "source_id": src,
                           "kind": kind, "message": msg})
    return errors


def check_dataset(cases, briefs_by_case):
    """briefs_by_case: {case_id: [items]}。返回全部错误。"""
    allerr = []
    for case in cases:
        cid = case.get("case_id")
        allerr.extend(check_case(case, briefs_by_case.get(cid, [])))
    return allerr


def reference_briefs(cases):
    return {c["case_id"]: c.get("reference_brief", []) for c in cases}


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="数字与来源一致性检查")
    ap.add_argument("--cases", required=True, help="cases.jsonl 路径")
    ap.add_argument("--brief", help="被测简报 JSONL：每行 {case_id, items:[{source_id,summary}]}")
    ap.add_argument("--selfcheck", action="store_true", help="用参考简报自检，应零错误")
    args = ap.parse_args(argv)

    cases = load_jsonl(args.cases)
    if args.selfcheck:
        errs = check_dataset(cases, reference_briefs(cases))
        print("SELFCHECK cases=%d errors=%d" % (len(cases), len(errs)))
        for e in errs:
            print("ERR", e["case_id"], e["source_id"], e["kind"], e["message"])
        return 0 if not errs else 1

    if not args.brief:
        ap.error("需要 --brief 或 --selfcheck")
    rows = load_jsonl(args.brief)
    briefs = {r["case_id"]: r.get("items", []) for r in rows}
    errs = check_dataset(cases, briefs)
    print("CHECK cases=%d errors=%d" % (len(cases), len(errs)))
    for e in errs:
        print("ERR", e["case_id"], e["source_id"], e["kind"], e["message"])
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())