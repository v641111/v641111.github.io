# -*- coding: utf-8 -*-
"""Figures for the three strategy cards on the homepage -> data/strategies.json.

1. Stablecoin yield: the highest of five live quotes, refreshed daily.
   - Robinhood Earn lends USDG through the Steakhouse USDG vault on Morpho
     (Robinhood Chain); DefiLlama tracks that vault daily, split into the
     lending yield and the incentive on top.
   - Coinbase has two tiers, both read from coinbase.com/earn: the plain USDC
     reward for holding (higher for Coinbase One members), and USDC lending
     through Morpho, whose advertised "up to" rate is the best vault plus a
     Coinbase One boost.
   - Kraken pays a reward on USDG held on the exchange; the Kraken+ and
     standard rates are printed on its support page.
   - Ethena's sUSDe (staked USDe) is the largest onchain dollar yield that
     is not plain lending; DefiLlama tracks it. It is paid from futures
     funding, not loans, and takes 7 days to unstake; the card says so.
   PayPal also pays about 4% on PYUSD, but its page refuses scripted reads,
   so it is not on the card. A source that fails keeps its last figure and
   is flagged stale.

2. Gold, monthly buying with an RSI top-up (GLD since 2005).
   On the first trading day of each month, buy as usual; if gold's 14-day
   RSI is below 45 that day, buy three times the usual amount. That is
   about one month in three. It beat plain monthly buying in every 5-year
   window tested (2005-10, 2011-15, 2016-20, 2021-26), by a small margin,
   and the neighbouring thresholds (40-50) give much the same result.
   The first version held gold only in an uptrend and parked the money in
   T-bills otherwise. It cut the drawdown but returned less than plain
   monthly buying, so it was dropped (2026-12-11). Buying extra on the
   site's gold ▲ arrows, below the 200-day average, or 5-10% off the high
   all lost in at least one period.

3. S&P 500, monthly buying plus the site's up-arrows (SPY since 1994).
   Buy every month; on any day the technical chart prints a ▲ (big or
   normal, from picks_ta.analyse, the same engine that draws the arrows on
   the VOO page the card links to) put in three extra months' worth. 27
   arrows in 33 years. A first version boosted on raw VIX>30 days and did a
   little better, but its buy days did not match the arrows on the chart the
   user clicks through to, so the arrows themselves are the rule. The edge
   over plain monthly buying is small, and the card says so.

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
SUSDE_POOL = "66985a81-9c51-46ca-9977-42b4fe7bc6df"  # Ethena sUSDe, Ethereum
GOLD_START, SPX_START = "2005-01-01", "1994-01-01"
GOLD_RSI = 45     # buy 3x on a monthly buying day when gold RSI(14) is below this
EXTRA = 3        # months of money added on an arrow day


def get(url, timeout=30):
    # coinbase.com answers 403 to a bare User-Agent; these are what a browser sends
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


# ------------------------------------------------------------------ stablecoins
def llama(pool):
    d = json.loads(get(f"https://yields.llama.fi/chart/{pool}"))["data"]
    last = d[-1]
    tail = [x["apy"] for x in d[-30:] if x.get("apy") is not None]
    return {"apy": round(last["apy"], 2), "base": round(last.get("apyBase") or 0, 2),
            "reward": round(last.get("apyReward") or 0, 2),
            "avg30": round(sum(tail) / len(tail), 2) if tail else None,
            "tvl": last.get("tvlUsd"), "date": last["timestamp"][:10]}


def robinhood():
    return llama(RH_POOL)


def ethena():
    return llama(SUSDE_POOL)


def _text(html_):
    import html as H
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html_, flags=re.S)
    return H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


_CB = {}


def _cb_page():
    if "s" not in _CB:
        # /earn answers 403 to urllib (its TLS handshake, not its headers) but
        # not to requests, which yfinance already pulls in
        import requests
        r = requests.get("https://www.coinbase.com/earn", headers={"User-Agent": UA}, timeout=30)
        r.raise_for_status()
        _CB["s"] = r.text
    return _CB["s"]


def _cbfield(s, name):
    m = re.search(name + r'\\*"\s*:\s*\\*"([0-9.]+)%?\\*"', s)
    return float(m.group(1)) if m else None


def coinbase():
    """Tier 1: the reward for simply holding USDC."""
    s = _cb_page()
    one, base = _cbfield(s, "cbOneRate"), _cbfield(s, "baseRate")
    if one is None:
        m = re.search(r"Earn unlimited (\d{1,2}\.\d{1,2})% rewards", _text(s))
        one = float(m.group(1)) if m else None
    if one is None:
        raise ValueError("no USDC reward rate on coinbase.com/earn")
    return {"apy": one, "std": base, "date": datetime.date.today().isoformat()}


def coinbase_lend():
    """Tier 2: lending USDC through Morpho from the Coinbase app."""
    s = _cb_page()
    m = re.search(r"withoutCb1.{0,400}?apy\\*\":\\*\"([0-9.]+)", s, re.S)
    up = re.search(r"cb1ApyUplift\\*\":\\*\"([0-9.]+)", s)
    if m:
        std = float(m.group(1)) * 100
        uplift = float(up.group(1)) * 100 if up else 0.0
        return {"apy": round(std + uplift, 2), "std": round(std, 2), "boost": round(uplift, 2),
                "date": datetime.date.today().isoformat()}
    m = re.search(r"Lend your USDC\. Earn up to (\d{1,2}\.\d{1,2})%", _text(s))
    if not m:
        raise ValueError("no lending rate on coinbase.com/earn")
    return {"apy": float(m.group(1)), "std": None, "boost": None, "date": datetime.date.today().isoformat()}


def kraken():
    t = _text(get("https://support.kraken.com/articles/stablecoin-rewards"))
    m = re.search(r"earn on USDG\?.{0,80}?Kraken\+ subscribers:\s*Earn up to (\d{1,2}(?:\.\d{1,2})?)%"
                  r".{0,120}?Non-subscribers\s*:\s*Earn up to (\d{1,2}(?:\.\d{1,2})?)%", t, re.S)
    if not m:
        raise ValueError("no USDG rate on Kraken's page")
    return {"apy": float(m.group(1)), "std": float(m.group(2)), "date": datetime.date.today().isoformat()}


def stable(prev):
    out = {}
    for key, fn in (("rh", robinhood), ("cbl", coinbase_lend), ("cb", coinbase),
                    ("kr", kraken), ("ena", ethena)):
        try:
            out[key] = fn()
        except Exception as ex:  # noqa: BLE001
            print(f"  [stable] {key} failed: {ex}")
            if prev.get(key):
                out[key] = dict(prev[key], stale=True)
    if out:
        out["best"] = max(out, key=lambda k: out[k]["apy"])
        out["order"] = sorted((k for k in out if k != "best"), key=lambda k: -out[k]["apy"])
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


def dca(px, irx, start, boost=None, hold=None, k=EXTRA):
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
    R = rsi(px)
    low = R < GOLD_RSI
    plain, rule = dca(px, irx, GOLD_START), dca(px, irx, GOLD_START, boost=low, k=EXTRA)
    win = {}
    for a, b in (("2005", "2010"), ("2011", "2015"), ("2016", "2020"), ("2021", "2026")):
        q = px[f"{a}-01-01":f"{b}-12-31"]
        win[f"{a}-{b[2:]}"] = round(dca(q, irx, f"{a}-01-01", boost=low, k=EXTRA)["irr"]
                                    - dca(q, irx, f"{a}-01-01")["irr"], 2)
    p = px[GOLD_START:]
    first = p.groupby([p.index.year, p.index.month]).head(1).index
    hits = [d for d in first if low.get(d, False)]
    this = first[-1]
    return {"irr": rule["irr"], "irr_plain": plain["irr"], "win": win,
            "extra": round((rule["put"] / plain["put"] - 1) * 100),
            "n_boost": len(hits), "n_months": len(first),
            "this_month": this.date().isoformat(), "this_boost": bool(low.get(this, False)),
            "this_rsi": round(float(R[this]), 1),
            "start": GOLD_START[:4], "end": px.index[-1].date().isoformat(),
            "rsi": round(float(R.iloc[-1]), 1), "th": GOLD_RSI}


def arrow_dca(px, start, days, extra):
    p = px[start:]
    first = set(p.groupby([p.index.year, p.index.month]).head(1).index)
    ds = set(days)
    units, flows = 0.0, []
    for d, price in p.items():
        amt = (1.0 if d in first else 0.0) + (extra if d in ds else 0.0)
        if amt:
            flows.append((d, -amt))
            units += amt / price
    put = -sum(c for _, c in flows)
    flows.append((p.index[-1], units * p.iloc[-1]))
    return xirr(flows), put, len(first)


def spx(irx):
    import yfinance as yf
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import picks_ta as ta
    o = yf.Ticker("SPY").history(period="max", auto_adjust=False)
    o.index = o.index.tz_localize(None).normalize()
    px = o["Adj Close"].dropna() if "Adj Close" in o else history("SPY")
    ohlc = o[["Open", "High", "Low", "Close", "Volume"]].dropna()
    vix = history("^VIX")
    r = ta.analyse(ohlc, px.reindex(ohlc.index), dict(spy=ohlc["Close"], vix=vix))
    ups = [a for a in r["arrows"] if a["up"] and a["d"] >= pd.Timestamp(SPX_START)]
    plain, put0, months = arrow_dca(px, SPX_START, [], 0)
    rule, put1, _ = arrow_dca(px, SPX_START, [a["d"] for a in ups], EXTRA)
    half = {}
    for a, b in (("1994-01-01", "2009-12-31"), ("2010-01-01", "2026-12-31")):
        q = px[a:b]
        half[a[:4]] = round(arrow_dca(q, a, [x["d"] for x in ups if a <= str(x["d"].date()) <= b], EXTRA)[0]
                            - arrow_dca(q, a, [], 0)[0], 2)
    # what the card says about today comes from VOO, the chart the card links
    # to (VOO starts in 2010, so its pivots can put an arrow a few days off SPY's)
    try:
        v = yf.Ticker("VOO").history(period="max", auto_adjust=False)
        v.index = v.index.tz_localize(None).normalize()
        v = v[v.index >= "2004-01-01"]
        rv = ta.analyse(v[["Open", "High", "Low", "Close", "Volume"]].dropna(), v["Adj Close"],
                        dict(spy=ohlc["Close"], vix=vix))
        vpx = v["Adj Close"]
    except Exception as ex:  # noqa: BLE001
        print(f"  [spx] VOO arrows failed, using SPY's: {ex}")
        rv, vpx = r, px
    vups = [x for x in rv["arrows"] if x["up"]]
    last = vups[-1] if vups else None
    today = rv["arrows"][-1] if rv["arrows"] and rv["arrows"][-1]["d"] == vpx.index[-1] else None
    return {"irr": rule, "irr_plain": plain, "extra": round((put1 / put0 - 1) * 100),
            "n_up": len(ups), "n_big": sum(1 for a in ups if a["st"]), "n_months": months, "half": half,
            "last": ({"d": last["d"].date().isoformat(), "big": bool(last["st"]),
                      "since": round(float(vpx.iloc[-1] / vpx[last["d"]] - 1) * 100, 1)} if last else None),
            "today": bool(today and today["up"]),
            "start": SPX_START[:4], "end": px.index[-1].date().isoformat(),
            "rsi": round(float(rv["vals"]["rsi"]), 1),
            "vix": round(float(vix.iloc[-1]), 1), "score": round(float(r["score"]), 1)}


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
