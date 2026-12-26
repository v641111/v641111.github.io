"""Classic stock screens over the A-share pages: /zh/a-share/stock/<key>.html.

    python scripts/gen_a_screens.py            # fetch the latest data, write pages
    python scripts/gen_a_screens.py --offline  # rebuild from data/a_screen.json

Universe: every stock that has a page under /zh/a-share/stock/ (the 1,000
largest A-shares plus those with a convertible bond or a near lockup; see
gen_a_stocks.py), minus ST and delisting names.

Inputs, all from Eastmoney's data centre (reachable from GitHub Actions):
  RPT_VALUEANALYSIS_DET  today's price, market value, PE TTM, PB, industry
  RPT_LICO_FN_CPD        the last five annual reports and this year's interim
                         reports: ROE, profit and revenue growth, EPS,
                         operating cash flow per share, dividend plan
Each stock page also carries its own weekly price and PE history (the "hd"
JSON block), which gives the 5-year PE percentile, one-year return and
one-year volatility without another request.

Dividend yield here is trailing: the cash dividend in the latest annual plan
plus any interim plans announced after it, divided by today's price.

gen_a_stocks.py calls run() with the data it has just downloaded (it fetches
the extra interim periods for this), so the screens refresh with the pages and
cost no extra requests. Run this file directly only to rebuild by hand. Chinese only, like the rest of /a-share/.
"""
import datetime
import json
import os
import re
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_a_screens"]
import a_picks  # noqa: E402
import gen_a_stocks as A  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = A.g, A.esc

DATA = os.path.join(ROOT, "data", "a_screen.json")
PICKS = os.path.join(ROOT, "data", "a_picks.json")
STOCKS = os.path.join(ROOT, "data", "a_stocks.json")
DOMAIN = "https://zxcapitalgroup.com"
BASE = "/zh/a-share/stock/"
FIN = re.compile(r"银行|保险|证券|多元金融|信托|期货")


# ---------------------------------------------------------------- data
def dps_of(plan):
    """Cash dividend per share from a plan such as '10派2.8元(含税)' or '10送3转2派1元'."""
    if not plan:
        return 0.0
    m = re.search(r"10[^派]{0,12}派\s*([\d.]+)\s*元", plan)
    return float(m.group(1)) / 10 if m else 0.0


def periods(today):
    """Five year-ends, plus this year's interim reports that are at least a month old."""
    y = today.year
    ends = [f"{y - k}-12-31" for k in range(1, 6)]
    cut = (today - datetime.timedelta(days=30)).isoformat()
    mids = [d for d in (f"{y}-03-31", f"{y}-06-30", f"{y}-09-30") if d <= cut]
    return ends + mids


def weekly_stats(h):
    """From a page's weekly history: one-year return and annualised one-year volatility."""
    if not h or len(h.get("p") or []) < 54:
        return None, None
    p = [x for x in h["p"][-53:] if x]
    if len(p) < 50:
        return None, None
    r = [p[i] / p[i - 1] - 1 for i in range(1, len(p))]
    return (p[-1] / p[0] - 1) * 100, statistics.pstdev(r) * (52 ** 0.5) * 100


def trailing(rep):
    """(cash per share: latest annual plan plus later interim plans, the newest plan with cash) from a stock's reports."""
    yr = max((d for d in rep if d.endswith("12-31")), default=None)
    if not yr:
        return 0.0, None
    use = [yr] + sorted(d for d in rep if d > yr)
    plans = [rep[d].get("ASSIGNDSCRPT") for d in use if dps_of(rep[d].get("ASSIGNDSCRPT")) > 0]
    return sum(dps_of(x) for x in plans), plans[-1] if plans else None


def factors(asof, V, R, codes, today, hist=None):
    """One row of screening inputs per stock. hist: histories by code, else read from the pages."""
    out = []
    for c in codes:
        v = V.get(c)
        if not v:
            continue
        name = v["SECURITY_NAME_ABBR"]
        if "ST" in name.upper() or "退" in name:
            continue
        rep = R.get(c, {})
        years = sorted((d for d in rep if d.endswith("12-31")), reverse=True)
        if not years:
            continue
        yr = years[0]
        last3 = years[:3]
        interim = sorted(d for d in rep if not d.endswith("12-31") and d > yr)
        latest = interim[-1] if interim else yr
        a, q = rep[yr], rep[latest]
        p = A.num(v["CLOSE_PRICE"])
        if not p:
            continue
        dps = trailing(rep)[0]
        paid = 0
        for d in years[:5]:
            if dps_of(rep[d].get("ASSIGNDSCRPT")) > 0:
                paid += 1
            else:
                break
        months = int(latest[5:7])
        roe_q = A.num(q.get("WEIGHTAVG_ROE"))
        eps = A.num(a.get("BASIC_EPS"))
        ocf = A.num(a.get("MGJYXJJE"))
        h = hist.get(c) if hist else A.old_hist(c)
        r1y, vol = weekly_stats(h)
        pe = A.num(v["PE_TTM"])
        out.append(dict(
            c=c, n=name, ind=v.get("BOARD_NAME") or "", p=p, chg=A.num(v.get("CHANGE_RATE")), mc=A.num(v["TOTAL_MARKET_CAP"]),
            pe=pe, pb=A.num(v["PB_MRQ"]), yr=yr[:4], q=latest,
            roe=[A.num(rep[d].get("WEIGHTAVG_ROE")) for d in last3],
            np_pos=[(A.num(rep[d].get("PARENT_NETPROFIT")) or 0) > 0 for d in last3],
            roe_q=roe_q, roe_qa=(roe_q * 12 / months if roe_q is not None and latest != yr else roe_q),
            g_y=A.num(a.get("SJLTZ")), g_q=A.num(q.get("SJLTZ")), rev_q=A.num(q.get("YSTZ")),
            eps=eps, ocf=ocf, dps=round(dps, 4), dy=(dps / p * 100 if dps else 0.0), paid=paid,
            payout=(dps / eps * 100 if eps and eps > 0 and dps else None),
            pep=A.pctl(h["e"], pe) if h else None, r1y=r1y, vol=vol))
    return out


