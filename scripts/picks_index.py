"""Stock picks, /stock/ and /zh/stock/ (called by gen_picks.main), and the photo tile its stock pages share.

Photo tiles for the long-term names, one wide row per seasonal pick with the reason it
was added and the price since, then every name against the S&P 500 over 1, 3, 5 or 10
years. Look: assets/zx/picklist.css and .js, tiles in tile.css. G is the gen_picks module.
"""
import pandas as pd

import picks_content as C
import picks_ta as ta
import zx_ui

esc = zx_ui.esc
DOMAIN = "https://zxcapitalgroup.com"
YEARS = (1, 3, 5, 10)
OTHERS = ("SNOW", "NET", "GOLD")


def _img(t):
    return f"/assets/picks/photo/{t.replace('.', '-')}.jpg"


def _logo(t):
    return f'<span class="lo"><img src="/assets/picks/logo/{t.replace(".", "-")}.png" alt="" width="30" height="30" loading="lazy"></span>'


def _cl(v):
    return "up" if v and v > 0 else "dn" if v and v < 0 else ""


def line(s, since=None, w=300, h=80):
    """One year of weekly closes as an svg with a filled area; `since` marks the day a stock was added."""
    s = s.dropna()
    s = s[s.index > s.index[-1] - pd.DateOffset(years=1)]
    k = s.resample("W-FRI").last().dropna()
    if len(k) < 3:
        return ""
    lo, hi = k.min(), k.max()
    y = lambda v: h - 4 - (v - lo) / (hi - lo or 1) * (h - 10)  # noqa: E731
    pts = " ".join(f"{i / (len(k) - 1) * w:.1f},{y(v):.1f}" for i, v in enumerate(k))
    dot = ""
    if since:
        i = max(0, min(len(k) - 1, int((k.index >= pd.Timestamp(since)).argmax())))
        x, v = i / (len(k) - 1) * 100, y(k.iloc[i]) / h * 100
        dot = f'<i class="ad" style="left:{x:.1f}%;top:{v:.1f}%"></i>'
    c = "up" if k.iloc[-1] >= k.iloc[0] else "dn"
    return (f'<div class="ln {c}"><svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true"><polygon points="0,{h} {pts} {w},{h}"/>'
            f'<polyline points="{pts}"/></svg>{dot}</div>')


def tile(G, x, lang, d, ST, TA):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    X, sx, info = C.STOCK[x][lang], ST[x], d["info"][x]
    pe = info.get("trailingPE")
    chg = round(sx["chg"], 2) + 0.0
    z, e, c = ta.grade(TA[x]["score"])
    tech = z.replace("技术面", "")if zh else e
    return (f'<a class="pkt" href="{"/zh" if zh else ""}/stock/{x}.html"><div class="im"><img src="{_img(x)}" alt="" loading="lazy">{_logo(x)}{line(d["pr"][x])}</div>'
            f'<div class="nm"><h3>{esc(X["name"])}</h3><span class="n">{x}</span></div>'
            f'<div class="pr n"><b>${sx["price"]:,.2f}</b><em class="{_cl(chg)}">{chg:+.2f}%</em></div><p>{esc(X["tag"])}</p>'
            f'<dl><div><dt>{T("近 1 年", "1 year")}</dt><dd class="n {_cl(sx["1y"])}">{G.pt(sx["1y"], 0)}</dd></div>'
            f'<div><dt>{T("市值", "Mkt cap")}</dt><dd class="n">{G.money(info.get("marketCap"), zh).lstrip("$" if zh else "")}</dd></div>'
            f'<div><dt>{T("市盈率", "P/E")}</dt><dd class="n">{f"{pe:.0f}" if pe else "—"}</dd></div>'
            f'<div><dt>{T("技术面", "Technicals")}</dt><dd class="{"up" if c[0] == "b" else "dn" if c[0] == "s" else ""}">{tech}</dd></div></dl></a>')


def tiles(G, xs, lang, d, ST, TA):
    return '<div class="tls">' + "".join(tile(G, x, lang, d, ST, TA) for x in xs) + "</div>"


def growth(d, names, base):
    """Growth since 1, 3, 5 and 10 years ago for each name and `base`, the line to beat: weekly points, ending on the last close."""
    end = d["px"][base].dropna().index[-1]
    days = pd.date_range(end - pd.DateOffset(years=max(YEARS)), end, freq="7D").union([end])
    out = dict(m=base, d=[x.strftime("%Y-%m-%d") for x in days], s={}, b={})
    for t in [x for x in names if x != base] + [base]:
        s = d["px"][t].dropna()
        out["s"][t] = [None if v != v else float(f"{v:.5g}") for v in s.reindex(days, method="ffill").where(days >= s.index[0])]
        out["b"][t] = {}
        for y in YEARS:
            st = end - pd.DateOffset(years=y)
            if s.index[0] <= st:
                out["b"][t][y] = float(f"{s[s.index <= st].iloc[-1]:.6g}")
        out["s"][t][-1] = float(f"{s.iloc[-1]:.6g}")
    return out


