"""Technical read for the stock picks: a -10..+10 score, buy/sell arrows, levels, and an honest record.

Every value on day t uses only bars up to t (pivots wait until they are
confirmed PIV days later), so the arrows on the chart are exactly what the
score said at the time and the hit-rate below the chart is a real record.
"""
import math

import numpy as np
import pandas as pd

PIV = 5          # a pivot high/low needs PIV bars either side
GAP = 10         # at least this many sessions between two arrows
ON = 1.0         # score >= ON turns the read bullish, <= -ON bearish
FWD = 20         # forward window for the record (sessions)

# (key, weight, zh, en)
COMP = [("ma20", 1.5, "价格与 20 日均线", "Price vs 20-day average"),
        ("ma50", 1.5, "价格与 50 日均线", "Price vs 50-day average"),
        ("cross", 1.5, "50 日与 200 日均线", "50-day vs 200-day average"),
        ("macd", 1.5, "MACD", "MACD"),
        ("trend", 1.5, "60 日趋势斜率", "60-day trend slope"),
        ("rsi", 1.0, "RSI(14)", "RSI(14)"),
        ("pivot", 1.0, "最近确认的拐点", "Latest confirmed pivot"),
        ("vol", 0.5, "量价配合", "Price and volume")]


def grade(s):
    """(zh, en, css) for a score."""
    if s >= 4:
        return "技术面强烈偏多", "Strongly bullish", "b2"
    if s >= ON:
        return "技术面偏多", "Bullish", "b1"
    if s > -ON:
        return "技术面中性", "Neutral", "n0"
    if s > -4:
        return "技术面偏空", "Bearish", "s1"
    return "技术面强烈偏空", "Strongly bearish", "s2"


def _rsi(c, n=14):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _slope(c, n=60):
    """Annualised % slope of a log-price regression over the last n bars, as of each day."""
    lc = np.log(c.values)
    out = np.full(len(c), np.nan)
    x = np.arange(n) - (n - 1) / 2
    sx = (x * x).sum()
    for i in range(n - 1, len(c)):
        y = lc[i - n + 1:i + 1]
        out[i] = (x * (y - y.mean())).sum() / sx * 252 * 100
    return pd.Series(out, c.index)


def _pivots(h, l):
    """Pivot highs/lows, each stamped with the day it became known (its bar + PIV)."""
    hv, lv = h.values, l.values
    tops, bots = [], []
    for i in range(PIV, len(h) - PIV):
        w = slice(i - PIV, i + PIV + 1)
        if hv[i] == hv[w].max():
            tops.append((i, i + PIV, hv[i]))
        if lv[i] == lv[w].min():
            bots.append((i, i + PIV, lv[i]))
    return tops, bots


