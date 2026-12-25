# -*- coding: utf-8 -*-
"""What dollar stablecoins earn, for /btc/stablecoin.html. All from DefiLlama's free yields API.

    python scripts/stable_data.py            skips itself when the last fetch is under 100 minutes old
    python scripts/stable_data.py --force

A pool is matched by its DefiLlama id, never by name: four vaults are called steakUSDC on Base alone. The ids behind an
app's product were checked against the curator's own pages on 25 December 2026 (scripts/gen_stable.py says which).

data/stable.json
    updated, first (days since 1970 of the first value in every list)
    p   {key: {apy, base, rew: % a year now; tvl: dollars; b, r: interest and rewards by day for a year, null before the pool began}}
"""
import datetime as dt
import json
import os
import statistics
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "data", "stable.json")
DAYS = 366
POOLS = {
    "rh": "32f586b4-5358-5aa2-88ee-c842139e7023",       # Steakhouse USDG, Robinhood Chain
    "cbh": "8276be38-acc6-4005-ab0d-62680f49f4df",      # Steakhouse High Yield USDC Edition, Base, 0xbeeff249...
    "cbp": "81ae8812-f04f-4f6e-9d71-ee5778f3a178",      # Steakhouse USDC, Base, 0xbeeF010f...
    "kra": "86b4a613-3792-5744-a735-e9daec0411fa",      # Kraken DeFi Earn, Advanced Strategies
    "krb": "8268c7b3-e45c-564c-852e-7d17722b2333",      # Balanced Yield
    "kro": "004b904b-ff9d-5334-9448-e9056c30dace",      # Boosted Yield
    "sky": "d8c4eff5-c8a9-46fc-a888-057c4c668e72",
    "ena": "66985a81-9c51-46ca-9977-42b4fe7bc6df",
    "map": "43641cf5-a92e-416b-bce9-27113d3c0db6",
    "mapg": "4c004503-9587-46f2-a362-d23a80f4b691",
    "aac": "aa70268e-4b52-42bf-a116-608b370f9501",
    "aat": "f981a304-bb6c-45b8-b0c5-fd2f515ad23a",
    "spt": "a5d67f7e-5b51-4a9d-969d-caf051a7f5a4",
    "jup": "d783c8df-e2ed-44b4-8317-161ccc1b5f06",
}


def get(path):
    for i in range(3):
        try:
            q = urllib.request.Request("https://yields.llama.fi" + path, headers={"User-Agent": "static-site-build/1.0 (python-urllib)"})
            with urllib.request.urlopen(q, timeout=60) as r:
                return json.load(r)["data"]
        except Exception as e:  # noqa: BLE001
            print("  retry", path[:20], e)
            time.sleep(6 * (i + 1))
    return None


def history(rows, last):
    """Interest and rewards by day, gaps of up to a week filled with the day before."""
    m = {}
    for x in rows:
        if x["apy"] is not None:
            r = x["apyReward"] or 0
            m[(dt.date.fromisoformat(x["timestamp"][:10]) - dt.date(1970, 1, 1)).days] = (round(x["apy"] - r, 2), round(r, 2))
    b, r, prev, age = [], [], None, 0
    for d in range(last - DAYS + 1, last + 1):
        if d in m:
            prev, age = m[d], 0
        else:
            age += 1
        v = prev if prev and age <= 7 else (None, None)
        b.append(v[0])
        r.append(v[1])
    # Rewards are a fixed budget shared out and do not jump for one day: 23% on 6 and 19 November 2026, between days of
    # 3%, were misreadings. Interest does jump when a pool runs dry, and stays as it is.
    for i, v in enumerate(list(r)):
        near = [q for j, q in enumerate(r[max(0, i - 5):i + 6], max(0, i - 5)) if q is not None and j != i]
        if v and len(near) >= 5 and v > 3 * max(statistics.median(near), .5):
            r[i] = round(statistics.median(near), 2)
    return b, r


def main():
    now = dt.datetime.now(dt.timezone.utc)
    old = {}
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            old = json.load(f)
        age = (now - dt.datetime.strptime(old["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)).total_seconds() / 60
        if age < 100 and "--force" not in sys.argv:
            print(f"last fetch {age:.0f} minutes ago, nothing to do")
            return
    P = {p["pool"]: p for p in get("/pools") or []}
    last = (now.date() - dt.date(1970, 1, 1)).days
    out = {}
    for k, i in POOLS.items():
        p = P.get(i)
        h = p and p["apy"] is not None and get("/chart/" + i)
        if not h:
            print("::warning::stablecoin pool missing:", k, i)
            continue
        b, r = history(h, last)
        rew = p["apyReward"] or 0
        b[-1], r[-1] = round(p["apy"] - rew, 2), round(rew, 2)
        out[k] = dict(apy=round(p["apy"], 2), base=b[-1], rew=r[-1], tvl=round(p["tvlUsd"]), b=b, r=r)
        time.sleep(1)
    if len(out) < len(POOLS) * .7 or "rh" not in out or "cbh" not in out:
        sys.exit("too few pools, keeping the old file")
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(updated=now.strftime("%Y-%m-%dT%H:%MZ"), first=last - DAYS + 1, p=out), f, separators=(",", ":"))
    print(len(out), "pools;", {k: (v["apy"], v["rew"], sum(x is not None for x in v["b"])) for k, v in out.items()})


if __name__ == "__main__":
    main()
