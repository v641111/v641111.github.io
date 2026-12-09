"""Gold and bitcoin sections: /gold/, /gold/etf.html, /btc/, /btc/etf.html (+ /zh/).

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
    s = f'<p class="tcap" style="margin:0 2px 10px">{sub}</p>' if sub else ""
    return f'<h3 style="font-size:19px;color:#f1f5f9;margin:34px 2px 6px">{t}</h3>{s}'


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


def page(lang, path, title, lede, meta, body, data, crumb):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    if "etfc" in data:
        E = data["etfc"]
        body = body.replace('<div class="ct" id="etfc">', lg([(f"c{j % 5 + 1}", E["n"].get(t, t)) for j, t in enumerate(E["s"])]) + '<div class="ct" id="etfc">', 1)
    tdata = data.pop("ta", None)
    h = gh.shell(lang, f"{title} | ZX Capital", lede[:155], path, crumb[1]).replace("</head>", f"<style>{ui.CSS}{tah.CSS if tdata else ''}</style></head>") + '<div class="hx zt">'
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> ' + (
        f'<a href="{p}{crumb[1]}">{crumb[0]}</a> <span>/</span> <span style="color:var(--t)">{esc(title)}</span>' if crumb[1] != path.replace("/zh", "", 1) else f'<span style="color:var(--t)">{crumb[0]}</span>')
    h += f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>'
    h += body + '<p class="tdisc">' + T(zh, "数据来自 Yahoo Finance 与 FRED，每个交易日收盘后自动更新，仅供研究参考，不构成投资建议。",
                                          "Data from Yahoo Finance and FRED, refreshed after each close. For research only, not investment advice.") + "</p></div>"
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
          "creator": {"@type": "Organization", "name": "ZX Capital"}}
    h = gh.close(h, lang, ld)
    js = "<script>window.AD=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{aj.JS}</script>"
    if tdata:
        js += "<script>window.PD=" + json.dumps(dict(ta=tdata), ensure_ascii=False, separators=(",", ":")) + f";</script><script>{tah.JS}</script>"
    g.page(path.lstrip("/") + ("index.html" if path.endswith("/") else ""), h.replace("</body>", js + "</body>"))
    return path


GOLD_NAV = lambda zh: [("/gold/", T(zh, "金价看板", "Gold dashboard")), ("/gold/etf.html", T(zh, "黄金 ETF", "Gold ETFs"))]
BTC_NAV = lambda zh: [("/btc/", T(zh, "比特币看板", "Bitcoin dashboard")), ("/btc/etf.html", T(zh, "比特币 ETF", "Bitcoin ETFs")),
                      ("/crypto/", T(zh, "加密行情", "Crypto prices")), ("/defi/", T(zh, "DeFi 收益", "DeFi yields"))]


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
    k = kpis([(T(zh, "国际金价", "Gold"), f"${G['price']:,.0f}", T(zh, f"美元/盎司 · 当日 {pct(G['chg'], 2)}", f"$/oz · day {pct(G['chg'], 2)}"), "g"),
              (T(zh, "人民币克价", "In yuan"), f"¥{G['cny']:,.1f}", T(zh, f"元/克 · 汇率 {G['fx']:.3f}", f"¥/gram at {G['fx']:.3f}"), ""),
              (T(zh, "今年以来", "Year to date"), pct(G['per']['gold']['ytd']), T(zh, "按美元计", "in dollars"), ""),
              (T(zh, "近 1 年", "1 year"), pct(G['per']['gold']['1y']), T(zh, f"年化波动 {G['vol1y']:.0f}%", f"volatility {G['vol1y']:.0f}%"), ""),
              (T(zh, "距历史高点", "From record"), pct(G['from_ath']), G['ath_d'], ""),
              (T(zh, "金银比", "Gold/silver"), f"{G['ratio']:.1f}", T(zh, f"2000 年来中位数 {G['ratio_med']:.0f}，高于 {G['ratio_pct']:.0f}% 的时间", f"median {G['ratio_med']:.0f} since 2000"), ""),
              (T(zh, "美元指数", "Dollar index"), f"{G['dxy']:.1f}", T(zh, f"近 1 年 {pct(G['per']['dxy']['1y'])}", f"1y {pct(G['per']['dxy']['1y'])}"), ""),
              (T(zh, "10 年期实际利率", "10y real yield"), f"{G['tips']:.2f}%", T(zh, "美国 TIPS 收益率", "US TIPS yield"), "")])
    body = tnav("/gold/", zh, p, GOLD_NAV(zh)) + f'<div class="verdict">{v}</div>' + k
    body += chart(T(zh, "金价走势", "Gold price"), "pc", "", seg("pc_r", [("1", T(zh, "1年", "1Y")), ("5", T(zh, "5年", "5Y")), ("10", T(zh, "10年", "10Y")), ("all", T(zh, "全部", "All"))], "5")
                  + seg("pc_c", [("usd", T(zh, "美元/盎司", "$/oz")), ("cny", T(zh, "人民币/克", "¥/gram"))], "usd"))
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
    data = dict(main=dict(usd=dict(w=G["series"]["usd_w"], d=G["series"]["usd_d"], sym="$"), cny=dict(w=G["series"]["cny_w"], d=G["series"]["cny_d"], sym="¥", dp=1)),
                dd=G["series"]["dd"], ratio=G["series"]["ratio"], ratio_med=G["ratio_med"], real=G["series"]["real"],
                years=sorted(y for y in G["cal"]["gold"] if y >= 2001), cal={y: round(v, 2) for y, v in G["cal"]["gold"].items()})
    if tdata:
        data["ta"] = tdata
    return page(lang, path, title, lede, meta, body, data, (T(zh, "黄金", "Gold"), "/gold/"))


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


def btc_page(lang, B, TAr=None):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/btc/"
    title = T(zh, "比特币", "Bitcoin")
    lede = T(zh, "比特币价格、200 周均线、四年减半周期、历次大回撤，以及它和黄金、美股的收益、波动和相关性对比。",
             "Bitcoin's price and 200-week average, the four-year halving cycles, its big drawdowns, and how it compares with gold and US stocks.")
    meta = T(zh, f"<b>数据截至 {B['asof']}</b> · BTC-USD · Yahoo Finance", f"<b>Data to {B['asof']}</b> · BTC-USD · Yahoo Finance")
    c3 = B["cycles"][-1]
    v = T(zh, f"比特币报 <b>${B['price']:,.0f}</b>，今年以来 {pct(B['per']['btc']['ytd'])}，比 {B['ath_d']} 的历史高点 ${B['ath']:,.0f} 低 <b>{abs(B['from_ath']):.1f}%</b>。"
              f"现价是 200 日均线的 {B['mayer']:.2f} 倍，{'低于' if B['price'] < B['sma200w'] else '高于'} 200 周均线 ${B['sma200w']:,.0f}。"
              f"这一轮减半（{c3['h']}）后已过 {c3['now_days']} 天，价格是减半当天的 {c3['now_x']:.2f} 倍。",
          f"Bitcoin is <b>${B['price']:,.0f}</b>, {pct(B['per']['btc']['ytd'])} this year and <b>{abs(B['from_ath']):.1f}%</b> below the {B['ath_d']} record of ${B['ath']:,.0f}. "
          f"It trades at {B['mayer']:.2f}× its 200-day average and {'below' if B['price'] < B['sma200w'] else 'above'} the 200-week average of ${B['sma200w']:,.0f}. "
          f"{c3['now_days']} days after the {c3['h']} halving it is {c3['now_x']:.2f}× the halving-day price.")
    k = kpis([(T(zh, "比特币", "Bitcoin"), f"${B['price']:,.0f}", T(zh, f"当日 {pct(B['chg'], 2)}", f"day {pct(B['chg'], 2)}"), "g"),
              (T(zh, "今年以来", "Year to date"), pct(B['per']['btc']['ytd']), T(zh, f"近 1 年 {pct(B['per']['btc']['1y'])}", f"1y {pct(B['per']['btc']['1y'])}"), ""),
              (T(zh, "距历史高点", "From record"), pct(B['from_ath']), f"${B['ath']:,.0f} · {B['ath_d']}", ""),
              (T(zh, "200 周均线", "200-week avg"), f"${B['sma200w']:,.0f}", T(zh, f"现价为其 {B['price'] / B['sma200w']:.2f} 倍", f"price is {B['price'] / B['sma200w']:.2f}×"), ""),
              (T(zh, "梅耶倍数", "Mayer multiple"), f"{B['mayer']:.2f}", T(zh, f"现价 ÷ 200 日均线 ${B['sma200d']:,.0f}", f"price ÷ 200-day avg ${B['sma200d']:,.0f}"), ""),
              (T(zh, "30 日波动率", "30-day volatility"), f"{B['vol30']:.0f}%", T(zh, f"年化；黄金 {B['gvol']:.0f}%，标普 {B['svol']:.0f}%", f"annualised; gold {B['gvol']:.0f}%, S&P {B['svol']:.0f}%"), ""),
              (T(zh, "和标普相关性", "Corr. with S&P"), f"{B['corr_spx']:.2f}", T(zh, "近 1 年日收益", "daily, 1 year"), ""),
              (T(zh, "和黄金相关性", "Corr. with gold"), f"{B['corr_gold']:.2f}", T(zh, "近 1 年日收益", "daily, 1 year"), "")])
    body = tnav("/btc/", zh, p, BTC_NAV(zh)) + f'<div class="verdict">{v}</div>' + k
    body += chart(T(zh, "比特币价格（对数坐标）", "Bitcoin price (log scale)"), "pc", T(zh, "对数坐标下，同样的高度代表同样的涨跌幅。", "On a log scale equal heights are equal percentage moves."),
                  seg("pc_r", [("1", T(zh, "1年", "1Y")), ("5", T(zh, "5年", "5Y")), ("all", T(zh, "全部", "All"))], "all"),
                  lg([("c1", T(zh, "比特币", "Bitcoin")), ("c3", T(zh, "200 周均线", "200-week average"))]))
    tdata = None
    if TAr:
        th, tdata = tah.section(GP, lang, "BTC-USD", {"street": {}}, TAr, T(zh, "比特币", "Bitcoin"))
        body += th
    body += h2(T(zh, "四年减半周期", "The four-year halving cycles"),
               T(zh, "每约四年，新挖出的比特币减少一半。下图把每次减半当天的价格记为 1 倍，看之后四年的走势。顶点倍数一轮比一轮低。",
                 "About every four years the new-coin reward halves. Each line starts at 1× on halving day and runs four years. Each peak has been lower than the last."))
    body += chart(T(zh, "减半后的价格倍数（对数坐标）", "Multiple of halving-day price (log scale)"), "cyc", "", "",
                  lg([("c5", "2016"), ("c2", "2020"), ("c1", "2024")]))
    h = ('<div class="ut"><table><thead><tr><th>' + T(zh, "减半日", "Halving") + "</th><th>" + T(zh, "当天价格", "Price") + "</th><th>" + T(zh, "周期高点", "Cycle high")
         + "</th><th>" + T(zh, "高点日期", "Date") + "</th><th>" + T(zh, "减半后天数", "Days after") + "</th><th>" + T(zh, "高点倍数", "Peak multiple") + "</th><th>"
         + T(zh, "高点后最大跌幅", "Fall from high") + "</th></tr></thead><tbody>")
    for c in B["cycles"]:
        done = c["now_days"] >= 1400
        h += (f'<tr><td>{c["h"]}</td><td>${c["base"]:,.0f}</td><td>${c["top"]:,.0f}</td><td>{c["top_d"]}</td><td>{c["top_days"]}</td><td>{c["top_x"]:.1f}×</td>'
              f'{pc(c["low_after"]) if done or c["low_after"] < -30 else "<td class=mut>—</td>"}</tr>')
    body += h + "</tbody></table></div>"
    body += h2(T(zh, "和黄金、美股比", "Against gold and US stocks"), T(zh, "标普500 为含分红的全收益指数；3 年以上为年化收益率。", "S&P 500 is the total-return index; 3 years and longer are annualised."))
    body += per_table(zh, B["per"], [("btc", T(zh, "比特币", "Bitcoin"), True), ("gold", T(zh, "黄金", "Gold"), False), ("spx", T(zh, "标普500", "S&P 500"), False)]).replace("<th>20年年化</th>", "").replace("<th>20Y /yr</th>", "")
    body += chart(T(zh, "比特币每年涨跌", "Bitcoin by calendar year"), "yr")
    body += cal_table(zh, B["cal"], [("btc", T(zh, "比特币", "Bitcoin"), 0), ("gold", T(zh, "黄金", "Gold"), 0), ("spx", T(zh, "标普500", "S&P 500"), 0)], 2015)
    body += h2(T(zh, "回撤：跌 50% 以上是常态", "Drawdowns: falls of half are routine"), T(zh, "从前一个高点算起跌了多少。", "How far below its last high."))
    body += chart(T(zh, "距历史高点", "Below the previous high"), "dd") + dd_table(zh, B["dds"], "$")
    body += (f'<section class="notes"><h2>{T(zh, "说明", "Notes")}</h2>'
             f'<div><b>{T(zh, "价格", "Price")}</b>{T(zh, "Yahoo Finance 的 BTC-USD，按 UTC 日收盘，数据从 2014 年 9 月开始。", "Yahoo Finance BTC-USD daily closes (UTC), from September 2014.")}</div>'
             f'<div><b>{T(zh, "梅耶倍数", "Mayer multiple")}</b>{T(zh, "现价除以 200 日均线。历史上低于 1 的时候不多，高于 2.4 通常是过热阶段。", "Price over the 200-day average. Below 1 has been uncommon; above 2.4 has marked overheated phases.")}</div>'
             f'<div><b>{T(zh, "减半周期", "Halving cycles")}</b>{T(zh, "过去三轮只是三个样本，规律可能失效。", "Three cycles are only three data points; the pattern may not hold.")}</div>'
             f'<div><b>{T(zh, "怎么买", "How to own it")}</b>{T(zh, "美股和港股的现货比特币 ETF 对比见", "Spot bitcoin ETFs in New York and Hong Kong are compared on")} <a href="{p}/btc/etf.html" style="color:#00dc82">{T(zh, "比特币 ETF", "Bitcoin ETFs")}</a>；'
             f'{T(zh, "其他币种价格见", "other coins on")} <a href="{p}/crypto/" style="color:#00dc82">{T(zh, "加密行情", "Crypto prices")}</a>。</div></section>')
    s = B["series"]
    data = dict(log=True, main=dict(usd=dict(w=s["w"], d=s["d"], sym="$", ov=s["sma"])), dd=s["dd"], cycles=B["cycles"],
                years=sorted(y for y in B["cal"]["btc"] if y >= 2015), cal={y: round(v, 2) for y, v in B["cal"]["btc"].items()})
    if tdata:
        data["ta"] = tdata
    return page(lang, path, title, lede, meta, body, data, (T(zh, "比特币", "Bitcoin"), "/btc/"))


def btc_etf_page(lang, d, B):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/btc/etf.html"
    b = ac.s_(d, "BTC-USD")
    bench = {"USD": b, "HKD": (b * ac.s_(d, "HKD=X").reindex(b.index, method="ffill")).dropna()}
    rows = ac.etf_rows(d, ad.BTC_ETFS, bench)
    title = T(zh, "比特币 ETF", "Bitcoin ETFs")
    lede = T(zh, "美股和港股的现货比特币 ETF、期货 ETF 和比特币概念股：价格、各期收益、费率、规模，以及近一年和比特币的差距。",
             "Spot bitcoin ETFs in New York and Hong Kong, a futures ETF and bitcoin-linked stocks: prices, returns, fees, size, and how far each strayed from bitcoin over a year.")
    meta = T(zh, f"<b>数据截至 {B['asof']}</b> · Yahoo Finance · 费率和规模为 Yahoo Finance 数据，以基金公司公告为准",
             f"<b>Data to {B['asof']}</b> · Yahoo Finance · fees and assets as reported by Yahoo Finance")
    body = tnav("/btc/etf.html", zh, p, BTC_NAV(zh))
    body += chart(T(zh, "美股现货 ETF 上市以来（起点 = 100，对数坐标）", "Since US spot ETFs launched (start = 100, log scale)"), "etfc",
                  T(zh, "2024 年 1 月 11 日美国现货比特币 ETF 开始交易。概念股的波动比比特币本身大得多。", "US spot bitcoin ETFs began trading on 11 January 2024. Bitcoin-linked stocks swing far more than the coin."))
    body += etf_table(zh, rows, [("us", T(zh, "美股现货 ETF", "US spot ETFs"), T(zh, "直接持有比特币，按美元计价。GBTC 是由信托转来的，费率明显更高。", "Hold bitcoin directly; priced in dollars. GBTC converted from a trust and charges far more.")),
                                 ("hk", T(zh, "港股现货 ETF", "Hong Kong spot ETFs"), T(zh, "2024 年 4 月上市，按港元计价，支持实物申赎。", "Listed April 2024, priced in HKD, with in-kind creation.")),
                                 ("fut", T(zh, "期货 ETF", "Futures ETF"), T(zh, "持有 CME 比特币期货，需要不断展期，长期会落后于现货。", "Holds CME futures and rolls them, which drags on returns over time.")),
                                 ("stock", T(zh, "比特币概念股", "Bitcoin-linked stocks"), T(zh, "股票，不是 ETF：Strategy 持有大量比特币，Coinbase 是交易所，MARA 是矿企。", "Stocks, not funds: Strategy holds bitcoin, Coinbase runs an exchange, MARA mines."))],
                      T(zh, "比特币", "bitcoin"))
    body += ('<section class="notes"><h2>' + T(zh, "说明", "Notes") + '</h2><div><b>' + T(zh, "1 年比比特币", "1Y vs bitcoin") + '</b>'
             + T(zh, "近一年收益减去同币种比特币的近一年涨幅。ETF 按美东收盘，比特币按 UTC 收盘，时点不同会带来小幅差异。",
                 "The 1-year return minus bitcoin's in the same currency. ETFs close in New York and bitcoin at UTC midnight, so small gaps are timing.")
             + '</div><div><b>' + T(zh, "费率", "Fees") + '</b>' + T(zh, "来自 Yahoo Finance，部分基金处于费率减免期，显示的可能是减免后的数字。", "From Yahoo Finance; some funds are in fee waivers, which may show as a lower figure.") + '</div></section>')
    data = dict(etfc=dict(ac.norm_since(d, ["BTC-USD", "IBIT", "GBTC", "MSTR", "COIN"], ac.pd.Timestamp("2024-01-11")),
                          n={"BTC-USD": T(zh, "比特币", "Bitcoin"), "IBIT": "IBIT", "GBTC": "GBTC", "MSTR": "MSTR", "COIN": "COIN"}, log=True))
    return page(lang, path, title, lede, meta, body, data, (T(zh, "比特币", "Bitcoin"), "/btc/"))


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
    G, B = ac.gold(d), ac.btc(d)
    TG = TB = None
    try:
        mk = dict(dxy=d["px"]["DX-Y.NYB"], ry=d["tips"], y2=d["y2"])
        if "GC=F" in d.get("ohlc", {}):
            TG = ta.analyse(d["ohlc"]["GC=F"], d["ohlc"]["GC=F"]["Close"], mk, None, ta.ASSET_CFG["gold"])
        if "BTC-USD" in d.get("ohlc", {}):
            TB = ta.analyse(d["ohlc"]["BTC-USD"], d["ohlc"]["BTC-USD"]["Close"], mk, None, ta.ASSET_CFG["btc"])
    except Exception as e:  # noqa: BLE001
        print("technical section skipped:", e)
    for e in B["dds"] + G["dds"]:
        pass
    out = []
    for lang in ("en", "zh"):
        out += [gold_page(lang, G, d, TG), gold_etf_page(lang, d, G), btc_page(lang, B, TB), btc_etf_page(lang, d, B)]
    for k, X in (("gold", G), ("btc", B)):
        X2 = {kk: vv for kk, vv in X.items() if kk not in ("series",)}
        if "cycles" in X2:
            X2["cycles"] = [{a: b for a, b in c.items() if a != "pts"} for c in X2["cycles"]]
        with open(os.path.join(ROOT, k, "data.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(fetched_utc=d["fetched"], **_clean(X2)), fh, ensure_ascii=False, separators=(",", ":"))
    print("wrote", *out)


if __name__ == "__main__":
    main()
