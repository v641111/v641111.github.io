# -*- coding: utf-8 -*-
"""/us/fear-index/ and /zh/us/fear-index/: the ZX fear index, and the strip on /us/ that leads to it.

    python scripts/fear_data.py    refreshes data/fear.json (how the index is built is described there)
    python scripts/gen_fear.py     writes the two pages (offline)

zx_hub.py calls strip() for the US market page.
"""
import json
import math
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_fear"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/us/fear-index/"
# five equal steps from calm to panic
WORDS = [("亢奋", "Euphoric"), ("乐观", "Upbeat"), ("平静", "Neutral"), ("紧张", "Nervous"), ("恐慌", "Panic")]
COLS = ["#7cd6f0", "#8aa8ee", "#a684e6", "#f2a65a", "#ff6464"]


def load():
    with open(os.path.join(ROOT, "data", "fear.json"), encoding="utf-8") as f:
        return json.load(f)


def step(v):
    return min(4, int(v // 20))


def word(v, zh):
    return WORDS[step(v)][0 if zh else 1]


def pct(v, d=1):
    v = round(v, d) or 0
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.{d}f}%"


def cell(v):
    return "—" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{pct(v)}</span>'


def day(s, zh):
    return f"{s[:4]} 年 {int(s[5:7])} 月 {int(s[8:])} 日" if zh else s


def dial(v, zh, note):
    """The half-circle scale: five arcs, a pointer and the figure."""
    pt = lambda x, r: (150 - r * math.cos(math.pi * x / 100), 150 - r * math.sin(math.pi * x / 100))  # noqa: E731
    s = ""
    for i, c in enumerate(COLS):
        a, b = pt(i * 20 + .7, 122), pt(i * 20 + 19.3, 122)
        s += f'<path d="M{a[0]:.1f} {a[1]:.1f}A122 122 0 0 1 {b[0]:.1f} {b[1]:.1f}" style="stroke:{c};opacity:{1 if i == step(v) else .32}"/>'
    a, b = pt(v, 100), pt(v, 140)
    s += f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>'
    return (f'<svg class="dl" viewBox="0 0 300 172" role="img" aria-label="{esc(note)}">{s}<text x="150" y="128" class="v">{v:.0f}</text>'
            f'<text x="150" y="158" class="w" style="fill:{COLS[step(v)]}">{word(v, zh)}</text><text x="28" y="170">0</text><text x="272" y="170">100</text></svg>')


def lead(d, zh):
    """One or two sentences: where it is and how it got there."""
    v, w = d["now"], dict((k, x) for k, _, x in d["prev"])["w1"]
    a = f"现在 {v:.0f}，市场情绪{word(v, zh)}。" if zh else f"Now at {v:.0f}: {word(v, zh).lower()}."
    if step(v) != step(w):
        a += f"一周前还是 {w:.0f}（{word(w, zh)}）。" if zh else f" A week ago it stood at {w:.0f} ({word(w, zh).lower()})."
    else:
        a += f"一周前是 {w:.0f}，同一档。" if zh else f" A week ago it was {w:.0f}, the same step."
    return a


def strip(zh, p):
    """For the US market page: the reading, the scale and the past year."""
    d = load()
    v, ys = d["now"], d["y"]["v"][-252:]
    W, H = 600, 120
    y = lambda q: H - q / 100 * H  # noqa: E731
    pts = " ".join(f"{i / (len(ys) - 1) * W:.1f},{y(q):.1f}" for i, q in enumerate(ys))
    T = lambda a, b: a if zh else b  # noqa: E731
    return (f'<section class="fx"><a href="{p}{URL}"><div><h2>{T("珍兴恐慌指数", "ZX fear index")}</h2><p class="fv"><b class="n">{v:.0f}</b><span style="color:{COLS[step(v)]}">{word(v, zh)}</span></p>'
            f'<div class="fs" aria-hidden="true">{"".join(f"<i style=background:{c}></i>" for c in COLS)}<u style="left:{v:.1f}%"></u></div>'
            f'<div class="fe"><span>{T("0 亢奋", "0 euphoric")}</span><span>{T("100 恐慌", "100 panic")}</span></div></div>'
            f'<div><p>{esc(lead(d, zh))}</p><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="{T("近一年走势", "The past year")}"><rect width="{W}" height="{H * .2:.0f}"/>'
            f'<polyline points="{pts}"/></svg><div class="fe"><span>{T("近一年，红色区域是恐慌", "Past year; the red band is panic")}</span><span class="go">{T("看历史和六项指标", "History and the six parts")}</span></div></div></a></section>')


def parts(d, zh):
    """The six scores: (key, name, what it reads now), most fearful first."""
    r, T = d["read"], (lambda a, b: a if zh else b)
    pp = lambda v, a, b: T(f"近 20 天{a if v >= 0 else b} {abs(v):.1f} 个百分点", f"{'ahead' if v >= 0 else 'behind'} by {abs(v):.1f} points over 20 days")  # noqa: E731
    L = [("vix", T("波动率 VIX", "VIX"), T(f"{r['vix']:.2f}，三年中位数 {r['vixmed']}", f"{r['vix']:.2f}; three-year median {r['vixmed']}")),
         ("term", T("VIX 和三个月 VIX 的比", "VIX against 3-month VIX"), T(f"{r['term']:.2f}，大于 1 说明眼前最让人担心", f"{r['term']:.2f}; above 1 the worry is about right now")),
         ("mom", T("标普 500 和 125 日均线", "S&P 500 and its 125-day average"), T(f"在均线{'上' if r['mom'] >= 0 else '下'}方 {abs(r['mom']):.1f}%", f"{abs(r['mom']):.1f}% {'above' if r['mom'] >= 0 else 'below'} it")),
         ("breadth", T("跌破 50 日线的板块", "Sectors below their 50-day average"), T(f"{r['breadth'][1]} 个板块里有 {r['breadth'][0]} 个", f"{r['breadth'][0]} of {r['breadth'][1]}")),
         ("junk", T("高收益债和国债", "High-yield bonds and Treasuries"), T("高收益债", "High yield ") + pp(r["junk"], "多赚", "少赚")),
         ("haven", T("股票和长期国债", "Stocks and long Treasuries"), T("股票", "Stocks ") + pp(r["haven"], "多赚", "少赚"))]
    return sorted(((k, n, t, *d["parts"][k]) for k, n, t in L), key=lambda x: -x[3])


def build(lang, d):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, path = "/zh" if zh else "", ("/zh" if zh else "") + URL
    v, title = d["now"], T("珍兴恐慌指数", "ZX Fear Index")
    ld_ = lead(d, zh)
    nm = {"d1": T("上一个交易日", "Day before"), "w1": T("一周前", "A week ago"), "m1": T("一个月前", "A month ago"), "y1": T("一年前", "A year ago")}
    was = "".join(f'<div title="{q}"><small>{nm[k]}</small><b class="n">{x:.0f}</b><span style="color:{COLS[step(x)]}">{word(x, zh)}</span></div>' for k, q, x in d["prev"])
    b, eps, falls = d["bands"], d["eps"], d["falls"]
    P = parts(d, zh)
    rows = "".join(f'<div><span>{esc(n)}<em>{esc(t)}</em></span><u><i style="width:{max(s, 1)}%;background:{COLS[step(s)]}"></i><s style="left:{w}%"></s></u><b class="n">{s}</b></div>' for _, n, t, s, w in P)
    hi = [x for x in P if x[3] >= 60]
    short = dict(vix=("VIX", "the VIX"), term=("短期 VIX", "the VIX curve"), mom=("股价走势", "the price trend"), breadth=("板块", "the sectors"), junk=("高收益债", "high-yield bonds"), haven=("股债对比", "stocks against bonds"))
    ph = (T(f"六项里只有{short[hi[0][0]][0]}还紧张", f"Only one of the six is tense: {short[hi[0][0]][1]}") if len(hi) == 1 else T("六项都不紧张", "None of the six is tense") if not hi else
          T("六项全都紧张", "All six are tense") if len(hi) == 6 else T(f"六项里有 {len(hi)} 项紧张", f"{len(hi)} of the six are tense"))
    # past panics
    low = min(x[3] for x in falls)
    fh = T(f"2008 年以来标普 500 有 {len(falls)} 次跌超 10%，指数每次都到过 {low} 以上", f"The S&P 500 has fallen 10% or more {len(falls)} times since 2008. Each time the index passed {low - 1}")
    gap, win = b[4]["y1"][0] - b[5]["y1"][0], b[4]["y1"][1] - b[5]["y1"][1]
    bh = (T(f"恐慌时买入，一年后平均多赚 {gap:.0f} 个百分点", f"Bought in a panic, the average year paid {gap:.0f} points more") if gap >= 1 else T("恐慌时买入，后来并没有更赚", "Buying in a panic has not paid more"))
    bs = T(f"指数在 80 以上的日子买入标普 500，一年后平均 {pct(b[4]['y1'][0])}，随便哪天买是 {pct(b[5]['y1'][0])}。", f"Bought with the index at 80 or more, the S&P 500 averaged {pct(b[4]['y1'][0])} a year later, against {pct(b[5]['y1'][0])} from any day.")
    bs += (T(f"赚钱的机会却差不多，{b[4]['y1'][1]}% 对 {b[5]['y1'][1]}%。", f" The odds of a gain were about the same, {b[4]['y1'][1]}% and {b[5]['y1'][1]}%.") if abs(win) <= 3 else
           T(f"赚钱的比例是 {b[4]['y1'][1]}%，平时是 {b[5]['y1'][1]}%。", f" It gained {b[4]['y1'][1]}% of the time, against {b[5]['y1'][1]}%."))
    ks = [("m1", T("1 个月后", "1 month")), ("m3", T("3 个月后", "3 months")), ("m6", T("半年后", "6 months")), ("y1", T("一年后", "1 year"))]
    bt = "".join(f'<tr{" class=all" if i == 5 else ""}><td>' + (T("随便哪天", "Any day") if i == 5 else f'<i style="background:{COLS[i]}"></i>{x["lo"]}–{x["hi"]} {WORDS[i][0 if zh else 1]}')
                 + f'</td><td>{x["share"]:.0f}%</td>' + "".join(f'<td><b>{pct(x[k][0])}</b><small>{T("赚钱", "up")} {x[k][1]}%</small></td>' for k, _ in ks) + "</tr>" for i, x in reversed(list(enumerate(b[:5]))) ) \
        + "".join(f'<tr class="all"><td>{T("随便哪天", "Any day")}</td><td>100%</td>' + "".join(f'<td><b>{pct(b[5][k][0])}</b><small>{T("赚钱", "up")} {b[5][k][1]}%</small></td>' for k, _ in ks) + "</tr>" for _ in "x")
    bad = sum(e["low"] <= -10 for e in eps)
    worst = min(eps, key=lambda e: e["low"])
    eh = T(f"冲到 80 不等于见底：{len(eps)} 次里有 {bad} 次又跌了 10% 以上", f"80 is not the bottom: {bad} of {len(eps)} times it fell another 10% or more")
    es = T(f"从第一天到 80 算起，往后半年里标普 500 最多又跌多少，中位数是 {pct(st.median(e['low'] for e in eps))}。最惨的是 {day(worst['d'], zh)}那次，又跌了 {abs(worst['low']):.0f}%。",
           f"Counted from the first day at 80, the median further fall over the next six months was {pct(st.median(e['low'] for e in eps))}. The worst began on {worst['d']}: another {abs(worst['low']):.0f}%.")
    row = lambda e: (f'<tr><td>{e["d"]}</td><td>{e["top"]}</td><td>{pct(e["low"]) if e["low"] else "0"}</td>' + "".join(f"<td>{cell(e[k])}</td>" for k in ("m3", "m6", "y1")) + "</tr>")  # noqa: E731
    head = "".join(f"<th>{x}</th>" for x in (T("第一天到 80", "First day at 80"), T("最高读数", "Highest"), T("半年内最多又跌", "Further fall, 6 months"), T("3 个月后", "3 months"), T("半年后", "6 months"), T("一年后", "1 year")))
    E = eps[::-1]
    et = f"<table><tr>{head}</tr>" + "".join(map(row, E[:10])) + "</table>"
    more = f'<details><summary>{T(f"更早的 {len(E) - 10} 次", f"The {len(E) - 10} before that")}</summary><div class="ft n" tabindex="0"><table><tr>{head}</tr>{"".join(map(row, E[10:]))}</table></div></details>' if len(E) > 10 else ""
    qas = [(T("现在美股恐慌吗？", "Is the US market panicking now?"),
            T(f"截至 {d['asof']} 收盘，珍兴恐慌指数是 {v:.0f}（{word(v, zh)}），比 2008 年以来 {d['below']}% 的交易日高。", f"At the close on {d['asof']} the ZX fear index was {v:.0f} ({word(v, zh).lower()}), higher than on {d['below']}% of sessions since 2008.")),
           (T("这个指数怎么算？", "How is it worked out?"),
            T("六项指标各打 0 到 100 分，分越高越害怕，再取平均，每项权重一样。除了“跌破 50 日线的板块”直接用比例，其他五项都是和自己最近三年比，看现在排在什么位置。每一天只和它之前的日子比，没有用到后来的数据。",
              "Six measures are each scored from 0 to 100, higher when investors are more afraid, and averaged with equal weights. Sectors below their 50-day average count as a plain share; the other five are ranked against their own last three years. Each day is compared only with days before it, so nothing uses later data.")),
           (T("和 VIX 有什么不同？", "How is it different from the VIX?"),
            T("VIX 只看期权市场预期的波动。这里还看股价走势、跌的板块多不多，以及资金有没有躲进国债。VIX 是其中一项，VIX 和三个月 VIX 的比是另一项。",
              "The VIX only measures the swings that options prices imply. This index also looks at the trend, how many sectors are falling and whether money is hiding in Treasuries. The VIX is one part of six and its ratio to the three-month VIX another.")),
           (T("为什么数字越大越恐慌？和 CNN 的恐惧与贪婪指数一样吗？", "Why does a higher number mean more fear? Is it CNN's Fear & Greed Index?"),
            T("不是同一个指数。这是珍兴资本自己算的，叫恐慌指数，所以越大越恐慌。CNN 那个方向相反，0 是极度恐惧，100 是极度贪婪。",
              "No. This one is ZX Capital's own and is named for fear, so higher means more fear. CNN's runs the other way: 0 is extreme fear and 100 extreme greed.")),
           (T("多久更新一次？", "How often is it updated?"), T("每个交易日美股收盘后更新一次，盘中不变。", "Once each trading day, after the US close. It does not move during the session."))]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for i, (q, a) in enumerate(qas))
    h = (f'<header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US stocks")}</a> <span>/</span> <span>{title}</span></div>'
         f'<div class="fg2"><div id="dl">{dial(v, zh, ld_)}</div><div><h1>{title}</h1><p class="st" id="st">{ld_}</p><div class="was">{was}</div>'
         f'<p class="nt" id="at">{T(f"{day(d["asof"], zh)}收盘。0 是最亢奋，100 是最恐慌。", f"Close of {d["asof"]}. 0 is the most euphoric, 100 the most afraid.")}</p></div></div></header>'
         f'<section class="hs"><h2>{fh}</h2><div class="hc"><div class="lg n"><span id="k1"></span><span><i style="background:#7cd6f0"></i>{T("标普 500，含分红", "S&P 500 with dividends")}</span>'
         f'<span id="k2"></span></div>'
         f'<div class="sg" id="rg"><button data-v="1">{T("近一年", "1Y")}</button><button data-v="3">{T("近三年", "3Y")}</button><button class="on" data-v="0">{T("2008 年以来", "Since 2008")}</button></div></div>'
         f'<div class="ch" id="ch"></div></section>'
         f'<section class="light"><h2>{ph}</h2><p class="sub">{T("每项 0 到 100 分，越高越害怕，平均就是指数。除了板块，分数都是和自己最近三年比。竖线是一周前。", "Each is scored 0 to 100, higher is more afraid; their average is the index. All but the sectors are ranked against their own last three years. The tick is a week ago.")}</p><div class="pts" id="pts">{rows}</div></section>'
         f'<section class="bn"><h2>{bh}</h2><p class="sub">{bs}</p><div class="ft bt n" tabindex="0"><table><tr><th>{T("买入那天的指数", "Index on the day")}</th><th>{T("占多少日子", "Share of days")}</th>{"".join(f"<th>{t}</th>" for _, t in ks)}</tr>{bt}</table></div></section>'
         f'<section style="padding-top:0"><h2>{eh}</h2><p class="sub">{es}</p><div class="ft n" tabindex="0">{et}</div>{more}'
         f'<p class="nt">{T("涨跌是标普 500（SPY，含分红）从第一天到 80 的收盘价算起。指数回到 60 以下才算一次结束。价格来自雅虎财经。过去的表现不代表以后，仅供参考，不构成投资建议。", "Moves are for the S&P 500 (SPY, dividends included) from the close of that first day. A spell ends when the index is back under 60. Prices from Yahoo Finance. The past does not predict the future; for reference only, not investment advice.")}</p></section>'
         f'<section class="qa" style="padding-top:0"><h2>{T("常见问题", "Questions")}</h2><div>{faq}</div></section>')
    data = dict(now=v, asof=d["asof"], cols=COLS, words=[w[0 if zh else 1] for w in WORDS], m=d["m"], y=d["y"], eps=[[e["d"], e["end"]] for e in eps],
                bands=[[x["lo"], x["hi"], x["y1"][0], x["y1"][1]] for x in b])
    desc = ld_ + T(f"综合 VIX、股价走势、板块、高收益债和国债六项，0 到 100 分，每个交易日更新，附 2008 年以来 {len(eps)} 次恐慌之后标普 500 的涨跌。",
                   f" Six measures from the VIX to Treasuries on a 0 to 100 scale, updated every trading day, with what the S&P 500 did after {len(eps)} panics since 2008.")
    ld = seo.ld({"@type": "Dataset", "name": title, "description": desc, "url": DOMAIN + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                [(T("首页", "Home"), p + "/"), (T("美股", "US stocks"), p + "/us/"), (title, path)], qas, d["asof"])
    zx_ui.page(lang, T("珍兴恐慌指数：美股今天恐慌吗？历史走势和恐慌后的涨跌 | 珍兴资本", "ZX Fear Index: is the US stock market panicking today? History since 2008 | ZX Capital"),
               desc[:155], path, h, "fear", data, "us", ld)


def sitemap():
    f = os.path.join(ROOT, "sitemap.xml")
    s = old = open(f, encoding="utf-8").read()
    for u in (URL, "/zh" + URL):
        if f"<loc>{DOMAIN}{u}</loc>" not in s:
            s = s.replace("</urlset>", f"  <url><loc>{DOMAIN}{u}</loc><changefreq>daily</changefreq><priority>0.8</priority></url>\n</urlset>")
    if s != old:
        open(f, "w", encoding="utf-8", newline="\n").write(s)


def main():
    g.OUT = ROOT
    d = load()
    for lang in ("en", "zh"):
        build(lang, d)
    sitemap()
    print("wrote /us/fear-index/ and /zh/us/fear-index/")


if __name__ == "__main__":
    main()
