"""Options strategy guide: /calculator/options/ and /zh/calculator/options/.

    python scripts/gen_options_edu.py

Text lives in content/options_edu.json (hand-written, with sources). Every
number on the page is computed here from one set of example inputs: stock
at 100, implied volatility 25%, rate 4%, near options 30 days, far 90 days,
long-dated 365 days, priced with Black-Scholes (no dividends). The charts
show profit and loss per share at the near expiry and 15 days in.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_options_edu"]
import gen_tools as gt  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
gh, g, esc, T = gt.gh, gt.g, gt.esc, gt.T

S0, VOL, R = 100.0, 0.25, 0.04
DAYS = {"n": 30, "f": 90, "y": 365}
MID = 15  # days elapsed for the second curve
XS = [70 + i * 0.5 for i in range(121)]

VIEW = {"up": ("看涨", "Bullish"), "down": ("看跌", "Bearish"), "flat_up": ("不跌 / 小涨", "Neutral to up"),
        "flat_down": ("不涨 / 小跌", "Neutral to down"), "flat": ("区间震荡", "Range-bound"), "big": ("大涨或大跌", "Big move")}
VIEW_GROUP = {"up": "up", "flat_up": "up", "down": "down", "flat_down": "down", "flat": "flat", "big": "big"}
FILTERS = [("all", "全部", "All"), ("up", "看涨", "Bullish"), ("down", "看跌", "Bearish"),
           ("flat", "震荡", "Range-bound"), ("big", "大波动", "Big move")]
LEVEL = {1: ("新手", "Beginner"), 2: ("进阶", "Intermediate"), 3: ("熟练", "Experienced"), 4: ("高级", "Advanced")}
IVP = {"low": ("低波动率时开仓", "Open when IV is low"), "high": ("高波动率时开仓", "Open when IV is high"),
       "any": ("对波动率不敏感", "Little IV exposure")}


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


def money(v, zh):
    if v == "inf":
        return T(zh, "无上限", "Unlimited")
    if v == "-inf":
        return T(zh, "无上限", "Unlimited")
    return f"{abs(v):.2f}"


LEG_NAME = {"C": ("看涨", "call"), "P": ("看跌", "put"), "S": ("股票", "shares")}


def leg_text(zh, kind, q, k, d, p):
    if kind == "S":
        return T(zh, f"买入 100 股 @ {S0:.0f}", f"Buy 100 shares @ {S0:.0f}")
    side = T(zh, "买" if q > 0 else "卖", "Buy" if q > 0 else "Sell")
    n = abs(q)
    nm = LEG_NAME[kind][0 if zh else 1]
    return T(zh, f"{side} {n} 张 {k:g} {nm}（{d} 天）@ {p:.2f}", f"{side} {n} × {k:g} {nm} ({d}d) @ {p:.2f}")


def chart(st, a, zh):
    W, H, L, Rr, Tp, B = 560, 250, 46, 12, 14, 30
    ys = a["exp"] + a["mid"]
    lo, hi = min(ys), max(ys)
    pad = max(1.0, (hi - lo) * 0.1)
    lo, hi = min(lo - pad, -pad), max(hi + pad, pad)
    x = lambda v: L + (v - XS[0]) / (XS[-1] - XS[0]) * (W - L - Rr)  # noqa: E731
    y = lambda v: Tp + (hi - v) / (hi - lo) * (H - Tp - B)  # noqa: E731
    pts = lambda arr: " ".join(f"{x(s):.1f},{y(v):.1f}" for s, v in zip(XS, arr))  # noqa: E731
    y0 = y(0)
    # filled area between the expiry line and zero, split by sign
    area = f"M{x(XS[0]):.1f},{y0:.1f} " + " ".join(f"L{x(s):.1f},{y(v):.1f}" for s, v in zip(XS, a["exp"])) + f" L{x(XS[-1]):.1f},{y0:.1f}Z"
    cid = "oc-" + st["id"]
    h = f'<svg viewBox="0 0 {W} {H}" class="oc-svg" role="img" aria-label="{esc(T(zh, st["zh"] + " 盈亏图", st["en"] + " payoff chart"))}">'
    h += (f'<defs><clipPath id="{cid}-up"><rect x="0" y="0" width="{W}" height="{y0:.1f}"/></clipPath>'
          f'<clipPath id="{cid}-dn"><rect x="0" y="{y0:.1f}" width="{W}" height="{H - y0:.1f}"/></clipPath></defs>')
    step = nice_step(hi - lo)
    v = math.ceil(lo / step) * step
    while v <= hi:
        h += f'<line x1="{L}" x2="{W - Rr}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="oc-g"/>'
        h += f'<text x="{L - 6}" y="{y(v) + 3.5:.1f}" text-anchor="end" class="oc-t">{v:+g}</text>' if abs(v) > 1e-9 else \
             f'<text x="{L - 6}" y="{y(v) + 3.5:.1f}" text-anchor="end" class="oc-t">0</text>'
        v += step
    for s in (70, 80, 90, 100, 110, 120, 130):
        h += f'<text x="{x(s):.1f}" y="{H - 10}" text-anchor="middle" class="oc-t">{s}</text>'
    h += f'<line x1="{x(S0):.1f}" x2="{x(S0):.1f}" y1="{Tp}" y2="{H - B}" class="oc-now"/>'
    h += f'<path d="{area}" class="oc-gain" clip-path="url(#{cid}-up)"/><path d="{area}" class="oc-loss" clip-path="url(#{cid}-dn)"/>'
    h += f'<line x1="{L}" x2="{W - Rr}" y1="{y0:.1f}" y2="{y0:.1f}" class="oc-zero"/>'
    h += f'<polyline points="{pts(a["mid"])}" class="oc-mid"/><polyline points="{pts(a["exp"])}" class="oc-exp"/>'
    for b in a["bes"]:
        if XS[0] <= b <= XS[-1]:
            h += f'<circle cx="{x(b):.1f}" cy="{y0:.1f}" r="4" class="oc-be"/>'
    h += (f'<line class="oc-hx" y1="{Tp}" y2="{H - B}" visibility="hidden"/><circle class="oc-hd oc-hd1" r="4" visibility="hidden"/>'
          f'<circle class="oc-hd oc-hd2" r="4" visibility="hidden"/>'
          f'<rect class="oc-hit" x="{L}" y="{Tp}" width="{W - L - Rr}" height="{H - Tp - B}" fill="transparent"/></svg>')
    data = dict(x0=XS[0], x1=XS[-1], lo=round(lo, 3), hi=round(hi, 3), W=W, H=H, L=L, R=Rr, T=Tp, B=B,
                e=[round(v, 3) for v in a["exp"]], m=[round(v, 3) for v in a["mid"]])
    return (f'<div class="oc-chart" data-c=\'{json.dumps(data, separators=(",", ":"))}\'>{h}<div class="oc-tip"></div></div>')


def shape(st, a, zh):
    """The payoff at expiry as a small picture: the index of the page."""
    W, H = 160, 84
    lo, hi = min(min(a["exp"]), 0), max(max(a["exp"]), 0)
    y = lambda v: 6 + (hi - v) / (hi - lo) * (H - 12)  # noqa: E731
    pts = [(i / (len(XS) - 1) * W, y(v)) for i, v in enumerate(a["exp"])]
    area = f"M0,{y(0):.1f} " + " ".join(f"L{px:.1f},{py:.1f}" for px, py in pts) + f" L{W},{y(0):.1f}Z"
    i = "sh-" + st["id"]
    return (f'<a href="#{st["id"]}"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true"><defs><clipPath id="{i}u"><rect width="{W}" height="{y(0):.1f}"/></clipPath>'
            f'<clipPath id="{i}d"><rect y="{y(0):.1f}" width="{W}" height="{H}"/></clipPath></defs><path d="{area}" class="oc-gain" clip-path="url(#{i}u)"/><path d="{area}" class="oc-loss" clip-path="url(#{i}d)"/>'
            f'<line x1="0" x2="{W}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="oc-zero"/><polyline points="{" ".join(f"{px:.1f},{py:.1f}" for px, py in pts)}" class="oc-exp"/></svg>'
            f'<b>{esc(st["zh"] if zh else st["en"])}</b><small>{esc(VIEW[st["view"]][0 if zh else 1])}</small></a>')


def nice_step(span):
    raw = span / 5
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


def card(st, a, zh):
    nm = st["zh"] if zh else st["en"]
    vz = VIEW[st["view"]][0 if zh else 1]
    lv = LEVEL[st["lv"]][0 if zh else 1]
    iv = IVP[st["iv"]][0 if zh else 1]
    c = a["cost"]
    if abs(c) < 0.005:
        net = T(zh, "约为 0", "About 0")
    else:
        net = T(zh, f"{'净支出' if c > 0 else '净收入'} {abs(c):.2f}", f"{'Debit' if c > 0 else 'Credit'} {abs(c):.2f}")
    has_stock = any(k == "S" for k, *_ in a["legs"])
    if has_stock:
        net = T(zh, f"股票 100 + 期权{'净支出' if a['opt_cost'] > 0 else '净收入'} {abs(a['opt_cost']):.2f}",
                f"Shares 100 + options {'debit' if a['opt_cost'] > 0 else 'credit'} {abs(a['opt_cost']):.2f}")
    bes = " / ".join(f"{b:.2f}" for b in a["bes"]) or "–"
    de, th, ve = a["greeks"]
    stats = [
        (T(zh, "开仓", "Opening"), net),
        (T(zh, "最大收益", "Max gain"), money(a["hi"], zh)),
        (T(zh, "最大亏损", "Max loss"), money(a["lo"], zh)),
        (T(zh, "盈亏平衡", "Breakeven"), bes),
        (T(zh, "盈利概率*", "Chance of profit*"), f"{a['pop'] * 100:.0f}%"),
        ("Delta / Theta / Vega", f"{de:+.2f} / {th:+.3f} / {ve:+.3f}"),
    ]
    legs = "".join(f"<li>{esc(leg_text(zh, k, q, kk, d, p))}</li>" for (k, q, kk, d), p in zip(a["legs"], a["entry"]))
    pro = "".join(f"<li>{esc(x)}</li>" for x in st["pro_zh" if zh else "pro_en"])
    con = "".join(f"<li>{esc(x)}</li>" for x in st["con_zh" if zh else "con_en"])
    return (f'<article class="os" id="{st["id"]}" data-v="{VIEW_GROUP[st["view"]]}" data-l="{st["lv"]}">'
            f'<header class="os-h"><h3>{esc(nm)}</h3><div class="os-tags"><span class="os-tag v-{VIEW_GROUP[st["view"]]}">{esc(vz)}</span>'
            f'<span class="os-tag">{esc(lv)}</span><span class="os-tag">{esc(iv)}</span></div></header>'
            f'<p class="os-how">{esc(st["how_zh" if zh else "how_en"])}</p>'
            f'<div class="os-body"><div>{chart(st, a, zh)}'
            f'<div class="oc-leg"><span><i class="l-exp"></i>{T(zh, "到期日盈亏", "At expiry")}</span>'
            f'<span><i class="l-mid"></i>{T(zh, f"持有 {MID} 天后", f"After {MID} days")}</span>'
            f'<span><i class="l-be"></i>{T(zh, "盈亏平衡点", "Breakeven")}</span></div></div>'
            f'<div><dl class="os-st">' + "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in stats) + '</dl>'
            f'<div class="os-legs"><b>{T(zh, "示例组合", "Example position")}</b><ul>{legs}</ul></div></div></div>'
            f'<div class="os-when"><b>{T(zh, "适合什么时候、什么人", "When and for whom")}</b><p>{esc(st["when_zh" if zh else "when_en"])}</p></div>'
            f'<div class="os-pc"><div class="os-pro"><b>{T(zh, "优点", "Pros")}</b><ul>{pro}</ul></div>'
            f'<div class="os-con"><b>{T(zh, "缺点", "Cons")}</b><ul>{con}</ul></div></div></article>')


CSS = r"""
.oe-lede2{color:#94a3b8;font-size:14px;line-height:1.8;max-width:860px;margin:0 0 18px}
.oe-basics{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;margin:0 0 30px}
.oe-b{grid-column:span 2}.oe-b:nth-child(n+4){grid-column:span 3}
@media(max-width:900px){.oe-basics{grid-template-columns:1fr 1fr}.oe-b,.oe-b:nth-child(n+4){grid-column:auto}.oe-b:last-child{grid-column:1/-1}}
@media(max-width:560px){.oe-basics{grid-template-columns:1fr}}
.oe-b{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px}
.oe-b h3{font-size:15px;margin:0 0 8px;color:#f1f5f9}
.oe-b p{font-size:13.5px;line-height:1.8;color:#94a3b8;margin:0}
.oe-sec{font-size:20px;color:#f1f5f9;margin:34px 0 6px}
.oe-sub{font-size:13px;color:#64748b;margin:0 0 14px;line-height:1.7}
.oe-tw{overflow-x:auto;border:1px solid #161d2a;border-radius:14px;margin-bottom:10px}
.oe-tb{width:100%;border-collapse:collapse;font-size:13.5px;min-width:720px}
.oe-tb th{font-weight:500;color:#64748b;font-size:12px;text-align:left;padding:10px 12px;border-bottom:1px solid #161d2a;background:#0b0f16;white-space:nowrap}
.oe-tb td{padding:9px 12px;border-bottom:1px solid #121925;color:#cbd5e1;white-space:nowrap}
.oe-tb tr:last-child td{border-bottom:0}
.oe-tb td a{color:#f1f5f9;font-weight:500}
.oe-tb td a:hover{color:#00dc82}
.oe-tb .num{text-align:right;font-family:'Space Mono',monospace;font-size:12.5px}
.oe-tb .inf{color:#00dc82}.oe-tb .ninf{color:#f87171}
.oe-f{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:8px 0 18px;position:sticky;top:64px;z-index:5;background:#06080d;padding:10px 0}
@media(max-width:720px){.oe-f{position:static}.oe-f .sep{display:none}.os{scroll-margin-top:70px}}
.oe-f span{font-size:12px;color:#64748b;margin-right:2px}
.oe-f button{font:inherit;font-size:12.5px;color:#94a3b8;background:#0b0f16;border:1px solid #1c2433;border-radius:999px;padding:6px 13px;cursor:pointer}
.oe-f button:hover{color:#e2e8f0;border-color:#2a3446}
.oe-f button.on{background:#e2e8f0;color:#06080d;border-color:#e2e8f0;font-weight:600}
.oe-f .sep{width:1px;height:20px;background:#1c2433;margin:0 6px}
.oe-gh{font-size:17px;color:#f1f5f9;margin:30px 0 12px;padding-bottom:8px;border-bottom:1px solid #161d2a}
.oe-gh.hide,.os.hide{display:none}
.os{background:#0b0f16;border:1px solid #161d2a;border-radius:16px;padding:20px 22px;margin-bottom:16px;scroll-margin-top:130px}
.os-h{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
.os-h h3{font-size:18px;margin:0;color:#f1f5f9}
.os-tags{display:flex;flex-wrap:wrap;gap:6px}
.os-tag{font-size:11.5px;color:#94a3b8;border:1px solid #1c2433;border-radius:999px;padding:2px 10px;white-space:nowrap}
.os-tag.v-up{color:#00dc82;border-color:#0f3d2c}.os-tag.v-down{color:#f87171;border-color:#4a1d1d}
.os-tag.v-flat{color:#93c5fd;border-color:#1e3350}.os-tag.v-big{color:#f0a050;border-color:#4a3216}
.os-how{font-size:14px;color:#cbd5e1;margin:10px 0 12px;line-height:1.7}
.os-body{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:20px;align-items:start}
@media(max-width:820px){.os-body{grid-template-columns:1fr}}
.oc-chart{position:relative}
.oc-svg{width:100%;height:auto;display:block}
.oc-g{stroke:#141b27;stroke-width:1}.oc-zero{stroke:#3b4558;stroke-width:1}
.oc-t{font-size:10.5px;fill:#64748b;font-family:'Space Mono',monospace}
.oc-now{stroke:#2a3446;stroke-dasharray:2 3}
.oc-gain{fill:rgba(0,220,130,.13)}.oc-loss{fill:rgba(248,113,113,.13)}
.oc-exp{fill:none;stroke:#e2e8f0;stroke-width:2;stroke-linejoin:round}
.oc-mid{fill:none;stroke:#60a5fa;stroke-width:2;stroke-dasharray:5 4;stroke-linejoin:round}
.oc-be{fill:#f0a050;stroke:#0b0f16;stroke-width:2}
.oc-hx{stroke:#64748b;stroke-dasharray:3 3}
.oc-hd1{fill:#e2e8f0;stroke:#0b0f16;stroke-width:2}.oc-hd2{fill:#60a5fa;stroke:#0b0f16;stroke-width:2}
.oc-hit{cursor:crosshair}
.oc-tip{position:absolute;top:8px;pointer-events:none;background:#0f1520;border:1px solid #1f2937;border-radius:8px;padding:7px 10px;font-size:12px;color:#cbd5e1;display:none;white-space:nowrap;line-height:1.6;box-shadow:0 6px 20px rgba(0,0,0,.4)}
.oc-tip b{font-family:'Space Mono',monospace;font-weight:500;color:#f1f5f9}
.oc-leg{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:#94a3b8;margin-top:4px}
.oc-leg i{display:inline-block;width:16px;height:0;border-top:2px solid #e2e8f0;vertical-align:middle;margin-right:6px}
.oc-leg i.l-mid{border-top:2px dashed #60a5fa}
.oc-leg i.l-be{width:8px;height:8px;border:0;border-radius:50%;background:#f0a050}
.os-st{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:0}
.os-st div{background:#06080d;border:1px solid #141b27;border-radius:10px;padding:8px 11px}
.os-st dt{font-size:11.5px;color:#64748b}
.os-st dd{margin:2px 0 0;font-family:'Space Mono',monospace;font-size:13px;color:#f1f5f9;word-break:break-word}
.os-legs{margin-top:12px;font-size:12.5px;color:#94a3b8}
.os-legs b,.os-when b,.os-pc b{font-size:12.5px;color:#64748b;font-weight:600;letter-spacing:.02em}
.os-legs ul{margin:6px 0 0;padding-left:18px;line-height:1.75}
.os-when{margin-top:14px}
.os-when p{margin:4px 0 0;font-size:14px;line-height:1.8;color:#cbd5e1}
.os-pc{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:12px}
@media(max-width:620px){.os-pc,.os-st{grid-template-columns:1fr}}
.os-pc ul{margin:6px 0 0;padding-left:18px;font-size:13.5px;line-height:1.8;color:#cbd5e1}
.os-pro b{color:#00dc82}.os-con b{color:#f87171}
.oe-src{font-size:12.5px;color:#64748b;line-height:1.9;margin-top:26px}
.oe-src a{color:#94a3b8;text-decoration:underline;text-decoration-color:#2a3446}
.oe-src ol{padding-left:18px;margin:6px 0 0}
/* phones: a strategy shows its name and one line, the rest opens on a tap (.fold is set by the script) */
@media(max-width:620px){
.old .fold .os{padding:0}.old .fold .os-h{position:relative;padding:16px 34px 4px 0;cursor:pointer}
.fold .os-h::after,.fold .oe-b h3::after{content:"";position:absolute;right:6px;top:24px;width:8px;height:8px;border-right:2px solid #8f92bd;border-bottom:2px solid #8f92bd;transform:rotate(45deg)}
.fold .open .os-h::after,.fold .open h3::after{transform:rotate(225deg);margin-top:5px}
.old .fold .os-h h3{font-size:var(--s4)}.old .fold .os-how{font-size:var(--s2);margin:0 0 16px}
.fold .os:not(.open)>.os-body,.fold .os:not(.open)>.os-when,.fold .os:not(.open)>.os-pc,.fold .oe-b:not(.open) p{display:none}
.old .fold .os.open{padding-bottom:26px}.old .fold .oe-gh{margin-top:36px}
.old .fold .oe-basics{gap:0}.old .fold .oe-b{padding:0}.old .fold .oe-b h3{position:relative;margin:0;padding:14px 34px 14px 0;cursor:pointer}.fold .oe-b h3::after{top:18px}.fold .oe-b p{padding:0 0 18px}
}
"""

JS = r"""
(function(){
document.querySelectorAll('.oc-chart').forEach(function(box){
 var D=JSON.parse(box.dataset.c),svg=box.querySelector('svg'),tip=box.querySelector('.oc-tip'),
  hx=svg.querySelector('.oc-hx'),h1=svg.querySelector('.oc-hd1'),h2=svg.querySelector('.oc-hd2'),hit=svg.querySelector('.oc-hit'),
  n=D.e.length,zh=document.documentElement.lang.indexOf('zh')===0;
 function X(i){return D.L+i/(n-1)*(D.W-D.L-D.R)}function Y(v){return D.T+(D.hi-v)/(D.hi-D.lo)*(D.H-D.T-D.B)}
 function f(v){return (v>=0?'+':'−')+Math.abs(v).toFixed(2)}
 function show(e){var r=svg.getBoundingClientRect(),px=(e.clientX-r.left)*D.W/r.width,
   i=Math.max(0,Math.min(n-1,Math.round((px-D.L)/(D.W-D.L-D.R)*(n-1)))),s=D.x0+i*(D.x1-D.x0)/(n-1);
  hx.setAttribute('x1',X(i));hx.setAttribute('x2',X(i));h1.setAttribute('cx',X(i));h1.setAttribute('cy',Y(D.e[i]));
  h2.setAttribute('cx',X(i));h2.setAttribute('cy',Y(D.m[i]));[hx,h1,h2].forEach(function(z){z.setAttribute('visibility','visible')});
  tip.innerHTML=(zh?'到期股价 ':'Price ')+'<b>'+s.toFixed(1)+'</b><br>'+(zh?'到期盈亏 ':'At expiry ')+'<b>'+f(D.e[i])+'</b><br>'+
   '<span style="color:#60a5fa">'+(zh?'15 天后 ':'After 15 days ')+'</span><b>'+f(D.m[i])+'</b>';
  tip.style.display='block';var bx=X(i)*r.width/D.W;tip.style.left=(bx>r.width*0.6?bx-tip.offsetWidth-12:bx+12)+'px'}
 function hide(){tip.style.display='none';[hx,h1,h2].forEach(function(z){z.setAttribute('visibility','hidden')})}
 hit.addEventListener('mousemove',show);hit.addEventListener('mouseleave',hide);
 hit.addEventListener('touchstart',function(e){show(e.touches[0])},{passive:true});
 hit.addEventListener('touchmove',function(e){show(e.touches[0])},{passive:true});
});
/* phones: cards and the five basics open on a tap; a link to a strategy opens it */
(function(){var root=document.querySelector('.zt'),small=matchMedia('(max-width:620px)');root.classList.add('fold');
 function set(c,on){c.classList.toggle('open',on);c.querySelector('[data-t]').setAttribute('aria-expanded',on)}
 function wire(){document.querySelectorAll('[data-t]').forEach(function(h){if(small.matches){h.setAttribute('role','button');h.tabIndex=0;h.setAttribute('aria-expanded',h.closest('.os,.oe-b').classList.contains('open'))}else{h.removeAttribute('role');h.removeAttribute('tabindex');h.removeAttribute('aria-expanded')}})}
 document.querySelectorAll('.os-h,.oe-b h3').forEach(function(h){h.dataset.t='';
  h.addEventListener('click',function(){if(small.matches){var c=h.closest('.os,.oe-b');set(c,!c.classList.contains('open'))}});
  h.addEventListener('keydown',function(e){if(small.matches&&(e.key==='Enter'||e.key===' ')){e.preventDefault();h.click()}})});
 wire();small.addEventListener('change',wire);
 function go(){var c=location.hash.length>1&&document.getElementById(decodeURIComponent(location.hash.slice(1)));if(c&&c.classList.contains('os')&&small.matches){set(c,true);c.scrollIntoView()}}
 go();addEventListener('hashchange',go);
 document.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(a&&a.getAttribute('href')===location.hash)go()})})();
var fv='all',fl='all';
function apply(){document.querySelectorAll('.os').forEach(function(c){
  c.classList.toggle('hide',!((fv==='all'||c.dataset.v===fv)&&(fl==='all'||c.dataset.l===fl)))});
 document.querySelectorAll('.oe-grp').forEach(function(g){var h=g.querySelector('.oe-gh');
  h.classList.toggle('hide',!g.querySelector('.os:not(.hide)'))})}
document.querySelectorAll('.oe-f button').forEach(function(b){b.addEventListener('click',function(){
 var k=b.dataset.k;document.querySelectorAll('.oe-f button[data-k="'+k+'"]').forEach(function(z){z.classList.remove('on')});
 b.classList.add('on');if(k==='v')fv=b.dataset.x;else fl=b.dataset.x;apply();
 if(window.gtag)gtag('event','tool_use',{tool:'options_edu',filter:k+':'+b.dataset.x})})});
})();
"""


def page(lang, C, A):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/calculator/options/"
    title = T(zh, "期权策略", "Options strategies")
    lede = T(zh, f"{len(C['strategies'])} 种常见期权策略，每种都画出盈亏图，写明适合什么行情、什么阶段的投资者，以及优缺点。先看基础概念，再按市场判断筛选策略。",
             f"{len(C['strategies'])} common option strategies, each with a payoff chart, the market view and investor level it suits, and its pros and cons. Start with the basics, then filter by what you expect the market to do.")
    ml = T(zh, f"<b>示例参数</b>：股价 {S0:.0f} · 隐含波动率 {VOL * 100:.0f}% · 利率 {R * 100:.0f}% · 近月 {DAYS['n']} 天、远月 {DAYS['f']} 天、长期 {DAYS['y']} 天 · Black-Scholes 理论价，不是实时报价 · 盈亏按每股计，美股一张合约 ×100",
           f"<b>Example inputs</b>: stock {S0:.0f} · implied volatility {VOL * 100:.0f}% · rate {R * 100:.0f}% · near {DAYS['n']} days, far {DAYS['f']}, long-dated {DAYS['y']} · Black-Scholes theoretical prices, not quotes · profit per share; one US contract is ×100")
    h = gt.shell(lang, T(zh, "期权策略教学：18 种策略盈亏图、适用行情与优缺点 | ZX Capital",
                         "Options strategy guide: 18 strategies with payoff charts, when to use them, pros and cons | ZX Capital"), lede, path)
    h = h.replace("</head>", f"<style>{CSS}</style></head>")
    h += gt.header(zh, p, title, lede, ml) + gt.tnav("options/", zh, p)
    h += '<nav class="oe-map">' + "".join(shape(st, A[st["id"]], zh) for st in C["strategies"]) + "</nav>"
    h += f'<div class="light"><h2 class="oe-sec">{T(zh, "先懂这五件事", "Five things to know first")}</h2><div class="oe-basics">'
    for bz, be, tz, te in C["basics"]:
        h += f'<div class="oe-b"><h3>{esc(bz if zh else be)}</h3><p>{esc(tz if zh else te)}</p></div>'
    h += "</div></div>"
    # overview table
    h += (f'<h2 class="oe-sec">{T(zh, "一张表看全部策略", "All strategies at a glance")}</h2>'
          f'<p class="oe-sub">{T(zh, "金额按每股、示例参数计算。点策略名跳到详细说明。", "Per share, at the example inputs. Click a name for the details.")}</p>'
          '<div class="oe-tw"><table class="oe-tb"><thead><tr>'
          f'<th>{T(zh, "策略", "Strategy")}</th><th>{T(zh, "市场判断", "View")}</th><th>{T(zh, "适合阶段", "Level")}</th>'
          f'<th class="num">{T(zh, "开仓", "Opening")}</th><th class="num">{T(zh, "最大收益", "Max gain")}</th>'
          f'<th class="num">{T(zh, "最大亏损", "Max loss")}</th><th class="num">{T(zh, "盈利概率*", "Chance*")}</th></tr></thead><tbody>')
    for st in C["strategies"]:
        a = A[st["id"]]
        c = a["opt_cost"]
        op = T(zh, f"{'付' if c > 0 else '收'} {abs(c):.2f}", f"{'pay' if c > 0 else 'get'} {abs(c):.2f}") if abs(c) >= 0.005 else "≈0"
        if any(k == "S" for k, *_ in a["legs"]):
            op = T(zh, "持股 ", "shares + ") + op
        cls = lambda v: ' inf' if v == "inf" else (' ninf' if v == "-inf" else '')  # noqa: E731
        h += (f'<tr><td><a href="#{st["id"]}">{esc(st["zh"] if zh else st["en"])}</a></td><td>{esc(VIEW[st["view"]][0 if zh else 1])}</td>'
              f'<td>{esc(LEVEL[st["lv"]][0 if zh else 1])}</td><td class="num">{esc(op)}</td>'
              f'<td class="num{cls(a["hi"])}">{money(a["hi"], zh)}</td><td class="num{cls(a["lo"])}">{money(a["lo"], zh)}</td>'
              f'<td class="num">{a["pop"] * 100:.0f}%</td></tr>')
    h += "</tbody></table></div>"
    h += (f'<p class="oe-sub">{T(zh, "*盈利概率：假设到期股价服从隐含波动率 25% 的对数正态分布（风险中性），到期时盈利的概率。它只说明“赢的次数”，不说明赢多少、亏多少：卖方策略概率高，但单次亏损大；买方相反。",
          "*Chance of profit: the probability of finishing with a gain at expiry if the price is lognormal with 25% implied volatility (risk-neutral). It counts how often a strategy wins, not by how much: selling strategies win more often but lose more when they lose; buying strategies the opposite.")}</p>')
    # filters + cards
    h += f'<h2 class="oe-sec">{T(zh, "逐个策略", "Strategy by strategy")}</h2>'
    h += f'<div class="oe-f"><span>{T(zh, "市场判断", "View")}</span>'
    h += "".join(f'<button data-k="v" data-x="{k}" class="{"on" if k == "all" else ""}">{z if zh else e}</button>' for k, z, e in FILTERS)
    h += f'<i class="sep"></i><span>{T(zh, "阶段", "Level")}</span><button data-k="l" data-x="all" class="on">{T(zh, "全部", "All")}</button>'
    h += "".join(f'<button data-k="l" data-x="{k}">{v[0] if zh else v[1]}</button>' for k, v in LEVEL.items()) + "</div>"
    for gk, gz, ge in C["groups"]:
        h += f'<section class="oe-grp"><h3 class="oe-gh">{esc(gz if zh else ge)}</h3>'
        h += "".join(card(st, A[st["id"]], zh) for st in C["strategies"] if st["g"] == gk)
        h += "</section>"
    h += (f'<div class="oe-src"><b>{T(zh, "资料来源与说明", "Sources and notes")}</b><p style="margin:6px 0 0">'
          + T(zh, "策略定义与风险说明参考下列资料，文字为本站改写；所有价格、盈亏、概率和希腊字母均由本页按上方示例参数用 Black-Scholes 公式计算，不含手续费、滑点、分红和提前行权。实际交易请以券商报价与规则为准。",
              "Definitions and risk notes follow the sources below, in our own words. Every price, profit, probability and Greek on this page is computed with Black-Scholes at the example inputs above, before commissions, slippage, dividends and early exercise. Real trades follow your broker's quotes and rules.")
          + "</p><ol>" + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(n)}</a></li>' for n, u in C["sources"]) + "</ol></div>")
    h += ('<p class="tdisc">' + T(zh, "本页仅用于期权知识学习，不构成投资建议。期权是高风险衍生品，卖出期权的亏损可能远超收到的权利金，部分策略亏损没有上限。交易前请阅读券商提供的风险揭示书，确认自己的账户权限和风险承受能力。",
                                    "For learning about options only, not investment advice. Options are high-risk derivatives; selling options can lose far more than the premium received, and some strategies have no limit to their loss. Read your broker's risk disclosure and check your approval level and risk tolerance before trading.") + "</p></div>")
    ld = {"@context": "https://schema.org", "@type": "LearningResource", "name": title, "description": lede,
          "url": "https://zxcapitalgroup.com" + path, "inLanguage": "zh-CN" if zh else "en", "learningResourceType": "Guide",
          "educationalLevel": T(zh, "入门到高级", "Beginner to advanced"), "dateModified": C["updated"],
          "author": {"@type": "Organization", "name": "ZX Capital"},
          "teaches": [st["zh"] if zh else st["en"] for st in C["strategies"]]}
    h = gh.close(h, lang, ld)
    h = h.replace("</body>", f"<script>{JS}</script></body>")
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(h, lang, path, path.replace("/zh/", "/"), css=("tools.css",), js=("tools.js", "pshare.js")))
    return path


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
