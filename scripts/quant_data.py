# -*- coding: utf-8 -*-
"""Quant strategy board: 36 fixed rules in five markets -> data/quant/*.json.

    python scripts/quant_data.py            # new prices, new figures
    python scripts/quant_data.py --offline  # figures again from the prices in data/quant/raw (testing)

Rules use their textbook settings and are frozen since launch. A signal is read at a close and traded at the
next close (LAG = 2: it earns from the session after that); each trade costs COST of what changes hands.

Prices. US funds and coins: the whole history from Yahoo every day. A-share and Hong Kong funds: both Yahoo and
Tencent have wrong days (Yahoo had the Nasdaq fund falling 11.6% on 2026-12-21, past the daily limit; Tencent's
adjusted prices shrink moves), so the history was cleaned once into data/quant/px.json and each run only redoes
its last days: Yahoo's move, or Tencent's where Yahoo has none or the two differ by more than two points.
The Hang Seng is the index plus the Tracker Fund's dividends, which Yahoo lists from 2013 on.

live.json is the record since launch: the position each rule asked for on the day it was published. It is only
ever added to, never recomputed, so a later change in prices or code cannot improve it.
"""
import datetime as dt
import itertools
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "quant")
US = "SPY QQQ EFA IEF TLT VNQ DBC GLD SLV XLK XLF XLV XLE XLI XLP XLY XLU XLB".split()
SECT = "XLK XLF XLV XLE XLI XLP XLY XLU XLB".split()
FACT = ["MTUM", "VLUE", "QUAL", "USMV"]
CN = {"CSI": ("510300.SS", "sh510300"), "ZZ5": ("510500.SS", "sh510500"), "CYB": ("159915.SZ", "sz159915"),
      "CGB": ("511010.SS", "sh511010"), "GOLD": ("518880.SS", "sh518880"), "NDX": ("513100.SS", "sh513100")}
START = {"us": "2006-12-29", "cn": "2013-12-31", "hk": "2013-12-31", "cr": "2015-06-01", "au": "2006-12-29"}
COST = {"us": .0005, "cn": .0005, "hk": .001, "cr": .001, "au": .0005}
YEAR = {"us": 252, "cn": 244, "hk": 246, "cr": 365, "au": 252}
CLOSE = {"us": ("America/New_York", 16, 20), "cn": ("Asia/Shanghai", 15, 10), "hk": ("Asia/Hong_Kong", 16, 20), "cr": ("UTC", 24, 0)}
LAG, REDO = 2, 10
NOW = dt.datetime.now(dt.timezone.utc)


# ---- prices
def get(url):
    for k in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25))
        except Exception:
            if k == 2:
                raise
            time.sleep(2 + 3 * k)


def done(mk):
    """The last date whose session is over in this market."""
    tz, h, m = CLOSE[mk]
    t = NOW.astimezone(ZoneInfo(tz))
    return (t.date() if (t.hour, t.minute) >= (h, m) else t.date() - dt.timedelta(1)).isoformat()


def yahoo(sym, mk, span="period1=0&period2=9999999999", events=False):
    r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?{span}&interval=1d&events=div")["chart"]["result"][0]
    off, end = r["meta"]["gmtoffset"], done(mk)
    day = lambda t: (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t + off)).date().isoformat()  # noqa: E731
    if events:
        return {day(int(v["date"])): v["amount"] for v in r.get("events", {}).get("dividends", {}).values()}
    c = r["indicators"]["quote"][0]["close"]
    a = r["indicators"].get("adjclose", [{}])[0].get("adjclose") or c
    return {day(t): float(y) for t, x, y in zip(r["timestamp"], c, a) if x and y and day(t) <= end}


