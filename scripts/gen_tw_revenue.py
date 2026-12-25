"""/industry/taiwan-revenue/ and /zh/industry/taiwan-revenue/: monthly revenue of Taiwan's
chip and AI-server companies, from data/tw_revenue.json (update_tw_revenue.py).

    python scripts/gen_tw_revenue.py

Totals leave out Wiwynn, whose revenue is already inside Wistron's. The headline
is the newest month every company has reported; companies that are ahead of the
rest show their newer month in the table.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_tw_revenue"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
from t2s import t2s  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

DOMAIN = "https://zxcapitalgroup.com"
URL = "/industry/taiwan-revenue/"
FIRST = 48                    # 2019-01: every company here has reported since
INSIDE = {"6669": "3231"}     # consolidated by another company on the list
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
GROUPS = [
    ("srv", "服务器组装", "Server assembly", "把 GPU、主板、机柜装成整机", "Turning GPUs and boards into finished racks", [
        ("2317", "鸿海", "Foxconn (Hon Hai)"), ("2382", "广达", "Quanta"), ("3231", "纬创", "Wistron"), ("6669", "纬颖", "Wiwynn"),
        ("2356", "英业达", "Inventec"), ("4938", "和硕", "Pegatron"), ("2357", "华硕", "Asus"), ("2376", "技嘉", "Gigabyte")]),
    ("fab", "晶圆代工", "Foundry", "替别人生产芯片", "Making chips for others", [
        ("2330", "台积电", "TSMC"), ("2303", "联电", "UMC"), ("6770", "力积电", "PSMC")]),
    ("pwr", "电源、散热、网络", "Power, cooling, network", "机柜里除了芯片的部分", "What goes into a rack besides chips", [
        ("2308", "台达电", "Delta Electronics"), ("2301", "光宝科", "Lite-On"), ("2345", "智邦", "Accton"), ("3017", "奇鋐", "AVC"), ("3653", "健策", "Jentech")]),
    ("ic", "芯片设计", "Chip design", "含谷歌、亚马逊等的定制芯片", "Including custom chips for the cloud companies", [
        ("2454", "联发科", "MediaTek"), ("2379", "瑞昱", "Realtek"), ("3034", "联咏", "Novatek"), ("3661", "世芯", "Alchip"), ("3443", "创意", "GUC")]),
    ("osat", "封装测试", "Packaging and test", "芯片出厂前的最后几步", "The last steps before a chip ships", [
        ("3711", "日月光", "ASE"), ("6239", "力成", "Powertech"), ("2449", "京元电", "KYEC"), ("2360", "致茂", "Chroma ATE")]),
    ("mem", "存储芯片", "Memory", "DRAM 和 NOR 闪存", "DRAM and NOR flash", [
        ("2408", "南亚科", "Nanya"), ("2344", "华邦电", "Winbond"), ("2337", "旺宏", "Macronix")]),
    ("pcb", "电路板和载板", "Boards and substrates", "芯片和主板的底座", "What chips and boards sit on", [
        ("2383", "台光电", "EMC"), ("2368", "金像电", "Gold Circuit"), ("3037", "欣兴", "Unimicron"), ("8046", "南电", "Nan Ya PCB")]),
]


# remarks that say no more than "customers wanted more"
BLAND = re.compile(r"^(主要?系?为?|因|受|客户|市场|客户端|供需|需求|成长|增加|强劲|影响|致|所|本月|及|本年|较|去年|同期|同|期|百分比|达|以上|使|营收|接单量|产品组合变更|营运稳健|动能|延续|[，。,0-9%])*$")


def ym(i):
    return 2015 + i // 12, i % 12 + 1


def growth(a, b):
    return None if not a or not b else (a / b - 1) * 100


def cls(v):
    return "" if v is None or abs(v) < .05 else " up" if v > 0 else " dn"


def pct(v, d=0):
    if v is None:
        return "—"
    v = round(v, d) + 0.0
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):,.{d}f}%"


def shade(v, zh):
    """Heat-map cell: neutral at 0, full colour from ±100%."""
    if v is None:
        return ""
    t = min(1, abs(v) / 100) ** .75
    z = (214, 48, 68) if (v > 0) == zh else (10, 138, 92)
    return "background:rgb(" + ",".join(str(round(a + (b - a) * t)) for a, b in zip((28, 31, 62), z)) + ")"


def build(lang, C):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path = p + URL
    V = {t: c["v"] for t, c in C.items()}
    at = lambda t, i: V[t][i] if 0 <= i < len(V[t]) else None  # noqa: E731
    month = lambda i: T(f"{ym(i)[0]} 年 {ym(i)[1]} 月", f"{MON[ym(i)[1] - 1]} {ym(i)[0]}")  # noqa: E731
    short = lambda i: T(f"{ym(i)[1]} 月", MON[ym(i)[1] - 1])  # noqa: E731

    def money(v, unit=True):                        # NT$ thousand
        if zh:
            y = v / 1e5
            return (f"{y / 1e4:.2f} 万亿" if y >= 1e4 else f"{y:,.0f} 亿") + ("新台币" if unit else "")
        b = v / 1e6
        return f"NT${b / 1000:.2f}tn" if b >= 1000 else f"NT${b:,.0f}bn" if b >= 10 else f"NT${b:.1f}bn"

    ALL = [t for *_x, cs in GROUPS for t, *_n in cs]
    SUM = [t for t in ALL if t not in INSIDE]
    NM = {t: (a if zh else b) for *_x, cs in GROUPS for t, a, b in cs}
    n = min(len(V[t]) for t in ALL) - 1             # newest month everyone has reported
    top = max(len(V[t]) for t in ALL) - 1
    tot = lambda ts, i: None if any(at(t, i) is None for t in ts) else sum(at(t, i) for t in ts)  # noqa: E731
    now, ago, prev = tot(SUM, n), tot(SUM, n - 12), tot(SUM, n - 1)
    G = []
    for k, z, e, dz, de, cs in GROUPS:
        ts = [t for t, *_n in cs if t not in INSIDE]
        a, b = tot(ts, n), tot(ts, n - 12)
        G.append({"k": k, "n": T(z, e), "d": T(dz, de), "v": a, "y": growth(a, b), "m": growth(a, tot(ts, n - 1)), "add": a - b, "ts": ts})
    record = now >= max(tot(SUM, i) for i in range(FIRST, n + 1))
    run = next((k for k in range(n - FIRST - 11) if tot(SUM, n - k) <= tot(SUM, n - k - 12)), n - FIRST - 11)
    lead, fast = max(G, key=lambda x: x["add"]), max(G, key=lambda x: x["y"])
    rise = now - ago

    title = T(f"台湾 AI 供应链月营收：台积电、鸿海、广达等 {len(ALL)} 家公司，{month(n)} | 珍兴资本", f"Taiwan AI supply chain monthly revenue: TSMC, Foxconn, Quanta and {len(ALL) - 3} more | ZX Capital")
    desc = T(f"{month(n)}，台湾 {len(SUM)} 家芯片和 AI 服务器公司营收合计 {money(now)}，同比 {pct(growth(now, ago), 1)}。台积电 {money(at('2330', n))}，同比 {pct(growth(at('2330', n), at('2330', n - 12)), 1)}。每家公司 2015 年以来的逐月营收，每月 10 日前更新。",
             f"Taiwan's chip and AI-server makers took {money(now)} in {month(n)}, {pct(growth(now, ago), 1)} on the year; TSMC {money(at('2330', n))}, {pct(growth(at('2330', n), at('2330', n - 12)), 1)}. Every company month by month since 2015.")
    lede = T("台湾的上市公司每个月都要公布营收，比季报早一两个月。英伟达的芯片在这里生产，AI 服务器在这里组装，订单有没有变化，这里最先看到。",
             "Listed companies in Taiwan publish revenue every month, a month or two ahead of quarterly reports. Nvidia's chips are made here and AI servers assembled here, so a change in orders shows up here first.")
    late = [t for t in ALL if len(V[t]) - 1 > n]
    b = (f'<main class="rv"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/industry/">{T("行业研究", "Industry research")}</a> <span>/</span> <span>{T("台湾月营收", "Taiwan revenue")}</span></div>'
         f'<h1>{T("台湾 AI 供应链月营收", "Taiwan AI supply chain, month by month")}</h1><p class="sub">{lede}</p></header>'
         f'<section class="hr"><div class="hd"><div><h2 id="hn">{T(f"{len(SUM)} 家合计", f"All {len(SUM)} companies")}</h2><div class="bg n"><b id="hv">{money(now, False)}</b><span id="hy" class="{cls(growth(now, ago)).strip()}">{pct(growth(now, ago), 1)}</span></div>'
         f'<p class="cp" id="hc">{T(f"新台币，{month(n)}，同比", f"{month(n)}, against a year earlier")}</p></div>'
         f'<div class="ct2"><div class="sg" id="md"><button type="button" class="on" data-v="v">{T("营收", "Revenue")}</button><button type="button" data-v="y">{T("同比", "Growth")}</button></div>'
         f'<select id="pk" aria-label="{T("看哪一组或哪家公司", "Group or company")}"><option value="">{T("全部公司", "All companies")}</option>'
         + "".join(f'<optgroup label="{esc(x["n"])}"><option value="{x["k"]}">{esc(x["n"])}{T("合计", ", total")}</option>' + "".join(f'<option value="{t}">{esc(NM[t])} {t}</option>' for t, *_n in cs) + "</optgroup>" for x, (*_x, cs) in zip(G, GROUPS))
         + f'</select>{zx_ui.share_button(lang, "total", T("逐月营收", "monthly revenue"))}</div></div><div class="lg" id="lg"></div><svg class="c" id="hx" role="img" aria-label="{T("逐月营收柱状图", "Monthly revenue columns")}"></svg></section>')

    # ---- where the growth came from
    m1 = max(x["add"] for x in G)
    rows = "".join(f'<div><span><b>{esc(x["n"])}</b><small>{esc(x["d"])}</small></span><i><u style="width:{max(0, x["add"]) / m1 * 100:.1f}%"></u></i>'
                   f'<b class="n">{T("+" if x["add"] >= 0 else "−", "+" if x["add"] >= 0 else "−")}{money(abs(x["add"]), False)}</b><em class="n{cls(x["y"])}">{pct(x["y"])}</em></div>' for x in sorted(G, key=lambda x: -x["add"]))
    if rise > 0 and lead["add"] > 0:
        h2 = T(f"比一年前多出 {money(rise, False)}，{lead['add'] / rise * 100:.0f}% 来自{lead['n']}", f"{money(rise)} more than a year ago, {lead['add'] / rise * 100:.0f}% of it from {lead['n'].lower()}")
    else:
        h2 = T(f"比一年前少了 {money(-rise, False)}", f"{money(-rise)} less than a year ago")
    s2 = T(f"涨得最快的是{fast['n']}，同比 {pct(fast['y'])}。服务器组装厂的营收里大部分是替客户买的芯片，利润很薄，所以金额大不等于赚得多。",
           f"The fastest growing is {fast['n'].lower()}, {pct(fast['y'])} on the year. Most of an assembler's revenue is chips bought for the customer at a thin margin, so big sales are not big profits.")
    b += (f'<section class="light gp"><div class="hd"><div><h2>{h2}</h2><p class="sub">{s2}</p></div>{zx_ui.share_button(lang, "growth", h2)}</div><div class="gr"><div class="h"><span></span><i></i><b>{T("同比多出", "Added")}</b><em>{T("同比", "Growth")}</em></div>{rows}</div></section>')

    # ---- every company
    H = list(range(top - 12, top + 1))
    body = ""
    for x, (*_x, cs) in zip(G, GROUPS):
        body += f'<tr class="g"><th colspan="{len(H) + 5}">{esc(x["n"])}</th></tr>'
        for t, *_n in sorted(cs, key=lambda c: -(V[c[0]][-1])):
            k = len(V[t]) - 1
            y0, mm = ym(k)
            ytd = [tot([t], j) for j in range(k - mm + 1, k + 1)]
            yta = [tot([t], j - 12) for j in range(k - mm + 1, k + 1)]
            yy = growth(sum(ytd), sum(yta)) if None not in ytd + yta else None
            best = V[t][k] >= max(v for v in V[t] if v)
            cells = "".join("<td class=\"e\"></td>" if (v := growth(at(t, i), at(t, i - 12))) is None else f'<td class="q" style="{shade(v, zh)}">{pct(v).rstrip("%")}</td>' for i in H)
            body += (f'<tr data-t="{t}"><th><button type="button">{esc(NM[t])}</button><small>{t}{T("，已含在纬创里", ", inside Wistron") if t in INSIDE else ""}</small></th>{cells}'
                     f'<td class="v">{money(V[t][k], False).replace("NT$", "")}</td><td class="{cls(growth(V[t][k], at(t, k - 1))).strip()}">{pct(growth(V[t][k], at(t, k - 1)), 1)}</td><td class="{cls(yy).strip()}">{pct(yy, 1)}</td><td>{T("新高", "Record") if best else ""}</td></tr>')
    head = "".join(f'<th>{short(i)}{f"<small>{ym(i)[0]}</small>" if ym(i)[1] == 1 or i == H[0] else ""}</th>' for i in H)
    nrec = sum(V[t][-1] >= max(v for v in V[t] if v) for t in ALL)
    part = (T(f"{month(top)}已有 {len(late)} 家公布，合计数等全部公布后再更新。", f"{len(late)} of {len(ALL)} have reported {month(top)}; the totals wait for the rest.") if late else "")
    b += (f'<section class="ht"><div class="hd"><div><h2>{T(f"{len(ALL)} 家公司，{nrec} 家刚创单月新高", f"{len(ALL)} companies, {nrec} at a monthly record")}</h2>'
          f'<p class="sub">{T("格子里是营收同比，单位 %。点公司名，上面的图换成它。", "Cells show revenue growth on the year, in %. Click a company to chart it above.")}{part}</p></div>{zx_ui.share_button(lang, "map", T("各公司同比", "growth by company"))}</div>'
          f'<div class="tw"><table class="hm n"><thead><tr><th>{T("公司", "Company")}</th>{head}<th>{T("最新营收", "Latest, NT$")}</th><th>{T("环比", "Month")}</th><th>{T("今年累计", "Year to date")}</th><th></th></tr></thead><tbody>{body}</tbody></table></div>'
          f'<p class="nt">{T("环比是和上个月比，今年累计是 1 月到最新月份的合计和去年同期比。1、2 月受春节早晚影响，单月同比会大起大落，两个月合起来看更准。新高指 2015 年以来（日月光从 2018 年 4 月、力积电从 2019 年 1 月、纬颖从 2016 年 1 月算起）。", "Month compares with the month before; year to date compares January to the latest month with the same months last year. January and February swing with the date of Lunar New Year and are best read together. Records count from 2015 (ASE from April 2018, PSMC from January 2019, Wiwynn from January 2016).")}</p></section>')

    # ---- what the companies said (the filings are in Chinese)
    if zh:
        said = []
        for t in ALL:
            nt = C[t].get("note")
            i = len(V[t]) - 1
            y = growth(V[t][i], at(t, i - 12))
            if nt and nt[0] == "%d-%02d" % ym(i) and y is not None and len(nt[1]) <= 60 and not BLAND.match(s := t2s(nt[1]).replace("伺服器", "服务器").replace(",", "，").rstrip("。")):
                said.append((abs(y), t, y, s))
        said = sorted(said, reverse=True)[:9]
        if len(said) >= 4:
            b += (f'<section class="sy"><h2>公司自己怎么解释</h2><p class="sub">营收变动大的时候，公司要在申报里写原因。下面是几条说得比较具体的，{month(n)}。</p><dl>'
                  + "".join(f'<div><dt>{esc(NM[t])}<b class="n{cls(y)}">{pct(y)}</b></dt><dd>{esc(s)}</dd></div>' for _a, t, y, s in said) + "</dl></section>")

    tsm = [at("2330", i) for i in range(n - 2, n + 1)]
    qa = [(T("为什么要看台湾公司的月营收？", "Why watch monthly revenue in Taiwan?"),
           T("美股和 A股公司一个季度才公布一次营收，台湾的上市公司按规定每月 10 日前就要公布上个月的。先进芯片大多由台积电生产，AI 服务器大多由鸿海、广达、纬创这些公司组装，它们的月营收常被拿来提前判断英伟达和云厂商的需求。",
             "Companies in the US report quarterly; in Taiwan they must publish the previous month's revenue by the 10th. TSMC makes most advanced chips, and Foxconn, Quanta and Wistron assemble most AI servers, so their monthly figures are read as an early sign of demand at Nvidia and the cloud companies.")),
          (T(f"台积电 {month(n)}营收是多少？", f"What was TSMC's revenue in {month(n)}?"),
           T(f"{money(at('2330', n))}，环比 {pct(growth(at('2330', n), at('2330', n - 1)), 1)}，同比 {pct(growth(at('2330', n), at('2330', n - 12)), 1)}。最近三个月合计 {money(sum(tsm))}。",
             f"{money(at('2330', n))}, {pct(growth(at('2330', n), at('2330', n - 1)), 1)} on the month and {pct(growth(at('2330', n), at('2330', n - 12)), 1)} on the year. The last three months add up to {money(sum(tsm))}.")),
          (T("下一次什么时候更新？", "When is the next update?"),
           T(f"{month(n + 1)}的营收在下个月 10 日前公布，遇到假日可能顺延。这里每天检查，哪家先公布就先更新哪家。" if not late else f"{month(top)}的营收正在陆续公布，这里每天检查，哪家先公布就先更新哪家。",
             f"{month(n + 1)} figures are due by the 10th of the following month, later if that is a holiday. This page checks every day and adds each company as it reports.")),
          (T("这些数字有什么局限？", "What are the limits of these figures?"),
           T("月营收是公司自己结算、未经会计师审计的合并营收，只有收入，没有利润。金额以新台币计，美元汇率变动也会影响同比。合计里不含纬颖，因为它的营收已经并在纬创里。",
             "They are unaudited consolidated sales with no profit figure. They are in Taiwan dollars, so moves in the US dollar affect growth. Wiwynn is left out of the totals because Wistron already consolidates it."))]
    b += (f'<section class="qa"><h2>{T("怎么看这组数", "Reading the figures")}</h2><div>' + "".join(f"<details{' open' if i == 0 else ''}><summary>{q}</summary><p>{a}</p></details>" for i, (q, a) in enumerate(qa)) + "</div></section>"
          f'<section class="lk2"><p class="nt">{T("数据来自", "Data from the ")}<a href="https://openapi.twse.com.tw/" target="_blank" rel="noopener">{T("台湾证券交易所开放数据", "Taiwan Stock Exchange open data")}</a>{T("（每月营收汇总），历史和月初陆续公布的部分来自 ", " (monthly revenue of listed companies); history and early reporters from ")}<a href="https://finmindtrade.com/" target="_blank" rel="noopener">FinMind</a>{T("。分组由珍兴资本整理。仅供研究参考，不构成投资建议。", ". Groups by ZX Capital. For research, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/industry/ai/">{T("AI 算力和云厂商开支", "AI compute and cloud spending")}</a><a class="go" href="{p}/industry/memory/">{T("存储芯片价格", "Memory chip prices")}</a><a class="go" href="{p}/industry/optical/">{T("光模块", "Optical modules")}</a><a class="go" href="{p}/stock/NVDA.html">{T("英伟达", "Nvidia")}</a></p></section></main>')

    data = {"f": FIRST, "n": n, "sum": SUM, "g": [[x["k"], x["n"], x["ts"]] for x in G],
            "c": {t: [NM[t], [None if v is None else round(v / 1000) for v in V[t]]] for t in ALL}}
    ld = seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "temporalCoverage": f"2015-01/{ym(top)[0]}-{ym(top)[1]:02d}",
                 "isBasedOn": "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"},
                [(T("首页", "Home"), f"{p}/"), (T("行业研究", "Industry research"), f"{p}/industry/"), (T("台湾 AI 供应链月营收", "Taiwan AI supply chain revenue"), path)], qa, C_READ)
    zx_ui.page(lang, title, desc, path, b, "rev", data, current=URL, ld=ld, share="chart")
    return {"now": now, "y": growth(now, ago), "record": record, "run": run, "n": n}


def card(lang):
    """What the industry hub shows for this page: (values, big figure, small line)."""
    C = json.load(open(os.path.join(ROOT, "data", "tw_revenue.json"), encoding="utf-8"))["cos"]
    ts = [t for *_x, cs in GROUPS for t, *_n in cs if t not in INSIDE]
    n = min(len(C[t]["v"]) for t in ts)
    s = [sum(C[t]["v"][i] for t in ts) for i in range(FIRST, n)]
    y, m = ym(n - 1)
    return (s[::3][-32:] + [s[-1]], f"{s[-1] / 1e9:.2f} 万亿" if lang == "zh" else f"NT${s[-1] / 1e9:.2f}tn",
            f"新台币，{y} 年 {m} 月 {len(ts)} 家合计，同比 {pct(growth(s[-1], s[-13]))}" if lang == "zh" else f"{len(ts)} companies, {MON[m - 1]} {y}, {pct(growth(s[-1], s[-13]))} on the year")


def main():
    global C_READ
    g.OUT = ROOT
    J = json.load(open(os.path.join(ROOT, "data", "tw_revenue.json"), encoding="utf-8"))
    C_READ = J["read"]
    for lang in ("en", "zh"):
        r = build(lang, J["cos"])
    print("taiwan-revenue:", r)


if __name__ == "__main__":
    main()
