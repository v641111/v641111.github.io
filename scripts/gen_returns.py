# -*- coding: utf-8 -*-
"""/returns/ and /zh/returns/: some forty assets ranked by what they did this year and over 1, 3, 5 and 10 years.

    python scripts/returns_data.py    refreshes data/returns.json
    python scripts/gen_returns.py     writes the two pages (offline)

The homepage carries a short version of the same ranking: home_rows().
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_returns"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc
DOMAIN, URL = "https://zxcapitalgroup.com", "/returns/"
# followed year by year: broad enough to cover the kinds, few enough to read
# with a short name for the narrow columns of the picture
CORE = {"btc": ("比特币", "Bitcoin"), "qqq": ("纳指100", "Nasdaq"), "spx": ("标普500", "S&P 500"), "hs300": ("沪深300", "CSI 300"), "hsi": ("恒生", "HSI"),
        "n225": ("日经", "Nikkei"), "sensex": ("印度", "India"), "gold": ("黄金", "Gold"), "oil": ("布油", "Brent"), "copper": ("铜", "Copper"),
        "tlt": ("美长债", "T-bonds"), "cash": ("美元", "Cash"), "mt": ("茅台", "Moutai"), "lv": ("LV", "LVMH")}
HOME = ["spx", "qqq", "dji", "sh", "hs300", "cyb", "hsi", "hstech", "n225", "gold", "silver", "oil", "copper", "btc", "eth", "mt", "lv", "nvda", "tlt", "cash"]


def load():
    with open(os.path.join(ROOT, "data", "returns.json"), encoding="utf-8") as f:
        return json.load(f)


def link(u, p):
    return "/zh" + u[3:] if u.startswith("zh:") else p + u if u else ""


def home_rows():
    """[key, (zh, en), kind, link, this year, 3 years, 10 years] for the homepage."""
    d = load()
    by = {r["k"]: r for r in d["rows"]}
    val = lambda r, k: (r["r"]["own"].get(k) or [None])[0]  # noqa: E731
    return dict(asof=d["asof"], n=len(d["rows"]), rows=[[k, (by[k]["zh"], by[k]["en"]), by[k]["c"], by[k]["u"], *(val(by[k], x) for x in ("ytd", "y3", "y10"))]
                                                       for k in HOME if k in by])


def pct(v):
    return f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):.{0 if abs(v) >= 100 else 1}f}%"


def build(lang, d):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path, rows = p + URL, d["rows"]
    nm = lambda r: r["zh" if zh else "en"]  # noqa: E731

    def rank(k):
        return sorted((r for r in rows if k in r["r"]["own"]), key=lambda r: -r["r"]["own"][k][0])

    def few(L, k):
        return T("、", ", ").join(f"{nm(r)}{T('', ' ')}{pct(r['r']['own'][k][0])}" for r in L)

    Y, T3, T10 = rank("ytd"), rank("y3"), rank("y10")
    title = T("大类资产排行", "Asset Returns, Ranked")
    now = Y[0]["r"]["own"]["ytd"][0], Y[-1]["r"]["own"]["ytd"][0]
    lead = T(f"今年以来，{nm(Y[0])}涨得最多，{pct(now[0])}；{nm(Y[-1])}跌得最多，{pct(now[1])}。",
             f"This year, {nm(Y[0])} leads at {pct(now[0])} and {nm(Y[-1])} trails at {pct(now[1])}.")
    # the ranking for this year is in the HTML; the script redraws it for whatever is chosen
    kd = {"ix": "#7cd6f0", "cm": "#f2b56b", "cr": "#a684e6", "co": "#e08bc6", "bd": "#9aa0d4"}
    ln = lambda r: math.log(1 + r["r"]["own"]["ytd"][0] / 100)  # noqa: E731
    hi, lo = max(0, ln(Y[0])), min(0, ln(Y[-1]))
    z = -lo / (hi - lo) * 100
    tb = ""
    for i, r in enumerate(Y):
        v, dd = r["r"]["own"]["ytd"]
        w, u = abs(ln(r)) / (hi - lo) * 100, link(r["u"], p)
        tag = "a" if u else "div"
        tb += (f'<{tag} class="rw"{f""" href="{u}\"""" if u else ""} style="--c:{kd[r["c"]]}"><span class="n">{i + 1}</span><span><i class="kd"></i>{esc(nm(r))}</span>'
               f'<span class="br" style="--z:{z:.2f}%"><i style="left:{z - w if v < 0 else z:.2f}%;width:{w:.2f}%"></i></span><b class="n {"up" if v > 0 else "dn"}">{pct(v)}</b>'
               f'<span class="n"></span><span class="n">{pct(dd)}</span><span class="n">{1e4 * (1 + v / 100):,.0f}</span></{tag}>')
    asof = d["asof"].replace("-", "/") if zh else d["asof"]
    by = {r["k"]: r for r in rows}
    own = lambda k, x: pct(by[k]["r"]["own"][x][0])  # noqa: E731
    qas = [(T("今年以来哪类资产涨得最多？", "Which assets have done best this year?"),
            T(f"截至 {asof}，前五名是{few(Y[:5], 'ytd')}；最后五名是{few(Y[-5:], 'ytd')}。", f"To {asof}, the top five are {few(Y[:5], 'ytd')}; the bottom five are {few(Y[-5:], 'ytd')}.")),
           (T("近三年和近十年呢？", "And over three and ten years?"),
            T(f"近三年前五名是{few(T3[:5], 'y3')}。近十年前五名是{few(T10[:5], 'y10')}；同期标普500 {own('spx', 'y10')}，黄金 {own('gold', 'y10')}，沪深300 {own('hs300', 'y10')}。",
              f"Over three years the top five are {few(T3[:5], 'y3')}. Over ten they are {few(T10[:5], 'y10')}, against {own('spx', 'y10')} for the S&P 500, {own('gold', 'y10')} for gold and {own('hs300', 'y10')} for the CSI 300.")),
           (T("涨跌是怎么算的，含分红吗？", "How are the changes worked out? Are dividends counted?"),
            T("股票、股指和美国地产股只算价格涨跌，不含分红。债券和现金的收益主要来自利息，所以把利息算进去。美国长期国债用 TLT，美元现金用 BIL，中国国债用国债ETF（511010），美国地产股用 VNQ，它持有的是收租的上市地产公司，不是房价。",
              "Shares, stock indexes and US REITs count price moves only, without dividends. Bonds and cash earn mostly through interest, so that is included. Long Treasuries are TLT, US cash is BIL, China bonds are the 511010 fund and US REITs are VNQ, a fund of listed landlords rather than house prices.")),
           (T("石油、黄金这些用的是什么价格？", "Which prices stand for oil, gold and the like?"),
            T("石油是布伦特原油期货，黄金、白银、铜、天然气和咖啡豆是美国期货主力合约的价格。期货到期要换月，真去买商品基金，长期收益通常和这里的价格涨跌不一样。",
              "Oil is Brent futures; gold, silver, copper, natural gas and coffee are the front US futures contract. Contracts have to be rolled, so a commodity fund's long-run return usually differs from these price moves.")),
           (T("换成人民币或美元有什么区别？", "What does the currency switch change?"),
            T(f"默认每种资产用自己的货币算。日经225 近十年按日元是 {own('n225', 'y10')}，折成人民币是 {pct(by['n225']['r']['cny']['y10'][0])}，差别来自日元贬值。",
              f"By default each asset is measured in its own currency. The Nikkei 225 is {own('n225', 'y10')} over ten years in yen but {pct(by['n225']['r']['usd']['y10'][0])} in dollars, because the yen fell."))]
    faq = "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for i, (q, a) in enumerate(qas))
    seg = lambda i, o: f'<div class="sg" id="{i}">' + "".join(f'<button data-v="{v}"{"" if n else " class=on"}>{t}</button>' for n, (v, t) in enumerate(o)) + "</div>"  # noqa: E731
    h = (f'<header class="scr"><div class="top"><div><h1>{title}</h1><p class="st" id="st">{lead}</p></div>'
         '<div class="sgs">' + seg("pr", [("ytd", T("今年以来", "This year")), ("y1", T("近一年", "1Y")), ("y3", T("近三年", "3Y")), ("y5", T("近五年", "5Y")), ("y10", T("近十年", "10Y"))])
         + seg("cr", [("own", T("原币", "Local")), ("cny", T("人民币", "CNY")), ("usd", T("美元", "USD"))] if zh else [("own", "Local"), ("usd", "USD"), ("cny", "CNY")])
         + f'</div></div><div class="kr" id="kr"><div class="kf" id="kf"></div></div><div class="sky" id="sky"></div><p class="nt" id="un"></p></header>'
         f'<section class="light"><h2 id="lh">{T("今年以来，一项项看", "This year, line by line")}</h2><div class="tb" id="tb">{tb}</div>'
         f'<p class="nt">{T(f"数据截至 {asof}。股票只算价格、不含分红，债券和现金含利息。价格来自雅虎财经和腾讯财经。仅供参考，不构成投资建议。", f"To {asof}. Shares are price only, without dividends; bonds and cash include interest. Prices from Yahoo Finance and Tencent Finance. For reference only, not investment advice.")}</p></section>'
         f'<section><h2 id="qh">{T("没有谁能一直排在前面", "Nothing stays on top")}</h2><p class="sub" id="qs"></p>'
         f'<div class="qs" tabindex="0" aria-label="{T("每年的资产排行，可左右滑动", "Each year ranked; scrolls sideways")}"><div class="qt" id="qt"></div></div>'
         f'<p class="nt">{T("每一列是一年，从上到下按当年涨跌排，各按自己的货币计价。", "Each column is a year, best at the top, each asset in its own currency.")}</p></section>'
         f'<section class="qa" style="padding-top:0"><h2>{T("常见问题", "Questions")}</h2><div>{faq}</div></section>')
    years = [str(int(d["asof"][:4]) - i) for i in range(9, -1, -1)]
    data = dict(asof=d["asof"], years=years, core={k: v[0 if zh else 1] for k, v in CORE.items() if k in by},
                rows=[dict(k=r["k"], n=nm(r), c=r["c"], u=link(r["u"], p), r=r["r"], y=r["y"], s=r["since"]) for r in rows])
    n = len(rows)
    desc = lead + T(f"黄金、比特币、石油、标普500、纳指100、A股、恒生科技、贵州茅台、LV 等 {n} 种资产，按今年、近三年、近十年的涨跌排名，每个交易日更新。",
                    f" {n} assets, from gold, bitcoin and oil to the S&P 500, China indexes and LVMH, ranked over this year, 3 and 10 years.")
    ld = seo.ld({"@type": "Dataset", "name": title, "description": desc, "url": DOMAIN + path,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}, "isAccessibleForFree": True},
                [(T("首页", "Home"), p + "/"), (title, path)], qas, d["asof"])
    zx_ui.page(lang, T("大类资产排行：黄金、比特币、石油、美股、A股今年和十年涨跌对比 | 珍兴资本", "Asset returns ranked: gold, bitcoin, oil, stocks, this year and over 10 years | ZX Capital"),
               desc[:155], path, h, "returns", data, URL, ld, extra_js=("rank.js",), css=("rank.css",))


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
    print("wrote /returns/ and /zh/returns/")


if __name__ == "__main__":
    main()