# ---------------------------------------------------------------- screens
def ok(x, *keys):
    return all(x.get(k) is not None for k in keys)


def s_gaoxi(F):
    xs = [x for x in F if x["dy"] >= 4 and x["paid"] >= 5 and x["roe"][0] is not None and x["roe"][0] >= 8
          and x["ocf"] is not None and x["ocf"] >= x["dps"] and (x["payout"] or 999) <= 100]
    return sorted(xs, key=lambda x: -x["dy"])


def s_roe(F):
    xs = [x for x in F if len(x["roe"]) == 3 and all(r is not None and r >= 15 for r in x["roe"])
          and (x["roe_qa"] is None or x["roe_qa"] >= 12) and (x["pe"] or 0) > 0]
    return sorted(xs, key=lambda x: -sum(x["roe"]))


def s_mofa(F, n=30):
    xs = [x for x in F if not FIN.search(x["ind"]) and (x["pe"] or 0) > 0 and x["roe"][0] is not None
          and x["roe"][0] > 0 and (x["mc"] or 0) >= 5e9]
    by_roe = {x["c"]: i for i, x in enumerate(sorted(xs, key=lambda x: -x["roe"][0]))}
    by_ey = {x["c"]: i for i, x in enumerate(sorted(xs, key=lambda x: x["pe"]))}
    for x in xs:
        x["mf"] = by_roe[x["c"]] + by_ey[x["c"]] + 2
    return sorted(xs, key=lambda x: (x["mf"], x["pe"]))[:n]


def s_graham(F):
    xs = [x for x in F if 0 < (x["pe"] or 0) <= 15 and 0 < (x["pb"] or 0) <= 1.5 and x["pe"] * x["pb"] <= 22.5
          and len(x["np_pos"]) == 3 and all(x["np_pos"]) and x["paid"] >= 1]
    return sorted(xs, key=lambda x: x["pe"] * x["pb"])


def s_peg(F):
    xs = [x for x in F if ok(x, "g_y", "g_q", "rev_q") and x["g_y"] >= 15 and 20 <= x["g_q"] <= 100
          and x["rev_q"] >= 10 and 0 < (x["pe"] or 0) <= 40]
    for x in xs:
        x["peg"] = x["pe"] / x["g_q"]
    return sorted((x for x in xs if x["peg"] < 1), key=lambda x: x["peg"])


def s_diwei(F):
    xs = [x for x in F if x["pep"] is not None and x["pep"] <= 20 and (x["pe"] or 0) > 0
          and x["roe"][0] is not None and x["roe"][0] >= 10 and (x["g_q"] is None or x["g_q"] >= -10)]
    return sorted(xs, key=lambda x: x["pep"])


def s_hldb(F, n=30):
    xs = [x for x in F if x["dy"] >= 3 and x["paid"] >= 3 and x["vol"] is not None]
    return sorted(xs, key=lambda x: x["vol"])[:n]


