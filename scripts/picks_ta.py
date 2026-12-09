"""Technical read for the stock picks: a -10..+10 score, buy/sell arrows, levels, and an honest record.

Every value on day t uses only bars up to t (pivots wait until they are
confirmed PIV days later), so the arrows on the chart are exactly what the
score said at the time and the hit-rate below the chart is a real record.
"""
import math

import numpy as np
import pandas as pd

PIV = 5          # a pivot high/low needs PIV bars either side
ON = 1.0         # score >= ON reads bullish, <= -ON bearish

# Arrows (v3, 2026-12-09). Chosen on 68 large caps 2005-2017 and checked on 2018-2026; about three a year
# per stock. Denser variants (~6/yr) were tested and the ▲ edge vanished, so they are not used.
#   ▲ oversold rebound: RSI(14) below 30 within the last 3 sessions, then an up close with RSI turning up
#     (strong when RSI went below 25).
#   ▼ risk warning, strong: the stock is in a downtrend (below a falling 200-day, 50-day under 200-day) and
#     either the S&P 500 is in a downtrend and RSI(14) drops through 50, or VIX > 25 and rising with the
#     stock under its 50-day.
#   ▼ risk warning, normal: 20-day volatility above 1.5x its one-year level, price under the 50-day, down close.
# The ▼ does NOT predict a lower price (stocks still rose on average afterwards); it predicts a higher
# chance of a sharp drop, so it is scored on "fell 8%+ below the signal price within 40 sessions".
# Event markers (earnings, 52-week highs/lows, 50/200-day crosses) are context only, not signals.
#
# Tiers (v4, 2026-12-09, at the user's request: a big arrow must be rare and clearly more reliable, and an
# ordinary arrow must still clear a win-rate floor). Win = higher 60 sessions later.
#   big ▲      >= 70% overall and >= 65% in each test period
#   normal ▲   >= 60% overall and >= 55% in each test period; a kind of ▲ that fails is not drawn at all
#   stocks: big = VIX above 30, or RSI went below 25 while the S&P 500 is under its 200-day
#           (386 cases 2005-2026, 71% / 73%; normal 65%)
#   gold:   ▲ only while the 200-day average is rising (falling-200-day ▲ won 50%); big = macro score +3
#   bitcoin: every ▲ cleared 70%, so big is the rarer dip-buy: RSI<30 rebound while the 200-day rises
#           (12 of 62 cases, 100% / 71%; ether 3 of 4)
# ▼ signals fail any such floor: after them the price was lower 20 sessions later only 41-53% of the time,
# because they fire in volatile stretches where both big drops and big rebounds are likely. They are
# shown as grey hollow ▽ risk markers and scored on sharp-drop odds against normal times, not as a call.
GAP = 15         # sessions between two arrows of the same direction
CLASH = 10       # drop an arrow if the opposite one fired within this many sessions
UPH, DNH, DDX = 60, 40, -8.0
POOL = dict(up=[("2005–2017", 1085, 67, 64), ("2018–2026", 863, 66, 61)],    # n, rose after 60 sessions %, any-day %
            big=[("2005–2017", 194, 71), ("2018–2026", 192, 73)],           # big ▲: n, rose after 60 sessions %
            nor=[("2005–2017", 891, 66), ("2018–2026", 671, 64)],           # normal ▲
            dn=[("2005–2017", 1673, 40, 25), ("2018–2026", 1328, 40, 32)])   # ▽: n, fell 8%+ within 40 sessions %, any-day %
EV_GAP = 60      # a 52-week high/low is marked only if there was none in the previous EV_GAP sessions

