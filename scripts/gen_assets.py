"""Gold and bitcoin sections: /gold/, /gold/etf.html, /btc/, /btc/etf.html, /btc/signals.html (+ /zh/).

The look and words of /btc/ and /btc/etf.html live in gen_btc.py.

    python scripts/gen_assets.py            # ASSETS_CACHE=x.pkl to reuse a download
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_assets"]
import gen_home as gh  # noqa: E402
import assets_data as ad  # noqa: E402
import assets_calc as ac  # noqa: E402
import assets_js as aj  # noqa: E402
import tools_ui as ui  # noqa: E402
import picks_ta as ta  # noqa: E402
import picks_ta_html as tah  # noqa: E402
import gen_picks as GP  # noqa: E402
import zx_ui as zui  # noqa: E402
import gen_btc  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc


def T(zh, a, b):
    return a if zh else b


def pc(v, d=1, sign=True):
    if v is None or v != v:
        return '<td class="mut">—</td>'
    c = "up" if v > 0 else "dn" if v < 0 else ""
    return f'<td class="{c}">{"+" if sign and v > 0 else ""}{v:.{d}f}%</td>'


def pct(v, d=1):
    return "—" if v is None else f'{"+" if v > 0 else ""}{v:.{d}f}%'


def updn(v):
    return "up" if (v or 0) > 0 else "dn" if (v or 0) < 0 else ""


def kpis(items):
    return '<div class="ukp">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><em>{e}</em></div>' for a, b, e, c in items) + "</div>"


def chart(title, id_, cap="", tabs="", legend=""):
    c = f'<p class="tcap">{cap}</p>' if cap else ""
    return f'<div class="uch"><h4>{title}</h4>{c}{tabs}{legend}<div class="ct" id="{id_}"></div></div>'


def seg(id_, opts, on):
    return (f'<div class="seg" id="{id_}" style="display:inline-flex;margin:0 8px 10px 0">' +
            "".join(f'<button type="button" data-v="{v}" class="{"on" if v == on else ""}">{t}</button>' for v, t in opts) + "</div>")


def lg(items):
    return '<div class="lg">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in items) + "</div>"


def h2(t, sub=""):
    s = f'<p class="tcap">{sub}</p>' if sub else ""
    return f'<h2 class="bh2">{t}</h2>{s}'


def per_table(zh, per, rows):
    cols = [("1m", T(zh, "近1月", "1M")), ("3m", T(zh, "近3月", "3M")), ("ytd", T(zh, "今年", "YTD")), ("1y", T(zh, "近1年", "1Y")),
            ("3y", T(zh, "3年年化", "3Y /yr")), ("5y", T(zh, "5年年化", "5Y /yr")), ("10y", T(zh, "10年年化", "10Y /yr")), ("20y", T(zh, "20年年化", "20Y /yr"))]
    h = '<div class="ut"><table><thead><tr><th></th>' + "".join(f"<th>{c}</th>" for _, c in cols) + "</tr></thead><tbody>"
    for k, name, me in rows:
        h += f'<tr{" class=\"me\"" if me else ""}><td>{name}</td>' + "".join(pc(per[k].get(c)) for c, _ in cols) + "</tr>"
    return h + "</tbody></table></div>"


def cal_table(zh, cal, rows, since):
    years = sorted({y for k, *_ in rows for y in cal[k] if y >= since}, reverse=True)
    h = '<div class="ut" style="max-height:420px"><table><thead><tr><th>' + T(zh, "年份", "Year") + "</th>" + "".join(f"<th>{n}</th>" for _, n, _ in rows) + "</tr></thead><tbody>"
    for y in years:
        h += f"<tr><td>{y}{T(zh, '（至今）', ' (YTD)') if y == max(years) else ''}</td>" + "".join(pc(cal[k].get(y)) for k, *_ in rows) + "</tr>"
    return h + "</tbody></table></div>"


def dd_table(zh, dds, sym):
    h = ('<div class="ut"><table><thead><tr><th>' + T(zh, "高点", "Peak") + "</th><th>" + T(zh, "高点价", "Peak price") + "</th><th>" + T(zh, "低点", "Trough")
         + "</th><th>" + T(zh, "最大跌幅", "Fall") + "</th><th>" + T(zh, "收复前高", "Recovered") + "</th><th>" + T(zh, "历时", "Took") + "</th></tr></thead><tbody>")
    for e in dds:
        took = (e["rec"] - e["peak"]).days if e["rec"] is not None else None
        h += (f'<tr><td>{e["peak"]:%Y-%m-%d}</td><td>{sym}{e["peakv"]:,.0f}</td><td>{e["trough"]:%Y-%m-%d}</td>{pc(e["depth"])}'
              f'<td>{e["rec"].strftime("%Y-%m-%d") if e["rec"] is not None else T(zh, "尚未收复", "not yet")}</td>'
              f'<td>{(f"{took / 365:.1f} " + T(zh, "年", "yrs")) if took else "—"}</td></tr>')
    return h + "</tbody></table></div>"


def etf_table(zh, rows, groups, bench_name):
    h = ""
    for key, title, cap in groups:
        rs = [r for r in rows if r["mkt"] == key]
        if not rs:
            continue
        h += h2(title, cap)
        h += ('<div class="ut"><table><thead><tr><th>' + T(zh, "代码 · 名称", "Ticker · name") + "</th><th>" + T(zh, "价格", "Price") + "</th><th>" + T(zh, "当日", "Day")
              + "</th><th>" + T(zh, "今年", "YTD") + "</th><th>" + T(zh, "近1年", "1Y") + "</th><th>" + T(zh, "3年年化", "3Y /yr") + "</th><th>"
              + T(zh, f"1年比{bench_name}", f"1Y vs {bench_name}") + "</th><th>" + T(zh, "费率", "Fee") + "</th><th>" + T(zh, "规模", "Assets") + "</th></tr></thead><tbody>")
        for r in rs:
            fee = "—" if r["fee"] is None else f'{r["fee"]:.2f}%'
            aum = "—" if not r["aum"] else (f'${r["aum"] / 1e9:.1f}B' if r["aum"] >= 1e9 else f'${r["aum"] / 1e6:.0f}M')
            diff = '<td class="mut">—</td>' if r["diff"] is None else f'<td>{"+" if r["diff"] > 0 else ""}{r["diff"]:.1f} {T(zh, "个百分点", "pts")}</td>'
            h += (f'<tr><td><b style="font-family:Space Mono,monospace">{r["t"]}</b> <span class="mut">{esc(r["zh"] if zh else r["en"])}</span></td>'
                  f'<td>{r["price"]:,.2f} <span class="mut">{r["cur"]}</span></td>{pc(r["d1"])}{pc(r["ytd"])}{pc(r["y1"])}{pc(r["y3"])}{diff}<td>{fee}</td><td>{aum}</td></tr>')
        h += "</tbody></table></div>"
    return h


def tnav(cur, zh, p, items):
    return '<nav class="tnav">' + "".join(f'<a href="{p}{href}" class="{"on" if href == cur else ""}">{n}</a>' for href, n in items) + "</nav>"


def rank(xs, v):
    """Share of past readings below v, in percent."""
    xs = [x for x in xs if x is not None and x == x]
    return sum(x < v for x in xs) / len(xs) * 100


def standing(zh, r, since):
    if r < .5:
        return T(zh, f"{since} 年以来最低", f"the lowest since {since}")
    if r > 99.5:
        return T(zh, f"{since} 年以来最高", f"the highest since {since}")
    return T(zh, f"比 {since} 年以来 {r:.0f}% 的时间高", f"higher than {r:.0f}% of the time since {since}")


def clamp_last(ws, asof):
    """Weekly points are labelled with the week's Friday; the running week gets the real date."""
    ws[0][-1] = min(ws[0][-1], asof)
    return ws