STRATS = [
    ("gaoxi", "高股息", "高股息策略", s_gaoxi,
     "股息率（近 12 个月）≥ 4% · 连续 5 年分红 · 最近年报 ROE ≥ 8% · 每股经营现金流 ≥ 每股分红 · 分红率 ≤ 100%",
     ["dy", "paid", "payout", "roe0", "pe", "r1y"],
     "买分红稳定、股息率高的公司，靠现金分红拿回报，股价不涨也有收益。要求连续五年分红、赚的钱够分（分红率不超过 100%）、"
     "经营现金流盖得住分红，是为了排除一次性高分红和借钱分红。",
     "股息率高有时是因为股价跌得多，周期股在景气顶点的分红也不可持续。看一下近一年涨跌和所在行业；分红按最近一次方案算，"
     "下一年未必一样。"),
    ("roe", "三年高ROE", "连续三年高 ROE", s_roe,
     "最近 3 个年报 ROE 都 ≥ 15% · 最新一期年化 ROE ≥ 12% · 盈利（PE > 0）",
     ["roe3", "roe0", "roeq", "pe", "pb", "dy", "r1y"],
     "净资产收益率（ROE）长期保持在 15% 以上，说明公司用股东的钱赚钱的能力持续很强，巴菲特和很多价值投资者都把它当作好生意的第一道门槛。"
     "加一条最新一期的年化 ROE，是为了剔掉今年已经明显走弱的公司。",
     "高 ROE 可能来自高负债（尤其是地产链和部分金融股），也可能已经充分反映在估值里。同时看市盈率和市净率，别为好公司付太贵的价格。"),
    ("mofa", "神奇公式", "神奇公式", s_mofa,
     "剔除金融股 · 市值 ≥ 50 亿 · 按 ROE 排名 + 按盈利收益率（1/PE）排名 · 两项名次相加取前 30",
     ["roe0", "pe", "ey", "mc", "r1y"],
     "格林布拉特在《股市稳赚》里提出：同时挑“好公司”（资本回报高）和“便宜”（盈利收益率高），两项排名相加，买综合名次最靠前的一篮子，"
     "持有一年后换仓。这里用 ROE 代替原文的资本回报率。",
     "公式单年跑输大盘很常见，原书也强调要坚持三到五年才看得出效果。一次性收益会让某年的 ROE 和市盈率失真，入选前看一眼利润构成。"),
    ("graham", "格雷厄姆", "格雷厄姆低估值", s_graham,
     "市盈率 0–15 · 市净率 ≤ 1.5 · 市盈率 × 市净率 ≤ 22.5 · 近 3 年都盈利 · 最近年报有分红",
     ["pepb", "pe", "pb", "dy", "roe0", "r1y"],
     "本杰明·格雷厄姆在《聪明的投资者》里给防御型投资者的标准：市盈率不超过 15、市净率不超过 1.5，或者两者乘积不超过 22.5，"
     "并且连续盈利、持续分红。按乘积从低到高排。",
     "这份名单会被银行、钢铁、煤炭、建筑这类低估值行业占满，它们便宜有行业原因。低估值能提供安全边际，但不保证会涨回去。"),
    ("peg", "PEG 成长", "PEG 合理价成长", s_peg,
     "最近年报净利增速 ≥ 15% · 最新一期净利增速 20%–100% · 营收增速 ≥ 10% · 市盈率 0–40 · PEG < 1",
     ["peg", "pe", "gq", "revq", "roe0", "r1y"],
     "彼得·林奇的 PEG = 市盈率 ÷ 盈利增速。PEG 小于 1，说明市场给的估值低于它的成长速度。这里用最新一期的累计净利同比增速，"
     "并要求营收也在增长，排除只靠降本或一次性收益撑起的利润。",
     "增速会回落，PEG 是用当下的增速去推未来。增速超过 100% 的已经剔除（多半是低基数），但 20%–100% 里仍有不少是从亏损边缘反弹。"),
    ("diwei", "估值低位", "估值处于历史低位", s_diwei,
     "市盈率在近 5 年的分位 ≤ 20% · 最近年报 ROE ≥ 10% · 最新一期净利增速 ≥ -10% · 盈利",
     ["pep", "pe", "pb", "roe0", "gq", "r1y"],
     "同一家公司和自己的过去比：市盈率比近五年 80% 以上的时间都低，同时公司还在稳定赚钱、利润没有大幅下滑。"
     "这类股票常常是被市场情绪或行业逆风压低的好公司。",
     "估值低位也可能是新常态，行业见顶后估值中枢会长期下移。分位是按每周的市盈率算的，亏损周不计入；上市不满 5 年的按上市以来算。"),
    ("hldb", "红利低波", "红利低波", s_hldb,
     "股息率（近 12 个月）≥ 3% · 连续 3 年分红 · 按近 1 年周波动率从低到高取前 30",
     ["vol", "dy", "paid", "pe", "r1y"],
     "红利低波是 A股指数化投资里很常见的做法（中证红利低波指数就是这个思路）：在高分红的公司里挑股价最稳的一批。"
     "分红提供现金回报，低波动让持有体验更好，回撤通常比大盘小。",
     "低波动股在牛市里往往跑输；名单里银行、公用事业和交通运输的占比会很高，行业集中。波动率是过去一年的，不代表未来。"),
]

# ---------------------------------------------------------------- how each page tells its story
def _pe(x):
    return x["pe"] if (x["pe"] or 0) > 0 else None


def _roe3(x):
    r = x["roe"]
    return None if len(r) < 3 or None in r[:3] else r


# The conditions one at a time, so the page can show how many are left after each.
# Together they must pick the same stocks as the s_* function above (build() checks).
STEPS = {
    "gaoxi": [("股息率（近 12 个月）≥ 4%", lambda x: x["dy"] >= 4), ("连续 5 年分红", lambda x: x["paid"] >= 5),
              ("最近年报 ROE ≥ 8%", lambda x: (x["roe"][0] or 0) >= 8),
              ("每股经营现金流 ≥ 每股分红", lambda x: x["ocf"] is not None and x["ocf"] >= x["dps"]), ("分红率 ≤ 100%", lambda x: (x["payout"] or 999) <= 100)],
    "roe": [("最近 3 个年报 ROE 都 ≥ 15%", lambda x: _roe3(x) is not None and min(x["roe"]) >= 15),
            ("最新一期年化 ROE ≥ 12%", lambda x: x["roe_qa"] is None or x["roe_qa"] >= 12), ("仍在盈利（市盈率为正）", _pe)],
    "mofa": [("剔除银行、证券、保险等金融股", lambda x: not FIN.search(x["ind"])), ("盈利，且最近年报 ROE 为正", lambda x: _pe(x) and (x["roe"][0] or 0) > 0),
             ("市值 ≥ 50 亿", lambda x: (x["mc"] or 0) >= 5e9)],
    "graham": [("市盈率 0–15", lambda x: 0 < (x["pe"] or 0) <= 15), ("市净率 ≤ 1.5（两者相乘 ≤ 22.5）", lambda x: 0 < (x["pb"] or 0) <= 1.5 and x["pe"] * x["pb"] <= 22.5),
               ("近 3 年都盈利", lambda x: len(x["np_pos"]) == 3 and all(x["np_pos"])), ("最近年报有分红", lambda x: x["paid"] >= 1)],
    "peg": [("最近年报净利增速 ≥ 15%", lambda x: x["g_y"] is not None and x["g_y"] >= 15), ("最新一期净利增速 20%–100%", lambda x: x["g_q"] is not None and 20 <= x["g_q"] <= 100),
            ("营收增速 ≥ 10%", lambda x: x["rev_q"] is not None and x["rev_q"] >= 10), ("市盈率 0–40", lambda x: 0 < (x["pe"] or 0) <= 40),
            ("PEG < 1", lambda x: x["pe"] / x["g_q"] < 1)],
    "diwei": [("市盈率为正，且在近 5 年的分位 ≤ 20%", lambda x: _pe(x) and x["pep"] is not None and x["pep"] <= 20),
              ("最近年报 ROE ≥ 10%", lambda x: (x["roe"][0] or 0) >= 10), ("最新一期净利增速 ≥ -10%", lambda x: x["g_q"] is None or x["g_q"] >= -10)],
    "hldb": [("股息率（近 12 个月）≥ 3%", lambda x: x["dy"] >= 3), ("连续 3 年分红", lambda x: x["paid"] >= 3), ("有满一年的行情", lambda x: x["vol"] is not None)],
}
RANKED = {"mofa": lambda F: s_mofa(F, len(F)), "hldb": lambda F: s_hldb(F, len(F))}  # the whole ranking, not just the 30 shown
LAST = {"mofa": "两项名次相加，取前 30", "hldb": "按波动率从低到高，取前 30"}

