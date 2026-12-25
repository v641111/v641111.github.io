# -*- coding: utf-8 -*-
"""/btc/arbitrage-cross.html (+ /zh/): bitcoin and ether across the large exchanges, and what is left after fees.

    python scripts/gen_cross.py     offline, from data/crypto_cross.json (scripts/crypto_cross.py)

The sums are in best() here, for the text, and in assets/zx/btc.js (part "across exchanges"), where the reader sets
the fees and picks the pair.
"""
import datetime as dt
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_btc as B  # noqa: E402

PATH = "/btc/arbitrage-cross.html"
# the starting fees, per cent a side: what Binance, OKX, Bybit and Bitget all charge an ordinary account to take an order
SPOT, PERP = .1, .05
COINS = ("BTC", "ETH")


def mean(book, coin, days=7):
    """{exchange: average of the last `days` daily means}, or None before there are three days of readings."""
    D = sorted({int(d) for m in book.values() for d in m.get(coin, {})})[-days:]
    if len(D) < 3:
        return None
    out = {v: [m[coin][str(d)][0] for d in D if str(d) in m.get(coin, {})] for v, m in book.items()}
    return {v: round(sum(q) / len(q), 4) for v, q in out.items() if len(q) >= len(D) - 1}


def best(rows, i):
    """The lowest and the highest exchange by column i, and the difference."""
    a, b = min(rows, key=lambda x: x[i]), max(rows, key=lambda x: x[i])
    return a[0], b[0], b[i] - a[i]


