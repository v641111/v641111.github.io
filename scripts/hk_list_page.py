# -*- coding: utf-8 -*-
"""The Hong Kong stock list, /hk/stock/ and /zh/hk/stock/ (called by gen_hk_stocks.main): the A-share list's design
(a_list_page.py, assets/zx/stocks.css, stocks.js). The English list has only the companies with an English page."""
import statistics

import hk_stock_page as pg
import seo
import zx_ui

esc = zx_ui.esc
DOMAIN = "https://zxcapitalgroup.com"
LOW, HIGH, FEW = 20, 80, 5


def write(lang, rows, asof):
    """rows: what gen_hk_stocks.facts() worked out per share."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p, k = ("/zh", 0) if zh else ("", 1)
    path, n = f"{p}/hk/stock/", len(rows)
    rows = sorted(rows, key=lambda x: -x["mc"])
    pep = lambda x: x["ph"]["below"] if x["ph"] else None  # noqa: E731
    by = {}
    for x in rows:
        if pep(x) is not None:
            by.setdefault(pg.ind(x, zh), []).append(pep(x))
    L = sorted(((i, len(v), statistics.median(v)) for i, v in by.items() if len(v) >= FEW), key=lambda t: (t[2], t[0]))
    ps = [pep(x) for x in rows if pep(x) is not None]
    low, high = sum(v <= LOW for v in ps), sum(v >= HIGH for v in ps)
    title = T(f"港股个股：{n} 只港股的股价、市盈率分位、股息率和港股通持股 | 珍兴资本", f"{n} Hong Kong stocks: price, P/E against its past, dividend yield | ZX Capital")
    lede = T(f"内地资金通过港股通持有的全部股票，加上京东、携程等没进港股通的热门公司，共 {n} 只。每只都有单独页面：当天走势、十年走势、市盈率历史、业绩、分红、内地资金持股和同行对比。",
             f"The {n} most followed companies in Hong Kong, each with its own page: today's chart, ten years of price, P/E history, results, dividends, mainland holdings and peers.")
    say = lambda xs: T("、", ", ").join(T(f"{i}（{m:.0f}%）", f"{i} ({m:.0f}%)") for i, _c, m in xs)  # noqa: E731
    b = (f'<main class="stk hk"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/hk/">{T("港股", "Hong Kong")}</a> <span>/</span> <span>{T("港股个股", "Hong Kong stocks")}</span></div>'
         f'<div class="ht"><div><h1>{T("港股个股", "Hong Kong stocks")}</h1><p class="sub">{esc(lede)}</p></div>'
         f'<div class="fd"><input id="q" type="search" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="sug" aria-label="{T("查找股票", "Find a stock")}" placeholder="{T("输入名称或代码，直接打开个股页", "Type a name or code to open its page")}"><div id="sug" hidden></div></div></div></header>')
    lines = "".join(f'<button type="button" data-i="{esc(i)}"><span>{esc(i)}</span><b class="n">{m:.0f}%</b></button>' for i, _c, m in L)
    b += (f'<section class="hs"><div class="hd"><div><h2>{T("和自己的过去比，现在贵不贵", "Cheap or dear against its own past")}</h2><p class="sub">'
          + T(f"每个圆是一只股票，越靠左，市盈率在自己过去里越低。按行业中位数，现在最低的是{say(L[:3])}，最高的是{say(L[::-1][:3])}。", f"Each circle is a stock; the further left, the lower its P/E against its own history. By industry median the lowest are {say(L[:3])} and the highest {say(L[::-1][:3])}.")
          + f'</p></div><div class="lgd"><span><i class="lo"></i>{T(f"最低两成，{low} 只", f"Lowest fifth, {low}")}</span><span><i class="mi"></i>{T("中间", "Between")}</span><span><i class="hi"></i>{T(f"最高两成，{high} 只", f"Highest fifth, {high}")}</span><span><i class="md"></i>{T("行业中位数", "Industry median")}</span></div></div>'
          f'<div class="ax"><span>{T("历史最低", "Its lowest")}</span><span>50%</span><span>{T("历史最高", "Its highest")}</span><em>{T("中位数", "Median")}</em></div><div class="sw" id="sw"><canvas aria-hidden="true"></canvas>{lines}</div><p class="nt">'
          + T(f"圆越大，市值越大。点行业名，下面的列表只看这个行业。共 {len(ps)} 只能算出分位：最多用过去十年，亏损的、上市不久的没有；不到 {FEW} 只的行业没列出。市盈率低不一定便宜，周期股盈利在高点时市盈率常常最低。",
              f"Larger circles are larger companies. Click an industry to list only its stocks. {len(ps)} stocks can be placed, on up to ten years of history; loss-makers and recent listings cannot. Industries with fewer than {FEW} are left out. A low P/E is not always cheap: cyclical stocks often show their lowest at peak profits.") + "</p></section>")
    out = ""
    for i, x in enumerate(rows):
        e, r, sb = pep(x), x["st"]["r1y"], x["sb"]
        cl = lambda v: f" class={pg.cls(v)}" if pg.cls(v) else ""  # noqa: E731
        ruler = "—" if e is None else f'<u><i style="left:{e:.0f}%"></i></u>{e:.0f}%'
        out += (f'<tr{" class=x" if i >= 50 else ""} data-i="{esc(pg.ind(x, zh))}"><td><a href="{p}/hk/stock/{x["c"]}.html"><b>{esc(x["n"][k])}</b><small>{x["c"]}　{esc(pg.ind(x, zh))}</small></a>'
                f'<td data-v="{round(x["mc"] / 1e6)}">{pg.cash(x["mc"], "HKD", zh).replace("港元", "")}<td>{pg.px(x["price"])}<td{cl(x["chg"])}>{x["chg"]:+.2f}%<td{cl(r)}>{"—" if r is None else f"{r:+.1f}%"}'
                f'<td>{f"{x["pe"]:.1f}" if x["pe"] else T("亏损", "Loss") if x["loss"] else "—"}<td>{ruler}<td>{f"{sb["now"]:.1f}%" if sb else "—"}<td>{f"{x["dv"]["dy"]:.2f}%" if x["dv"]["dy"] else "—"}')
    cols = T(["总市值", "股价", "涨跌", "近 1 年", "市盈率", "历史估值分位", "港股通持股", "股息率"], ["Market value", "Price", "Day", "1 year", "P/E", "Against its past", "Mainland holding", "Yield"])
    inds = {}
    for x in rows:
        inds[pg.ind(x, zh)] = inds.get(pg.ind(x, zh), 0) + 1
    opts = "".join(f'<option value="{esc(i)}">{esc(i)} {c}</option>' for i, c in sorted(inds.items(), key=lambda t: -t[1]))
    b += (f'<section class="lst" id="list"><div class="hd"><div><h2>{T("全部个股", "Every stock")}</h2><p class="sub"><b id="cnt">{n}</b> {T("只，默认按市值从大到小，点表头换排序。", "stocks, largest first. Click a header to sort.")}</p></div>'
          f'<div class="fl"><select id="ind" aria-label="{T("行业", "Industry")}"><option value="">{T("全部行业", "All industries")}</option>{opts}</select><div class="sg" id="fs"><button type="button" class="on" data-v="">{T("全部", "All")}</button><button type="button" data-v="low">{T("估值在最低两成", "P/E in its lowest fifth")}</button>'
          f'<button type="button" data-v="dy">{T("股息率 4% 以上", "Yield 4% or more")}</button><button type="button" data-v="up">{T("近 1 年上涨", "Up over a year")}</button></div></div></div>'
          f'<div class="tw"><table id="ls"><thead><tr><th>{T("公司", "Company")}</th>' + "".join(f'<th><button type="button">{c}</button></th>' for c in cols) + f"</tr></thead><tbody>{out}</tbody></table></div>"
          f'<p class="none" id="none" hidden>{T("没有符合条件的股票，换个条件试试。", "No stock matches. Try another filter.")}</p><button type="button" class="more" id="more" hidden></button><p class="nt">'
          + T(f"{asof} 收盘数据，每个交易日收盘后更新。市值、股价和股息的单位是港元。股息率按过去 12 个月的派息算。港股通持股是内地资金持有的部分占公司港股的比例。行情来自腾讯和雅虎财经，业绩、分红和持股来自东方财富。仅供研究参考，不构成投资建议。",
              f"As of the {asof} close, updated every trading day, in Hong Kong dollars. Yields use the past 12 months' dividends. Mainland holding is the share of the Hong Kong listed stock held through Stock Connect. Prices from Tencent and Yahoo Finance; results, dividends and holdings from Eastmoney. For research, not investment advice.") + "</p></section></main>")
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": lede, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("港股", "Hong Kong"), f"{p}/hk/"), (T("港股个股", "Hong Kong stocks"), path)], (), asof)
    zx_ui.page(lang, title, lede, path, b, "stocks", {"hk": 1}, current="/hk/stock/", ld=ld)
