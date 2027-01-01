# -*- coding: utf-8 -*-
"""Who has borrowed the money, for the platform pages under /btc/stablecoin/. Run after stable_data.py.

    python scripts/stable_more.py            skips itself when the last fetch is under 100 minutes old
    python scripts/stable_more.py --force

Morpho's REST API (api.morpho.org/v0, no key) for the Coinbase and Robinhood vaults; DefiLlama's lendBorrow list for Aave;
Maple's own GraphQL API for the loans behind syrupUSDC and syrupUSDG. A part that fails keeps its last values and their time;
the pages leave out a part older than four days.

data/stable_more.json
    v      {vault: {at, assets, cash: dollars that can leave now, m: [[collateral, liquidation loan-to-value %, dollars, % lent out]]}}
    lend   {pool: {at, sup, bor: dollars supplied and borrowed, rate: % borrowers pay}}
    maple  {at, loans, coll, assets, strat: dollars}
    tok    {chain:address: symbol}, mk {chain:market: [collateral, loan-to-value %]}   fetched once each
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stable_data as S  # noqa: E402

FILE = os.path.join(S.ROOT, "data", "stable_more.json")
VAULTS = {"cbh": (8453, "0xbeeff2490FEffa212faC2f6553682C219E6a8845"), "cbp": (8453, "0xbeeF010f9cb27031ad51e3333f9aF9C6B1228183"),
          "rh": (4663, "0xBeEff033F34C046626B8D0A041844C5d1A5409dd")}
UNIT = 1e6   # USDC and USDG both count in millionths


def get(url, body=None):
    for i in range(3):
        try:
            q = urllib.request.Request(url, data=body, headers={"User-Agent": "static-site-build/1.0 (python-urllib)", "Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=40) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url[:90]}: {err}")


def morpho(path):
    time.sleep(.25)
    return get("https://api.morpho.org" + path)["data"]


def vault(chain, addr, out):
    """Every market the vault lends into, one line per collateral and loan-to-value, largest first."""
    sel, kind, ver = f"{chain}:{addr}", "vaults-v2", "v1"
    try:
        st = morpho(f"/v1/vaults-v2/{sel}/state")
    except RuntimeError:
        kind, ver = "vaults-v1", "v0"
        st = morpho(f"/v0/vaults-v1/{sel}/state")
    al = morpho(f"/v0/{kind}/{sel}/allocations")
    al = al["allocations"] if isinstance(al, dict) else al
    if kind == "vaults-v2":
        L = [(c["market_id"], float(c["expected_supply_assets"] or 0) / UNIT) for a in al for c in a["caps"] if c["cap_type"] == "market_v1"]
    else:
        L = [(a["market_id"], float(a.get("supply_assets") or a.get("assets") or 0) / UNIT) for a in al]
    total = float(st["total_assets"]) / UNIT
    rows = {}
    for mid, usd in L:
        if usd < total * .001:
            continue
        key = f"{chain}:{mid}"
        if key not in out["mk"]:
            m = morpho(f"/v0/blue/markets/{key}")
            t = f"{chain}:{m['collateral_token']}"
            if int(m["collateral_token"], 16) and t not in out["tok"]:
                out["tok"][t] = morpho(f"/v0/tokens/{t}")["symbol"]
            out["mk"][key] = [out["tok"].get(t, ""), round(float(m["lltv_wad"]) / 1e16, 1)]
        s = morpho(f"/v0/blue/markets/{key}/state")
        sup, bor = float(s["total_supply_assets"]), float(s["total_borrow_assets"])
        r = rows.setdefault(tuple(out["mk"][key]), [0, 0])
        r[0] += usd
        r[1] += usd * (bor / sup if sup else 0)
    cash = st.get("withdrawable_assets")
    return dict(at=out["updated"], assets=round(total), cash=None if cash is None else round(float(cash) / UNIT),
                m=[[c, v, round(u), round(b / u * 100, 1)] for (c, v), (u, b) in sorted(rows.items(), key=lambda x: -x[1][0])])


def main():
    now = dt.datetime.now(dt.timezone.utc)
    out = {"v": {}, "lend": {}, "maple": {}, "tok": {}, "mk": {}}
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            out.update(json.load(f))
        age = (now - dt.datetime.strptime(out["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)).total_seconds() / 60
        if age < 100 and "--force" not in sys.argv:
            return print(f"last fetch {age:.0f} minutes ago, nothing to do")
    out["updated"] = now.strftime("%Y-%m-%dT%H:%MZ")

    def part(name, f):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            print(f"::warning::stable_more: {name} kept as it was: {e}")
    for k, (c, a) in VAULTS.items():
        part(k, lambda k=k, c=c, a=a: out["v"].__setitem__(k, vault(c, a, out)))

    def lend():
        L = {p["pool"]: p for p in get("https://yields.llama.fi/lendBorrow")}
        for k in ("aac", "aat"):
            p = L[S.POOLS[k]]
            out["lend"][k] = dict(at=out["updated"], sup=round(p["totalSupplyUsd"]), bor=round(p["totalBorrowUsd"]), rate=round(p["apyBaseBorrow"], 2))

    def maple():
        q = "{syrupGlobals{collateralValue loansValue aumTimeSeries(range:WEEK){timestamp assetsUsd assetsInStrategiesUsd}}}"
        g = get("https://api.maple.finance/v2/graphql", json.dumps({"query": q}).encode())["data"]["syrupGlobals"]
        last = max(g["aumTimeSeries"], key=lambda x: x["timestamp"])
        out["maple"] = dict(at=out["updated"], loans=round(int(g["loansValue"]) / 1e6), coll=round(int(g["collateralValue"]) / 1e6),
                            assets=round(int(last["assetsUsd"]) / 1e8), strat=round(int(last["assetsInStrategiesUsd"]) / 1e8))
    part("lend", lend)
    part("maple", maple)
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    print({k: (v["assets"], v["cash"], v["m"][:3]) for k, v in out["v"].items()}, out["lend"], out["maple"])


if __name__ == "__main__":
    main()
