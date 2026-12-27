# -*- coding: utf-8 -*-
"""Data for /industry/commodities/ -> data/commodities.json, run by industry_loop.py.

    python scripts/update_commodities.py [part ...]

px      futures by day and by week since 2000, front contract, not adjusted for rolling (Yahoo)
wb      monthly average prices since 1960: World Bank Commodity Price Data (The Pink Sheet), CC BY 4.0
fred    US consumer prices, retail gasoline
cot     what funds hold in futures, weekly from 2006: CFTC (public domain)
ngs     gas in US storage, weekly from 2010: EIA (public domain); the past is in content/ngas_storage.json
psd     crops, stocks and use by country: USDA Production, Supply and Distribution (public domain)
owid    oil output and use by country: Our World in Data from the Energy Institute, CC BY 4.0
stocks  producers and exchange-traded funds listed in content/commodities.json (Yahoo)
A part that fails keeps its last figures. wb, psd and owid change monthly or less, so they are read again after five days.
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
import zipfile
from concurrent.futures import ThreadPoolExecutor

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
OUT = os.path.join(ROOT, "data", "commodities.json")
UA = "static-site-build/1.0 (python-urllib)"
TODAY = dt.datetime.now(dt.timezone.utc).date()
# key: Yahoo symbol, divide by, World Bank column, multiply that by to get our unit, CFTC contract code
LB_T = 2204.62262
ITEMS = {
    "gold": ("GC=F", 1, "Gold", 1, "088691"), "silver": ("SI=F", 1, "Silver", 1, "084691"), "platinum": ("PL=F", 1, "Platinum", 1, None), "palladium": ("PA=F", 1, None, 1, None),
    "copper": ("HG=F", 1, "Copper", 1 / LB_T, "085692"), "aluminum": ("ALI=F", 1, "Aluminum", 1, None), "steel": ("HRC=F", 1, None, 1, None),
    "wti": ("CL=F", 1, "Crude oil, WTI", 1, "067651"), "brent": ("BZ=F", 1, "Crude oil, Brent", 1, None), "gasoline": ("RB=F", 1, None, 1, None), "diesel": ("HO=F", 1, None, 1, None), "natgas": ("NG=F", 1, "Natural gas, US", 1, "023651"),
    "corn": ("ZC=F", 100, "Maize", .0254012, "002602"), "wheat": ("ZW=F", 100, "Wheat, US SRW", .0272155, "001602"), "soy": ("ZS=F", 100, "Soybeans", .0272155, "005602"), "rice": ("ZR=F", 1, "Rice, Thai 5%", 1, None),
    "coffee": ("KC=F", 100, "Coffee, Arabica", .45359237, "083731"), "cocoa": ("CC=F", 1, "Cocoa", 1000, "073732"), "sugar": ("SB=F", 1, "Sugar, world", 45.359237, "080732"), "cotton": ("CT=F", 1, "Cotton, A Index", 45.359237, "033661"),
    "cattle": ("LE=F", 1, "Beef **", 1, None), "hogs": ("HE=F", 1, None, 1, None), "oj": ("OJ=F", 1, None, 1, None)}
WB_MORE = {"nickel": "Nickel", "zinc": "Zinc", "tin": "Tin", "lead": "Lead", "iron": "Iron ore, cfr spot", "gas_eu": "Natural gas, Europe", "lng_jp": "Liquefied natural gas, Japan", "urea": "Urea", "palm": "Palm oil"}


def get(u, ua=UA, t=90):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=t).read()


def sig(v, n=5):
    return None if v is None or v != v else float(f"{v:.{n}g}")


def fresh(old, days=5):
    return bool(old) and (TODAY - dt.date.fromisoformat(old["on"])).days < days


def cocoa():
    """Yahoo lost the daily history of the cocoa front month in 2026. Months come from the World Bank, the last year from the
    contract that is traded now."""
    import pandas as pd
    import yfinance as yf
    W = D["wb"]
    m = pd.Series(W["s"]["cocoa"], index=pd.to_datetime([x + "-28" for x in W["m"]])).dropna()
    for i in range(1, 6):
        d = TODAY + dt.timedelta(days=30 * i + 30)
        if d.month in (3, 5, 7, 9, 12):
            q = yf.Ticker(f"CC{'FGHJKMNQUVXZ'[d.month - 1]}{d.year % 100}.NYB").history(period="2y", auto_adjust=False)["Close"].dropna()
            if len(q) > 150:
                q.index = pd.to_datetime([x.date() for x in q.index])
                q = q[(q.index > q.index[-1] - pd.Timedelta(days=370)) & (q.index.dayofweek < 5)]
                return pd.concat([m[m.index < q.index[0]], q])
    raise ValueError("no cocoa contract")


def px(old):
    import pandas as pd
    import yfinance as yf
    sym = {v[0]: k for k, v in ITEMS.items()}
    P = yf.download(list(sym), period="max", auto_adjust=False, progress=False, threads=6)["Close"].rename(columns=sym)
    P.index = pd.to_datetime([d.date() for d in P.index])
    short = [k for k in ITEMS if P[k].notna().sum() < 1000]
    if "cocoa" in short:
        q = cocoa()
        P = P.reindex(P.index.union(q.index))
        P["cocoa"] = q
        short.remove("cocoa")
    for k in short:                                                   # the joint request drops one now and then
        q = yf.Ticker(ITEMS[k][0]).history(period="max", auto_adjust=False)["Close"].dropna()
        q.index = pd.to_datetime([d.date() for d in q.index])
        P = P.reindex(P.index.union(q.index))
        P[k] = q
    P = P[P.index >= "2000-08-01"].sort_index()
    if P.index[-1].date() >= TODAY:                                   # a session still running
        P = P[P.index < pd.Timestamp(TODAY)]
    for k, v in ITEMS.items():
        P[k] = P[k] / v[1]
    # the front contract closed below zero on one day in April 2020; the change figures leave it out
    out = {}
    for k in ITEMS:
        s = P[k].dropna()
        s = s[s > 0]
        if len(s) < (450 if k == "cocoa" else 1000) or (TODAY - s.index[-1].date()).days > 12:
            raise ValueError(f"{k}: {len(s)} prices to {s.index[-1] if len(s) else '-'}")
        end, last = s.index[-1], float(s.iloc[-1])
        back = lambda d: (lambda q: float(q.iloc[-1]) if len(q) else None)(s[s.index <= d])  # noqa: B023, E731
        ch = lambda b: None if not b else round((last / b - 1) * 100, 1)  # noqa: B023, E731
        y1 = s[s.index > end - pd.DateOffset(years=1)]
        ye = s.groupby(s.index.year).last()
        out[k] = dict(day=end.strftime("%Y-%m-%d"), last=sig(last, 6), d1=ch(float(s.iloc[-2])), w1=ch(back(end - pd.Timedelta(days=7))), m1=ch(back(end - pd.DateOffset(months=1))), m3=ch(back(end - pd.DateOffset(months=3))),
                      ytd=ch(back(dt.datetime(end.year - 1, 12, 31))), y1=ch(back(end - pd.DateOffset(years=1))), y3=ch(back(end - pd.DateOffset(years=3))), y5=ch(back(end - pd.DateOffset(years=5))), y10=ch(back(end - pd.DateOffset(years=10))),
                      hi=[y1.idxmax().strftime("%Y-%m-%d"), sig(float(y1.max()))], lo=[y1.idxmin().strftime("%Y-%m-%d"), sig(float(y1.min()))], top=[s.idxmax().strftime("%Y-%m-%d"), sig(float(s.max()))],
                      years={int(y): round((ye[y] / ye[y - 1] - 1) * 100, 1) for y in ye.index if y - 1 in ye.index})
    # cocoa by calendar year: December against December, with the futures' own year-end where it is known
    CY = {int(y): v for y, v in json.load(open(os.path.join(ROOT, "content", "commodities.json"), encoding="utf-8"))["cocoa_yearend"].items()}
    r = out["cocoa"]
    if P["cocoa"].notna().sum() < 1000 and r["day"][:4] == str(max(CY) + 1):
        r["ytd"] = round((r["last"] / CY[max(CY)] - 1) * 100, 1)
        r["years"] = {**r["years"], **{y: round((CY[y] / CY[y - 1] - 1) * 100, 1) for y in CY if y - 1 in CY}, max(CY) + 1: r["ytd"]}
    Q = P.where(P > 0).ffill()
    W = Q.resample("W-FRI").last()
    N = Q[Q.index > Q.index[-1] - pd.Timedelta(days=400)]
    N = N[N.index.dayofweek < 5]
    fx = yf.Ticker("CNY=X").history(period="5d")["Close"].dropna()
    return dict(cny=round(float(fx.iloc[-1]), 4) if len(fx) else (old or {}).get("cny"), rows=out, wx=[min(d.date(), Q.index[-1].date()).isoformat() for d in W.index], w={k: [sig(v) for v in W[k]] for k in ITEMS},
                dx=[d.strftime("%Y-%m-%d") for d in N.index], d={k: [sig(v) for v in N[k]] for k in ITEMS}, day=max(r["day"] for r in out.values()))


def cells(raw, want):
    """One sheet of an xlsx as rows of text, by column (openpyxl is not on the build machine)."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    tx = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).replace("&amp;", "&").strip()  # noqa: E731
    ss = [tx(m) for m in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8"), re.S)]
    names = re.findall(r'<sheet [^>]*?name="([^"]*)"', z.read("xl/workbook.xml").decode("utf-8"))
    out = []
    for row in re.findall(r"<row[^>]*>(.*?)</row>", z.read(f"xl/worksheets/sheet{names.index(want) + 1}.xml").decode("utf-8"), re.S):
        r = {}
        for at, v in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
            m = re.search(r"<v>(.*?)</v>", v or "", re.S)
            if m:
                r[re.search(r'r="([A-Z]+)', at)[1]] = ss[int(m[1])] if 't="s"' in at else m[1]
        out.append(r)
    return out


def wb(old):
    if fresh(old):
        return old
    h = get("https://www.worldbank.org/en/research/commodity-markets").decode("utf-8", "replace")
    R = cells(get(re.search(r'https://[^"\s]+CMO-Historical-Data-Monthly\.xlsx', h)[0]), "Monthly Prices")
    hd = next(r for r in R if "Silver" in r.values())
    col = {v: k for k, v in hd.items()}
    M = [r for r in R if re.fullmatch(r"\d{4}M\d\d", r.get("A", ""))]
    assert len(M) > 795, len(M)

    def series(name, f):
        out = []
        for r in M:
            try:
                out.append(sig(float(r[col[name]]) * f))
            except (KeyError, ValueError):
                out.append(None)
        return out
    s = {k: series(v[2], v[3]) for k, v in ITEMS.items() if v[2]}
    s.update({k: series(v, 1) for k, v in WB_MORE.items()})
    m = [r["A"].replace("M", "-") for r in M]
    assert m[0] == "1960-01" and 3 < s["copper"][m.index("2020-12")] < 4 and 24 < s["silver"][m.index("2020-12")] < 26 and 3.5 < s["corn"][m.index("2020-12")] < 5.5
    return dict(on=TODAY.isoformat(), m=m, s=s)


def fred(old):
    def one(i):
        o = {}
        for r in get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + i, "curl/8.4").decode().strip().splitlines()[1:]:
            d, v = r.split(",")
            if v not in (".", ""):
                o[d] = float(v)
        return o
    c, g = one("CPIAUCNS"), one("GASREGW")
    assert len(c) > 1300 and len(g) > 1800
    return dict(cpi={d[:7]: v for d, v in c.items() if d >= "1960"}, gas=[list(g), list(g.values())])


