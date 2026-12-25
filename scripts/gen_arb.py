# -*- coding: utf-8 -*-
"""/btc/arbitrage.html (+ /zh/): what holding a coin and shorting the same amount of its perpetual has earned.

    python scripts/gen_arb.py       offline, from data/crypto_arb.json (scripts/crypto_arb.py)

The arithmetic is in run() here and again in assets/zx/btc.js (part "arbitrage"), where the reader can change it.
"""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_btc as B  # noqa: E402

PATH = "/btc/arbitrage.html"
W = [(7, "1 周", "1 week"), (30, "1 个月", "1 month"), (90, "3 个月", "3 months"), (180, "半年", "6 months"), (365, "1 年", "1 year"), (730, "2 年", "2 years"), (1095, "3 年", "3 years")]
YEAR = 366
# Hyperliquid's base fees, per cent a side: spot, perpetual (hyperliquid.gitbook.io, Trading / Fees, read 24 Dec 2026)
TAKER, MAKER = (.07, .045), (.04, .015)
VEN = ("Hyperliquid", "Binance", "OKX", "Bybit", "Bitget", "Gate")
MAJ = ("BTC", "ETH", "SOL", "XRP")


def run(e, w, fees=TAKER):
    """Funding over the last w days, less buying and selling the coin, less opening and closing the short.
    All in per cent of the position; g and y are annualised, before and after the fees.
    None when the coin was not trading that long ago."""
    if len(e["c"]) <= w or None in e["c"][-w - 1:]:
        return None
    fund, fee = sum(e["f"][-w:]) / 1e4, 2 * sum(fees)
    c = e["c"][-w - 1:]
    return dict(fund=fund, fee=fee, net=fund - fee, g=fund / w * 365, y=(fund - fee) / w * 365, up=max(c) / c[0] - 1)


def since(e):
    """The history from the first day on record; the page pads the front again."""
    a = max((i for i, v in enumerate(e["c"]) if v is None), default=-1) + 1
    return dict(f=e["f"][a:], c=[float(f"{v:.4g}") for v in e["c"][a:]])


def spell(f):
    """Longest run of days on which the short side paid."""
    best = n = 0
    for v in f:
        n = n + 1 if v < 0 else 0
        best = max(best, n)
    return best


def rise(c, n=30):
    return max(max(c[i:i + n + 1]) / c[i] - 1 for i in range(len(c) - 1))


def cash():
    """What a US Treasury bill fund returned over the past year, dividends in; None if the file has no figure."""
    r = next((r for r in B.read("returns.json")["rows"] if r["k"] == "cash"), None)
    return r and r["r"]["own"]["y1"][0]


