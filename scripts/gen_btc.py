# -*- coding: utf-8 -*-
"""The Bitcoin section in the site's new design: /btc/, /btc/signals.html, /btc/etf.html and /btc/exchanges.html (+ /zh/).

    python scripts/gen_btc.py           the exchange pages only (offline, from data/exchanges*.json)
    python scripts/gen_assets.py        the dashboard, signals and ETF pages, with fresh prices, through build(), signals() and etf()

Everything is fetched: prices by assets_data.py, sentiment, network, stablecoins and company holdings by
btc_extra.py, exchange volumes by exchanges_data.py. tabs() is the section menu, also used by /crypto/ and /defi/.
"""
import datetime as dt
import html
import hashlib
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["gen_btc"]
import generate_site as g  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
esc = html.escape
DOMAIN = "https://zxcapitalgroup.com"
CAP = 21_000_000
CSS = ("btabs.css", "shr.css")


def tab_list(zh, sec="btc"):
    T = lambda a, b: a if zh else b  # noqa: E731
    if sec == "gold":
        return [("/gold/", T("金价看板", "Dashboard")), ("/gold/central-banks.html", T("央行买金", "Central banks")), ("/gold/history.html", T("历史与通胀", "History")), ("/gold/positions.html", T("期货持仓", "Positions")),
                ("/gold/miners.html", T("金矿股", "Miners")), ("/gold/etf.html", T("黄金 ETF", "ETFs")), ("/gold/signals.html", T("技术信号", "Signals")), ("/gold/convert.html", T("金价换算", "Calculator"))]
    return [("/btc/", T("比特币看板", "Dashboard")), ("/btc/signals.html", T("技术信号", "Signals")), ("/btc/etf.html", T("比特币 ETF", "ETFs")),
            ("/btc/exchanges.html", T("交易所", "Exchanges")), ("/btc/arbitrage.html", T("套利", "Arbitrage")), ("/crypto/", T("加密行情", "Crypto prices")), ("/defi/", T("DeFi 收益", "DeFi yields"))]


def tabs(cur, zh, crumb=True):
    p = "/zh" if zh else ""
    sec = cur.split("/")[1] if cur.startswith("/gold/") else "btc"
    top, name = f"/{sec}/", ("黄金" if zh else "Gold") if sec == "gold" else ("比特币" if zh else "Bitcoin")
    L = tab_list(zh, sec)
    here = dict(L)[cur]
    bc = f'<a href="{p}/">{"首页" if zh else "Home"}</a><span>/</span>' + (f'<a href="{p}{top}">{name}</a><span>/</span>{here}' if cur != top else name)
    return ('<div class="bar1"><div class="cr">' + (bc if crumb else "") + f'</div><nav class="btb" aria-label="{name + "板块" if zh else name + " section"}">'
            + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{n}</a>' for u, n in L) + "</nav></div>"
            + ("<script>(function(n){var a=n.querySelector('[aria-current]');n.scrollLeft=a.offsetLeft-n.offsetLeft-(n.clientWidth-a.offsetWidth)/2})(document.querySelector('.btb'))</script>"))


def subtabs(cur, zh):
    """The three pages of the arbitrage part."""
    p = "/zh" if zh else ""
    L = [("/btc/arbitrage.html", "资金费率套利" if zh else "Funding rate"), ("/btc/arbitrage-cross.html", "跨交易所套利" if zh else "Across exchanges"), ("/btc/stablecoin.html", "稳定币收益" if zh else "Stablecoins")]
    return (f'<nav class="stb" aria-label="{"加密套利" if zh else "Crypto arbitrage"}">' + "".join(f'<a href="{p}{u}"{" aria-current=page" if u == cur else ""}>{n}</a>' for u, n in L) + "</nav>")


def read(name):
    with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
        return json.load(f)


def pct(v, d=1):
    if v is not None and abs(v) < .5 / 10 ** d:
        v = 0
    return "—" if v is None else f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):,.{d}f}%"


def cls(v):
    return "up" if (v or 0) > 0 else "dn" if (v or 0) < 0 else ""


def tone(v, full, zh):
    """The same colours as Z.tone in zx.js, so the page and its picture agree."""
    t = min(1, abs(v) / full)
    t = .18 + .82 * t if t else 0
    z = (214, 48, 68) if (v > 0) == zh else (10, 138, 92)
    return "rgb(%d,%d,%d)" % tuple(round(a + (b - a) * t) for a, b in zip((50, 53, 96), z))


def usd(v, zh, d=None):
    """Dollars."""
    if zh:
        y = v / 1e8
        return (f"{y / 1e4:.2f} 万亿" if y >= 1e4 else f"{y:,.0f} 亿" if y >= 100 else f"{y:,.1f} 亿" if y >= 1 else f"{v / 1e4:,.0f} 万") + "美元"
    return f"${v / 1e12:.2f}T" if v >= 1e12 else f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:,.0f}M"


def day(s, zh):
    d = dt.date.fromisoformat(s)
    return f"{d.year} 年 {d.month} 月 {d.day} 日" if zh else f"{d:%b} {d.day}, {d.year}"


