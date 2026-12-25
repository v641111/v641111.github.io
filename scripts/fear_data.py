# -*- coding: utf-8 -*-
"""data/fear.json: the ZX fear index, 0 (euphoric) to 100 (panic), for every session since 2008.

    python scripts/fear_data.py

The plain average of six scores, each 0 to 100, higher when investors are more afraid:
  vix      the VIX
  term     VIX over the three-month VIX: above 1 when the worry is about right now
  mom      the S&P 500 against its own 125-day average, upside down
  breadth  share of the sector funds below their 50-day average
  junk     20-day return of Treasuries (IEF) less that of high-yield bonds (HYG)
  haven    20-day return of long Treasuries (TLT) less that of the S&P 500
All but breadth, which is a share already, are ranked against their own last three years
(WINDOW sessions). A day is only ever compared with days before it, so the past values are
what the index would have shown at the time. Equal weights and one window for all: nothing
here was tuned to the crashes it is later checked against.

Prices are Yahoo's, dividends included, except the two VIX indexes. The S&P 500 is SPY.
"""
import bisect
import datetime as dt
import json
import os
import statistics as st
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "fear.json")
UA = {"User-Agent": "Mozilla/5.0"}
NY = ZoneInfo("America/New_York")
WINDOW, FIRST = 756, 252
SECTORS = "XLK XLF XLV XLE XLI XLY XLP XLU XLB XLRE XLC".split()
KEYS = "vix term mom breadth junk haven".split()
PANIC, OVER = 80, 60          # an episode starts at PANIC and ends once the index is back under OVER
AHEAD = {"m1": 21, "m3": 63, "m6": 126, "y1": 252}


def history(s):
    """{day: (close, close with dividends)} for finished sessions."""
    u = ("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(s)
         + f"?period1=1041379200&period2={int(time.time())}&interval=1d&events=div")
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as f:
                r = json.load(f)["chart"]["result"][0]
            break
        except Exception:  # noqa: BLE001
            if i == 3:
                raise
            time.sleep(2 + 2 * i)
    c = r["indicators"]["quote"][0]["close"]
    a = (r["indicators"].get("adjclose") or [{}])[0].get("adjclose") or c
    now = dt.datetime.now(NY)
    out = {}
    for t, x, y in zip(r["timestamp"], c, a):
        d = dt.datetime.fromtimestamp(t, NY).date()
        if x is not None and y is not None and (d < now.date() or now.hour >= 17):
            out[d.isoformat()] = (x, y)
    return out


def rank(xs):
    """Where each value stands among its own last WINDOW values, itself included, 0 to 100."""
    w, out = [], []
    for i, v in enumerate(xs):
        if v is None:
            out.append(None)
            continue
        bisect.insort(w, v)
        if i >= WINDOW and xs[i - WINDOW] is not None:
            w.pop(bisect.bisect_left(w, xs[i - WINDOW]))
        out.append((bisect.bisect_left(w, v) + bisect.bisect_right(w, v)) / 2 / len(w) * 100 if len(w) >= FIRST else None)
    return out


def compute(D):
    """(days, index, six scores, six readings, S&P with dividends)."""
    days = sorted(D["SPY"])
    P = {}
    for s in D:
        last, row = None, []
        for d in days:                      # a missing day keeps the value before it
            last = D[s][d][0 if s[0] == "^" else 1] if d in D[s] else last
            row.append(last)
        P[s] = row
    n = len(days)

    def ma(x, i, k):
        return sum(x[i - k + 1:i + 1]) / k if i >= k - 1 and x[i - k + 1] else None

    def ret(x, i, k):
        return x[i] / x[i - k] - 1 if i >= k and x[i - k] else None
    raw = {k: [None] * n for k in KEYS}
    for i in range(n):
        raw["vix"][i] = P["^VIX"][i]
        if P["^VIX3M"][i]:
            raw["term"][i] = P["^VIX"][i] / P["^VIX3M"][i]
        m = ma(P["SPY"], i, 125)
        raw["mom"][i] = -(P["SPY"][i] / m - 1) if m else None
        z = [P[s][i] < m for s in SECTORS for m in [ma(P[s], i, 50)] if m]
        raw["breadth"][i] = (sum(z), len(z)) if z else None
        a, b = ret(P["HYG"], i, 20), ret(P["IEF"], i, 20)
        raw["junk"][i] = b - a if a is not None and b is not None else None
        a, b = ret(P["SPY"], i, 20), ret(P["TLT"], i, 20)
        raw["haven"][i] = b - a if a is not None and b is not None else None
    S = {k: rank(raw[k]) if k != "breadth" else [None if v is None else v[0] / v[1] * 100 for v in raw[k]] for k in KEYS}
    f = next(i for i in range(n) if all(S[k][i] is not None for k in KEYS))
    ix = [sum(S[k][i] for k in KEYS) / len(KEYS) for i in range(f, n)]
    return days[f:], ix, {k: S[k][f:] for k in KEYS}, {k: raw[k][f:] for k in KEYS}, P["SPY"][f:]