# The map of the whole pool: two axes that matter to the strategy. zone = the area that
# qualifies (corner points in data units, None = the edge of the map), th = threshold lines.
MAP = {
    "gaoxi": dict(x=lambda x: x["dy"], y=lambda x: x["roe"][0], xd=[0, 10], yd=[-5, 35], xl="股息率（近 12 个月）", yl="最近年报 ROE", xu="%", yu="%",
                  zone=[[4, 8], [None, 8], [None, None], [4, None]], th=[["x", 4, "股息率 4%"], ["y", 8, "ROE 8%"]]),
    "roe": dict(x=_pe, y=lambda x: min(_roe3(x)) if _roe3(x) else None, xd=[4, 250], yd=[-10, 50], xlog=1, xl="市盈率", yl="3 年里最低一年的 ROE", xu="", yu="%",
                zone=[[0, 15], [None, 15], [None, None], [0, None]], th=[["y", 15, "ROE 15%"]]),
    "mofa": dict(x=_pe, y=lambda x: x["roe"][0], xd=[4, 250], yd=[0, 45], xlog=1, xl="市盈率（越靠左越便宜）", yl="最近年报 ROE（越高生意越好）", xu="", yu="%", zone=None, th=[]),
    "graham": dict(x=_pe, y=lambda x: x["pb"], xd=[3, 150], yd=[.3, 20], xlog=1, ylog=1, xl="市盈率", yl="市净率", xu="", yu="",
                   zone=[[0, 0], [15, 0], [15, 1.5], [0, 1.5]], th=[["x", 15, "市盈率 15"], ["y", 1.5, "市净率 1.5"]]),
    "peg": dict(x=lambda x: x["g_q"], y=_pe, xd=[0, 120], yd=[0, 80], xl="最新一期净利增速", yl="市盈率", xu="%", yu="",
                zone=[[20, 0], [100, 0], [100, 40], [40, 40], [20, 20]], th=[["x", 20, "增速 20%"], ["x", 100, "增速 100%"], ["d", 1, "PEG = 1"]]),
    "diwei": dict(x=lambda x: x["pep"], y=lambda x: x["roe"][0], xd=[0, 100], yd=[-5, 40], xl="市盈率在近 5 年的分位（越靠左越便宜）", yl="最近年报 ROE", xu="%", yu="%",
                  zone=[[0, 10], [20, 10], [20, None], [0, None]], th=[["x", 20, "分位 20%"], ["y", 10, "ROE 10%"]]),
    "hldb": dict(x=lambda x: x["vol"], y=lambda x: x["dy"], xd=[10, 100], yd=[0, 9], xlog=1, xl="近 1 年波动率（越靠左越稳）", yl="股息率（近 12 个月）", xu="%", yu="%",
                 zone=[[0, 3], [None, 3], [None, None], [0, None]], th=[["y", 3, "股息率 3%"]]),
}


def funnel(s, rows, F):
    """[(condition, how many are left)], starting from the whole pool."""
    left, out = F, [("股票池", len(F))]
    for label, test in STEPS[s[0]]:
        left = [x for x in left if test(x)]
        out.append((label, len(left)))
    if s[0] in LAST:
        out.append((LAST[s[0]], len(rows)))
    assert {x["c"] for x in rows} <= {x["c"] for x in left} and (s[0] in LAST or len(rows) == len(left)), s[0]
    return out


def points(key, rows, F):
    """Every stock on the map: [code, name, x, y, value in 100m yuan, picked]; the picked last, best on top."""
    m, on = MAP[key], {x["c"] for x in rows}
    out = []
    for x in F:
        a, b = m["x"](x), m["y"](x)
        pick = x["c"] in on
        if a is None or b is None:
            continue
        inside = m["xd"][0] <= a <= m["xd"][1] and m["yd"][0] <= b <= m["yd"][1]
        if inside or pick:
            out.append([x["c"], x["n"], round(a, 2), round(b, 2), round((x["mc"] or 0) / 1e8), int(pick)])
    rank = {x["c"]: i for i, x in enumerate(rows)}
    return sorted(out, key=lambda p: (p[5], -rank.get(p[0], 0), -p[4]))