def hero(zh, name, code, nav, ranges, r0, aria, currencies=None):
    """First screen: the caller gets back a function of (breadcrumb, source line)."""
    seg_ = lambda i, opts, on: f'<div class="sg n" id="{i}">' + "".join(f'<button data-v="{v}"{" class=on" if v == on else ""}>{t}</button>' for v, t in opts) + "</div>"
    return lambda bc, note: (f'<header class="fst"><div class="bar0"><div class="bc">{bc}</div>{nav}</div><div class="ftop"><div><h1>{name}<span>{code}</span></h1>'
            f'<div class="fpr n" id="fpr"></div><p class="fah" id="fwh"></p></div><div class="fctl"><div class="lg n" id="flg"></div>'
            + (seg_("fcu", currencies, "usd") if currencies else "") + seg_("frg", ranges, r0)
            + f'</div></div><svg id="fpc" role="img" aria-label="{aria}"></svg><div class="frl" id="frl"></div></header><div class="meta">{note}</div>')


def page(lang, path, title, lede, meta, body, data, crumb, first=None):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    if "etfc" in data:
        E = data["etfc"]
        body = body.replace('<div class="ct" id="etfc">', lg([(f"c{j % 5 + 1}", E["n"].get(t, t)) for j, t in enumerate(E["s"])]) + '<div class="ct" id="etfc">', 1)
    tdata = data.pop("ta", None)
    h = gh.shell(lang, f"{title} | ZX Capital", lede[:155], path, crumb[1]).replace("</head>", f"<style>{ui.CSS}{tah.CSS if tdata else ''}</style></head>") + '<div class="hx zt">'
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> ' + (
        f'<a href="{p}{crumb[1]}">{crumb[0]}</a> <span>/</span> <span style="color:var(--t)">{esc(title)}</span>' if crumb[1] != path.replace("/zh", "", 1) else f'<span style="color:var(--t)">{crumb[0]}</span>')
    if first:
        h += first[0](bc, meta)
    else:
        h += f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>'
    h += body + '<p class="tdisc">' + T(zh, "数据来自 Yahoo Finance 与 FRED，每个交易日收盘后自动更新，仅供研究参考，不构成投资建议。",
                                          "Data from Yahoo Finance and FRED, refreshed after each close. For research only, not investment advice.") + "</p></div>"
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
          "creator": {"@type": "Organization", "name": "ZX Capital"}}
    h = gh.close(h, lang, ld)
    js = "<script>window.AD=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{aj.JS}</script>"
    if tdata:
        js += "<script>window.PD=" + json.dumps(dict(ta=tdata), ensure_ascii=False, separators=(",", ":")) + f";</script><script>{tah.JS}</script>"
    h = h.replace("</body>", js + "</body>")
    h = zui.reskin(h, lang, path, crumb[1], js=("price-hero.js",) if first else (), data=first[1] if first else None, share=True)
    g.page(path.lstrip("/") + ("index.html" if path.endswith("/") else ""), h)
    return path


