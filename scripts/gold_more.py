# -*- coding: utf-8 -*-
"""The gold section's deeper pages, in both languages, from data/gold_more.json (gold_data.py) and gold/data.json:
/gold/central-banks.html, history.html, positions.html, miners.html, convert.html. The shell is gen_btc.write, the
sums are gold_calc.py, the charts assets/zx/gold.js. entries() makes the rows on /gold/ that lead to the sub-pages.

    python scripts/gold_more.py
"""
import bisect
import datetime as dt
import html
import json
import os
import statistics as st

import gold_calc as gc
import gen_btc as gb
from gen_btc import cls, day, faq, pct, seg, tabs, tone

ROOT = gc.ROOT
esc = html.escape
KG_OZ = 31.1034768
ZH = dict(x.split(":") for x in (
    "AFG:阿富汗 ARE:阿联酋 ARG:阿根廷 AUS:澳大利亚 AUT:奥地利 AZE:阿塞拜疆 BEL:比利时 BGD:孟加拉国 BGR:保加利亚 BLR:白俄罗斯 BOL:玻利维亚 BRA:巴西 CAN:加拿大 CHE:瑞士 CHN:中国 COL:哥伦比亚 "
    "CYP:塞浦路斯 CZE:捷克 DEU:德国 DNK:丹麦 DZA:阿尔及利亚 ECU:厄瓜多尔 EGY:埃及 ESP:西班牙 ETH:埃塞俄比亚 FIN:芬兰 FRA:法国 GBR:英国 GEO:格鲁吉亚 GHA:加纳 GIN:几内亚 GRC:希腊 GTM:危地马拉 "
    "HUN:匈牙利 IDN:印尼 IND:印度 IRL:爱尔兰 IRQ:伊拉克 ITA:意大利 JOR:约旦 JPN:日本 KAZ:哈萨克斯坦 KGZ:吉尔吉斯斯坦 KHM:柬埔寨 KOR:韩国 KWT:科威特 LAO:老挝 LBN:黎巴嫩 LBY:利比亚 LKA:斯里兰卡 "
    "LTU:立陶宛 LVA:拉脱维亚 MAR:摩洛哥 MEX:墨西哥 MKD:北马其顿 MMR:缅甸 MNG:蒙古 MOZ:莫桑比克 MUS:毛里求斯 MYS:马来西亚 NGA:尼日利亚 NLD:荷兰 NOR:挪威 NPL:尼泊尔 OMN:阿曼 PAK:巴基斯坦 PER:秘鲁 "
    "PHL:菲律宾 POL:波兰 PRT:葡萄牙 PRY:巴拉圭 QAT:卡塔尔 ROU:罗马尼亚 RUS:俄罗斯 SAU:沙特 SGP:新加坡 SLV:萨尔瓦多 SRB:塞尔维亚 SUR:苏里南 SVK:斯洛伐克 SVN:斯洛文尼亚 SWE:瑞典 SYR:叙利亚 "
    "THA:泰国 TJK:塔吉克斯坦 TUN:突尼斯 TUR:土耳其 UKR:乌克兰 URY:乌拉圭 USA:美国 UZB:乌兹别克斯坦 VEN:委内瑞拉 ZAF:南非 ZWE:津巴布韦").split())
EN = {"EGY": "Egypt", "KGZ": "Kyrgyzstan", "KOR": "South Korea", "LAO": "Laos", "RUS": "Russia", "SVK": "Slovakia", "SYR": "Syria", "TUR": "Turkey", "VEN": "Venezuela", "ARE": "UAE"}
# US Geological Survey, Mineral Commodity Summaries 2026: tonnes mined in 2025 (estimate), reserves
MINED = [("中国", "China", 380, 3200), ("俄罗斯", "Russia", 310, 12000), ("澳大利亚", "Australia", 280, 13000), ("加拿大", "Canada", 200, 3200), ("美国", "United States", 160, 3000),
         ("加纳", "Ghana", 150, 1000), ("墨西哥", "Mexico", 140, 1400), ("哈萨克斯坦", "Kazakhstan", 130, 2300), ("乌兹别克斯坦", "Uzbekistan", 130, 2200), ("秘鲁", "Peru", 110, 2200),
         ("南非", "South Africa", 90, 5000), ("印尼", "Indonesia", 90, 3600), ("巴西", "Brazil", 80, 2500)]
WORLD = (3300, 66000)
USES = [("首饰", "Jewellery", 40), ("金条", "Bars", 24), ("央行和官方机构", "Central banks", 21), ("金币和奖章", "Coins and medals", 7), ("电子等工业", "Electronics and industry", 7), ("其他", "Other", 1)]
YR = lambda zh, n: f"近 {n} 年" if zh else f"{n} year" + ("s" if n > 1 else "")  # noqa: E731


def load():
    with open(os.path.join(ROOT, "data", "gold_more.json"), encoding="utf-8") as f:
        X = json.load(f)
    with open(os.path.join(ROOT, "gold", "data.json"), encoding="utf-8") as f:
        return X, json.load(f)


def mon(k, zh):
    return f"{k[:4]} 年 {int(k[5:7])} 月" if zh else dt.date(int(k[:4]), int(k[5:7]), 1).strftime("%b %Y")


def tail(zh, z, e, links=()):
    p = "/zh" if zh else ""
    return ('<section style="padding-top:0"><p class="nt">' + (z + " 仅供研究参考，不构成投资建议。" if zh else e + " For research only, not investment advice.") + '</p><p class="lk">'
            + "".join(f'<a class="go" href="{p}{u}">{a if zh else b}</a>' for u, a, b in links) + "</p></section>")


def head(cur, zh, h1, sub, big, small):
    return tabs(cur, zh) + f'<header class="ph"><div><h1>{h1}</h1><p class="sub">{sub}</p></div><div class="pf"><b class="n">{big}</b><small>{small}</small></div></header>'


def tiles(L):
    return '<div class="nw">' + "".join(f"<div><small>{a}</small><b>{b}</b><p>{c}</p></div>" for a, b, c in L) + "</div>"


def write(lang, page, title, desc, name, body, data, qas, asof):
    p = "/zh" if lang == "zh" else ""
    return gb.write(lang, f"{p}/gold/{page}.html", title, desc, name, body, data, qas, asof, js=("gold.js",), css=("gold.css",))


# ---------------------------------------------------------------- central banks
def china(X):
    cn = X["cn"]
    K = sorted(cn)
    t = [cn[k] * 10 * gc.T_OZ for k in K]
    n, a = gc.streak(cn)
    return K, t, n, a