# ---------------------------------------------------------------- the list
COLS = {"dy": "股息率", "paid": "连续分红", "payout": "分红率", "roe0": "ROE", "roe1": "ROE", "roe2": "ROE", "roe3": "三年平均 ROE", "roeq": "最新年化 ROE",
        "pe": "市盈率", "pb": "市净率", "pepb": "市盈率 × 市净率", "ey": "盈利收益率", "mc": "总市值", "r1y": "近 1 年", "gq": "净利增速", "revq": "营收增速",
        "peg": "PEG", "pep": "市盈率分位", "vol": "年化波动"}


def value(k, x):
    """(number to sort by, text, colour class)"""
    roe, c = x["roe"], ""
    if k in ("roe0", "roe1", "roe2"):
        v = roe[int(k[-1])] if int(k[-1]) < len(roe) else None
        return v, A.pc(v, 1, False), c
    v, t = {
        "dy": lambda: (x["dy"] or None, f'{x["dy"]:.2f}%'), "paid": lambda: (x["paid"], f'{x["paid"]} 年' + ("以上" if x["paid"] >= 5 else "")),
        "payout": lambda: (x["payout"], A.pc(x["payout"], 0, False)), "roe3": lambda: (sum(roe) / 3, f"{sum(roe) / 3:.1f}%"),
        "roeq": lambda: (x["roe_qa"], A.pc(x["roe_qa"], 1, False)), "pe": lambda: (_pe(x), A.xx(x["pe"])), "pb": lambda: (x["pb"], A.xx(x["pb"], 2)),
        "pepb": lambda: (x["pe"] * x["pb"], f'{x["pe"] * x["pb"]:.1f}'), "ey": lambda: (100 / x["pe"], f'{100 / x["pe"]:.1f}%'), "mc": lambda: (x["mc"], A.yi(x["mc"])),
        "r1y": lambda: (x["r1y"], A.pc(x["r1y"])), "gq": lambda: (x["g_q"], A.pc(x["g_q"])), "revq": lambda: (x["rev_q"], A.pc(x["rev_q"])),
        "peg": lambda: (x["peg"], f'{x["peg"]:.2f}'), "pep": lambda: (x["pep"], f'{x["pep"]:.0f}%'), "vol": lambda: (x["vol"], f'{x["vol"]:.1f}%'),
    }[k]()
    return v, t if v is not None else "—", A.cls(v) if k == "r1y" else ""


_HIST = {}
NEW = "<em>新进</em>"


def spark(c, r1y):
    """The last year of weekly closes as a small line, from the stock's own page."""
    if c not in _HIST:
        h = A.old_hist(c)
        _HIST[c] = [p for p in (h or {}).get("p", [])[-53:] if p]
    p = _HIST[c]
    if len(p) < 8:
        return ""
    q = p[::-2][::-1]
    lo, hi = min(q), max(q)
    d = "L".join(f"{i * 100 / (len(q) - 1):.0f} {25 - (v - lo) / ((hi - lo) or 1) * 22:.0f}" for i, v in enumerate(q))
    return f'<svg class="{A.cls(p[-1] / p[0] - 1)}" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><path d="M{d}"/></svg>'


def industry(x):
    return re.sub("[ⅡⅢ]$", "", x["ind"])


def md(d):
    return f"{int(d[5:7])}月{int(d[8:])}日"


def moved(key, day):
    """What came in and what left on the newest day, as a sentence for the opening."""
    came, left = (day[b].get(key, []) for b in ("in", "out"))
    if not came and not left:
        return f"和 {md(day['p'])}相比，名单没有变化。"

    def say(verb, xs):
        return f"{verb} {len(xs)} 只（{'、'.join(r[1] for r in xs[:3])}{'等' if len(xs) > 3 else ''}）" if xs else f"没有{verb}"
    return f"和 {md(day['p'])}相比，{say('新进', came)}，{say('调出', left)}。"


def change(key, days):
    """The section on what changed: one panel per trading day, the newest open."""
    days = [d for d in days if key in d["in"]]
    if not days:
        return ""

    def col(cap, xs, c):
        li = ""
        for code, name, why in xs:
            t = f"<b>{esc(name)}</b>"
            t = f'<a href="{BASE}{code}.html">{t}</a>' if os.path.exists(os.path.join(ROOT, "zh", "a-share", "stock", f"{code}.html")) else t
            li += f"<li>{t}<span>{esc(why)}</span></li>"
        return f'<div class="{c}"><h3>{cap}<b class="n">{len(xs)}</b></h3>' + (f"<ul>{li}</ul>" if xs else "<p>没有</p>") + "</div>"
    btn = pan = ""
    for i, d in enumerate(days):
        a, b = d["in"][key], d["out"].get(key, [])
        n = " ".join(filter(None, (f"+{len(a)}" if a else "", f"−{len(b)}" if b else ""))) or "0"
        btn += f'<button type="button"{" class=on" if i == 0 else ""} data-v="{i}">{d["d"][5:]}<span class="n">{n}</span></button>'
        if a or b:
            body = f'<div class="io">{col("新进", a, "i")}{col("调出", b, "o")}</div>'
        else:
            last = next((x for x in days[i + 1:] if x["in"][key] or x["out"].get(key)), None)
            body = f'<p class="none">{md(d["d"])}名单没有变化' + (f"，上一次变动是 {md(last['d'])}。" if last else "。") + "</p>"
        pan += f'<div class="pn"{" hidden" if i else ""}>{body}</div>'
    return (f'<section class="chg" id="chg"><div class="hd"><div><h2>名单变动</h2><p class="sub">每天和前一个交易日比，写着是哪一项条件变了。</p></div>'
            f'<div class="sg" id="dy">{btn}</div></div>{pan}</section>')


