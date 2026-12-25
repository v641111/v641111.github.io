"""Numbers for the gold and bitcoin pages, all computed from assets_data.load()."""
import math

import numpy as np
import pandas as pd

OZ_G = 31.1034768
HALVINGS = ["2016-07-09", "2020-05-11", "2024-04-20"]


def s_(d, t):
    return d["px"][t].dropna()


def at(s, when):
    """Last close on or before `when`."""
    s2 = s[s.index <= when]
    return float(s2.iloc[-1]) if len(s2) else None


def periods(s, years_ann=(3, 5, 10, 20)):
    last, d = float(s.iloc[-1]), s.index[-1]
    out = {}
    for k, off in (("1m", pd.DateOffset(months=1)), ("3m", pd.DateOffset(months=3)), ("1y", pd.DateOffset(years=1))):
        v = at(s, d - off)
        out[k] = (last / v - 1) * 100 if v and s.index[0] <= d - off else None
    v = at(s, pd.Timestamp(d.year - 1, 12, 31))
    out["ytd"] = (last / v - 1) * 100 if v and s.index[0].year < d.year else None
    for y in years_ann:
        start = d - pd.DateOffset(years=y)
        v = at(s, start)
        out[f"{y}y"] = ((last / v) ** (1 / y) - 1) * 100 if v and s.index[0] <= start + pd.Timedelta(days=7) else None
    return out


def calendar(s):
    ye = s.groupby(s.index.year).last()
    out = {}
    for y in ye.index[1:]:
        out[int(y)] = (ye[y] / ye[y - 1] - 1) * 100
    # the first year counts from the first close if it began in January
    return out


def drawdowns(s, n=6, min_depth=10):
    peak_v, peak_d, eps, cur = -1, None, [], None
    for d, v in s.items():
        if v >= peak_v:
            if cur and cur["depth"] <= -min_depth:
                cur["rec"] = d
                eps.append(cur)
            peak_v, peak_d, cur = v, d, None
        else:
            dd = (v / peak_v - 1) * 100
            if cur is None:
                cur = dict(peak=peak_d, peakv=peak_v, trough=d, troughv=v, depth=dd, rec=None)
            elif dd < cur["depth"]:
                cur.update(trough=d, troughv=v, depth=dd)
    if cur and cur["depth"] <= -min_depth:
        eps.append(cur)
    eps = [e for e in eps if e["peak"] != s.index[0]]  # the first close is not a real peak
    eps.sort(key=lambda e: e["depth"])
    return eps[:n]


def dd_series(s):
    return (s / s.cummax() - 1) * 100


def weekly(s):
    return s.resample("W-FRI").last().dropna()


def cap(series, asof):
    """The week still running is dated by the last close, not by a Friday to come."""
    for v in series.values():
        if v and isinstance(v[0], list):
            v[0] = [min(x, asof) for x in v[0]]
    return series


def pack(s, nd=2):
    return [[i.strftime("%Y-%m-%d") for i in s.index], [round(float(v), nd) for v in s.values]]


def vol(s, days, per_year):
    r = np.log(s).diff().dropna().iloc[-days:]
    return float(r.std() * math.sqrt(per_year) * 100)


def corr(a, b, days=365):
    df = pd.concat([a, b], axis=1).dropna()
    df = df[df.index >= df.index[-1] - pd.Timedelta(days=days)].pct_change().dropna()
    return float(df.iloc[:, 0].corr(df.iloc[:, 1]))