def cot(old):
    code = {v[4]: k for k, v in ITEMS.items() if v[4]}
    q = ("https://publicreporting.cftc.gov/resource/72hh-3qpy.json?$limit=50000&$order=report_date_as_yyyy_mm_dd&$select=cftc_contract_market_code%20as%20c,report_date_as_yyyy_mm_dd%20as%20d,"
         "open_interest_all%20as%20oi,m_money_positions_long_all%20as%20l,m_money_positions_short_all%20as%20s&$where=cftc_contract_market_code%20in(" + ",".join(f"%27{c}%27" for c in code) + ")")
    o = {}
    for r in json.loads(get(q)):
        k = o.setdefault(code[r["c"]], dict(d=[], net=[], oi=[]))
        k["d"].append(r["d"][:10])
        k["net"].append(int(float(r["l"])) - int(float(r["s"])))
        k["oi"].append(int(float(r["oi"])))
    assert len(o) == len(code) and all(len(v["d"]) > 900 for v in o.values()), {k: len(v["d"]) for k, v in o.items()}
    d = o["wti"]["d"]
    # one calendar for all of them
    return dict(d=d, k={k: dict(net=[dict(zip(v["d"], v["net"])).get(x) for x in d], oi=v["oi"][-1]) for k, v in o.items()})


