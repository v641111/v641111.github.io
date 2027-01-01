# -*- coding: utf-8 -*-
"""/btc/stablecoin.html (+ /zh/): what dollar stablecoins earn, in the large apps and on chain.

    python scripts/gen_stable.py     offline, from data/stable.json (scripts/stable_data.py)

Which vault stands behind which product (checked 25 December 2026):
    Robinhood Earn    its support page names Steakhouse as the curator of a USDG vault on Morpho; the only one of that
                      size is steakUSDG on Robinhood Chain, and its rate matches the "estimated 7%" the app quotes
    Coinbase          both vault addresses are on steakhouse.financial/docs/products/coinbase
    Kraken DeFi Earn  DefiLlama labels the three vaults with the product's name; their figure is the growth of the
                      vault's share price
    Coinbase One      the members' rate is not on chain and Coinbase's site refuses scripts, so it is worked out: interest
                      before the vault's 25% fee, plus the rewards, compounded. Against the figure on coinbase.com/earn
                      on 15 days from 9 November 2026 to 1 January 2027 (the Internet Archive's copies and one live
                      reading) it was within 0.25 points on 13, mostly on the low side; off by 0.4 on 4 December and by
                      0.8 on 9 December, when the rate itself jumped. Check again now and then.
Morpho rates are after the vault's own fee. Rates of Binance, OKX and Bybit are not here: no source for them is both
automatic and open to republishing.
"""
import datetime as dt
import hashlib
import math
import os
import statistics
import sys
from decimal import ROUND_HALF_UP, Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_arb  # noqa: E402
import gen_btc as B  # noqa: E402
import gen_stable_pages  # noqa: E402

PATH = "/btc/stablecoin.html"
FEE = .25                       # the performance fee of Coinbase's high-yield vault
BOOST = dt.date(2026, 11, 9)    # the members' rate is worked out from here on, where it has been checked
# key: name, coin, "a" bought in an app or "c" on chain, who can use it / what it is, how to get out
R = {
    "rh": (("Robinhood Earn", "Robinhood Earn"), "USDG", "a", ("美国，纽约州除外", "US, not New York"), ("随时，看金库余钱", "Any time, cash permitting")),
    "cbh": (("Coinbase 高收益", "Coinbase High Yield"), "USDC", "a", ("按地区开放", "Varies by region"), ("随时，看金库余钱", "Any time, cash permitting")),
    "cbo": (("Coinbase One 会员", "Coinbase One members"), "USDC", "a", ("", ""), ("随时，看金库余钱", "Any time, cash permitting")),
    "cbp": (("Coinbase 稳健", "Coinbase Prime"), "USDC", "a", ("按地区开放", "Varies by region"), ("随时，看金库余钱", "Any time, cash permitting")),
    "kra": (("Kraken Advanced", "Kraken Advanced"), "USDC", "a", ("美国大部分州、加拿大、欧洲", "Most US states, Canada, EEA"), ("通常即时，紧张时 1～5 天", "At once; 1 to 5 days if busy")),
    "krb": (("Kraken Balanced", "Kraken Balanced"), "USDC", "a", ("美国大部分州、加拿大、欧洲", "Most US states, Canada, EEA"), ("通常即时，慢则 1 天", "Usually at once, or a day")),
    "kro": (("Kraken Boosted", "Kraken Boosted"), "USDC", "a", ("美国大部分州、加拿大、欧洲", "Most US states, Canada, EEA"), ("通常即时，慢则 1 天", "Usually at once, or a day")),
    "ena": (("Ethena sUSDe", "Ethena sUSDe"), "USDe", "c", ("以太坊", "Ethereum"), ("等 7 天", "7-day wait")),
    "mapg": (("Maple syrupUSDG", "Maple syrupUSDG"), "USDG", "c", ("以太坊", "Ethereum"), ("多数 1 天内，最长 30 天", "Mostly a day, up to 30")),
    "map": (("Maple syrupUSDC", "Maple syrupUSDC"), "USDC", "c", ("以太坊", "Ethereum"), ("多数 1 天内，最长 30 天", "Mostly a day, up to 30")),
    "jup": (("Jupiter Lend", "Jupiter Lend"), "USDC", "c", ("Solana", "Solana"), ("随时，看池子余钱", "Any time, cash permitting")),
    "spt": (("Spark Savings", "Spark Savings"), "USDT", "c", ("以太坊", "Ethereum"), ("随时，看池子余钱", "Any time, cash permitting")),
    "sky": (("Sky sUSDS", "Sky sUSDS"), "USDS", "c", ("以太坊", "Ethereum"), ("随时", "Any time")),
    "aac": (("Aave", "Aave"), "USDC", "c", ("以太坊", "Ethereum"), ("随时，看池子余钱", "Any time, cash permitting")),
    "aat": (("Aave", "Aave"), "USDT", "c", ("以太坊", "Ethereum"), ("随时，看池子余钱", "Any time, cash permitting")),
}
# logos in assets/stb: 72-pixel tiles made with exchanges_data.flat() from DefiLlama's protocol icons (Kraken's from assets/ex)
LOGO = {"cbh": "cb", "cbo": "cb", "cbp": "cb", "kra": "kr", "krb": "kr", "kro": "kr", "mapg": "map", "aac": "aave", "aat": "aave"}
W = [(1, "现在", "Now"), (30, "近 30 天", "30 days"), (90, "近 90 天", "90 days"), (365, "近 1 年", "1 year")]


