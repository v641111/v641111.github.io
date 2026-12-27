# -*- coding: utf-8 -*-
"""Data for /industry/power/ -> data/power.json, run by industry_loop.py.

    python scripts/update_power.py [part ...]

fred    regional household prices (BLS), electricity and all-item CPI, Henry Hub gas, factory prices of transformers and turbines
ember   generation by fuel and country (yearly and monthly), European wholesale prices; CC BY 4.0, credited on the pages
epoch   AI data centres one by one, power by quarter with Epoch's projection; CC BY 4.0
stocks  quotes of the companies listed in content/power.json
A part that fails keeps its last figures. The generation files are large and change monthly, so they are read once a day at most.
"""
import csv
import datetime as dt
import io
import json
import math
import os
import re
import sys
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "power.json")
C = json.load(open(os.path.join(ROOT, "content", "power.json"), encoding="utf-8"))
TODAY = dt.date.today()
FRED = {"us": "APU000072610", "ne": "APU010072610", "mw": "APU020072610", "so": "APU030072610", "we": "APU040072610", "cpi_e": "CUSR0000SEHF01", "cpi": "CPIAUCSL", "gas": "MHHNGSP", "tx": "WPU117409", "tb": "PCU333611333611"}
FUELS = ["Gas", "Coal", "Nuclear", "Hydro", "Wind", "Solar"]  # what is left is "other"
AREAS = ["World", "China", "United States", "EU", "India", "Japan", "South Korea", "Germany", "France", "United Kingdom", "Brazil", "Canada", "Australia", "Taiwan (China)", "Singapore"]
EUR = ["Germany", "France", "Spain", "Italy", "Poland", "Sweden", "Norway", "Netherlands", "Ireland", "United Kingdom", "Switzerland", "Greece"]
EMBER = "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_"


def get(u, ua="static-site-build/1.0 (python-urllib)"):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=60).read().decode("utf-8-sig")


def num(v):
    try:
        v = float(v)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def fred(_old):
    def one(k):
        rows = [r.split(",") for r in get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + FRED[k], "curl/8.4").strip().splitlines()[1:]]
        return k, {d[:7]: num(v) for d, v in rows if d >= "2000-01" and num(v) is not None}
    with ThreadPoolExecutor(3) as p:
        return dict(p.map(one, FRED))


def table(which, key):
    """{area: {year or month: {source: TWh}}} for the areas used."""
    out = {}
    for r in csv.DictReader(io.StringIO(get(EMBER + which + "_global.csv"))):
        if r["Area"] in AREAS and r["Electricity source"] in (*FUELS, "Total generation", "Demand"):
            v = num(r["Generation (TWh)"])
            if v is not None:
                out.setdefault(r["Area"], {}).setdefault(r[key][:7], {})[r["Electricity source"]] = v
    return out


def row(d):
    t = d["Total generation"]
    f = [round(d.get(k, 0), 2) for k in FUELS]
    return [round(t, 2), *f, round(max(0, t - sum(f)), 2)]


def ember(old):
    if (old or {}).get("read") == TODAY.isoformat():
        return old
    Y, M = table("yearly", "Year"), table("monthly", "Date")
    P = {}
    for r in csv.DictReader(io.StringIO(get("https://storage.googleapis.com/emb-prod-bkt-publicdata/public-downloads/price/outputs/european_wholesale_electricity_price_data_monthly.csv"))):
        v = num(r["Price (EUR/MWhe)"])
        if r["Country"] in EUR and v is not None and r["Date"][:7] < TODAY.isoformat()[:7]:
            P.setdefault(r["Country"], {})[r["Date"][:7]] = round(v, 1)
    out = dict(read=TODAY.isoformat(), year={}, last12={}, demand={}, eur=P)
    for a in AREAS:
        ys = {y: row(d) for y, d in sorted(Y.get(a, {}).items()) if d.get("Total generation") and y >= "2000"}
        out["year"][a] = ys
        ms = [m for m, d in sorted(M.get(a, {}).items()) if d.get("Total generation")]
        # a rolling year needs every one of its months, and the year before it for the change
        if len(ms) >= 24 and (int(ms[-1][:4]) - int(ms[-24][:4])) * 12 + int(ms[-1][5:]) - int(ms[-24][5:]) == 23:
            add = lambda mm: [round(sum(c), 1) for c in zip(*(row(M[a][m]) for m in mm))]  # noqa: E731
            out["last12"][a] = dict(to=ms[-1], now=add(ms[-12:]), prev=add(ms[-24:-12]))
    if not out["year"]["United States"] or "Germany" not in P:
        raise ValueError("Ember files changed")
    return out


def place(name, addr, country):
    """(lat, lon, state or country) for a data centre: kept by hand in content/power.json, else the middle of its state."""
    if name in C["sites"]:
        return C["sites"][name]
    m = re.search(r"\b([A-Z]{2})\b,?\s*\d{5}", addr or "")
    if country == "United States" and m and m.group(1) in C["centre"]:
        return [*C["centre"][m.group(1)], m.group(1)]
    print(f"::warning::power: no place for data centre {name}")
    return [None, None, "US" if country == "United States" else country]