def tencent(code, mk, adj="hfq"):
    d = get(f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,90,{adj}")["data"][code]
    return {k[0]: float(k[2]) for k in d.get(adj + "day") or d.get("day") or [] if k[0] <= done(mk)}


def extend(old, yh, tx, extra=None):
    """Redo the last REDO sessions of a cleaned growth index and add the new ones. old: [(date, value)]."""
    keep = old[:-REDO]
    last, v = keep[-1]
    out = [list(x) for x in keep]
    was = dict(old)
    for d in sorted(x for x in {*yh, *tx, *was} if x > last):
        p = out[-1][0]
        ry = yh[d] / yh[p] - 1 if d in yh and p in yh else None
        rt = tx[d] / tx[p] - 1 if d in tx and p in tx else None
        r = rt if ry is None or (rt is not None and abs(ry - rt) > .02) else ry
        if r is None:
            if d not in was or p not in was:
                continue
            r = was[d] / was[p] - 1
        elif extra:
            r += extra.get(d, 0)
        if abs(r) > .31:
            raise ValueError(f"{d}: moved {r:.0%}")
        v *= 1 + r
        out.append([d, v])
    return out


def china():
    """data/quant/px.json brought up to date; a market whose sources fail keeps yesterday's."""
    f = os.path.join(OUT, "px.json")
    px = json.load(open(f, encoding="utf-8"))

    def pull(j):
        mk, k, y, t = j
        try:
            a = yahoo(y, mk, "range=6mo")
        except Exception as e:
            print(f"::warning::quant: Yahoo {y}: {e}")
            a = {}
        try:
            b = tencent(t, mk, "" if k == "HSI" else "hfq")
        except Exception as e:
            print(f"::warning::quant: Tencent {t}: {e}")
            b = {}
        # the index has no adjustment, so Tencent's own figure leads and Yahoo only fills in
        return mk, k, ({} if b else a) if k == "HSI" else a, b
    jobs = [("cn", k, y, t) for k, (y, t) in CN.items()] + [("hk", "HSI", "^HSI", "hkHSI"), ("hk", "HST", "3033.HK", "hk03033")]
    with ThreadPoolExecutor(4) as p:
        got = {(m, k): (a, b) for m, k, a, b in p.map(pull, jobs)}
    div = yahoo("2800.HK", "hk", "range=6mo", True)
    raw = tencent("hk02800", "hk", "")
    div = {d: x / raw[max(q for q in raw if q < d)] for d, x in div.items() if any(q < d for q in raw)}
    for mk, lead in (("cn", "CSI"), ("hk", "HSI")):
        try:
            new = {}
            for k in [x for x in px[mk] if x != "d"]:
                old = [(d, v) for d, v in zip(px[mk]["d"], px[mk][k]) if v is not None]
                new[k] = dict(extend(old, *got[mk, k], div if k == "HSI" else None))
            days = sorted(new[lead])
            end = min(max(v) for v in new.values())          # every fund must have the last day
            days = [d for d in days if d <= max(end, px[mk]["d"][-1])]
            box = {"d": days}
            for k, v in new.items():
                cur, row = None, []
                for d in days:
                    cur = v.get(d, cur)
                    row.append(None if cur is None else float(f"{cur:.7g}"))
                box[k] = row
            px[mk] = box
        except Exception as e:
            print(f"::warning::quant: {mk} prices kept from {px[mk]['d'][-1]}: {e}")
    write("px.json", px)


def frame(d):
    f = pd.DataFrame(d).sort_index()
    f.index = pd.to_datetime(f.index)
    last = min(f[c].last_valid_index() for c in f)           # a fund whose last close is late holds the day back
    return f.loc[:last]


def load(offline):
    raw = os.path.join(OUT, "raw.json")                      # only for --offline, not committed
    if offline:
        got = json.load(open(raw, encoding="utf-8"))
    else:
        china()
        syms = [(s, "us") for s in US + FACT] + [("^IRX", "us"), ("BTC-USD", "cr"), ("ETH-USD", "cr")]
        with ThreadPoolExecutor(4) as p:
            got = dict(zip([s for s, _ in syms], p.map(lambda x: yahoo(*x), syms)))
        if "--keep" in sys.argv:
            json.dump(got, open(raw, "w", encoding="utf-8"))
    P = frame({s: got[s] for s in US})
    P = P[P.SPY.notna()].ffill(limit=5)
    rf = (pd.Series(got["^IRX"]) / 100 / 252)
    rf.index = pd.to_datetime(rf.index)
    X = frame({"BTC": got["BTC-USD"], "ETH": got["ETH-USD"]})
    Q = frame({s: got[s] for s in FACT + ["SPY"]}).dropna()
    px = json.load(open(os.path.join(OUT, "px.json"), encoding="utf-8"))
    C, K = [pd.DataFrame({k: v for k, v in px[m].items() if k != "d"}, index=pd.to_datetime(px[m]["d"]), dtype=float) for m in ("cn", "hk")]
    # New York closes after Hong Kong, so a Hong Kong day only knows the US close before it
    for k in ("SPY", "IEF", "GLD", "TLT"):
        K[k] = pd.merge_asof(pd.DataFrame(index=K.index), P[[k]].dropna(), left_index=True, right_index=True, allow_exact_matches=False)[k]
    return P, rf.reindex(P.index).ffill().fillna(0), C, K, X, Q


# ---- building blocks
def ma(p, n):
    return p.rolling(n).mean()


def one(s, w):
    return pd.DataFrame({s: w * 1.})


def month_ends(x):
    """Each month's last session; the running month only once its last weekday is over."""
    m = x.groupby([x.index.year, x.index.month]).tail(1)
    nxt = x.index[-1] + pd.offsets.BDay(1)
    return m if nxt.month != x.index[-1].month else m[:-1]


def week_ends(x):
    w = x.groupby([x.index.isocalendar().year, x.index.isocalendar().week]).tail(1)
    return w if w.index[-1].dayofweek >= 4 else w[:-1]


def hold(enter, leave):
    h, o = 0, []
    for a, b in zip(enter, leave):
        h = 0 if h and b else 1 if not h and a else h
        o.append(h)
    return pd.Series(o, enter.index) * 1.


def rsi2(p):
    r = p.pct_change(fill_method=None)
    u, d = r.clip(lower=0).ewm(alpha=.5).mean(), (-r.clip(upper=0)).ewm(alpha=.5).mean()
    return 100 - 100 / (1 + u / d)


def dip(p):
    return hold((p > ma(p, 200)) & (rsi2(p) < 10), p > ma(p, 5))


def turtle(p):
    return hold(p >= p.rolling(20).max(), p <= p.rolling(10).min())


def calm(p, k, target, year):
    """Hold less when it swings more, in steps of 10%."""
    w = (target / (p.pct_change(fill_method=None).rolling(k).std() * year ** .5)).clip(upper=1)
    return (w * 10).round() / 10


def above(p, cols, n, share):
    return month_ends((p[cols] > ma(p[cols], n)) * share)


def strongest(m, alt=None, top=1):
    """Rows of past returns -> the `top` best in equal parts; all falling -> alt, or cash."""
    m = m.dropna()
    w = pd.DataFrame(0., m.index, [*m.columns, *([alt] if alt else [])])
    for t in m.index:
        b = m.loc[t].nlargest(top)
        if top > 1 or b.iloc[0] > 0:
            w.loc[t, b.index] = 1 / top
        elif alt:
            w.loc[t, alt] = 1
    return w


def past(p, k):
    return p / p.shift(k) - 1


def rules(P, rf, C, K, X):
    """id, market, what it is compared with, weights by date."""
    s, q, b, u = P.SPY, P.QQQ, X.BTC, P.GLD
    quarter = pd.DataFrame(.25, u.dropna().index, ["SPY", "TLT", "GLD"])   # the fourth quarter is cash
    cash = (1 + rf).cumprod()
    d = pd.DataFrame({"s": past(s, 252), "e": past(P.EFA, 252), "c": past(cash, 252)})
    d = month_ends(d).dropna()
    dual = pd.DataFrame(0., d.index, ["SPY", "EFA", "IEF"])
    for t, r in d.iterrows():
        dual.loc[t, "IEF" if not r.s > r.c else "SPY" if r.s >= r.e else "EFA"] = 1
    wk = X[X.index.dayofweek == 6]                           # coins trade every day: Sunday's close ends the week
    c3, h, t = C.CSI, K.HSI, K.HST.dropna()
    m3 = month_ends(c3)
    win = pd.Series([1. if i.month in (10, 11, 12, 1, 2, 3) else 0. for i in m3.index], m3.index)
    g5, u4, c4, k4 = ["SPY", "EFA", "IEF", "VNQ", "DBC"], ["SPY", "QQQ", "GLD", "TLT"], ["CSI", "NDX", "GOLD", "CGB"], ["HSI", "SPY", "GLD", "TLT"]
    return [
        ("sp200", "us", "SPY", one("SPY", s > ma(s, 200))),
        ("score", "us", "QQQ", one("QQQ", sum((q > ma(q, k)) * 1. for k in (50, 150, 200)) / 3)),
        ("vol", "us", "QQQ", one("QQQ", calm(q, 20, .15, 252))),
        ("sector", "us", "SPY", strongest(month_ends(past(P[SECT], 252)), top=3)),
        ("dual", "us", "SPY", dual),
        ("gtaa", "us", "SPY", above(P, g5, 210, .2)),
        ("four", "us", "SPY", above(P, u4, 210, .25)),
        ("rsi", "us", "SPY", one("SPY", dip(s))),
        ("c250", "cn", "CSI", one("CSI", c3 > ma(c3, 250))),
        ("cvol", "cn", "CSI", one("CSI", calm(c3, 20, .15, 245))),
        ("c28", "cn", "CSI", strongest(week_ends(past(C[["CSI", "ZZ5"]], 20)), "CGB")),
        ("cetf", "cn", "CSI", strongest(week_ends(past(C[["CSI", "CYB", "NDX", "GOLD"]], 20)))),
        ("ctur", "cn", "CYB", one("CYB", turtle(C.CYB))),
        ("cwin", "cn", "CSI", one("CSI", win)),
        ("c4", "cn", "CSI", above(C, c4, 205, .25)),
        ("h200", "hk", "HSI", one("HSI", h > ma(h, 200))),
        ("hvol", "hk", "HSI", one("HSI", calm(h, 20, .15, 246))),
        ("htur", "hk", "HSI", one("HSI", turtle(h))),
        ("hrsi", "hk", "HSI", one("HSI", dip(h))),
        ("hus", "hk", "HSI", strongest(month_ends(past(K[["HSI", "SPY"]], 250)), "IEF")),
        ("h4", "hk", "HSI", above(K, k4, 205, .25)),
        ("htec", "hk", "HST", one("HST", t > ma(t, 200))[199:]),
        ("b200", "cr", "BTC", one("BTC", b > ma(b, 200))),
        ("b20w", "cr", "BTC", one("BTC", wk.BTC > ma(wk.BTC, 20))),
        ("turtle", "cr", "BTC", one("BTC", turtle(b))),
        ("vote", "cr", "BTC", one("BTC", sum((b > b.shift(k)) * 1. for k in (30, 60, 120, 200)) / 4)),
        ("bvol", "cr", "BTC", one("BTC", calm(b, 30, .4, 365))),
        ("rot", "cr", "BTC", strongest(past(wk, 9))),
        ("g200", "au", "GLD", one("GLD", u > ma(u, 200))),
        ("g10m", "au", "GLD", one("GLD", month_ends(u > ma(u, 210)))),
        ("gtur", "au", "GLD", one("GLD", turtle(u))),
        ("gsil", "au", "GLD", strongest(month_ends(past(P[["GLD", "SLV"]], 252)), "IEF")),
        ("gspy", "au", "GLD", strongest(month_ends(past(P[["GLD", "SPY"]], 252)), "IEF")),
        ("grsi", "au", "GLD", one("GLD", dip(u))),
        ("gvol", "au", "GLD", one("GLD", calm(u, 20, .15, 252))),
        ("gperm", "au", "GLD", quarter)]


# ---- results
def spans(idx):
    """Window -> returns after this date count."""
    e, o = idx[-1], {"all": None}
    for y in (10, 5, 3, 1):
        s = e - pd.DateOffset(years=y)
        if idx[0] <= s:
            o[str(y)] = s
    o["y"] = pd.Timestamp(e.year - 1, 12, 31)
    return o


def stat(r, year, plain=False):
    """Yearly return (or, for short spans, the plain change) and deepest fall, in percent."""
    e = np.concatenate([[1], (1 + r).cumprod()])
    c = e[-1] if plain else e[-1] ** (year / len(r))
    return [round(float(c - 1) * 100, 1), round(float((e / np.maximum.accumulate(e) - 1).min()) * 100, 1)]


def windows(r, year):
    return {k: stat(r if s is None else r[r.index > s], year, k in ("1", "y")) for k, s in spans(r.index).items() if s is None or len(r[r.index > s])}


def weeks(x):
    return x.groupby([x.index.isocalendar().year, x.index.isocalendar().week]).tail(1)


def sig(x, n=5):
    return [float(f"{v:.{n}g}") for v in x]


def days(ix):
    return [str(d.date()) for d in ix]


def earn(W, R, cash, cost):
    """Weights decided at each close -> (weights that earned, daily returns)."""
    A = W.shift(LAG).fillna(0)
    turn = A.diff().abs().sum(axis=1).fillna(0)
    return A, turn, (A * R[W.columns].fillna(0)).sum(axis=1) + (1 - A.sum(axis=1)).clip(lower=0) * cash - turn * cost


def factors(Q):
    """US factor funds: every mix a reader can tick, in equal parts or only the strongest of the past half year."""
    R, end, start = Q.pct_change().fillna(0), Q.index[-1], pd.Timestamp("2014-01-31")
    A, M = R[FACT].values, past(Q[FACT], 126).values
    ends = [Q.index.get_loc(i) for i in month_ends(Q).index if i < end or month_ends(Q).index[-1] == end]
    day0 = Q.index[Q.index >= (end - pd.DateOffset(years=1)).replace(day=1) - pd.Timedelta(days=5)][0]

    def run(S, top):
        w, out, held, due = np.zeros(4), np.zeros(len(Q)), np.zeros(len(Q), int), {}
        w[S] = 1 / len(S)
        for i in ends:
            t = np.zeros(4)
            if top:
                if np.isnan(M[i]).any():
                    continue
                t[max(S, key=lambda s: M[i][s])] = 1
            else:
                t[S] = 1 / len(S)
            due[i + 1] = t
        for i in range(1, len(Q)):
            g = (w * A[i]).sum()
            w, c = w * (1 + A[i]) / (1 + g), 0
            held[i] = w.argmax()
            if i in due:
                c, w = np.abs(due[i] - w).sum() * COST["us"], due[i].copy()
            out[i] = (1 + g) * (1 - c) - 1
        return pd.Series(out, Q.index), pd.Series(held, Q.index)

    def lines(r):
        e = (1 + r[r.index > start]).cumprod()
        return dict(e=sig(weeks(e)), q=sig(e[e.index >= day0], 6))
    page, curve = {"c": {}}, {"s": {}}
    r = R.SPY
    e = weeks(r[r.index > start])
    curve.update(d=days(e.index), q=days(r.index[r.index >= day0]), b=lines(r))
    page["spy"] = windows(r[r.index > start], 252)
    for n in range(1, 5):
        for S in itertools.combinations(range(4), n):
            for top in ((0, 1) if n > 1 else (0,)):
                k = "".join(map(str, S)) + "et"[top]
                r, h = run(list(S), top)
                page["c"][k] = dict(w=windows(r[r.index > start], 252))
                curve["s"][k] = lines(r)
                if top:
                    page["c"][k]["now"] = int(max(S, key=lambda s: M[ends[-1]][s]))
                    h = h[h.index > start]
                    curve["s"][k].update(h="".join(map(str, weeks(h))), hq="".join(map(str, h[h.index >= day0])))
    Y = R[R.index > "2013-12-31"]
    page["y"] = {str(y): [round(float((1 + g[c]).prod() - 1) * 100, 1) for c in FACT + ["SPY"]] for y, g in Y.groupby(Y.index.year)}
    page.update(h=[round(float(x) * 100, 1) for x in M[-1]], asof=str(end.date()))
    return page, curve


def write(name, o):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))


