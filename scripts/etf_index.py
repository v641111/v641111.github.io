"""ETF picks, /etf/ and /zh/etf/ (called by gen_picks.main), and the row its fund pages share.

One full-width row per fund: what it is, its ten largest holdings as a share of the
whole, a year of total return, yield and fee. The income funds also get price and
payout split apart, since a high payout often comes with a falling price. Then the
same comparison chart as the stock picks, with VOO as the line to beat.
Look: assets/zx/etfrow.css on top of picklist.css and .js. G is the gen_picks module.
"""
import pandas as pd

import picks_content as C
import picks_index as PI
import zx_ui

esc = zx_ui.esc
DARK = {"QQQ", "SMH"}  # white artwork
BASE = "VOO"
NAME_ZH = {"AAPL": "苹果", "NVDA": "英伟达", "MSFT": "微软", "AMZN": "亚马逊", "GOOGL": "谷歌", "AVGO": "博通", "META": "Meta", "TSLA": "特斯拉", "LLY": "礼来",
           "MU": "美光", "AMD": "AMD", "WMT": "沃尔玛", "PG": "宝洁", "HD": "家得宝", "TXN": "德州仪器", "KO": "可口可乐", "AMGN": "安进", "QCOM": "高通", "PEP": "百事",
           "CVX": "雪佛龙", "COP": "康菲石油", "ABT": "雅培", "MA": "万事达", "V": "维萨", "MMM": "3M", "NEE": "新纪元能源", "COST": "开市客", "INTC": "英特尔", "ADI": "亚德诺",
           "NXPI": "恩智浦", "MPWR": "芯源系统", "2330.TW": "台积电", "TSM": "台积电", "KLAC": "科磊", "ASML": "阿斯麦", "LRCX": "泛林", "AMAT": "应用材料", "JPM": "摩根大通",
           "BRK-B": "伯克希尔", "NFLX": "奈飞", "PLTR": "Palantir", "CSCO": "思科", "MRK": "默沙东", "VZ": "威瑞森", "UNH": "联合健康", "BAC": "美国银行", "LMT": "洛克希德"}
NAME_EN = {"GOOGL": "Alphabet", "2330.TW": "TSMC", "TSM": "TSMC", "BRK-B": "Berkshire"}


def holdings(H, zh):
    """Top holdings as (name, weight), with Alphabet's two share classes added together."""
    out = {}
    for s, n, w in H["top"]:
        s = "GOOGL" if s == "GOOG" else s
        if len(s) == 5 and s.endswith("XX"):  # a money-market sweep, not a stock
            continue
        out[s] = out.get(s, 0) + w
    lab = lambda s: NAME_ZH.get(s, s) if zh else NAME_EN.get(s, s)  # noqa: E731
    return sorted(((lab(s), w) for s, w in out.items()), key=lambda x: -x[1])


def row(G, x, lang, d, ST):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    X, sx, fee = C.ETF[x][lang], ST[x], d["info"][x].get("netExpenseRatio")
    hs = holdings(d["hold"][x], zh)
    if hs:
        tot = sum(w for _n, w in hs)
        bar = "".join(f'<i style="width:{w:.2f}%" title="{esc(n)} {w:.1f}%"></i>' for n, w in hs)
        inside = (f'<div class="hbar">{bar}</div><p><b>{T(f"最大的 {len(hs)} 家占 {tot:.0f}%", f"Largest {len(hs)}: {tot:.0f}%")}</b>'
                  + T("、", ", ").join(f"{esc(n)} {w:.1f}%" for n, w in hs[:4]) + "</p>")
    else:
        inside = f'<div class="hbar one"><i style="width:100%"></i></div><p><b>{T("全部是短期国债", "All in Treasury bills")}</b>{T("剩余期限 3 个月以内", "maturing within three months")}</p>'
    f = x.replace(".", "-")
    return (f'<a class="er" href="{"/zh" if zh else ""}/etf/{x}.html"><div class="id"><span class="lo{" dk" if x in DARK else ""}"><img src="/assets/picks/logo/{f}.png" alt="" width="38" height="38" loading="lazy"></span>'
            f'<div><h3 class="n">{x}</h3><small>{esc(X["name"])}</small></div></div><div class="ab"><p class="tg">{esc(X["tag"])}</p>{inside}</div>{PI.line(d["px"][x], None, 220, 64)}'
            f'<dl><div><dt>{T("近 1 年", "1 year")}</dt><dd class="n {PI._cl(sx["1y"])}">{G.pt(sx["1y"])}</dd></div>'
            f'<div><dt>{T("分配率", "Yield")}</dt><dd class="n">{f"{sx["yld"]:.2f}%" if sx.get("yld") else "—"}</dd></div>'
            f'<div><dt>{T("费率", "Fee")}</dt><dd class="n">{f"{fee:.2f}%" if fee is not None else "—"}</dd></div></dl></a>')