def num(G):
    return lambda v, dd=1: f'<td class="{_cl(v)}" data-v="{v:.4f}">{G.pt(v, dd)}' if v is not None and v == v else "<td>—"


def compare(T, first, cols, body, base):
    """Chart and table of the comparison, with the section left open for the page's own closing notes."""
    segs = "".join(f'<button type="button" data-v="{y}"{" class=on" if y == 1 else ""}>{T(f"近 {y} 年", f"{y} year{"s" if y > 1 else ""}")}</button>' for y in YEARS)
    return (f'<section class="cp"><div class="hd"><div><h2 id="ct">{T("谁跑赢了标普 500", "Which ones beat the S&P 500")}</h2><p class="sub">{T("同一天各投 1 万美元，分红再投资，到今天变成多少。", "$10,000 in each on the same day, dividends reinvested, and what it is worth now.")}</p></div>'
            f'<div class="sg" id="yr">{segs}</div></div><div class="cw"><svg id="cx" role="img" aria-label="{T("与标普 500 的收益对比", "Returns against the S&P 500")}"></svg></div>'
            f'<div class="lgd"><span><i class="w"></i>{T("跑赢标普 500", "Ahead of the S&P 500")}</span><span><i class="l"></i>{T("跑输", "Behind")}</span><span><i class="m"></i>{base}</span><span id="ms"></span></div>'
            f'<div class="tw"><table id="tb"><thead><tr><th>{first}</th>' + "".join(f'<th><button type="button">{c}</button></th>' for c in cols) + f"<th></th></tr></thead><tbody>{body}</tbody></table></div>")