def after(S, i, k):
    return (S[i + k] / S[i] - 1) * 100 if i + k < len(S) else None


def bands(ix, S):
    """What the S&P 500 did after days in each fifth of the scale, and after any day."""
    out = []
    for lo, hi in [(0, 20), (20, 40), (40, 60), (60, 80), (80, 101), (0, 101)]:
        at = [i for i, v in enumerate(ix) if lo <= v < hi]
        r = dict(lo=lo, hi=min(hi, 100), share=round(len(at) / len(ix) * 100, 1))
        for k, n in AHEAD.items():
            x = [v for v in (after(S, i, n) for i in at) if v is not None]
            r[k] = [round(st.mean(x), 1), round(sum(v > 0 for v in x) / len(x) * 100)]
        out.append(r)
    return out


def episodes(days, ix, S):
    """Every time the index reached PANIC: the first day, the highest reading, how much further the S&P fell, what came later."""
    out, i, n = [], 0, len(ix)
    while i < n:
        if ix[i] < PANIC:
            i += 1
            continue
        j = i
        while j < n and ix[j] >= OVER:
            j += 1
        top = max(ix[i:j])
        lows = S[i:i + AHEAD["m6"] + 1]
        out.append(dict(d=days[i], end=days[j] if j < n else None, top=round(top), low=round((min(lows) / S[i] - 1) * 100, 1),
                        **{k: None if after(S, i, x) is None else round(after(S, i, x), 1) for k, x in AHEAD.items()}))
        i = j
    return out


def falls(days, ix, S, size=.10):
    """Every fall of the S&P 500 of `size` or more from a high: (peak day, low day, depth, highest index reading on the way)."""
    out, hi, lo = [], 0, 0
    for i in range(1, len(S) + 1):
        if i == len(S) or S[i] >= S[hi]:
            if S[lo] / S[hi] - 1 <= -size:
                out.append([days[hi], days[lo], round((S[lo] / S[hi] - 1) * 100, 1), round(max(ix[hi:i]))])
            hi = lo = i
        elif S[i] < S[lo]:
            lo = i
    return out


def main():
    names = ["SPY", "^VIX", "^VIX3M", "TLT", "IEF", "HYG", *SECTORS]
    with ThreadPoolExecutor(5) as ex:
        D = dict(zip(names, ex.map(history, names)))
    asof = max(D["SPY"])
    late = [s for s in names if max(D[s]) < asof]
    if late:                                # a score from yesterday's price would be a made-up number
        asof = min(max(D[s]) for s in names)
        D["SPY"] = {d: v for d, v in D["SPY"].items() if d <= asof}
        print(f"::warning::{', '.join(late)} end early; index computed to {asof}")
    days, ix, sc, raw, S = compute(D)
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            if json.load(f)["asof"] > days[-1]:
                raise RuntimeError(f"prices end on {days[-1]}, earlier than the page; keeping it")
    b = S[0]
    ends = [i for i in range(len(days)) if i == len(days) - 1 or days[i][:7] != days[i + 1][:7]]      # last session of each month
    cut = max(0, len(days) - WINDOW)
    v3 = [x for x in (D["^VIX"][d][0] for d in days[-WINDOW:] if d in D["^VIX"])]
    r = raw
    out = dict(
        updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), asof=days[-1], first=days[0], n=len(days),
        now=round(ix[-1], 1), prev=[[k, days[-1 - x], round(ix[-1 - x], 1)] for k, x in (("d1", 1), ("w1", 5), ("m1", 21), ("y1", 252))],
        parts={k: [round(sc[k][-1]), round(sc[k][-6])] for k in KEYS},
        read=dict(vix=round(r["vix"][-1], 2), vixmed=round(st.median(v3), 1), term=round(r["term"][-1], 3), mom=round(-r["mom"][-1] * 100, 1),
                  breadth=list(r["breadth"][-1]), junk=round(-r["junk"][-1] * 100, 1), haven=round(-r["haven"][-1] * 100, 1)),
        below=round(sum(x < ix[-1] for x in ix) / len(ix) * 100),
        m=dict(d=[days[i][:7] for i in ends], v=[round(max(ix[a:z + 1]), 1) for a, z in zip([0] + [i + 1 for i in ends], ends)], s=[round(S[i] / b * 100, 1) for i in ends]),
        y=dict(d=days[cut:], v=[round(x, 1) for x in ix[cut:]], s=[round(x / b * 100, 1) for x in S[cut:]]),
        bands=bands(ix, S), eps=episodes(days, ix, S), falls=falls(days, ix, S))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"fear index {out['now']} on {out['asof']}; {len(days)} sessions since {days[0]}, {len(out['eps'])} panics")


if __name__ == "__main__":
    main()
