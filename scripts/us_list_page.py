"""All S&P 500 and Nasdaq-100 stocks, /stock/list/ and /zh/stock/list/ (called by gen_us_stocks.main).

The A-share list's design (a_list_page.py, assets/zx/stocks.css, stocks.js): a search
box, every stock placed by how its P/E compares with its own past, one line per
sector, then the full table. The script reads the dots from the table rows.
Stock pages link to #s-<sector>; the sector buttons carry those ids.
"""
import re
import statistics

import seo
import zx_ui

esc = zx_ui.esc
DOMAIN = "https://zxcapitalgroup.com"
LOW, HIGH = 20, 80


def slug(sec):
    return "s-" + re.sub(r"[^a-z]", "", (sec or "other").lower())


def write(lang, rows, asof, us):
    """rows as built in gen_us_stocks.main, with pep = share of past days with a lower P/E; us is that module."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path, n, more = f"{p}/stock/list/", len(rows), sum(not r["idx"] for r in rows)
    lab = lambda s: us.SEC_ZH.get(s, "其他") if zh else (s or "Other")  # noqa: E731
    rows = sorted(rows, key=lambda r: -(r.get("mcap") or 0))
    by = {}
    for r in rows:
        if r.get("pep") is not None:
            by.setdefault(r["sec"], []).append(r["pep"])
    L = sorted(((s, len(v), statistics.median(v)) for s, v in by.items() if len(v) >= 5), key=lambda t: (t[2], t[0]))
    ps = [r["pep"] for r in rows if r.get("pep") is not None]
    low, high = sum(v <= LOW for v in ps), sum(v >= HIGH for v in ps)
    title = T(f"美股个股大全：标普 500、纳斯达克 100 和热门公司共 {n} 只 | 珍兴资本", f"{n} US stocks, all of the S&P 500 and Nasdaq-100: price, P/E, yield, returns | ZX Capital")
    lede = T(f"标普 500 和纳斯达克 100 的全部成分股，加上台积电、阿里巴巴等 {more} 只热门公司，共 {n} 只。每只都有单独页面：靠什么赚钱、10 年走势、市盈率历史、季度业绩、同行对比。",
             f"Every S&P 500 and Nasdaq-100 stock plus {more} others people follow, such as TSMC and Alibaba: {n} in all, each with its own page on what it earns from, ten years of price, its P/E history, results and peers.")
    say = lambda xs: T("、", ", ").join(T(f"{lab(s)}（{m:.0f}%）", f"{lab(s)} ({m:.0f}%)") for s, _c, m in xs)  # noqa: E731

    b = (f'<main class="stk us"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US")}</a> <span>/</span> <span>{T("全部个股", "All stocks")}</span></div>'
         f'<div class="ht"><div><h1>{T("美股个股", "US stocks")}</h1><p class="sub">{esc(lede)}</p></div>'
         f'<div class="fd"><input id="q" type="search" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="sug" aria-label="{T("查找股票", "Find a stock")}" placeholder="{T("输入代码或中英文名称，直接打开个股页", "Type a ticker or name to open its page")}"><div id="sug" hidden></div></div></div></header>')
    lines = "".join(f'<button type="button" id="{slug(s)}" data-i="{esc(lab(s))}"><span>{esc(lab(s))}</span><b class="n">{m:.0f}%</b></button>' for s, _c, m in L)
    b += (f'<section class="hs"><div class="hd"><div><h2>{T("和自己的过去比，现在贵不贵", "Cheap or dear against its own past")}</h2><p class="sub">'
          + T(f"每个圆是一只股票，越靠左，市盈率在自己过去里越低。按板块中位数，现在最低的是{say(L[:3])}，最高的是{say(L[::-1][:3])}。",
              f"Each circle is a stock; the further left, the lower its P/E against its own history. By sector median the lowest are {say(L[:3])} and the highest {say(L[::-1][:3])}.")
          + f'</p></div><div class="lgd"><span><i class="lo"></i>{T(f"最低两成，{low} 只", f"Lowest fifth, {low}")}</span><span><i class="mi"></i>{T("中间", "Between")}</span><span><i class="hi"></i>{T(f"最高两成，{high} 只", f"Highest fifth, {high}")}</span><span><i class="md"></i>{T("板块中位数", "Sector median")}</span></div></div>'
          f'<div class="ax"><span>{T("历史最低", "Its lowest")}</span><span>50%</span><span>{T("历史最高", "Its highest")}</span><em>{T("中位数", "Median")}</em></div><div class="sw" id="sw"><canvas aria-hidden="true"></canvas>{lines}</div>'
          f'<p class="nt">' + T(f"圆越大，市值越大。点板块名，下面的列表只看这个板块。共 {len(ps)} 只能算出分位：最多用过去 10 年，亏损的、财报历史太短的没有。市盈率低不一定便宜，周期股盈利在高点时市盈率常常最低。",
                                 f"Larger circles are larger companies. Click a sector to list only its stocks. {len(ps)} stocks can be placed, on up to ten years of history; loss-makers and short records cannot. A low P/E is not always cheap: cyclical stocks often show their lowest at peak profits.") + "</p></section>")
    out = ""
    for i, r in enumerate(rows):
        nm = r["zh"] if zh else r["en"]
        tag = (r.get("show") or r["t"]) + (f"　{r['en']}" if zh and r["en"] != nm else "")
        pep = r.get("pep")
        cl = lambda v: f" class={us.cls(v)}" if us.cls(v) else ""  # noqa: E731
        ruler = "—" if pep is None else f'<u><i style="left:{pep:.0f}%"></i></u>{pep:.0f}%'
        out += (f'<tr{" class=x" if i >= 50 else ""} data-i="{esc(lab(r["sec"]))}"><td><a href="{p}/stock/{r["t"]}.html"><b>{esc(nm)}</b><small>{esc(tag)}</small></a>'
                f'<td data-v="{round((r.get("mcap") or 0) / 1e6)}">{us.money(r.get("mcap"), zh)}<td>${r["price"]:,.2f}<td{cl(r["chg"])}>{r["chg"]:+.2f}%<td{cl(r.get("r1y"))}>{us.pc(r.get("r1y"))}'
                f'<td>{us.x_(r.get("pe"))}<td>{ruler}<td>{us.x_(r.get("fpe"))}<td>{f"{r["dy"]:.2f}%" if r.get("dy") else "—"}')
    cols = T(["市值", "股价", "涨跌", "近 1 年", "市盈率", "历史估值分位", "预期市盈率", "股息率"], ["Market cap", "Price", "Day", "1 year", "P/E", "Against its past", "Forward P/E", "Yield"])
    opts = "".join(f'<option value="{esc(lab(s))}">{esc(lab(s))} {c}</option>' for s, c in sorted(((s, sum(r["sec"] == s for r in rows)) for s in {r["sec"] for r in rows}), key=lambda t: -t[1]))
    b += (f'<section class="lst" id="list"><div class="hd"><div><h2>{T("全部个股", "Every stock")}</h2><p class="sub"><b id="cnt">{n}</b> {T("只，默认按市值从大到小，点表头换排序。", "stocks, largest first. Click a header to sort.")}</p></div>'
          f'<div class="fl"><select id="ind" aria-label="{T("板块", "Sector")}"><option value="">{T("全部板块", "All sectors")}</option>{opts}</select>'
          f'<div class="sg" id="fs"><button type="button" class="on" data-v="">{T("全部", "All")}</button><button type="button" data-v="low">{T("估值在最低两成", "P/E in its lowest fifth")}</button><button type="button" data-v="dy">{T("股息率 4% 以上", "Yield 4% or more")}</button><button type="button" data-v="up">{T("近 1 年上涨", "Up over a year")}</button></div></div></div>'
          f'<div class="tw"><table id="ls"><thead><tr><th>{T("公司", "Company")}</th>' + "".join(f'<th><button type="button">{c}</button></th>' for c in cols) + f"</tr></thead><tbody>{out}</tbody></table></div>"
          f'<p class="none" id="none" hidden>{T("没有符合条件的股票，换个条件试试。", "No stock matches. Try another filter.")}</p><button type="button" class="more" id="more" hidden></button><p class="nt">'
          + T(f"{asof} 收盘数据，美股收盘后每日更新。行情和市盈率来自雅虎财经，历史分位用公司财报计算，收益率含分红。成分股名单：标普 500 来自维基百科，纳斯达克 100 来自纳斯达克官网。仅供研究参考，不构成投资建议。",
              f"As of the {asof} close, updated after each US close. Prices and P/E from Yahoo Finance; the comparison with the past uses reported earnings; returns include dividends. Membership: S&P 500 from Wikipedia, Nasdaq-100 from Nasdaq. For research, not investment advice.")
          + "</p></section></main>")
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": lede, "url": DOMAIN + path}, [(T("首页", "Home"), f"{p}/"), (T("美股", "US"), f"{p}/us/"), (T("全部个股", "All stocks"), path)], (), asof)
    zx_ui.page(lang, title, lede, path, b, "stocks", {"us": 1}, current="/stock/list/", ld=ld)
