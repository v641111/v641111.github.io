"""/hk/ipo-grey/ and /zh/hk/ipo-grey/: grey-market prices of Hong Kong IPOs against their first day.

    python scripts/gen_hk_grey.py      offline; reads data/hk_grey.json (hk_grey.py) and data/hkipo_pages.json

Every return is against the offer price unless the words say otherwise, before costs.
"""
import datetime
import json
import os
import re
import statistics
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["gen_hk_grey"]
import gen_ipo_pages as ip  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
g, esc = zx_ui.g, zx_ui.esc
T_, day, mv, cls, hk, times = ip.T_, ip.day, ip.mv, ip.cls, ip.hk, ip.times
SITE = "https://www.zhitongcaijing.com"
DOMAIN = "https://zxcapitalgroup.com"
# grey-market return bands: from, up to
BANDS = ((-999, -5), (-5, 5), (5, 30), (30, 100), (100, 9999))


def ret(v, px):
    return round((v / px - 1) * 100, 2)


def rows():
    """One dict per IPO with a grey-market close, newest listing first."""
    G, A = json.load(open(os.path.join(ROOT, "data", "hk_grey.json"), encoding="utf-8")), ip.load()
    out = []
    for c, e in G.items():
        a = A.get(c) or {}
        if "c" not in e and "o" not in e or not a.get("name"):
            continue
        s, px = a.get("s") or {}, e["px"]
        r = dict(c=c, a=a, list=e["list"], date=e["date"], px=px, lot=e.get("lot") or a.get("lot"), o=e.get("o"), g=e.get("c"), d=e.get("d"), sub=a.get("sub"), odds=a["got"][0][2] if a.get("got") else None)
        r["go"] = ret(e["o"][1], px) if e.get("o") else None
        r["gc"] = ret(e["c"][1], px) if e.get("c") else None
        r["d1"] = ret(e["d"][3], px) if e.get("d") else a.get("d1")
        r["dop"] = ret(e["d"][0], px) if e.get("d") and e["d"][0] else None
        # closes after the first day, for the picture of the first two weeks
        f = s.get("f", 1)
        r["after"] = [float(f"{v * f:.5g}") for v in s["c"][1:10]] if s.get("start") == e["list"] else []
        out.append(r)
    return sorted(out, key=lambda r: (r["list"], r["c"]), reverse=True)


def med(v):
    return statistics.median(v) if v else 0