def ngs(old):
    o = json.load(open(os.path.join(ROOT, "content", "ngas_storage.json"), encoding="utf-8"))
    o.update((old or {}).get("w", {}))
    t = get("https://ir.eia.gov/ngs/wngsr.csv").decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(t)))
    mon = lambda s: dt.datetime.strptime(s, "%d-%b-%y").date().isoformat()  # noqa: E731
    days = [mon(c) for r in rows for c in r if re.fullmatch(r"\d\d?-[A-Z][a-z]{2}-\d\d", c)][:2]
    n = [float(re.sub(r"[^\d.-]", "", c)) for c in next(r for r in rows if r and r[0] == "Total")[1:] if re.sub(r"[^\d.-]", "", c)]
    assert 300 < n[0] < 4500 and abs(n[0] - n[1] - n[2]) < 2, n
    o[days[0]], o[days[1]] = n[0], n[1]
    return dict(w={k: o[k] for k in sorted(o)}, day=days[0], now=n[0], chg=n[2], ya=n[4], avg=n[6], next=re.search(r"Next Release: ([A-Za-z]+ \d+, \d{4})", t)[1])


CROPS = {"corn": ("grains_pulses", "Corn"), "wheat": ("grains_pulses", "Wheat"), "rice": ("grains_pulses", "Rice, Milled"), "soy": ("oilseeds", "Oilseed, Soybean"), "coffee": ("coffee", "Coffee, Green"), "sugar": ("sugar", "Sugar, Centrifugal"), "cotton": ("cotton", "Cotton")}