GOLD_NAV = lambda zh: [("/gold/", T(zh, "金价看板", "Gold dashboard")), ("/gold/etf.html", T(zh, "黄金 ETF", "Gold ETFs"))]
BTC_NAV = gen_btc.tab_list


RN = lambda zh: {"1": T(zh, "近 1 年", "1 year"), "5": T(zh, "近 5 年", "5 years"), "10": T(zh, "近 10 年", "10 years"), "all": T(zh, "有数据以来", "All")}


def gold_page(lang, G, D, TAr=None):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/gold/"
    title = T(zh, "黄金", "Gold")
    lede = T(zh, "国际金价、人民币克价、长期走势与回撤、和股票比特币的对比，以及影响金价的实际利率、美元和金银比。",
             "Gold in dollars and yuan, its long-run path and drawdowns, how it compares with stocks and bitcoin, and the real rates, dollar and silver ratio behind it.")
    meta = T(zh, f"<b>数据截至 {G['asof']}</b> · COMEX 黄金期货（GC=F）· Yahoo Finance · 实际利率来自 FRED（{G['tips_d']}）",
             f"<b>Data to {G['asof']}</b> · COMEX gold futures (GC=F) · Yahoo Finance · real yields from FRED ({G['tips_d']})")
    v = (T(zh, f"国际金价报 <b>${G['price']:,.0f}</b>/盎司，折合人民币约 <b>¥{G['cny']:,.0f}</b>/克。今年以来 {pct(G['per']['gold']['ytd'])}，近一年 {pct(G['per']['gold']['1y'])}；"
                 f"比 {G['ath_d']} 的历史高点 ${G['ath']:,.0f} 低 <b>{abs(G['from_ath']):.1f}%</b>。",
                 f"Gold is <b>${G['price']:,.0f}</b>/oz, about <b>¥{G['cny']:,.0f}</b> a gram. {pct(G['per']['gold']['ytd'])} this year, {pct(G['per']['gold']['1y'])} over a year, "
                 f"<b>{abs(G['from_ath']):.1f}%</b> below the {G['ath_d']} record of ${G['ath']:,.0f}."))
    yr = G["series"]["usd_d"][1][-252:]
    lo, hi = min(yr), max(yr)
    tips = G["series"]["real"][2]
    k = kpis([(T(zh, "今年以来", "Year to date"), pct(G['per']['gold']['ytd']), T(zh, "按美元计", "in dollars"), updn(G['per']['gold']['ytd'])),
              (T(zh, "近 1 年", "1 year"), pct(G['per']['gold']['1y']), T(zh, f"年化波动 {G['vol1y']:.0f}%", f"volatility {G['vol1y']:.0f}%"), updn(G['per']['gold']['1y'])),
              (T(zh, "距历史高点", "From record"), pct(G['from_ath']), f"${G['ath']:,.0f} · {G['ath_d']}", updn(G['from_ath'])),
              (T(zh, "人民币克价", "In yuan"), f"¥{G['cny']:,.1f}", T(zh, f"元/克，汇率 {G['fx']:.3f}", f"¥/gram at {G['fx']:.3f}"), ""),
              (T(zh, "美元指数", "Dollar index"), f"{G['dxy']:.1f}", T(zh, f"近 1 年 {pct(G['per']['dxy']['1y'])}", f"1y {pct(G['per']['dxy']['1y'])}"), "")])
    first = (hero(zh, title, T(zh, "美元/盎司", "$/oz"), tnav("/gold/", zh, p, GOLD_NAV(zh)), [("1", T(zh, "1 年", "1Y")), ("5", T(zh, "5 年", "5Y")), ("10", T(zh, "10 年", "10Y")), ("all", T(zh, "全部", "All"))], "1",
                  T(zh, "金价走势", "Gold price"), [("usd", T(zh, "美元/盎司", "$/oz")), ("cny", T(zh, "人民币/克", "¥/gram"))]),
             dict(price=G["price"], chg=round(G["chg"], 2), dp=1, k=G["fx"] / ac.OZ_G, src="gold", live="https://api.gold-api.com/price/XAU", rn=RN(zh), r0="1",
                  when=T(zh, f"{int(G['asof'][5:7])} 月 {int(G['asof'][8:])} 日期货价", f"Futures, {G['asof']}"),
                  main=dict(usd=dict(w=clamp_last(G["series"]["usd_w"], G["asof"]), d=G["series"]["usd_d"], sym="$"), cny=dict(w=clamp_last(G["series"]["cny_w"], G["asof"]), d=G["series"]["cny_d"], sym="¥", dp=1)),
                  rulers=[[T(zh, "过去一年的价格区间", "Range of the past year"), T(zh, f"离最高点 {pct((G['price'] / hi - 1) * 100)}，离最低点 {pct((G['price'] / lo - 1) * 100)}", f"{pct((G['price'] / hi - 1) * 100)} from the high, {pct((G['price'] / lo - 1) * 100)} from the low"),
                           (G["price"] - lo) / (hi - lo) * 100, None, [T(zh, "最低 ", "Low ") + f"{lo:,.0f}", "", T(zh, "最高 ", "High ") + f"{hi:,.0f}"]],
                          [T(zh, "金银比", "Gold/silver ratio"), T(zh, "现在 ", "") + f"{G['ratio']:.1f}" + T(zh, "，", " now, ") + standing(zh, G["ratio_pct"], "2000"),
                           G["ratio_pct"], 50, [f"{min(G['series']['ratio'][1]):.0f}", T(zh, "中位数 ", "Median ") + f"{G['ratio_med']:.0f}", f"{max(G['series']['ratio'][1]):.0f}"]],
                          [T(zh, "美国 10 年期实际利率", "US 10-year real yield"), T(zh, "现在 ", "") + f"{G['tips']:.2f}%" + T(zh, "，", " now, ") + standing(zh, rank(tips, G["tips"]), G["series"]["real"][0][0][:4]),
                           rank(tips, G["tips"]), 50, [f"{min(tips):.1f}%", T(zh, "中位数 ", "Median ") + f"{sorted(tips)[len(tips) // 2]:.1f}%", f"{max(tips):.1f}%"]]]))
    body = f'<div class="verdict">{v}</div>' + k
    tdata = None
    if TAr:
        th, tdata = tah.section(GP, lang, "GC=F", {"street": {}}, TAr, T(zh, "黄金", "Gold"))
        body += th
    body += h2(T(zh, "黄金和股票、比特币比", "Gold against stocks and bitcoin"), T(zh, "标普500 为含分红的全收益指数；3 年以上为年化收益率。", "S&P 500 is the total-return index; 3 years and longer are annualised."))
    body += per_table(zh, G["per"], [("gold", T(zh, "黄金", "Gold"), True), ("spx", T(zh, "标普500", "S&P 500"), False), ("btc", T(zh, "比特币", "Bitcoin"), False), ("dxy", T(zh, "美元指数", "Dollar index"), False)])
    body += chart(T(zh, "黄金每年涨跌", "Gold by calendar year"), "yr")
    body += cal_table(zh, G["cal"], [("gold", T(zh, "黄金", "Gold"), 0), ("spx", T(zh, "标普500", "S&P 500"), 0), ("btc", T(zh, "比特币", "Bitcoin"), 0)], 2001)
    body += h2(T(zh, "回撤：黄金也会大跌", "Drawdowns: gold falls too"), T(zh, "从前一个高点算起跌了多少。2011 年的高点花了近 9 年才收复。", "How far below its last high. The 2011 peak took almost nine years to win back."))
    body += chart(T(zh, "距历史高点", "Below the previous high"), "dd") + dd_table(zh, G["dds"], "$")
    pre, post = G["corr_pre"], G["corr_post"]
    body += h2(T(zh, "金价和实际利率", "Gold and real interest rates"),
               T(zh, f"黄金不生息，持有它的机会成本是实际利率（扣通胀后的国债收益）。按周算，2010–2021 年金价涨跌与实际利率变动的相关系数是 {pre:.2f}，2022 年以来是 {post:.2f}："
                     f"实际利率从 2021 年底的 {G['tips_2021']:.2f}% 升到 {G['tips']:.2f}%，金价却从 ${G['gold_2021']:,.0f} 涨到 ${G['price']:,.0f}，这层关系明显变弱。",
                 f"Gold pays nothing, so its cost of carry is the real yield. Weekly, gold and changes in the real yield correlated at {pre:.2f} in 2010–2021 and {post:.2f} since 2022: "
                 f"the real yield rose from {G['tips_2021']:.2f}% at the end of 2021 to {G['tips']:.2f}%, yet gold went from ${G['gold_2021']:,.0f} to ${G['price']:,.0f}."))
    body += chart(T(zh, "金价（对数坐标）", "Gold (log scale)"), "real") + chart(T(zh, "美国 10 年期实际利率", "US 10-year real yield"), "real2")
    body += chart(T(zh, "金银比", "Gold/silver ratio"), "ratio", T(zh, f"一盎司黄金能换多少盎司白银。现在 {G['ratio']:.1f}，2000 年以来的中位数是 {G['ratio_med']:.0f}。",
                                                               f"Ounces of silver per ounce of gold: {G['ratio']:.1f} now, {G['ratio_med']:.0f} median since 2000."))
    body += (f'<section class="notes"><h2>{T(zh, "说明", "Notes")}</h2>'
             f'<div><b>{T(zh, "金价", "Gold price")}</b>{T(zh, "用 COMEX 黄金近月期货连续合约（GC=F）的收盘价，和伦敦现货金价通常只差几美元。", "COMEX front-month gold futures (GC=F), usually within a few dollars of London spot.")}</div>'
             f'<div><b>{T(zh, "人民币克价", "Yuan per gram")}</b>{T(zh, "美元金价 × 美元兑人民币汇率 ÷ 31.1035。它不是上海黄金交易所 Au99.99 的报价，两者之间有进口和供需造成的价差。", "Dollar price × USD/CNY ÷ 31.1035. This is not the Shanghai Gold Exchange Au99.99 quote, which trades at an import premium or discount.")}</div>'
             f'<div><b>{T(zh, "怎么买", "How to own it")}</b>{T(zh, "美股、港股、A股都有跟踪金价的 ETF，费率和规模对比见", "Gold ETFs trade in New York, Hong Kong and Shanghai/Shenzhen; fees and sizes compared on")} <a href="{p}/gold/etf.html" style="color:#00dc82">{T(zh, "黄金 ETF", "Gold ETFs")}</a>。</div>'
             f'<div><b>{T(zh, "放进组合", "In a portfolio")}</b>{T(zh, "想看配一部分黄金对组合收益和回撤的影响，用", "To see what a slice of gold does to returns and drawdowns, try the")} <a href="{p}/calculator/portfolio.html?w_spx=25&w_bond=25&w_gold=25&w_cash=25" style="color:#00dc82">{T(zh, "投资组合回测", "portfolio backtest")}</a>。</div></section>')
    data = dict(dd=G["series"]["dd"], ratio=G["series"]["ratio"], ratio_med=G["ratio_med"], real=G["series"]["real"],
                years=sorted(y for y in G["cal"]["gold"] if y >= 2001), cal={y: round(v, 2) for y, v in G["cal"]["gold"].items()})
    if tdata:
        data["ta"] = tdata
    return page(lang, path, title, lede, meta, body, data, (T(zh, "黄金", "Gold"), "/gold/"), first)


