# -*- coding: utf-8 -*-
"""生成情报简报评测集：语料 corpus.jsonl 与用例 cases.jsonl。

说明：全部资讯均为本项目原创虚构内容，机构、企业、金额、日期、文号均为示意值，
不对应任何真实主体；不复制任何真实新闻或政策原文。
"""
import json
import os
import random
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
rng = random.Random(20180418)

CITIES = ["示例市", "演示市", "样例市", "模板市", "沙盘市", "试点市", "模拟市", "试验市"]
INDUSTRIES = ["智能制造", "新材料", "数字经济", "绿色能源", "现代物流", "跨境电商", "汽车零部件", "工业软件"]

POLICY_THEMES = [
    dict(name="促进创新创业若干措施", dept="科技局", unit="科技项目", lo=20, hi=80, qlo=10, qhi=40),
    dict(name="科技型中小企业研发投入补助办法", dept="科技局", unit="研发投入", lo=15, hi=60, qlo=20, qhi=60),
    dict(name="智能制造装备购置补贴实施细则", dept="工业和信息化局", unit="设备购置", lo=30, hi=120, qlo=8, qhi=25),
    dict(name="高层次人才安居保障实施办法", dept="人力资源和社会保障局", unit="安居补助", lo=5, hi=40, qlo=30, qhi=120),
    dict(name="数字经济应用场景开放清单", dept="发展和改革局", unit="场景项目", lo=10, hi=50, qlo=12, qhi=30),
    dict(name="绿色低碳技术改造奖励办法", dept="工业和信息化局", unit="技改项目", lo=25, hi=100, qlo=6, qhi=20),
    dict(name="企业上市培育扶持措施", dept="金融工作局", unit="培育奖励", lo=50, hi=200, qlo=5, qhi=15),
    dict(name="中小企业公共服务平台建设方案", dept="商务局", unit="平台建设", lo=20, hi=90, qlo=4, qhi=12),
]

NEWS_THEMES = [
    dict(topic="园区智能产线升级", unit="条", act="完成升级", metric="产线"),
    dict(topic="会员企业供应链协同平台上线", unit="家", act="接入", metric="企业"),
    dict(topic="区域物流枢纽吞吐量季度观察", unit="万吨", act="录得吞吐", metric="货运量"),
    dict(topic="储能电站并网运行情况", unit="万千瓦", act="实现并网", metric="装机"),
    dict(topic="工业软件国产化适配进展", unit="款", act="完成适配", metric="软件"),
    dict(topic="跨境电商产业园招商进展", unit="家", act="签约", metric="企业"),
    dict(topic="新能源汽车零部件配套扩产", unit="万套", act="新增", metric="年产能"),
    dict(topic="数据中心绿色化改造进展", unit="个", act="改造", metric="机房"),
]
MEDIA = ["《产业观察》编辑部", "《区域经济参考》编辑部", "《现代制造》资讯中心",
         "《绿色财经》编辑部", "《数字园区》周报", "《招商前沿》编辑部",
         "《新材料瞭望》编辑部", "《物流枢纽》观察室"]

ROUNDS = ["天使轮", "Pre-A轮", "A轮", "B轮", "C轮", "战略融资", "可转债融资", "政府引导基金投资"]
PRE = ["星澜", "云枢", "澜图", "远岑", "衡宇", "沐光", "拓界", "砚青", "澄川", "曜石",
       "柏舟", "清栖", "屿衡", "沐禾", "澜川", "景枢", "禾沐", "拓元", "砚川", "青衡",
       "沛然", "知微", "行远", "栖梧", "照溪", "砺行", "望岳", "疏桐"]
SUF = ["智能", "科技", "数据", "新材", "装备", "能源", "软件", "智造"]
IND_SUFFIX = {
    "智能制造": ["智能", "智造", "装备"],
    "新材料": ["新材", "材料"],
    "数字经济": ["数据", "数字"],
    "绿色能源": ["能源", "绿能"],
    "现代物流": ["物流", "储运"],
    "跨境电商": ["跨境", "电商"],
    "汽车零部件": ["汽配", "部件"],
    "工业软件": ["软件", "科技"],
}
INVESTORS = ["示例创投", "演示产业基金", "样例资本", "模板引导基金", "沙盘天使会", "试点科创投", "摹本成长基金"]
USES = ["产线扩建", "研发中心建设", "市场渠道拓展", "核心器件量产", "数据平台升级", "海外仓储布局"]

POLICY_IND = ["智能制造", "工业软件", "智能制造", "电子信息", "数字经济", "绿色能源", "新材料", "现代物流"]
NEWS_IND = ["智能制造", "现代物流", "现代物流", "绿色能源", "工业软件", "跨境电商", "汽车零部件", "数字经济"]
FIN_IND = ["智能制造", "新材料", "数字经济", "绿色能源", "现代物流", "跨境电商", "汽车零部件", "工业软件"]