def psd(old):
    if fresh(old):
        return old
    out = {}
    for f in dict.fromkeys(v[0] for v in CROPS.values()):
        z = zipfile.ZipFile(io.BytesIO(get(f"https://apps.fas.usda.gov/psdonline/downloads/psd_{f}_csv.zip")))
        want = {v[1]: k for k, v in CROPS.items() if v[0] == f}
        A = {"Production": "p", "Domestic Consumption": "u", "Domestic Use": "u", "Human Dom. Consumption": "u", "Ending Stocks": "s", "Exports": "x", "Imports": "i"}
        T = {k: {} for k in want.values()}
        seen = {}
        for r in csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8")):
            k, a = want.get(r["Commodity_Description"]), A.get(r["Attribute_Description"])
            if k and a and r["Market_Year"] >= "1975":
                T[k][r["Country_Name"], int(r["Market_Year"]), a] = float(r["Value"])
                if r["Calendar_Year"] + r["Month"] > seen.get(k, "") and int(r["Month"]) > 0:
                    seen[k] = r["Calendar_Year"] + r["Month"]
        for k, t in T.items():
            ys = sorted({y for _, y, _ in t})
            w = {a: [round(sum(v for (c, y_, b), v in t.items() if y_ == y and b == a)) for y in ys] for a in "pus"}
            y = ys[-1]
            top = lambda a, n=7: sorted(([c, round(v), round(t.get((c, y - 1, a), 0))] for (c, y_, b), v in t.items() if y_ == y and b == a and v > 0), key=lambda r: -r[1])[:n]  # noqa: B023, E731
            out[k] = dict(y=ys, **w, tp=top("p"), tx=top("x"), ti=top("i"), ts=top("s", 4), sx=round(sum(v for (c, y_, b), v in t.items() if y_ == y and b == "x")), si=round(sum(v for (c, y_, b), v in t.items() if y_ == y and b == "i")), rel=seen[k])
    c = out["corn"]
    assert 1100e3 < c["p"][-1] < 1500e3 and 15 < c["s"][-1] / c["u"][-1] * 100 < 40, (c["p"][-1], c["u"][-1], c["s"][-1])
    return dict(on=TODAY.isoformat(), k=out)