def gold_etf_page(lang, d, G):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/gold/etf.html"
    g_usd = ac.s_(d, "GC=F")
    bench = {"USD": g_usd, "HKD": (g_usd * ac.s_(d, "HKD=X").reindex(g_usd.index, method="ffill")).dropna(),
             "CNY": (g_usd * ac.s_(d, "CNY=X").reindex(g_usd.index, method="ffill")).dropna()}
    rows = ac.etf_rows(d, ad.GOLD_ETFS, bench)
    title = T(zh, "黄金 ETF", "Gold ETFs")
    lede = T(zh, "美股、港股、A股的主要黄金 ETF 和金矿股 ETF：价格、各期收益、费率、规模，以及近一年和金价的差距。",
             "The main gold and gold-miner ETFs in New York, Hong Kong and China: prices, returns, fees, size, and how far each strayed from gold over a year.")
    meta = T(zh, f"<b>数据截至 {G['asof']}</b> · Yahoo Finance · 费率和规模为 Yahoo Finance 数据，以基金公司公告为准",
             f"<b>Data to {G['asof']}</b> · Yahoo Finance · fees and assets as reported by Yahoo Finance")
    body = tnav("/gold/etf.html", zh, p, GOLD_NAV(zh))
    body += chart(T(zh, "近一年走势（起点 = 100）", "Last year (start = 100)"), "etfc", T(zh, "同一只黄金，在不同市场、按不同货币计价的表现。", "The same metal, listed in different markets and currencies."))
    body += etf_table(zh, rows, [("us", T(zh, "美股", "US-listed"), T(zh, "持有实物金条，按美元计价。", "Hold bullion; priced in dollars.")),
                                 ("hk", T(zh, "港股", "Hong Kong"), T(zh, "按港元计价；2840 和美股 GLD 是同一只基金。", "Priced in HKD; 2840 is the same fund as GLD.")),
                                 ("cn", T(zh, "A股", "China A-share"), T(zh, "跟踪上海黄金交易所 Au99.99，按人民币计价，和国际金价之间有境内溢价或折价。费率 Yahoo 未提供。", "Track the Shanghai Gold Exchange's Au99.99 in yuan, which trades at an onshore premium or discount. Fees not reported by Yahoo.")),
                                 ("miner", T(zh, "金矿股", "Gold miners"), T(zh, "买的是金矿公司股票，涨跌通常比金价大得多，不是黄金本身。", "Mining shares, not the metal; they usually swing far more than gold."))],
                      T(zh, "金价", "gold"))
    body += ('<section class="notes"><h2>' + T(zh, "说明", "Notes") + '</h2><div><b>' + T(zh, "1 年比金价", "1Y vs gold") + '</b>'
             + T(zh, "ETF 近一年收益减去同币种金价（COMEX 金价按当日汇率折算）近一年涨幅。美股实物金 ETF 的差距大致等于费率；A股 ETF 的差距还包含境内金价的溢价变化。",
                 "The ETF's 1-year return minus gold's in the same currency. For US bullion ETFs the gap is roughly the fee; for A-share ETFs it also reflects the onshore premium.")
             + '</div><div><b>' + T(zh, "费率", "Fees") + '</b>' + T(zh, "每年从基金资产中扣除的管理费，来自 Yahoo Finance。", "Annual expense ratio from Yahoo Finance.") + '</div></section>')
    data = dict(etfc=dict(ac.norm_since(d, ["GC=F", "GLD", "2840.HK", "518880.SS", "GDX"], ac.s_(d, "GC=F").index[-1] - ac.pd.DateOffset(years=1)),
                          n={"GC=F": T(zh, "金价（美元）", "Gold ($)"), "GLD": "GLD", "2840.HK": "2840.HK", "518880.SS": "518880", "GDX": T(zh, "GDX 金矿股", "GDX miners")}))
    return page(lang, path, title, lede, meta, body, data, (T(zh, "黄金", "Gold"), "/gold/"))


