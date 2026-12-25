# -*- coding: utf-8 -*-
"""Bitcoin and ether across the large exchanges, for /btc/arbitrage-cross.html. All from CoinGecko's free API.

    python scripts/crypto_cross.py            twelve requests over six minutes; skips itself when the last fetch is under 40 minutes old
    python scripts/crypto_cross.py --force
    python scripts/crypto_cross.py --force --shots 9     more readings, two and a half minutes apart

CoinGecko's quotes for the exchanges are up to some seconds apart. In a moving market that alone shows gaps of 0.05 to
0.1% that were never there (checked against the exchanges themselves on 25 December 2026: OKX and Binance were 0.003%
apart while single snapshots said 0.07%). So no single reading is published: a price gap is the median of every reading
of the past 24 hours. Funding rates do not have this problem and are published as they are.

data/crypto_cross.json
    shots  readings of the past 24 hours: [unix time, {coin: {exchange: distance from the middle spot price in %}},
           {coin: {exchange: price of the perpetual against its own index in %}}]
    spot   {coin: [[exchange, median distance in %]]}         perp   {coin: [[exchange, median price against index in %, funding now, a year in %]]}
    kr     {coin: distance of the won pair on Upbit from the middle price in %}
    hours  one row a run for 90 days: [unix hour, Korean premium of bitcoin, of ether, funding spread of bitcoin, of ether], in %
    fh     {exchange: {coin: {day: [mean funding a year in %, readings]}}}, kept for a year; sd and pd are the same for
           the spot distances and the perpetual prices
CoinGecko has no history of any of this, so the record starts on 25 December 2026.
"""
import datetime as dt
import os
import re
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchanges_data import get, load, save  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "data", "crypto_cross.json")
COINS = {"BTC": "bitcoin", "ETH": "ethereum"}
SPOT = {"binance": "Binance", "okex": "OKX", "bybit_spot": "Bybit", "bitget": "Bitget", "gate": "Gate", "gdax": "Coinbase", "kraken": "Kraken"}
PERP = {"Binance": 3, "OKX": 3, "Bybit": 3, "Bitget": 3, "Gate": 3, "Hyperliquid": 24}          # funding payments a day
HOUR, DAY, SHOTS, WAIT = 3600, 86400, 3, 150


def secs(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def spot(coin):
    """Busiest dollar pair of each exchange, leaving out any whose last trade is more than 20 seconds behind the newest."""
    best, korea = {}, None
    rows = get(f"/coins/{COINS[coin]}/tickers?exchange_ids={','.join(SPOT)},upbit")["tickers"]
    new = max(secs(t["last_traded_at"]) for t in rows)
    for t in rows:
        v, vol, usd = t["market"]["identifier"], t["converted_volume"]["usd"] or 0, t["converted_last"]["usd"]
        if t["base"] not in (coin, "XBT") or not usd or t["is_stale"] or new - secs(t["last_traded_at"]) > (120 if v == "upbit" else 20):
            continue
        if v == "upbit" and t["target"] == "KRW":
            korea = usd
        elif v in SPOT and t["target"] in ("USDT", "USD", "USDC") and not t["is_anomaly"] and vol > best.get(v, [0])[0]:
            best[v] = [vol, usd, t["target"]]
    mid = statistics.median(b[1] for b in best.values())
    return mid, {SPOT[v]: [(b[1] / mid - 1) * 100, b[2]] for v, b in best.items()}, korea and (korea / mid - 1) * 100


def perps():
    out = {c: {} for c in COINS}
    for page in (1, 2):                            # the 200 largest contracts, by open interest
        for x in get(f"/derivatives?page={page}"):
            v, c, oi = re.sub(r"\s*\(?Futures\)?$", "", x["market"]), x["index_id"], x["open_interest"] or 0
            if v not in PERP or c not in COINS or x["contract_type"] != "perpetual" or x["funding_rate"] is None or not x["index"]:
                continue
            if v != "Hyperliquid" and "USDT" not in x["symbol"] or oi <= out[c].get(v, [0] * 4)[3]:
                continue
            out[c][v] = [v, round((float(x["price"]) / x["index"] - 1) * 100, 4), round(x["funding_rate"] * PERP[v] * 365, 2), round(oi / 1e6)]
            if time.time() - x["last_traded_at"] > 900:
                del out[c][v]
    return {c: [m[v] for v in PERP if v in m] for c, m in out.items()}


def middle(shots, i, coin, names):
    out = []
    for v in names:
        q = [s[i][coin][v] for s in shots if v in s[i][coin]]
        if q:
            out.append([v, round(statistics.median(q), 4)])
    return out


def main():
    old, now = load(FILE, {}), time.time()
    if "--force" not in sys.argv and now - old.get("t", 0) < 40 * 60:
        print("exchange prices are fresh; nothing to do")
        return
    n = int(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else SHOTS
    new, K, P = [], {c: [] for c in COINS}, None
    for i in range(n):
        begun = time.time()
        got, q = {c: spot(c) for c in COINS}, perps()
        if min(len(got[c][1]) for c in COINS) >= 4 and min(len(q[c]) for c in COINS) >= 4:
            P = q
            new.append([int(begun), {c: {v: round(d[0], 4) for v, d in got[c][1].items()} for c in COINS}, {c: {x[0]: x[1] for x in P[c]} for c in COINS}])
            for c in COINS:
                K[c] += [got[c][2]] if got[c][2] is not None else []
        if i < n - 1:
            time.sleep(max(0, WAIT - (time.time() - begun)))
    if not new:
        raise SystemExit("too few exchanges answered; keeping the previous file")
    now = time.time()
    shots = [s for s in old.get("shots", []) if s[0] > now - DAY] + new
    K = {c: round(statistics.median(k), 2) if k else None for c, k in K.items()}
    fund = {c: {x[0]: x[2] for x in P[c]} for c in COINS}
    S = {c: middle(shots, 1, c, SPOT.values()) for c in COINS}
    G = {c: [[v, d, fund[c][v]] for v, d in middle(shots, 2, c, PERP) if v in fund[c]] for c in COINS}
    row = [int(now // HOUR)] + [K[c] for c in COINS] + [round(max(fund[c].values()) - min(fund[c].values()), 2) for c in COINS]
    hours = [h for h in old.get("hours", []) if row[0] - 90 * 24 < h[0] < row[0]] + [row]
    fh, sd, pd, today = old.get("fh", {}), old.get("sd", {}), old.get("pd", {}), int(now // DAY)
    for c in COINS:
        for book, rows in ((fh, fund[c]), (sd, dict(middle(new, 1, c, SPOT.values()))), (pd, dict(middle(new, 2, c, PERP)))):
            for v, y in rows.items():
                q = book.setdefault(v, {}).setdefault(c, {}).setdefault(str(today), [0, 0])
                q[0], q[1] = round((q[0] * q[1] + y) / (q[1] + 1), 4), q[1] + 1
    fh, sd, pd = ({v: {c: {d: q for d, q in h.items() if int(d) > today - 365} for c, h in m.items()} for v, m in book.items()} for book in (fh, sd, pd))
    save(FILE, dict(updated=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(now)), t=int(now), spot=S, perp=G, kr=K, shots=shots, hours=hours, fh=fh, sd=sd, pd=pd))
    print(len(shots), "readings; spot", S, "perp", G, "Korea", K)


if __name__ == "__main__":
    main()
