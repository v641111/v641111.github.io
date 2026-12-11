# -*- coding: utf-8 -*-
"""Figures for the three strategy cards on the homepage -> data/strategies.json.

1. Stablecoin yield: the higher of two live quotes.
   - Robinhood Earn lends USDG through the Steakhouse USDG vault on Morpho
     (Robinhood Chain); DefiLlama tracks that vault daily, split into the
     lending yield and the incentive on top.
   - Coinbase pays a USDC reward to Coinbase One members; the rate is printed
     on coinbase.com/usdc.
   A source that fails keeps its last figure and is flagged stale.

2. Gold, monthly buying with a trend rule (GLD since 2005).
   Each month's money buys gold only while gold is above its 200-day average
   and that average is rising; otherwise the money, and any gold already held,
   sits in Treasury bills until the trend turns back up. Buying dips was
   tested first and did not help: no rule that waits for a pullback (below
   the 200-day, RSI, 5-20% off the high) beat plain monthly buying in both
   2005-2015 and 2016-2026. The trend rule gives up some return for a much
   shallower drawdown; the card says so.

3. S&P 500, monthly buying with a big-arrow boost (SPY since 1994).
   Buy every month; on the months whose buying day carries the site's big
   up-arrow (VIX above 30, or RSI(14) under 25 with SPY below its 200-day
   average) buy three times the usual amount. It beat plain monthly buying in
   1994-2009 and in 2010-2026, by a small margin.

Returns are money-weighted (the internal rate of return of the monthly
cash flows), which is what a person buying monthly would have earned.
"""
import datetime
import json
import os
import re
import sys
import urllib.request

import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "strategies.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
RH_POOL = "32f586b4-5358-5aa2-88ee-c842139e7023"   # Steakhouse USDG, Morpho, Robinhood Chain
GOLD_START, SPX_START = "2005-01-01", "1994-01-01"
BOOST = 3


def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


# ------------------------------------------------------------------ stablecoins
def robinhood():
    d = json.loads(get(f"https://yields.llama.fi/chart/{RH_POOL}"))["data"]
    last = d[-1]
    tail = [x["apy"] for x in d[-30:] if x.get("apy") is not None]
    return {"apy": round(last["apy"], 2), "base": round(last.get("apyBase") or 0, 2),
            "reward": round(last.get("apyReward") or 0, 2),
            "avg30": round(sum(tail) / len(tail), 2) if tail else None,
            "tvl": last.get("tvlUsd"), "date": last["timestamp"][:10]}


def coinbase():
    s = get("https://www.coinbase.com/usdc")
    vals = re.findall(r"(\d{1,2}\.\d{1,2})%\s*(?:APY|rewards)", s)
    if not vals:
        raise ValueError("no APY on the page")
    v = max(set(vals), key=vals.count)          # the figure the page repeats
    return {"apy": float(v), "date": datetime.date.today().isoformat()}


def stable(prev):
    out = {}
    for key, fn in (("rh", robinhood), ("cb", coinbase)):
        try:
            out[key] = fn()
        except Exception as ex:  # noqa: BLE001
            print(f"  [stable] {key} failed: {ex}")
            if prev.get(key):
                out[key] = dict(prev[key], stale=True)
    if out:
        out["best"] = max(out, key=lambda k: out[k]["apy"])
    return out


# ------------------------------------------------------------------ backtests
def history(t):
    import yfinance as yf
    h = yf.Ticker(t).history(period="max", auto_adjust=True)["Close"].dropna()
    h.index = h.index.tz_localize(None).normalize()
    return h


def rsi(s, n=14):
    d = s.diff()
    u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    v = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / v)


def xirr(flows):
    t0 = flows[0][0]
    ts = np.array([(d - t0).days / 365.25 for d, _ in flows])
    cf = np.array([c for _, c in flows])
    lo, hi = -0.9, 1.0
    for _ in range(200):
        m = (lo + hi) / 2
        if (cf / (1 + m) ** ts).sum() > 0:
            lo = m
        else:
            hi = m
    return round(m * 100, 2)