def btc_page(lang, B, d):
    """The dashboard: this makes the first screen, gen_btc the rest."""
    zh = lang == "zh"
    title = T(zh, "比特币", "Bitcoin")
    c3 = B["cycles"][-1]
    s = B["series"]
    yr = s["d"][1][-365:]
    lo, hi = min(yr), max(yr)
    xs = [w / m for w, m in zip(s["w"][1], s["sma"]) if m]
    x = B["price"] / B["sma200w"]
    days = c3["now_days"]
    first = (hero(zh, title, "BTC", "", [("1", T(zh, "1 年", "1Y")), ("5", T(zh, "5 年", "5Y")), ("all", T(zh, "全部", "All"))], "all", T(zh, "比特币价格走势", "Bitcoin price")),
             dict(price=B["price"], chg=round(B["chg"], 2), dp=0, k=0, src="cb", live="https://api.exchange.coinbase.com/products/BTC-USD/stats", rn=RN(zh), r0="all",
                  when=T(zh, f"{int(B['asof'][5:7])} 月 {int(B['asof'][8:])} 日价格", f"Price on {B['asof']}"), ovn=T(zh, "200 周均线", "200-week average"),
                  main=dict(usd=dict(w=clamp_last(s["w"], B["asof"]), d=s["d"], sym="$", ov=s["sma"])),
                  rulers=[[T(zh, "过去一年的价格区间", "Range of the past year"), T(zh, f"离最高点 {pct((B['price'] / hi - 1) * 100)}，离最低点 {pct((B['price'] / lo - 1) * 100)}", f"{pct((B['price'] / hi - 1) * 100)} from the high, {pct((B['price'] / lo - 1) * 100)} from the low"),
                           (B["price"] - lo) / (hi - lo) * 100, None, [T(zh, "最低 ", "Low ") + f"{lo:,.0f}", "", T(zh, "最高 ", "High ") + f"{hi:,.0f}"]],
                          [T(zh, "现价和 200 周均线的比值", "Price against the 200-week average"), T(zh, "现在 ", "") + f"{x:.2f}" + T(zh, " 倍，", "× now, ") + standing(zh, rank(xs, x), next(d for d, m in zip(s["w"][0], s["sma"]) if m)[:4]),
                           rank(xs, x), 50, [f"{min(xs):.2f}×", T(zh, "中位数 ", "Median ") + f"{sorted(xs)[len(xs) // 2]:.2f}×", f"{max(xs):.1f}×"]],
                          [T(zh, "四年减半周期走到哪了", "Where the four-year cycle stands"), T(zh, f"减半后第 {days} 天，价格是减半当天的 {c3['now_x']:.2f} 倍", f"Day {days} after the halving, at {c3['now_x']:.2f}× the halving price"),
                           days / 1461 * 100, None, [T(zh, f"{c3['h'][:4]} 年 {int(c3['h'][5:7])} 月减半", f"Halving {c3['h'][:7]}"), "", T(zh, "下一次约在 4 年后", "Next, about 4 years on")]]]))
    head = first[0]("", "").replace('<div class="bar0"><div class="bc"></div></div>', gen_btc.tabs("/btc/", zh)).replace('<div class="meta"></div>', "")
    return gen_btc.build(lang, B, d, (head, first[1]))


