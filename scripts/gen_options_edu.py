"""Options strategy guide: /calculator/options/ and /zh/calculator/options/.

    python scripts/gen_options_edu.py

Text lives in content/options_edu.json (hand-written, with sources). Every
number on the page is computed from one set of example inputs: stock at 100,
implied volatility 25%, rate 4%, near options 30 days, far 90 days, long-dated
365 days, priced with Black-Scholes (no dividends). This file works out the
table and the small pictures; assets/zx/strat.js repeats the same sums in the
browser for whatever the reader sets, so change bs() and analyse() in both.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_options_edu"]
import zx_ui  # noqa: E402
from calc_kit import DOMAIN, Kit, esc  # noqa: E402
sys.argv = _argv
g = zx_ui.g

S0, VOL, R = 100.0, 0.25, 0.04
DAYS = {"n": 30, "f": 90, "y": 365}
MID = 15  # days elapsed for the second curve
XS = [70 + i * 0.5 for i in range(121)]

# what the reader thinks the price will do, in the order the picker shows it
VIEW = [("up", "觉得会涨", "It will rise"), ("flat_up", "觉得不会跌", "It won't fall"), ("flat", "觉得不怎么动", "It will sit still"),
        ("big", "觉得会大动，不知道方向", "A big move, either way"), ("flat_down", "觉得不会涨", "It won't rise"), ("down", "觉得会跌", "It will fall")]
LEVEL = {1: ("新手", "Beginner"), 2: ("进阶", "Intermediate"), 3: ("熟练", "Experienced"), 4: ("高级", "Advanced")}
IVP = {"low": ("波动率低的时候开", "Open when volatility is low"), "high": ("波动率高的时候开", "Open when volatility is high"), "any": ("波动率影响不大", "Volatility matters little")}


def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def npdf(x):
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def bs(kind, s, k, t, vol=VOL):
    """price, delta, theta per day, vega per vol point."""
    if kind == "S":
        return s, 1.0, 0.0, 0.0
    if t <= 1e-9:
        v = max(0.0, s - k) if kind == "C" else max(0.0, k - s)
        d = (1.0 if s > k else 0.0) if kind == "C" else (-1.0 if s < k else 0.0)
        return v, d, 0.0, 0.0
    sq = vol * math.sqrt(t)
    d1 = (math.log(s / k) + (R + vol * vol / 2) * t) / sq
    d2 = d1 - sq
    disc = k * math.exp(-R * t)
    vega = s * npdf(d1) * math.sqrt(t) / 100
    if kind == "C":
        p = s * ncdf(d1) - disc * ncdf(d2)
        th = -s * npdf(d1) * vol / (2 * math.sqrt(t)) - R * disc * ncdf(d2)
        return p, ncdf(d1), th / 365, vega
    p = disc * ncdf(-d2) - s * ncdf(-d1)
    th = -s * npdf(d1) * vol / (2 * math.sqrt(t)) + R * disc * ncdf(-d2)
    return p, ncdf(d1) - 1, th / 365, vega


def legs_of(st):
    out = []
    for lg in st["legs"]:
        kind, q, k = lg[0], lg[1], float(lg[2])
        out.append((kind, q, k, DAYS[lg[3] if len(lg) > 3 else "n"]))
    return out


def value(legs, s, elapsed):
    return sum(q * bs(kind, s, k, max(0, d - elapsed) / 365)[0] for kind, q, k, d in legs)


def analyse(st):
    legs = legs_of(st)
    entry = []
    for kind, q, k, d in legs:
        p = S0 if kind == "S" else bs(kind, S0, k, d / 365)[0]
        entry.append(p)
    cost = sum(q * p for (kind, q, k, d), p in zip(legs, entry))  # >0 debit, <0 credit
    opt_cost = sum(q * p for (kind, q, k, d), p in zip(legs, entry) if kind != "S")
    greeks = [0.0, 0.0, 0.0]
    for kind, q, k, d in legs:
        _, de, th, ve = bs(kind, S0, k, d / 365)
        greeks = [greeks[0] + q * de, greeks[1] + q * th, greeks[2] + q * ve]
    near = DAYS["n"]
    pl = lambda s, e: value(legs, s, e) - cost  # noqa: E731
    exp = [pl(x, near) for x in XS]
    mid = [pl(x, MID) for x in XS]
    # wide grid for maxima, breakevens and probability of profit
    wide = [0.5 + i * 0.25 for i in range(1200)]
    pw = [pl(s, near) for s in wide]
    slope_hi = (pl(600, near) - pl(500, near)) / 100
    hi = "inf" if slope_hi > 0.3 else max(pw)
    lo = "-inf" if slope_hi < -0.3 else min(min(pw), pl(1e-6, near))
    bes = []
    for i in range(1, len(wide)):
        a, b = pw[i - 1], pw[i]
        if (a < 0 <= b) or (a >= 0 > b):
            if abs(b - a) > 1e-12:
                bes.append(wide[i - 1] + (wide[i] - wide[i - 1]) * (-a) / (b - a))
    # risk-neutral lognormal at the near expiry
    t = near / 365
    mu, sd = math.log(S0) + (R - VOL * VOL / 2) * t, VOL * math.sqrt(t)
    pop, n = 0.0, 4000
    for i in range(n):
        z = -5 + 10 * (i + 0.5) / n
        if pl(math.exp(mu + sd * z), near) > 1e-9:
            pop += npdf(z) * 10 / n
    return dict(legs=legs, entry=entry, cost=cost, opt_cost=opt_cost, greeks=greeks, exp=exp, mid=mid,
                hi=hi, lo=lo, bes=[round(b, 2) for b in bes], pop=pop)


def usd(v):
    return f"${abs(v) * 100:,.0f}"


def mini(st, a):
    """The payoff at expiry as a small picture: sky where it pays, amber where it costs."""
    W, H = 64, 30
    lo, hi = min(min(a["exp"]), 0), max(max(a["exp"]), 0)
    y = lambda v: 2 + (hi - v) / (hi - lo) * (H - 4)  # noqa: E731
    P = list(zip(range(0, 121, 2), a["exp"][::2]))
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")  # noqa: E731
    area = lambda fn: f"M0 {f(y(0))}" + "".join(f"L{f(i / 120 * W)} {f(y(fn(v, 0)))}" for i, v in P) + f"L{W} {f(y(0))}Z"  # noqa: E731
    return (f'<svg viewBox="0 0 {W} {H}" aria-hidden="true"><path class="g" d="{area(max)}"/><path class="l" d="{area(min)}"/>'
            f'<path class="k" d="M' + "L".join(f"{f(i / 120 * W)} {f(y(v))}" for i, v in P) + '"/></svg>')


def text(k, st, a):
    zh, T = k.zh, k.T
    legs = []
    for (kind, q, kk, d), p in zip(a["legs"], a["entry"]):
        if kind == "S":
            legs.append(T(f"买 100 股，每股 ${S0:.0f}", f"Buy 100 shares at ${S0:.0f}"))
            continue
        nm = T("看涨", "call") if kind == "C" else T("看跌", "put")
        n = abs(q)
        legs.append(T(f"{'买' if q > 0 else '卖'} {n} 张 {kk:g} {nm}，{d} 天到期，每张 {usd(p)}", f"{'Buy' if q > 0 else 'Sell'} {('', 'one', 'two')[n]} {kk:g} {nm}{'s' if n > 1 else ''}, {d} days, {usd(p)}{' each' if n > 1 else ''}"))
    li = lambda key: "".join(f"<li>{esc(x)}</li>" for x in st[key + ("_zh" if zh else "_en")])  # noqa: E731
    return (f'<article id="x_{st["id"]}" hidden><h3 class="nm">{esc(st["zh"] if zh else st["en"])}</h3><div><h4>{T("什么时候用", "When to use it")}</h4><p>{esc(st["when_zh" if zh else "when_en"])}</p></div>'
            f'<div><h4>{T("怎么下单", "The order")}</h4><ul>{"".join(f"<li>{x}</li>" for x in legs)}</ul></div>'
            f'<div class="p"><h4>{T("优点", "For")}</h4><ul>{li("pro")}</ul></div><div class="c"><h4>{T("缺点", "Against")}</h4><ul>{li("con")}</ul></div></article>')


def basics_art(k):
    """One drawing for each of the five basics, on the light background."""
    zh, T = k.zh, k.T
    V, B, A, I, M = "#7a4fd0", "#1f86a8", "#c4711a", "#15162f", "#8f8ac0"
    t = lambda x, y, s, c=I, a="start": f'<text x="{x}" y="{y}" text-anchor="{a}" style="fill:{c}">{s}</text>'  # noqa: E731
    svg = lambda b: f'<svg viewBox="0 0 240 110" aria-hidden="true">{b}</svg>'  # noqa: E731
    line = lambda p, c, w=3: f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in p)}" style="fill:none;stroke:{c};stroke-width:{w};stroke-linejoin:round"/>'  # noqa: E731
    base = f'<path d="M0 74H240" style="stroke:{M};stroke-width:1.5"/>'
    one = svg(base + f'<path d="M150 74L240 8V74Z" style="fill:{B};fill-opacity:.25"/><path d="M0 74V90H128L150 74Z" style="fill:{A};fill-opacity:.25"/>' + line([(0, 90), (128, 90), (240, 8)], I)
              + t(6, 106, T("最多亏权利金", "At most the premium"), A) + t(206, 24, T("涨得越多赚越多", "More as it climbs"), B, "end"))
    pts = []
    for d in range(120, -1, -4):
        p = bs("C", 105, 100, d / 365)[0]
        pts.append((240 - d * 2, 100 - p * 8))
    two = svg(f'<path d="M{"L".join(f"{x} {y:.1f}" for x, y in pts)}L240 60H0Z" style="fill:{V}"/><path d="M0 60H240V100H0Z" style="fill:{B}"/>' + t(10, 86, T("内在价值", "Intrinsic value"), "#fff") + t(10, 50, T("时间价值", "Time value"), "#fff")
              + t(238, 28, T("到期归零", "Gone at expiry"), I, "end"))
    s = [(x, 100 - ncdf((math.log((60 + x / 3) / 100) + .03 * .25) / (VOL * math.sqrt(.25))) * 88) for x in range(0, 241, 6)]
    three = svg(f'<path d="M0 100H240M0 56H240M0 12H240" style="stroke:#cbc5ec"/>' + line(s, V) + f'<circle cx="120" cy="{s[20][1]:.1f}" r="6" style="fill:{I}"/>' + t(132, 72, T("平值 Delta 约 0.5", "About 0.5")) + t(2, 26, "Delta 1") + t(238, 96, T("股价越高", "Higher price"), I, "end") )
    four = svg(base.replace("74", "56") + line([(0, 68), (128, 68), (218, 4)], B) + line([(0, 44), (128, 44), (218, 108)], A) + t(4, 84, T("买方", "Buyer"), B) + t(4, 36, T("卖方", "Seller"), A) + t(222, 60, "", I))
    cols = ["#b9b2e2", "#9c86dc", V, "#4a2a9a"]
    names = T(["备兑、担保卖沽", "买入期权", "价差", "裸卖"], ["Covered", "Buying", "Spreads", "Naked"])
    five = svg("".join(f'<rect x="{i * 60}" y="{84 - i * 22}" width="57" height="{26 + i * 22}" rx="3" style="fill:{cols[i]}"/>' + t(i * 60 + 28, 78 - i * 22, n if zh and len(n) < 5 or not zh else n[:2], I, "middle") + f'<text x="{i * 60 + 28}" y="103" text-anchor="middle" style="fill:#fff;font-weight:800">{i + 1}</text>' for i, n in enumerate(names)))
    return [one, two, three, four, five]


def page(lang, C, A):
    k = Kit(lang, "options/")
    zh, T, ST = k.zh, k.T, C["strategies"]
    nm = lambda st: st["zh"] if zh else st["en"]  # noqa: E731
    n = len(ST)
    title = T("期权策略", "Options strategies")
    desc = T(f"{n} 种期权策略的盈亏图：拖动天数和波动率看赚亏怎么变，每种都写明适合什么行情、怎么下单、优点和缺点。", f"Payoff charts for {n} options strategies. Move the days and the volatility to see profit and loss change; each comes with when to use it, the order, and the case for and against.")
    order = [st for v, _, _ in VIEW for st in ST if st["view"] == v]
    pick = "".join(f'<div role="group" aria-label="{T(z, e)}"><h3>{T(z, e)}</h3>' + "".join(f'<button type="button" data-i="{st["id"]}">{mini(st, A[st["id"]])}<span>{esc(nm(st).replace("（收权利金）", "，收钱").replace(" (credit)", ", credit").replace("Diagonal (poor man's covered call)", "Poor man's covered call").replace("对角价差（穷人的备兑）", "穷人的备兑"))}</span></button>' for st in ST if st["view"] == v) + "</div>" for v, z, e in VIEW)
    sel = f'<select id="s" hidden aria-label="{T("策略", "Strategy")}">' + "".join(f'<option value="{st["id"]}"{" selected" if st["id"] == "covered_call" else ""}>{esc(nm(st))}</option>' for st in order) + "</select>"
    kn = lambda i, z, e, v, u, col, rng: k.knob(T(z, e), k.num(i, T(z, e), v, u), i, col, rng)  # noqa: E731
    work = (f'<div class="st-w">{sel}<nav class="st-n" id="pick" aria-label="{T("选策略", "Pick a strategy")}">{pick}</nav><div class="st-o"><div class="st-h"><div><h2 id="nm"></h2><p id="how"></p></div><span id="b_main"></span></div>'
            f'<p class="st-b" id="be"></p>{k.chart("ch", T("到期盈亏图", "Payoff chart"))}<div class="st-k">'
            + kn("d", "过了几天", "Days held", MID, T("天", "d"), "#9b72e8", (0, DAYS["n"], 1)) + kn("iv", "开仓时的波动率", "Volatility when opened", int(VOL * 100), "%", "#2b9fc4", (10, 80, 1))
            + kn("dv", "之后波动率变化", "Change in volatility since", 0, T("点", "pts"), "#f2b56b", (-20, 40, 1)) + f'</div><div class="stx" id="st"></div><p class="st-g" id="gr"></p><div class="st-x">{"".join(text(k, st, A[st["id"]]) for st in ST)}</div></div></div>')
    rows = ""
    for st in sorted(ST, key=lambda q: -A[q["id"]]["pop"]):
        a = A[st["id"]]
        c, stock = a["opt_cost"], any(kd == "S" for kd, *_ in a["legs"])
        op = T("付 ", "Pay ") + usd(c) if c > 0 else T("收 ", "Get ") + usd(c)
        inf = T("没有上限", "No limit")
        rows += (f'<tr data-i="{st["id"]}"><td><button type="button">{esc(nm(st))}</button></td><td class="o">{T(*LEVEL[st["lv"]])}</td><td>{T("持股，", "Shares, ") if stock else ""}{op.lower() if stock and not zh else op}</td>'
                 f'<td>{inf if a["hi"] == "inf" else usd(a["hi"])}</td><td>{inf if a["lo"] == "-inf" else usd(a["lo"])}</td><td class="q" style="--w:{a["pop"] * 100:.0f}%"><i></i>{a["pop"] * 100:.0f}%</td></tr>')
    table = (f'<div class="st-t"><table class="tb"><thead><tr><th>{T("策略", "Strategy")}</th><th class="o">{T("适合", "Level")}</th><th>{T("开仓", "Opening")}</th><th>{T("最多赚", "Most it makes")}</th><th>{T("最多亏", "Most it loses")}</th><th>{T("盈利概率", "Chance of profit")}</th></tr></thead><tbody>{rows}</tbody></table></div>')
    odds = k.sec("od", k.chart("od", T("盈利概率和最多能赚多少", "Chance of profit against the most it can make")) + table)
    bas = "".join(f'<div>{art}<h3>{esc(b[0 if zh else 1])}</h3><p>{esc(b[2 if zh else 3].replace("下方每个策略都按示例参数算出了组合的 Delta、Theta 和 Vega。", "").replace(" Each strategy below shows the position" + chr(39) + "s delta, theta and vega at the example settings.", ""))}</p></div>' for b, art in zip(C["basics"], basics_art(k)))
    basics = f'<section class="light"><h2>{T("先懂这五件事", "Five things to know first")}</h2><div class="st-5">{bas}</div></section>'
    pts = []
    for st in ST:
        a = A[st["id"]]
        r = None if a["hi"] == "inf" or a["lo"] == "-inf" else round(a["hi"] / -a["lo"] * 100, 2)
        pts.append(dict(i=st["id"], n=nm(st), h=st["how_zh" if zh else "how_en"], g=T(*LEVEL[st["lv"]]) + T("，", ". ") + T(*IVP[st["iv"]]), l=[[kd, q, kk, d] for kd, q, kk, d in a["legs"]], p=round(a["pop"], 4), r=r,
                        e="hi" if a["hi"] == "inf" else "lo" if a["lo"] == "-inf" else "", c=1 if a["opt_cost"] > 0 else 0))
    best = max(ST, key=lambda q: A[q["id"]]["pop"])
    cc, bc, ic = A["covered_call"], A["bull_call"], A["iron_condor"]
    qas = [(T("新手先学哪几种？", "Which should a beginner learn first?"),
            T("买入看涨、买入看跌、备兑看涨、现金担保卖沽、保护性看跌。它们最多两条腿，亏损都算得清楚，多数券商最低一两级权限就能做。", "Long call, long put, covered call, cash-secured put and protective put. Each has one or two parts and a loss you can work out beforehand, and most brokers allow them at the lowest levels.")),
           (T("备兑看涨怎么赚钱？", "How does a covered call make money?"),
            T(f"手里有 100 股 $100 的股票，再卖一张 105 的看涨，先收 {usd(cc['opt_cost'])}。到期股价不到 105，这笔钱就归你；涨过 105，股票按 105 卖掉，最多赚 {usd(cc['hi'])}。", f"You own 100 shares at $100 and sell one 105 call for {usd(cc['opt_cost'])}. Below 105 at expiry you keep it; above, the shares go at 105 and the most you make is {usd(cc['hi'])}.")),
           (T("为什么胜率高的策略不一定好？", "Why isn't a high chance of profit enough?"),
            T(f"{nm(best)}的盈利概率有 {A[best['id']]['pop'] * 100:.0f}%，可是{'亏损没有上限' if A[best['id']]['lo'] == '-inf' else '一次亏掉的可能抵得上很多次赚的'}。铁鹰也有 {ic['pop'] * 100:.0f}%，但最多赚 {usd(ic['hi'])}，最多亏 {usd(ic['lo'])}。", f"The {nm(best).lower()} wins {A[best['id']]['pop'] * 100:.0f}% of the time, but {'its loss has no limit' if A[best['id']]['lo'] == '-inf' else 'one loss can undo many wins'}. The iron condor wins {ic['pop'] * 100:.0f}%, makes at most {usd(ic['hi'])} and can lose {usd(ic['lo'])}.")),
           (T("价差比单买期权好在哪？", "Why a spread instead of a single option?"),
            T(f"便宜，亏得也少。单买一张 100 看涨要 {usd(A['long_call']['cost'])}，同时卖一张 110 看涨，只要 {usd(bc['cost'])}；代价是最多赚 {usd(bc['hi'])}。", f"It costs less and loses less. A 100 call alone is {usd(A['long_call']['cost'])}; selling a 110 call against it brings that to {usd(bc['cost'])}, and caps the gain at {usd(bc['hi'])}.")),
           (T("这里的价格怎么来的？", "Where do these prices come from?"),
            T(f"用 Black-Scholes 公式算的理论价，不是实时报价：股价 $100，利率 {R * 100:.0f}%，近月 {DAYS['n']} 天、远月 {DAYS['f']} 天、长期 {DAYS['y']} 天，一张合约 100 股。没算手续费、买卖价差、分红和提前行权。盈利概率假设股价按开仓时的波动率随机波动。", f"They are Black-Scholes values, not quotes: stock at $100, rate {R * 100:.0f}%, near options {DAYS['n']} days, far {DAYS['f']}, long-dated {DAYS['y']}, one contract of 100 shares. Commissions, spreads, dividends and early exercise are left out. The chance of profit assumes the price moves at random with the volatility at opening."))]
    raw = (f'<details><summary>{T("参考资料", "Sources")}</summary><p>' + "<br>".join(f'<a href="{u}" target="_blank" rel="noopener">{esc(t)}</a>' for t, u in C["sources"]) + "</p></details>"
           f'<details open><summary>{T("风险提示", "Risk")}</summary><p>' + T("期权风险很高。卖出期权的亏损可能远超收到的钱，有的策略亏损没有上限。交易前先看券商的风险揭示书，确认自己的权限和承受能力。", "Options carry high risk. Selling them can lose far more than the premium received, and some strategies have no limit to their loss. Read your broker's risk disclosure and check your approval level first.") + "</p></details>")
    ld = {"@type": "LearningResource", "name": title, "description": desc, "url": DOMAIN + k.path, "inLanguage": "zh-CN" if zh else "en", "learningResourceType": "Guide", "educationalLevel": T("入门到高级", "Beginner to advanced"),
          "dateModified": C["updated"], "author": {"@type": "Organization", "name": "ZX Capital"}, "teaches": [nm(st) for st in ST]}
    body = k.head(title, T("你觉得股价会怎么走？选一种，看它怎么赚、怎么亏。", "What do you think the price will do? Pick one and see how it wins and loses.")) + work + odds + basics
    return k.write("strat", T(f"期权策略教学：{n} 种策略盈亏图、适用行情与优缺点", f"Options strategy guide: {n} strategies with payoff charts and when to use them"), title, desc, body, dict(s=pts, r=R), qas, "sts",
                   raw=raw, ld=ld)


def main():
    g.OUT = ROOT
    C = json.load(open(os.path.join(ROOT, "content", "options_edu.json"), encoding="utf-8"))
    A = {st["id"]: analyse(st) for st in C["strategies"]}
    for st in C["strategies"]:
        a = A[st["id"]]
        print(f'{st["id"]:15s} cost {a["cost"]:+8.2f}  hi {a["hi"] if a["hi"] == "inf" else round(a["hi"], 2)!s:>8}  '
              f'lo {a["lo"] if a["lo"] == "-inf" else round(a["lo"], 2)!s:>8}  be {a["bes"]}  pop {a["pop"]:.2f}  greeks {[round(x, 3) for x in a["greeks"]]}')
    print("wrote", *[page(lang, C, A) for lang in ("zh", "en")])


if __name__ == "__main__":
    main()
