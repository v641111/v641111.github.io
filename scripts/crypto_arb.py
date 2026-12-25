# -*- coding: utf-8 -*-
"""Funding-rate history for /btc/arbitrage.html: buy a coin, short its perpetual, collect the funding.

    python scripts/crypto_arb.py            a few requests; a new coin needs two or three minutes for its three years of history

The backtest runs on Hyperliquid, whose funding is settled on its own public chain and served whole by its open API.
The other large venues are left out of the backtest on purpose: OKX,
Deribit and Kraken license their data for personal use only, Binance's archive is for non-commercial use, and Bybit
and the Binance API refuse US addresses. Their current rates come from CoinGecko and are kept here day by day, so
their own history grows from 24 December 2026.

Coins are not picked by hand: open interest on Hyperliquid of $15 million or more, $100 million or more of spot
volume a day across exchanges (CoinGecko), and a full year of funding. One already listed stays until it falls
below half of either.

data/crypto_arb.json   first: day number of the first entry; x: {coin: {f, c}} with one entry per UTC day:
    f  sum of the day's 24 hourly rates, in millionths of the position
    c  closing price of the perpetual
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchanges_data import UA, get, load, save  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "data", "crypto_arb.json")
DAY, DAYS, YEAR = 86400, 1096, 366          # three years are kept; a coin is shown once it has one
OI, SPOT = 15e6, 100e6
PERPS = ("Binance", "OKX", "Bybit", "Bitget", "Gate")
DATED = {"Binance": "binance_futures", "OKX": "okex_swap", "Bybit": "bybit", "Deribit": "deribit"}
MAJORS = ("BTC", "ETH", "SOL", "XRP")          # settled every eight hours on all of these venues
_t = [0.0]


def hl(body, pause=2.4):
    """Hyperliquid allows 1,200 units a minute; a full page of funding costs 45."""
    for i in range(5):
        time.sleep(max(0, _t[0] + pause - time.time()))
        _t[0] = time.time()
        try:
            q = urllib.request.Request("https://api.hyperliquid.xyz/info", data=json.dumps(body).encode(), headers={**UA, "Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError) as e:
            if i == 4:
                raise
            print("  retry:", str(e)[:60])
            time.sleep(12 * (i + 1))


def funding(coin, since):
    """{day: [sum of rates, number of hours]}; a payment belongs to the day it closes."""
    out, start = {}, since * DAY * 1000 + 60000
    while True:
        rows = hl(dict(type="fundingHistory", coin=coin, startTime=start))
        for r in rows:
            e = out.setdefault((r["time"] - 1800000) // (DAY * 1000), [0.0, 0])
            e[0] += float(r["fundingRate"])
            e[1] += 1
        if len(rows) < 500:
            return out
        start = rows[-1]["time"] + 1


def fill(e, coin, first, last):
    """Bring one coin's two rows up to `last`, the last complete UTC day."""
    lack = max((i for i, v in enumerate(e["f"]) if v is not None), default=-1) + 1
    if lack == len(e["f"]):
        return
    since = first + lack
    F = funding(coin, since)
    C = {k["t"] // 1000 // DAY: float(k["c"]) for k in hl(dict(type="candleSnapshot", req=dict(coin=coin, interval="1d", startTime=since * DAY * 1000, endTime=(last + 1) * DAY * 1000)))}
    for d in range(since, last + 1):
        f, i = F.get(d), d - first
        if f and f[1] >= 22 and d in C:            # an hour or two is sometimes missing from the record
            e["f"][i], e["c"][i] = round(f[0] / f[1] * 24 * 1e6), float(f"{C[d]:.5g}")
        elif i:                                    # a day lost to an outage carries nothing
            if e["c"][i - 1] is not None and d < last:
                e["f"][i], e["c"][i] = 0, e["c"][i - 1]
                print(f"  {coin}: day {d} missing")
    print(f"  {coin}: {sum(v is not None for v in e['f'])} days", flush=True)


def universe(old):
    meta, ctx = hl(dict(type="metaAndAssetCtxs"), 0)
    mk, sp = {}, hl(dict(type="spotMetaAndAssetCtxs"), 0)
    for page in (1, 2):
        for x in get(f"/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page={page}"):
            mk.setdefault(x["symbol"].upper(), x)
    tok = {t["index"]: t["name"] for t in sp[0]["tokens"]}
    vol = {x["coin"]: float(x["dayNtlVlm"]) for x in sp[1]}
    here = {}
    for u in sp[0]["universe"]:
        a, b = (tok.get(i) for i in u["tokens"])
        if b == "USDC":
            here[a] = max(here.get(a, 0), vol.get(u["name"], 0))
    out = {}
    for u, c in zip(meta["universe"], ctx):
        n = u["name"]
        if u.get("isDelisted") or n not in mk or not c.get("markPx"):
            continue
        oi, sv, ease = float(c["openInterest"]) * float(c["markPx"]), mk[n]["total_volume"] or 0, .5 if n in old else 1
        if abs(float(c["markPx"]) / (mk[n]["current_price"] or 1) - 1) > .05:
            continue                               # another coin under the same letters
        if oi >= OI * ease and sv >= SPOT * ease:
            out[n] = dict(n=mk[n]["name"], oi=round(oi / 1e6, 1), v=round(float(c["dayNtlVlm"]) / 1e6, 1), sv=round(sv / 1e6), hs=round(max(here.get(n, 0), here.get("U" + n, 0)) / 1e6, 1), now=round(float(c["funding"]) * 1e6, 3))
    if "BTC" not in out or "ETH" not in out:
        raise SystemExit("the coin list looks wrong; keeping the previous file")
    return out


def venues(old, today):
    """What the large exchanges pay now, from CoinGecko: the funding of the majors, per eight hours in millionths, with
    a running daily mean, and the dated futures (price against the index) for the trade that is locked in to expiry."""
    now, dated, hist = {}, {}, old.get("vh", {})
    for page in (1, 2, 3):                         # the 300 largest contracts, by open interest
        for x in get(f"/derivatives?page={page}"):
            v, c, oi = re.sub(r"\s*\(?Futures\)?$", "", x["market"]), x["index_id"], x["open_interest"] or 0
            if v in PERPS and c in MAJORS and x["contract_type"] == "perpetual" and "USDC" not in x["symbol"] and x["funding_rate"] is not None and oi > now.setdefault(v, {}).get(c, [0, -1])[1]:
                now[v][c] = [round(x["funding_rate"] * 1e4, 2), oi]               # the main contract of each coin
    for v, i in DATED.items():
        try:
            rows = get(f"/derivatives/exchanges/{i}?include_tickers=unexpired")["tickers"]
        except Exception as err:  # noqa: BLE001
            print(f"::warning::{v}: {str(err)[:80]}")
            continue
        for x in rows:
            c, oi, end = "BTC" if x["base"] == "XBT" else x["base"], x["open_interest_usd"] or 0, x["expired_at"] or 0
            if c in ("BTC", "ETH") and x["contract_type"] != "perpetual" and end > time.time() + 14 * DAY and x["last"] and x["index"] and oi >= 1e7 and oi > dated.get((v, c, end), [0])[-1] * 1e6:
                dated[v, c, end] = [v, c, x["target"], int(end), round((x["last"] / x["index"] - 1) * 1e5), round(oi / 1e6, 1)]
    if not now:
        raise RuntimeError("no exchange answered")
    for v, m in now.items():
        for c, e in m.items():
            q = hist.setdefault(v, {}).setdefault(c, {}).setdefault(str(today), [0, 0])
            q[0], q[1] = round((q[0] * q[1] + e[0]) / (q[1] + 1), 3), q[1] + 1
            e[1] = round(e[1] / 1e6)
    return now, sorted(dated.values(), key=lambda x: (x[1], x[3], -x[5])), {v: {c: {d: q for d, q in h.items() if int(d) > today - DAYS} for c, h in m.items()} for v, m in hist.items()}


def main():
    old = load(FILE, {})
    stamp = dt.datetime.now(dt.timezone.utc)
    if old.get("updated") and "--force" not in sys.argv and stamp - dt.datetime.strptime(old["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc) < dt.timedelta(hours=2.5):
        print("funding rates are fresh; nothing to do")
        return
    today = int(time.time() // DAY)
    last = today - 1 if time.time() % DAY > 600 else today - 2
    first, x = last - DAYS + 1, old.get("x", {})
    shift = first - old.get("first", first)
    U = universe(x)
    for n in U:
        e = x.setdefault(n, dict(f=[None] * DAYS, c=[None] * DAYS))
        if shift and n in old.get("x", {}):
            for q in "fc":
                e[q] = (e[q][shift:] + [None] * min(shift, DAYS))[-DAYS:]
        try:
            fill(e, n, first, last)
        except Exception as err:  # noqa: BLE001
            print(f"::warning::{n}: {str(err)[:90]}")
        e.update(U[n])
    x = {n: x[n] for n in U}
    young = [n for n in U if x[n]["c"][-YEAR] is None or x[n]["c"][-1] is None]      # kept, but not on the page
    try:
        now, dated, hist = venues(old, today)
    except Exception as err:  # noqa: BLE001
        print(f"::warning::exchange rates: {str(err)[:90]}")
        now, dated, hist = old.get("venues", {}), old.get("dated", []), old.get("vh", {})
    save(FILE, dict(updated=stamp.strftime("%Y-%m-%dT%H:%MZ"), first=first, venues=now, dated=dated, vh=hist, x=x))
    print(len(x) - len(young), "coins:", " ".join(n for n in x if n not in young), "| without a full year:", " ".join(young) or "none", "| venues:", " ".join(now))


if __name__ == "__main__":
    main()