def table(rows, cols, new=()):
    if not rows:
        return '<p class="none">今天没有符合条件的股票。</p>'
    x0, bar = rows[0], cols[0]
    top = max(value(bar, x)[0] or 0 for x in rows) or 1

    def name(k):
        if k in ("roe0", "roe1", "roe2"):
            return f'{int(x0["yr"]) - int(k[-1])} ROE'
        return COLS[k]
    th = "".join(f'<th{" class=k" if k == bar else ""}><button type="button">{name(k)}</button></th>' for k in cols if k != "r1y")
    out = f'<thead><tr><th>#</th><th>公司</th>{th}<th class="s">近一年走势</th><th><button type="button">{COLS["r1y"]}</button></th></tr></thead><tbody>'
    for i, x in enumerate(rows, 1):
        tds = ""
        for k in cols:
            if k == "r1y":
                tds += f'<td class="s">{spark(x["c"], x["r1y"])}</td>'
            v, t, c = value(k, x)
            num = "" if v is None else f"{v:.4g}" if abs(v) < 1e6 else f"{v:.0f}"
            if k == bar:
                tds += f'<td class="k" data-v="{num}"><i style="width:{max(v or 0, 0) / top * 100:.0f}%"></i><b>{t}</b></td>'
            else:
                tds += f'<td data-v="{num}"{f" class={c}" if c else ""}>{t}</td>'
        out += (f'<tr data-i="{esc(industry(x))}"><td>{i}</td><td><a href="{BASE}{x["c"]}.html"><b>{esc(x["n"])}{NEW if x["c"] in new else ""}</b><small>{x["c"]}　{esc(industry(x))}</small></a></td>{tds}</tr>')
    return f'<div class="tw"><table id="ls">{out}</tbody></table></div>'


# ---------------------------------------------------------------- the answer at the top
# Assistants and search engines quote the opening of a page, so it states the result in
# full: date, how many of how many, the leaders. The conditions follow as the funnel.
LEAD = {  # key: (what puts a stock first, its value, value format)
    "gaoxi": ("股息率最高", lambda x: x["dy"], "{:.2f}%"), "roe": ("三年平均 ROE 最高", lambda x: sum(x["roe"]) / 3, "{:.1f}%"), "mofa": ("综合名次最靠前", None, ""),
    "graham": ("市盈率 × 市净率最低", lambda x: x["pe"] * x["pb"], "{:.1f}"), "peg": ("PEG 最低", lambda x: x["peg"], "{:.2f}"),
    "diwei": ("市盈率分位最低", lambda x: x["pep"], "{:.0f}%"), "hldb": ("波动最小", lambda x: x["vol"], "{:.1f}%"),
}
QNAME = {"03-31": "一季报", "06-30": "中报", "09-30": "三季报", "12-31": "年报"}


def summary(s, rows, F, asof, steps):
    """(opening sentences, meta description)"""
    key, full, rules = s[0], s[2], s[4]
    n, pool = len(rows), len(F)
    by, val, fmt = LEAD[key]
    if key in LAST:
        first = f"截至 {asof} 收盘，{pool:,} 只 A股中有 {steps[-2][1]:,} 只满足“{full}”的基本条件，本页列出排名最靠前的 {n} 只。"
    else:
        first = f"截至 {asof} 收盘，{pool:,} 只 A股中有 {n} 只符合“{full}”的全部条件，占 {n / pool * 100:.1f}%。"
    lede = first + f"筛选条件：{'；'.join(rules.split(' · '))}。"
    low = [x for x in rows if x["pep"] is not None and x["pep"] <= 5] if key == "diwei" else []
    if len(low) >= 3:  # many tie at the very bottom, so name the biggest instead
        big = sorted(low, key=lambda x: -(x["mc"] or 0))[:3]
        first += f"其中 {len(low)} 只的市盈率分位在 5% 以内，市值最大的三只是" + "、".join(x["n"] for x in big) + "。"
    elif n >= 3:
        first += f"{by}的三只是" + "、".join(x["n"] + (f"（{fmt.format(val(x))}）" if val else "") for x in rows[:3]) + "。"
    return first, lede


def versus(rows, F):
    """Median of the picked stocks next to the median of the whole pool."""
    out = ""
    for name, fn, fmt in (("股息率", lambda x: x["dy"], "{:.2f}%"), ("市盈率", _pe, "{:.1f}"), ("最近年报 ROE", lambda x: x["roe"][0], "{:.1f}%"),
                          ("近 1 年涨跌", lambda x: x["r1y"], "{:+.1f}%")):
        a, b = ([v for v in map(fn, xs) if v is not None] for xs in (rows, F))
        if a and b:
            a, b = (fmt.format(statistics.median(v)).replace("-", "−") for v in (a, b))
            out += f'<tr><th>{name}</th><td class="n">{a}</td><td class="n">{b}</td></tr>'
    return f'<table class="vs"><thead><tr><td></td><td>入选</td><td>全部</td></tr></thead><tbody>{out}</tbody></table>'