def read(name, empty):
    f = os.path.join(OUT, name)
    return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else empty


def main():
    offline = "--offline" in sys.argv
    P, rf, C, K, X, Q = load(offline)
    PX, zero = {"us": P, "cn": C, "hk": K, "cr": X, "au": P}, lambda x: pd.Series(0., x.index)
    old = read("page.json", {})
    live = read("live.json", {"start": {}, "log": {}})
    out = {"asof": {}, "start": live["start"], "s": {}, "b": {}}
    all_rules, curves = rules(P, rf, C, K, X), {}
    for mk, px in PX.items():
        cash, year = rf if mk in ("us", "au") else zero(px), YEAR[mk]
        R = px.pct_change(fill_method=None)
        idx = R.index[R.index > START[mk]]
        asof = str(idx[-1].date())
        if asof < old.get("asof", {}).get(mk, ""):
            raise SystemExit(f"::error::quant: {mk} prices end on {asof}, before what is published")
        out["asof"][mk] = asof
        live["start"].setdefault(mk, asof)
        day0 = idx[idx >= (idx[-1] - pd.DateOffset(years=1)).replace(day=1) - pd.Timedelta(days=12)][0]
        box = curves[mk] = {"d": days(weeks(pd.Series(0, idx)).index), "q": days(idx[idx >= day0]), "b": {}, "s": {}}

        def lines(r):
            e = (1 + r).cumprod()
            return e, dict(o=len(box["d"]) - len(weeks(e)), e=sig(weeks(e)), q=sig(e[e.index >= day0], 6))

        def years(r):
            return {str(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)}
        for b in sorted({x[2] for x in all_rules if x[1] == mk}):
            r = R[b][idx].dropna() if R[b][idx].isna().sum() > 20 else R[b][idx].fillna(0)
            if mk != "cr" and r.abs().max() > .25:
                raise SystemExit(f"::error::quant: {b} moved {r.abs().max():.0%} on {r.abs().idxmax().date()}")
            out["b"][b] = dict(w=windows(r, year), y=years(r))
            box["b"][b] = lines(r)[1]
            was = old.get("b", {}).get(b, {}).get("w", {}).get("all")
            if was and abs(was[0] - out["b"][b]["w"]["all"][0]) > 1.5 and len(r) > 1500:
                raise SystemExit(f"::error::quant: {b} history changed, yearly {was[0]} -> {out['b'][b]['w']['all'][0]}")
        for sid, m, bn, w in all_rules:
            if m != mk:
                continue
            W = w.reindex(R.index).ffill()
            first = W.dropna(how="all").index[0]
            W = W.fillna(0)
            A, turn, r = earn(W, R, cash, COST[mk])
            r = r[idx[idx >= first + pd.Timedelta(days=3)]] if first > idx[0] else r[idx]
            tot, turn = A.loc[r.index].sum(axis=1), turn[r.index]
            e, box["s"][sid] = lines(r)
            box["s"][sid].update(p=[round(float(x) * 100) for x in weeks(tot)], pq=[round(float(x) * 100) for x in tot[tot.index >= day0]])
            stats = windows(r, year)
            for k, s in spans(r.index).items():
                a = tot if s is None else tot[tot.index > s]
                n = (turn[a.index] > 1e-9).sum() / (1 if k in ("1", "y") else len(a) / year)
                stats[k] += [round(float(a.mean()) * 100), round(float(n), 1)]
            # what the newest close asks for, and since when
            ch = W.round(4).ne(W.round(4).shift()).any(axis=1)
            d0 = W.index[ch][-1]
            i0 = W.index.get_loc(d0)
            show = lambda z: {k: round(float(x) * 100) for k, x in z.items() if x > 1e-6}  # noqa: E731
            out["s"][sid] = dict(m=mk, b=bn, w=stats, y=years(r), now=show(W.iloc[-1]), prev=show(W.iloc[i0 - 1]), since=str(d0.date()) if i0 and d0 > first else None)
            if set(out["b"][bn]["w"]) - set(stats) or first > idx[0]:      # the benchmark over this rule's own life
                out["s"][sid]["bw"] = stat(R[bn][r.index].fillna(0), year)
            # the record since launch
            log = live["log"].setdefault(sid, [])
            now = {k: round(float(x), 4) for k, x in W.iloc[-1].items() if x > 1e-6}
            if not log or (asof > log[-1][0] and now != log[-1][1]):
                log.append([asof, now])
            t0 = pd.Timestamp(live["start"][mk])
            L = pd.DataFrame(0., R.index[R.index >= t0], W.columns)
            for d, z in log:
                L.loc[L.index >= d] = 0.
                for k, x in z.items():
                    L.loc[L.index >= d, k] = x
            if len(L) > LAG:
                _, _, g = earn(L, R.loc[L.index], cash.loc[L.index], COST[mk])
                g = g.iloc[LAG:]
                out["s"][sid]["lv"] = [stat(g, year, True)[0], stat(R[bn][g.index].fillna(0), year, True)[0], len(g)]
    # what the page says about how fragile two A-share rules are
    R = C.pct_change(fill_method=None)
    ix = R.index[R.index > START["cn"]]
    pool = strongest(week_ends(past(C[["CSI", "CYB", "NDX", "GOLD"]], 60))).reindex(R.index).ffill().fillna(0)
    c4 = R[["CSI", "NDX", "GOLD", "CGB"]].mean(axis=1)[ix]
    out["x"] = dict(cetf60=stat(earn(pool, R, zero(C), COST["cn"])[2][ix], 244)[0], ndx=stat(R.NDX[ix].fillna(0), 244)[0], eq4=stat(c4, 244))
    out["f"], curves["f"] = factors(Q)
    write("page.json", out)
    write("live.json", live)
    for k, v in curves.items():
        write(k + ".json", v)
    print("quant:", out["asof"], "factors", out["f"]["asof"], "launched", live["start"])


if __name__ == "__main__":
    main()