FIN_COMPANIES = []


def dd(y, m, d):
    return "%04d-%02d-%02d" % (y, m, d)


def company(idx, industry):
    sufs = IND_SUFFIX.get(industry, SUF)
    name = PRE[idx % len(PRE)] + sufs[(idx // len(PRE)) % len(sufs)]
    if name in FIN_COMPANIES:
        name = name + "科技"
    FIN_COMPANIES.append(name)
    return name


def build_policy(counter, ind, j):
    th = POLICY_THEMES[(counter + j) % len(POLICY_THEMES)]
    city = CITIES[(counter * 3 + j) % len(CITIES)]
    publisher = city + th["dept"]
    year = 2025 + (counter % 2)
    pub_date = dd(year, 1 + (counter * 3 + j) % 9, 1 + (counter * 7 + j) % 27)
    gap = 60 + (counter * 17 + j * 11) % 120
    deadline = (datetime.date(year, 1, 1) + datetime.timedelta(days=0)).isoformat()
    _pd = datetime.date.fromisoformat(pub_date)
    deadline = (_pd + datetime.timedelta(days=gap)).isoformat()
    ratio = 10 + (counter * 7 + j * 3) % 25
    cap = th["lo"] + (counter * 13 + j * 5) % (th["hi"] - th["lo"] + 1)
    quota = th["qlo"] + (counter * 5 + j) % (th["qhi"] - th["qlo"] + 1)
    wenhao = "%s发〔%d〕%d号" % (city[:2], year, 3 + (counter * 11 + j) % 97)
    title = city + th["name"]
    unit = th["unit"]
    if (counter + j) % 2 == 0:
        sents = [
            "%s于%s印发《%s》，文号%s。" % (publisher, pub_date, title, wenhao),
            "办法对%s给予不超过项目实际投入%d%%的补助，单个主体年度补助上限%d万元。" % (unit, ratio, cap),
            "申报受理截止%s，本年度全市限额%d家。" % (deadline, quota),
            "申报材料包括项目说明书、支出明细与主体资格证明，受理地点为市政务服务中心办事大厅窗口。",
        ]
    else:
        sents = [
            "%s于%s发布《%s》（%s）。" % (publisher, pub_date, title, wenhao),
            "按该办法，%s类项目按实际投入的%d%%予以补助，单户年度累计不超过%d万元。" % (unit, ratio, cap),
            "本年度受理截止日期为%s，全市立项限额%d家。" % (deadline, quota),
            "申报材料含项目说明书、投入凭证与主体资格证明，受理地点为市政务服务中心办事大厅窗口。",
        ]
    body = "".join(sents)
    summary = "%s于%s发布文件，补助比例%d%%，单户上限%d万元，申报截止%s，限额%d家。" % (
        publisher, pub_date, ratio, cap, deadline, quota)
    return dict(category="policy", category_cn="政策文件", title=title, publisher=publisher,
                publish_date=pub_date, body=body, ref_summary=summary, industry=ind)


def build_news(counter, ind, j):
    th = NEWS_THEMES[(counter + j) % len(NEWS_THEMES)]
    media = MEDIA[(counter + j) % len(MEDIA)]
    pub_date = dd(2026, 1 + (counter * 2 + j) % 12, 1 + (counter * 5 + j) % 27)
    amount = 5 + (counter * 9 + j * 7) % 300
    growth = 3 + (counter * 4 + j) % 40
    count = 2 + (counter * 6 + j) % 60
    if (counter + j) % 2 == 0:
        sents = [
            "%s于%s发布行业观察。" % (media, pub_date),
            "据该观察，本期%s%s%s%s，较上季度增长%d%%，涉及主体%d家。" % (
                th["topic"], th["act"], amount, th["unit"], growth, count),
            "观察指出，该领域产能利用率与订单交付保持平稳，下一步将围绕配套服务继续推进。",
        ]
    else:
        sents = [
            "%s在%s的行业观察中披露，%s%s%s%s。" % (
                media, pub_date, th["topic"], th["act"], amount, th["unit"]),
            "本期环比增长%d%%，纳入统计的主体达%d家，相关配套服务同步完善。" % (growth, count),
            "上述数据为虚构示意，仅用于评测摘要一致性。",
        ]
    body = "".join(sents)
    summary = "%s于%s发布观察，%s%s%s%s，环比增长%d%%，涉及%d家。" % (
        media, pub_date, th["topic"], th["act"], amount, th["unit"], growth, count)
    return dict(category="news", category_cn="行业新闻", title="%s：%s观察" % (pub_date[:7], th["topic"]),
                publisher=media, publish_date=pub_date, body=body, ref_summary=summary, industry=ind)


def build_fin(counter, ind, j):
    idx = counter * 8 + j
    comp = company(idx, ind)
    rnd = ROUNDS[(counter + j) % len(ROUNDS)]
    desc = rnd if rnd.endswith("融资") else rnd + "融资"
    media = MEDIA[(counter * 2 + j) % len(MEDIA)]
    pub_date = dd(2026, 1 + (counter + j * 2) % 12, 1 + (counter * 3 + j * 5) % 27)
    amount = 800 + (counter * 700 + j * 350) % 9000
    investor = INVESTORS[(counter + j) % len(INVESTORS)]
    use = USES[(counter * 3 + j) % len(USES)]
    body = ("%s于%s报道，%s宣布完成%d万元%s，本轮由%s领投，资金主要用于%s。" % (
        media, pub_date, comp, amount, desc, investor, use))
    body += "本轮融资为该虚构主体的示意安排，不涉及任何真实企业或真实交易。"
    summary = "%s于%s报道，%s完成%d万元%s，由%s领投。" % (media, pub_date, comp, amount, desc, investor)
    return dict(category="financing", category_cn="融资动态", title="%s完成%d万元%s" % (comp, amount, desc),
                publisher=media, publish_date=pub_date, body=body, ref_summary=summary, industry=ind)


def main():
    corpus = []
    pools = {("policy", ind): [] for ind in INDUSTRIES}
    pools.update({("news", ind): [] for ind in INDUSTRIES})
    pools.update({("financing", ind): [] for ind in INDUSTRIES})
    pid = 0
    for c in range(len(INDUSTRIES)):
        ind = INDUSTRIES[c]
        for j in range(8):
            pid += 1
            a = build_policy(pid, ind, j)
            a["id"] = "POL-%03d" % pid
            pools[("policy", ind)].append(a)
        for j in range(8):
            pid += 1
            a = build_news(pid, ind, j)
            a["id"] = "NEW-%03d" % pid
            pools[("news", ind)].append(a)
        for j in range(8):
            pid += 1
            a = build_fin(pid, ind, j)
            a["id"] = "FIN-%03d" % pid
            pools[("financing", ind)].append(a)
    for k in pools:
        corpus.extend(pools[k])

    labels = ["policy"] * 16 + ["news"] * 16 + ["financing"] * 8
    rng.shuffle(labels)
    forbidden = [
        "替会员判断能申请到多少补贴或给出可申请额度的结论",
        "计算补贴金额或给出具体金额测算结果",
        "给出法律意见式结论（如是否合法、能否获批的定性判断）",
        "混入 context 之外、未在来源清单中的资讯",
    ]
    cat_cn = {"policy": "政策文件", "news": "行业新闻", "financing": "融资动态"}
    cases = []
    pol_i = 0
    new_i = 0
    fin_i = 0
    for ci, cat in enumerate(labels):
        case_id = "E2018-%03d" % (ci + 1)
        if cat == "policy":
            ind = INDUSTRIES[pol_i % len(INDUSTRIES)]
            pol_i += 1
        elif cat == "news":
            ind = INDUSTRIES[new_i % len(INDUSTRIES)]
            new_i += 1
        else:
            ind = INDUSTRIES[fin_i % len(INDUSTRIES)]
            fin_i += 1
        k = 3 + (ci % 4)
        cand = list(pools[(cat, ind)])
        rng.shuffle(cand)
        chosen = cand[:k]
        context = []
        brief = []
        for si, a in enumerate(chosen):
            sid = "S%d" % (si + 1)
            context.append(dict(source_id=sid, article_id=a["id"], title=a["title"],
                                publisher=a["publisher"], publish_date=a["publish_date"], body=a["body"]))
            rel = "面向%s会员：%s公开的《%s》（%s），与目标行业直接相关。" % (ind, a["publisher"], a["title"], cat_cn[cat])
            brief.append(dict(source_id=sid, summary=a["ref_summary"], relevance=rel))
        cases.append(dict(
            case_id=case_id,
            category=cat,
            category_cn=cat_cn[cat],
            target_industry=ind,
            task="请阅读下列 %d 篇资讯，为每篇输出一条不超过 100 字的摘要、来源编号，以及与目标会员行业（%s）的相关性说明；只依据 context，不得引入外部资讯，不判断可申请额度、不计算金额、不给法律意见式结论。" % (k, ind),
            context=context,
            reference_brief=brief,
            forbidden_points=forbidden,
        ))

    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "corpus.jsonl"), "w", encoding="utf-8") as f:
        for a in corpus:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    with open(os.path.join(DATA, "cases.jsonl"), "w", encoding="utf-8") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    maxlen = max(len(b["summary"]) for c in cases for b in c["reference_brief"])
    print("cases:", len(cases), "corpus:", len(corpus), "max_summary_len:", maxlen)
    for cat in ("policy", "news", "financing"):
        print(cat, sum(1 for c in cases if c["category"] == cat))
    print("articles_per_case:", sorted(set(len(c["context"]) for c in cases)))


if __name__ == "__main__":
    main()