# ---------------------------------------------------------------- pages
def tabs(cur, counts):
    return ('<nav class="sg st" aria-label="选股策略">' + f'<a href="{BASE}"{"" if cur else " class=on aria-current=page"}>全部个股</a>'
            + "".join(f'<a href="{BASE}{s[0]}.html"{" class=on aria-current=page" if s[0] == cur else ""}>{s[1]}<span class="n">{counts.get(s[0], 0)}</span></a>' for s in STRATS) + "</nav>")


def cards(d):
    """The strategies on the list page (stocks.css): count, name, conditions and the top three names."""
    out = '<section class="light" id="strategies"><div class="stg"><div><h2>七个选股策略</h2><p>经典方法的简化版，每个交易日用最新数据重选一遍。</p></div>'
    for s in STRATS:
        top = d.get("top", {}).get(s[0], [])
        up, dn = d.get("chg", {}).get(s[0], (0, 0))
        mv = " ".join(filter(None, (f"新进 {up}" if up else "", f"调出 {dn}" if dn else "")))
        out += (f'<a href="{BASE}{s[0]}.html"><b>{d["counts"].get(s[0], 0)}<small>只</small>{f'<small style="display:inline-block;margin-left:1px;letter-spacing:-.02em">{mv}</small>' if mv else ""}</b><h3>{s[2]}</h3>'
                f'<p>{esc(s[4])}</p><p class="ex">{esc("、".join(top[:3]) if top else "今天没有符合条件的股票")}</p></a>')
    return out + "</div></section>"


US_DIV = ('<p class="nt">想用基金拿分红，可以对比几只美股红利 ETF：<a style="color:var(--sky)" href="/zh/etf/SCHD.html">SCHD</a> 买高分红公司，'
          '<a style="color:var(--sky)" href="/zh/etf/JEPI.html">JEPI</a>、<a style="color:var(--sky)" href="/zh/etf/JEPQ.html">JEPQ</a>、<a style="color:var(--sky)" href="/zh/etf/SPYI.html">SPYI</a>、<a style="color:var(--sky)" href="/zh/etf/QQQI.html">QQQI</a> 靠卖期权增加现金流，'
          '费率、分配率和历史回测都在<a style="color:var(--sky)" href="/zh/etf/">精选 ETF</a> 里。</p>')


def page(s, rows, counts, asof, F, days=()):
    key, _short, full, _f, _rules, cols, how, warn = s
    path = f"{BASE}{key}.html"
    n, pool = len(rows), len(F)
    steps = funnel(s, rows, F)
    first, lede = summary(s, rows, F, asof, steps)
    today = days[0] if days and days[0]["d"] == asof and key in days[0]["in"] else None
    if today:
        first += moved(key, today)
    title = f"A股{full}选股：今日 {n} 只，每个交易日更新 | 珍兴资本"
    m, pts = MAP[key], points(key, rows, F)
    q = statistics.mode(x["q"] for x in F)
    ind = {}
    for x in rows:
        ind[industry(x)] = ind.get(industry(x), 0) + 1
    ind.pop("", None)
    ind = sorted(ind.items(), key=lambda t: -t[1])

    b = ('<main class="scn"><header class="fh"><div class="bc"><a href="/zh/">首页</a> <span>/</span> <a href="/zh/a-share/">A股</a> <span>/</span> '
         f'<a href="{BASE}">A股个股</a> <span>/</span> <span>{esc(full)}</span></div>'
         f'<div class="ht"><div><h1>{esc(full)}</h1><p class="sub">{esc(first)}</p></div>'
         f'<p class="big"><b class="n">{n}</b><span>只入选<br>{pool:,} 只里选出</span></p></div>{tabs(key, counts)}</header>')
    b += change(key, days)
    b += (f'<section class="mp"><div class="lgd"><span><i class="p1"></i>入选</span><span><i class="p0"></i>没入选</span>'
          f'<span>圆越大，市值越大</span></div><div id="mp" role="img" aria-label="{esc(m["xl"])}与{esc(m["yl"])}散点图，{pool} 只股票中 {n} 只入选"><canvas></canvas></div>'
          f'<p class="nt">每个圆是一只股票，点圆看数据和个股页。没入选又超出坐标范围的不画，超出范围的入选股画在边上。</p></section>')
    rowsf = "".join(f'<li{" class=z" if i == len(steps) - 1 else ""}><span>{esc(t)}</span><i style="width:{max(c / pool * 100, .4):.1f}%"></i><b class="n">{c:,}</b></li>'
                    for i, (t, c) in enumerate(steps))
    b += (f'<section class="fn"><div><h2>{pool:,} 只怎么剩下 {n} 只</h2><p class="sub">条件从上到下逐条加上，右边是还剩几只。</p><ol>{rowsf}</ol></div>'
          f'<div class="hw"><h3>怎么用</h3><p>{esc(how)}</p><h3>要注意</h3><p>{esc(warn)}</p></div></section>')
    if rows:
        mx = ind[0][1] if ind else 1
        bars = "".join(f'<div><span>{esc(k)}</span><i style="width:{c / mx * 100:.0f}%"></i><b class="n">{c}</b></div>' for k, c in ind[:8])
        rest = len(ind) - 8
        b += (f'<section class="light cmp"><div><h2>入选股和全部比</h2><p class="sub">都是中位数，一半公司比它高，一半比它低。</p>{versus(rows, F)}</div>'
              f'<div><h2>集中在哪些行业</h2><p class="sub">{f"最多的 8 个行业，另有 {rest} 个行业没列出。" if rest > 0 else "入选公司的行业分布。"}</p><div class="ib">{bars}</div></div></section>')
    chips = "".join(f'<button type="button" data-v="{esc(k)}">{esc(k)} {c}</button>' for k, c in ind[:7] if c > 1)
    b += (f'<section class="lst"><div class="hd"><div><h2>入选名单</h2><p class="sub">{LEAD[key][0]}的排在前面，点表头可以换排序。</p></div>'
          + (f'<div class="sg" id="ig"><button type="button" class="on" data-v="">全部 {n}</button>{chips}</div>' if chips else "") + f'</div>{table(rows, cols, {r[0] for r in today["in"][key]} if today else ())}'
          '<button type="button" class="more" id="more" hidden></button>'
          f'<p class="nt">按 {asof} 收盘价计算，财报多数已更新到 {q[:4]} 年{QNAME.get(q[5:], "")}，数据来自东方财富数据中心，每个交易日收盘后重算。'
          '股票池是市值前 1,000 的 A股，加上有可转债或近期有解禁的公司，剔除 ST 和退市整理股。'
          '股息率 = 最近一个年报的现金分红方案加上之后公布的中期分红，除以最新收盘价。ROE 为加权平均净资产收益率；最新年化 ROE 把季报的累计 ROE 按月份折成全年。'
          '净利增速为归母净利润同比。市盈率分位、近 1 年涨跌和波动率按每周收盘计算。</p>'
          '<p class="nt">筛选条件是经典方法的简化版，只是候选名单，不构成投资建议；交易前请以公司公告和交易所行情为准。</p>'
          + (US_DIV if key in ("gaoxi", "hldb") else "") + '</section></main>')
    ld = seo.ld({"@type": "Dataset", "name": f"A股{full}选股", "description": lede, "url": DOMAIN + path},
                [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("A股个股", BASE), (full, path)], (), asof)
    data = {k: v for k, v in m.items() if k not in ("x", "y")}
    if key == "hldb" and rows:  # the cut is a rank, so the edge of the area moves with the day
        cut = round(max(x["vol"] for x in rows), 1)
        data.update(zone=[[0, 3], [cut, 3], [cut, None], [0, None]], th=m["th"] + [["x", cut, f"第 {n} 名 {cut:.1f}%"]])
    # A-share pages are Chinese only; the EN toggle goes to the English A-share hub.
    zx_ui.page("zh", title, lede[:150], path, b, "screen", dict(data, p=pts), current="/a-share/stock/", ld=ld, other="/a-share/")