def logo(k):
    f = LOGO.get(k, k)
    try:
        with open(os.path.join(B.ROOT, "assets", "stb", f + ".webp"), "rb") as h:
            return f'<img src="/assets/stb/{f}.webp?v={hashlib.md5(h.read()).hexdigest()[:6]}" alt="" width="32" height="32">'
    except OSError:
        return "<s></s>"


def one(v):
    """One decimal, rounded as the page's script rounds, so 4.25 is 4.3 in both."""
    return str(Decimal(v).quantize(Decimal("0.1"), ROUND_HALF_UP))


def two(v):
    return str(Decimal(str(v)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def mean(q, w):
    """[interest, rewards] averaged over the last w days, or None when the pool is younger than that."""
    if w == 1:   # so that the two add up to the total shown
        return [round(q["apy"] - q["rew"], 2), q["rew"]]
    b, r = q["b"][-w:], q["r"][-w:]
    return None if None in b else [round(sum(b) / w, 2), round(sum(r) / w, 2)]


def members(D):
    """Coinbase One: a pool like the others, its rate worked out day by day from the high-yield vault's."""
    q, day0 = D["p"]["cbh"], dt.date(1970, 1, 1) + dt.timedelta(days=D["first"])
    n = len(q["b"])

    def calm(i):
        """Interest and rewards. Coinbase's figure does not follow a jump of a single day: when either is more than
        half a point off, the middle of three days for both."""
        v = [[a[k] for k in range(max(0, i - 2), i + 1) if a[k] is not None] for a in (q["b"], q["r"])]
        m = [statistics.median(a) for a in v]
        return m if any(abs(a[-1] - z) > .5 for a, z in zip(v, m)) else [a[-1] for a in v]
    b, r = [None] * n, [None] * n
    for i in range(n):
        if q["b"][i] is not None and day0 + dt.timedelta(days=i) >= BOOST:
            x, r[i] = calm(i)
            b[i] = round((math.exp(x / (1 - FEE) / 100 + r[i] / 100) - 1) * 100 - r[i], 2)
    return dict(apy=round(b[-1] + r[-1], 2), base=b[-1], rew=r[-1], tvl=q["tvl"], b=b, r=r)


def header(zh):
    T = lambda a, b: a if zh else b  # noqa: E731
    return f'<div class="h"><span>{T("平台，币种", "Where, and the coin")}</span><span></span><span>{T("年化", "A year")}</span><span>{T("利息 + 奖励", "Interest + rewards")}</span><span>{T("一年约赚", "Earned in a year")}</span><span>{T("90 天里最低", "90-day low")}</span><span>{T("资金规模", "Money in it")}</span><span>{T("怎么取出", "Getting out")}</span></div>'


def tbill(v, full, zh):
    T = lambda a, b: a if zh else b  # noqa: E731
    return (f'<div class="ref" data-k="tb"><span class="nm"><s>T</s><b>{T("美国短期国债", "US Treasury bills")}</b><small>{T("对照：国债基金 BIL 近一年", "For comparison: the BIL fund, past year")}</small></span>'
            f'<i class="br"><u style="width:{v / full * 100:.1f}%"></u></i><b class="t">{two(v)}%</b><span class="y"></span><span class="m" data-l="{T("一年约 ", "A year: ")}">${v * 100:,.0f}</span><span class="g"></span><span class="q"></span><span class="x">{T("随时卖出", "Sell any trading day")}</span></div>')


def row(k, q, zh, full, low, href="", own=False):
    """One product in the ranking. href: its own page, left out on that page itself, where the row is marked."""
    T = lambda a, b: a if zh else b  # noqa: E731
    _n, coin, grp, who, out = R[k]
    if k == "cbo":
        who = ("按链上数据推算", "Estimated from chain data")
    n = f'<a href="{href}">{T(*_n)}</a>' if href else T(*_n)
    return (f'<div data-k="{k}" data-g="{grp}"{" class=own" if own else ""}><span class="nm">{logo(k)}<b>{n}</b><em>{coin}</em><small>{T(*who)}</small></span>'
            f'<i class="br"><u style="width:{(q["apy"] - q["rew"]) / full * 100:.1f}%"></u><u class="w" style="width:{q["rew"] / full * 100:.1f}%"></u></i><b class="t">{two(q["apy"])}%</b>'
            f'<span class="y">{f"{one(q["base"])} + {one(q["rew"])}" if q["rew"] >= .05 else ""}</span><span class="m" data-l="{T("一年约 ", "A year: ")}">${q["apy"] * 100:,.0f}</span><span class="g">{one(low)}%</span><span class="q">{T("同一个金库", "Same vault") if k == "cbo" else B.usd(q["tvl"], zh)}</span><span class="x">{T(*out)}</span></div>')


def pack(D, P, tb, on, zh, name=""):
    """What btc.js needs to redraw the ranking and the history."""
    T = lambda a, b: a if zh else b  # noqa: E731
    when = dt.datetime.strptime(D["updated"], "%Y-%m-%dT%H:%MZ")

    def hist(q):
        a = next(i for i, v in enumerate(q["b"]) if v is not None)   # a day missing later on stays a gap
        return [None if b is None else round(b + (r or 0), 2) for b, r in zip(q["b"][a:], q["r"][a:])]
    return dict(first=(dt.date(1970, 1, 1) + dt.timedelta(days=D["first"])).isoformat(), n=len(next(iter(P.values()))["b"]), at=T(f"北京时间 {when + dt.timedelta(hours=8):%m-%d %H:%M}", f"{when:%b %d, %H:%M} UTC"), tb=tb and round(tb, 2), on=on, nm=name,
                p={k: dict(n=T(*R[k][0]), c=R[k][1], g=R[k][2], a={w: mean(q, w) for w, _a, _b in W}, h=hist(q)) for k, q in P.items()})


def page(lang, D):
    zh = lang == "zh"
    T = lambda a, b: a if zh else b  # noqa: E731
    p = "/zh" if zh else ""
    P = {k: D["p"][k] for k in R if k in D["p"]}
    tb = gen_arb.cash()
    when = dt.datetime.strptime(D["updated"], "%Y-%m-%dT%H:%MZ")
    bj = when + dt.timedelta(hours=8)
    rh, cb = P["rh"], P["cbh"]
    me = P["cbo"] = members(D)
    nm = {k: T(*R[k][0]) for k in P}
    low = {k: min(b + r for b, r in list(zip(q["b"], q["r"]))[-90:] if b is not None) for k, q in P.items()}
    part = lambda q, a, z: T(f"，其中 {one(q['rew'])}% 是平台奖励", f", {one(q['rew'])} points of it {z}") if q["rew"] >= .05 else ""  # noqa: E731
    st = T(f"把美元稳定币借出去赚利息。Robinhood 的 USDG 现在年化 {two(rh['apy'])}%{part(rh, 0, '')}；Coinbase 的 USDC 高收益档 {two(cb['apy'])}%{part(cb, 0, '')}，Coinbase One 会员约 {two(me['apy'])}%。奖励随时可能停，只算利息分别是 {one(rh['base'])}% 和 {one(cb['base'])}%"
           + (f"，美国短期国债近一年是 {one(tb)}%。" if tb else "。"),
           f"Lend out dollar stablecoins and earn interest. USDG on Robinhood pays {two(rh['apy'])}% a year now{part(rh, 0, 'rewards')}; Coinbase's high-yield USDC pays {two(cb['apy'])}%{part(cb, 0, 'rewards')}, and about {two(me['apy'])}% for Coinbase One members. Rewards can stop at any time. Interest alone is {one(rh['base'])}% and {one(cb['base'])}%"
           + (f", against {one(tb)}% from US Treasury bills over the past year." if tb else "."))
    H = B.tabs("/btc/arbitrage.html", zh) + B.subtabs(PATH, zh)
    H += (f'<header class="ph"><div><h1>{T("稳定币收益", "Stablecoin yields")}</h1><p class="sub">{st}</p></div>'
          f'<div class="pf"><b class="n">{two(rh["apy"])}%</b><small>{T("Robinhood USDG，现在年化", "USDG on Robinhood, a year")}</small></div></header>')

    # ---- ranking: drawn here for readers without scripts, kept up to date by btc.js
    full = max(q["apy"] for q in P.values())
    rows = [(q["apy"], k) for k, q in P.items()] + ([(tb, "tb")] if tb else [])
    L = ""
    for v, k in sorted(rows, reverse=True):
        L += tbill(tb, full, zh) if k == "tb" else row(k, P[k], zh, full, low[k], p + gen_stable_pages.url(gen_stable_pages.OF[k]))
    H += (f'<section class="dk"><h2 data-s="syr" data-at="syb">{T("放在哪里，一年赚多少", "Where to keep it, and what a year pays")}</h2>'
          f'<div class="cts ain dki" style="margin-top:16px">{B.seg("sya", [(w, T(a, z)) for w, a, z in W])}{B.seg("syg", [("", T("全部", "All")), ("a", T("App 里买", "In an app")), ("c", T("链上自己操作", "On chain"))])}'
          f'<label>{T("存入", "Put in")}<input id="syi" type="number" inputmode="numeric" min="0" step="1000" value="10000"><span>{T("美元", "USD")}</span></label><span class="r" id="syb"></span></div>'
          f'<div class="lg"><span><i style="background:#a684e6"></i>{T("利息", "Interest")}</span><span><i style="background:#f2b56b"></i>{T("平台奖励，随时可能停", "Rewards, which can stop")}</span></div>'
          f'<div class="sy" id="syl">{header(zh)}{L}</div></section>')

    # ---- history
    on = [k for k in ("rh", "cbh", "sky", "aac") if k in P]
    H += (f'<section class="dk" style="padding-top:0"><h2 data-s="syh" data-at="syhb">{T("利率稳不稳", "How steady the rates are")}</h2><p class="sub">{T("7 天平均，点名字换，最多同时看四个。", "Seven-day averages. Tap a name to swap it in, up to four at once.")}</p>'
          f'<div class="cts" style="margin-top:16px">{B.seg("syw", [("90", T("90 天", "90 days")), ("365", T("1 年", "1 year"))])}{f'<span class="syt">{T("美国短期国债", "US T-bills")} {one(tb)}%</span>' if tb else ""}<span class="r" id="syhb"></span></div>'
          f'<div class="syk" id="syk">' + "".join(f'<button type="button" data-k="{k}" aria-pressed="{"true" if k in on else "false"}"><i></i>{nm[k]}{"" if R[k][1] in nm[k] else " " + R[k][1]}</button>' for k in P)
          + f'</div><svg class="ch" id="syc" role="img" style="height:360px" aria-label="{T("各产品年化收益走势", "Yield over time by product")}"></svg></section>')

    # ---- where it comes from
    rg = lambda ks: (lambda v: f"{one(min(v))}%" if max(v) - min(v) < .05 else T(f"{one(min(v))}%～{one(max(v))}%", f"{min(v):.1f}–{one(max(v))}%"))([P[k]["base"] for k in ks if k in P])  # noqa: E731
    K = [(rg(["cbp", "aac", "aat", "jup"]), T("借给炒币的人", "Lent to crypto traders"), T("Coinbase 稳健档、Aave、Jupiter。借款人主要押比特币、以太坊、SOL 等币，借走稳定币。行情热、借的人多，利息才高。", "Coinbase's standard vault, Aave, Jupiter. Borrowers mostly pledge bitcoin, ether, SOL and other coins and take stablecoins. Interest rises when markets are hot and many borrow.")),
         (rg(["rh", "cbh"]), T("借给押收益代币的人", "Lent against yield-bearing dollars"), T("Robinhood、Coinbase 高收益档。借款人主要押 USDe 和私募信贷代币，不是比特币。他们借便宜的钱去赚利差，这些代币一脱钩，存款人就会受影响。", "Robinhood and Coinbase's high-yield vault. Borrowers mostly pledge USDe and private-credit tokens, not bitcoin, to earn the difference in rates. If one of those tokens loses its peg, lenders are hit.")),
         (rg(["map", "mapg"]), T("借给机构", "Lent to institutions"), T("Maple。借给做市商和交易公司，利息比较稳，但取钱要排队，机构还不上就会亏本金。", "Maple. Loans to market makers and trading firms. Steadier interest, but withdrawals queue, and a failed borrower costs principal.")),
         (rg(["ena"]), T("赚合约资金费", "Funding on futures"), T("Ethena。持有现货，同时做空等量合约，和资金费率套利是同一件事。资金费转负时收益会掉。", "Ethena. It holds coins and shorts the same amount of futures, which is the funding-rate trade. Yields drop when funding turns negative.")),
         (rg(["sky", "spt"]), T("协议定的利率", "A rate the protocol sets"), T("Sky、Spark。由协议投票定，钱投在国债和贷款里，变动少，跟着美国利率走。", "Sky, Spark. Set by a vote and earned on Treasuries and loans. It moves seldom and tends to follow US rates."))]
    K += [(rg(["kra", "krb", "kro"]), T("几个协议搭配", "A mix of protocols"), T("Kraken。风险管理方把钱分到几个借贷协议，再抽走一部分收益。这三个金库的记录才几周。" if sum(v is not None for v in P["kra"]["b"]) < 60 else "Kraken。风险管理方把钱分到几个借贷协议，再抽走一部分收益。", "Kraken. A risk manager spreads the money over several lending protocols and a share of the earnings goes in fees."))] if "kra" in P else []
    K += [(f"{one(rh['rew'])}%", T("平台贴的奖励", "Rewards on top"), T(f"Robinhood 现在这部分占收益的 {rh['rew'] / rh['apy'] * 100:.0f}%，Coinbase 高收益档占 {cb['rew'] / cb['apy'] * 100:.0f}%。这是推广费，不是借款人付的，说停就停。", f"Now {rh['rew'] / rh['apy'] * 100:.0f}% of what Robinhood pays and {cb['rew'] / cb['apy'] * 100:.0f}% of Coinbase's high-yield option. It is a promotion, not interest from borrowers, and it can end without notice."))]
    H += f'<section class="dk" style="padding-top:0"><h2>{T("利息是谁付的", "Who pays the interest")}</h2><div class="fl syf">' + "".join(f'<div><small>{h}</small><b>{v}</b><p>{t}</p></div>' for v, h, t in K) + "</div></section>"

    X = [(T("不是存款", "Not a deposit"), T("没有存款保险，也没有证券账户保护。Robinhood 自己写明，利率可能降到零，借贷亏损不在它买的保险范围内。", "No deposit insurance and no brokerage protection. Robinhood itself says the rate can drop to zero and that its insurance does not cover lending losses.")),
         (T("可能取不出来", "The exit can close"), T("钱借出去了，金库里通常只留一小部分现金。大家同时要取，就得等借款人还钱。", "The money is out on loan and a vault usually keeps only a small part in cash. If everyone asks at once, you wait for borrowers to repay.")),
         (T("币价和代码", "The coin and the code"), T("稳定币可能跌破 1 美元，抵押品暴跌时可能来不及清算，合约也可能被攻击。任何一样出事，亏的是本金，不是利息。", "A stablecoin can slip below a dollar, collateral can fall faster than it is sold, and contracts can be hacked. Any of these costs principal, not just interest."))]
    H += f'<section class="dk" style="padding-top:0"><h2>{T("多出来的收益，换的是这些风险", "What the extra yield is paid for")}</h2><div class="fl">' + "".join(f'<div><b class="tt">{a}</b><p>{t}</p></div>' for a, t in X) + "</div></section>"

    qas = [(T("稳定币质押和理财是一回事吗？", "Is this staking?"), T("大家常叫质押，其实多数是放贷：你把稳定币存进金库，金库借给别人收利息。真正的质押是锁住以太坊这类币去维护网络，稳定币没有这个功能。", "It is often called staking, but most of it is lending: your coins go into a vault that lends them out. Real staking locks a coin such as ether to run its network, which stablecoins cannot do.")),
           (T("为什么和 App 里看到的数字不一样？", "Why does my app show another number?"), T(f"这里的数从链上金库读，每隔几小时更新，已扣掉金库的管理费。Coinbase 高收益档链上现在是 {two(cb['apy'])}%。Coinbase One 会员拿得更多，这部分不在链上，我们自己推算：不扣金库 25% 的管理费，加上奖励，再按复利算，现在约 {two(me['apy'])}%。拿 2026 年 11 月以来 Coinbase 官网标过的数对过，多数日子相差 0.1～0.2 个百分点，利率突然跳动的那天会差得更多。会员费没有算进去。以 App 里显示的为准。", f"These figures are read from the vaults on chain every few hours, after the vault's fee. Coinbase's high-yield option is at {two(cb['apy'])}% there. Coinbase One members get more, which is not on chain, so we work it out: interest before the vault's 25% fee, plus rewards, compounded, now about {two(me['apy'])}%. Against the figures on Coinbase's own site since November 2026 it is within 0.1 to 0.2 points on most days, and further off on a day the rate jumps. The membership fee is not deducted. Go by what your app shows.")),
           (T("USDG 是什么？", "What is USDG?"), T("Paxos 发行的美元稳定币，和 USDC 一样，目标是 1 枚等于 1 美元。Robinhood、Kraken 等公司一起推广，所以给的奖励比较多。", "A dollar stablecoin issued by Paxos and meant, like USDC, to stay at one dollar. Robinhood, Kraken and others promote it together, which is why rewards on it are generous.")),
           (T("为什么没有币安、OKX、Bybit 的理财？", "Why are Binance, OKX and Bybit missing?"), T("它们的高利率一般只给前几百美元，超出部分低得多，而且没有可以公开引用的自动数据。放一个过时的数，不如不放。", "Their headline rates usually cover only the first few hundred dollars, with far less above that, and there is no automatic source open to republishing. An outdated number is worse than none.")),
           (T("一年约赚怎么算？", "How is a year's money worked out?"), T("存入金额乘以年化，假设利率一年不变，不算转账费、换币费和税。平均数是把那段时间每天的年化加起来除以天数，开张不到那么久的显示横线。", "The amount times the yearly rate, as if it held for a year, before transfer costs, conversion fees and tax. Averages add up each day's rate and divide by the days; a dash means the product is younger than that."))]
    H += B.faq(T("常见问题", "Questions"), qas)
    H += (f'<section style="padding-top:0"><p class="nt">{T(f"利率和规模来自 DefiLlama，更新于北京时间 {bj:%Y-%m-%d %H:%M}，每隔几小时一次。Coinbase One 会员一行是推算值。利率随时变动，过去的数不代表以后。仅供参考，不构成投资建议。", f"Rates and sizes from DefiLlama, updated {when:%Y-%m-%d %H:%M} UTC, every few hours. The Coinbase One row is an estimate. Rates change at any time and past figures do not predict future ones. For reference only, not investment advice.")}</p>'
          f'<p class="lk"><a class="go" href="{p}/btc/arbitrage.html">{T("资金费率套利", "Funding-rate arbitrage")}</a><a class="go" href="{p}/defi/">{T("更多 DeFi 收益", "More DeFi yields")}</a><a class="go" href="{p}/returns/">{T("大类资产排行", "Returns by asset")}</a></p></section>')

    data = dict(stable=pack(D, P, tb, on, zh))
    title = T("稳定币收益率对比：Coinbase、Robinhood、Kraken、Aave 的 USDC 和 USDG 年化 | 珍兴资本", "Stablecoin Yields Compared: Coinbase USDC, Robinhood USDG, Kraken, Aave | ZX Capital")
    desc = T(f"稳定币放在哪里利息高：Robinhood USDG 年化 {two(rh['apy'])}%，Coinbase USDC {two(cb['apy'])}%（会员约 {two(me['apy'])}%），还有 Kraken、Aave、Sky、Ethena。利息和奖励分开列，自动更新。",
             f"USDG on Robinhood pays {two(rh['apy'])}%, USDC on Coinbase {two(cb['apy'])}% (members about {two(me['apy'])}%), plus Kraken, Aave, Sky, Ethena. Interest and rewards apart, auto-updated.")
    return B.write(lang, p + PATH, title, desc, T("稳定币收益", "Stablecoin yields"), H, data, qas, D["updated"][:10])


def main():
    B.g.OUT = B.ROOT
    D = B.read("stable.json")
    print("wrote", *[page(lang, D) for lang in ("en", "zh")])
    gen_stable_pages.main()


if __name__ == "__main__":
    main()