def build(lang, R, A):
    zh = lang == "zh"
    T, p, path = T_(zh), "/zh" if zh else "", ("/zh" if zh else "") + "/hk/ipo-grey/"
    nm = lambda r: unicodedata.normalize("NFKC", ip.names(r["c"], r["a"], zh)[0])  # noqa: E731
    B = [r for r in R if r["gc"] is not None and r["d1"] is not None]         # both ends known
    n = len(B)
    up, flat = [r for r in B if r["gc"] > 0], [r for r in B if r["gc"] <= 0]
    year = B[0]["list"][:4]
    held = [r for r in B if r["d1"] > r["gc"]]
    step = lambda r: ((1 + r["d1"] / 100) / (1 + r["gc"] / 100) - 1) * 100  # noqa: E731
    same = sum((r["gc"] > 0) == (r["d1"] > 0) for r in B)
    share = lambda k, q: round(k / q * 100) if q else 0  # noqa: E731
    title = T("港股新股暗盘：暗盘走势、历史汇总、与首日表现对比 | 珍兴资本", "Hong Kong IPO grey market: prices, history and the first day compared | ZX Capital")
    desc = T(f"{year} 年 {n} 只港股新股的暗盘盘初价、收盘价和首日表现。{len(up)} 只暗盘上涨，暗盘涨的新股首日收盘仍涨的占 {share(sum(r['d1'] > 0 for r in up), len(up))}%。可以查单只新股从暗盘到首日的走势。",
             f"Grey-market open and close of {n} Hong Kong IPOs in {year} against the first trading day. {len(up)} rose in the grey market.")
    bc = f'<div class="bc"><a href="{p}/">{T("首页", "Home")}</a><span>/</span><a href="{p}/hk/">{T("港股", "Hong Kong")}</a><span>/</span><span>{T("新股暗盘", "IPO grey market")}</span></div>'

    # ---- what is next, or tonight
    now, nxt = ip.NOW, []
    done = {r["c"] for r in R if r["gc"] is not None}
    for c, a in A.items():
        if c not in done and re.match(r"\d{4}-", a.get("grey") or "") and a["grey"] >= ip.TODAY and a.get("name"):
            nxt.append((a["grey"], c, a))
    nxt.sort(key=lambda x: x[:2])
    nx = ""
    if nxt:
        cards = ""
        for d, c, a in nxt[:8]:
            px = ip.hk(a["px"]) if a.get("px") else (hk(a["lo"]) if a["lo"] == a["hi"] else f'{hk(a["lo"])}{T(" 至 ", " to ")}{hk(a["hi"])}') if a.get("lo") else "—"
            cards += (f'<a href="{p}/hk/ipo/{c}.html"><small>{day(d, zh)}{"" if d[5:] in ("12-24", "12-31") else " 16:15"}</small><b>{esc(ip.names(c, a, zh)[0])}</b><span class="n">{T(f"招股价 {px}", f"HK${px}")}</span>'
                      + (f'<span class="n">{T("孖展 " + times(a["m"], 1), "margin " + times(a["m"], 0))}</span>' if a.get("m") is not None else "") + "</a>")
        nx = f'<div class="nx"><h2>{T("接下来的暗盘", "Coming up")}</h2><div>{cards}</div></div>'

    H = [f'<main class="gm"><header class="fh">{bc}<div class="tp"><div><h1>{T("新股暗盘", "IPO grey market")}</h1><p class="sub">'
         + T(f"{year} 年有数据的 {n} 只新股里，暗盘收涨 {len(up)} 只，中位数 {mv(med([r['gc'] for r in B]))}；首日收盘上涨 {sum(r['d1'] > 0 for r in B)} 只，中位数 {mv(med([r['d1'] for r in B]))}。",
             f"Of {n} IPOs with both prices in {year}, {len(up)} closed up in the grey market (median {mv(med([r['gc'] for r in B]))}) and {sum(r['d1'] > 0 for r in B)} on the first day (median {mv(med([r['d1'] for r in B]))}).")
         + f'</p></div><div class="pf"><b class="n">{share(same, n)}%</b><small>{T("暗盘和首日同涨或同跌", "same direction on day one")}</small></div></div></header>{nx}']

    # ---- one IPO: from the offer price through the grey market to the first days
    opts = "".join(f'<option value="{r["c"]}">{esc(nm(r))} {r["c"]}</option>' for r in R)
    H.append(f'<section class="one"><div class="cts"><h2 id="oh"></h2><span class="r" id="os"></span></div><div class="cts"><select id="pk" aria-label="{T("选一只新股", "Pick an IPO")}">{opts}</select><div class="chips" id="ch"></div></div>'
             f'<div class="ow"><svg class="ch" id="op" role="img" aria-label="{T("从招股价到暗盘再到上市后的价格", "From the offer price through the grey market to the first days")}"></svg><dl id="od"></dl></div><p class="nt" id="on"></p></section>')

    # ---- against the first day
    bands = ""
    for lo, hi in BANDS:
        L = [r for r in B if lo <= r["gc"] < hi]
        if not L:
            continue
        name = (T(f"跌 {-hi}% 以上", f"Down over {-hi}%") if lo < -900 else T(f"涨 {lo}% 以上", f"Up over {lo}%") if hi > 9000 else T(f"正负 {hi}% 以内", f"Within {hi}%") if lo < 0 else T(f"涨 {lo}% 到 {hi}%", f"Up {lo}% to {hi}%"))
        h = sum(r["d1"] > r["gc"] for r in L)
        s = med([step(r) for r in L])
        bands += (f'<tr><th>{name}</th><td>{len(L)}</td><td><span class="bw"><i style="width:{share(h, len(L))}%"></i></span><span class="bn">{T(f"{h} 只", str(h))}</span></td><td class="{cls(s)}">{mv(s)}</td><td>{sum(r["d1"] > 0 for r in L)}</td></tr>')
    ms = med([step(r) for r in B])
    fu, ff = sum(r["d1"] > 0 for r in up), sum(r["d1"] > 0 for r in flat)
    H.append(f'<section class="light"><h2 id="vh">{T("暗盘卖，还是等首日", "Sell in the grey market, or wait for day one")}</h2><p class="sub">'
             + T(f"{len(held)} 只首日收盘比暗盘收盘高，{n - len(held)} 只更低或持平，中位数 {mv(ms)}。暗盘上涨的 {len(up)} 只，首日收盘仍高过招股价的有 {fu} 只；暗盘没涨的 {len(flat)} 只，首日翻红的有 {ff} 只。",
                 f"{len(held)} closed day one above the grey-market close and {n - len(held)} at or below it; the median step was {mv(ms)}. Of {len(up)} up in the grey market {fu} still closed above the offer; of the {len(flat)} that were not, {ff} did.")
             + f'</p><div class="vs"><div><svg class="ch" id="sx" role="img" aria-label="{T("每只新股的暗盘涨跌和首日涨跌", "Grey-market and first-day return of each IPO")}"></svg><div class="lg"><span><i style="background:#6a45c4"></i>{T("首日收盘比暗盘高", "Day one closed higher")}</span><span><i style="background:#c0701c"></i>{T("首日收盘比暗盘低", "Day one closed lower")}</span></div></div>'
             f'<div class="tw"><table class="bd n"><thead><tr><th>{T("暗盘收盘", "Grey close")}</th><th>{T("只数", "IPOs")}</th><th>{T("首日比暗盘高", "Day one higher")}</th><th>{T("中位数变动", "Median step")}</th><th>{T("首日高于招股价", "Above offer")}</th></tr></thead><tbody>{bands}</tbody></table>'
             f'<p class="nt">{T("变动从暗盘收盘价算到首日收盘价。每档只有几只到几十只，只能看个大概，不是概率。", "The step runs from the grey-market close to the first-day close. Each band holds a few to a few dozen IPOs: a rough guide, not odds.")}</p></div></div></section>')

    # ---- by month
    H.append(f'<section><h2 id="mh">{T("每个月的冷热", "Month by month")}</h2><p class="sub">{T("每月上市新股的涨幅中位数，按上市月份算。", "Median return of the IPOs listed each month.")}</p><div class="lg"><span><i style="background:var(--violet)"></i>{T("暗盘收盘", "Grey-market close")}</span><span><i style="background:var(--sky)"></i>{T("首日收盘", "First-day close")}</span></div><svg class="ch" id="mo" role="img" aria-label="{T("每月中位数", "Monthly medians")}"></svg></section>')

    # ---- every IPO
    hd = T(["新股", "招股价", "暗盘盘初", "暗盘收盘", "一手账面", "首日开盘", "首日收盘", "首日比暗盘", "最终认购"], ["IPO", "Offer", "Grey, early", "Grey close", "One lot, HK$", "Day-one open", "Day-one close", "Against grey", "Cover"])
    keys = (None, "px", "go", "gc", "pl", "dop", "d1", "st", "sub")
    body = ""

    def two(v, r):
        return f'<td data-v="{r}"><b class="{cls(r)}">{mv(r)}</b><small>{hk(v)}</small></td>' if r is not None and v else f'<td data-v="{r}"><b class="{cls(r)}">{mv(r)}</b></td>' if r is not None else '<td data-v="">—</td>'
    for i, r in enumerate(R):
        pl = round((r["g"][1] - r["px"]) * r["lot"]) if r["g"] and r["lot"] else None
        st = step(r) if r["gc"] is not None and r["d1"] is not None else None
        d = r["d"] or [None] * 4
        body += (f'<tr data-c="{r["c"]}" data-q="{esc((nm(r) + " " + r["a"]["name"] + " " + (r["a"].get("en") or "") + " " + r["c"]).lower())}"{" class=x" if i >= 25 else ""}><th><a href="{p}/hk/ipo/{r["c"]}.html">{esc(nm(r))}</a><small>{r["c"]} · {day(r["list"], zh)}{T("上市", "")}</small></th>'
                 f'<td data-v="{r["px"]}">{hk(r["px"])}</td>{two(r["o"] and r["o"][1], r["go"])}{two(r["g"] and r["g"][1], r["gc"])}'
                 + (f'<td data-v="{pl}" class="{cls(pl)}">{f"{pl:+,}".replace("-", "−")}</td>' if pl is not None else '<td data-v="">—</td>')
                 + two(d[0], r["dop"]) + two(d[3], r["d1"]) + (f'<td data-v="{st:.2f}" class="{cls(round(st, 1))}">{mv(st)}</td>' if st is not None else f'<td data-v="">{T("未上市", "Not yet") if r["list"] >= ip.TODAY else "—"}</td>')
                 + (f'<td data-v="{r["sub"]}">{times(r["sub"], zh)}</td>' if r["sub"] else '<td data-v="">—</td>') + "</tr>")
    H.append(f'<section class="all"><div class="cts"><h2 id="ah">{T(f"全部 {len(R)} 只", f"All {len(R)}")}</h2></div><div class="cts"><div class="sg" id="fl"><button class="on" data-v="">{T("全部", "All")}</button><button data-v="u">{T("暗盘涨", "Grey up")}</button><button data-v="d">{T("暗盘跌", "Grey down")}</button><button data-v="t">{T("涨跌反转", "Reversed")}</button></div>'
             f'<input id="q" type="search" placeholder="{T("名称或代码", "Name or code")}" aria-label="{T("搜索新股", "Search")}"></div>'
             '<div class="tw"><table class="pt n cut" id="tb"><thead><tr>' + "".join("<th>" + (f'<button type="button" data-k="{k}">{h}</button>' if k else h) + "</th>" for h, k in zip(hd, keys)) + f'</tr></thead><tbody>{body}</tbody></table></div><button class="more" id="mr" type="button">{T("展开全部", "Show all")}</button>'
             f'<p class="nt">{T("百分比都和招股价比，“首日比暗盘”是首日收盘和暗盘收盘比。一手账面是按暗盘收盘价算的港元盈亏，没扣费用。暗盘各家券商报价不同，这里用的是利弗莫尔证券的报价，极个别是富途的。", "Percentages are against the offer price, except the last step, which compares the first-day close with the grey-market close. One lot is the paper result at the grey-market close before fees. Brokers run separate grey markets; these are Livermore Securities quotes, Futu in a couple of cases.")}</p></section>')

    big = max(B, key=lambda r: r["gc"])
    low = min(B, key=lambda r: r["gc"])
    qa = [(T("港股新股暗盘是什么？几点开始？", "What is the Hong Kong IPO grey market, and when is it open?"),
           T("新股上市前一个交易日收市后，部分券商让客户在自己的系统里先买卖，叫暗盘，一般是 16:15 到 18:30，遇上半日市会提前。它不经过港交所，各家券商的价格会有差别，成交也比首日少得多。", "After the close on the day before an IPO lists, some brokers let their clients trade it on in-house systems, usually from 16:15 to 18:30 and earlier on half days. It does not go through the exchange, prices differ between brokers and volume is thin.")),
          (T("暗盘涨，首日也会涨吗？", "Does a gain in the grey market carry into the first day?"),
           T(f"{year} 年到现在，暗盘收涨的 {len(up)} 只里，{fu} 只首日收盘也高于招股价。但首日收盘比暗盘收盘还高的只有 {sum(r['d1'] > r['gc'] for r in up)} 只，方向常常一致，幅度不一定保得住。", f"So far in {year}, {fu} of the {len(up)} IPOs that rose in the grey market also closed day one above the offer. Only {sum(r['d1'] > r['gc'] for r in up)} of them closed above the grey-market price.")),
          (T(f"{year} 年暗盘涨得最多和跌得最多的是哪只？", f"Which IPOs moved most in the grey market in {year}?"),
           T(f"涨得最多的是{nm(big)}（{big['c']}），暗盘收盘{mv(big['gc'])}，首日收盘{mv(big['d1'])}；跌得最多的是{nm(low)}（{low['c']}），暗盘收盘{mv(low['gc'])}，首日收盘{mv(low['d1'])}。", f"{nm(big)} ({big['c']}) rose most, {mv(big['gc'])} in the grey market and {mv(big['d1'])} on day one. {nm(low)} ({low['c']}) fell most, {mv(low['gc'])} and {mv(low['d1'])}."))]
    H.append(f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details{'' if i else ' open'}><summary>{esc(x)}</summary><p>{esc(y)}</p></details>" for i, (x, y) in enumerate(qa)) + "</div>"
             f'<div class="lk"><a class="go" href="{p}/hk/ipo/">{T("打新日历", "IPO calendar")}</a><a class="go" href="{p}/hk/ipo-odds/">{T("新股中签率预测", "Allotment odds")}</a><a class="go" href="{p}/calculator/hk-ipo/">{T("打新资金分配", "Plan your IPO money")}</a></div>'
             f'<p class="nt">{T("暗盘价来自智通财经的新股暗盘报道，每只都附原文链接；首日和之后的股价来自雅虎财经；认购倍数来自港交所配发结果。暗盘当晚更新。仅供参考，不构成投资建议。", "Grey-market prices from Zhitong Finance reports, linked for every IPO; first-day and later prices from Yahoo Finance; cover from HKEX allotment results. Updated on the evening itself. For reference only, not investment advice.")}</p></section></main>')

    months = {}
    for r in B:
        months.setdefault(r["list"][:7], []).append(r)
    D = dict(r=[[r["c"], nm(r), r["list"], r["date"], r["px"], r["lot"], r["o"], r["g"], r["d"], r["after"], r["d1"], r["sub"]] for r in R], src=SITE,
             m=[[k, round(med([r["gc"] for r in v]), 1), round(med([r["d1"] for r in v]), 1), len(v)] for k, v in sorted(months.items())])
    ld = seo.ld({"@type": "Dataset", "name": title, "description": desc, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("港股", "Hong Kong"), f"{p}/hk/"), (T("新股暗盘", "IPO grey market"), path)], qa, ip.TODAY)
    zx_ui.page(lang, title, desc, path, "".join(H), "grey", D, current="/hk/ipo-grey/", ld=ld, extra_js=("share.js",), css=("shr.css",))


def main():
    g.OUT = ROOT
    A, R = ip.load(), rows()
    ip.results(A)
    for lang in ("en", "zh"):
        build(lang, R, A)
    print(f"wrote /hk/ipo-grey/ and /zh/hk/ipo-grey/: {len(R)} IPOs")


if __name__ == "__main__":
    main()
