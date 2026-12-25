"""The A-share stock list, /zh/a-share/stock/ (called by gen_a_stocks.main).

First a search box, then every stock placed by how its PE compares with its own
last five years, one line per industry; the classic screens; the full table.
Look and script: assets/zx/stocks.css, stocks.js. The script reads the dots and
the search list from the table rows, so the page carries each figure once.
"""
import re
import statistics

import seo
import zx_ui

esc = zx_ui.esc
DOMAIN = "https://zxcapitalgroup.com"
PATH = "/zh/a-share/stock/"
LOW, HIGH, FEW = 20, 80, 5


def lines(rows):
    """[(industry, stocks with a percentile, median)], cheapest first; industries with under FEW stocks are left out."""
    by = {}
    for r in rows:
        if r["pep"] is not None and r["i1"]:
            by.setdefault(r["i1"], []).append(r["pep"])
    return sorted(((k, len(v), statistics.median(v)) for k, v in by.items() if len(v) >= FEW), key=lambda t: (t[2], t[0]))


def table(rows, A):
    out = ""
    for i, r in enumerate(rows):
        pep = r["pep"]
        ruler = "—" if pep is None else f'<u><i style="left:{pep:.0f}%"></i></u>{pep:.0f}%'
        kind = re.sub("[ⅡⅢ]$", "", r["ind"] or "")
        cl = lambda v: f' class={A.cls(v)}' if A.cls(v) else ""  # noqa: E731
        out += (f'<tr{" class=x" if i >= 50 else ""} data-i="{esc(r["i1"])}"><td><a href="{r["c"]}.html"><b>{esc(r["n"])}</b><small>{r["c"]}　{esc(kind)}</small></a>'
                f'<td data-v="{round((r["mc"] or 0) / 1e6)}">{A.yi(r["mc"])}<td>{r["p"]:.2f}<td{cl(r["chg"])}>{A.pc(r["chg"], 2)}<td{cl(r["r1y"])}>{A.pc(r["r1y"])}'
                f'<td>{A.xx(r["pe"])}<td>{ruler}<td>{A.xx(r["pb"], 2)}<td>{f"{r["dy"]:.2f}%" if r["dy"] else "—"}')
    cols = ["总市值", "股价", "涨跌", "近 1 年", "市盈率", "5 年估值分位", "市净率", "股息率"]
    return ('<div class="tw"><table id="ls"><thead><tr><th>公司</th>' + "".join(f'<th><button type="button">{c}</button></th>' for c in cols)
            + f"</tr></thead><tbody>{out}</tbody></table></div>")


def write(rows, asof, prof, A, scr, d):
    """rows from gen_a_stocks; prof: company profiles (level-one industry); d: data/a_screen.json."""
    dy = {x["c"]: x["dy"] for x in d.get("factors", [])}
    rows = [dict(r, i1=(prof.get(r["c"]) or {}).get("BOARD_NAME_1LEVEL") or "", dy=dy.get(r["c"]) or r.get("dy")) for r in rows]
    rows.sort(key=lambda r: -(r["mc"] or 0))
    n, L = len(rows), lines(rows)
    ps = [r["pep"] for r in rows if r["pep"] is not None]
    low, high = sum(p <= LOW for p in ps), sum(p >= HIGH for p in ps)
    title = f"A股个股：{n} 只大中盘股的市盈率分位、业绩与股息 | 珍兴资本"
    lede = (f"市值前 {A.TOP_N:,} 的 A股，加上有可转债或近期有解禁的公司，共 {n:,} 只，每只都有单独页面：股价、市盈率和市净率在近 5 年的分位、"
            "业绩与分红、收入构成、解禁安排和同行业对比。")
    say = lambda xs: "、".join(f"{k}（{m:.0f}%）" for k, _c, m in xs)  # noqa: E731
    b = ('<main class="stk"><header class="fh"><div class="bc"><a href="/zh/">首页</a> <span>/</span> <a href="/zh/a-share/">A股</a> <span>/</span> <span>A股个股</span></div>'
         f'<div class="ht"><div><h1>A股个股</h1><p class="sub">{esc(lede)}</p></div>'
         '<div class="fd"><input id="q" type="search" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="sug" aria-label="查找股票" placeholder="输入名称或代码，直接打开个股页"><div id="sug" hidden></div></div></div>'
         f'<!--tabs-->{scr.tabs("", d["counts"])}<!--/tabs--></header>')
    rowsf = "".join(f'<button type="button" data-i="{esc(k)}"><span>{esc(k)}</span><b class="n">{m:.0f}%</b></button>' for k, _c, m in L)
    b += (f'<section class="hs"><div class="hd"><div><h2>和自己过去 5 年比，现在贵不贵</h2><p class="sub">'
          f'每个圆是一只股票，越靠左，市盈率在自己近 5 年里越低。按行业中位数，现在最低的是{say(L[:3])}，最高的是{say(L[::-1][:3])}。</p></div>'
          f'<div class="lgd"><span><i class="lo"></i>最低两成，{low} 只</span><span><i class="mi"></i>中间</span><span><i class="hi"></i>最高两成，{high} 只</span><span><i class="md"></i>行业中位数</span></div></div>'
          f'<div class="ax"><span>5 年最低</span><span>50%</span><span>5 年最高</span><em>中位数</em></div><div class="sw" id="sw"><canvas aria-hidden="true"></canvas>{rowsf}</div>'
          f'<p class="nt">圆越大，市值越大。点行业名，下面的列表只看这个行业。共 {len(ps):,} 只能算出分位，亏损和上市不久的公司没有；不到 {FEW} 只的行业没列出。'
          '市盈率低不一定便宜，周期股盈利在高点时市盈率常常最低。</p></section>')
    b += f'<!--screens-->{scr.cards(d)}<!--/screens-->'
    opts = "".join(f'<option value="{esc(k)}">{esc(k)} {c}</option>' for k, c in sorted(((k, sum(r["i1"] == k for r in rows)) for k in {r["i1"] for r in rows} if k), key=lambda t: -t[1]))
    b += (f'<section class="lst" id="list"><div class="hd"><div><h2>全部个股</h2><p class="sub"><b id="cnt">{n:,}</b> 只，默认按市值从大到小，点表头换排序。</p></div>'
          f'<div class="fl"><select id="ind" aria-label="行业"><option value="">全部行业</option>{opts}</select>'
          '<div class="sg" id="fs"><button type="button" class="on" data-v="">全部</button><button type="button" data-v="low">估值在最低两成</button><button type="button" data-v="dy">股息率 4% 以上</button><button type="button" data-v="up">近 1 年上涨</button></div></div></div>'
          f'{table(rows, A)}<p class="none" id="none" hidden>没有符合条件的股票，换个条件试试。</p><button type="button" class="more" id="more" hidden></button>'
          f'<p class="nt">{asof} 收盘数据，每个交易日更新，来自东方财富数据中心和腾讯行情。估值分位 = 近 5 年里有多少周的市盈率（TTM）不高于现在，亏损股不计算。'
          '股息率 = 最近一个年报的现金分红加上之后公布的中期分红，除以最新收盘价；今年派过大额中期分红的公司会偏高。仅供研究参考，不构成投资建议。</p></section></main>')
    ld = seo.ld({"@type": "CollectionPage", "name": title, "description": lede, "url": DOMAIN + PATH},
                [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("A股个股", PATH)], (), asof)
    zx_ui.page("zh", title, lede, PATH, b, "stocks", {}, current="/a-share/stock/", ld=ld, other="/a-share/")