def page(lang, D):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    nm = dict(BTC=T("比特币", "Bitcoin"), ETH=T("以太坊", "Ether"))
    when = dt.datetime.strptime(D["updated"], "%Y-%m-%dT%H:%MZ")
    bj = when + dt.timedelta(hours=8)
    a, b, gap = best(D["spot"]["BTC"], 1)
    shots = D["shots"]
    span = (shots[-1][0] - shots[0][0]) / 3600
    ago = 24 if span > 20 else max(1, round(span))
    past = T(f"近 {ago} 小时", "past 24 hours" if ago == 24 else "past hour" if ago == 1 else f"past {ago} hours")
    la, sh, dif = best(D["perp"]["BTC"], 2)
    fee, pf = 2 * SPOT, 4 * PERP
    left = gap - fee
    st = T(f"{past}，{len(D['spot']['BTC'])} 家大交易所的比特币现货通常最多差 {gap:.2f}%，两边的手续费要 {fee:.1f}%，"
           + (f"搬一次亏 {-left:.2f}%。" if left < 0 else f"扣完还剩 {left:.2f}%。")
           + f"资金费率的差距大得多：现在 {la} 做多、{sh} 做空，年化差 {dif:.1f}%，四笔手续费约 {math.ceil(pf / dif * 365)} 天赚回来。",
           f"Over the {past}, spot bitcoin on {len(D['spot']['BTC'])} large exchanges typically sat within {gap:.2f}% of each other, against {fee:.1f}% of fees on the two sides, "
           + (f"so moving it loses {-left:.2f}%. " if left < 0 else f"which leaves {left:.2f}%. ")
           + f"Funding differs far more: long on {la} and short on {sh} collects {dif:.1f}% a year, and earns back its four fees in about {math.ceil(pf / dif * 365)} days.")
    H = B.tabs("/btc/arbitrage.html", zh) + B.subtabs(PATH, zh)
    H += (f'<header class="ph"><div><h1>{T("跨交易所套利", "Cross-exchange arbitrage")}</h1><p class="sub">{st}</p></div>'
          f'<div class="pf"><b class="n">{gap:.2f}%</b><small>{T("比特币现货最大价差，" + past, "Widest bitcoin gap, " + past)}</small></div></header>')

    avg = {c: dict(s=mean(D.get("sd", {}), c), p=mean(D.get("pd", {}), c), f=mean(D.get("fh", {}), c)) for c in COINS}
    avg = avg if all(all(q.values()) for q in avg.values()) else None
    n = min(7, max(len(h) for m in D.get("fh", {}).values() for h in m.values()))
    H += (f'<section class="dk"><h2>{T("三种做法，各能赚多少", "Three ways to do it, and what each leaves")}</h2><div class="cts ain dki" style="margin-top:16px">'
          f'{B.seg("cxk", [(c, nm[c]) for c in COINS])}'
          + (B.seg("cxa", [("0", T(past, "Now")), ("1", T(f"近 {n} 天平均", f"{n}-day average"))]) if avg else "")
          + f'<label>{T("现货手续费，单边", "Spot fee, a side")}<input id="cxs" type="number" inputmode="decimal" min="0" max="2" step="0.01" value="{SPOT}"><span>%</span></label>'
          f'<label>{T("合约手续费，单边", "Perpetual fee, a side")}<input id="cxp" type="number" inputmode="decimal" min="0" max="2" step="0.005" value="{PERP}"><span>%</span></label></div>'
          f'<div class="fl x3" id="cx3" aria-live="polite"></div></section>')

    V = [x[0] for x in D["spot"]["BTC"]]
    V += [x[0] for x in D["spot"]["ETH"] if x[0] not in V]
    H += (f'<section class="dk" style="padding-top:0"><h2 data-s="xmat" data-at="cxmb">{T("现货：在哪家买，到哪家卖", "Spot: where to buy, where to sell")}</h2>'
          f'<div class="cts" style="margin-top:16px">{B.seg("cxn", [("g", T("扣费前", "Before fees")), ("n", T("扣费后", "After fees"))])}<span class="r" id="cxmb"></span></div>'
          f'<p class="sub" id="cxms"></p><div class="hw"><table class="hm xm" id="cxm"><thead><tr><th>{T("买 \\ 卖", "Buy \\ sell")}</th>' + "".join(f"<th>{v}</th>" for v in V)
          + "</tr></thead><tbody>" + "".join(f"<tr><th>{v}</th>" + "<td></td>" * len(V) + "</tr>" for v in V) + "</tbody></table></div></section>")

    P = [x[0] for x in D["perp"]["BTC"]]
    opt = "".join(f"<option>{v}</option>" for v in P)
    H += (f'<section class="light" id="xcalc"><h2 data-s="xfun" data-at="cxfb">{T("资金费率：一边做多，一边做空", "Funding: long on one, short on the other")}</h2>'
          f'<div class="cts ain" style="margin-top:16px"><label>{T("做多", "Long")}<select id="cxl">{opt}</select></label><label>{T("做空", "Short")}<select id="cxh2">{opt}</select></label>'
          f'<label>{T("每边仓位", "Each side")}<input id="cxi" type="number" inputmode="numeric" min="100" step="100" value="10000"><span>{T("美元", "USD")}</span></label>'
          f'<label>{T("拿", "Hold")}<input id="cxd" type="number" inputmode="numeric" min="1" max="3650" value="30" style="width:78px"><span>{T("天", "days")}</span></label><span class="r" id="cxfb"></span></div>'
          f'<div class="aw2"><div><p class="abig"><b class="n" id="cxr"></b><span id="cxy"></span></p><div class="wf" id="cxw"></div><p class="sub" id="cxt"></p></div>'
          f'<div><h3>{T("各家资金费，折成年化", "Funding by exchange, annualised")}</h3><div class="xf" id="cxf"></div><p class="nt">{T("正数是做多的人付给做空的人，负数反过来。点一家可以设为做空方。", "Positive: longs pay shorts. Negative: the reverse. Tap one to make it the short side.")}</p></div></div></section>')

    hist = [h for h in D["hours"] if h[1] is not None and h[2] is not None]
    hist = hist if len(hist) >= 48 else []         # two days or so before there is a line worth drawing
    hk = ' data-s="xkor"' if hist else ""
    K = [c for c in COINS if D["kr"].get(c) is not None]
    if K:
        up = D["kr"][K[0]] > 0
        H += (f'<section class="dk"><h2{hk}>{T("韩国溢价", "The Korean premium")}</h2><div class="fl">'
              + "".join(f'<div><b>{B.pct(D["kr"][c], 2)}</b><p>{T(f"{nm[c]}在韩国最大交易所 Upbit 的价格，比其他大交易所{"高" if D["kr"][c] > 0 else "低"}这么多，已按汇率折成美元。", f"{nm[c]} on Upbit, the largest Korean exchange, against the other large exchanges, with won turned into dollars.")}</p></div>' for c in K)
              + f'<div><b class="tt">{T("看得到，难赚到", "Easy to see, hard to take")}</b><p>{T("Upbit 只对有韩国实名银行账户的人开放，韩元换成美元汇出去又有额度管制。" + ("所以差价才一直留在那里。" if up else "溢价也会变成折价。"), "Upbit needs a real-name Korean bank account, and turning won into dollars abroad is capped by currency rules. " + ("That is why the gap stays." if up else "The premium can also turn into a discount."))}</p></div></div>'
              + (f'<div class="lg" id="cxhl" style="margin-top:18px"></div><svg class="ch" id="cxhv" role="img" style="height:300px" aria-label="{T("韩国溢价走势", "Korean premium over time")}"></svg>' if hist else "") + '</section>')

    qas = [(T("跨交易所套利怎么做？", "How does cross-exchange arbitrage work?"), T("三种做法。现货搬砖：在便宜的一家买，同时在贵的一家卖。合约价差：在便宜的一家做多，在贵的一家做空，等价格靠拢再平仓。资金费率差：在费率低的一家做多，在费率高的一家做空，涨跌互相抵消，赚两边费率的差。", "Three ways. Spot: buy where it is cheap and sell at the same moment where it is dear. Perpetual prices: long the cheap one, short the dear one, and close when they meet. Funding: long where funding is low and short where it is high, so price moves cancel and the difference in funding is yours.")),
           (T("为什么现货搬砖几乎赚不到钱？", "Why does moving spot barely pay?"), T(f"做市商在几毫秒内就把价差抹平，剩下的通常比普通用户的手续费小。买卖各付一次 {SPOT}%，价差要超过 {fee:.1f}% 才开始赚钱，还没算滑点。而且要在两边提前放好钱和币，临时转账的话价差早没了。", f"Market makers close gaps within milliseconds, and what remains is usually less than an ordinary account pays in fees. At {SPOT}% a side the gap has to pass {fee:.1f}% before you earn anything, slippage aside. You also need money on one side and coins on the other beforehand: by the time a transfer lands, the gap is gone.")),
           (T("资金费率差有什么风险？", "What can go wrong with the funding spread?"), T("费率每几小时变一次，差距可能缩小甚至反过来。两边的保证金不通用，价格大涨时空单那边要补钱，大跌时多单那边要补，补不上会被强平，另一边就成了单边仓位。钱还分散在两家交易所，任何一家出问题都有损失。", "Rates reset every few hours, and the gap can shrink or flip. Margin is not shared: a rally drains the short side and a fall drains the long side, and if one is liquidated the other is left exposed. Your money also sits on two exchanges, and either can fail.")),
           (T("价差和手续费怎么算的？", "How are the gaps and fees worked out?"), T(f"CoinGecko 上各家的报价会差几秒，行情一动，单看一次就会冒出并不存在的价差。所以每小时取三次，价差用近 24 小时全部取样的中间值，目前有 {len(shots)} 次。一闪而过的价差这里看不到，那种机会由机器在毫秒内做完。资金费率不受影响，用的是最近一次的数。每家取成交量最大的美元、USDT 或 USDC 交易对，按汇率折成美元。Coinbase 和 Kraken 用美元计价，其他几家用 USDT，它们之间的差有一部分是 USDT 的折价，换一次还要再付费。合约价差比的是各家合约价格和自己指数价格的偏离。手续费默认现货单边 {SPOT}%、合约单边 {PERP}%，是币安、OKX、Bybit、Bitget 普通用户吃单的常见费率；Coinbase 和 Kraken 的低档用户更贵，可以自己改。", f"CoinGecko's quotes for the exchanges are up to some seconds apart, so in a moving market a single look shows gaps that never existed. Prices are read three times an hour and a gap is the median of every reading in the past 24 hours, {len(shots)} so far. Gaps that flash by are not shown; machines take those within milliseconds. Funding does not have this problem and is the latest figure. Each exchange is represented by its busiest dollar, USDT or USDC pair, converted to dollars. Coinbase and Kraken are priced in dollars and the rest in USDT, so part of the gap between them is the discount on USDT, which costs another fee to convert. Perpetuals are compared by how far each trades from its own index. Fees start at {SPOT}% a side for spot and {PERP}% for perpetuals, the usual taker rates for an ordinary account on Binance, OKX, Bybit and Bitget; Coinbase and Kraken charge small accounts more, and you can change them."))]
    H += B.faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"价格和资金费来自 CoinGecko，更新于北京时间 {bj:%Y-%m-%d %H:%M}，约每小时一次。不是可以直接成交的报价。仅供参考，不构成投资建议。", f"Prices and funding from CoinGecko, updated {when:%Y-%m-%d %H:%M} UTC, about once an hour. Not quotes you can trade on. For reference only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/btc/arbitrage.html">{T("资金费率套利回测", "Funding-rate backtest")}</a><a class="go" href="{p}/btc/exchanges.html">{T("交易所成交额排行", "Exchanges by volume")}</a></p></section>')
    data = dict(cross=dict(past=past, at=T(f"北京时间 {bj:%m-%d %H:%M}", f"{when:%b %d, %H:%M} UTC"), v=V, nm=nm, fee=[SPOT, PERP], s={c: {x[0]: x[1] for x in D["spot"][c]} for c in COINS},
                           p={c: {x[0]: x[1] for x in D["perp"][c]} for c in COINS}, f={c: {x[0]: x[2] for x in D["perp"][c]} for c in COINS}, avg=avg, h=hist))
    title = T("比特币跨交易所套利：币安、OKX、Coinbase 价差和资金费率差 | 珍兴资本", "Cross-exchange crypto arbitrage: BTC and ETH price and funding gaps | ZX Capital")
    desc = T(f"比特币、以太坊在币安、OKX、Bybit、Coinbase 等交易所的实时价差和资金费率差，扣掉手续费还剩多少。比特币资金费率差现在年化 {dif:.1f}%。",
             f"Bitcoin and ether price gaps and funding gaps across Binance, OKX, Bybit, Coinbase and others, after fees. Bitcoin's funding gap is {dif:.1f}% a year now.")
    return B.write(lang, p + PATH, title, desc, T("跨交易所套利", "Cross-exchange arbitrage"), H, data, qas, D["updated"][:10])


def main():
    B.g.OUT = B.ROOT
    D = B.read("crypto_cross.json")
    print("wrote", *[page(lang, D) for lang in ("en", "zh")])


if __name__ == "__main__":
    main()