def epoch(_old):
    base = "https://epoch.ai/data/data_centers/"
    S = {}
    for r in csv.DictReader(io.StringIO(get(base + "data_center_timelines.csv"))):
        S.setdefault(r["Data center"], []).append((r["Date"][:10], num(r["Power (MW)"]) or 0))
    qs = [f"{y}-{m}" for y in range(2022, 2030) for m in ("03-31", "06-30", "09-30", "12-31")]
    qs = [q for q in qs if q <= max(d for s in S.values() for d, _ in s)]

    def at(s, day):
        v = 0
        for d, mw in sorted(s):
            if d > day:
                break
            v = mw
        return round(v)
    clean = lambda s: ", ".join(x.split("#")[0].strip() for x in (s or "").split(",") if x.strip())  # noqa: E731
    out = []
    for r in csv.DictReader(io.StringIO(get(base + "data_centers.csv"))):
        s = S.get(r["Name"])
        if not s:
            continue
        lat, lon, st = place(r["Name"], r["Address"], r["Country"])
        out.append(dict(n=r["Name"].strip(), o=clean(r["Owner"]), u=clean(r["Users"]), e=clean(r["Energy companies"]), c=r["Country"], lat=lat, lon=lon, st=st, now=at(s, TODAY.isoformat()), q=[at(s, q) for q in qs]))
    if len(out) < 60:
        raise ValueError(f"only {len(out)} data centres")
    out.sort(key=lambda r: (-r["now"], -max(r["q"])))
    return dict(q=qs, sites=out, day=TODAY.isoformat())


def stocks(old):
    import yfinance as yf
    T = [s[0] for g in C["stocks"] for s in g["rows"]]
    FX = {"EUR": "EURUSD=X", "JPY": "JPY=X", "CNY": "CNY=X"}
    px = yf.download([*T, "^GSPC", "XLU", *FX.values()], start=(TODAY - dt.timedelta(days=1105)).isoformat(), auto_adjust=True, progress=False, threads=4)["Close"]
    fx = {"USD": 1, "EUR": float(px["EURUSD=X"].dropna().iloc[-1]), "JPY": 1 / float(px["JPY=X"].dropna().iloc[-1]), "CNY": 1 / float(px["CNY=X"].dropna().iloc[-1]), "HKD": 1 / 7.8}   # the Hong Kong dollar is pegged

    def info(t):
        try:
            i = yf.Ticker(t).info
            return t, {k: num(i.get(k)) for k in ("marketCap", "trailingPE", "forwardPE", "dividendYield")} | {"currency": i.get("currency")}
        except Exception as e:  # noqa: BLE001
            print("  info", t, repr(e)[:80])
            return t, {}
    with ThreadPoolExecutor(5) as p:
        I = dict(p.map(info, T))
    was = (old or {}).get("rows", {})
    rows, week = {}, {}
    wk = px.resample("W-FRI").last()
    x = [min(d.date(), TODAY).isoformat() for d in wk.index]
    for t in [*T, "^GSPC", "XLU"]:
        s = px[t].dropna()
        if len(s) < 15:                                                  # newly listed: a month of prices is enough
            if t in was:
                rows[t] = was[t]
            continue
        week[t] = [None if v != v else float(f"{v:.5g}") for v in wk[t].ffill()]
        last, end = float(s.iloc[-1]), s.index[-1]
        back = lambda d: (lambda q: float(q.iloc[-1]) if len(q) else None)(s[s.index <= d])  # noqa: B023, E731
        ch = lambda b: None if not b else round((last / b - 1) * 100, 1)  # noqa: B023, E731
        yr = s[s.index > end - dt.timedelta(days=365)]
        i, o = I.get(t) or {}, was.get(t, {})
        cur = i.get("currency") or o.get("cur") or "USD"
        cap = i.get("marketCap")
        rows[t] = dict(d=end.strftime("%Y-%m-%d"), px=float(f"{last:.6g}"), cur=cur, d1=ch(float(s.iloc[-2])), m1=ch(back(end - dt.timedelta(days=30))), ytd=ch(back(dt.datetime(end.year - 1, 12, 31))),
                       y1=ch(back(end - dt.timedelta(days=365))), y3=ch(float(s.iloc[0])) if (end - s.index[0]).days > 1060 else None, dd=ch(float(yr.max())), hi=yr.idxmax().strftime("%Y-%m-%d"),
                       cap=round(cap * fx.get(cur, 1) / 1e9, 1) if cap else o.get("cap"), pe=round(i["trailingPE"], 1) if i.get("trailingPE") else None, fpe=round(i["forwardPE"], 1) if (i.get("forwardPE") or 0) > 0 else None,
                       dy=round(i["dividendYield"], 2) if i.get("dividendYield") else None)
    if sum(t in rows for t in T) < len(T) * .8:
        raise ValueError("too few quotes")
    return dict(x=x, week=week, rows=rows, day=max(r["d"] for r in rows.values()))


def main():
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for f in (fred, ember, epoch, stocks):
        k = f.__name__
        if len(sys.argv) > 1 and k not in sys.argv[1:]:
            continue
        try:
            D[k] = f(D.get(k))
            print("ok", k)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::power {k} not refreshed: {e!r}"[:300])
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(D, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")


if __name__ == "__main__":
    main()
