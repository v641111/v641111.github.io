# -*- coding: utf-8 -*-
"""What the Bitcoin section shows beyond prices, all from free public APIs: data/btc_extra.json.

    python scripts/btc_extra.py

fng     Fear and Greed index, daily since February 2018 (alternative.me)
net     block height, hash rate, difficulty, fees (mempool.space)
stable  supply of dollar stablecoins, weekly, and the largest coins (DefiLlama)
tvl     value locked in DeFi, weekly (DefiLlama)
firms   listed companies that hold bitcoin (CoinGecko)

Each part is fetched on its own; one that fails keeps what the file had, with its own date.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "btc_extra.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}


def get(url, tries=3, wait=8):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, ValueError):
            if i == tries - 1:
                raise
            time.sleep(wait * (i + 1))


def day(t):
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).date()


def fng():
    by = {day(x["timestamp"]): int(x["value"]) for x in get("https://api.alternative.me/fng/?limit=0&format=json")["data"]}
    a, b = min(by), max(by)
    assert len(by) > 2500 and all(0 <= v <= 100 for v in by.values())
    return dict(first=a.isoformat(), v=[by.get(a + dt.timedelta(days=i)) for i in range((b - a).days + 1)])


def net():
    m = "https://mempool.space/api/"
    h, adj, tip = get(m + "v1/mining/hashrate/3y"), get(m + "v1/difficulty-adjustment"), int(get(m + "blocks/tip/height"))
    fee = get(m + "v1/fees/recommended")
    a = [(x["timestamp"], x["avgHashrate"] / 1e18) for x in h["hashrates"]]
    # the daily figure is an estimate that jumps about; seven days settle it
    s = [[day(t).isoformat(), round(sum(v for _t, v in a[max(0, i - 6):i + 1]) / len(a[max(0, i - 6):i + 1]))] for i, (t, _v) in enumerate(a)]
    return dict(height=tip, hash=s[6::7] + ([s[-1]] if (len(s) - 7) % 7 else []), diff=h["currentDifficulty"], next=round(adj["difficultyChange"], 2),
                next_on=day(adj["estimatedRetargetDate"] / 1000).isoformat(), prev=round(adj["previousRetarget"], 2), block=round(adj["timeAvg"] / 1000), fee=fee["halfHourFee"])


def weekly(rows):
    """[(date, value)] daily -> every seventh day, ending on the newest."""
    return [[d.isoformat(), round(v / 1e9, 2)] for d, v in rows[(len(rows) - 1) % 7::7]]


def stable():
    a = [(day(x["date"]), x["totalCirculatingUSD"].get("peggedUSD", 0)) for x in get("https://stablecoins.llama.fi/stablecoincharts/all")]
    c = [x for x in get("https://stablecoins.llama.fi/stablecoins?includePrices=false")["peggedAssets"] if x["pegType"] == "peggedUSD"]
    q = lambda x, k: (x.get(k) or {}).get("peggedUSD") or 0  # noqa: E731
    c.sort(key=lambda x: -q(x, "circulating"))
    return dict(w=weekly([r for r in a if r[0].year >= 2020]), top=[[x["symbol"], x["name"], round(q(x, "circulating") / 1e9, 2), round((q(x, "circulating") / q(x, "circulatingPrevMonth") - 1) * 100, 1) if q(x, "circulatingPrevMonth") else None] for x in c[:8]])


def tvl():
    return dict(w=weekly([(day(x["date"]), x["tvl"]) for x in get("https://api.llama.fi/v2/historicalChainTvl") if day(x["date"]).year >= 2020]))


def firms():
    d = get("https://api.coingecko.com/api/v3/companies/public_treasury/bitcoin", 4, 25)
    c = sorted(d["companies"], key=lambda x: -x["total_holdings"])
    return dict(total=round(d["total_holdings"]), n=len(c), top=[[x["name"].strip(), x["symbol"], round(x["total_holdings"]), x.get("total_entry_value_usd") or 0] for x in c[:20]])


def main():
    try:
        with open(OUT, encoding="utf-8") as f:
            o = json.load(f)
    except (OSError, ValueError):
        o = {}
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    P = dict(fng=fng, net=net, stable=stable, tvl=tvl, firms=firms)
    with cf.ThreadPoolExecutor(5) as ex:
        F = {k: ex.submit(f) for k, f in P.items()}
        for k, f in F.items():
            try:
                o[k] = dict(f.result(), at=now)
            except Exception as e:  # noqa: BLE001
                print("::warning::kept the old", k, "-", repr(e)[:160])
    o["updated"] = now
    with open(OUT + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)
    print({k: o[k]["at"] for k in P if k in o})


if __name__ == "__main__":
    main()