# Gold and bitcoin (2026-12-09). The user asked that arrows weigh the dollar and rates. Macro score -3..+3:
#   dollar  +1 if DXY under its 200-day and lower than 6 months ago, -1 if the reverse
#   real rate +1 if the 10y TIPS yield fell > 0.15 pt over 3 months, -1 if it rose > 0.15 pt
#   Fed path  +1 if the 2y Treasury yield fell > 0.25 pt over 6 months (cuts priced in), -1 if it rose > 0.25 pt
# Macro values are lagged one session (FRED publishes the next day). Rules tested on gold 2005-2015 / 2016-2026
# with silver as a cross-check, and bitcoin 2015-2020 / 2021-2026 with ether as a cross-check.
#   gold ▲ macro score reaches +2, or RSI<30 rebound while the score is >= 0; either only while the 200-day rises
#   gold ▼ macro score reaches -2, or a downtrend with RSI dropping through 50 while the score is < 0
#   btc  ▲ macro score reaches +2, or RSI<30 rebound
#   btc  ▼ macro score reaches -2, or the price falls through its 200-day average
# Big ▲: gold when the macro score is +3; bitcoin on an RSI<30 rebound while the 200-day average rises.
# ▼ are risk markers (▽), scored on a sharp drop within 40 sessions: gold 6%+, bitcoin 15%+.
# pool: up/dn (period, hit %, any-day %); big (period, n, hit %). Recomputed 2026-12-09 with analyse().
ASSET_CFG = {
    "gold": dict(rules="gold", yr=252, since="2005-01-01", dm="dd", ddx=-6.0,
                 pool=dict(up=[("2005–2015", 65, 60), ("2016–2026", 75, 65)], big=[("2005–2015", 1, 100), ("2016–2026", 3, 100)],
                           dn=[("2005–2015", 33, 27), ("2016–2026", 19, 17)]),
                 cross=dict(zh="白银", en="silver", ddx=-10, up=[("2005–2015", 52, 55), ("2016–2026", 61, 56)], dn=[("2005–2015", 32, 29), ("2016–2026", 26, 24)])),
    "btc": dict(rules="btc", yr=365, since="2015-01-01", dm="dd", ddx=-15.0,
                pool=dict(up=[("2015–2020", 71, 65), ("2021–2026", 77, 52)], big=[("2015–2020", 5, 100), ("2021–2026", 7, 71)],
                          dn=[("2015–2020", 37, 29), ("2021–2026", 32, 29)]),
                cross=dict(zh="以太坊", en="ether", ddx=-15, up=[("2018–2021", 53, 54), ("2022–2026", 74, 52)], dn=[("2018–2021", 22, 47), ("2022–2026", 45, 37)])),
}


def macro_frame(ix, mk):
    """Dollar / real-rate / Fed-path states on the index ix, lagged one session."""
    dx, ry, y2 = mk["dxy"].dropna(), mk["ry"].dropna(), mk["y2"].dropna()
    f = pd.DataFrame(index=ix)
    f["dxy"] = dx.reindex(ix, method="ffill")
    f["dxy200"] = dx.rolling(200).mean().reindex(ix, method="ffill")
    f["dxy126"] = ((dx / dx.shift(126) - 1) * 100).reindex(ix, method="ffill")
    f["ry"] = ry.reindex(ix, method="ffill")
    f["ry63"] = (ry - ry.shift(63)).reindex(ix, method="ffill")
    f["y2"] = y2.reindex(ix, method="ffill")
    f["y2126"] = (y2 - y2.shift(126)).reindex(ix, method="ffill")
    f = f.shift(1)
    f["usd"] = np.where((f.dxy < f.dxy200) & (f.dxy126 < 0), 1, np.where((f.dxy > f.dxy200) & (f.dxy126 > 0), -1, 0))
    f["rr"] = np.where(f.ry63 < -0.15, 1, np.where(f.ry63 > 0.15, -1, 0))
    f["fed"] = np.where(f.y2126 < -0.25, 1, np.where(f.y2126 > 0.25, -1, 0))
    f["m"] = f.usd + f.rr + f.fed
    return f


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