def rows(G, xs, lang, d, ST):
    return '<div class="ers">' + "".join(row(G, x, lang, d, ST) for x in xs) + "</div>"


def split(G, xs, lang, d, ST):
    """Last year's return of each income fund: the price move, then what the payouts added."""
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    R = []
    for x in xs:
        pr = d["pr"][x].dropna()
        old = pr[pr.index <= pr.index[-1] - pd.DateOffset(years=1)]
        if ST[x]["1y"] is None or not len(old):
            continue
        price = (pr.iloc[-1] / old.iloc[-1] - 1) * 100
        R.append((x, price, ST[x]["1y"] - price, ST[x]["1y"], ST[x].get("yld") or 0))
    if not R:
        return ""
    lo, hi = min(0, *(min(r[1], r[3]) for r in R)), max(0, *(max(r[1], r[3]) for r in R))
    pad = (hi - lo) * .03
    lo, hi = lo - (pad if lo < 0 else 0), hi + pad
    at = lambda v: (v - lo) / (hi - lo) * 100  # noqa: E731
    seg = lambda a, b, c: f'<i class="{c}" style="left:{at(min(a, b)):.2f}%;width:{abs(at(b) - at(a)):.2f}%"></i>'  # noqa: E731
    out = ""
    for x, a, b, t, _y in sorted(R, key=lambda r: -r[4]):
        out += (f'<div class="sp"><b class="n">{x}</b><span class="n y">{_y:.1f}%</span><div class="tr"><em style="left:{at(0):.2f}%"></em>{seg(0, a, "a")}{seg(a, t, "b")}<u style="left:{at(t):.2f}%"></u></div>'
                f'<span class="n">{G.pt(a)}</span><span class="n">{G.pt(b)}</span><span class="n {PI._cl(t)}">{G.pt(t)}</span></div>')
    top = max(R, key=lambda r: r[4])
    mv = T("涨", "rose") if top[1] >= 0 else T("跌", "fell")
    sub = T(f"{top[0]} 的分配率最高，有 {top[4]:.1f}%，可是近 1 年价格{mv}了 {abs(top[1]):.1f}%，两项相抵，总回报是 {G.pt(top[3])}。",
            f"{top[0]} pays the most, {top[4]:.1f}%, but its price {mv} {abs(top[1]):.1f}% over the year, leaving a total return of {G.pt(top[3])}.")
    return (f'<div class="spl"><div class="hd"><div><h3>{T("分得多，不等于赚得多", "A bigger payout is not a bigger return")}</h3><p class="sub">{sub}</p></div>'
            f'<div class="lgd"><span><i class="a"></i>{T("价格涨跌", "Price move")}</span><span><i class="b"></i>{T("分配带来的", "Added by payouts")}</span><span><i class="u"></i>{T("总回报", "Total return")}</span></div></div>'
            f'<div class="sp h"><span>ETF</span><span class="y">{T("分配率", "Yield")}</span><span>{T("近 1 年", "Past year")}</span><span>{T("价格", "Price")}</span><span>{T("分配", "Payouts")}</span><span>{T("总回报", "Total")}</span></div>{out}</div>')