def analyse(df, adj):
    """df: Open/High/Low/Close/Volume (split-adjusted). adj: dividend-adjusted close for forward returns."""
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    n = len(c)
    ma20, ma50, ma200 = c.rolling(20).mean(), c.rolling(50).mean(), c.rolling(200).mean()
    ema12, ema26 = c.ewm(span=12, adjust=False).mean(), c.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    sig = macd.ewm(span=9, adjust=False).mean()
    rsi = _rsi(c)
    slope = _slope(c)
    v20 = v.rolling(20).mean()
    tops, bots = _pivots(h, l)

    # latest confirmed pivot as of each day
    piv_state = np.zeros(n)
    piv_info = [None] * n
    ev = sorted([(k, i, p, "bot") for i, k, p in bots] + [(k, i, p, "top") for i, k, p in tops])
    j, cur = 0, None
    for t in range(n):
        while j < len(ev) and ev[j][0] <= t:
            cur = ev[j]
            j += 1
        if cur:
            piv_state[t] = 1 if cur[3] == "bot" else -1
            piv_info[t] = cur

    def sgn(x):
        return 0.0 if x != x else (1.0 if x > 0 else -1.0 if x < 0 else 0.0)
    comp = {
        "ma20": (c - ma20).apply(sgn),
        "ma50": (c - ma50).apply(sgn),
        "cross": (ma50 - ma200).apply(sgn),
        "macd": (macd - sig).apply(sgn),
        "trend": slope.apply(lambda x: 0.0 if x != x else max(-1.0, min(1.0, x / 30))),
        "rsi": rsi.apply(lambda x: 0.0 if x != x else (1.0 if x < 30 else -1.0 if x > 70 else (50 - x) / 40 * 0.5)),
        "pivot": pd.Series(piv_state, c.index),
        "vol": pd.Series([0.0] + [(sgn(c.iloc[i] - c.iloc[i - 1]) if v.iloc[i] > (v20.iloc[i] or 0) else 0.0) for i in range(1, n)], c.index),
    }
    score = sum(comp[k] * w for k, w, *_ in COMP)
    score[ma200.isna()] = np.nan

    # arrows: alternate direction, at least GAP sessions apart
    arrows, last_i, cur_dir = [], -10 ** 9, 0
    for i in range(n):
        s = score.iloc[i]
        if s != s:
            continue
        want = 1 if s >= ON else -1 if s <= -ON else 0
        if want and want != cur_dir and i - last_i >= GAP:
            arrows.append(dict(i=i, d=c.index[i], up=want == 1, px=float(c.iloc[i]), s=float(s),
                               why=[k for k, w, *_ in COMP if comp[k].iloc[i] * want > 0 and w >= 1]))
            last_i, cur_dir = i, want
    a = adj.reindex(c.index).ffill()
    for ar in arrows:
        i = ar["i"]
        ar["fwd"] = float(a.iloc[i + FWD] / a.iloc[i] - 1) * 100 if i + FWD < n else None
        ar["since"] = float(a.iloc[-1] / a.iloc[i] - 1) * 100

    # record over the last three years
    start = c.index[-1] - pd.DateOffset(years=3)
    fw = (a.shift(-FWD) / a - 1) * 100
    base = fw[(fw.index >= start)].dropna()
    ups = [x["fwd"] for x in arrows if x["up"] and x["d"] >= start and x["fwd"] is not None]
    dns = [x["fwd"] for x in arrows if not x["up"] and x["d"] >= start and x["fwd"] is not None]
    rec = dict(n_up=len(ups), up_avg=float(np.mean(ups)) if ups else None, up_win=float(np.mean([x > 0 for x in ups]) * 100) if ups else None,
               n_dn=len(dns), dn_avg=float(np.mean(dns)) if dns else None, dn_win=float(np.mean([x < 0 for x in dns]) * 100) if dns else None,
               base=float(base.mean()), base_win=float((base > 0).mean() * 100))

    # levels
    last = float(c.iloc[-1])
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])
    H, L, C = float(h.iloc[-1]), float(l.iloc[-1]), last
    P = (H + L + C) / 3
    piv = dict(P=P, R1=2 * P - L, S1=2 * P - H, R2=P + (H - L), S2=P - (H - L))
    yr = df[df.index > c.index[-1] - pd.DateOffset(years=1)]
    hi52, lo52 = float(yr["High"].max()), float(yr["Low"].min())
    fib = {f"{r * 100:.1f}%": hi52 - (hi52 - lo52) * r for r in (0.236, 0.382, 0.5, 0.618, 0.786)}
    # accumulated-volume nodes over ~6 months
    w = df.iloc[-126:]
    bins = np.linspace(w["Low"].min(), w["High"].max(), 41)
    mid = (bins[:-1] + bins[1:]) / 2
    vp = np.zeros(40)
    for _, r in w.iterrows():
        m = (mid >= r["Low"]) & (mid <= r["High"])
        if m.any():
            vp[m] += r["Volume"] / m.sum()
    peaks = [k for k in range(40) if vp[k] >= vp[max(0, k - 1)] and vp[k] >= vp[min(39, k + 1)] and vp[k] > vp.mean()]
    sup = sorted([float(mid[k]) for k in peaks if mid[k] < last], reverse=True)[:3]
    res = sorted([float(mid[k]) for k in peaks if mid[k] > last])[:3]
    lr = np.log(c / c.shift()).dropna()
    vol = float(lr.iloc[-252:].std() * math.sqrt(252))
    rng3 = (last * math.exp(-1.645 * vol * math.sqrt(0.25)), last * math.exp(1.645 * vol * math.sqrt(0.25)))

    i = n - 1
    s_now = float(score.iloc[-1])
    lastarrow = arrows[-1] if arrows else None
    cur_piv = piv_info[-1]
    pv_desc = None
    if cur_piv:
        k, pi, pp, kind = cur_piv
        pv_desc = dict(kind=kind, d=c.index[pi], px=float(pp), move=(last / pp - 1) * 100)
    comp_now = {k: float(comp[k].iloc[-1]) for k, *_ in COMP}
    vals = dict(ma20=float(ma20.iloc[-1]), ma50=float(ma50.iloc[-1]), ma200=float(ma200.iloc[-1]), macd=float(macd.iloc[-1]),
                sig=float(sig.iloc[-1]), rsi=float(rsi.iloc[-1]), slope=float(slope.iloc[-1]))
    prev = float(c.iloc[-2])
    ten = c.iloc[-11:]
    sess = dict(d=c.index[-1], c=last, prev=prev, chg=(last / prev - 1) * 100, h=H, l=L, rng=(H / L - 1) * 100,
                v=float(v.iloc[-1]), dv=(float(v.iloc[-1]) / float(v.iloc[-2]) - 1) * 100 if v.iloc[-2] else None,
                ups=int((ten.diff().dropna() > 0).sum()), dns=int((ten.diff().dropna() < 0).sum()), p10=(last / float(ten.iloc[0]) - 1) * 100,
                v20=float(v20.iloc[-1]))

    # chart payload: last 3 years daily
    k0 = max(0, n - 756)
    chart = dict(d=[x.strftime("%Y-%m-%d") for x in c.index[k0:]], c=[round(float(x), 2) for x in c.iloc[k0:]],
                 m50=[None if x != x else round(float(x), 2) for x in ma50.iloc[k0:]],
                 m200=[None if x != x else round(float(x), 2) for x in ma200.iloc[k0:]],
                 s=[None if x != x else round(float(x), 2) for x in score.iloc[k0:]],
                 ar=[dict(i=x["i"] - k0, u=1 if x["up"] else 0, p=round(x["px"], 2), s=round(x["s"], 1), w=x["why"],
                          f=None if x["fwd"] is None else round(x["fwd"], 1), n=round(x["since"], 1)) for x in arrows if x["i"] >= k0])
    return dict(score=s_now, comp=comp_now, vals=vals, last_arrow=lastarrow, arrows=arrows, rec=rec, piv=piv, fib=fib, hi52=hi52, lo52=lo52,
                sup=sup, res=res, atr=atr, vol=vol * 100, rng3=rng3, pivot=pv_desc, sess=sess, chart=chart,
                score_prev=float(score.iloc[-2]))


BUYISH = ("buy", "outperform", "overweight", "positive", "accumulate", "add", "strong buy", "market outperform", "sector outperform", "top pick")
SELLISH = ("sell", "underperform", "underweight", "reduce", "negative", "strong sell")


def grade_bucket(g):
    x = (g or "").lower().strip()
    if any(x == b or x.startswith(b) for b in BUYISH):
        return "buy"
    if any(x == b or x.startswith(b) for b in SELLISH):
        return "sell"
    return "hold"


def insider_kind(text):
    t = (text or "").lower()
    if "sale" in t or "sold" in t:
        return "sell"
    if "purchase" in t or "bought" in t:
        return "buy"
    return "other"