def gold(d):
    g = s_(d, "GC=F")
    si = s_(d, "SI=F")
    cny = s_(d, "CNY=X").reindex(g.index, method="ffill")
    gcny = (g * cny / OZ_G).dropna()
    dx = s_(d, "DX-Y.NYB")
    spx = s_(d, "^SP500TR")
    btc = s_(d, "BTC-USD")
    ath_d = g.idxmax()
    ratio = (g / si.reindex(g.index, method="ffill")).dropna()
    rw = weekly(ratio)
    tips = d["tips"]
    gw, tw = weekly(g), weekly(tips) if len(tips) else pd.Series(dtype=float)
    both = pd.concat([gw, tw], axis=1, keys=["g", "t"]).dropna()
    ch = pd.DataFrame({"g": both["g"].pct_change() * 100, "t": both["t"].diff()}).dropna()
    c1 = ch[(ch.index >= "2010-01-01") & (ch.index < "2022-01-01")]
    c2 = ch[ch.index >= "2022-01-01"]
    out = dict(
        asof=g.index[-1].strftime("%Y-%m-%d"), price=float(g.iloc[-1]), chg=(g.iloc[-1] / g.iloc[-2] - 1) * 100,
        cny=float(gcny.iloc[-1]), fx=float(cny.iloc[-1]), ath=float(g.max()), ath_d=ath_d.strftime("%Y-%m-%d"),
        from_ath=(g.iloc[-1] / g.max() - 1) * 100, ratio=float(ratio.iloc[-1]), ratio_med=float(rw.median()),
        ratio_pct=float((rw < rw.iloc[-1]).mean() * 100), dxy=float(dx.iloc[-1]),
        tips=float(tips.iloc[-1]) if len(tips) else None, tips_d=tips.index[-1].strftime("%Y-%m-%d") if len(tips) else None,
        per={"gold": periods(g), "spx": periods(spx), "btc": periods(btc), "dxy": periods(dx)},
        cal={"gold": calendar(g), "spx": calendar(spx), "btc": calendar(btc)},
        dds=drawdowns(g, 5, 15), corr_pre=float(c1["g"].corr(c1["t"])) if len(c1) > 30 else None,
        corr_post=float(c2["g"].corr(c2["t"])) if len(c2) > 30 else None,
        tips_2021=float(at(tips, pd.Timestamp("2021-12-31"))) if len(tips) else None,
        gold_2021=at(g, pd.Timestamp("2021-12-31")), vol1y=vol(g, 252, 252),
        series=dict(usd_w=pack(weekly(g), 1), usd_d=pack(g.iloc[-260:], 1), cny_w=pack(weekly(gcny), 2), cny_d=pack(gcny.iloc[-260:], 2),
                    dd=pack(weekly(dd_series(g)), 1), ratio=pack(rw, 1),
                    real=[[i.strftime("%Y-%m-%d") for i in both.index], [round(float(v), 1) for v in both["g"]], [round(float(v), 2) for v in both["t"]]]))
    cap(out["series"], out["asof"])
    return out


def unglitch(s):
    """Drop days quoted in the wrong unit: the price leaps by 2.5 times or more and within ten sessions leaps back.
    Yahoo gave the Hong Kong bitcoin funds in US dollars for two days in December 2026."""
    v, bad, i = s.values, [], 1
    while i < len(v):
        r = v[i] / v[i - 1]
        if r < .4 or r > 2.5:
            j = next((j for j in range(i + 1, min(i + 11, len(v))) if .65 < v[j] / v[i - 1] < 1.5 or .4 > v[j] / v[j - 1] or v[j] / v[j - 1] > 2.5), None)
            if j and (r < 1) != (v[j] < v[j - 1]):
                bad += range(i, j)
                i = j
        i += 1
    return s.drop(s.index[bad])


def unsplit(s):
    """Undo unit splits Yahoo has not adjusted for (3081.HK in late 2025): an unlevered fund does not halve in a day."""
    for i in np.where(s.pct_change().values < -.45)[0]:
        n = round(float(s.iloc[i - 1] / s.iloc[i]))
        if n >= 2:
            s = pd.concat([s.iloc[:i] / n, s.iloc[i:]])
    return s