def analyse(df, adj, mkt=None, earn=None, cfg=None):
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

    macro_now = None
    if cfg is None:
        # arrows (see the note at the top)
        a = adj.reindex(c.index).ffill()
        up_day = c > c.shift()
        osd = (rsi.rolling(3).min() < 30) & up_day & (rsi > rsi.shift())
        osd_s = (rsi.rolling(3).min() < 25) & up_day & (rsi > rsi.shift())
        dn_tr = (c < ma200) & (ma50 < ma200) & (ma200 < ma200.shift(20))
        spy = mkt["spy"].reindex(c.index).ffill() if mkt and mkt.get("spy") is not None else None
        vix = mkt["vix"].reindex(c.index).ffill() if mkt and mkt.get("vix") is not None else None
        false = pd.Series(False, c.index)
        if spy is not None:
            s200 = mkt["spy"].rolling(200).mean().reindex(c.index).ffill()
            mdn = (spy < s200) & (s200 < s200.shift(20))
            sbelow = ~(spy > s200)
        else:
            mdn = sbelow = false
        r_x50 = (rsi <= 50) & (rsi.shift() > 50)
        trig_m = dn_tr & mdn & r_x50
        trig_v = dn_tr & (vix > 25) & (vix > vix.shift(5)) & (c < ma50) if vix is not None else false
        lr1 = c.pct_change()
        vr = lr1.rolling(20).std() / lr1.rolling(252).std()
        trig_s = (vr > 1.5) & (c < ma50) & ~up_day
        raw, lu, ld = [], -10 ** 9, -10 ** 9
        for i in range(n):
            if ma200.iloc[i] != ma200.iloc[i]:
                continue
            if osd.iloc[i] and i - lu >= GAP:
                raw.append((i, True)); lu = i
            if (trig_m.iloc[i] or trig_v.iloc[i] or trig_s.iloc[i]) and i - ld >= GAP:
                raw.append((i, False)); ld = i
        arrows, last = [], {True: -10 ** 9, False: -10 ** 9}
        for i, up in raw:
            if i - last[not up] < CLASH:
                continue
            last[up] = i
            if up:
                vx = float(vix.iloc[i]) if vix is not None and vix.iloc[i] == vix.iloc[i] else None
                why = dict(k="up", rsi=float(rsi.iloc[i - 2:i + 1].min()), r=float(rsi.iloc[i]), vix=vx, sb=bool(sbelow.iloc[i]))
                st = bool((vx is not None and vx > 30) or (osd_s.iloc[i] and sbelow.iloc[i]))
                fwd = float(a.iloc[i + UPH] / a.iloc[i] - 1) * 100 if i + UPH < n else None
            else:
                k = "mkt" if trig_m.iloc[i] else "vix" if trig_v.iloc[i] else "vs"
                why = dict(k=k, vix=float(vix.iloc[i]) if vix is not None else None, r=float(rsi.iloc[i]), vr=float(vr.iloc[i]))
                st = False   # risk marker, single size
                fwd = float(a.iloc[i + 1:i + DNH + 1].min() / a.iloc[i] - 1) * 100 if i + DNH < n else None
            arrows.append(dict(i=i, d=c.index[i], up=up, st=st, px=float(c.iloc[i]), why=why, fwd=fwd,
                               since=float(a.iloc[-1] / a.iloc[i] - 1) * 100, s=float(score.iloc[i])))

        # this stock's own record since 2005, against holding from any day
        ok = (c.index >= "2005-01-01") & ma200.notna().values
        f60 = (a.shift(-UPH) / a - 1) * 100
        av = a.values
        mdd = np.full(n, np.nan)
        for i in range(n - DNH):
            mdd[i] = (av[i + 1:i + DNH + 1].min() / av[i] - 1) * 100
        b60 = f60[ok].dropna()
        bdd = pd.Series(mdd, c.index)[ok].dropna()
        ups = [x["fwd"] for x in arrows if x["up"] and x["fwd"] is not None and x["d"] >= pd.Timestamp("2005-01-01")]
        dns = [x["fwd"] for x in arrows if not x["up"] and x["fwd"] is not None and x["d"] >= pd.Timestamp("2005-01-01")]
        bigs = [x["fwd"] for x in arrows if x["up"] and x["st"] and x["fwd"] is not None and x["d"] >= pd.Timestamp("2005-01-01")]
        rec = dict(n_big=len(bigs), big_hit=float(np.mean([x > 0 for x in bigs]) * 100) if bigs else None,since=int(c.index[ok][0].year) if ok.any() else None,
                   n_up=len(ups), up_hit=float(np.mean([x > 0 for x in ups]) * 100) if ups else None, up_avg=float(np.mean(ups)) if ups else None,
                   base_hit=float((b60 > 0).mean() * 100), base_avg=float(b60.mean()),
                   n_dn=len(dns), dn_hit=float(np.mean([x <= DDX for x in dns]) * 100) if dns else None,
                   base_dd=float((bdd <= DDX).mean() * 100))
    else:
        a = adj.reindex(c.index).ffill()
        up_day = c > c.shift()
        osd = (rsi.rolling(3).min() < 30) & up_day & (rsi > rsi.shift())
        dn_tr = (c < ma200) & (ma50 < ma200) & (ma200 < ma200.shift(20))
        r_x50 = (rsi <= 50) & (rsi.shift() > 50)
        M = macro_frame(c.index, mkt)
        m = M["m"]
        xu = (m >= 2) & (m.shift() < 2)
        xd = (m <= -2) & (m.shift() > -2)
        m200up = ma200 > ma200.shift(20)
        if cfg["rules"] == "gold":
            xu = xu & m200up
            alt_u = osd & (m >= 0) & m200up
            alt_d = dn_tr & r_x50 & (m < 0)
            alt_dk = "dtr"
        else:
            alt_u = osd
            alt_d = (c < ma200) & (c.shift() >= ma200.shift())
            alt_dk = "m200"
        raw, lu, ld = [], -10 ** 9, -10 ** 9
        for i in range(n):
            if ma200.iloc[i] != ma200.iloc[i]:
                continue
            if (xu.iloc[i] or alt_u.iloc[i]) and i - lu >= GAP:
                raw.append((i, True)); lu = i
            if (xd.iloc[i] or alt_d.iloc[i]) and i - ld >= GAP:
                raw.append((i, False)); ld = i
        f60 = (a.shift(-UPH) / a - 1) * 100
        arrows, last = [], {True: -10 ** 9, False: -10 ** 9}
        for i, up in raw:
            if i - last[not up] < CLASH:
                continue
            last[up] = i
            mac = dict(usd=int(M.usd.iloc[i]), rr=int(M.rr.iloc[i]), fed=int(M.fed.iloc[i]), m=int(m.iloc[i]))
            if up:
                k = "mup" if xu.iloc[i] else "up"
                st = mac["m"] >= 3 if cfg["rules"] == "gold" else bool(k == "up" and m200up.iloc[i])
                fwd = float(f60.iloc[i]) if i + UPH < n else None
            else:
                k = "mdn" if xd.iloc[i] else alt_dk
                st = False   # risk marker, single size
                if cfg["dm"] == "dd":
                    fwd = float(a.iloc[i + 1:i + DNH + 1].min() / a.iloc[i] - 1) * 100 if i + DNH < n else None
                else:
                    fwd = float(f60.iloc[i]) if i + UPH < n else None
            why = dict(k=k, rsi=float(rsi.iloc[i - 2:i + 1].min()), r=float(rsi.iloc[i]), mac=mac)
            arrows.append(dict(i=i, d=c.index[i], up=up, st=bool(st), px=float(c.iloc[i]), why=why, fwd=fwd,
                               since=float(a.iloc[-1] / a.iloc[i] - 1) * 100, s=float(score.iloc[i])))
        ok = (c.index >= cfg["since"]) & ma200.notna().values
        av = a.values
        mdd = np.full(n, np.nan)
        for i in range(n - DNH):
            mdd[i] = (av[i + 1:i + DNH + 1].min() / av[i] - 1) * 100
        b60 = f60[ok].dropna()
        bdn = (pd.Series(mdd, c.index)[ok].dropna() <= cfg["ddx"]) if cfg["dm"] == "dd" else (b60 < 0)
        t0 = pd.Timestamp(cfg["since"])
        ups = [x["fwd"] for x in arrows if x["up"] and x["fwd"] is not None and x["d"] >= t0]
        dns = [x["fwd"] for x in arrows if not x["up"] and x["fwd"] is not None and x["d"] >= t0]
        bigs = [x["fwd"] for x in arrows if x["up"] and x["st"] and x["fwd"] is not None and x["d"] >= t0]
        hit_dn = (lambda x: x <= cfg["ddx"]) if cfg["dm"] == "dd" else (lambda x: x < 0)
        rec = dict(n_big=len(bigs), big_hit=float(np.mean([x > 0 for x in bigs]) * 100) if bigs else None,since=int(c.index[ok][0].year) if ok.any() else None,
                   n_up=len(ups), up_hit=float(np.mean([x > 0 for x in ups]) * 100) if ups else None, up_avg=float(np.mean(ups)) if ups else None,
                   base_hit=float((b60 > 0).mean() * 100), base_avg=float(b60.mean()),
                   n_dn=len(dns), dn_hit=float(np.mean([hit_dn(x) for x in dns]) * 100) if dns else None,
                   base_dd=float(bdn.mean() * 100))
        L = M.iloc[-1]
        macro_now = {k: (None if L[k] != L[k] else float(L[k])) for k in ("dxy", "dxy200", "dxy126", "ry", "ry63", "y2", "y2126", "usd", "rr", "fed", "m")}
        k0m = max(0, n - cfg["yr"] * 10)
        macro_now["series"] = [None if x != x else int(x) for x in m.iloc[k0m:]]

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
    k0 = max(0, n - (cfg["yr"] if cfg else 252) * 10)  # ten years
    ev = []
    YR = cfg["yr"] if cfg else 252
    hi252, lo252 = c.rolling(YR).max(), c.rolling(YR).min()
    lh = ll = lx = -10 ** 9
    xs = np.sign(ma50 - ma200)
    for i in range(YR + 1, n):
        if c.iloc[i] >= hi252.iloc[i]:
            if i - lh > EV_GAP and i >= k0:
                ev.append(dict(i=i - k0, k="H", p=round(float(c.iloc[i]), 2)))
            lh = i
        if c.iloc[i] <= lo252.iloc[i]:
            if i - ll > EV_GAP and i >= k0:
                ev.append(dict(i=i - k0, k="L", p=round(float(c.iloc[i]), 2)))
            ll = i
        if xs.iloc[i] and xs.iloc[i - 1] and xs.iloc[i] != xs.iloc[i - 1]:
            if i - lx > 20 and i >= k0:
                ev.append(dict(i=i - k0, k="G" if xs.iloc[i] > 0 else "D"))
            lx = i
    for e in earn or []:
        j = int(c.index.searchsorted(pd.Timestamp(e["date"])))
        if k0 <= j < n:
            r1 = None
            if 0 < j and j + 1 < n:   # reports land around the open or after the close; take the two-day move
                r1 = round(float(c.iloc[min(j + 1, n - 1)] / c.iloc[j - 1] - 1) * 100, 1)
            ev.append(dict(i=j - k0, k="E", a=e.get("act"), e=e.get("est"), s=e.get("sur"), m=r1))
    ev.sort(key=lambda x: x["i"])
    chart = dict(d=[x.strftime("%Y-%m-%d") for x in c.index[k0:]], c=[round(float(x), 2) for x in c.iloc[k0:]],
                 m50=[None if x != x else round(float(x), 2) for x in ma50.iloc[k0:]],
                 m200=[None if x != x else round(float(x), 2) for x in ma200.iloc[k0:]],
                 s=[None if x != x else round(float(x), 2) for x in score.iloc[k0:]],
                 ar=[dict(i=x["i"] - k0, u=1 if x["up"] else 0, st=1 if x["st"] else 0, p=round(x["px"], 2), s=round(x["s"], 1), w=x["why"],
                          f=None if x["fwd"] is None else round(x["fwd"], 1), n=round(x["since"], 1)) for x in arrows if x["i"] >= k0],
                 ev=ev)
    return dict(score=s_now, comp=comp_now, vals=vals, last_arrow=lastarrow, arrows=arrows, rec=rec, piv=piv, fib=fib, hi52=hi52, lo52=lo52,
                sup=sup, res=res, atr=atr, vol=vol * 100, rng3=rng3, pivot=pv_desc, sess=sess, chart=chart,
                score_prev=float(score.iloc[-2]), macro=macro_now, cfg=cfg)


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