def write(G, lang, d, ST):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path, asof, n = f"{p}/etf/", f'{ST[BASE]["end"]:%Y-%m-%d}', len(C.ETF_ORDER)
    grp = lambda k: [x for x in C.ETF_ORDER if C.ETF[x]["grp"] == k]  # noqa: E731

    def head(k):
        gz, ge, cz, ce = C.GROUPS[k]
        return f'<div class="hd"><div><h2>{T(gz, ge)}</h2><p class="sub">{T(cz, ce)}</p></div></div>'
    b = (f'<main class="pk etf"><header class="fh"><div class="bc"><a href="{p}/">{T("首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T("美股", "US")}</a> <span>/</span> <span>{T("精选 ETF", "ETF picks")}</span></div>'
         f'<h1>{T("精选 ETF", "ETF picks")}</h1><p class="sub">'
         + T(f"普通投资者最常用的 {n} 只美股 ETF。每只都有单独的介绍页：特点、适合谁、成立以来的回测、定投收益和税务处理。",
             f"The {n} US ETFs ordinary investors use most. Each has its own page: features, who it suits, a backtest since launch, dollar-cost averaging and tax.")
         + f'</p></header><section class="lp">{head("core")}{rows(G, grp("core"), lang, d, ST)}'
         f'<p class="nt">{T(f"{asof} 收盘。彩条是持仓占比，曲线是近 1 年总回报，含分红再投资。", f"{asof} close. Bars show holdings by weight; lines show one year of total return with distributions reinvested.")}</p></section>'
         f'<section class="light">{head("income")}{rows(G, grp("income"), lang, d, ST)}{split(G, grp("income"), lang, d, ST)}</section>'
         f'<section class="two">{head("sector")}{rows(G, grp("sector"), lang, d, ST)}{head("cash")}{rows(G, grp("cash"), lang, d, ST)}</section>')

    num = PI.num(G)
    tr = ""
    for x in C.ETF_ORDER:
        sx, ix = ST[x], d["info"][x]
        fee, aum = ix.get("netExpenseRatio"), ix.get("totalAssets")
        tr += (f'<tr data-t="{x}"{" class=spy" if x == BASE else ""}><td><button type="button" class="nmb" data-t="{x}"><i></i><b class="n">{x}</b><small>{esc(C.ETF[x][lang]["name"])}</small></button>'
               + (f'<td data-v="{fee}">{fee:.2f}%' if fee is not None else "<td>—") + (f'<td data-v="{aum / 1e6:.0f}">{G.money(aum, zh)}' if aum else "<td>—")
               + (f'<td data-v="{sx["yld"]:.3f}">{sx["yld"]:.2f}%' if sx.get("yld") else "<td>—") + num(sx["ytd"]) + num(sx["1y"]) + num(sx["3y"]) + num(sx["5y"]) + num(sx["10y"])
               + f'<td data-v="{sx["mdd"]:.3f}">{G.pt(sx["mdd"], 0)}<td>{sx["start"]:%Y}<td><a href="{p}/etf/{x}.html" aria-label="{x}">{T("详情", "Open")}</a>')
    cols = T(["费率", "规模", "分配率", "今年", "近 1 年", "3 年年化", "5 年年化", "10 年年化", "最大回撤", "成立"], ["Fee", "Assets", "Yield", "YTD", "1 year", "3Y a year", "5Y a year", "10Y a year", "Worst fall", "Since"])
    b += PI.compare(T, "ETF", cols, tr, T("标普 500（VOO）", "S&P 500 (VOO)"))
    allc = T(["代码", "名称", "费率", "收益率", "今年", "规模"], ["Ticker", "Name", "Fee", "Yield", "YTD", "Assets"])
    allr = "".join(f'<tr><td><a href="{p}/etf/{x["t"]}.html"><b class="n">{x["t"]}</b></a><td>{esc(x["n_zh"] if zh else x["n"])}<td>{x["exp"]}<td>{x["yld"]}<td>{x["ytd"]}<td>{x["aum"]}' for x in G.g.ETFS)
    b += (f'<details class="alle"><summary>{T(f"全部 {len(G.g.ETFS)} 只 ETF 的数据", f"All {len(G.g.ETFS)} ETFs on this site")}</summary><input id="fq" type="search" placeholder="{T("搜索代码或名称", "Search ticker or name")}" aria-label="{T("搜索 ETF", "Search ETFs")}">'
          f'<div class="at"><table id="ft"><thead><tr>' + "".join(f"<th>{c}</th>" for c in allc) + f"</tr></thead><tbody>{allr}</tbody></table></div></details>"
          f'<p class="nt">' + T(f'黄金和比特币 ETF 在各自的板块：<a href="{p}/gold/etf.html">黄金 ETF</a>、<a href="{p}/btc/etf.html">比特币 ETF</a>。<br>价格、分配和持仓来自雅虎财经，美股收盘后自动更新，持仓以基金最近一次披露为准。收益不含交易费用和税。仅供研究参考，不构成投资建议。',
                               f'Gold and bitcoin funds have their own sections: <a href="{p}/gold/etf.html">gold ETFs</a>, <a href="{p}/btc/etf.html">bitcoin ETFs</a>.<br>Prices, distributions and holdings from Yahoo Finance, refreshed after each US close; holdings are as last disclosed. Returns ignore costs and taxes. For research, not investment advice.')
          + "</p></section></main>")
    title = T("精选 ETF：VOO、QQQ、SCHD、SPYI、QQQI、JEPI、JEPQ 等 11 只的回测与税务", "ETF picks: VOO, QQQ, SCHD, SPYI, QQQI, JEPQ and more, with backtests and tax")
    desc = T("11 只常用美股 ETF 的特点、适合人群、成立以来回测、定投收益、分配率和美国税务处理，以及中国投资者需要注意的地方。",
             "Eleven widely used US ETFs: features, who they suit, backtests since launch, dollar-cost averaging, yields and US tax treatment.")
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": PI.DOMAIN + path}
    zx_ui.page(lang, title + " | ZX Capital", desc, path, b, "picklist", PI.growth(d, C.ETF_ORDER, BASE), current="/etf/", ld=ld, css=("tile.css", "etfrow.css"))
    return path