def btc_etf_page(lang, d, B):
    zh = lang == "zh"
    b = ac.s_(d, "BTC-USD")
    bench = {"USD": b, "HKD": (b * ac.s_(d, "HKD=X").reindex(b.index, method="ffill")).dropna()}
    q = ac.norm_since(d, ["BTC-USD", "IBIT", "GBTC", "MSTR", "COIN"], ac.pd.Timestamp("2024-01-11"))
    perf = dict(d=q["dates"], v=q["s"], s=["BTC-USD", "GBTC", "MSTR", "COIN"], n={"BTC-USD": T(zh, "比特币", "Bitcoin"), "GBTC": "GBTC", "MSTR": "MSTR", "COIN": "COIN"})
    return gen_btc.etf(lang, d, B, ac.etf_rows(d, ad.BTC_ETFS, bench), perf)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items() if k != "series"}
    if isinstance(o, list):
        return [_clean(v) for v in o]
    if hasattr(o, "strftime"):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, float):
        return None if o != o else round(o, 4)
    return o


def main():
    g.OUT = ROOT
    d = ad.load()
    whole = ad.whole_days(d)
    G, B = ac.gold(d), ac.btc(d)
    TG = TB = None
    try:
        mk = dict(dxy=d["px"]["DX-Y.NYB"], ry=d["tips"], y2=d["y2"])
        if "GC=F" in d.get("ohlc", {}):
            TG = ta.analyse(d["ohlc"]["GC=F"], d["ohlc"]["GC=F"]["Close"], mk, None, ta.ASSET_CFG["gold"])
        if "BTC-USD" in d.get("ohlc", {}):
            TB = ta.analyse(whole, whole["Close"], mk, None, ta.ASSET_CFG["btc"])
    except Exception as e:  # noqa: BLE001
        print("technical section skipped:", e)
    for e in B["dds"] + G["dds"]:
        pass
    out = []
    for lang in ("en", "zh"):
        out += [gold_page(lang, G, d, TG), gold_etf_page(lang, d, G), btc_page(lang, B, d), btc_etf_page(lang, d, B)]
        if TB:
            out.append(gen_btc.signals(lang, whole, TB))
    for k, X in (("gold", G), ("btc", B)):
        X2 = {kk: vv for kk, vv in X.items() if kk not in ("series",)}
        if "cycles" in X2:
            X2["cycles"] = [{a: b for a, b in c.items() if a != "pts"} for c in X2["cycles"]]
        with open(os.path.join(ROOT, k, "data.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(fetched_utc=d["fetched"], **_clean(X2)), fh, ensure_ascii=False, separators=(",", ":"))
    print("wrote", *out)


if __name__ == "__main__":
    main()
