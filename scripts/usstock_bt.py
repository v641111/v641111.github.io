"""Signals and backtests for the /us-stock/ technical screens.

Everything here runs on real daily bars from Yahoo Finance (split- and
dividend-adjusted). For every stock and every day we test each rule using only
data up to that day's close. A trade is: buy at the next day's open, sell at the
close h trading days after the signal. A win is a positive return. The same
rule is applied to every day of every stock to give the baseline ("buy on any
day"), so a pattern's win rate can be read against what simply being in the
market returned over the same stretch.

A stock that keeps firing the same signal on consecutive days is counted once:
a repeat within five trading days of the last one is ignored.
"""
import numpy as np
import pandas as pd

HORIZONS = (5, 10, 20)
PATH_LEN = 20
COOLDOWN = 5


# ---------------------------------------------------------------- indicators
def sma(s, n):
    return s.rolling(n, min_periods=n).mean()


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = up / dn.replace(0, np.nan)
    out = 100 - 100 / (1 + rs)
    return out.where(dn != 0, 100.0)


def indicators(df):
    o, h, l, c, v = df["Open"], df["High"], df["Low"], df["Close"], df["Volume"]
    x = pd.DataFrame(index=df.index)
    x["o"], x["h"], x["l"], x["c"], x["v"] = o, h, l, c, v
    x["sma20"], x["sma50"], x["sma200"] = sma(c, 20), sma(c, 50), sma(c, 200)
    x["rsi2"], x["rsi14"] = rsi(c, 2), rsi(c, 14)
    m = ema(c, 12) - ema(c, 26)
    x["macd"], x["macds"] = m, ema(m, 9)
    x["macdh"] = x["macd"] - x["macds"]
    mid = sma(c, 20)
    sd = c.rolling(20, min_periods=20).std(ddof=0)
    x["bbu"], x["bbm"], x["bbl"] = mid + 2 * sd, mid, mid - 2 * sd
    x["bbw"] = (x["bbu"] - x["bbl"]) / mid * 100
    ll, hh = l.rolling(14, min_periods=14).min(), h.rolling(14, min_periods=14).max()
    x["k"] = 100 * (c - ll) / (hh - ll).replace(0, np.nan)
    x["d"] = sma(x["k"], 3)
    x["hi20"] = h.shift(1).rolling(20, min_periods=20).max()
    x["vavg20"] = v.shift(1).rolling(20, min_periods=20).mean()
    x["vr"] = v / x["vavg20"]
    return x


# ---------------------------------------------------------------- candles
def candles(x):
    o, h, l, c = x["o"], x["h"], x["l"], x["c"]
    body = (c - o).abs()
    rng = (h - l).replace(0, np.nan)
    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - l
    green, red = c > o, c < o
    o1, c1, h1, l1, b1, r1 = o.shift(1), c.shift(1), h.shift(1), l.shift(1), body.shift(1), rng.shift(1)
    o2, c2, b2 = o.shift(2), c.shift(2), body.shift(2)
    # the decline that the pattern is meant to end: yesterday's close under the 20-day average
    down = (c1 < x["sma20"].shift(1))
    long1 = b1 >= 0.6 * r1
    pats = {
        "hammer": down & (lower >= 2 * body) & (upper <= 0.25 * rng) & (body > 0) & (body >= 0.1 * rng),
        "engulf": down & red.shift(1, fill_value=False) & green & (o <= c1) & (c >= o1) & (body > b1),
        "piercing": down & red.shift(1, fill_value=False) & long1 & green & (o < c1) & (c > (o1 + c1) / 2) & (c < o1),
        "morning": (c2 < x["sma20"].shift(2)) & (c2 < o2) & (b2 >= 0.6 * (h.shift(2) - l.shift(2)))
                   & (b1 <= 0.3 * b2) & green & (c > (o2 + c2) / 2),
        "harami": down & red.shift(1, fill_value=False) & long1 & green & (o >= c1) & (c <= o1) & (body <= 0.6 * b1),
        "soldiers": (c.shift(3) < x["sma20"].shift(3)) & green & green.shift(1, fill_value=False) & green.shift(2, fill_value=False)
                    & (c > c1) & (c1 > c2) & (o > o1) & (o < c1) & (o1 > o2) & (o1 < c2)
                    & (upper <= 0.3 * body) & (body >= 0.5 * rng),
    }
    return {k: v.fillna(False) for k, v in pats.items()}


# ---------------------------------------------------------------- signals
def signals(x):
    """Each value: boolean Series, True on the day the rule fires (buy side)."""
    c = x["c"]
    s = {}
    s["rsi"] = (x["rsi2"] < 10) & (c > x["sma200"])
    s["golden"] = (x["sma50"] > x["sma200"]) & (x["sma50"].shift(1) <= x["sma200"].shift(1))
    s["macd"] = (x["macdh"] > 0) & (x["macdh"].shift(1) <= 0) & (x["rsi14"] < 50)
    s["bb_squeeze"] = (x["bbw"].shift(1) < 8) & (c > x["bbu"])
    s["bb_bounce"] = (c.shift(1) <= x["bbl"].shift(1)) & (c > x["bbl"])
    s["volume"] = (c > x["hi20"]) & (x["vr"] >= 1.5)
    s["stoch"] = (x["k"] < 20) & (x["k"] > x["k"].shift(1)) & (x["k"].shift(1) < 20)
    for k, v in candles(x).items():
        s["k_" + k] = v
    return {k: v.fillna(False).astype(bool) for k, v in s.items()}


def debounce(mask):
    """Drop repeats within COOLDOWN trading days of the previous kept signal."""
    a = mask.to_numpy()
    out = np.zeros(len(a), dtype=bool)
    last = -10 ** 9
    for i in np.flatnonzero(a):
        if i - last > COOLDOWN:
            out[i] = True
            last = i
    return pd.Series(out, index=mask.index)


# ---------------------------------------------------------------- backtest
def trades(x, mask):
    """Rows: signal index i, entry next open, forward returns and the 20-day path."""
    o, c = x["o"].to_numpy(), x["c"].to_numpy()
    n = len(c)
    out = []
    for i in np.flatnonzero(mask.to_numpy()):
        if i + 1 >= n or not np.isfinite(o[i + 1]) or o[i + 1] <= 0:
            continue
        e = o[i + 1]
        rets = {h: (c[i + h] / e - 1) if i + h < n else None for h in HORIZONS}
        path = [float(c[i + k] / e - 1) for k in range(1, min(PATH_LEN, n - 1 - i) + 1)]
        out.append({"i": int(i), "entry": float(e), "rets": rets, "path": path})
    return out


def summarise(rets):
    r = np.array([v for v in rets if v is not None and np.isfinite(v)])
    if len(r) == 0:
        return {"n": 0}
    return {"n": int(len(r)), "win": round(float((r > 0).mean() * 100), 1),
            "avg": round(float(r.mean() * 100), 2), "med": round(float(np.median(r) * 100), 2),
            "p25": round(float(np.percentile(r, 25) * 100), 2), "p75": round(float(np.percentile(r, 75) * 100), 2)}