def banks(lang, X, G):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    K, t, n, a = china(X)
    add = [t[i] - t[i - 1] for i in range(1, len(t))]
    c = X["cb"]
    ytd = t[-1] - next(v for k, v in zip(K[::-1], t[::-1]) if k[:4] < K[-1][:4])
    six, before = sum(add[-6:]), sum(add[-12:-6])
    now = K[-1]
    H = head("/gold/central-banks.html", zh, T("央行买金", "Central bank gold"),
             (T(f"中国已经连续 <b>{n} 个月</b>增持黄金，从 {mon(a, 1)}开始，一共买了 <b>{sum(add[-n:]):,.0f} 吨</b>。", f"China has added gold for <b>{n} months</b> in a row since {mon(a, 0)}, <b>{sum(add[-n:]):,.0f} tonnes</b> in all. ") if n > 1 else "")
             + T(f"最近半年买了 {six:,.0f} 吨，前半年是 {before:,.0f} 吨。", f"It bought {six:,.0f} tonnes in the last six months, against {before:,.0f} in the six before."),
             f"{t[-1]:,.0f}", T(f"吨，中国央行的黄金，{mon(now, 1)}底", f"tonnes held by China's central bank, end of {mon(now, 0)}"))
    trend = T("金价跌下来以后，中国买得更多了" if six > before * 1.3 and G["from_ath"] < -15 else "中国每个月买多少黄金", "China is buying more since the price fell" if six > before * 1.3 and G["from_ath"] < -15 else "What China buys each month")
    H += (f'<section style="padding-top:34px"><h2 data-s="cn">{trend}</h2><p class="sub">{T(f"{now[:4]} 年到 {int(now[5:])} 月底一共增持 {ytd:,.0f} 吨，最近一个月 {add[-1]:.1f} 吨。", f"{ytd:,.0f} tonnes added in {now[:4]} to the end of {mon(now, 0)[:3]}, {add[-1]:.1f} in the latest month.")}</p>'
          f'<h3 class="ct">{T("每月增持，吨", "Added each month, tonnes")}</h3><svg class="ch" id="cna" style="height:210px" role="img" aria-label="{T("中国每月增持黄金", "China monthly gold purchases")}"></svg>'
          f'<h3 class="ct">{T("总持有量，吨", "Total held, tonnes")}</h3><svg class="ch" id="cnt" style="height:210px" role="img" aria-label="{T("中国黄金储备", "China gold reserves")}"></svg></section>')
    m = gc.monthly(X["px"])
    CK, ct, cv = gc.cost(X["cn"], X["bk"])
    spot = G["price"] / KG_OZ * G["fx"]
    avg = cv[-1] * 100 / ct[-1]
    oz = lambda v: v * KG_OZ / G["fx"]  # noqa: E731
    since = lambda k: ((cv[-1] - cv[CK.index(k)]) * 100 / (ct[-1] - ct[CK.index(k)]), ct[-1] - ct[CK.index(k)])  # noqa: E731
    # the newest purchases first: holdings bought decades ago pull the overall average far below what is paid today
    yr = gc.cost_year(CK, ct, cv)
    y12 = yr[-1]
    a12 = gc.ym(CK[-1], -11)
    spans = [(T("近一年买的", "Bought in the past year"), y12, ct[-1] - ct[CK.index(gc.ym(CK[-1], -12))])] if y12 else []
    if n > 1 and gc.ym(a, -1) in CK and a < a12:
        spans.append((T(f"这一轮，{mon(a, 1)}以来", f"This run, since {mon(a, 0)}"), *since(gc.ym(a, -1))))
    s22 = since("2022-10")
    spans += [(T("2022 年 11 月以来", "Since Nov 2022"), *s22), (T("全部黄金", "All of it"), avg, ct[-1])]
    side = lambda v: T(f"现价比它{'高' if spot >= v else '低'} {abs(spot / v - 1) * 100:.0f}%", f"gold is {abs(spot / v - 1) * 100:.0f}% {'above' if spot >= v else 'below'} it")  # noqa: E731
    gap = lambda v, z: f"{'高' if spot >= v else '低'} {abs(spot / v - 1) * 100:.0f}%" if z else f"{abs(spot / v - 1) * 100:.0f}% {'above' if spot >= v else 'below'}"  # noqa: E731
    H += ('<section class="cst"><h2 data-s="cost">' + (T(f"中国央行近一年买的黄金，平均每克 {y12:,.0f} 元，现价比它{gap(y12, 1)}", f"China paid ¥{y12:,.0f} a gram over the past year; gold is now {gap(y12, 0)} that") if y12 else
                                                       T(f"中国央行的黄金，平均成本每克 {avg:,.0f} 元", f"China's gold cost ¥{avg:,.0f} a gram on average")) + "</h2>"
          f'<p class="sub">{T(f"现在的金价是每克 {spot:,.0f} 元。", f"Gold is ¥{spot:,.0f} a gram now. ")}'
          + (T(f"近一年指 {mon(a12, 1)}到 {mon(CK[-1], 1)}。全部黄金的平均成本只有 {avg:,.0f} 元，因为大部分是很多年前低价买的，看不出现在的买入价。", f"The past year runs from {mon(a12, 0)} to {mon(CK[-1], 0)}. The average for all of it is only ¥{avg:,.0f}, because most was bought cheaply many years ago. ") if y12 else "")
          + T("成本按央行账面金额除以吨数算，账面只在买入时变动，不跟着金价重估。", "Costs are the central bank's book value over tonnes; the book moves only when it buys, never with the market.") + "</p>"
          + tiles([(z, T(f"{v:,.0f} 元", f"¥{v:,.0f}"), T(f"每克，约 {oz(v):,.0f} 美元一盎司<br>{q:,.0f} 吨，{side(v)}", f"a gram, about ${oz(v):,.0f} an ounce<br>{q:,.0f} t, {side(v)}")) for z, v, q in spans])
          + f'<div class="cts" style="margin:26px 0 6px"><h3 class="ct" style="margin:0">{T("每克多少元", "Yuan a gram")}</h3><div class="lg" id="ccl"></div></div><svg class="ch" id="ccs" style="height:300px" role="img" aria-label="{T("中国央行黄金平均成本和金价", "China average gold cost and the gold price")}"></svg></section>')
    PD, last5 = [], c["y"][-6:]
    for k, r in c["t"].items():
        q = gc.paid(r, c["y"], m)
        if k not in ("CHN", "SAU") and q[2] >= 100:          # Saudi Arabia's one jump, in 2008, was a restatement
            f = gc.paid(r[-6:], last5, m)
            PD.append([ZH[k] if zh else EN.get(k, c["n"][k]), round(q[1]), round(q[0]), round(f[1]) if f[0] >= 5 else None])
    PD.append([T("中国，全部", "China, all of it"), round(oz(avg)), round(ct[-1]), None])
    PD.sort(key=lambda r: -r[1])
    nb, win, first = len(PD), sum(G["price"] > r[1] for r in PD), PD[0][0]
    if y12:
        PD = sorted(PD + [[T("中国，近一年", "China, past year"), round(oz(y12)), round(spans[0][2]), None]], key=lambda r: -r[1])
    top = max(G["price"], PD[0][1])
    paid = (f'<section class="light"><h2 data-s="paid">{T(f"{nb} 个买金大户，{'全都赚钱' if win == nb else f'{win} 个赚钱'}；但中国近一年买的{'亏着' if y12 and spot < y12 else '也赚'}" if y12 else f"{nb} 个买金大户，{'全都赚钱' if win == nb else f'{win} 个赚钱'}：{first}买得最贵", f"{nb} big buyers, {'all' if win == nb else win} in profit" + (f"; China's past year is {'under water' if spot < y12 else 'too'}" if y12 else f"; {first} paid the most"))}</h2>'
            f'<p class="sub">{T(f"估算：2000 到 {c['y'][-1]} 年，每年增持的吨数乘当年平均金价。只算买入的部分，2000 年以前的老库存不在内。小字是近五年买入部分的均价。现在的金价是 {G['price']:,.0f} 美元一盎司。", f"Estimates: tonnes added each year from 2000 to {c['y'][-1]} at that year's average price. Older holdings are left out. The small print is the average for the last five years' purchases. Gold is ${G['price']:,.0f} an ounce now.")}</p>'
            f'<div class="gr ac"><div class="h"><span></span><i></i><em>{T("买入均价", "Average paid")}</em><em>{T("现价高出", "Gold is above by")}</em></div>'
            + "".join(f'<div><span><b>{x}</b><small>{T(f"{q:,.0f} 吨", f"{q:,.0f} t")}{T(f"，近五年 ${f:,.0f}", f", last 5 years ${f:,.0f}") if f else ""}</small></span><i class="br"><u class="{"p" if v <= G["price"] else "q"}" style="width:{v / top * 100:.1f}%"></u></i><b>${v:,.0f}</b><em class="{cls(G["price"] - v)}">{pct((G["price"] / v - 1) * 100, 0)}</em></div>' for x, v, q, f in PD)
            + f'</div><p class="nt">{T("俄罗斯、哈萨克斯坦和乌兹别克斯坦主要收购本国金矿的产量，土耳其的数字含商业银行存放的黄金。中国用央行账面，按现在的汇率折成美元。", "Russia, Kazakhstan and Uzbekistan mostly buy from their own mines. Turkey includes gold that commercial banks keep there. China is from its central bank's books, at today's exchange rate.")}</p></section>')
    rows = []
    for k, r in c["t"].items():
        q = {s: gc.change(r, c["y"], s) for s in (1, 5, 10, 0)}
        if q[1][2] < c["y"][-1] - 1:                       # no figure for two years
            continue
        rows.append([k, ZH[k] if zh else EN.get(k, c["n"][k]), round(q[1][0], 1), c["share"][k], q[1][2]] + [None if q[s][1] is None else round(q[s][1], 1) for s in (1, 5, 10, 0)])
    rows.sort(key=lambda r: -r[2])
    up5 = sorted((r for r in rows if r[6] is not None), key=lambda r: -r[6])
    Y = c["y"][-1]
    H += (f'<section class="light"><h2 data-s="cb">{T(f"过去五年买得最多的是{up5[0][1]}、{up5[1][1]}和{up5[2][1]}", f"The biggest buyers of the past five years: {up5[0][1]}, {up5[1][1]} and {up5[2][1]}")}</h2>'
          f'<p class="sub">{T(f"各国央行每年底的持有量，最新到 {Y} 年底。点一行可以放进下面的走势图。", f"Holdings at the end of each year, up to {Y}. Tap a row to add it to the chart below.")}</p>'
          f'<div class="cts" style="margin:18px 0 10px">{seg("cbk", [("h", T("持有量", "Held")), ("u", T("买得最多", "Bought")), ("d", T("卖得最多", "Sold"))], 1)}'
          f'{seg("cbs", [("1", T("近 1 年", "1 year")), ("5", T("近 5 年", "5 years")), ("10", T("近 10 年", "10 years")), ("0", T("2000 年以来", "Since 2000"))], 1)}</div>'
          f'<div class="gr" id="cbl"></div><button type="button" class="more" id="cbm">{T("显示更多", "Show more")}</button></section>')
    H += paid
    H += (f'<section><h2 data-s="cmp">{T("几个国家放在一起看", "Countries side by side")}</h2><p class="sub">{T("每年底的持有量，吨。点名字换国家，最多同时看 6 个。", "Tonnes at the end of each year. Tap a name to switch it; up to six at once.")}</p>'
          f'<div class="chs" id="cmk"></div><svg class="ch" id="cmp" style="height:360px" role="img" aria-label="{T("各国黄金储备走势", "Gold reserves by country")}"></svg></section>')
    sh = sorted((r for r in rows if r[2] >= 100), key=lambda r: -r[3])
    cnr = next(r for r in rows if r[0] == "CHN")
    big = [next(r for r in rows if r[0] == k) for k in ("USA", "DEU", "ITA", "FRA", "POL", "RUS", "TUR", "IND", "CHN", "JPN")]
    big.sort(key=lambda r: -r[3])
    H += (f'<section class="light"><h2 data-s="shr">{T(f"黄金占外汇储备的比例：美国 {big[0][3]:.0f}%，中国 {cnr[3]:.0f}%" if big[0][0] == "USA" else f"黄金占外汇储备的比例：中国只有 {cnr[3]:.0f}%", f"Gold is {cnr[3]:.0f}% of China's reserves and {next(r for r in big if r[0] == "USA")[3]:.0f}% of America's")}</h2>'
          f'<p class="sub">{T("按年底金价折算。比例低的国家，就算每个月都买，离美国和德国也还很远。", "At the year-end gold price. Countries with a low share are far from the US and Germany even when they buy every month.")}</p><div class="hl w2">'
          + "".join(f'<div><span>{r[1]}</span><i><u style="width:{r[3]:.1f}%"></u></i><b>{r[3]:.0f}%</b></div>' for r in big) + "</div></section>")
    U = X["us"]["t"]
    tot = sum(U.values())
    nm = {"Fort Knox, KY": ("诺克斯堡，肯塔基州", "Fort Knox, Kentucky"), "West Point, NY": ("西点，纽约州", "West Point, New York"), "Denver, CO": ("丹佛，科罗拉多州", "Denver, Colorado"), "other": ("纽约联储金库和其他", "New York Fed vault and others")}
    val = tot / gc.T_OZ * 1000 * G["price"]
    book = tot / gc.T_OZ * 1000 * 42.2222
    H += (f'<section><h2 data-s="us">{T(f"美国的 {tot:,.0f} 吨黄金放在哪里", f"Where America keeps its {tot:,.0f} tonnes")}</h2><p class="sub">{T(f"按现在的金价值 {val / 1e8:,.0f} 亿美元，但美国财政部账上只记了 {book / 1e8:,.0f} 亿美元，用的还是 1973 年定的每盎司 42.22 美元。", f"Worth ${val / 1e9:,.0f} billion today, but the Treasury still books it at ${book / 1e9:,.0f} billion, using the $42.22 an ounce set in 1973.")}</p>'
          + tiles([(T(*nm[k]), f"{v:,.0f} {T('吨', 't')}", T(f"占 {v / tot * 100:.0f}%", f"{v / tot * 100:.0f}% of the total")) for k, v in sorted(U.items(), key=lambda q: (q[0] == "other", -q[1]))]) + "</section>")
    pl = next(r for r in rows if r[0] == "POL")
    qas = [(T("哪个国家的黄金储备最多？", "Which country holds the most gold?"), T(f"美国，{rows[0][2]:,.0f} 吨，之后是{rows[1][1]} {rows[1][2]:,.0f} 吨、{rows[2][1]} {rows[2][2]:,.0f} 吨。这是 {Y} 年底的数字。", f"The United States with {rows[0][2]:,.0f} tonnes, then {rows[1][1]} with {rows[1][2]:,.0f} and {rows[2][1]} with {rows[2][2]:,.0f}, at the end of {Y}.")),
           (T("中国现在有多少吨黄金储备？", "How much gold does China hold?"), T(f"{mon(now, 1)}底是 {X['cn'][now]:,.0f} 万盎司，折合 {t[-1]:,.0f} 吨。中国外汇管理局每月 7 日左右公布上个月的数字。", f"{X['cn'][now] / 100:,.2f} million ounces at the end of {mon(now, 0)}, or {t[-1]:,.0f} tonnes. The figure for each month comes out around the 7th of the next.")),
           (T("中国央行买黄金的平均成本是多少？", "What did China's central bank pay for its gold?"), T(f"到 {mon(CK[-1], 1)}底，账面是 {cv[-1]:,.0f} 亿元，除以 {ct[-1]:,.0f} 吨，平均每克 {avg:,.0f} 元，约合 {oz(avg):,.0f} 美元一盎司。2022 年 11 月以来买的部分平均每克 {s22[0]:,.0f} 元。" + (f"最近十二个月买的平均每克 {y12:,.0f} 元。" if y12 else ""), f"Its books show ¥{cv[-1] / 10:,.0f} billion for {ct[-1]:,.0f} tonnes at the end of {mon(CK[-1], 0)}: ¥{avg:,.0f} a gram, or about ${oz(avg):,.0f} an ounce. What it has bought since November 2022 cost ¥{s22[0]:,.0f} a gram." + (f" The last twelve months' purchases cost ¥{y12:,.0f}." if y12 else ""))),
           (T("央行为什么要买黄金？", "Why do central banks buy gold?"), T(f"黄金不是任何国家的负债，不会被冻结，也不用担心对方违约。2022 年俄罗斯的外汇储备被冻结以后，不少国家加快了买入，波兰近五年就买了 {pl[6]:,.0f} 吨。", f"Gold is nobody's debt, so it cannot be defaulted on or frozen when held at home. Several countries bought faster after Russia's reserves were frozen in 2022; Poland alone added {pl[6]:,.0f} tonnes in five years.")),
           (T("央行买金，金价就会涨吗？", "Does central bank buying push the price up?"), T("它是长期的支撑，但管不了短期。2026 年各国央行还在买，金价照样从高点跌了三成左右。" if G["from_ath"] < -25 else "它是长期的支撑，但管不了短期，金价还受利率、美元和投资资金影响。", "It supports the price over years, not months. Rates, the dollar and investors' money matter more in the short run."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += tail(zh, f"数据：世界银行（CC BY 4.0，按年底金价折算成吨）、国家外汇管理局、中国人民银行、美国财政部。", "Data: World Bank (CC BY 4.0, converted to tonnes at year-end prices), China's State Administration of Foreign Exchange and People's Bank, US Treasury.",
              (("/gold/history.html", "历史与通胀", "History and inflation"), ("/gold/positions.html", "期货持仓", "Futures positions")))
    data = dict(cc=dict(m=CK, a=[round(v * 100 / q, 1) for v, q in zip(cv, ct)], y=[None if v is None else round(v, 1) for v in yr], g=[round(m[k] / KG_OZ * X["px"]["cny"][k], 1) for k in CK], now=round(spot), sp=[[z, round(v), round(q)] for z, v, q in spans]),
                pd=PD, usd=round(G["price"]), cn=dict(m=K, t=[round(v, 1) for v in t]), cb=rows, cy=c["y"], cs={r[0]: [None if v is None else round(v) for v in c["t"][r[0]]] for r in rows}, on=["CHN", "RUS", "IND", "TUR", "POL"],
                shr=[[r[1], r[3]] for r in big], us=[[T(*nm[k]), v] for k, v in U.items()])
    return write(lang, "central-banks", T(f"央行买金：中国连续 {n} 个月增持，平均成本和各国排名 | 珍兴资本", "Central Bank Gold: China's Purchases, Average Cost, Reserves by Country | ZX Capital"),
                 T(f"中国央行黄金储备 {t[-1]:,.0f} 吨，{mon(now, 1)}增持 {add[-1]:.0f} 吨。" + (f"近一年买入成本每克 {y12:,.0f} 元，" if y12 else "") + f"全部平均每克 {avg:,.0f} 元。各国买入均价估算、黄金储备排名、近 1 年到 25 年谁在买谁在卖、黄金占外汇储备的比例、美国黄金放在哪里。",
                   f"China holds {t[-1]:,.0f} tonnes of gold and added {add[-1]:.0f} in {mon(now, 0)}, at an average cost of ¥{avg:,.0f} a gram" + (f" (¥{y12:,.0f} over the past year)" if y12 else "") + ". What each country paid, gold reserves by country, who bought and sold over 1 to 25 years, and gold as a share of reserves."),
                 T("央行买金", "Central banks"), H, data, qas, X["on"][:10])


# ---------------------------------------------------------------- history
def history(lang, X, G):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    P = X["px"]
    m = gc.monthly(P)
    R = gc.real(m, P["cpi"])
    rl = {k: v for k, _n, v in R}
    last = R[-1][0]
    p80 = rl["1980-01"]
    back = next(k for k, _n, v in R if k > "1981" and v > p80) if any(v > p80 for k, _n, v in R if k > "1981") else None
    x71 = m[last] / m["1971-08"]
    c71 = gc.cpi_at(P["cpi"], last) / gc.cpi_at(P["cpi"], "1971-08")
    yrs = (int(last[:4]) * 12 + int(last[5:]) - 1971 * 12 - 8) / 12
    H = head("/gold/history.html", zh, T("历史与通胀", "Gold since 1913"),
             T(f"1971 年 8 月美元和黄金脱钩，之后金价涨了 <b>{x71:.0f} 倍</b>，物价涨到 {c71:.1f} 倍。扣掉通胀，黄金平均每年多赚 <b>{((x71 / c71) ** (1 / yrs) - 1) * 100:.1f}%</b>。".replace(f"{x71:.0f} 倍", f"{x71 - 1:.0f} 倍"),
               f"Since the dollar left gold in August 1971 the price has gone up <b>{x71:.0f}-fold</b> and consumer prices {c71:.1f}-fold. After inflation gold has earned <b>{((x71 / c71) ** (1 / yrs) - 1) * 100:.1f}%</b> a year."),
             f"${p80:,.0f}", T("1980 年 1 月的金价，折成今天的美元", "the January 1980 price in today's dollars"))
    H += (f'<section style="padding-top:34px"><h2 data-s="rl">' + (T(f"1980 年的高点，扣掉通胀要等 {int(back[:4]) - 1980} 年才涨回来", f"After inflation, the 1980 peak took {int(back[:4]) - 1980} years to win back") if back else T("扣掉通胀，金价还没回到 1980 年", "After inflation, gold is still below 1980"))
          + f'</h2><p class="sub">{T(f"1980 年 1 月均价 675 美元，相当于今天的 {p80:,.0f} 美元，" + (f"直到 {mon(back, 1)}才重新超过。" if back else "") + "每月均价，纵轴是对数刻度。", f"January 1980 averaged $675, worth ${p80:,.0f} today" + (f", a level passed only in {mon(back, 0)}" if back else "") + ". Monthly averages on a log scale.")}</p>'
          f'<div class="cts" style="margin:18px 0 6px">{seg("rls", [("2000-01", T("2000 年以来", "Since 2000")), ("1971-01", T("1971 年以来", "Since 1971")), ("1913-01", T("1913 年以来", "Since 1913"))], 1)}<div class="lg" id="rll"></div></div>'
          f'<svg class="ch" id="rl" style="height:400px" role="img" aria-label="{T("金价和扣掉通胀后的金价", "Gold in current and constant dollars")}"></svg></section>')
    S = gc.swings(m)
    ln = lambda a, b: (int(b[:4]) - int(a[:4])) * 12 + int(b[5:]) - int(a[5:])  # noqa: E731
    dur = lambda n: T(f"{n / 12:.1f} 年" if n >= 12 else f"{n} 个月", f"{n / 12:.1f} years" if n >= 12 else f"{n} months")  # noqa: E731
    falls = [s for s in S[:-1] if s[3] < s[2]]
    cur = S[-1]
    down = cur[3] < cur[2]
    mxv = max(abs(s[3] / s[2] - 1) for s in S if s[3] < s[2])
    tr = "".join(f'<tr><td><b>{mon(a, zh)}</b><small>{T("到 ", "to ")}{mon(b, zh)}{T("，目前", ", so far") if (a, b) == cur[:2] else ""}</small></td><td class="{cls(y - x)}"><b>{pct((y / x - 1) * 100, 0)}</b></td><td>{dur(ln(a, b))}</td><td>${x:,.0f}</td><td>${y:,.0f}</td><td class="{cls(rl[b] - rl[a])}">{pct((rl[b] / rl[a] - 1) * 100, 0)}</td></tr>' for a, b, x, y in S[::-1])
    H += (f'<section class="light"><h2 data-s="sw">{T(f"1968 年以来的 {len(S)} 段大涨大跌", f"{len(S)} big rises and falls since 1968")}</h2><p class="sub">{T(f"月均价从高点跌 25% 以上算一段下跌，从低点涨 25% 以上算一段上涨。" + (f"现在这一段从 {mon(cur[0], 1)}算起跌了 {abs(cur[3] / cur[2] - 1) * 100:.0f}%，过去 {len(falls)} 段下跌平均跌 {st.mean(abs(s[3] / s[2] - 1) for s in falls) * 100:.0f}%，中位数拖了 {dur(int(st.median(ln(s[0], s[1]) for s in falls)))}。" if down else ""), "A move of 25% or more in the monthly average, up from a low or down from a high. " + (f"The current fall began in {mon(cur[0], 0)} and stands at {abs(cur[3] / cur[2] - 1) * 100:.0f}%; the earlier {len(falls)} averaged {st.mean(abs(s[3] / s[2] - 1) for s in falls) * 100:.0f}% and lasted {dur(int(st.median(ln(s[0], s[1]) for s in falls)))} at the median." if down else ""))}</p>'
          f'<div class="hw"><table class="ft sw"><thead><tr><th>{T("时间", "Period")}</th><th>{T("涨跌", "Change")}</th><th>{T("多久", "Length")}</th><th>{T("起点", "From")}</th><th>{T("终点", "To")}</th><th>{T("扣掉通胀", "After inflation")}</th></tr></thead><tbody>{tr}</tbody></table></div></section>')
    DC = gc.decades(m, P["sm"], P["cpi"])
    nm = [T("黄金", "Gold"), T("标普500", "S&P 500"), T("物价", "Prices")]
    dl = [f"{y}s" if y + 9 < int(last[:4]) else T(f"{y} 至今", f"{y} on") for y, *_r in DC] if not zh else [f"{y} 年代" if y + 9 < int(last[:4]) else f"{y} 至今" for y, *_r in DC]
    won = sum(r[2] > r[3] for r in DC)
    H += (f'<section class="dk"><h2 data-s="dec">{T(f"黄金和美股轮流坐庄：{len(DC)} 个年代里黄金赢了 {won} 个", f"Gold and stocks take turns: gold won {won} of {len(DC)} decades")}</h2><p class="sub">{T("每个年代从头到尾一共涨跌多少，不是每年。标普500 不含分红，算上的话每年大约再多 2 到 4 个百分点。", "Total change over each decade, not per year. The S&P 500 leaves out dividends, which added roughly 2 to 4 points a year.")}</p>'
          f'<div class="hw"><table class="hm n vs dcd"><thead><tr><th></th>{"".join(f"<th>{x}</th>" for x in dl)}</tr></thead><tbody>'
          + "".join(f'<tr><th>{n}</th>' + "".join(f'<td style="background:{tone(r[i + 2], 300, zh) if i < 2 else "#32355f"}">{pct(r[i + 2], 0)}</td>' for r in DC) + "</tr>" for i, n in enumerate(nm)) + "</tbody></table></div></section>")
    RC = gc.recessions(m, P["sm"], P["rec"])
    wr, beat = sum(r[3] > 0 for r in RC), sum(r[3] > r[4] for r in RC)
    H += (f'<section class="light"><div class="tw2"><div><h2 data-s="rec">{T(f"美国 {len(RC)} 次衰退，黄金 {beat} 次跑赢股票", f"{len(RC)} US recessions: gold beat stocks in {beat}")}</h2><p class="sub">{T(f"从衰退前一个月到最后一个月，按月均价。黄金有 {wr} 次是涨的。", f"From the month before to the last month, on monthly averages. Gold rose in {wr}.")}</p>'
          f'<table class="dc"><thead><tr><th></th><th>{T("黄金", "Gold")}</th><th>{T("标普500", "S&P 500")}</th></tr></thead><tbody>'
          + "".join(f'<tr><td>{mon(a, zh)}<small>{n} {T("个月", "months")}</small></td><td><b class="{cls(round(x))}">{pct(x, 0)}</b></td><td><b class="{cls(round(y))}">{pct(y, 0)}</b></td></tr>' for a, _b, n, x, y in RC[::-1]) + "</tbody></table></div>")
    IF = gc.inflation(m, P["cpi"])
    bn = lambda b: T(f"低于 {b['hi']}%" if b["lo"] is None else f"{b['lo']}% 以上" if b["hi"] is None else f"{b['lo']}% 到 {b['hi']}%", f"Under {b['hi']}%" if b["lo"] is None else f"Over {b['lo']}%" if b["hi"] is None else f"{b['lo']}% to {b['hi']}%")  # noqa: E731
    wb = min(IF, key=lambda b: b["beat"])
    H += (f'<div><h2 data-s="inf">{T(f"黄金不是总能跑赢物价：一年涨 {bn(wb)} 时只有 {wb['beat']:.0f}% 跑赢", f"Gold does not always beat inflation: only {wb['beat']:.0f}% of the time when prices rose {bn(wb).lower()}")}</h2><p class="sub">{T("1971 年以来任意 12 个月，按这段时间美国物价涨幅分组，看黄金同期的中位数。", "Every 12-month stretch since 1971, sorted by how much US prices rose in it, with the median move in gold.")}</p>'
          f'<table class="dc"><thead><tr><th>{T("一年物价涨幅", "Prices up")}</th><th>{T("黄金", "Gold")}</th><th>{T("跑赢物价", "Beat prices")}</th></tr></thead><tbody>'
          + "".join(f'<tr><td>{bn(b)}<small>{T(f"{b["n"]} 段", f"{b["n"]} stretches")}</small></td><td><b class="{cls(b["med"])}">{pct(b["med"], 0)}</b></td><td><b>{b["beat"]:.0f}%</b></td></tr>' for b in IF) + "</tbody></table></div></div>"
          f'<p class="nt">{T("相邻的 12 个月高度重叠，通胀高的日子主要在 1970 年代和 2021 到 2022 年，只能当参考。", "Neighbouring stretches overlap, and high inflation came mostly in the 1970s and 2021 to 2022, so treat this as a guide.")}</p></section>')
    ks = sorted(k for k in P["sm"] if k in m and k >= "1968-01")
    q = [P["sm"][k] / m[k] for k in ks]
    hi, lo = max(range(len(q)), key=lambda i: q[i]), min(range(len(q)), key=lambda i: q[i])
    H += (f'<section><h2 data-s="sg">{T(f"标普500 现在值 {q[-1]:.1f} 盎司黄金", f"The S&P 500 is worth {q[-1]:.1f} ounces of gold")}</h2><p class="sub">{T(f"用黄金给美股标价，越高说明股票相对黄金越贵。最高是 {mon(ks[hi], 1)}的 {q[hi]:.1f}，最低是 {mon(ks[lo], 1)}的 {q[lo]:.2f}，中位数 {st.median(q):.1f}。", f"US stocks priced in gold: the higher, the dearer stocks are against gold. The high was {q[hi]:.1f} in {mon(ks[hi], 0)}, the low {q[lo]:.2f} in {mon(ks[lo], 0)}, the median {st.median(q):.1f}.")}</p>'
          f'<svg class="ch" id="sgr" style="height:320px;margin-top:20px" role="img" aria-label="{T("标普500 除以金价", "S&P 500 divided by gold")}"></svg></section>')
    pk = max(R, key=lambda r: r[2])
    qas = [(T("黄金真的抗通胀吗？", "Is gold a hedge against inflation?"), T(f"几十年看是的，1971 年以来扣掉通胀每年还多赚 {((x71 / c71) ** (1 / yrs) - 1) * 100:.1f}%。但短的不行，1980 年 1 月买的人，扣掉通胀" + (f"等了 {int(back[:4]) - 1980} 年才回本。" if back else "到现在还没回本。"), f"Over decades, yes: {((x71 / c71) ** (1 / yrs) - 1) * 100:.1f}% a year above inflation since 1971. Over shorter spans, no: buyers of January 1980 " + (f"waited {int(back[:4]) - 1980} years to get even after inflation." if back else "are still behind after inflation."))),
           (T("扣掉通胀，黄金历史最高是多少？", "What is gold's record after inflation?"), T(f"按月均价，是 {mon(pk[0], 1)}的 {pk[2]:,.0f} 美元（折成今天的美元）。", f"On monthly averages, ${pk[2]:,.0f} in today's dollars, in {mon(pk[0], 0)}.")),
           (T("为什么从 1971 年开始算？", "Why start in 1971?"), T("在那之前美元和黄金挂钩，1934 年起官方价一直是 35 美元一盎司，价格基本不动。1971 年 8 月美国停止兑换，金价才由市场决定。", "Before then the dollar was tied to gold and the official price sat at $35 from 1934. The US closed the gold window in August 1971 and the market has set the price since."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += tail(zh, f"金价是每月均价，早年数据来自世界银行（CC BY 4.0）等公开历史表，2000 年 9 月以后是纽约期货；物价和衰退时间来自 FRED。1960 年以前每年只有一个均价。", "Monthly averages: World Bank (CC BY 4.0) and older public tables, New York futures from September 2000; consumer prices and recession dates from FRED. Before 1960 each year has a single average.",
              (("/gold/central-banks.html", "央行买金", "Central banks"), ("/gold/", "金价看板", "Gold dashboard")))
    data = dict(rl=dict(m=[r[0] for r in R], n=[round(r[1], 1) for r in R], r=[round(r[2]) for r in R]), rec=P["rec"], sgr=dict(m=ks, v=[round(x, 3) for x in q]),
                sw=[[f"{mon(a, zh)}{T(' 到 ', ' to ')}{mon(b, zh)}", round((y / x - 1) * 100), dur(ln(a, b))] for a, b, x, y in S[::-1]], dec=dict(c=dl, n=nm, v=[[round(r[i + 2]) for r in DC] for i in range(3)]),
                rc=[[mon(a, zh), round(x), round(y)] for a, _b, _n, x, y in RC[::-1]], inf=[[bn(b), round(b["med"]), round(b["beat"])] for b in IF])
    return write(lang, "history", T("黄金历史价格与通胀：1913 年以来的金价、扣掉通胀后的高点、历次牛熊 | 珍兴资本", "Gold Price History Since 1913, Adjusted for Inflation | ZX Capital"),
                 T(f"1980 年的金价折成今天是 {p80:,.0f} 美元。1913 年以来名义和实际金价、1968 年以来每一段牛市熊市、每个年代黄金和美股谁赢、衰退和高通胀时黄金的表现。", f"Gold's 1980 peak is ${p80:,.0f} in today's dollars. Nominal and real prices since 1913, every bull and bear market since 1968, and gold in recessions and high inflation."),
                 T("历史与通胀", "History"), H, data, qas, G["asof"])


# ---------------------------------------------------------------- futures positions
def positions(lang, X, G):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    C, P = X["cot"], X["px"]
    n, s = gc.net(C)
    d = C["d"][-1]
    rk = sum(v < s[-1] for v in s) / len(s) * 100
    wk = n[-1] - n[-2]
    ton = n[-1] * 100 * KG_OZ / 1e6
    lots = lambda v: (f"{v / 1e4:+.1f} 万张" if zh else f"{v / 1e3:+,.0f}k").replace("-", "−")  # noqa: E731
    H = head("/gold/positions.html", zh, T("期货持仓", "Futures positions"),
             T(f"到 {day(d, 1)}，对冲基金这类投机资金净做多 <b>{n[-1] / 1e4:.1f} 万张</b>纽约黄金期货，约合 {ton:,.0f} 吨，比上周{'多' if wk >= 0 else '少'}了 {abs(wk) / 1e4:.1f} 万张。占总持仓 {s[-1]:.0f}%，比 2006 年以来 <b>{rk:.0f}%</b> 的时候都高。",
               f"On {day(d, 0)} hedge funds and other money managers were net long <b>{n[-1]:,}</b> New York gold contracts, about {ton:,.0f} tonnes and {abs(wk):,} {'more' if wk >= 0 else 'fewer'} than a week earlier. That is {s[-1]:.0f}% of open interest, above <b>{rk:.0f}%</b> of readings since 2006."),
             f"{rk:.0f}%", T("0 是最冷清，100% 是最拥挤", "0 is the emptiest, 100% the most crowded"))
    word = T("现在不算拥挤，也不算冷清" if 25 <= rk <= 75 else "投机资金已经很拥挤" if rk > 75 else "投机资金已经很冷清", "Neither crowded nor empty" if 25 <= rk <= 75 else "Speculators are crowded in" if rk > 75 else "Speculators have mostly left")
    H += (f'<section style="padding-top:34px"><h2 data-s="cot">{word}</h2><p class="sub">{T("净多单就是做多减去做空。它跟着金价走，多得离谱或者少得离谱的时候才有参考价值。", "Net long is longs minus shorts. It follows the price; only extremes say much.")}</p>'
          f'<div class="cts" style="margin:18px 0 6px">{seg("cts", [("156", T("3 年", "3Y")), ("520", T("10 年", "10Y")), ("9999", T("2006 年以来", "Since 2006"))], 1)}</div>'
          f'<h3 class="ct">{T("投机资金净多单，万张", "Money managers net long, thousand contracts")}</h3><svg class="ch" id="ctn" style="height:260px" role="img" aria-label="{T("投机资金净多单", "Managed money net position")}"></svg>'
          f'<h3 class="ct">{T("金价，美元/盎司", "Gold, $ an ounce")}</h3><svg class="ch" id="ctg" style="height:180px" role="img" aria-label="{T("金价", "Gold price")}"></svg></section>')
    who = [("m", n, T("对冲基金等投机资金", "Money managers"), T("跟着趋势做，进出最快", "Follow the trend, quickest to move")), ("o", C["o"], T("其他大户", "Other large traders"), T("自营交易公司和大额个人", "Trading firms and wealthy individuals")),
           ("n", C["n"], T("散户和小机构", "Small traders"), T("仓位小到不用申报", "Too small to have to report")), ("p", C["p"], T("金矿和用金企业", "Producers and users"), T("用期货锁定卖价和进货价", "Lock in selling and buying prices")),
           ("s", C["s"], T("银行做市商", "Swap dealers"), T("接客户的单，多半站在空头一边", "Take the other side of clients, usually short"))]
    mx = max(abs(v[-1]) for _k, v, _a, _b in who)
    rows = "".join(f'<div><span><b>{a}</b><small>{b}</small></span><i class="dv"><u class="{"p" if v[-1] >= 0 else "q"}" style="width:{abs(v[-1]) / mx * 50:.1f}%"></u></i><b>{lots(v[-1])}</b><em class="{cls(v[-1] - v[-2])}">{lots(v[-1] - v[-2])}</em><em>{lots(v[-1] - v[-53])}</em></div>' for _k, v, a, b in who)
    H += (f'<section class="light"><h2 data-s="who">{T("谁在做多，谁在做空", "Who is long and who is short")}</h2><p class="sub">{T(f"五类交易者的净仓位，加起来是零。一张合约是 100 盎司，全市场一共 {C["oi"][-1] / 1e4:.0f} 万张。", f"Net positions of the five groups add up to zero. A contract is 100 ounces; {C["oi"][-1]:,} are open in all.")}</p>'
          f'<div class="gr wh"><div class="h"><span></span><span>{T("空 ← → 多", "Short ← → long")}</span><span>{T("净仓位", "Net")}</span><span>{T("比上周", "Week")}</span><span>{T("比一年前", "Year")}</span></div>{rows}</div></section>')
    A, w = gc.after_cot(C, P)
    nm = [T("最冷清的 1/5", "Emptiest fifth"), T("偏冷清", "Below average"), T("中间", "Middle"), T("偏拥挤", "Above average"), T("最拥挤的 1/5", "Most crowded fifth")]
    a0, a4 = A[0], A[4]
    H += (f'<section><h2 data-s="aft">{T("拥挤不等于要跌" if a4["med"][2] >= a0["med"][2] else "冷清的时候买，后来涨得更多", "Crowded has not meant a fall" if a4["med"][2] >= a0["med"][2] else "Gold did better after empty weeks")}</h2><p class="sub" id="asay">{T(f"把 2006 年以来每周的持仓从低到高分成五份，看数据公布以后金价怎么走。最拥挤的时候，一年后中位数 {pct(a4["med"][2], 0)}；最冷清的时候 {pct(a0["med"][2], 0)}。", f"Weekly readings since 2006 in five equal groups, and what gold did after they were published. After the most crowded weeks the median year was {pct(a4["med"][2], 0)}, after the emptiest {pct(a0["med"][2], 0)}.")}</p>'
          f'<div class="hw"><table class="ft af"><thead><tr><th>{T("投机资金的仓位", "Money managers")}</th><th>{T("占总持仓", "Of open interest")}</th><th>{T("3 个月后", "3 months on")}</th><th>{T("半年后", "6 months on")}</th><th>{T("一年后", "1 year on")}</th><th>{T("一年后上涨", "Up after a year")}</th></tr></thead><tbody>'
          + "".join(f'<tr{" class=on" if i == w else ""}><td><b>{nm[i]}</b>{f"<em class=tg>{T("现在", "now")}</em>" if i == w else ""}</td><td>{f"{a["lo"]:.0f}% {T("到", "to")} {a["hi"]:.0f}%".replace("-", "−")}</td>' + "".join(f'<td class="{cls(x)}">{pct(x, 1)}</td>' for x in a["med"]) + f'<td>{a["up"][2]:.0f}%</td></tr>' for i, a in enumerate(A))
          + f'</tbody></table></div><p class="nt">{T("中位数。相邻几周高度重叠，2023 到 2026 年初的大涨拉高了几乎所有分组，不能当成概率。", "Medians. Neighbouring weeks overlap, and the 2023 to early 2026 rally lifts almost every group, so these are not odds.")}</p></section>')

    def peaks(sign):
        out = []
        for i in sorted(range(len(s)), key=lambda i: -sign * s[i]):
            if all(abs((dt.date.fromisoformat(C["d"][i]) - dt.date.fromisoformat(C["d"][j])).days) > 365 for j in out):
                out.append(i)
            if len(out) == 5:
                break
        return sorted(out, reverse=True)
    at = lambda x: P["g"][bisect.bisect_left(P["d"], x)] if x <= P["d"][-1] else None  # noqa: E731

    def tab(L, h, key):
        r = ""
        for i in L:
            t = dt.date.fromisoformat(C["d"][i]) + dt.timedelta(days=3)
            a, b = at(t.isoformat()), at((t + dt.timedelta(days=365)).isoformat())
            c = (b / a - 1) * 100 if b else None
            r += f'<tr><td>{day(C["d"][i], zh)}<small>{T("占总持仓 ", "")}{pct(s[i], 0).lstrip("+")}{T("", " of open interest")}</small></td><td>${a:,.0f}</td><td><b class="{cls(round(c or 0))}">{pct(c, 0)}</b></td></tr>'
        return f'<div><h3>{h}</h3><table class="dc"><thead><tr><th></th><th>{T("当时金价", "Gold then")}</th><th>{T("一年后", "1 year on")}</th></tr></thead><tbody>{r}</tbody></table></div>'
    H += (f'<section class="light"><h2>{T("历史上最极端的几周", "The most extreme weeks")}</h2><p class="sub">{T("每次相隔一年以上。", "At least a year apart.")}</p><div class="tw2" style="margin-top:24px">'
          + tab(peaks(1), T("最拥挤", "Most crowded"), "hi") + tab(peaks(-1), T("最冷清", "Emptiest"), "lo") + "</div></section>")
    qas = [(T("持仓报告什么时候公布？", "When do the figures come out?"), T("美国商品期货交易委员会每周五公布截至当周二的持仓，遇到假期会推迟。所以看到的数字至少晚三天。", "The US futures regulator publishes Tuesday's positions every Friday, later around holidays, so the figures are at least three days old.")),
           (T("净多单多好还是少好？", "Is a high net long good or bad?"), T(f"没有简单的答案。人多的时候，一有坏消息就容易踩踏；但大行情里可以一直拥挤。过去二十年最拥挤的那五分之一，一年后仍有 {a4['up'][2]:.0f}% 的时候是涨的。", f"There is no simple answer. A crowded market falls harder on bad news, yet it can stay crowded through a long rally: after the most crowded fifth of weeks gold was still up a year later {a4['up'][2]:.0f}% of the time.")),
           (T("银行一直做空，是在打压金价吗？", "Do banks hold the price down by shorting?"), T("不能这么看。银行手里的空单大多是替客户做的对冲，另一头往往是实物黄金或者场外合约，并不是单边看空。", "That is not what the figure shows. Most dealer shorts hedge metal or private contracts held for clients rather than bet on a fall."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += tail(zh, "数据：美国商品期货交易委员会，纽约黄金期货，每周更新。", "Data: US Commodity Futures Trading Commission, New York gold futures, updated weekly.",
              (("/gold/signals.html", "技术信号", "Technical signals"), ("/quant/#au", "黄金量化策略", "Gold trading rules")))
    gp = [at(x) for x in C["d"]]
    data = dict(ct=dict(d=C["d"], n=n, p=[round(v, 1) for v in s], g=gp), who=[[a, v[-1], v[-1] - v[-2]] for _k, v, a, _b in who], aft=[[nm[i], round(a["med"][2]), round(a["up"][2]), i == w] for i, a in enumerate(A)], rk=round(rk))
    return write(lang, "positions", T("黄金期货持仓：投机资金净多单、每周变化、拥挤度 | 珍兴资本", "Gold Futures Positioning: Net Longs and Weekly Changes | ZX Capital"),
                 T(f"到 {day(d, 1)}，投机资金净做多黄金期货 {n[-1] / 1e4:.1f} 万张，比 2006 年以来 {rk:.0f}% 的时候高。每周持仓、五类交易者谁多谁空、拥挤和冷清之后金价怎么走。", f"Money managers were net long {n[-1]:,} gold contracts on {day(d, 0)}, above {rk:.0f}% of readings since 2006. Weekly positions by type of trader and what gold did afterwards."),
                 T("期货持仓", "Positions"), H, data, qas, d)


# ---------------------------------------------------------------- miners
GRP = {"m": ("国际矿商", "Global miners"), "r": ("特许权公司", "Royalty companies"), "c": ("中国矿商", "Chinese miners"), "j": ("金店", "Jewellers")}


def names():
    import gold_data
    return {s[0]: s for s in gold_data.STOCKS}


def miners(lang, X, G):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    S, N = X["st"], names()
    W = S["w"]
    gy = S["gold"]
    med = lambda g, k: st.median(r["m"][k] for r in S["rows"] if N[r["t"]][1] == g and r["m"][k] is not None)  # noqa: E731
    my = med("m", "y")
    bt = st.median(r["b"] for r in S["rows"] if N[r["t"]][1] == "m" and r["b"])
    H = head("/gold/miners.html", zh, T("金矿股与产量", "Miners and supply"),
             T(f"今年金价 {pct(gy['y'])}，{sum(N[r['t']][1] == 'm' for r in S['rows'])} 家国际金矿股的中位数是 <b>{pct(my)}</b>。过去两年，金价每动 1%，它们平均动 <b>{bt:.1f}%</b>。", f"Gold is {pct(gy['y'])} this year and the median of {sum(N[r['t']][1] == 'm' for r in S['rows'])} global miners <b>{pct(my)}</b>. Over the past two years they have moved <b>{bt:.1f}%</b> for each 1% in gold."),
             f"{bt:.1f}×", T("金矿股跟着金价动的倍数", "how much miners move with gold"))
    seg_ = seg("mg", [("a", T("全部", "All"))] + [(k, T(*v)) for k, v in GRP.items()])
    cols = [("p", T("股价", "Price")), ("y", T("今年", "This year")), ("1", T("近 1 年", "1 year")), ("3", T("近 3 年", "3 years")), ("b", T("跟金价的倍数", "Moves with gold")), ("cap", T("市值，亿美元", "Value, $bn")), ("pe", T("市盈率", "P/E")), ("om", T("营业利润率", "Operating margin"))]
    body = ""
    for r in sorted(S["rows"], key=lambda r: -(r["cap"] or 0)):
        q = N[r["t"]]
        sg = {"us": "$", "hk": "HK$", "cn": "¥"}[q[4]]
        v = dict(p=r["p"], y=r["m"]["y"], b=r["b"], cap=r["cap"], pe=r["pe"], om=r["om"], **{k: r["m"][k] for k in "13"})
        tx = dict(p=f'{sg}{r["p"]:,.2f}', b="—" if r["b"] is None else f'{r["b"]:.1f}×', cap="—" if not r["cap"] else f'{r["cap"] * 10:,.0f}' if zh else f'{r["cap"]:,.1f}', pe="—" if not r["pe"] else f'{r["pe"]:.0f}', om="—" if not r["om"] else f'{r["om"]:.0f}%', **{k: pct(v[k], 0) for k in "y13"})
        body += f'<tr data-g="{q[1]}" data-t="{r["t"]}"><td><b>{q[2] if zh else q[3]}</b><small>{r["t"].replace(".SS", ".SH")} · {T(*GRP[q[1]])}</small></td>' + "".join(f'<td data-v="{"" if v[k] is None else v[k]}" class="{cls(v[k]) if k in "y13" else ""}">{tx[k]}</td>' for k, _n in cols) + "</tr>"
    H += (f'<section style="padding-top:34px"><h2 data-s="mt">{T("矿商、特许权公司和金店", "Miners, royalty companies and jewellers")}</h2><p class="sub">{T("特许权公司出钱给矿山，换以后按低价买金或者抽成，不用自己挖，成本低、波动小。点表头可以排序。", "Royalty companies fund mines in return for cheap metal or a cut of sales; they do not dig, so costs and swings are smaller. Tap a heading to sort.")}</p><div class="cts" style="margin:18px 0 12px">{seg_}</div>'
          f'<div class="hw"><table class="ft mt" id="mt"><thead><tr><th>{T("公司", "Company")}</th>{"".join(f"<th data-k={k}><button type=button>{n}</button></th>" for k, n in cols)}</tr></thead><tbody>{body}</tbody></table></div></section>')
    ra = [a / b for a, b in zip(W["x"], W["g"])]
    ch = (ra[-1] / ra[0] - 1) * 100
    H += (f'<section class="light"><h2 data-s="rat">{T(f"十年下来，金矿股比黄金{"多" if ch >= 0 else "少"}涨了 {abs(ch):.0f}%", f"Over ten years miners have {"beaten" if ch >= 0 else "trailed"} gold by {abs(ch):.0f}%")}</h2><p class="sub">{T("大型金矿股基金 GDX（含分红）除以金价，起点算 100。往上走是矿股跑赢，往下走是黄金跑赢。", "The large-miner fund GDX with dividends, divided by gold and set to 100 at the start. Rising means miners are winning.")}</p>'
          f'<svg class="ch" id="mra" style="height:320px;margin-top:20px" role="img" aria-label="{T("金矿股和金价的比值", "Miners against gold")}"></svg></section>')
    om = [r for r in S["rows"] if N[r["t"]][1] in "mr" and r["om"]]
    H += (f'<section><h2 data-s="lev">{T("金价再涨跌一点，矿商利润变多少", "What a move in gold does to profits")}</h2><p class="sub">{T("矿商的成本大体固定，金价变动几乎全进利润，所以利润率越低的公司被放大得越厉害。这里假设产量和成本不变，按最近一年的营业利润率算。", "Mining costs are largely fixed, so a move in gold falls almost entirely on profit, and thin margins magnify it. This assumes output and costs stay as they are, on the past year's operating margin.")}</p>'
          f'<label class="sl"><span>{T("金价变动", "Gold moves")}</span><input type="range" id="lvr" min="-30" max="30" step="5" value="-10"><b class="n" id="lvv"></b></label><div class="gr lv" id="lvl"></div></section>')
    top = MINED[0]
    yrs = WORLD[1] / WORLD[0]
    H += (f'<section class="light"><h2 data-s="geo">{T(f"全世界一年挖 {WORLD[0]:,} 吨，{top[0]}最多", f"The world mines {WORLD[0]:,} tonnes a year, {top[1]} the most")}</h2><p class="sub">{T(f"2025 年估计数。已经探明、现在值得开采的还有 {WORLD[1]:,} 吨，按现在的速度够挖 {yrs:.0f} 年左右；金价涨、勘探多，这个数还会变。", f"Estimates for 2025. Known deposits worth mining hold {WORLD[1]:,} tonnes, about {yrs:.0f} years at this pace, a figure that moves with the price and with exploration.")}</p>'
          f'<div class="cts" style="margin:18px 0 10px">{seg("gk", [("o", T("年产量", "Mined a year")), ("r", T("储量", "Reserves")), ("y", T("还能挖几年", "Years left"))])}</div><div class="gr geo" id="gl"></div></section>')
    H += (f'<section><h2 data-s="use">{T("挖出来的黄金去哪了", "Where the gold goes")}</h2><p class="sub">{T("全球用金的去向，2025 年估计数。首饰占四成，金条金币三成，央行两成。", "World use, estimates for 2025: two fifths jewellery, three tenths bars and coins, a fifth central banks.")}</p><div class="stk">'
          + "".join(f'<i style="flex:{v};background:{c}"><b>{v}%</b></i>' for (_a, _b, v), c in zip(USES, COL)) + '</div><div class="lg" style="margin-top:12px">' + "".join(f'<span><i style="background:{c}"></i>{T(a, b)} {v}%</span>' for (a, b, v), c in zip(USES, COL)) + "</div></section>")
    qas = [(T("买金矿股和买黄金有什么区别？", "How do miners differ from gold?"), T(f"金矿股是公司，除了金价还有成本、产量、管理和当地政策的风险，涨跌通常是金价的 {bt:.1f} 倍左右，但不是每次都跟。十年下来 GDX 比黄金{'多' if ch >= 0 else '少'}涨 {abs(ch):.0f}%。", f"Miners are companies, with costs, output, management and politics on top of the metal. They move about {bt:.1f} times as much as gold, though not always with it, and over ten years GDX has {'beaten' if ch >= 0 else 'trailed'} gold by {abs(ch):.0f}%.")),
           (T("金店股为什么不太跟金价？", "Why do jewellers not follow gold?"), T("金店赚的是工费和品牌的钱。金价涨得太快，买首饰的人反而变少；卖得好不好更看款式和门店。", "Jewellers earn from workmanship and brand. A fast rise in gold can put buyers off, and sales depend more on design and stores.")),
           (T("地球上的黄金快挖完了吗？", "Is the world running out of gold?"), T(f"没有。{WORLD[1]:,} 吨是现在的价格下划算挖的部分，金价上涨或者发现新矿，储量就会增加，过去几十年一直是这样。", f"No. The {WORLD[1]:,} tonnes are what pays at today's prices; higher prices and new finds have kept adding to it for decades."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += tail(zh, f"股价到 {S['on']}，来自雅虎财经，涨跌含分红；产量、储量和用途来自美国地质调查局。", f"Share prices to {S['on']} from Yahoo Finance, with dividends; output, reserves and use from the US Geological Survey.",
              (("/gold/etf.html", "黄金 ETF", "Gold ETFs"), ("/gold/history.html", "历史与通胀", "History and inflation")))
    data = dict(mra=dict(d=W["d"], v=[round(v / ra[0] * 100, 1) for v in ra]), lv=[[N[r["t"]][2 if zh else 3], r["om"], N[r["t"]][1] == "r"] for r in sorted(om, key=lambda r: r["om"])],
                geo=[[a if zh else b, o, r] for a, b, o, r in MINED], use=[[T(a, b), v, c] for (a, b, v), c in zip(USES, COL)], gy=gy)
    return write(lang, "miners", T("金矿股：和金价的倍数、估值，全球黄金产量和储量 | 珍兴资本", "Gold Miners: Leverage to Gold, Valuation and World Supply | ZX Capital"),
                 T(f"纽蒙特、巴里克、紫金矿业、山东黄金等 {len(S['rows'])} 家公司今年和近几年的涨跌、市盈率、利润率，金价每动 1% 它们动多少，以及各国黄金产量和储量。", f"{len(S['rows'])} gold companies from Newmont and Barrick to Zijin: returns, P/E, margins, how much they move with gold, plus mine output and reserves by country."),
                 T("金矿股与产量", "Miners"), H, data, qas, S["on"])


COL = ["#c9a227", "#e0c56a", "#7a5fd0", "#a48fe0", "#3f9fc4", "#8487b3"]


# ---------------------------------------------------------------- converter
def convert(lang, X, G):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    P = X["px"]
    m = gc.monthly(P)
    usd, cny, hkd = G["price"], G["fx"], X["st"]["hkd"]
    g = usd / KG_OZ * cny
    H = head("/gold/convert.html", zh, T("金价换算", "Gold calculator"),
             T(f"现在一克黄金是 <b><span id=\"cvg\">¥{g:,.1f}</span></b>。选单位和成色，算一算手里的金子值多少，以及买金条、首饰要等金价涨多少才回本。", f"One gram of gold is worth <b><span id=\"cvg\">${usd / KG_OZ:,.1f}</span></b> now. Work out what your gold is worth, and how far the price must rise before a bar or a piece of jewellery breaks even."),
             f'<span id="cvo">${usd:,.0f}</span>', T('一盎司，<span id="cvw">上一个收盘价</span>', 'an ounce, <span id="cvw">last close</span>'))
    U = [("g", T("克", "grams"), 1), ("oz", T("盎司（金衡）", "troy ounces"), KG_OZ), ("tael", T("香港两", "HK taels"), 37.429), ("tola", T("印度托拉", "tolas"), 11.6638), ("qian", T("钱（5 克）", "qian (5 g)"), 5), ("kg", T("公斤", "kilograms"), 1000)]
    F = [("99.99", T("足金 9999", "24K, 999.9"), .9999), ("99.9", T("足金 999", "24K, 999"), .999), ("91.6", T("22K 金", "22K"), .9167), ("75", T("18K 金", "18K"), .75), ("58.5", T("14K 金", "14K"), .585)]
    opt = lambda L: "".join(f'<option value="{v}">{n}</option>' for _k, n, v in L)  # noqa: E731
    H += (f'<section style="padding-top:34px"><h2 data-s="cv">{T("手里的黄金值多少", "What your gold is worth")}</h2><div class="cv"><div class="fm"><label>{T("重量", "Weight")}<input type="number" id="cvn" value="10" min="0" step="any" inputmode="decimal"></label><label>{T("单位", "Unit")}<select id="cvu">{opt(U)}</select></label>'
          f'<label>{T("成色", "Purity")}<select id="cvf">{opt(F)}</select></label></div><div class="out" id="cvr"></div></div><p class="nt">{T("只算金子本身，不含工费。卖给金店或银行，一般还会再扣一点。", "The metal only, without workmanship. A shop or bank will usually pay somewhat less.")}</p></section>')
    H += (f'<section class="light"><h2 data-s="be">{T("买实物黄金，涨多少才回本", "How far gold must rise to break even")}</h2><p class="sub">{T("把店里的价格填进去。三种买法各填两个数：买的时候每克比金价贵多少，卖的时候每克便宜多少。", "Enter the prices you were quoted: how much more than the gold price you pay per gram, and how much less you get when selling.")}</p>'
          f'<div class="be"><div class="bh"><span></span><span>{T("买贵多少，元/克", "Extra when buying, $/g")}</span><span>{T("卖便宜多少，元/克", "Less when selling, $/g")}</span><span>{T("金价要涨", "Gold must rise")}</span><span>{T("现在卖，每 1 万元亏", "Sold today, lost per $10,000")}</span></div>'
          + "".join(f'<div data-i="{i}"><b>{a}</b><input type="number" value="{x}" min="0" step="any" aria-label="{a} {T("买贵多少", "extra when buying")}"><input type="number" value="{y}" min="0" step="any" aria-label="{a} {T("卖便宜多少", "less when selling")}"><strong></strong><em></em></div>'
                    for i, (a, x, y) in enumerate([(T("金店首饰", "Jewellery"), T(300, 60), T(30, 12)), (T("银行金条", "Bank bars"), T(20, 5), T(8, 3)), (T("黄金 ETF", "Gold ETF"), T(0.5, 0.05), T(0.5, 0.05))]))
          + f'</div><p class="nt">{T("里面的数字只是例子，每家店每天都不一样，请按实际报价改。", "The numbers are only examples. Prices differ by shop and by day, so replace them with your own quotes.")}</p></section>')
    H += (f'<section><h2 data-s="wt">{T("常见重量现在多少钱", "Common weights at today’s price")}</h2><p class="sub">{T("按足金 9999 算，不含工费。", "24K gold, without workmanship.")}</p><div class="hw"><table class="ft wt" id="wt"><thead><tr><th>{T("重量", "Weight")}</th><th>{T("人民币", "Yuan")}</th><th>{T("美元", "US dollars")}</th><th>{T("港元", "HK dollars")}</th></tr></thead><tbody></tbody></table></div></section>')
    Y = {}
    for k in sorted(m):
        if k in P["cny"]:
            Y.setdefault(k[:4], []).append(m[k] / KG_OZ * P["cny"][k] if zh else m[k] / KG_OZ)
    yr = [[y, round((10000 if zh else 1000) / (sum(v) / len(v)), 1)] for y, v in sorted(Y.items())]
    H += (f'<section class="light"><h2 data-s="pw">{T(f"一万元能买多少克：{yr[0][0]} 年 {yr[0][1]:.0f} 克，今年 {yr[-1][1]:.0f} 克", f"What $1,000 buys: {yr[0][1]:.0f} grams in {yr[0][0]}, {yr[-1][1]:.1f} this year")}</h2><p class="sub">{T("按每年平均金价和汇率算。", "At each year's average price.")}</p>'
          f'<svg class="ch" id="pw" style="height:300px;margin-top:20px" role="img" aria-label="{T("一万元能买多少克黄金", "Grams of gold for $1,000")}"></svg></section>')
    qas = [(T("一盎司黄金是多少克？", "How many grams are in an ounce of gold?"), T("31.1035 克。黄金用的是金衡盎司，比平时称重的盎司（28.35 克）重一些。", "31.1035. Gold is weighed in troy ounces, which are heavier than the everyday ounce of 28.35 grams.")),
           (T("香港的一两是多少克？", "What is a Hong Kong tael?"), T("香港金店的一两是 37.429 克，内地的一两是 50 克，两边报价不能直接比。", "37.429 grams. A mainland Chinese liang is 50 grams, so quotes in the two places cannot be compared directly.")),
           (T("为什么金店的价格比这里高？", "Why do shops charge more than this?"), T("这里是原料金的国际价格。金店首饰还包括工费、品牌溢价和税，每克常常贵出一大截，而回收的时候只按原料金算。", "This is the world price of the raw metal. Jewellery adds workmanship, brand and tax, and none of that comes back when you sell.")),
           (T("18K 金值多少钱？", "What is 18K gold worth?"), T(f"18K 含金 75%，现在每克大约 ¥{g * .75:,.0f}。", f"It is 75% gold, so about ${usd / KG_OZ * .75:,.0f} a gram now."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += tail(zh, f"打开页面时取最新金价；取不到就用 {G['asof']} 的收盘价。汇率是同一天的。", f"The gold price is refreshed when the page opens; if that fails the close of {G['asof']} is used, with that day's exchange rates.",
              (("/gold/", "金价看板", "Gold dashboard"), ("/gold/etf.html", "黄金 ETF", "Gold ETFs")))
    data = dict(cv=dict(usd=usd, cny=cny, hkd=hkd, oz=KG_OZ), pw=yr)
    return write(lang, "convert", T("金价换算：一克、一两、一盎司黄金多少钱，回本计算 | 珍兴资本", "Gold Price Calculator: Grams, Ounces and Purity | ZX Capital"),
                 T(f"今天一克黄金约 ¥{g:,.0f}，一盎司 ${usd:,.0f}。克、盎司、香港两互换，足金、22K、18K 算价，买金条和首饰金价要涨多少才回本。", f"Gold is about ${usd / KG_OZ:,.0f} a gram and ${usd:,.0f} an ounce. Convert grams, ounces, taels and tolas at 24K, 22K, 18K or 14K, and see how far gold must rise to break even."),
                 T("金价换算", "Calculator"), H, data, qas, G["asof"])


# ---------------------------------------------------------------- the rows on /gold/
def entries(lang, G, fee):
    """fee: the lowest yearly fee among the funds the ETF page lists for this language's readers, in percent. G: today's figures (gold/data.json is written after this)."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    X = load()[0]
    p = "/zh" if zh else ""
    K, t, n, _a = china(X)
    P, C = X["px"], X["cot"]
    m = gc.monthly(P)
    nt, s = gc.net(C)
    rk = sum(v < s[-1] for v in s) / len(s) * 100
    N = names()
    my = st.median(r["m"]["y"] for r in X["st"]["rows"] if N[r["t"]][1] == "m")
    p80 = next(v for k, _n, v in gc.real(m, P["cpi"]) if k == "1980-01")
    ma = (P["g"][-1] / (sum(P["g"][-200:]) / 200) - 1) * 100
    L = [("central-banks", T("央行买金", "Central banks"), T("中国每个月买多少、近一年买在什么价，各国谁在买。", "What China buys each month, what it paid over the past year, and who else is buying."), f"{t[-1]:,.0f} {T('吨', 't')}", T(f"中国的储备，连续 {n} 个月增持" if n > 1 else "中国的储备", f"held by China, up {n} months running" if n > 1 else "held by China")),
         ("history", T("历史与通胀", "History"), T("1913 年以来的金价，扣掉通胀还剩多少，历次牛熊、衰退和高通胀里的表现。", "The price since 1913, what is left after inflation, and gold in past bull markets and recessions."), f"${p80:,.0f}", T("1980 年高点折成今天的美元", "the 1980 peak in today's dollars")),
         ("positions", T("期货持仓", "Futures positions"), T("对冲基金在加仓还是减仓，拥挤之后金价怎么走，每周更新。", "Whether hedge funds are adding or leaving, and what followed crowded markets. Weekly."), f"{rk:.0f}%", T("投机仓位的历史位置", "how crowded speculators are")),
         ("miners", T("金矿股与产量", "Miners and supply"), T("22 家矿商和金店的涨跌、估值，金价每动 1% 它们动多少，各国产量。", "Returns and valuation of 22 companies, how much they move with gold, and output by country."), f'<i class="{cls(my)}">{pct(my, 0)}</i>', T("国际矿商今年中位数", "median global miner this year")),
         ("etf", T("黄金 ETF", "Gold ETFs"), T("A 股、美股、港股的黄金基金，费率、规模和收益放在一起比。", "Funds in the US, mainland China and Hong Kong compared by fee, size and return."), f"{fee:.2f}%", T("最便宜的 A 股黄金 ETF 一年收费", "a year, the cheapest US gold ETF")),
         ("signals", T("技术信号", "Signals"), T("均线、动量、支撑阻力，以及这些信号过去准不准。", "Averages, momentum, support and resistance, and how the signals have done."), f'<i class="{cls(ma)}">{pct(ma)}</i>', T("现价比 200 日均线", "against the 200-day average")),
         ("convert", T("金价换算", "Calculator"), T("克、盎司、香港两互换，算手里的金子值多少，买首饰要涨多少才回本。", "Convert weights and purity, value your gold, and see the rise needed to break even."), T(f"¥{G['cny']:,.0f}", f"${G['price'] / KG_OZ:,.0f}"), T("一克", "a gram"))]
    L[3] = (*L[3][:2], L[3][2].replace("22", str(len(X["st"]["rows"]))), *L[3][3:])
    return (f'<section class="es"><div class="ent">' + "".join(f'<a href="{p}/gold/{u}.html"><h3>{a}</h3><p>{b}</p><span><b class="n">{c}</b><small>{d}</small></span></a>' for u, a, b, c, d in L) + "</div></section>")


def main():
    gb.g.OUT = ROOT
    X, G = load()
    print("gold pages:", *[f(lang, X, G) for lang in ("en", "zh") for f in (banks, history, positions, miners, convert)])


if __name__ == "__main__":
    main()
