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

2 and 3. Gold (GLD since 2005) and the S&P 500 (SPY since 1994): smart
   monthly buying keyed to the 250-day (one-year) average. On the first
   trading day of each month, compare the price with its 250-day average:
   10%+ below -> 3x the usual amount; 5-10% below -> 2x; 0-5% below -> 1.5x;
   0-10% above -> 1x; 10%+ above -> 0.5x. This is the "deviation from the
   moving average" smart-DCA common in quant DCA products.
   Tested on 2026-12-11 against ~50 variants (moving averages 120/200/250,
   drawdown from the high or the 52-week high, RSI, Bollinger bands, recent
   returns). This one beat plain monthly buying in every sub-period for both
   assets (S&P: four 8-year spans; gold: four 5-6-year spans), with little
   extra money (S&P +7%, gold +11%). The edge over 20-30 years is only about
   0.2 points a year: timing changes only where each month's new money goes,
   never the pile already held. Bigger gaps needed leverage, which the
   owner ruled out, or moving the whole holding to cash below the average,
   which cut drawdowns but returned less (S&P 8.6% vs 10.3%, gold 8.0% vs
   8.8%). Earlier cards (gold RSI<45 3x, S&P 3x on chart arrows) were
   replaced by this rule.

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
SMART_MA = 250
SMART_CUTS = [(-0.10, 3.0), (-0.05, 2.0), (0.0, 1.5), (0.10, 1.0)]   # below cut -> amount
SMART_TOP = 0.5   # 10%+ above the average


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


def smart_mult(dev):
    for cut, amt in SMART_CUTS:
        if dev < cut:
            return amt
    return SMART_TOP


def smart_dca(px, start, end=None, smart=True):
    p = px[start:end] if end else px[start:]
    dev = px / px.rolling(SMART_MA).mean() - 1
    first = p.groupby([p.index.year, p.index.month]).head(1).index
    units, flows = 0.0, []
    for d in first:
        x = dev.get(d)
        a = smart_mult(x) if smart and x == x and x is not None else 1.0
        flows.append((d, -a))
        units += a / p[d]
    put = -sum(c for _, c in flows)
    flows.append((p.index[-1], units * p.iloc[-1]))
    return xirr(flows), put, list(first)


def smart_card(t, start, windows):
    px = history(t)
    rule, put1, first = smart_dca(px, start)
    plain, put0, _ = smart_dca(px, start, smart=False)
    win = {}
    for a, b in windows:
        win[f"{a[2:4]}-{b[2:4]}"] = round(smart_dca(px, a, b)[0] - smart_dca(px, a, b, smart=False)[0], 2)
    dev = px / px.rolling(SMART_MA).mean() - 1
    this = first[-1]
    return {"irr": rule, "irr_plain": plain, "win": win, "extra": round((put1 / put0 - 1) * 100),
            "start": start[:4], "end": px.index[-1].date().isoformat(),
            "this_month": this.date().isoformat(), "this_dev": round(float(dev[this]) * 100, 1),
            "this_mult": smart_mult(float(dev[this])),
            "dev": round(float(dev.iloc[-1]) * 100, 1), "mult_now": smart_mult(float(dev.iloc[-1]))}


def gold(irx):
    return smart_card("GLD", GOLD_START, [("2005-01-01", "2010-12-31"), ("2011-01-01", "2015-12-31"),
                                          ("2016-01-01", "2020-12-31"), ("2021-01-01", "2026-12-31")])


def spx(irx):
    return smart_card("SPY", SPX_START, [("1994-01-01", "2001-12-31"), ("2002-01-01", "2009-12-31"),
                                         ("2010-01-01", "2017-12-31"), ("2018-01-01", "2026-12-31")])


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