def write(G, lang, d, ST, TA, cred):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path = f"{p}/stock/"
    allx = C.STOCK_ORDER + C.SEASON_ORDER
    asof = f'{ST["AAPL"]["end"]:%Y-%m-%d}'
    b = (f'<main class="pk"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US")}</a> <span>/</span> <span>{T("精选个股", "Stock picks")}</span></div>'
         f'<h1>{T("精选个股", "Stock picks")}</h1><p class="sub">'
         + T("我们长期关注的美股公司，加上按周期挑选的“季节限定”。每家都有单独的介绍页：公司做什么、看点和风险、近 10 年回测和定投收益、年度营收和利润。",
             "US companies we follow for the long run, plus seasonal picks for the current cycle. Each has its own page: what it does, bull and bear points, a 10-year backtest, and annual revenue and profit.")
         + f'</p></header><section class="lp"><div class="hd"><h2>{T("长期精选", "Long-term picks")}</h2><p class="nt">{T(f"{asof} 收盘。曲线是近 1 年股价。", f"{asof} close. Lines show one year of price.")}</p></div>'
         + tiles(G, C.STOCK_ORDER, lang, d, ST, TA) + "</section>")

    rows = ""
    for x in C.SEASON_ORDER:
        S, sx = C.STOCK[x], ST[x]
        X, s = S[lang], d["px"][x].dropna()
        v0 = s[s.index <= pd.Timestamp(S["since"])].iloc[-1]
        r = (s.iloc[-1] / v0 - 1) * 100
        dt = pd.Timestamp(S["since"])
        day = T(f"{dt.month} 月 {dt.day} 日", f"{dt:%b} {dt.day}")
        pe = d["info"][x].get("trailingPE")
        rows += (f'<article class="sr"><a class="im" href="{p}/stock/{x}.html" tabindex="-1" aria-hidden="true"><img src="{_img(x)}" alt="" loading="lazy">{_logo(x)}</a>'
                 f'<div class="tx"><h3><a href="{p}/stock/{x}.html">{esc(X["name"])}</a> <span class="n">{x}</span></h3><p>{esc(X["season"])}</p>'
                 f'<div class="ls"><a class="go" href="{p}/stock/{x}.html">{T("公司页面", "Company page")}</a>' + (f'<a class="go" href="{p}{S["link"]}">{T("行业数据", "Industry data")}</a>' if S.get("link") else "") + "</div></div>"
                 f'<div class="ch"><div class="sn"><b class="n {_cl(r)}">{r:+.1f}%</b><span>{T(f"{day}入选以来", f"since added {day}")}</span></div>{line(d["pr"][x], S["since"], 400, 120)}'
                 f'<div class="ft n"><span>{T("一年前", "A year ago")}</span><span>${sx["price"]:,.2f}</span></div>'
                 f'<dl><div><dt>{T("近 1 年", "1 year")}</dt><dd class="n {_cl(sx["1y"])}">{G.pt(sx["1y"], 0)}</dd></div><div><dt>{T("距最高点", "From peak")}</dt><dd class="n">{G.pt(sx["now_dd"], 0)}</dd></div>'
                 f'<div><dt>{T("市盈率", "P/E")}</dt><dd class="n">{f"{pe:.0f}" if pe else "—"}</dd></div></dl></div></article>')
    b += (f'<section class="light sea"><div class="hd"><div><h2>{T("季节限定", "Seasonal picks")}</h2><p class="sub">'
          + T("只在特定周期值得关注的公司。写明入选理由和过季信号，过季后保留记录。", "Companies that matter in a particular cycle. Each notes why it was added and what would end its season, and stays on record afterwards.")
          + f'</p></div><p class="nt"><i class="ad"></i>{T("入选那天", "Day added")}</p></div>{rows}</section>')

    n_ = num(G)
    tr = ""
    for x in allx + ["SPY"]:
        sx, ix = ST[x], d["info"].get(x, {})
        spy = x == "SPY"
        nm = T("标普 500", "S&P 500") if spy else esc(C.STOCK[x][lang]["name"])
        pe, mc = ix.get("trailingPE"), ix.get("marketCap")
        head = (f'<td><button type="button" class="nmb" data-t="{x}"><i></i><b>{nm}</b><small class="n">{x}</small></button>')
        go = "" if spy else f'<a href="{p}/stock/{x}.html" aria-label="{nm}">{T("详情", "Open")}</a>'
        tr += (f'<tr data-t="{x}"{" class=spy" if spy else ""}>{head}<td>${sx["price"]:,.2f}' + (f'<td data-v="{mc / 1e6:.0f}">{G.money(mc, zh)}' if mc and not spy else "<td>—")
               + (f'<td data-v="{pe:.2f}">{pe:.1f}' if pe and not spy else "<td>—") + (f'<td data-v="{sx["yld"]:.3f}">{sx["yld"]:.2f}%' if sx.get("yld") else "<td>—")
               + n_(sx["ytd"]) + n_(sx["1y"]) + n_(sx["5y"]) + n_(sx["10y"]) + f'<td data-v="{sx["mdd"]:.3f}">{G.pt(sx["mdd"], 0)}<td>{go}')
    cols = T(["股价", "市值", "市盈率", "股息率", "今年", "近 1 年", "5 年年化", "10 年年化", "历史最大回撤"], ["Price", "Mkt cap", "P/E", "Yield", "YTD", "1 year", "5Y a year", "10Y a year", "Worst fall"])
    b += (compare(T, T("公司", "Company"), cols, tr, T("标普 500", "S&P 500"))
          + f'<a class="go all" href="{p}/stock/list/">{T("看标普 500 和纳斯达克 100 的全部 500 多只个股", "See all 500-plus S&P 500 and Nasdaq-100 stocks")}</a>'
          # pages kept outside both indexes; this list is the only link to them
          f'<p class="nt">{T("名单外另有：", "Outside those indexes: ")}' + T("、", ", ").join(f'<a href="{p}/stock/{t}.html">{t}</a>' for t in OTHERS) + "</p>")
    ph = T("、", ", ").join(f'<a href="{cred[x]["page"]}" rel="nofollow noopener" target="_blank">{esc(C.STOCK[x][lang]["name"])}</a> {esc(cred[x]["artist"])} {esc(cred[x]["license"])}' for x in allx if x in cred)
    b += ('<p class="nt">' + T("股价、分红和财务数据来自雅虎财经，美股收盘后自动更新，收益不含交易费用和税。名单是个人观察，仅供研究参考，不构成投资建议。",
                               "Prices, dividends and financials from Yahoo Finance, refreshed after each US close; returns ignore costs and taxes. A personal watchlist for research, not investment advice.")
          + f'<br>{T("照片来自维基共享资源，有裁切：", "Photos from Wikimedia Commons, cropped: ")}{ph}</p></section></main>')
    title = T("精选个股：苹果、谷歌、Meta、特斯拉、摩根大通、伯克希尔、强生、万豪", "Stock picks: Apple, Alphabet, Meta, Tesla, JPMorgan, Berkshire, J&J, Marriott")
    desc = T("我们长期关注的美股公司，以及季节限定的美光、闪迪和 Bloom Energy：公司介绍、看点与风险、近 10 年回测和定投收益、财务数据。",
             "US companies we follow, plus seasonal picks Micron, Sandisk and Bloom Energy: business, bull and bear points, 10-year backtests and financials.")
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": DOMAIN + path}
    zx_ui.page(lang, title + " | ZX Capital", desc, path, b, "picklist", growth(d, allx, "SPY"), current="/stock/", ld=ld, css=("tile.css",))
    return path