def faq(title, qas):
    return (f'<section class="qa"><h2>{title}</h2><div>' + "".join(f'<details{"" if i else " open"}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for i, (q, a) in enumerate(qas)) + "</div></section>")


def seg(i, opts, on=0):
    return f'<div class="sg" id="{i}">' + "".join(f'<button type="button" data-v="{v}"{" class=on" if n == on else ""}>{t}</button>' for n, (v, t) in enumerate(opts)) + "</div>"


def write(lang, path, title, desc, name, body, data, qas, asof, js=(), css=(), mid=()):
    """The shell shared by the bitcoin and gold sections (the path says which). mid: pages between the section and this one."""
    zh = lang == "zh"
    p = "/zh" if zh else ""
    q = path[len(p):]
    gold = q.startswith("/gold/")
    top = "/gold/" if gold else "/btc/"
    trail = [("首页" if zh else "Home", p + "/"), (("黄金" if zh else "Gold") if gold else ("比特币" if zh else "Bitcoin"), p + top), *mid] + ([(name, path)] if q != top else [])
    ld = seo.ld({"@type": "Dataset", "name": title.split(" | ")[0], "description": desc, "url": DOMAIN + path, "isAccessibleForFree": True,
                 "creator": {"@type": "Organization", "name": "ZX Capital"}}, trail, qas, asof)
    menu = "/btc/arbitrage.html" if "arbitrage" in q or "stablecoin" in q else "/gold/" if gold and q not in ("/gold/etf.html", "/gold/signals.html") else q
    if gold:
        data = dict(data, au=1)
    zx_ui.page(lang, title, desc[:155], path, f'<main class="bt{" au" if gold else ""}">{body}</main>', "btc", data, menu, ld, extra_js=js, css=(*CSS, *css))
    return path


# ---------------------------------------------------------------- the dashboard
BANDS = [(0, 25, "极度恐惧", "Extreme fear"), (25, 45, "恐惧", "Fear"), (45, 56, "中性", "Neutral"), (56, 75, "贪婪", "Greed"), (75, 101, "极度贪婪", "Extreme greed")]
HEAT = ["#4fa8cc", "#6f8ecf", "#8f74d2", "#c28ca9", "#f2a550"]


def after_mood(b, F):
    """What bitcoin did in the year after each reading of the index: [(days, share up, median, 90-day median)] per band."""
    first = dt.date.fromisoformat(F["first"])
    px = {d.date(): float(v) for d, v in b.items()}
    out = []
    for lo, hi, *_n in BANDS:
        y, q, n = [], [], 0
        for i, v in enumerate(F["v"]):
            if v is None or not lo <= v < hi:
                continue
            d = first + dt.timedelta(days=i)
            n += 1
            if d in px:
                a, c = px.get(d + dt.timedelta(days=365)), px.get(d + dt.timedelta(days=90))
                if a:
                    y.append((a / px[d] - 1) * 100)
                if c:
                    q.append((c / px[d] - 1) * 100)
        out.append(dict(n=n, up=sum(x > 0 for x in y) / len(y) * 100 if y else None, med=statistics.median(y) if y else None, q=statistics.median(q) if q else None))
    return out


def months(b):
    """[year, twelve monthly changes, the year's change]; the running month and year count to the last close."""
    m = b.groupby([b.index.year, b.index.month]).last()
    ks = list(m.index)
    ch = {k: (m[k] / m[ks[i - 1]] - 1) * 100 for i, k in enumerate(ks) if i}
    ye = b.groupby(b.index.year).last()
    return [[y, [round(ch[(y, i)], 1) if (y, i) in ch else None for i in range(1, 13)], round((ye[y] / ye[y - 1] - 1) * 100, 1) if y - 1 in ye.index else None] for y in sorted(ye.index, reverse=True)]


SPANS = ((30, "1 个月", "1 month"), (90, "3 个月", "3 months"), (365, "1 年", "1 year"), (730, "2 年", "2 years"), (1095, "3 年", "3 years"), (1460, "4 年", "4 years"))


def holding(b, spans=SPANS):
    """b: one price for every calendar day."""
    out = []
    v = b.values
    for n, z, e in spans:
        r = [(v[i + n] / v[i] - 1) * 100 for i in range(len(v) - n)]
        out.append(dict(z=z, e=e, up=sum(x > 0 for x in r) / len(r) * 100, med=statistics.median(r), lo=min(r), hi=max(r)))
    return out


def monthly_buy(series, years):
    """100 a month on the first close of each month; final value over money put in."""
    last = series.index[-1]
    firsts = series.groupby([series.index.year, series.index.month]).head(1)
    p = firsts[firsts.index > last.replace(day=1) - __import__("pandas").DateOffset(months=years * 12 - 1) - __import__("pandas").Timedelta(days=1)]
    return float((series.iloc[-1] / p).sum()) / len(p), len(p)


def build(lang, B, d, hero, X=None):
    """hero: gen_assets.hero's result, a function of (breadcrumb, source line), with its data."""
    import assets_calc as ac
    X = X or read("btc_extra.json")
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path = f"{p}/btc/"
    b, gold, spx = ac.s_(d, "BTC-USD"), ac.s_(d, "GC=F"), ac.s_(d, "^SP500TR")
    c3 = B["cycles"][-1]
    F, N = X["fng"], X["net"]
    now = F["v"][-1]
    band = next(i for i, x in enumerate(BANDS) if x[0] <= now < x[1])
    H = hero[0]
    H += (f'<p class="vd">{T("比特币今年", "Bitcoin is ")}<b class="{cls(B["per"]["btc"]["ytd"])}">{pct(B["per"]["btc"]["ytd"])}</b>{T("，比 ", " this year and ")}'
          + T(f'{day(B["ath_d"], 1)}的历史高点 <b>${B["ath"]:,.0f}</b> 低 <b>{abs(B["from_ath"]):.1f}%</b>。现价是 200 日均线的 <b>{B["mayer"]:.2f}</b> 倍，{"低于" if B["price"] < B["sma200w"] else "高于"} 200 周均线 <b>${B["sma200w"]:,.0f}</b>。',
              f'<b>{abs(B["from_ath"]):.1f}%</b> below the record of <b>${B["ath"]:,.0f}</b> set on {day(B["ath_d"], 0)}. It trades at <b>{B["mayer"]:.2f}×</b> its 200-day average and {"below" if B["price"] < B["sma200w"] else "above"} the 200-week average of <b>${B["sma200w"]:,.0f}</b>.')
          + T(f'近 30 天的年化波动率是 <b>{B["vol30"]:.0f}%</b>，黄金是 {B["gvol"]:.0f}%，标普500 是 {B["svol"]:.0f}%。', f' Its 30-day volatility is <b>{B["vol30"]:.0f}%</b> a year, against {B["gvol"]:.0f}% for gold and {B["svol"]:.0f}% for the S&P 500.') + "</p>")

    # ---- mood
    M = after_mood(b, F)
    me = M[band]
    mood = T(BANDS[band][2], BANDS[band][3].lower())
    run = next((i for i, v in enumerate(reversed(F["v"])) if v is None or not BANDS[band][0] <= v < BANDS[band][1]), len(F["v"]))
    say = T(f"0 是极度恐惧，100 是极度贪婪。现在 {now}，已经连续 {run} 天处在“{mood}”。", f"Zero is extreme fear, 100 extreme greed. It reads {now} and has been in {mood} for {run} days.")
    mx = max(m["n"] for m in M)
    rows = "".join(f'<div{" class=on" if i == band else ""}><span>{T(z, e)}{f"<em>{T('现在', 'now')}</em>" if i == band else ""}</span><i class="b" style="width:{m["n"] / mx * 100:.1f}%;--c:{HEAT[i]}"></i><span class="n">{m["n"]:,}</span>'
                   f'<b class="{cls(m["med"])}">{pct(m["med"], 0)}</b><b>{"—" if m["up"] is None else f"{m['up']:.0f}%"}</b></div>' for i, ((_a, _b, z, e), m) in enumerate(zip(BANDS, M)))
    H += (f'<section><h2 data-s="fng">{T("市场情绪：", "The mood: ")}{mood}</h2><p class="sub" id="fsay">{say}</p>'
          f'<div class="tm"><div class="gz"><svg id="gz" viewBox="0 0 300 160" role="img" aria-label="{T("恐惧贪婪指数", "Fear and Greed index")} {now}"></svg></div>'
          f'<div><div class="cts">{seg("fr", [(1, T("近 1 年", "1 year")), (3, T("近 3 年", "3 years")), (9, T("2018 年以来", "Since 2018"))])}</div><svg class="ch" id="fng" role="img" aria-label="{T("恐惧贪婪指数走势", "Fear and Greed index over time")}"></svg></div></div>'
          f'<div class="bk"><div class="h"><span>{T("当天的情绪", "Mood that day")}</span><span></span><span>{T("出现天数", "Days")}</span><span>{T("一年后中位涨跌", "Median, 1 year on")}</span><span>{T("一年后上涨", "Up 1 year on")}</span></div>{rows}</div>'
          f'<p class="nt">{T("统计 2018 年 2 月以来每一天，再看一年后的价格。相邻日子的结果高度重叠，样本其实只覆盖两轮多的行情，不能当成概率。", "Every day since February 2018, against the price a year later. Neighbouring days overlap heavily and the record covers little more than two cycles, so these are not odds.")}</p></section>')

    # ---- months
    mon = months(b)
    ms = [[r[1][i] for r in mon if r[1][i] is not None] for i in range(12)]
    med, win = [statistics.median(x) for x in ms], [sum(v > 0 for v in x) / len(x) * 100 for x in ms]
    best, worst = max(range(12), key=lambda i: med[i]), min(range(12), key=lambda i: med[i])
    MN = [f"{i + 1} 月" if zh else dt.date(2020, i + 1, 1).strftime("%b") for i in range(12)]
    td = lambda v, f=30, c="": f'<td class="e{c}"></td>' if v is None else f'<td class="{c.strip()}" style="background:{tone(v, f, zh)}">{pct(v, 0).rstrip("%") if not c else pct(v, 0)}</td>'  # noqa: E731
    H += (f'<section class="light"><h2 data-s="mon">{T(f"每个月涨跌多少：{MN[best]}最好，{MN[worst]}最差", f"Month by month: {MN[best]} has been best, {MN[worst]} worst")}</h2>'
          f'<p class="sub" id="msay">{T(f"按中位数，{MN[best]}涨 {med[best]:.0f}%，{MN[worst]}{"跌" if med[worst] < 0 else "涨"} {abs(med[worst]):.0f}%。格子里的单位是 %，本月和今年算到最新一天。", f"The median {MN[best]} is {pct(med[best], 0)} and the median {MN[worst]} {pct(med[worst], 0)}. Cells are in percent; the running month and year count to the latest close.")}</p>'
          f'<div class="hw"><table class="hm n"><thead><tr><th></th>{"".join(f"<th>{m}</th>" for m in MN)}<th class="y">{T("全年", "Year")}</th></tr></thead><tbody>'
          + "".join(f'<tr><th>{y}</th>{"".join(td(v) for v in r)}{td(t, 100, " y")}</tr>' for y, r, t in mon)
          + f'<tr class="f"><th>{T("中位数", "Median")}</th>{"".join(f"<td>{pct(v, 0)}</td>" for v in med)}<td></td></tr><tr class="f"><th>{T("上涨占比", "Up")}</th>{"".join(f"<td>{v:.0f}%</td>" for v in win)}<td></td></tr></tbody></table></div></section>')

    # ---- halvings
    col = ["var(--sky)", "var(--violet)", "var(--amber)"]
    cards = "".join(f'<div style="--c:{col[i]}"><dt><span><i></i>{day(c["h"], zh)}</span><b>{c["top_x"]:.1f}×</b></dt><dd>'
                    + T(f'当天 ${c["base"]:,.0f}，第 {c["top_days"]} 天见顶 ${c["top"]:,.0f}' + (f'，随后最多跌 {abs(c["low_after"]):.0f}%。' if c["low_after"] < -30 else "。"),
                        f'${c["base"]:,.0f} that day, peaked at ${c["top"]:,.0f} on day {c["top_days"]}' + (f', then fell as much as {abs(c["low_after"]):.0f}%.' if c["low_after"] < -30 else ".")) + "</dd></div>" for i, c in enumerate(B["cycles"]))
    H += (f'<section><h2 data-s="cyc">{T("四年减半周期：顶点一轮比一轮低", "Halving cycles: each peak lower than the last")}</h2>'
          f'<p class="sub">{T(f"大约每四年，新挖出的比特币减少一半。把每次减半当天的价格记为 1 倍，看之后四年。这一轮到第 {c3["now_days"]} 天，价格是减半当天的 {c3["now_x"]:.2f} 倍。", f"About every four years the reward for new blocks halves. Each line starts at 1× on halving day. This cycle is on day {c3["now_days"]}, at {c3["now_x"]:.2f}× the halving-day price.")}</p>'
          f'<div class="cy"><svg class="ch" id="cyc" role="img" aria-label="{T("三次减半后的价格倍数", "Price multiples after three halvings")}"></svg><dl>{cards}</dl></div></section>')

    # ---- holding and monthly buying
    HO = holding(b)
    hs = "".join(f'<div><span>{T("拿 " + h["z"], h["e"])}</span><i><u style="width:{h["up"]:.1f}%"></u></i><b>{h["up"]:.0f}%</b><small>{T("中位数", "Median")} {pct(h["med"], 0)}{T("，最差", ", worst")} {pct(h["lo"], 0)}{T("，最好", ", best")} {pct(h["hi"], 0)}</small></div>' for h in HO)
    dca = []
    for y in (1, 2, 3, 5, 8, 10):
        dca.append((y, [monthly_buy(s, y) for s in (b, gold, spx)]))
    h4, y1 = HO[-1], HO[2]
    hsay = T(f"2014 年 9 月以来的任何一天买入，拿一年有 {y1['up']:.0f}% 的机会不亏，拿四年是 {h4['up']:.0f}%。", f"Bought on any day since September 2014, {y1['up']:.0f}% were in profit after a year and {h4['up']:.0f}% after four.")
    d5 = next(x for x in dca if x[0] == 5)
    dsay = T(f"每月第一天买 100 美元。五年下来投入 {d5[1][0][1] * 100:,} 美元，比特币变成 {d5[1][0][0] * d5[1][0][1] * 100:,.0f}，黄金 {d5[1][1][0] * d5[1][1][1] * 100:,.0f}，标普500 {d5[1][2][0] * d5[1][2][1] * 100:,.0f}。",
             f"$100 on the first day of every month. Five years put in ${d5[1][0][1] * 100:,}: now ${d5[1][0][0] * d5[1][0][1] * 100:,.0f} in bitcoin, ${d5[1][1][0] * d5[1][1][1] * 100:,.0f} in gold, ${d5[1][2][0] * d5[1][2][1] * 100:,.0f} in the S&P 500.")
    ct = lambda q: f'<td><b class="{"up" if q[0] > 1 else "dn"}">{q[0]:.2f}×</b><small>${q[0] * q[1] * 100:,.0f}</small></td>'  # noqa: E731
    dt_rows = "".join(f'<tr><td>{T(f"投 {y} 年", f"{y} year" + ("s" if y > 1 else ""))}<small>{T("投入 ", "put in ")}${q[0][1] * 100:,}</small></td>{"".join(ct(x) for x in q)}</tr>' for y, q in dca)
    H += (f'<section class="light"><div class="tw2"><div><h2 data-s="hold">{T("拿多久才不亏", "How long to hold")}</h2><p class="sub" id="hsay">{hsay}</p><div class="hl">{hs}</div></div>'
          f'<div><h2 data-s="dca">{T("每月定投的结果", "Buying every month")}</h2><p class="sub" id="dsay">{dsay}</p><table class="dc"><thead><tr><th></th><th>{T("比特币", "Bitcoin")}</th><th>{T("黄金", "Gold")}</th><th>{T("标普500", "S&P 500")}</th></tr></thead><tbody>{dt_rows}</tbody></table></div></div>'
          f'<p class="nt">{T("长条是到期时赚钱的买入日占比。标普500 含分红，都没有扣手续费和税。过去赚钱不代表以后也会。", "Bars show the share of purchase days in profit at the end. The S&P 500 includes dividends; no fees or taxes. Past results do not carry over.")}</p></section>')

    # ---- falls
    deep = sorted(B["dds"], key=lambda e: e["depth"])
    big = "".join(f'<div><b class="dn">{pct(e["depth"], 0)}</b><p>{T(f"{e["peak"]:%Y-%m} 的 ${e["peakv"]:,.0f} 跌到 {e["trough"]:%Y-%m} 的 ${e["troughv"]:,.0f}，", f"${e["peakv"]:,.0f} in {e["peak"]:%b %Y} to ${e["troughv"]:,.0f} in {e["trough"]:%b %Y}, ")}'
                  + (T(f"{(e['rec'] - e['peak']).days / 365:.1f} 年后收复。", f"recovered after {(e['rec'] - e['peak']).days / 365:.1f} years.") if e["rec"] is not None else T("还没有收复。", "not yet recovered.")) + "</p></div>" for e in deep)
    H += (f'<section><h2 data-s="dd">{T(f"跌掉一半是常事，最狠的一次跌了 {abs(deep[0]["depth"]):.0f}%", f"Losing half is routine; the worst fall was {abs(deep[0]["depth"]):.0f}%")}</h2>'
          f'<p class="sub">{T(f"从前一个高点算起跌了多少。2014 年以来，跌幅超过 40% 的有 {len(deep)} 次。", f"How far below the last high. There have been {len(deep)} falls of more than 40% since 2014.")}</p>'
          f'<svg class="ch" id="ddc" style="margin-top:22px" role="img" aria-label="{T("距历史高点的跌幅", "Distance below the previous high")}"></svg><div class="fl">{big}</div></section>')

    # ---- against gold and stocks
    ys = sorted(B["cal"]["btc"], reverse=True)[:10]
    wins = sum(B["cal"]["btc"][y] > max(B["cal"]["gold"].get(y, -999), B["cal"]["spx"].get(y, -999)) for y in ys)
    lose = sum(B["cal"]["btc"][y] < min(B["cal"]["gold"].get(y, 999), B["cal"]["spx"].get(y, 999)) for y in ys)
    vsn = [T("比特币", "Bitcoin"), T("黄金", "Gold"), T("标普500", "S&P 500")]
    vsy = [[y, [round(B["cal"][k][y], 1) if y in B["cal"][k] else None for k in ("btc", "gold", "spx")]] for y in ys]
    pk = [("1m", T("近 1 月", "1M")), ("3m", T("近 3 月", "3M")), ("1y", T("近 1 年", "1Y")), ("3y", T("3 年年化", "3Y a year")), ("5y", T("5 年年化", "5Y a year")), ("10y", T("10 年年化", "10Y a year"))]
    H += (f'<section class="light"><h2 data-s="vs">{T(f"和黄金、美股比：十年里 {wins} 年最强，{lose} 年垫底", f"Against gold and stocks: best in {wins} of ten years, worst in {lose}")}</h2>'
          f'<p class="sub">{T(f"近一年的日涨跌，比特币和标普500 的相关性是 {B["corr_spx"]:.2f}，和黄金是 {B["corr_gold"]:.2f}。1 是完全同步，0 是没有关系。", f"Over the past year the correlation of daily moves is {B["corr_spx"]:.2f} with the S&P 500 and {B["corr_gold"]:.2f} with gold; 1 is in step, 0 unrelated.")}</p>'
          f'<div class="hw"><table class="hm n"><thead><tr><th style="width:96px"></th>{"".join(f"<th>{y}{T(" 至今", " YTD") if i == 0 else ""}</th>" for i, y in enumerate(ys))}</tr></thead><tbody>'
          + "".join(f'<tr><th style="width:96px">{n}</th>' + "".join('<td class="e"></td>' if r[1][i] is None else f'<td style="height:46px;background:{tone(r[1][i], 60, zh)}">{pct(r[1][i], 0)}</td>' for r in vsy) + "</tr>" for i, n in enumerate(vsn))
          + f'</tbody></table></div><div class="hw"><table class="hm n" style="min-width:560px"><thead><tr><th style="width:96px"></th>{"".join(f"<th>{n}</th>" for _k, n in pk)}</tr></thead><tbody>'
          + "".join(f'<tr class="f"><th style="width:96px;font-size:14px;font-weight:700;color:var(--ltx)">{n}</th>{"".join(f"<td class={cls(B["per"][k].get(q)) or "z"}>{pct(B["per"][k].get(q))}</td>" for q, _n in pk)}</tr>' for n, k in zip(vsn, ("btc", "gold", "spx")))
          + "</tbody></table></div></section>")

    # ---- network
    ht = N["height"]
    era = ht // 210000
    left = 210000 * (era + 1) - ht
    when = dt.datetime.now(dt.timezone.utc).date() + dt.timedelta(minutes=left * 10)
    mined = sum(210000 * 50 / 2 ** i for i in range(era)) + (ht % 210000 + 1) * 50 / 2 ** era
    rew = 50 / 2 ** era
    hh = N["hash"]
    ago = hh[-53][1] if len(hh) > 53 else None
    sh = mined / CAP * 100
    nm = (lambda v: f"{v / 1e4:,.1f} 万") if zh else (lambda v: f"{v / 1e6:.2f}M")
    H += (f'<section><h2 data-s="net">{T(f"网络和挖矿：算力 {hh[-1][1]:,} EH/s", f"Network and mining: {hh[-1][1]:,} EH/s")}</h2>'
          f'<p class="sub">{T(f"算力是全世界矿机每秒的计算次数，越高越难攻击。" + (f"比一年前{"高" if hh[-1][1] >= ago else "低"} {abs(hh[-1][1] / ago - 1) * 100:.0f}%。" if ago else ""), "Hash rate is how many guesses the world\'s miners make a second; the more, the harder the network is to attack." + (f" It is {abs(hh[-1][1] / ago - 1) * 100:.0f}% {"higher" if hh[-1][1] >= ago else "lower"} than a year ago." if ago else ""))}</p>'
          f'<div class="mine"><i style="width:{sh:.2f}%"></i><b>{T(f"已挖出 {nm(mined)}枚，{sh:.1f}%", f"{nm(mined)} mined, {sh:.1f}%")}</b><em>{T("总量 2,100 万", "of 21M")}</em></div>'
          f'<div class="nw"><div><small>{T("下次减半", "Next halving")}</small><b>{T(f"{when.year} 年 {when.month} 月", f"{when:%b %Y}")}</b><p>{T(f"还差 {left:,} 个区块，奖励从 {rew:g} 枚降到 {rew / 2:g} 枚", f"{left:,} blocks to go; the reward drops from {rew:g} to {rew / 2:g}")}</p></div>'
          f'<div><small>{T("每天新增", "New coins a day")}</small><b>{rew * 144:,.0f}</b><p>{T(f"按现价约 {usd(rew * 144 * B["price"], 1)}", f"about {usd(rew * 144 * B["price"], 0)} at this price")}</p></div>'
          f'<div><small>{T("下次难度调整", "Next difficulty change")}</small><b class="{cls(N["next"])}">{pct(N["next"])}</b><p>{T(f"约在 {day(N["next_on"], 1)}，上次 {pct(N["prev"])}", f"around {day(N["next_on"], 0)}; the last was {pct(N["prev"])}")}</p></div>'
          f'<div><small>{T("转账手续费", "Fee to send")}</small><b>{N["fee"]} sat/vB</b><p>{T(f"普通转账约 {N["fee"] * 140 * B["price"] / 1e8:.2f} 美元", f"about ${N["fee"] * 140 * B["price"] / 1e8:.2f} for an ordinary transfer")}</p></div></div>'
          f'<svg class="ch" id="hsh" style="margin-top:30px;height:260px" role="img" aria-label="{T("全网算力", "Hash rate")}"></svg></section>')

    fear = M[0]
    qas = [(T("比特币历史最高价是多少？", "What is bitcoin's all-time high?"), T(f"按日收盘是 ${B['ath']:,.0f}，出现在 {day(B['ath_d'], 1)}。现在比它低 {abs(B['from_ath']):.1f}%。", f"${B['ath']:,.0f} on a daily close, on {day(B['ath_d'], 0)}. The price is now {abs(B['from_ath']):.1f}% below it.")),
           (T("下一次减半是什么时候？", "When is the next halving?"), T(f"预计在 {when.year} 年 {when.month} 月前后，按每 10 分钟一个区块推算，还差 {left:,} 个区块。届时每个区块的奖励从 {rew:g} 枚降到 {rew / 2:g} 枚。", f"Around {when:%B %Y}, at ten minutes a block with {left:,} blocks to go. The reward per block then falls from {rew:g} to {rew / 2:g}.")),
           (T("恐惧贪婪指数怎么看？", "How should the Fear and Greed index be read?"), T(f"它把波动、成交、社交媒体热度等合成 0 到 100 的分数。2018 年以来，极度恐惧的日子过一年后中位涨跌是 {pct(fear['med'], 0)}。恐惧可以持续好几个月，它不是买入信号。", f"It blends volatility, volume, social media and more into a score from 0 to 100. Since 2018 the median change a year after days of extreme fear is {pct(fear['med'], 0)}. Fear can last for months; it is not a signal to buy.")),
           (T("200 周均线有什么用？", "What is the 200-week average for?"), T(f"它是过去约四年的平均价格，现在是 ${B['sma200w']:,.0f}。过去几轮熊市的低点大多在它附近，但 2022 年和现在都出现过跌破的情况。" if B["price"] < B["sma200w"] else f"它是过去约四年的平均价格，现在是 ${B['sma200w']:,.0f}。过去几轮熊市的低点大多在它附近，2022 年曾跌破。",
                                                                                                f"It is the average price of roughly the past four years, now ${B['sma200w']:,.0f}. Most bear-market lows came near it, though the price fell through it in 2022" + (" and is below it now." if B["price"] < B["sma200w"] else ".")))]
    H += faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"价格截至 {B["asof"]}（UTC 日收盘），来自雅虎财经；页首价格来自 Coinbase，实时刷新。情绪指数来自 alternative.me，网络数据来自 mempool.space。每天自动更新。仅供研究参考，不构成投资建议。", f"Prices to {B["asof"]} (UTC close) from Yahoo Finance; the headline price is live from Coinbase. Sentiment from alternative.me, network figures from mempool.space. Updated daily. For research only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/btc/signals.html">{T("看技术信号", "Technical signals")}</a><a class="go" href="{p}/btc/etf.html">{T("怎么用 ETF 买", "Buying through ETFs")}</a><a class="go" href="{p}/btc/exchanges.html">{T("交易所成交额排行", "Exchanges by volume")}</a></p></section>')
    s = B["series"]
    data = dict(fng=dict(first=F["first"], v=F["v"]), cyc=[dict(h=c["h"], pts=c["pts"]) for c in B["cycles"]], dd=s["dd"], hash=hh, mon=mon, vs=dict(n=vsn, y=vsy),
                hold=[[T(h["z"], h["e"]), round(h["up"], 1), pct(h["med"], 0)] for h in HO], dca=[[T(f"投 {y} 年", f"{y} year" + ("s" if y > 1 else "")), [round(x[0], 3) for x in q]] for y, q in dca], dcam=max(x[0] for _y, q in dca for x in q))
    title = T("比特币看板：价格、恐惧贪婪指数、减半周期、月度涨跌 | 珍兴资本", "Bitcoin dashboard: price, Fear & Greed, halving cycles, monthly returns | ZX Capital")
    desc = T(f"比特币今年 {pct(B['per']['btc']['ytd'])}，距历史高点 {pct(B['from_ath'])}，恐惧贪婪指数 {now}。每月涨跌热力图、四年减半周期、持有多久不亏、每月定投结果、全网算力和下次减半时间。",
             f"Bitcoin is {pct(B['per']['btc']['ytd'])} this year and {pct(B['from_ath'])} from its record; Fear and Greed reads {now}. Monthly returns, halving cycles, holding periods, monthly buying and hash rate.")
    H = f"<script>var HD={zx_ui.dumps(hero[1])}</script>" + H
    return write(lang, path, title, desc, T("比特币", "Bitcoin"), H, data, qas, B["asof"], js=("price-hero.js",))


# ---------------------------------------------------------------- funds
def etf(lang, d, B, rows, perf, X=None):
    X = X or read("btc_extra.json")
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path = f"{p}/btc/etf.html"
    us = sorted((r for r in rows if r["mkt"] == "us" and r["aum"]), key=lambda r: -r["aum"])
    tot = sum(r["aum"] for r in us)
    coins = tot / B["price"]
    turn = d["turn"][d["turn"].index >= "2024-01-11"]
    turn = turn[turn > 0]
    wk = turn.groupby(turn.index.to_period("W")).mean()
    H = tabs("/btc/etf.html", zh)
    H += (f'<header class="ph"><div><h1>{T("比特币 ETF", "Bitcoin ETFs")}</h1><p class="sub">{T(f"美国 {len(us)} 只现货基金一共约有 <b>{coins / 1e4:,.0f} 万枚</b>比特币，是全部 2,100 万枚的 <b>{coins / CAP * 100:.1f}%</b>。{us[0]["t"]} 一家占了 {us[0]["aum"] / tot * 100:.0f}%。", f"{len(us)} US spot funds hold roughly <b>{coins / 1e6:.2f} million</b> bitcoin, <b>{coins / CAP * 100:.1f}%</b> of all there will ever be. {us[0]["t"]} alone is {us[0]["aum"] / tot * 100:.0f}% of that.")}</p></div>'
          f'<div class="pf"><b class="n">{usd(tot, zh).replace("美元", "")}</b><small>{T("美元，美国现货基金合计", "in US spot funds")}</small></div></header>')
    H += f'<section style="padding-top:26px"><h2 data-s="funds">{T("钱在哪几只基金里", "Where the money sits")}</h2><div class="tm2" id="tmap" style="margin-top:16px"></div></section>'

    fees = sorted((r for r in us if r["fee"] is not None), key=lambda r: (r["fee"], -r["aum"]))
    fm = max(r["fee"] for r in fees)
    fr = "".join(f'<tr><td><b>{r["t"]}</b><small>{esc(r["zh"] if zh else r["en"])}</small></td><td style="text-align:left;width:34%"><span class="fb" style="width:{r["fee"] / fm * 70:.1f}%"></span>{r["fee"]:.2f}%</td><td><b>${r["fee"] * 100:,.0f}</b></td><td>{usd(r["aum"], zh)}</td>'
                 f'<td class="{cls(r["y1"])}">{pct(r["y1"])}</td><td>{"—" if r["diff"] is None else f"{r["diff"]:+.1f}".replace("-", "−")}</td></tr>' for r in fees)
    zero = [r["t"] for r in fees if r["fee"] == 0]
    H += (f'<section class="light"><h2 data-s="fee">{T(f"放一万美元，一年管理费从 ${fees[0]["fee"] * 100:.0f} 到 ${fm * 100:.0f}", f"On $10,000, a year costs from ${fees[0]["fee"] * 100:.0f} to ${fm * 100:.0f}")}</h2>'
          f'<p class="sub">{T("这些基金持有的东西一样，差别主要在费率和买卖差价。费率高一点，长期就落后一点。", "They all hold the same thing, so the difference is mostly the fee and the trading spread. A higher fee falls behind a little every year.")}</p>'
          f'<div class="hw"><table class="ft"><thead><tr><th>{T("基金", "Fund")}</th><th style="text-align:left">{T("年费率", "Yearly fee")}</th><th>{T("一万美元一年", "On $10,000")}</th><th>{T("规模", "Assets")}</th><th>{T("近 1 年", "1 year")}</th><th>{T("比比特币（百分点）", "vs bitcoin (points)")}</th></tr></thead><tbody>{fr}</tbody></table></div>'
          f'<p class="nt">{T("费率来自雅虎财经，费率减免期内显示的可能是减免后的数字" + (f"（{"、".join(zero)} 现在显示为 0）" if zero else "") + "，以基金公司公告为准。基金按美东收盘、比特币按 UTC 收盘，时点不同会带来小幅差异。", "Fees from Yahoo Finance; a fund in a waiver may show the reduced figure" + (f" ({", ".join(zero)} shows 0 now)" if zero else "") + ". Funds close in New York and bitcoin at UTC midnight, so small gaps are timing.")}</p></section>')

    pk = wk.idxmax()
    gap = [r["t"] for r in us if len(d["px"][r["t"]].dropna()) < 60 and r["aum"] > 5e8]
    H += (f'<section><h2 data-s="vol">{T(f"每天成交多少：最近一周日均 {usd(wk.iloc[-1], 1)}", f"Traded a day: {usd(wk.iloc[-1], 0)} in the latest week")}</h2>'
          f'<p class="sub">{T(f"美国现货基金合计，按周平均。最高是 {pk.start_time:%Y 年 %m 月}那周，每天 {usd(wk.max(), 1)}。".replace(" 0", " "), f"All US spot funds, weekly averages. The peak was the week of {pk.start_time:%b} {pk.start_time.day}, {pk.start_time.year}, at {usd(wk.max(), 0)} a day.")}</p>'
          f'<svg class="ch" id="vol" style="margin-top:20px" role="img" aria-label="{T("每日成交额", "Daily turnover")}"></svg>'
          + (f'<p class="nt">{T(f"{"、".join(gap)} 在雅虎财经的历史不完整，早些时候的合计没有算进去，会略低一点。", f"Yahoo Finance has lost the earlier history of {", ".join(gap)}, so older totals run slightly low.")}</p>' if gap else "") + "</section>")
    e = {k: [v for v in perf["v"][k] if v is not None][-1] for k in perf["s"]}
    H += (f'<section><h2 data-s="perf">{T("买基金，还是买概念股", "Funds or bitcoin stocks")}</h2>'
          f'<p class="sub" id="psay">{T(f"2024 年 1 月 11 日美国现货基金开始交易，那天投 100：比特币现在是 {e["BTC-USD"]:.0f}，GBTC {e["GBTC"]:.0f}，MSTR {e["MSTR"]:.0f}，COIN {e["COIN"]:.0f}。概念股的起伏比比特币大得多。", f"100 invested on 11 January 2024, when US spot funds began: bitcoin {e["BTC-USD"]:.0f}, GBTC {e["GBTC"]:.0f}, MSTR {e["MSTR"]:.0f}, COIN {e["COIN"]:.0f} now. The stocks swing far more than the coin.")}</p>'
          f'<div class="lg" id="plg" style="margin-top:14px"></div><svg class="ch" id="perf" style="height:380px;margin-top:10px" role="img" aria-label="{T("上市以来走势", "Growth since launch")}"></svg></section>')

    G = [("hk", T("港股现货基金", "Hong Kong spot funds"), T("2024 年 4 月上市，港元计价，支持用比特币直接申购赎回。", "Listed in April 2024, in Hong Kong dollars, with in-kind creation.")),
         ("fut", T("期货基金", "Futures fund"), T("持有芝商所比特币期货，到期要换月，长期会落后于现货。", "Holds CME futures and rolls them, which drags on returns.")),
         ("stock", T("比特币概念股", "Bitcoin stocks"), T("是股票，不是基金：Strategy 囤比特币，Coinbase 是交易所，MARA 挖矿。", "Shares, not funds: Strategy hoards bitcoin, Coinbase runs an exchange, MARA mines."))]
    tb = ""
    for k, n, c in G:
        tb += f'<tr class="g"><th colspan="7">{n}<small>{c}</small></th></tr>'
        for r in (r for r in rows if r["mkt"] == k):
            tb += (f'<tr><td><b>{r["t"]}</b><small>{esc(r["zh"] if zh else r["en"])}</small></td><td>{r["price"]:,.2f} {r["cur"]}</td>' + "".join(f'<td class="{cls(r[q])}">{pct(r[q])}</td>' for q in ("d1", "ytd", "y1"))
                   + f'<td>{"—" if r["fee"] is None else f"{r["fee"]:.2f}%"}</td><td>{usd(r["aum"], zh) if r["aum"] else "—"}</td></tr>')
    H += (f'<section style="padding-top:0"><h2>{T("其他买法", "Other ways in")}</h2><div class="hw" style="margin-top:0"><table class="ft"><thead><tr><th></th><th>{T("价格", "Price")}</th><th>{T("当日", "Day")}</th><th>{T("今年", "This year")}</th><th>{T("近 1 年", "1 year")}</th><th>{T("费率", "Fee")}</th><th>{T("规模", "Assets")}</th></tr></thead><tbody>{tb}</tbody></table></div></section>')

    W = X.get("firms")
    if W:
        top = W["top"]
        fi = "".join(f'<div><span class="n">{i + 1}</span><div>{esc(f[0])}<small>{esc(f[1].split(".")[0])}</small></div><b>{f[2]:,}</b><i><u style="width:{max(.6, f[2] / top[0][2] * 100):.1f}%"></u></i></div>' for i, f in enumerate(top))
        H += (f'<section><h2 data-s="firms">{T(f"上市公司手里有 {W["total"] / 1e4:,.0f} 万枚", f"Listed companies hold {W["total"] / 1e6:.2f} million")}</h2>'
              f'<p class="sub">{T(f"{W["n"]} 家上市公司合计，占总量 {W["total"] / CAP * 100:.1f}%，{esc(top[0][0])} 一家就有 {top[0][2] / W["total"] * 100:.0f}%。下面是前 {len(top)} 名，单位是枚。", f"{W["n"]} companies, {W["total"] / CAP * 100:.1f}% of the supply; {esc(top[0][0])} alone has {top[0][2] / W["total"] * 100:.0f}% of it. The top {len(top)}, in bitcoin.")}</p><div class="fm">{fi}</div></section>')
    gb = next(r for r in us if r["t"] == "GBTC")
    qas = [(T("现货基金和期货基金有什么区别？", "What separates spot funds from futures funds?"), T("现货基金直接持有比特币，价格紧跟币价。期货基金持有到期合约，每次换月都有成本，拿得越久落后越多。", "Spot funds hold bitcoin itself and track it closely. Futures funds hold contracts that expire, and rolling them costs money, so they lag more the longer you hold.")),
           (T("为什么 GBTC 的费率这么高？", "Why is GBTC so expensive?"), T(f"GBTC 是 2013 年成立的老信托，2024 年 1 月转成 ETF 时保留了 {gb['fee']:.2f}% 的费率。灰度后来另外推出了低费率的迷你信托，代码 BTC。", f"GBTC is a trust from 2013 that kept a {gb['fee']:.2f}% fee when it became an ETF in January 2024. Grayscale later launched a cheaper mini trust, ticker BTC.")),
           (T("基金持币数是怎么来的？", "How is the number of coins worked out?"), T("用基金规模除以比特币现价估算，和基金公司公布的持币数会有小差别。", "Fund assets divided by the bitcoin price, so it differs slightly from what issuers report."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"数据截至 {B["asof"]}，来自雅虎财经；公司持币来自 CoinGecko。每天自动更新。仅供研究参考，不构成投资建议。", f"To {B["asof"]}, from Yahoo Finance; company holdings from CoinGecko. Updated daily. For research only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/btc/">{T("比特币看板", "Bitcoin dashboard")}</a><a class="go" href="{p}/gold/etf.html">{T("黄金 ETF", "Gold ETFs")}</a></p></section>')
    data = dict(zh=zh, funds=[dict(n=r["t"], v=r["aum"], a=usd(r["aum"], zh), p=f'{r["aum"] / tot * 100:.1f}%', l=r["zh"] if zh else r["en"]) for r in us], aum=usd(tot, zh), aumn=T("美国现货基金合计", "in US spot funds"),
                fees=[[r["t"], r["fee"], f'{r["fee"]:.2f}%', r["zh"] if zh else r["en"]] for r in fees], feem=fm, perf=perf,
                vol=[[f"{k.start_time:%Y-%m-%d}" for k in wk.index], [round(v / 1e9, 3) for v in wk.values]], firms=[[f[0], f[2]] for f in W["top"]] if W else [["", 1]])
    title = T(f"比特币 ETF 对比：{len(us)} 只美国现货基金的规模、费率、成交额 | 珍兴资本", f"Bitcoin ETFs compared: assets, fees and volume of {len(us)} US spot funds | ZX Capital")
    desc = T(f"美国 {len(us)} 只现货比特币 ETF 合计 {usd(tot, 1)}，IBIT、FBTC、GBTC 的费率、规模和收益对比，港股比特币 ETF、每日成交额，以及持币最多的 20 家上市公司。", f"{len(us)} US spot bitcoin ETFs hold {usd(tot, 0)}. Fees, size and returns of IBIT, FBTC and GBTC, Hong Kong funds, daily volume, and the 20 listed companies with the most bitcoin.")
    return write(lang, path, title, desc, T("比特币 ETF", "Bitcoin ETFs"), H, data, qas, B["asof"])


# ---------------------------------------------------------------- exchanges
def logo(k):
    """version of an exchange's logo in assets/ex (kept by exchanges_data.py), or '' when there is none"""
    try:
        with open(os.path.join(ROOT, "assets", "ex", k + ".webp"), "rb") as f:
            return hashlib.md5(f.read()).hexdigest()[:6]
    except OSError:
        return ""


def mark(k):
    v = logo(k)
    return f'<img src="/assets/ex/{k}.webp?v={v}" data-k="{k}" alt="" width="24" height="24">' if v else "<s></s>"


def exchanges(lang, E=None, Q=None):
    E, Q = E or read("exchanges.json"), Q or read("exchanges_hist.json")
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    path, HL = f"{p}/btc/exchanges.html", "hyperliquid"

    def mean(k, q, n):
        a = [v for v in (Q["x"].get(k, {}).get(q) or [])[-n:] if v is not None]
        return round(sum(a) / len(a)) if len(a) >= n * .8 else None

    rows = []
    for r in E["rows"]:
        v = {"d": [round(r["p"], 1) if r.get("did") else None, round(r["s"], 1) if r.get("sid") else None]}
        for a, n in (("w", 7), ("m", 30), ("y", 365)):
            v[a] = [mean(r["k"], q, n) if r.get(i) else None for q, i in (("p", "did"), ("s", "sid"))]
        rows.append(dict(k=r["k"], n=r["n"], l=logo(r["k"]), x=int(r["dex"]), m=int(r["main"]), oi=round(r["oi"]), v=v))
    main_ = [r for r in rows if r["m"]]
    tot = lambda r: (r["v"]["d"][0] or 0) + (r["v"]["d"][1] or 0)  # noqa: E731
    L = sorted(main_, key=tot, reverse=True)
    P = sorted((r for r in main_ if r["v"]["d"][0]), key=lambda r: -r["v"]["d"][0])
    h = next(r for r in rows if r["k"] == HL)
    rank, prank, top = L.index(h) + 1, P.index(h) + 1, L[0]
    m = lambda v: usd(v * 1e6, zh)  # noqa: E731
    when = dt.datetime.strptime(E["updated"], "%Y-%m-%dT%H:%MZ")
    bj = when + dt.timedelta(hours=8)
    st = T(f"过去 24 小时，{top['n']} 以 {m(tot(top))}排第一。Hyperliquid 是 {m(tot(h))}，排第 {rank}，相当于 {top['n']} 的 {tot(h) / tot(top) * 100:.0f}%。",
           f"Past 24 hours. {top['n']} leads with {m(tot(top))}. Hyperliquid did {m(tot(h))}, no. {rank}, or {tot(h) / tot(top) * 100:.0f}% of {top['n']}.")
    H = tabs("/btc/exchanges.html", zh)
    H += (f'<header class="ph"><div><h1>{T("交易所成交额排行", "Exchanges by volume")}</h1><p class="sub" id="st">{st}</p></div><div class="pf"><b class="n" id="rk">{T(f"第 {rank} 名", f"No. {rank}")}</b><small id="rn">{T(f"Hyperliquid，{len(L)} 家里", f"Hyperliquid, of {len(L)}")}</small></div></header>')
    noj = "".join(f'<div{" class=me" if r is h else ""}><span class="k n">{i + 1}</span><span class="nm">{mark(r["k"])}{esc(r["n"])}</span><span class="br"><i style="width:{(r["v"]["d"][0] or 0) / tot(top) * 100:.2f}%"></i><u style="width:{(r["v"]["d"][1] or 0) / tot(top) * 100:.2f}%"></u></span><b class="t n">{m(tot(r)).replace("美元", "")}</b><span></span><span></span><span></span></div>' for i, r in enumerate(L[:20]))
    H += (f'<section class="xr"><div class="cts">{seg("kd", [("a", T("合计", "Total")), ("p", T("合约", "Perpetuals")), ("s", T("现货", "Spot"))])}{seg("pd", [("d", T("24 小时", "24h")), ("w", T("7 天", "7d")), ("m", T("30 天", "30d")), ("y", T("一年", "1y"))])}'
          f'{seg("sc", [("0", T("高可信度", "Trusted")), ("1", T("全部", "All"))])}<span class="r" id="sb"></span></div><h2 data-s="rank" data-at="sb" hidden>{T("交易所成交额排行", "Exchanges by volume")}</h2>'
          f'<div class="lg" id="xg" style="margin-bottom:8px"><span><i style="background:var(--violet)"></i>{T("合约", "Perpetuals")}</span><span><i style="background:var(--sky)"></i>{T("现货", "Spot")}</span></div>'
          f'<div class="xl" id="xl">{noj}</div><button class="more" id="mo" type="button" hidden></button>'
          f'<p class="nt">{T("默认只列两类：CoinGecko 可信度评分 9 分以上（满分 10）的，和有合约交易的链上交易所。点“全部”能看到其余交易所自己上报的数字，其中一些明显偏高。7 天、30 天、一年是日均值，历史不够长的不列。", "By default two kinds are listed: those CoinGecko scores 9 or 10 out of 10 for trust, and on-chain exchanges with perpetuals. “All” adds the figures other exchanges report about themselves, some of them clearly inflated. The longer periods are daily averages and leave out exchanges without enough history.")}</p></section>')

    vs = [r for r in P if r["k"] != HL and sum(v is not None for v in Q["x"].get(r["k"], {}).get("p", [])) > 200]
    vs.sort(key=lambda r: -(r["v"]["y"][0] or 0))
    ok = [r for r in vs if r["k"] == "binance"] + [r for r in vs if r["k"] != "binance"]
    a, z = Q["x"][HL]["p"], Q["x"]["binance"]["p"]
    ratio = lambda i, j: (lambda q: sum(x for x, _y in q) / sum(y for _x, y in q) * 100)([(x, y) for x, y in zip(a[i:j], z[i:j]) if x is not None and y])  # noqa: E731
    r0, r1 = ratio(0, 30), ratio(-30, None)
    H += (f'<section class="light"><h2 data-s="hist" data-at="hb">{T(f"Hyperliquid 合约：从币安的 {r0:.0f}% 到 {r1:.0f}%", f"Hyperliquid perpetuals: from {r0:.0f}% of Binance to {r1:.0f}%")}</h2>'
          f'<p class="sub">{T("比较一年前和最近 30 天的合约成交额。换一家交易所比较：", "A year ago against the past 30 days, perpetuals only. Compare with another exchange:")}</p>'
          f'<div class="cts" style="margin-top:16px"><select id="vs" aria-label="{T("和哪家比", "Compare with")}">{"".join(f"<option value={r["k"]}>{esc(r["n"])}</option>" for r in ok)}</select>{seg("hm", [("r", T("占比", "Share")), ("v", T("成交额", "Volume"))])}<span class="r" id="hb"></span></div>'
          f'<div class="lg" id="hlg"></div><svg class="ch" id="hv" style="height:340px;margin-top:8px" role="img" aria-label="{T("Hyperliquid 合约成交额对比", "Hyperliquid perpetuals volume compared")}"></svg><p class="sub" id="hs" style="margin-top:14px"></p></section>')

    turn = sorted(((r["n"], round(r["v"]["d"][0] / r["oi"], 2), int(r["k"] == HL), r["k"]) for r in sorted(rows, key=lambda r: -(r["v"]["d"][0] or 0))[:24] if r["oi"] and r["v"]["d"][0]), key=lambda x: x[1])
    cap = 12
    ht = next(t[1] for t in turn if t[2])
    hot = [t for t in turn if t[1] > 8]
    H += (f'<section><h2 data-s="turn">{T("成交额可以刷，看它是未平仓的几倍", "Volume can be faked: compare it with open interest")}</h2>'
          f'<p class="sub">{T(f"未平仓是还没了结的合约总额，要真押保证金，比成交额难造假。Hyperliquid 一天的成交是未平仓的 {ht:.1f} 倍。倍数特别高，可能是高频交易多，也可能是自己和自己成交，光看这个数分不出来。合约成交额前 {len(turn)} 名里，有 {len(hot)} 家超过 8 倍。", f"Open interest is the value of contracts still open. It ties up real margin, so it is harder to fake than volume. Hyperliquid trades {ht:.1f}× its open interest a day. A very high multiple can mean busy high-frequency traders or an exchange trading with itself; the figure alone cannot tell. Of the {len(turn)} largest by perpetuals volume, {len(hot)} are above 8×.")}</p>'
          '<div class="bk">' + "".join(f'<div class="lo{" on" if t[2] else ""}"><span>{mark(t[3])}{esc(t[0])}</span><i class="b" style="width:{min(1, t[1] / cap) * 100:.1f}%;--c:{"var(--amber)" if t[2] else "var(--violet)"}"></i><b>{">100" if t[1] > 100 else f"{t[1]:.1f}"}×</b></div>' for t in turn) + "</div></section>")
    dexs = [r for r in P if r["x"]]
    qas = [(T("Hyperliquid 是什么？", "What is Hyperliquid?"), T(f"一家链上永续合约交易所，订单和成交都记录在自己的区块链上，用户用钱包交易，资金不交给平台保管。过去 24 小时合约成交 {m(h['v']['d'][0])}，未平仓 {m(h['oi'])}，在表里的合约成交额排第 {prank}。它也有现货，规模小得多，只有 {m(h['v']['d'][1] or 0)}。",
                                                                f"An on-chain exchange for perpetual futures: orders and trades are recorded on its own blockchain, and users trade from a wallet without handing funds to the exchange. In the past 24 hours it did {m(h['v']['d'][0])} of perpetuals with {m(h['oi'])} of open interest, no. {prank} in this list. Its spot market is far smaller, at {m(h['v']['d'][1] or 0)}.")),
           (T("为什么把合约和现货分开看？", "Why separate perpetuals from spot?"), T("合约带杠杆，一万美元的保证金可以做出十几万美元的成交额，所以合约的数字天然比现货大得多。Hyperliquid 几乎只做合约，和别家比合约最公平。", "Perpetuals are leveraged: $10,000 of margin can make well over $100,000 of volume, so the figures are naturally much larger than spot. Hyperliquid is almost all perpetuals, so that is the fairest comparison.")),
           (T("为什么有的小交易所排在很前面？", "Why do some little-known exchanges rank so high?"), T("成交额由交易所自己上报，没有统一审计。有的平台用刷量做高排名。所以默认只看可信度高的，点“全部”再看其余的，并对照成交和未平仓的倍数。", "Volume is reported by the exchanges themselves and not audited. Some inflate it to climb the tables. That is why the default list keeps to the trusted ones; under “All”, check the multiple of open interest too.")),
           (T("还有哪些链上交易所？", "Which other on-chain exchanges are there?"), T("表里标着“链上”的还有 " + "、".join(f"{r['n']}（{m(r['v']['d'][0])}）" for r in dexs if r is not h) + "，括号里是 24 小时合约成交额。", "Also marked on-chain here: " + ", ".join(f"{r['n']} ({m(r['v']['d'][0])})" for r in dexs if r is not h) + ", with 24-hour perpetuals volume in brackets.") if len(dexs) > 1 else T("目前表里只有 Hyperliquid 一家。", "Hyperliquid is the only one in this list now.")),
           (T("Coinbase 为什么没有合约数字？", "Why does Coinbase show no perpetuals?"), T("CoinGecko 没有收录的部分这里就是空的，不代表没有这项业务。芝商所这类传统期货交易所也不在内。", "Whatever CoinGecko does not track is left empty here; it does not mean the business does not exist. Traditional futures venues such as CME are not included either."))]
    H += faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"数据来自 CoinGecko，更新于北京时间 {bj:%Y-%m-%d %H:%M}，每隔几小时自动更新。成交额由各交易所上报，按当时的比特币价格折成美元。这是数据比较，不是推荐，也不构成投资建议。", f"Data from CoinGecko, updated {when:%Y-%m-%d %H:%M} UTC and refreshed every few hours. Volumes are as reported, converted at the bitcoin price of the time. A comparison, not a recommendation or investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/us/after-hours/">{T("Hyperliquid 上的美股暗盘", "US stocks on Hyperliquid")}</a><a class="go" href="{p}/crypto/">{T("加密行情", "Crypto prices")}</a><a class="go" href="{p}/btc/">{T("比特币看板", "Bitcoin dashboard")}</a></p></section>')
    data = dict(rows=rows, first=(dt.date(1970, 1, 1) + dt.timedelta(days=Q["first"])).isoformat(), hist={r["k"]: Q["x"][r["k"]]["p"] for r in [h, *ok]}, turn=[list(t) for t in reversed(turn)], turnm=cap)
    title = T("加密货币交易所成交额排行：币安、OKX、Bybit、Hyperliquid 对比 | 珍兴资本", "Crypto exchanges by volume: Binance, OKX, Bybit and Hyperliquid compared | ZX Capital")
    desc = st + T("合约和现货成交额、未平仓合约、近一年走势，自动更新。", " Perpetuals and spot volume, open interest and a year of history, updated automatically.")
    return write(lang, path, title, desc, T("交易所", "Exchanges"), H, data, qas, E["updated"][:10])


# ---------------------------------------------------------------- technical signals
MARK = {"up": ("超跌反弹", "Oversold rebound"), "mup": ("美元与利率转顺风", "Dollar and rates turn supportive"),
        "mdn": ("美元与利率转逆风", "Dollar and rates turn adverse"), "m200": ("跌破 200 日均线", "Fell below the 200-day average"), "dtr": ("下降趋势里又转弱", "Weaker again in a downtrend")}


def signals(lang, df, r, au=False):
    """/btc/signals.html, and /gold/signals.html with au. df: whole days only (assets_data.whole_days); r: picks_ta.analyse(df)."""
    import picks_ta as ta
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    here = "/gold/signals.html" if au else "/btc/signals.html"
    path = ("/zh" if zh else "") + here
    nm, low = (T("黄金", "Gold"), "gold") if au else (T("比特币", "Bitcoin"), "bitcoin")
    # bitcoin trades every day and closes at midnight UTC; gold's marks are counted in sessions
    utc, un, un1 = ("", T("个交易日", "sessions"), "session") if au else (T("（UTC）", " (UTC)"), T("天", "days"), "day")
    s, v, M, rc, c, sc, cfg = r["sess"], r["vals"], r["macro"], r["rec"], r["sess"]["c"], r["score"], r["cfg"]
    N, n = len(r["chart"]["s"]), len(df)
    iso = lambda x: x.strftime("%Y-%m-%d")  # noqa: E731
    D_ = lambda x, y=False: day(iso(x), zh) if y else f"{x.month} 月 {x.day} 日" if zh else f"{x:%b} {x.day}"  # noqa: E731
    P = lambda x: f"${x:,.0f}"  # noqa: E731
    num = lambda x, d=1: f"{'+' if x >= .5 / 10 ** d else '−' if x <= -.5 / 10 ** d else ''}{abs(x):.{d}f}"  # noqa: E731
    asof = iso(s["d"])
    word = T(ta.grade(sc)[0].replace("技术面", ""), ta.grade(sc)[1])
    m = int(M["m"])
    mword = T("顺风" if m >= 2 else "逆风" if m <= -2 else "偏顺风" if m == 1 else "偏逆风" if m == -1 else "中性", "Supportive" if m >= 2 else "Adverse" if m <= -2 else "Leaning supportive" if m == 1 else "Leaning adverse" if m == -1 else "Neutral")

    # one paragraph that says where things stand
    hi = [k for k in (20, 50, 200) if c > v[f"ma{k}"]]
    lo = [k for k in (20, 50, 200) if k not in hi]
    J = lambda a: T("、".join(map(str, a)), " and ".join(f"{x}-" for x in a))  # noqa: E731
    pos = (T(f"价格高于 {J(hi)} 日均线，低于 {J(lo)} 日均线。", f"The price is above its {J(hi)}day average and below its {J(lo)}day.") if hi and lo else
           T("价格在 20、50、200 日均线", "The price is ") + (T("上方。", "above its 20-, 50- and 200-day averages.") if hi else T("下方。", "below its 20-, 50- and 200-day averages.")))
    pick = lambda x, a, b, z: a if x > 0 else b if x < 0 else z  # noqa: E731
    mac = [pick(M["usd"], T("美元走弱", "a weaker dollar"), T("美元走强", "a stronger dollar"), T("美元方向不明", "a mixed dollar")),
           pick(M["rr"], T("实际利率下降", "falling real yields"), T("实际利率上升", "rising real yields"), T("实际利率变化不大", "steady real yields")),
           pick(M["fed"], T("市场押降息", "rate cuts being priced in"), T("降息预期退潮", "rate cuts being priced out"), T("利率预期变化不大", "steady rate expectations"))]
    la = r["last_arrow"]
    say = T(f"{D_(s['d'])}{utc}收于 <b>{P(c)}</b>，比前一天 <b class={cls(s['chg'])}>{pct(s['chg'])}</b>。{pos}", f"Closed at <b>{P(c)}</b> on {D_(s['d'])}{utc}, <b class={cls(s['chg'])}>{pct(s['chg'])}</b> on the day. {pos}")
    say += T(f"外部环境：{'、'.join(mac)}。", f" Backdrop: {mac[0]}, {mac[1]} and {mac[2]}.")
    if la:
        say += T(f"最近一次标记是 {D_(la['d'])}的 {'▲' if la['up'] else '▽'}，到现在 <b class={cls(la['since'])}>{pct(la['since'])}</b>。", f" The latest mark is the {'▲' if la['up'] else '▽'} of {D_(la['d'])}: <b class={cls(la['since'])}>{pct(la['since'])}</b> since.")

    def gauge(name, w, x, full, d):
        col = cls(x if abs(x) >= 1 else 0)
        return (f'<div class="gg"><p><span>{name}</span><b class="{col}">{w}</b><em class="n">{num(x, d)}</em></p><div class="gt"><i style="left:{(x + full) / 2 / full * 100:.1f}%"></i></div>'
                f'<div class="fen"><span>−{full}</span><span>0</span><span>+{full}</span></div></div>')
    H = tabs(here, zh)
    H += (f'<header class="ph sgh"><div><h1>{T(nm + "技术信号", nm + " technical signals")}</h1><p class="sub">{say}</p></div>'
          f'<div class="ggs">{gauge(T("技术评分", "Technical score"), word, sc, 10, 1)}{gauge(T("美元与利率", "Dollar and rates"), mword, m, 3, 0)}</div></header>')
    ev = T((("高", "52 周新高"), ("低", "52 周新低"), ("金", "50 日线上穿 200 日线"), ("死", "50 日线下穿 200 日线")), (("H", "52-week high"), ("L", "52-week low"), ("G", "50-day crosses above the 200-day"), ("D", "50-day crosses below")))
    H += (f'<section class="sgs"><div class="cts"><h2 data-s="sig" data-at="sgb" hidden>{T(nm + "价格与信号", nm + " price and signals")}</h2>'
          f'<div class="lg"><span><i style="background:var(--amber)"></i>{T("收盘价", "Close")}</span><span><i style="background:var(--violet)"></i>{T("50 日均线", "50-day")}</span><span><i style="background:var(--sky)"></i>{T("200 日均线", "200-day")}</span>'
          f'<span><u class="up">▲</u>{T("看多信号", "Bullish signal")}</span><span><u>▽</u>{T("急跌风险提示", "Sharp-drop risk")}</span></div>'
          f'<span class="r">{seg("sgr", [("1", T("1 年", "1Y")), ("3", T("3 年", "3Y")), ("10", T("10 年", "10Y"))], 1)}<span id="sgb"></span></span></div>'
          f'<svg id="sg" role="img" aria-label="{T(nm + "收盘价、均线和信号标记，下面是技术评分和美元利率评分", nm + " close, averages and signal marks, with the technical and macro scores below")}"></svg>'
          f'<p class="nt evk">{T("大 ▲ 更少见。▽ 只表示之后急跌的概率比平时高，不是看空。", "The big ▲ is rarer. ▽ only means a sharp drop is likelier than usual; it is not a call that the price will fall.")} '
          + "".join(f"<span><i>{a}</i>{b}</span>" for a, b in ev) + "</p></section>")

    # how the marks have done
    H += (f'<section class="light"><h2>{T(f"▲ 出现 60 {un}后，{rc["up_hit"]:.0f}% 的时候涨了", f"After a ▲, the price was higher 60 {un} later {rc["up_hit"]:.0f}% of the time")}</h2>'
          f'<p class="sub">{T(f"随便哪天买入，60 {un}后上涨的占 {rc["base_hit"]:.0f}%。每根柱子是 {rc["since"]} 年以来的一次标记。", f"Buying on any day, it was higher {rc["base_hit"]:.0f}% of the time. Each bar is one mark since {rc["since"]}.")}</p>'
          '<div class="tw2 sgo">')
    big = T(f"其中大 ▲ {rc['n_big']} 次，{rc['big_hit']:.0f}% 上涨。", f" Of the {rc['n_big']} big ▲, {rc['big_hit']:.0f}% were higher.") if rc.get("n_big") else ""
    H += (f'<div><h3 data-s="ups">{T(f"▲ 之后 60 {un}的涨跌", f"Change in the 60 {un} after a ▲")}</h3><p class="sub">{T(f"{rc["n_up"]} 次，平均 {pct(rc["up_avg"])}；随便哪天买平均 {pct(rc["base_avg"])}。", f"{rc["n_up"]} marks, {pct(rc["up_avg"])} on average, against {pct(rc["base_avg"])} for any day.")}{big}</p><svg class="ch" id="su" role="img" aria-label="{T(f"每次看多信号之后 60 {un}的涨跌", f"60-{un1} change after each bullish mark")}"></svg></div>'
          f'<div><h3 data-s="dns">{T(f"▽ 之后 40 {un}内的最大跌幅", f"Worst drop in the 40 {un} after a ▽")}</h3><p class="sub">{T(f"{rc["n_dn"]} 次里跌超 {-cfg["ddx"]:.0f}% 的占 {rc["dn_hit"]:.0f}%，平时是 {rc["base_dd"]:.0f}%。", f"{rc["dn_hit"]:.0f}% of {rc["n_dn"]} marks were followed by a drop of more than {-cfg["ddx"]:.0f}%, against {rc["base_dd"]:.0f}% normally.")}{T("只比平时高一点，别当卖出信号用。", " Only a little above normal, so not a sell signal.") if 0 <= rc["dn_hit"] - rc["base_dd"] < 10 else ""}</p><svg class="ch" id="sd" role="img" aria-label="{T("每次风险提示之后 40 天内的最大跌幅", "Worst 40-day drop after each risk mark")}"></svg></div></div>')
    pool, cross = cfg["pool"], cfg["cross"]
    tr = lambda a, u, d: f'<tr><td><b>{a}</b> {u[0]}</td><td><b>{u[1]}%</b></td><td>{u[2]}%</td><td><b>{d[1]}%</b></td><td>{d[2]}%</td></tr>'  # noqa: E731
    H += (f'<div class="tw2 sgt"><div><h3>{T(f"分两段时间，再拿{cross["zh"]}试一遍", f"Split in two, then tried on {cross["en"]}")}</h3><table class="ft"><thead><tr><th></th><th>{T("▲ 后上涨", "Up after ▲")}</th><th>{T("随便哪天", "Any day")}</th><th>{T("▽ 后急跌", "Drop after ▽")}</th><th>{T("平时", "Normal")}</th></tr></thead><tbody>'
          + "".join(tr(nm, u, d) for u, d in zip(pool["up"], pool["dn"])) + "".join(tr(T(cross["zh"], cross["en"].capitalize()), u, d) for u, d in zip(cross["up"], cross["dn"])) + "</tbody></table>"
          f'<p class="nt">{T("规则是按黄金定的。搬到白银上，▲ 前一段没用，后一段强一点，▽ 两段都只比平时高两三个百分点。标记之后跌多少，黄金按 6% 算，白银按 10% 算。", "The rules were set on gold. On silver the ▲ did nothing in the first period and a little better in the second, and the ▽ was only two or three points above normal in both. A drop means 6% for gold and 10% for silver.") if au else T("规则是按比特币定的。搬到以太坊上，前一段两个标记都没用，后一段才比平时强。次数都不多，别看得太准。", "The rules were set on bitcoin. On ether neither mark worked in the first period and both did in the second. There are few cases, so treat the figures as rough.")}</p></div>')
    rows = ""
    for a in r["arrows"][::-1][:8]:
        f = a["fwd"] if a["up"] or a["fwd"] is None else min(0, a["fwd"])      # ▽: a price that never fell is no drop
        rows += (f'<tr><td>{day(iso(a["d"]), zh)}</td><td class="l"><b class="{"up" if a["up"] else ""}">{"▲" if a["up"] else "▽"}</b> {MARK[a["why"]["k"]][0 if zh else 1]}{T("（大）", " (big)") if a["st"] and a["up"] else ""}</td><td>{P(a["px"])}</td>'
                 f'<td>{T("未满", "open") if f is None else f"<span class={cls(f)}>{pct(f)}</span>"}</td><td class="x"><span class="{cls(a["since"])}">{pct(a["since"])}</span></td></tr>')
    H += (f'<div><h3>{T("最近 8 次标记", "The last eight marks")}</h3><table class="ft"><thead><tr><th>{T("日期", "Date")}</th><th class="l">{T("标记", "Mark")}</th><th>{T("当时价格", "Price")}</th><th>{T("结果", "Result")}</th><th class="x">{T("至今", "Since")}</th></tr></thead><tbody>{rows}</tbody></table>'
          f'<p class="nt">{T(f"▲ 的结果是 60 {un}后的涨跌，▽ 的结果是 40 {un}内的最大跌幅。", f"The result is the 60-{un1} change for ▲ and the worst 40-{un1} drop for ▽.")}</p></div></div></section>')

    # what the two scores are made of
    pv = r["pivot"]
    gap = lambda x: T(f"，价格比它{'高' if c > x else '低'} {abs(c / x - 1) * 100:.1f}%", f", price {abs(c / x - 1) * 100:.1f}% {'above' if c > x else 'below'}")  # noqa: E731
    val = dict(ma20=f"{P(v['ma20'])}{gap(v['ma20'])}", ma50=f"{P(v['ma50'])}{gap(v['ma50'])}",
               cross=T(f"200 日均线 {P(v['ma200'])}，50 日均线在它{'上' if v['ma50'] > v['ma200'] else '下'}方", f"200-day {P(v['ma200'])}, 50-day {'above' if v['ma50'] > v['ma200'] else 'below'} it"),
               macd=T(f"在信号线{'上' if v['macd'] > v['sig'] else '下'}方", f"{'Above' if v['macd'] > v['sig'] else 'Below'} its signal line"), trend=T(f"折成一年 {pct(v['slope'], 0)}", f"{pct(v['slope'], 0)} a year"),
               rsi=f"{v['rsi']:.0f}{T('，超买', ', overbought') if v['rsi'] > 70 else T('，超卖', ', oversold') if v['rsi'] < 30 else ''}",
               pivot=T(f"{D_(pv['d'])}{'低' if pv['kind'] == 'bot' else '高'}点 {P(pv['px'])}，之后 {pct(pv['move'])}", f"{'Low' if pv['kind'] == 'bot' else 'High'} of {D_(pv['d'])}, {P(pv['px'])}; {pct(pv['move'])} since") if pv else "—",
               vol=pick(r["comp"]["vol"], T("放量上涨", "Up on heavy volume"), T("放量下跌", "Down on heavy volume"), T("成交量没有超过平时", "Volume not above usual")))
    row = lambda a, b, x, full, d: (f'<div><span><b>{a}</b><small>{b}</small></span><i><u class="{cls(x)}" style="{"left:50%" if x >= 0 else "right:50%"};width:{min(1, abs(x) / full) * 50:.1f}%"></u></i><b class="n {cls(x if abs(x) >= .05 else 0)}">{num(x, d)}</b></div>')  # noqa: E731
    up = sum(1 for x in r["comp"].values() if x > .05)
    dn = sum(1 for x in r["comp"].values() if x < -.05)
    H += (f'<section><h2>{T(f"8 项指标：{up} 项偏多，{dn} 项偏空", f"Eight indicators: {up} bullish, {dn} bearish")}</h2><div class="tw2 sgc"><div><h3 data-s="ind">{T("技术评分", "Technical score")} {num(sc)}</h3><div class="sgi">'
          + "".join(row(T(a, b), val[k], r["comp"][k] * w, 1.5, 1) for k, w, a, b in ta.COMP) + "</div></div>"
          f'<div><h3>{T("美元与利率", "Dollar and rates")} {num(m, 0)}</h3><div class="sgi">'
          + row(T("美元指数", "Dollar index"), T(f"{M['dxy']:.1f}，200 日均线 {M['dxy200']:.1f}，半年 {pct(M['dxy126'])}", f"{M['dxy']:.1f}, 200-day {M['dxy200']:.1f}, six months {pct(M['dxy126'])}"), M["usd"], 1, 0)
          + row(T("10 年期实际利率", "10-year real yield"), T(f"{M['ry']:.2f}%，3 个月 {num(M['ry63'], 2)} 个百分点", f"{M['ry']:.2f}%, three months {num(M['ry63'], 2)} pt"), M["rr"], 1, 0)
          + row(T("2 年期美债收益率", "2-year Treasury yield"), T(f"{M['y2']:.2f}%，半年 {num(M['y2126'], 2)} 个百分点", f"{M['y2']:.2f}%, six months {num(M['y2126'], 2)} pt"), M["fed"], 1, 0)
          + f'</div><p class="nt">{T(nm + "以美元计价，本身没有利息。美元走弱、实际利率下降、市场押降息的时候，通常对它有利。", nm + " is priced in dollars and pays no interest, so a weaker dollar, falling real yields and expected rate cuts usually help it.")}</p></div></div></section>')

    # levels
    vz = T("成交密集区", "Heavy volume")
    lv = [(vz, x) for x in r["res"] + r["sup"]] + [(T(f"{k} 日均线", f"{k}-day average"), v[f"ma{k}"]) for k in (20, 50, 200)]
    lv += [(T("52 周最高", "52-week high"), r["hi52"]), (T("52 周最低", "52-week low"), r["lo52"])] + [(T(f"回撤 {k}", f"Fibonacci {k}"), x) for k, x in r["fib"].items()]
    lv.sort(key=lambda q: -q[1])
    ab, be = [q for q in lv if q[1] > c], [q for q in lv if q[1] <= c]
    full = max(abs(x / c - 1) for _a, x in lv)
    lr = lambda a, x: (f'<div><span>{a}</span><b class="n">{P(x)}</b><i><u class="{cls(x - c)}" style="{"left:50%" if x > c else "right:50%"};width:{abs(x / c - 1) / full * 50:.1f}%"></u></i><em class="n">{pct((x / c - 1) * 100)}</em></div>')  # noqa: E731
    near = " ".join(filter(None, [T(f"往上先看 {P(ab[-1][1])}", f"First above: {P(ab[-1][1])}") if ab else "", T(f"往下先看 {P(be[0][1])}", f"first below: {P(be[0][1])}") if be else ""])).replace(" 往下", "，往下").replace(" first", ", first")
    l3, h3 = r["rng3"]
    piv = r["piv"]
    H += (f'<section class="light"><h2 data-s="lev">{near}</h2><p class="sub">{T("均线、近半年成交最密集的价位、一年高低点和回撤位，从高到低排在一起。", "Averages, the prices with the most volume in six months, the one-year extremes and retracements, from high to low.")}</p>'
          f'<div class="sgl"><div class="sll">{"".join(lr(*q) for q in ab)}<div class="me"><span>{T("现价", "Price")}</span><b class="n">{P(c)}</b><i></i><em></em></div>{"".join(lr(*q) for q in be)}</div>'
          f'<div class="slr"><div><small>{T("三个月后，九成可能落在", "In three months, nine times in ten")}</small><b class="n">{P(round(l3, -2 + au))} – {P(round(h3, -2 + au))}</b><p>{T(f"按过去一年 {r["vol"]:.0f}% 的波动率估算，只是波动范围，不是预测方向。", f"From the past year\'s {r["vol"]:.0f}% volatility. A range of normal swings, not a direction.")}</p></div>'
          f'<div><small>{T("下一天的常见波动", "A typical next day")}</small><b class="n">{P(c - r["atr"])} – {P(c + r["atr"])}</b><p>{T("上下各一个 ATR（14 天平均振幅）。", "One ATR (the 14-day average range) either way.")}</p></div>'
          f'<div><small>{T("波动止损参考", "Volatility stop")}</small><b class="n">{P(c - 2 * r["atr"])}</b><p>{T("现价减两个 ATR。", "Price less two ATR.")}</p></div>'
          f'<div><small>{T("下一天的枢轴点", "Next-day pivots")}</small><dl>{"".join(f"<div><dt>{a}</dt><dd class=n>{P(piv[k])}</dd></div>" for k, a in (("R2", "R2"), ("R1", "R1"), ("P", T("枢轴", "Pivot")), ("S1", "S1"), ("S2", "S2")))}</dl></div></div></div></section>')

    qas = [(T(nm + "现在技术面偏多还是偏空？", f"Is {low} technically bullish or bearish now?"), T(f"截至 {D_(s['d'], 1)}{utc}收盘，技术评分 {num(sc)}（−10 到 +10），属于“{word}”；美元与利率评分 {num(m, 0)}（−3 到 +3），属于“{mword}”。", f"At the {D_(s['d'], 1)} close{utc} the technical score is {num(sc)} on a −10 to +10 scale: {word.lower()}. The dollar and rates score is {num(m, 0)} on −3 to +3: {mword.lower()}.")),
           (T(nm + " 52 周最高和最低价是多少？", f"What are {low}'s 52-week high and low?"), T(f"最高 {P(r['hi52'])}，最低 {P(r['lo52'])}。现价距最高点 {pct((c / r['hi52'] - 1) * 100)}。", f"High {P(r['hi52'])}, low {P(r['lo52'])}. The price is {pct((c / r['hi52'] - 1) * 100)} from the high.")),
           (T("技术评分怎么算？", "How is the technical score worked out?"), T("八项加起来，满分 ±10：价格与 20 日、50 日均线，50 日与 200 日均线，MACD，60 日趋势斜率，每项 ±1.5；RSI 和最近确认的高低点各 ±1；量价配合 ±0.5。它只描述现在的状态，不预测涨跌。", "Eight parts add up to ±10: price against the 20- and 50-day averages, the 50-day against the 200-day, MACD and the 60-day slope count ±1.5 each; RSI and the latest confirmed high or low ±1 each; price with volume ±0.5. It describes the present state and predicts nothing.")),
           (T("美元与利率评分怎么算？", "How is the dollar and rates score worked out?"), T("三项各记 +1、0 或 −1。美元指数低于 200 日均线，并且比半年前低，记 +1，反过来 −1。10 年期实际利率 3 个月下降超过 0.15 个百分点记 +1，上升超过 0.15 记 −1。2 年期美债收益率半年下降超过 0.25 个百分点记 +1，上升超过 0.25 记 −1。一律用前一个交易日的数值。", "Three parts count +1, 0 or −1. The dollar index below its 200-day average and lower than six months ago is +1, the reverse −1. The 10-year real yield down more than 0.15 point in three months is +1, up more than 0.15 is −1. The 2-year Treasury yield down more than 0.25 point in six months is +1, up more than 0.25 is −1. All use the previous session's value.")),
           (T("▲ 什么时候出现？", "When does a ▲ appear?"), T("只在 200 日均线向上的时候出现，有两种情况：美元与利率评分升到 +2 以上的那天；或者 RSI(14) 跌破 30 之后第一次收涨，而且美元与利率评分不是负的。三项全部有利（+3）时画成大 ▲。同方向的标记至少隔 15 个交易日。", "Only while the 200-day average is rising, in two cases: the day the dollar and rates score reaches +2, or the first up close after RSI(14) falls below 30 with that score not negative. It is drawn big when all three parts are supportive (+3). Marks in the same direction are at least 15 sessions apart.") if au else T("两种情况：美元与利率评分升到 +2 以上的那天；或者 RSI(14) 跌破 30 之后第一次收涨。后一种如果发生在 200 日均线向上的时候，画成大 ▲。同方向的标记至少隔 15 天，10 天内刚出现过反向标记的不画。", "In two cases: the day the dollar and rates score reaches +2, or the first up close after RSI(14) falls below 30. The second is drawn as a big ▲ when the 200-day average is rising. Marks in the same direction are at least 15 days apart, and one is skipped if the opposite appeared within 10 days.")),
           (T("▽ 是看空信号吗？", "Is a ▽ a sell signal?"), T(f"不是。美元与利率评分降到 −2 以下，" + ("或者在下降趋势里 RSI 跌破 50 而且评分为负，" if au else "或者价格跌破 200 日均线，") + f"就画一个 ▽。之后 40 {un}内跌超 {-cfg["ddx"]:.0f}% 的占 {rc['dn_hit']:.0f}%，平时是 {rc['base_dd']:.0f}%，差得不多。", f"No. It marks the day the dollar and rates score falls to −2, " + ("or RSI falls through 50 in a downtrend while that score is negative. " if au else "or the price falls through its 200-day average. ") + f"A drop of more than {-cfg["ddx"]:.0f}% within 40 {un} followed {rc['dn_hit']:.0f}% of the time, against {rc['base_dd']:.0f}% normally.")),
           (T("历史标记会不会事后修改？", "Are past marks changed afterwards?"), T("不会用到未来的数据。每天的评分只用当天收盘前知道的数字，高低点要等 5 天确认后才计入，所以图上每个标记在当天就能看到。当天还没走完的不算。", "No future data is used. Each day's score uses only what was known by that close, and a high or low counts only after five more days confirm it, so every mark was visible on its day. The unfinished day is left out.")),
           (T("能照着买卖吗？", "Can I trade on this?"), T("不建议。这些规则只拿黄金自己的历史检验过，次数不多。2022 年以后金价和实际利率的关系明显变弱，规则随时可能失效。这页不构成投资建议。", "Better not. The rules were tested only on gold's own history and the cases are few. Since 2022 gold's link with real yields has weakened, so they may stop working. This page is not investment advice.") if au else T("不建议。比特币只有十来年的历史，标记的次数很少，它和美元、利率的关系也一直在变，规则随时可能失效。这页不构成投资建议。", "Better not. Bitcoin has only about a decade of history, there are few marks, and its link with the dollar and rates keeps changing, so the rules may stop working. This page is not investment advice."))]
    H += faq(T("常见问题", "Questions"), qas)

    k0 = n - N
    e = min(k0, 199)
    cl = [round(float(x)) for x in df["Close"].iloc[k0 - e:]]
    d0 = df.index[k0]
    data = dict(d0=iso(d0), e=e, c=cl, s=[None if x is None else round(x, 1) for x in r["chart"]["s"]], m=[int(x or 0) for x in M["series"]], w=word, dd=cfg["ddx"],
                ar=[[(a["d"] - d0).days, int(a["up"]), int(a["st"]), a["why"]["k"], round(a["px"]), None if a["fwd"] is None else round(a["fwd"] if a["up"] else min(0, a["fwd"]), 1), round(a["since"], 1), round(a["why"].get("rsi") or 0),
                     [int(a["why"]["mac"][k]) for k in ("usd", "rr", "fed", "m")]] for a in r["arrows"]],
                ev=[[(x["i"]), x["k"], round(x.get("p") or 0)] for x in r["chart"]["ev"]],
                ind=[[T(a, b), round(r["comp"][k] * w, 2)] for k, w, a, b in ta.COMP], lv=[[a, round(x)] for a, x in lv], px=round(c), since=rc["since"], up=round(rc["up_hit"]), base=round(rc["base_hit"]), dn=round(rc["dn_hit"]), bdd=round(rc["base_dd"]))
    if (df.index[-1] - d0).days != N - 1:      # a day is missing: say where every point sits
        data["x"] = [(q - d0).days for q in df.index[k0:]]
    return write(lang, path, T(nm + "技术信号：评分、买卖点标记与支撑阻力 | ZX Capital", nm + " Technical Signals: Score, Marks and Levels | ZX Capital"),
                 T(f"{nm}技术评分 {num(sc)}（{word}）。均线、MACD、RSI、美元和利率合成分数，附 {rc['since']} 年以来每次信号之后的涨跌、支撑阻力和波动区间，每天更新。", f"{nm}'s technical score is {num(sc)} ({word.lower()}). Averages, MACD, RSI, the dollar and rates, with what followed every mark since {rc['since']}, plus support and resistance. Updated daily."),
                 T("技术信号", "Signals"), H, data, qas, asof)


def main():
    g.OUT = ROOT
    print("wrote", *[exchanges(lang) for lang in ("en", "zh")])


if __name__ == "__main__":
    main()