def etf_rows(d, etfs, bench):
    """bench: {currency: Series} — the underlying in that currency, to compare one-year returns."""
    rows = []
    for t, zh, en, mkt, cur in etfs:
        s = s_(d, t)
        if s.empty:
            continue
        s = unsplit(unglitch(s))
        p = periods(s, (3,))
        b = bench.get(cur)
        diff = None
        if b is not None and p["1y"] is not None:
            bp = periods(b, ())["1y"]
            diff = p["1y"] - bp if bp is not None else None
        inf = d["info"].get(t, {})
        rows.append(dict(t=t, zh=zh, en=en, mkt=mkt, cur=cur, price=float(s.iloc[-1]), d1=(s.iloc[-1] / s.iloc[-2] - 1) * 100,
                         ytd=p["ytd"], y1=p["1y"], y3=p["3y"], since=(s.iloc[-1] / s.iloc[0] - 1) * 100,
                         start=s.index[0].strftime("%Y-%m-%d"), fee=inf.get("fee"), aum=inf.get("aum"), diff=diff,
                         asof=s.index[-1].strftime("%Y-%m-%d")))
    return rows


def norm_since(d, tickers, since):
    """Each series divided by its first close on/after `since`, on a shared weekly grid."""
    cols = {}
    for t in tickers:
        s = s_(d, t)
        s = s[s.index >= since]
        if len(s):
            cols[t] = weekly(s / s.iloc[0] * 100)
    df = pd.DataFrame(cols).ffill()
    end = max(s_(d, t).index[-1] for t in cols)
    return dict(dates=[min(i, end).strftime("%Y-%m-%d") for i in df.index], s={t: [round(float(v), 1) if v == v else None for v in df[t]] for t in df.columns})


def btc(d):
    b = s_(d, "BTC-USD")
    g, spx = s_(d, "GC=F"), s_(d, "^SP500TR")
    w = weekly(b)
    sma200w = w.rolling(200).mean()
    sma200d = b.rolling(200).mean()
    cyc = []
    for h in HALVINGS:
        hd = pd.Timestamp(h)
        base = at(b, hd)
        seg = b[(b.index >= hd) & (b.index <= hd + pd.Timedelta(days=1460))]
        days = (seg.index - hd).days
        m = seg / base
        top = seg.idxmax()
        after = seg[seg.index >= top]
        cyc.append(dict(h=h, base=base, top=float(seg.max()), top_d=top.strftime("%Y-%m-%d"), top_days=int((top - hd).days),
                        top_x=float(seg.max() / base), low_after=float((after.min() / seg.max() - 1) * 100),
                        now_x=float(m.iloc[-1]), now_days=int(days[-1]),
                        pts=[[int(dd), round(float(v), 3)] for dd, v in list(zip(days, m.values))[::3]]))
    ath_d = b.idxmax()
    out = dict(
        asof=b.index[-1].strftime("%Y-%m-%d"), price=float(b.iloc[-1]), chg=(b.iloc[-1] / b.iloc[-2] - 1) * 100,
        ath=float(b.max()), ath_d=ath_d.strftime("%Y-%m-%d"), from_ath=(b.iloc[-1] / b.max() - 1) * 100,
        vol30=vol(b, 30, 365), vol1y=vol(b, 365, 365), gvol=vol(g, 252, 252), svol=vol(spx, 252, 252),
        mayer=float(b.iloc[-1] / sma200d.iloc[-1]), sma200d=float(sma200d.iloc[-1]), sma200w=float(sma200w.iloc[-1]),
        corr_spx=corr(b, spx), corr_gold=corr(b, g),
        per={"btc": periods(b), "gold": periods(g), "spx": periods(spx)},
        cal={"btc": calendar(b), "gold": calendar(g), "spx": calendar(spx)},
        dds=drawdowns(b, 6, 40), cycles=cyc,
        series=dict(w=pack(w, 0), d=pack(b.iloc[-370:], 0), sma=[None if v != v else round(float(v)) for v in sma200w.values],
                    dd=pack(weekly(dd_series(b)), 1)))
    cap(out["series"], out["asof"])
    return out