def dca(px, irx, start, boost=None, hold=None, k=BOOST):
    """Monthly buying from `start`. boost: bool series, buy k units on such
    buying days. hold: bool series, own the asset only while True, T-bills
    otherwise. Returns IRR, money put in, and the drawdown of a unit that
    follows the same rule (the NAV view)."""
    p = px[start:]
    r = irx.reindex(p.index).ffill().fillna(0) / 100
    b = boost.reindex(p.index).fillna(False).astype(bool) if boost is not None else None
    hs = hold.reindex(p.index).fillna(False).astype(bool) if hold is not None else None
    first = set(p.groupby([p.index.year, p.index.month]).head(1).index)
    cash = units = put = 0.0
    flows, prev = [], None
    for d, price in p.items():
        if prev is not None and cash > 0:
            cash *= 1 + r[prev] * (d - prev).days / 365
        prev = d
        if d in first:
            amt = k if (b is not None and b[d]) else 1.0
            flows.append((d, -amt))
            put += amt
            if hs is None:
                units += amt / price
            else:
                cash += amt
        if hs is not None:
            if hs[d] and cash > 0:
                units += cash / price
                cash = 0.0
            elif not hs[d] and units > 0:
                cash += units * price
                units = 0.0
    flows.append((p.index[-1], units * p.iloc[-1] + cash))
    # NAV of one dollar following the rule, for the drawdown
    ret = p.pct_change().fillna(0)
    if hs is not None:
        ret = ret.where(hs.shift(1, fill_value=False), r / 252)
    nav = (1 + ret).cumprod()
    yrs = (p.index[-1] - p.index[0]).days / 365.25
    return {"irr": xirr(flows), "put": put, "months": len(first),
            "mdd": round(float((nav / nav.cummax() - 1).min()) * 100, 1),
            "cagr": round((float(nav.iloc[-1]) ** (1 / yrs) - 1) * 100, 2)}


def gold(irx):
    px = history("GLD")
    ma = px.rolling(200).mean()
    trend = (px > ma) & (ma > ma.shift(20))
    hold = trend.shift(1, fill_value=False)        # act the session after the signal
    plain, rule = dca(px, irx, GOLD_START), dca(px, irx, GOLD_START, hold=hold)
    flips = trend.ne(trend.shift()).cumsum()
    since = trend.index[flips == flips.iloc[-1]][0]
    return {"irr": rule["irr"], "irr_plain": plain["irr"], "mdd": rule["mdd"],
            "mdd_plain": plain["mdd"], "cagr": rule["cagr"], "cagr_plain": plain["cagr"],
            "in_mkt": round(float(hold[GOLD_START:].mean()) * 100),
            "start": GOLD_START[:4], "end": px.index[-1].date().isoformat(),
            "hold": bool(trend.iloc[-1]), "since": since.date().isoformat(),
            "px": round(float(px.iloc[-1]), 2), "ma200": round(float(ma.iloc[-1]), 2),
            "vs_ma": round(float(px.iloc[-1] / ma.iloc[-1] - 1) * 100, 1)}


def spx(irx):
    px = history("SPY")
    vix = history("^VIX").reindex(px.index).ffill()
    R = rsi(px)
    ma = px.rolling(200).mean()
    big = (vix > 30) | ((R < 25) & (px < ma))
    plain, rule = dca(px, irx, SPX_START), dca(px, irx, SPX_START, boost=big)
    first = px[SPX_START:].groupby([px[SPX_START:].index.year,
                                    px[SPX_START:].index.month]).head(1).index
    boosted = [d for d in first if big.get(d, False)]
    return {"irr": rule["irr"], "irr_plain": plain["irr"], "mdd_plain": plain["mdd"],
            "extra": round((rule["put"] / plain["put"] - 1) * 100),
            "n_boost": len(boosted), "n_months": len(first),
            "last_boost": boosted[-1].strftime("%Y-%m") if boosted else None,
            "start": SPX_START[:4], "end": px.index[-1].date().isoformat(),
            "big_now": bool(big.iloc[-1]), "vix": round(float(vix.iloc[-1]), 1),
            "rsi": round(float(R.iloc[-1]), 1),
            "vs_ma": round(float(px.iloc[-1] / ma.iloc[-1] - 1) * 100, 1)}


def main():
    prev = {}
    if os.path.exists(OUT):
        prev = json.load(open(OUT, encoding="utf-8"))
    out = {"asof": datetime.date.today().isoformat(), "stable": stable(prev.get("stable", {}))}
    try:
        irx = history("^IRX")
        out["gold"] = gold(irx)
        out["spx"] = spx(irx)
    except Exception as ex:  # noqa: BLE001
        print(f"  [backtest] failed, keeping the last figures: {ex}")
        for k in ("gold", "spx"):
            if prev.get(k):
                out[k] = dict(prev[k], stale=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