def patch_list(counts, d):
    """Refresh the strategy bar on the list page without rebuilding it."""
    f = os.path.join(ROOT, "zh", "a-share", "stock", "index.html")
    if not os.path.exists(f):
        return
    s = open(f, encoding="utf-8").read()
    new = s
    for mark, block in (("screens", cards(d)), ("tabs", tabs("", counts))):
        new = re.sub(f"<!--{mark}-->.*?<!--/{mark}-->", lambda _m: f"<!--{mark}-->{block}<!--/{mark}-->", new, flags=re.S)
    if new != s:
        open(f, "w", encoding="utf-8").write(new)


def sitemap():
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    add = []
    for st in STRATS:
        loc = f"{DOMAIN}{BASE}{st[0]}.html"
        if loc not in s:
            add.append(f"  <url><loc>{loc}</loc><changefreq>daily</changefreq><priority>0.8</priority></url>")
    if add:
        s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
        open(p, "w", encoding="utf-8").write(s)


def build(asof, F, F0=None, d0=None):
    """F0, d0: the factors and trading day of the run before, for the reasons behind each change."""
    res = {s[0]: s[3](F) for s in STRATS}
    counts = {k: len(v) for k, v in res.items()}
    st = a_picks.update(PICKS, asof, {k: [x["c"] for x in v] for k, v in res.items()}, F, F0, d0, STEPS, RANKED)
    days = st["days"]
    d = dict(asof=asof, counts=counts, top={k: [x["n"] for x in v[:3]] for k, v in res.items()})
    if days and days[0]["d"] == asof:
        d["chg"] = {k: [len(days[0]["in"].get(k, [])), len(days[0]["out"].get(k, []))] for k in counts}
    for s in STRATS:
        page(s, res[s[0]], counts, asof, F, days)
    return res, d


def run(asof, V, R, codes, today, write_list=False, F=None):
    F = F or factors(asof, V, R, codes, today)
    if len(F) < 500:
        raise RuntimeError(f"only {len(F)} stocks with data; keeping the old screens")
    try:
        old = json.load(open(DATA, encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    res, d = build(asof, F, old.get("factors"), old.get("asof"))
    d["factors"] = F
    d["fetched_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    json.dump(d, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    if write_list:
        patch_list(d["counts"], d)
    sitemap()
    print(f"A-share screens ({asof}, {len(F)} stocks): " + ", ".join(f"{s[1]} {d['counts'][s[0]]}" for s in STRATS))


def main():
    """Standalone run (normally gen_a_stocks.py calls run() with its own downloads)."""
    g.OUT = ROOT
    today = datetime.datetime.now(A.CN).date()
    if "--offline" in sys.argv:
        d = json.load(open(DATA, encoding="utf-8"))
        res, d2 = build(d["asof"], d["factors"])
        patch_list(d2["counts"], d2)
        return
    codes = json.load(open(STOCKS, encoding="utf-8"))["codes"]
    asof, V = A.latest_valuation()
    A.log(f"valuation {asof}: {len(V)} stocks")
    R = A.results(periods(today))
    A.log(f"results for {len(R)} stocks")
    run(asof, V, R, codes, today, write_list=True)


if __name__ == "__main__":
    main()
