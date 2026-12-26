# -*- coding: utf-8 -*-
"""/quant/ and /zh/quant/: 36 well-known trading rules against simply holding, in five markets, and a factor mixer.

    python scripts/quant_data.py    refreshes data/quant/ (rules, costs and price sources are described there)
    python scripts/gen_quant.py     writes the two pages (offline)

data/quant/page.json is written into the page; the curves (us, cn, hk, cr, au, f .json) load when they are looked at.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_quant"]
import gen_home as gh  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/quant/"

# id: school, Chinese name, Chinese rule, English name, English rule
RULES = {
    "sp200": ("trend", "标普 200 日线", "标普 500 收盘在 200 日均线上方就满仓，跌破就空仓。每天看一次。",
              "S&P 200-day line", "Fully in when the S&P 500 closes above its 200-day average, in cash when it closes below. Checked daily."),
    "score": ("trend", "纳指三条均线", "纳指 100 每站上 50、150、200 日均线中的一条，就持有三分之一。每天看一次。",
              "Nasdaq three averages", "Hold a third of the money in the Nasdaq-100 for each of the 50, 150 and 200-day averages it is above. Checked daily."),
    "vol": ("risk", "纳指控波动", "最近 20 天波动越大，拿得越少，目标是一年 15% 的波动，最多满仓。每天看一次。",
            "Nasdaq volatility target", "The more it swung over the last 20 days, the less is held. Aims for 15% a year, never more than fully in. Checked daily."),
    "sector": ("rot", "行业轮动", "标普九大行业里，过去 12 个月涨得最多的 3 个各拿三分之一。每月底换一次。",
               "Sector rotation", "A third each in the 3 of nine S&P sectors that rose most over 12 months. Changed at month end."),
    "dual": ("rot", "双动量", "比过去 12 个月的涨幅：股票赢了现金，就拿标普 500 和海外股票里更强的那个；输了就换成中期国债。每月底看一次。",
             "Dual momentum", "If the S&P 500 beat cash over 12 months, hold the stronger of US and foreign stocks; if not, intermediate Treasuries. Checked at month end."),
    "gtaa": ("mix", "五类资产看均线", "美股、海外股票、中期国债、房地产、大宗商品各占 20%，月底低于 10 个月均线的那一份换成现金。",
             "Five-asset averages", "20% each in US stocks, foreign stocks, Treasuries, real estate and commodities. A part below its 10-month average at month end goes to cash."),
    "four": ("mix", "股债金看均线", "标普、纳指、黄金、长期国债各占 25%，月底低于 10 个月均线的那一份换成现金。",
             "Four-asset averages", "25% each in the S&P 500, Nasdaq-100, gold and long Treasuries. A part below its 10-month average at month end goes to cash."),
    "rsi": ("rev", "超跌反弹", "标普在 200 日均线上方，而且两日 RSI 跌到 10 以下时买入，站回 5 日均线就卖。",
            "Buy the dip", "Buy when the S&P 500 is above its 200-day average and its 2-day RSI is under 10; sell once it is back above the 5-day average."),
    "c250": ("trend", "沪深 300 年线", "沪深 300 收盘在 250 日均线（年线）上方就满仓，跌破就空仓。每天看一次。",
             "CSI 300 250-day line", "Fully in when the CSI 300 closes above its 250-day average, in cash when it closes below. Checked daily."),
    "cvol": ("risk", "沪深 300 控波动", "最近 20 天波动越大，拿得越少，目标是一年 15% 的波动，最多满仓。每天看一次。",
             "CSI 300 volatility target", "The more it swung over the last 20 days, the less is held. Aims for 15% a year, never more than fully in. Checked daily."),
    "c28": ("rot", "大小盘轮动", "俗称二八轮动：每周最后一个交易日比较沪深 300 和中证 500 近 20 个交易日的涨幅，拿更强的；两个都在跌就换成国债 ETF。",
            "Large or small caps", "Each week, hold the stronger of the CSI 300 and CSI 500 over 20 sessions; if both fell, a government bond ETF."),
    "cetf": ("rot", "四只 ETF 动量", "每周在沪深 300、创业板、纳指 100、黄金四只 ETF 里，拿近 20 个交易日涨得最多的一只；都在跌就空仓。",
             "Four-ETF momentum", "Each week, hold whichever of the CSI 300, ChiNext, Nasdaq-100 and gold ETFs rose most over 20 sessions; cash if all fell."),
    "ctur": ("trend", "创业板海龟突破", "创业板 ETF 创 20 日新高就买入，创 10 日新低就卖出。只做多，不加仓。",
             "ChiNext Turtle breakout", "Buy the ChiNext ETF at a 20-day high, sell at a 10-day low. Long only, no adding."),
    "cwin": ("cal", "只拿冬半年", "每年 11 月到次年 4 月拿沪深 300，5 月到 10 月空仓。就是常说的“五穷六绝”。",
             "Winter half only", "Hold the CSI 300 from November to April and cash from May to October: “sell in May”."),
    "c4": ("mix", "股债金看均线", "沪深 300、纳指 100、黄金、国债四只 ETF 各占 25%，月底低于 10 个月均线的那一份换成现金。",
           "Four-asset averages", "25% each in CSI 300, Nasdaq-100, gold and government bond ETFs. A part below its 10-month average at month end goes to cash."),
    "h200": ("trend", "恒指 200 日线", "恒生指数收盘在 200 日均线上方就满仓，跌破就空仓。每天看一次。",
             "Hang Seng 200-day line", "Fully in when the Hang Seng closes above its 200-day average, in cash when it closes below. Checked daily."),
    "hvol": ("risk", "恒指控波动", "最近 20 天波动越大，拿得越少，目标是一年 15% 的波动，最多满仓。每天看一次。",
             "Hang Seng volatility target", "The more it swung over the last 20 days, the less is held. Aims for 15% a year, never more than fully in. Checked daily."),
    "htur": ("trend", "恒指海龟突破", "创 20 日新高就买入，创 10 日新低就卖出。只做多，不加仓。",
             "Hang Seng Turtle breakout", "Buy at a 20-day high, sell at a 10-day low. Long only, no adding."),
    "hrsi": ("rev", "恒指超跌反弹", "恒指在 200 日均线上方，而且两日 RSI 跌到 10 以下时买入，站回 5 日均线就卖。",
             "Hang Seng buy the dip", "Buy when it is above its 200-day average and its 2-day RSI is under 10; sell once it is back above the 5-day average."),
    "hus": ("rot", "港美轮动", "每月底比较恒生指数和标普 500 过去一年的涨幅，拿更强的；两个都在跌就换成美国中期国债。",
            "Hong Kong or US", "At month end, hold the stronger of the Hang Seng and S&P 500 over the past year; if both fell, intermediate US Treasuries."),
    "h4": ("mix", "港美债金看均线", "恒生指数、标普 500、黄金、美国长期国债各占 25%，月底低于 10 个月均线的那一份换成现金。",
           "HK–US four-asset averages", "25% each in the Hang Seng, S&P 500, gold and long Treasuries. A part below its 10-month average at month end goes to cash."),
    "htec": ("trend", "恒生科技 200 日线", "恒生科技 ETF 收盘在 200 日均线上方就满仓，跌破就空仓。2020 年才上市，历史短。",
             "Hang Seng Tech 200-day line", "Fully in when the Hang Seng Tech ETF closes above its 200-day average, in cash when below. Listed in 2020, so the history is short."),
    "b200": ("trend", "比特币 200 日线", "收盘在 200 日均线上方就满仓，跌破就空仓。每天看一次。",
             "Bitcoin 200-day line", "Fully in when bitcoin closes above its 200-day average, in cash when it closes below. Checked daily."),
    "b20w": ("trend", "比特币 20 周均线", "周日收盘在 20 周均线上方就满仓，跌破就空仓。每周看一次。",
             "Bitcoin 20-week line", "Fully in when Sunday's close is above the 20-week average, in cash when below. Checked weekly."),
    "turtle": ("trend", "海龟突破", "创 20 天新高就买入，创 10 天新低就卖出。只做多，不加仓。",
               "Turtle breakout", "Buy at a 20-day high, sell at a 10-day low. Long only, no adding."),
    "vote": ("trend", "四个周期投票", "现价比 30、60、120、200 天前高，各算一票，一票拿四分之一仓位。每天看一次。",
             "Four-period vote", "Being above the price of 30, 60, 120 and 200 days ago is one vote each; each vote holds a quarter. Checked daily."),
    "bvol": ("risk", "比特币控波动", "最近 30 天波动越大，拿得越少，目标是一年 40% 的波动，最多满仓。每天看一次。",
             "Bitcoin volatility target", "The more it swung over the last 30 days, the less is held. Aims for 40% a year, never more than fully in. Checked daily."),
    "rot": ("rot", "比特币以太坊轮动", "每周日比较过去 9 周的涨幅，拿更强的那个；两个都在跌就空仓。2018 年起。",
            "Bitcoin or ether", "Every Sunday, hold the stronger of the two over nine weeks; cash if both fell. From 2018."),
    "g200": ("trend", "黄金 200 日线", "黄金 ETF 收盘在 200 日均线上方就满仓，跌破就空仓。每天看一次。",
             "Gold 200-day line", "Fully in when the gold ETF closes above its 200-day average, in cash when it closes below. Checked daily."),
    "g10m": ("trend", "黄金 10 月线", "每月底看一次，黄金在 10 个月均线上方就满仓，跌破就空仓。比每天看少动很多次。",
             "Gold 10-month line", "Checked only at month end: fully in above the 10-month average, in cash below. Far fewer trades than the daily rule."),
    "gtur": ("trend", "黄金海龟突破", "创 20 日新高就买入，创 10 日新低就卖出。只做多，不加仓。",
             "Gold Turtle breakout", "Buy at a 20-day high, sell at a 10-day low. Long only, no adding."),
    "gsil": ("rot", "金银轮动", "每月底比较黄金和白银过去一年的涨幅，拿更强的；两个都在跌就换成中期国债。",
             "Gold or silver", "At month end, hold the stronger of gold and silver over the past year; if both fell, intermediate Treasuries."),
    "gspy": ("rot", "黄金美股轮动", "每月底比较黄金和标普 500 过去一年的涨幅，拿更强的；两个都在跌就换成中期国债。",
             "Gold or stocks", "At month end, hold the stronger of gold and the S&P 500 over the past year; if both fell, intermediate Treasuries."),
    "grsi": ("rev", "黄金超跌反弹", "黄金在 200 日均线上方，而且两日 RSI 跌到 10 以下时买入，站回 5 日均线就卖。",
             "Gold buy the dip", "Buy when gold is above its 200-day average and its 2-day RSI is under 10; sell once it is back above the 5-day average."),
    "gvol": ("risk", "黄金控波动", "最近 20 天波动越大，拿得越少，目标是一年 15% 的波动，最多满仓。每天看一次。",
             "Gold volatility target", "The more it swung over the last 20 days, the less is held. Aims for 15% a year, never more than fully in. Checked daily."),
    "gperm": ("mix", "永久组合", "标普 500、长期国债、黄金、现金各占 25%，一直这样拿着，不择时。",
              "Permanent portfolio", "25% each in the S&P 500, long Treasuries, gold and cash, held all the time with no timing."),
}
SCHOOLS = {"trend": ("趋势跟踪", "涨起来就拿，跌破就走", "Trend following", "In while it rises, out when it breaks"),
           "rot": ("动量轮动", "谁最近强就拿谁", "Rotation", "Hold whatever has been strongest"),
           "rev": ("均值回归", "跌多了买，反弹就卖", "Mean reversion", "Buy the drop, sell the bounce"),
           "risk": ("风险控制", "波动大就少拿", "Risk control", "Hold less when it swings more"),
           "mix": ("资产配置", "股票、债券、黄金分散拿", "Allocation", "Stocks, bonds and gold together"),
           "cal": ("日历效应", "按月份买卖", "Calendar", "Trade by the month")}
MARKETS = {"us": ("美股", "US stocks"), "cn": ("A股", "A-shares"), "hk": ("港股", "Hong Kong"), "cr": ("加密", "Crypto"), "au": ("黄金", "Gold")}
NAMES = {"SPY": ("标普 500", "S&P 500"), "QQQ": ("纳指 100", "Nasdaq-100"), "BTC": ("比特币", "Bitcoin"), "ETH": ("以太坊", "Ether"),
         "EFA": ("海外股票", "Foreign stocks"), "IEF": ("中期国债", "Treasuries 7–10y"), "TLT": ("长期国债", "Treasuries 20y+"), "GLD": ("黄金", "Gold"),
         "VNQ": ("房地产", "Real estate"), "DBC": ("大宗商品", "Commodities"), "SLV": ("白银", "Silver"), "XLK": ("科技", "Technology"), "XLF": ("金融", "Financials"),
         "XLV": ("医疗", "Health care"), "XLE": ("能源", "Energy"), "XLI": ("工业", "Industrials"), "XLP": ("必需消费", "Staples"),
         "XLY": ("可选消费", "Discretionary"), "XLU": ("公用事业", "Utilities"), "XLB": ("材料", "Materials"), "CSI": ("沪深 300", "CSI 300"),
         "ZZ5": ("中证 500", "CSI 500"), "CYB": ("创业板", "ChiNext"), "CGB": ("中国国债", "China gov. bonds"), "GOLD": ("黄金", "Gold"),
         "NDX": ("纳指 100", "Nasdaq-100"), "HSI": ("恒生指数", "Hang Seng"), "HST": ("恒生科技", "Hang Seng Tech")}


def sg(v):
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.1f}"


def warnings(d, zh):
    """Two A-share rules look better than they are; say so while the figures still show it."""
    x, s, o = d["x"], d["s"], {}
    a, b = s["cetf"]["w"]["all"][0], s["c4"]["w"]["all"]
    if a - x["cetf60"] > 8:
        o["cetf"] = (f"这个成绩很不稳：把 20 日换成 60 日，年化就从 {a}% 掉到 {x['cetf60']}%。同期只拿纳指 100 ETF 也有 {x['ndx']}%。" if zh else
                     f"A fragile result: with 60 sessions instead of 20, {a}% a year becomes {x['cetf60']}%. The Nasdaq-100 ETF alone made {x['ndx']}%.")
    if x["eq4"][0] >= b[0]:
        o["c4"] = (f"规则没有加分：四只一直各拿 25%、不看均线，年化 {x['eq4'][0]}%，最多跌 {abs(x['eq4'][1])}%。" if zh else
                   f"The rule added nothing: 25% in each all the time, no averages, made {x['eq4'][0]}% a year and fell {abs(x['eq4'][1])}% at most.")
    return o


def holding(o, zh):
    i = 0 if zh else 1
    if not o:
        return "空仓" if zh else "Cash"
    n, k = [NAMES[x][i] for x in o], list(o.values())
    if len(o) == 1:
        return ("满仓 " if zh else "100% ") + n[0] if k[0] >= 99 else f"{k[0]}% {n[0]}"
    return f"{'、'.join(n)} 各 {k[0]}%" if zh else f"{k[0]}% each: {', '.join(n)}"


def seg(i, opts, on):
    return f'<div class="sg" id="{i}">' + "".join(f'<button type="button" data-v="{v}"{" class=on" if v == on else ""}>{t}</button>' for v, t in opts) + "</div>"


def body(d, zh):
    t = lambda a, b: a if zh else b  # noqa: E731
    i, home = (0, "/zh/") if zh else (1, "/")
    spans = [("10", t("十年", "10Y")), ("5", t("五年", "5Y")), ("3", t("三年", "3Y")), ("1", t("一年", "1Y")), ("y", t("今年", "YTD"))]
    us = [k for k in RULES if d["s"][k]["m"] == "us"]
    beat = sum(d["s"][k]["w"]["all"][0] > d["b"][d["s"][k]["b"]]["w"]["all"][0] + .05 for k in us)
    rows = "".join(f'<div class="r"><span><b>{esc(RULES[k][1 if zh else 3])}</b><br><small>{sg(d["s"][k]["w"]["all"][0])}%</small></span><span class="ph"><b>{esc(holding(d["s"][k]["now"], zh))}</b></span></div>' for k in us)
    # every rule in words, folded away: what search engines and careful readers want
    full = ""
    for m, names in MARKETS.items():
        full += f'<h3>{names[i]}</h3><dl>' + "".join(
            f'<div><dt>{esc(RULES[k][1 if zh else 3])}<em>{SCHOOLS[RULES[k][0]][0 if zh else 2]}</em></dt><dd>{esc(RULES[k][2 if zh else 4])} '
            + t(f'{d["asof"][m]} 收盘后：{esc(holding(d["s"][k]["now"], zh))}。', f'After the close of {d["asof"][m]}: {esc(holding(d["s"][k]["now"], zh))}.')
            + "</dd></div>" for k in RULES if d["s"][k]["m"] == m) + "</dl>"
    h1 = t("量化策略实测", "Quant Rules, Tested")
    return (
        f'<header class="qh"><div class="bc"><a href="{home}">{t("首页", "Home")}</a> <span>/</span> <span>{h1}</span></div><h1>{h1}</h1>'
        f'<p class="vd" id="vd">{t(f"2007 年以来，美股 <b>{len(us)}</b> 个经典规则里，<b>{beat}</b> 个跑赢一直持有。", f"Since 2007, <b>{beat}</b> of <b>{len(us)}</b> classic US rules beat simply holding.")}</p>'
        f'<div class="q2"><div id="mk">' + "".join(f'<button type="button" data-v="{k}"><b>{v[i]}</b></button>' for k, v in MARKETS.items())
        + f'</div><div class="ctl">{seg("wn", [("all", t("2007 年起", "Since 2007")), *spans], "all")}<span id="s1"></span></div></div>'
        '<div class="sc"><div id="sc"></div><span id="sn"></span></div><div class="mp" id="mp"></div></header>'
        f'<section class="bd" id="bd"><div class="hd"><div><h2 id="nh">{t("按规则，今天该持有什么", "What each rule holds today")}</h2><p class="sub" id="ns"></p></div><span id="s2"></span></div>'
        f'<div class="tw"><div class="ls" id="ls">{rows}</div><div class="dt" id="dt"></div></div></section>'
        '<section class="light gx"><div class="hd"><div><h2 id="gh"></h2><p class="sub" id="gs"></p></div><span id="s5"></span></div><div class="gw" tabindex="0"><table id="gt"></table></div></section>'
        f'<section class="fz" id="factor"><div class="hd"><div><h2>{t("多因子，自己勾", "Mix your own factors")}</h2><p class="sub">'
        + t("按某个特点挑出一篮子美股，就是一个因子。这里每个因子用一只美股 ETF 代表，勾一个或几个，和标普 500 比。",
            "A factor is a basket of stocks picked for one trait. Each is stood in for by one US ETF here. Tick one or more and compare with the S&P 500.")
        + '</p></div><span id="s3"></span></div><div class="fc" id="fc"></div><div class="fo">'
        + seg("fm", [("e", t("勾中的平均拿", "Equal parts")), ("t", t("只拿最强的一个", "Only the strongest"))], "e") + seg("fw", [("all", t("2014 年起", "Since 2014")), *spans], "all")
        + '</div><div class="f2"><div class="fx n" id="fv"></div><div><div class="lg" id="fg"></div><div class="cv" id="fx"></div></div></div><p class="fr" id="fr"></p>'
        f'<div class="hd q3"><div><h3 id="qh"></h3><p class="sub">{t("每列是一年，从上到下按当年涨跌排。", "Each column is a year, best at the top.")}</p></div><span id="s4"></span></div><div class="fq" id="fq"></div></section>'
        f'<section class="lk"><details><summary>{t(f"{len(RULES)} 条规则的完整写法", f"All {len(RULES)} rules in words")}</summary>{full}</details><p>'
        + t("规则都用最常见的参数，没有为了好看去调。收盘后出信号，下一个交易日收盘成交；每次交易美股、A股和黄金扣 0.05%，港股和加密扣 0.1%。股票都用含分红的价格；美股和黄金空仓的钱按短期国债计息，其他市场不计息；没有算税和汇率。平均仓位不含国债。因子用 MTUM、VLUE、QUAL、USMV 四只 ETF，“最强”看过去半年涨幅，每月底调一次。每个策略只和它自己做的那个指数比。上线后的实测按当天公布的仓位逐日累计，只往后加，不回头改。过去的表现不代表以后，仅供参考，不构成投资建议。",
            "Rules use their textbook settings, not tuned to look good. Signals come at the close and trade at the next session's close; each trade costs 0.05% for US stocks, A-shares and gold, 0.1% for Hong Kong and crypto. Stock prices include dividends; idle cash in the US and gold rules earns the T-bill rate, elsewhere nothing; taxes and currency moves are left out. Average position excludes bonds. Factors are the ETFs MTUM, VLUE, QUAL and USMV; “strongest” means over the past half year, changed at month end. Each rule is compared only with the index it trades. The record since launch follows the positions published each day and is never revised. Past results do not predict future ones. For information only, not investment advice.")
        + "</p></section>")


def build(d, lang):
    zh, path = lang == "zh", ("/zh" if lang == "zh" else "") + URL
    warn = warnings(d, zh)
    a, b = (1, 2) if zh else (3, 4)
    data = dict(d, t={k: [v[a], v[b], *([warn[k]] if k in warn else [])] for k, v in RULES.items()}, g={k: v[0] for k, v in RULES.items()},
                sc={k: v[:2] if zh else v[2:] for k, v in SCHOOLS.items()}, order=list(RULES), mk={k: v[0 if zh else 1] for k, v in MARKETS.items()},
                n={k: v[0 if zh else 1] for k, v in NAMES.items()}, v="".join(x[5:].replace("-", "") for x in d["asof"].values()))
    title = "量化策略实测：美股、A股、港股、比特币、黄金，今天该持有什么 | 珍兴资本" if zh else "Quant Rules Tested: Stocks, Bitcoin and Gold | ZX Capital"
    desc = (f"{len(RULES)} 个经典量化规则（均线、动量轮动、海龟突破、控波动、资产配置）在美股、A股、港股、比特币和黄金的回测，和一直持有比收益与最大回撤，每天更新今天的仓位，还能自己组合多因子。" if zh else
            f"{len(RULES)} classic quant rules (moving averages, momentum rotation, Turtle breakout, volatility targeting, allocation) backtested on US, A-share and Hong Kong stocks, bitcoin and gold against simply holding, with today's positions and a factor mixer.")
    crumbs = [("首页" if zh else "Home", "/zh/" if zh else "/"), ("量化策略实测" if zh else "Quant Rules, Tested", path)]
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList",
          "itemListElement": [{"@type": "ListItem", "position": n, "name": x, "item": DOMAIN + u} for n, (x, u) in enumerate(crumbs, 1)]}
    zx_ui.page(lang, title, desc, path, body(d, zh), "quant", data, current=URL, ld=ld)


if __name__ == "__main__":
    g.OUT = ROOT
    with open(os.path.join(ROOT, "data", "quant", "page.json"), encoding="utf-8") as f:
        D = json.load(f)
    assert set(RULES) == set(D["s"])
    for lg in ("en", "zh"):
        build(D, lg)
    print("quant pages:", D["asof"])