def page(lang, D):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    X, pct, esc = D["x"], B.pct, B.esc
    Y = {k: dict(f=e["f"][-YEAR:], c=e["c"][-YEAR:]) for k, e in X.items()}          # the past year, for everything but the longer returns
    order = ["BTC", "ETH"] + sorted((k for k in X if k not in ("BTC", "ETH")), key=lambda k: -X[k]["oi"])
    zhn = {"BTC": "比特币", "ETH": "以太坊", "DOGE": "狗狗币", "XRP": "瑞波币", "LTC": "莱特币"}
    nm = {k: zhn.get(k, X[k]["n"]) if zh else X[k]["n"] for k in order}
    R = {k: {w: run(X[k], w) for w, _a, _b in W} for k in order}
    n = YEAR
    day0 = dt.date(1970, 1, 1) + dt.timedelta(days=D["first"] + len(X["BTC"]["f"]) - n)
    last = day0 + dt.timedelta(days=n - 1)
    b, e = R["BTC"][365], R["ETH"][365]
    when = dt.datetime.strptime(D["updated"], "%Y-%m-%dT%H:%MZ")
    bj = when + dt.timedelta(hours=8)

    tb = cash()
    b3 = R["BTC"][1095]
    l3 = (f"。拉长到三年，比特币扣费后年化 {b3['y']:.1f}%", f". Over three years bitcoin made {b3['y']:.1f}% a year after fees") if b3 else ("", "")
    st = T(f"买入现货，同时做空同样数量的永续合约，涨跌互相抵消，赚的是资金费。过去一年比特币的资金费折合年化 {b['g']:.1f}%，扣掉现货一买一卖、合约一开一平的手续费是 {b['y']:.1f}%；以太坊分别是 {e['g']:.1f}% 和 {e['y']:.1f}%{l3[0]}。这是按仓位算的，再备一份等额保证金，摊到总资金要减半" + (f"。近一年美国短期国债是 {tb:.1f}%。" if tb else "。"),
           f"Buy the coin, short the same amount of its perpetual, and the price moves cancel out. What is left is funding. Over the past year it came to {b['g']:.1f}% on bitcoin, or {b['y']:.1f}% after the fees of getting in and out; on ether {e['g']:.1f}% and {e['y']:.1f}%{l3[1]}. That is on the position: set aside the same again as margin and it halves." + (f" US Treasury bills returned {tb:.1f}% over the past year." if tb else ""))
    H = B.tabs(PATH, zh) + B.subtabs(PATH, zh)
    H += (f'<header class="ph"><div><h1>{T("资金费率套利", "Funding-rate arbitrage")}</h1><p class="sub">{st}</p></div>'
          f'<div class="pf"><b class="n">{b["g"]:.1f}%</b><small>{T("比特币资金费，近一年年化", "Bitcoin funding, past year")}</small></div></header>')

    # ---- ranking
    cell = lambda v: '<td class="na">—</td>' if v is None else f'<td style="background:{B.tone(v, 15, zh)}">{pct(v)}</td>'  # noqa: E731
    H += (f'<section class="dk"><h2 data-s="arank" data-at="asb">{T("各币种套利收益", "Returns by coin")}</h2>'
          f'<div class="cts" style="margin-top:16px">{B.seg("am", [("g", T("扣费前年化", "Before fees")), ("n", T("扣费后年化", "After fees"))])}{B.seg("ao", [("0", T("吃单费率", "Taker fees")), ("1", T("挂单费率", "Maker fees"))])}<span class="r" id="asb"></span></div>'
          f'<p class="sub" id="as">{T("资金费折成年化，还没扣手续费。点币种看明细。", "Funding, annualised, before any fees. Tap a coin for the detail.")}</p>'
          f'<div class="hw"><table class="hm at" id="at"><thead><tr><th>{T("币种", "Coin")}</th>' + "".join(f"<th>{T(a, z)}</th>" for _w, a, z in W)
          + f'<th class="x">{T("近一年收到钱的天数", "Days paid, past year")}</th><th class="x">{T("近一年最长连续倒贴", "Longest paying out, past year")}</th></tr></thead><tbody>'
          + "".join(f'<tr data-k="{k}"><th><b>{k}</b><small>{esc(nm[k]) if nm[k] != k else "&nbsp;"}</small></th>' + "".join(cell(R[k][w] and R[k][w]["g"]) for w, _a, _b in W)
                    + f'<td class="x">{sum(v > 0 for v in Y[k]["f"][1:]) / (n - 1) * 100:.0f}%</td><td class="x">{T(f"{spell(Y[k]["f"])} 天", f"{spell(Y[k]["f"])} days")}</td></tr>' for k in order)
          + "</tbody></table></div></section>")

    # ---- calculator
    H += (f'<section class="light" id="calc"><h2 data-s="acalc" data-at="acb">{T("自己算一遍", "Work it out")}</h2>'
          f'<div class="cts" style="margin-top:16px"><select id="ac" aria-label="{T("币种", "Coin")}">{"".join(f"<option value={k}>{esc(nm[k])}{"" if nm[k] == k else " " + k}</option>" for k in order)}</select>'
          f'{B.seg("aw", [(w, T(a, z[0] + z[2].upper())) for w, a, z in W], 4)}<span class="r" id="acb"></span></div>'
          f'<div class="cts ain"><label>{T("总资金", "Money in")}<input id="ai" type="number" inputmode="numeric" min="100" step="100" value="10000"><span>{T("美元", "USD")}</span></label>'
          f'<label>{T("现货手续费，单边", "Spot fee, a side")}<input id="af" type="number" inputmode="decimal" min="0" max="2" step="0.005" value="{TAKER[0]}"><span>%</span></label>'
          f'<label>{T("合约手续费，单边", "Perpetual fee, a side")}<input id="ap" type="number" inputmode="decimal" min="0" max="2" step="0.005" value="{TAKER[1]}"><span>%</span></label>'
          f'<span class="lb">{T("空单保证金", "Margin on the short")}{B.seg("ag", [("1", "100%"), (".5", "50%"), (".2", "20%")])}</span></div>'
          f'<div class="aw2"><div><p class="abig"><b class="n" id="ar"></b><span id="ay"></span></p><div class="wf" id="wf"></div><p class="sub" id="an"></p></div>'
          f'<div><svg class="ch" id="acv" role="img" aria-label="{T("累计收益曲线", "Return over time")}"></svg><p class="nt" id="acn">{T("累计收益率，按仓位算。起点低于零，是因为先扣掉了全部买卖手续费。", "Return on the position so far. It starts below zero because every fee is taken off first.")}</p></div></div></section>')

    # ---- months
    ms = sorted({((day0 + dt.timedelta(days=i)).year, (day0 + dt.timedelta(days=i)).month) for i in range(1, n)})
    idx = {m: [i for i in range(1, n) if ((day0 + dt.timedelta(days=i)).year, (day0 + dt.timedelta(days=i)).month) == m] for m in ms}
    ms = [m for m in ms if len(idx[m]) >= 10][-12:]
    M = {k: [round(sum(Y[k]["f"][i] for i in idx[m]) / len(idx[m]) * 36500 / 1e6, 1) for m in ms] for k in order}
    lab = [T(f"{m} 月", dt.date(y, m, 1).strftime("%b")) for y, m in ms]
    hi, lo = max(range(len(ms)), key=lambda i: M["BTC"][i]), min(range(len(ms)), key=lambda i: M["BTC"][i])
    msay = T(f"比特币最高的是 {lab[hi]}，年化 {pct(M['BTC'][hi])}；最低的是 {lab[lo]}，{pct(M['BTC'][lo])}。行情热、做多的人多，资金费才高。",
             f"Bitcoin paid most in {lab[hi]}, at {pct(M['BTC'][hi])} annualised, and least in {lab[lo]}, at {pct(M['BTC'][lo])}. Funding is high when the market is hot and most traders are long.")
    H += (f'<section class="dk"><h2 data-s="amon">{T("哪几个月赚得多", "Which months paid")}</h2><p class="sub" id="ams">{msay}</p><div class="hw"><table class="hm"><thead><tr><th></th>'
          + "".join(f"<th>{v}</th>" for v in lab) + "</tr></thead><tbody>" + "".join(f"<tr><th>{k}</th>" + "".join(f'<td style="background:{B.tone(v, 15, zh)}">{pct(v, 0) if abs(v) >= 9.95 else pct(v)}</td>' for v in M[k]) + "</tr>" for k in order) + "</tbody></table></div></section>")

    # ---- exchanges now
    V = {"Hyperliquid": {k: round(X[k]["now"] * 24 * 365 / 1e4, 1) for k in MAJ if k in X}}
    V.update({v: {k: round(q[0] * 3 * 365 / 1e4, 1) for k, q in D["venues"][v].items()} for v in VEN[1:] if v in D["venues"]})
    vb = sorted(((v, q["BTC"]) for v, q in V.items() if "BTC" in q), key=lambda x: -x[1])
    vsay = T(f"比特币现在 {vb[0][0]} 最高，折合年化 {pct(vb[0][1])}；{vb[-1][0]} 最低，{pct(vb[-1][1])}。费率每几小时变一次，这是此刻的数，不能当成一年的收益。",
             f"For bitcoin {vb[0][0]} pays most right now, {pct(vb[0][1])} annualised, and {vb[-1][0]} least, {pct(vb[-1][1])}. Rates reset every few hours, so this is a snapshot, not a year's return.")
    H += (f'<section class="dk" style="padding-top:0"><h2 data-s="aven">{T("大交易所现在的费率", "Rates on the large exchanges now")}</h2><p class="sub" id="avs">{vsay}</p><div class="hw nw0"><table class="hm av"><thead><tr><th></th>'
          + "".join(f"<th>{esc(nm.get(k, k))}</th>" for k in MAJ) + "</tr></thead><tbody>" + "".join(f"<tr><th>{v}</th>" + "".join(cell(V[v][k]) if k in V[v] else '<td class="na">—</td>' for k in MAJ) + "</tr>" for v in V) + "</tbody></table></div></section>")

    # ---- dated futures
    now = when.replace(tzinfo=dt.timezone.utc).timestamp()
    F = [dict(v=v, c=c, d=dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat(), n=round((t - now) / 86400), b=q / 1e3, y=round(q / 1e3 / ((t - now) / 86400) * 365, 2), oi=oi) for v, c, _u, t, q, oi in D["dated"]]
    F = [f for f in F if f["n"] >= 14]
    if F:
        top = max(f["y"] for f in F)
        best = max((f for f in F if f["c"] == "BTC"), key=lambda f: f["y"], default=F[0])
        dl = lambda s: T(f"{int(s[2:4])} 年 {int(s[5:7])} 月", dt.date.fromisoformat(s).strftime("%b %Y"))  # noqa: E731
        fsay = T(f"有到期日的合约，到期那天价格会和现货对齐。现在买现货、做空合约，拿到到期，差价就锁定了，不受资金费变化影响。比特币里最高的是 {best['v']} {dl(best['d'])}到期的合约，年化 {best['y']:.1f}%，没扣手续费。",
                 f"A dated future settles at the spot price. Buy spot, short the future, hold to expiry, and the gap between them is locked in whatever funding does. The best on bitcoin is {best['v']}'s {dl(best['d'])} contract, {best['y']:.1f}% annualised before fees.")
        H += f'<section class="dk" style="padding-top:0"><h2 data-s="adat">{T("到期锁定：期现套利", "Locked to expiry: dated futures")}</h2><p class="sub" id="afs">{fsay}</p><div class="tw2 dt2">'
        for c in ("BTC", "ETH"):
            L = [f for f in F if f["c"] == c]
            if L:
                H += (f'<div class="bk"><h3>{nm[c]}</h3><div class="h"><span>{T("交易所，到期", "Exchange, expiry")}</span><span></span><span>{T("高出现货", "Over spot")}</span><span>{T("年化", "Annualised")}</span></div>'
                      + "".join(f'<div><span>{f["v"]}<small>{dl(f["d"])}{T("，", ", ")}{T(f"还有 {f["n"]} 天", f"{f["n"]} days")}</small></span><i class="b" style="width:{max(0, f["y"]) / top * 100:.1f}%;--c:var(--{"amber" if c == "BTC" else "sky"})"></i><b>{pct(f["b"], 2)}</b><b>{pct(f["y"])}</b></div>' for f in L) + "</div>")
        H += "</div></section>"

    # ---- risks
    FEE = 2 * sum(TAKER)
    be = FEE / (R["BTC"][30]["g"] / 365) if R["BTC"][30]["g"] > 0 else None
    worst = max(order, key=lambda k: spell(Y[k]["f"]))
    jump = max(order, key=lambda k: rise(Y[k]["c"]))
    neg = sum(v < 0 for v in Y["BTC"]["f"][1:])
    K = [(T(f"{be:.0f} 天" if be else "回不了本", f"{be:.0f} days" if be else "Never"), T(f"按近一个月的费率，比特币要拿这么久才赚回 {FEE:.2f}% 的手续费，提前走就是亏的。", f"How long bitcoin takes to earn back {FEE:.2f}% of fees at the past month's rate. Leave earlier and the trade loses.")),
         (T(f"{neg} 天", f"{neg} days"), T(f"过去一年里，比特币做空方倒贴资金费的天数。最长一段连着倒贴的是 {nm[worst]}，{spell(Y[worst]['f'])} 天。", f"Days in the past year when bitcoin shorts paid instead of being paid. The longest spell was {spell(Y[worst]['f'])} days, on {nm[worst]}.")),
         (pct(rise(Y[jump]["c"]) * 100, 0), T(f"过去一年 {nm[jump]} 在 30 天内最多涨过这么多。比特币是 {pct(rise(Y['BTC']['c']) * 100, 0)}。大涨时空单先亏，保证金不够会被强平，现货赚的钱却还没变现。", f"The biggest rise within 30 days, on {nm[jump]}. Bitcoin's was {pct(rise(Y['BTC']['c']) * 100, 0)}. In a rally the short loses first, and thin margin is liquidated while the gain on the coin is still on paper."))]
    H += f'<section class="dk" style="padding-top:0"><h2>{T("三个要当心的地方", "Three things to watch")}</h2><div class="fl">' + "".join(f"<div><b>{a}</b><p>{t}</p></div>" for a, t in K) + "</div></section>"

    qas = [(T("资金费是什么？", "What is funding?"), T("永续合约没有到期日，靠资金费把价格拉向现货。合约比现货贵时，做多的人付钱给做空的人；便宜时反过来。Hyperliquid 每小时结一次，其他大交易所的主流币一般每 8 小时一次。", "A perpetual never expires, so funding keeps its price near spot. When it trades above spot, longs pay shorts; below, shorts pay longs. Hyperliquid settles hourly, and the other large exchanges usually every eight hours for the main coins.")),
           (T("回测怎么算的？", "How is the backtest done?"), T(f"把这段时间的资金费率加起来，减去现货一买一卖的手续费，再减去合约一开一平的手续费，除以天数乘 365，就是扣费后年化。手续费用 Hyperliquid 的基础费率：吃单是现货单边 {TAKER[0]}%、合约单边 {TAKER[1]}%，一共 {2 * sum(TAKER):.2f}%；挂单是 {MAKER[0]}% 和 {MAKER[1]}%，一共 {2 * sum(MAKER):.2f}%。不复投，也没有算滑点、税，以及开仓和平仓时合约与现货的价差。", f"Add up the funding rates over the period, take off the fees for buying and selling the coin and for opening and closing the short, divide by the days and multiply by 365. Fees are Hyperliquid's base rates: as a taker {TAKER[0]}% a side for spot and {TAKER[1]}% for perpetuals, {2 * sum(TAKER):.2f}% in all; as a maker {MAKER[0]}% and {MAKER[1]}%, {2 * sum(MAKER):.2f}% in all. Nothing is compounded. Slippage, tax and the gap between the two prices on entry and exit are left out.")),
           (T("为什么一周的扣费后年化这么低？", "Why is one week so low after fees?"), T("手续费只付一次，但折年化时会跟着放大，一周要乘 52。真要做这么短，就得用挂单把手续费压下来，否则至少拿到回本那天再走。", "The fees are paid once, but annualising multiplies them too, by 52 for one week. A trade that short needs maker orders to keep fees down, or has to run at least to the break-even day.")),
           (T("为什么用 Hyperliquid 回测？", "Why backtest on Hyperliquid?"), T(f"它是最大的链上合约交易所，比特币合约未平仓约 {X['BTC']['oi'] / 100:.0f} 亿美元，资金费公开可查。币安、OKX、Bybit 的历史费率有使用限制，所以只列当前费率。各家费率方向通常一致，数字会有差别。", f"It is the largest on-chain perpetuals exchange, with about ${X['BTC']['oi'] / 1000:.1f}B of bitcoin open interest, and its funding record is public. Historical rates from Binance, OKX and Bybit come with usage limits, so only their current rates are shown. Rates usually move together but the figures differ.")),
           (T("为什么只有这些币？", "Why only these coins?"), T("按规则自动选：合约未平仓超过 1500 万美元，全市场现货一天成交超过 1 亿美元，并且有满一年的资金费记录。小币种费率有时高得多，但进出的滑点会吃掉收益。", "They are picked by rule: over $15M of open interest, over $100M of spot volume a day across the market, and a full year of funding. Smaller coins sometimes pay far more, but slippage eats it.")),
           (T("这是无风险收益吗？", "Is it risk-free?"), T("不是。费率会转负，空单可能被强平，交易所也可能出问题。合约和现货的价差在平仓时也可能对你不利。", "No. Funding can turn negative, the short can be liquidated, and the exchange itself can fail. The gap between the two prices can also be against you when you close."))]
    H += B.faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"历史资金费和价格来自 Hyperliquid，回测截至 {B.day(last.isoformat(), zh)}（UTC）。其他交易所的当前费率和到期合约来自 CoinGecko，更新于北京时间 {bj:%Y-%m-%d %H:%M}，每隔几小时自动更新。历史回测不代表以后，仅供参考，不构成投资建议。", f"Funding history and prices from Hyperliquid, to {B.day(last.isoformat(), zh)} (UTC). Current rates on other exchanges and dated futures from CoinGecko, updated {when:%Y-%m-%d %H:%M} UTC and refreshed every few hours. Past results do not predict future ones. For reference only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/btc/arbitrage-cross.html">{T("跨交易所套利", "Cross-exchange arbitrage")}</a><a class="go" href="{p}/btc/exchanges.html">{T("交易所成交额排行", "Exchanges by volume")}</a><a class="go" href="{p}/defi/">{T("DeFi 收益", "DeFi yields")}</a><a class="go" href="{p}/btc/">{T("比特币看板", "Bitcoin dashboard")}</a></p></section>')
    data = dict(arb=dict(first=(dt.date(1970, 1, 1) + dt.timedelta(days=D["first"])).isoformat(), n=len(X["BTC"]["f"]), w=[[w, T(a, z)] for w, a, z in W], c=[dict(k=k, n=nm[k], **since(X[k])) for k in order],
                         m=[lab, M], v=[list(MAJ), V], d=[dict(f, l=dl(f["d"])) for f in F] if F else [], fees=[TAKER, MAKER]))
    title = T("加密货币套利回测：BTC、ETH 资金费率套利年化收益 | 珍兴资本", "Crypto funding-rate arbitrage: BTC and ETH backtest | ZX Capital")
    desc = T(f"现货加永续空单的资金费率套利回测。比特币近一年年化 {b['g']:.1f}%，以太坊 {e['g']:.1f}%，从 1 周到 3 年，自动更新。",
             f"Spot-plus-short-perpetual backtest: bitcoin funding {b['g']:.1f}% a year, ether {e['g']:.1f}%, over 1 week to 3 years, updated automatically.")
    return B.write(lang, p + PATH, title, desc, T("资金费率套利", "Funding-rate arbitrage"), H, data, qas, D["updated"][:10])


def main():
    B.g.OUT = B.ROOT
    D = B.read("crypto_arb.json")
    D["x"] = {k: e for k, e in D["x"].items() if None not in e["f"][-YEAR:] + e["c"][-YEAR:]}
    print("wrote", *[page(lang, D) for lang in ("en", "zh")])


if __name__ == "__main__":
    main()