def owid(old):
    if fresh(old, 30):
        return old
    o = {}
    for k, u in (("prod", "oil-production-by-country"), ("use", "oil-consumption-by-country"), ("gas", "gas-production-by-country")):
        R = list(csv.reader(io.StringIO(get(f"https://ourworldindata.org/grapher/{u}.csv?v=1&csvType=full&useColumnShortNames=true").decode("utf-8"))))[1:]
        t = {}
        for e, code, y, v in (r[:4] for r in R):
            if v and (e == "World" or (len(code) == 3)):
                t.setdefault(e, {})[int(y)] = float(v)
        y = max(t["World"])
        w = t.pop("World")
        top = sorted((c for c in t if t[c].get(y)), key=lambda c: -t[c][y])[:12]
        ys = [q for q in sorted(w) if q >= 1965]
        o[k] = dict(y=y, w=round(w[y]), top=[[c, round(t[c][y] / w[y] * 100, 1), round(t[c].get(y - 10, 0) / w[y - 10] * 100, 1)] for c in top], ys=ys, s={c: [round(t[c].get(q, 0) / w[q] * 100, 1) for q in ys] for c in top[:4]})
    assert o["prod"]["top"][0][0] == "United States"
    return dict(on=TODAY.isoformat(), **o)


def stocks(old):
    import update_power as up
    C = json.load(open(os.path.join(ROOT, "content", "commodities.json"), encoding="utf-8"))
    up.C = C
    r = up.stocks(old)
    # funds against the thing they follow, over the longest common stretch
    import pandas as pd
    import yfinance as yf
    F = C["funds"]
    P = yf.download([f[0] for f in F] + [ITEMS[f[1]][0] for f in F if f[1] in ITEMS], period="max", auto_adjust=True, progress=False, threads=6)["Close"]
    out = {}
    for t, k, *_ in F:
        s = P[t].dropna()
        if len(s) < 300:
            out[t] = (old or {}).get("funds", {}).get(t)
            continue
        e = s.index[-1]
        def ch(q, d):
            q = q.dropna()
            a = q[q.index <= d]
            return round((float(q.iloc[-1]) / float(a.iloc[-1]) - 1) * 100, 1) if len(a) else None
        row = dict(px=sig(float(s.iloc[-1])), day=e.strftime("%Y-%m-%d"), ytd=ch(s, dt.datetime(e.year - 1, 12, 31)), y1=ch(s, e - pd.DateOffset(years=1)), y5=ch(s, e - pd.DateOffset(years=5)), y10=ch(s, e - pd.DateOffset(years=10)))
        if k in ITEMS:
            q = P[ITEMS[k][0]]
            row["c"] = {n: ch(q, d) for n, d in (("ytd", dt.datetime(e.year - 1, 12, 31)), ("y5", e - pd.DateOffset(years=5)), ("y10", e - pd.DateOffset(years=10)))}
        out[t] = row
    r["funds"] = out
    return r


D = {}


def main():
    global D
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for f in (wb, px, fred, cot, ngs, psd, owid, stocks):
        k = f.__name__
        if len(sys.argv) > 1 and k not in sys.argv[1:]:
            continue
        try:
            D[k] = f(D.get(k))
            print("ok", k, flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::commodities {k} not refreshed: {e!r}"[:300], flush=True)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        json.dump(D, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")


if __name__ == "__main__":
    main()
