# -*- coding: utf-8 -*-
"""Data for /industry/macro/ -> data/macro.json, run by industry_loop.py.

    python scripts/update_macro.py [part ...]

fred    US money, prices, rates, output, jobs, debt and exchange rates: FRED, Federal Reserve Bank of St. Louis
cn      China: money, prices, output, lending rates, reserve ratio, PMI, trade, retail (East Money, from the statistics bureau, the central bank and customs)
wb      GDP, prices and money by country since 1960: World Bank, CC BY 4.0
bis     central bank rates and debt by borrower: Bank for International Settlements
money   euro-area M2 (ECB) and Japanese M2 (Bank of Japan)
tsy     who holds US debt and what it costs: US Treasury (public domain)
px      S&P 500 since 1927, gold and the dollar index (Yahoo; gold before 2000 from the World Bank)
A part that fails keeps its last figures. wb and bis are read again after five days, the rest once a day.
Series are {"s": first month "YYYY-MM" or quarter, "f": "m" or "q", "v": [...]}.
"""
import csv
import datetime as dt
import io
import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request
import warnings
import zipfile
from concurrent.futures import ThreadPoolExecutor

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "macro.json")
UA = "static-site-build/1.0 (python-urllib)"
TODAY = dt.datetime.now(dt.timezone.utc).date()
# series: how days and weeks become months ("avg", "end"); None = already monthly or quarterly. Kept from the year given.
FRED = {"M2SL": None, "GDP": None, "GDPC1": None, "GDPDEF": None, "M2V": None, "BOGMBASE": None, "WALCL": "end", "CPIAUCNS": None, "CPIAUCSL": None, "CPILFESL": None, "PCEPI": None, "PCEPILFE": None, "FEDFUNDS": None,
        "DGS10": "avg", "DGS2": "avg", "T10Y3M": "avg", "GS10": None, "TB3MS": None, "MORTGAGE30US": "avg", "DFII10": "avg", "T10YIE": "avg", "UNRATE": None, "PAYEMS": None, "SAHMREALTIME": None, "ICSA": "avg", "NFCI": "avg", "USREC": None,
        "INDPRO": None, "PSAVERT": None, "CES0500000003": None, "GFDEGDQ188S": None, "GFDEBTN": None, "A091RC1Q027SBEA": None, "FGRECPT": None, "FYFSGDA188S": None, "FDHBFRBN": None, "FDHBFIN": None, "CSUSHPINSA": None, "NCBEILQ027S": None,
        "ECBASSETSW": "end", "ECBDFR": "end", "JPNASSETS": None, "EXCHUS": None, "EXUSEU": None, "EXJPUS": None, "RBUSBIS": None, "RBCNBIS": None, "RBJPBIS": None, "TDSP": None, "MEHOINUSA672N": None, "JTSJOL": None,
        "CPIUFDNS": None, "CUUR0000SAH1": None, "CUUR0000SEHA": None, "CPIMEDNS": None, "CUUR0000SEEB": None, "CUUR0000SETB01": None, "CUUR0000SETA01": None, "CUUR0000SETA02": None, "CUUR0000SEFV": None, "CPIAPPNS": None, "CUUR0000SERA02": None, "CUUR0000SEHF01": None}
TARGET = ("DFEDTAR", "DFEDTARU")                                       # the Fed's target by day: every change is kept
WBI = {"gdp": "NY.GDP.MKTP.CD", "pc": "NY.GDP.PCAP.CD", "ppp": "NY.GDP.MKTP.PP.CD", "g": "NY.GDP.MKTP.KD.ZG", "cpi": "FP.CPI.TOTL.ZG", "mg": "FM.LBL.BMNY.ZG", "mr": "FM.LBL.BMNY.GD.ZS", "pop": "SP.POP.TOTL"}
EM = {"m2": ("RPT_ECONOMY_CURRENCY_SUPPLY", {"m2": "BASIC_CURRENCY", "m2y": "BASIC_CURRENCY_SAME", "m1y": "CURRENCY_SAME"}), "cpi": ("RPT_ECONOMY_CPI", {"cpi": "NATIONAL_SAME"}), "ppi": ("RPT_ECONOMY_PPI", {"ppi": "BASE_SAME"}),
      "gdp": ("RPT_ECONOMY_GDP", {"gdp": "DOMESTICL_PRODUCT_BASE", "gdpy": "SUM_SAME"}), "pmi": ("RPT_ECONOMY_PMI", {"pmi": "MAKE_INDEX", "nmi": "NMAKE_INDEX"}), "loan": ("RPT_ECONOMY_RMB_LOAN", {"loan": "RMB_LOAN"}),
      "trade": ("RPT_ECONOMY_CUSTOMS", {"ex": "EXIT_BASE", "exy": "EXIT_BASE_SAME", "im": "IMPORT_BASE"}), "retail": ("RPT_ECONOMY_TOTAL_RETAIL", {"rt": "RETAIL_TOTAL", "rty": "RETAIL_TOTAL_SAME"})}
BANKS = ["US", "XM", "JP", "GB", "CN", "CA", "AU", "NZ", "CH", "SE", "NO", "KR", "IN", "ID", "BR", "MX", "ZA", "TR", "RU", "HK"]
CREDIT = ["US", "CN", "JP", "XM", "GB", "DE", "FR", "IT", "ES", "GR", "CA", "AU", "KR", "IN", "BR", "MX", "SG", "HK", "CH", "SE", "TR", "ZA", "ID", "TH", "MY", "PL", "AR", "RU", "SA", "NL", "BE"]


def get(u, ua=UA, t=60):
    try:
        import certifi
        c = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        c = None
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=t, context=c).read()


def sig(v, n=6):
    return None if v is None or v != v else float(f"{v:.{n}g}")


def fresh(old, days=5):
    return bool(old) and (TODAY - dt.date.fromisoformat(old["on"])).days < days


def series(rows, how=None):
    """[(date, value)] -> months or quarters with no gaps in the dates."""
    if how:
        g = {}
        for d, v in rows:
            g.setdefault(d[:7], []).append(v)
        rows = [(m, sum(v) / len(v) if how == "avg" else v[-1]) for m, v in sorted(g.items())]
    else:
        rows = [(d[:7], v) for d, v in rows]
    k = [int(d[:4]) * 12 + int(d[5:7]) - 1 for d, _ in rows]
    step = min(b - a for a, b in zip(k, k[1:]))
    at = dict(zip(k, (v for _, v in rows)))
    return dict(s=rows[0][0], f={1: "m", 3: "q", 12: "y"}[step], v=[sig(at.get(i)) for i in range(k[0], k[-1] + 1, step)])


def fred_rows(i):
    for n in range(3):
        try:
            t = get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + i, "curl/8.4", 40).decode()
            return [(a, float(b)) for a, b in (x.split(",") for x in t.strip().splitlines()[1:]) if b not in (".", "")]
        except Exception:                                             # noqa: BLE001  one retry is usually enough
            if n == 2:
                raise


def fred(old):
    with ThreadPoolExecutor(6) as p:
        R = dict(zip([*FRED, *TARGET], p.map(fred_rows, [*FRED, *TARGET])))
    out = {i: series(R[i], how) for i, how in FRED.items()}
    out["now"] = {i: [R[i][-1][0], R[i][-1][1]] for i in ("ECBDFR", "DGS10", "DGS2", "T10Y3M", "MORTGAGE30US", "DFII10", "T10YIE", "WALCL", "ICSA", "NFCI")}
    t = R["DFEDTAR"] + R["DFEDTARU"]                                  # one target to December 2008, the top of a range since
    ch, last = [], None
    for d, v in t:
        if v != last:
            ch.append([d, v])
            last = v
    out["target"] = ch
    if (TODAY - dt.date.fromisoformat(R["CPIAUCNS"][-1][0])).days > 120:
        raise ValueError("prices stopped")
    return out


def em(rep, sort="REPORT_DATE"):
    rows, pg = [], 1
    while True:
        q = urllib.parse.urlencode(dict(reportName=rep, columns="ALL", pageSize=500, pageNumber=pg, sortColumns=sort, sortTypes=1))
        r = json.loads(get("https://datacenter-web.eastmoney.com/api/data/v1/get?" + q, "Mozilla/5.0"))["result"]
        rows += r["data"]
        if pg >= r["pages"]:
            return rows
        pg += 1


def cn(old):
    out = {}
    for rep, cols in EM.values():
        rows = em(rep)
        for k, c in cols.items():
            v = [(r["REPORT_DATE"][:10], r[c]) for r in rows if r[c] is not None]
            out[k] = series(v)
    last, lpr = None, []
    for r in em("RPTA_WEB_RATE", "TRADE_DATE"):
        a = (r["LPR1Y"], r["LPR5Y"])
        if r["LPR1Y"] and a != last:
            lpr.append([r["TRADE_DATE"][:10], *a])
            last = a
    out["lpr"] = lpr
    out["rrr"] = [[r["TRADE_DATE_NEW"][:10], r["INTEREST_RATE_BA"]] for r in em("RPT_ECONOMY_DEPOSIT_RESERVE") if r["TRADE_DATE_NEW"]]
    if len(out["m2"]["v"]) < 200:
        raise ValueError("short history")
    return out


def wb(old):
    if fresh(old):
        return old
    real = {c["id"]: (c["iso2Code"], c["name"]) for c in json.loads(get("https://api.worldbank.org/v2/country?format=json&per_page=400"))[1] if c["region"]["value"] != "Aggregates"}
    real["WLD"] = ("1W", "World")
    real["EMU"] = ("XC", "Euro area")

    def one(k):
        out, pg = {}, 1
        while True:
            for n in range(3):
                j = json.loads(get(f"https://api.worldbank.org/v2/country/all/indicator/{WBI[k]}?format=json&per_page=20000&page={pg}", t=90))
                if len(j) == 2:
                    break
                print("   ", k, str(j)[:160])
                time.sleep(3)
            m, r = j
            for x in r:
                if x["value"] is not None and x["countryiso3code"] in real:
                    out.setdefault(x["countryiso3code"], {})[int(x["date"])] = x["value"]
            if pg >= m["pages"]:
                return k, out
            pg += 1
    with ThreadPoolExecutor(3) as p:
        I = dict(p.map(one, WBI))
    out = dict(on=TODAY.isoformat(), name={k: v[1] for k, v in real.items()})
    # every country that was once among the twenty largest, in $ billions
    yrs = sorted({y for v in I["gdp"].values() for y in v})
    big = set()
    for y in yrs:
        big |= set(sorted((c for c in I["gdp"] if c not in ("WLD", "EMU") and y in I["gdp"][c]), key=lambda c: -I["gdp"][c][y])[:20])
    out["years"] = [yrs[0], yrs[-1]]
    out["gdp"] = {c: [None if y not in I["gdp"][c] else sig(I["gdp"][c][y] / 1e9, 5) for y in yrs] for c in sorted(big | {"WLD", "EMU"})}
    last = lambda k, c: (lambda d: [max(d), d[max(d)]] if d else None)(I[k].get(c, {}))  # noqa: E731
    out["last"] = {c: {k: (lambda q: None if not q else [q[0], sig(q[1], 5)])(last(k, c)) for k in WBI} for c in real if (last("gdp", c) or [0, 0])[1] > 2e10 or c in ("WLD", "EMU")}
    out["pc"] = {c: {y: sig(v, 5) for y, v in I["pc"].get(c, {}).items()} for c in ("USA", "CHN", "JPN", "KOR", "IND", "DEU", "WLD")}
    out["cng"] = {k: {y: sig(v, 5) for y, v in I[k]["CHN"].items()} for k in ("g", "cpi", "mg", "mr")}
    # money growth and inflation since 2000, yearly averages of the logs, countries with 18 years or more
    import math
    sc = []
    for c in I["mg"]:
        if c in ("WLD", "EMU"):
            continue
        ys = [y for y in range(2000, yrs[-1] + 1) if y in I["mg"][c] and y in I["cpi"].get(c, {}) and y in I["g"].get(c, {}) and I["mg"][c][y] > -90 and I["cpi"][c][y] > -90]
        if len(ys) >= 18 and I["pop"].get(c, {}).get(ys[-1], 0) > 1e6:
            a = lambda k: (math.exp(sum(math.log(1 + I[k][c][y] / 100) for y in ys) / len(ys)) - 1) * 100  # noqa: B023, E731
            sc.append([c, real[c][1], round(a("mg"), 2), round(a("cpi"), 2), round(a("g"), 2), ys[0], ys[-1], sig(I["pop"][c][ys[-1]] / 1e6, 3)])
    out["scatter"] = sc
    if len(sc) < 60 or len(out["gdp"]) < 25:
        raise ValueError(f"{len(sc)} countries")
    return out


def bis(old):
    if fresh(old):
        return old

    def z(n):
        a = zipfile.ZipFile(io.BytesIO(get(f"https://data.bis.org/static/bulk/{n}_csv_flat.zip", t=120)))
        return csv.DictReader(io.TextIOWrapper(a.open(a.namelist()[0]), encoding="utf-8-sig"))
    code = lambda s: s.split(":")[0].strip()  # noqa: E731
    P, C, L = {}, {}, {}
    a = zipfile.ZipFile(io.BytesIO(get("https://data.bis.org/static/bulk/WS_CBPOL_csv_flat.zip", t=120)))
    R = csv.reader(io.TextIOWrapper(a.open(a.namelist()[0]), encoding="utf-8-sig"))
    H = [code(x) for x in next(R)]
    fq, ar, tp, ob = (H.index(x) for x in ("FREQ", "REF_AREA", "TIME_PERIOD", "OBS_VALUE"))
    since = (TODAY - dt.timedelta(days=60)).isoformat()             # daily rows are many: only the last weeks matter
    for r in R:
        if r[fq][0] == "D" and r[tp] < since or r[ob] in ("", "NaN"):
            continue
        a = code(r[ar])
        if a not in BANKS:
            continue
        if r[fq][0] == "M":
            P.setdefault(a, []).append((r[tp] + "-01", float(r[ob])))
        elif r[fq][0] == "D":
            L[a] = max(L.get(a, ("",)), (r[tp], float(r[ob])))
    for a, (d, v) in L.items():                                           # the month under way, from the daily rows
        if a in P and d[:7] + "-01" > max(P[a])[0]:
            P[a].append((d[:7] + "-01", v))
    for r in z("WS_TC"):
        f = {code(k): v for k, v in r.items() if k}
        a, b = code(f["BORROWERS_CTY"]), code(f["TC_BORROWERS"])
        if a in CREDIT and b in "GHN" and code(f["TC_LENDERS"]) == "A" and code(f["UNIT_TYPE"]) == "770" and code(f["TC_ADJUST"]) == "A" and code(f["VALUATION"]) in "MN" and f["OBS_VALUE"] not in ("", "NaN"):
            q = f["TIME_PERIOD"]
            C.setdefault(a, {}).setdefault(b, {}).setdefault(code(f["VALUATION"]), []).append((f"{q[:4]}-{int(q[-1]) * 3 - 2:02d}-01", float(f["OBS_VALUE"])))
    out = dict(on=TODAY.isoformat(), rate={k: series(sorted(v)) for k, v in P.items()}, debt={k: {b: series(sorted(v.get("M") or v["N"])) for b, v in d.items()} for k, d in C.items()})
    for v in out["rate"].values():
        cut = max(0, len(v["v"]) - 12 * 36)
        y = int(v["s"][:4]) * 12 + int(v["s"][5:7]) - 1 + cut
        v.update(s=f"{y // 12}-{y % 12 + 1:02d}", v=v["v"][cut:])
    if len(out["rate"]) < 15 or len(out["debt"]) < 25:
        raise ValueError(f"{len(out['rate'])} banks, {len(out['debt'])} borrowers")
    return out


def money(old):
    t = get("https://data-api.ecb.europa.eu/service/data/BSI/M.U2.Y.V.M20.X.1.U2.2300.Z01.E?format=csvdata").decode()
    e = [(r["TIME_PERIOD"] + "-01", float(r["OBS_VALUE"]) / 1000) for r in csv.DictReader(io.StringIO(t))]            # € billions
    j = json.loads(get("https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=200304"))["RESULTSET"][0]["VALUES"]
    jp = [(f"{str(d)[:4]}-{str(d)[4:6]}-01", v / 10) for d, v in zip(j["SURVEY_DATES"], j["VALUES"]) if v is not None]  # ¥ billions
    return dict(ea=series(sorted(e)), jp=series(jp))


def tsy(old):
    t = get("https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/slt_table5.txt").decode("latin-1").splitlines()
    i = next(n for n, x in enumerate(t) if x.startswith("Country"))
    m = t[i].split("\t")[1:]
    hold = []
    for x in t[i + 1:]:
        c = x.split("\t")
        if len(c) < 14 or not c[0].strip():
            continue
        n = lambda s: float(s.replace(",", ""))  # noqa: E731
        try:
            hold.append([c[0].strip(), n(c[1]), n(c[13])])
        except ValueError:
            continue
    F = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/"
    a = json.loads(get(F + "avg_interest_rates?filter=security_desc:eq:Total%20Interest-bearing%20Debt&sort=record_date&page[size]=1000"))["data"]
    d = json.loads(get(F + "debt_to_penny?sort=-record_date&page[size]=1"))["data"][0]
    y = json.loads(get(F + "debt_to_penny?sort=-record_date&page[size]=1&filter=record_date:lte:" + (TODAY - dt.timedelta(days=365)).isoformat()))["data"][0]
    if len(hold) < 15:
        raise ValueError("holders")
    return dict(m=[m[0].strip(), m[12].strip()], hold=hold, rate=series([(r["record_date"], float(r["avg_interest_rate_amt"])) for r in a]), debt=[d["record_date"], round(float(d["tot_pub_debt_out_amt"]) / 1e9, 1), y["record_date"], round(float(y["tot_pub_debt_out_amt"]) / 1e9, 1), round(float(d["debt_held_public_amt"]) / 1e9, 1)])


def cycles(target):
    """The Fed's rate cycles: the list kept by hand, then whatever came after it."""
    H = [list(x) for x in json.load(open(os.path.join(ROOT, "content", "macro.json"), encoding="utf-8"))["cycles"]]
    day0 = lambda d: (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()  # noqa: E731  the series starts the day after the announcement
    for (_, r0), (d, r1) in zip(target, target[1:]):
        if day0(d) <= H[-1][2]:
            continue
        k = "up" if r1 > r0 else "down"
        if H[-1][0] == k:
            H[-1][2], H[-1][4] = day0(d), r1
        else:
            H.append([k, day0(d), day0(d), r0, r1])
    return H


def px(old):
    import pandas as pd
    import yfinance as yf
    out = {}
    for k, s in (("spx", "^GSPC"), ("dxy", "DX-Y.NYB"), ("gold", "GC=F")):
        p = yf.Ticker(s).history(period="max", auto_adjust=False)["Close"].dropna()
        p.index = pd.to_datetime([d.date() for d in p.index])
        if len(p) < 5000 or (TODAY - p.index[-1].date()).days > 10:
            raise ValueError(f"{s}: {len(p)}")
        out[k] = series([(d.strftime("%Y-%m-%d"), float(v)) for d, v in p.items()], "end")
        if k == "spx":
            D_ = p
        out[k + "_now"] = [p.index[-1].strftime("%Y-%m-%d"), sig(float(p.iloc[-1]))]
    w = json.load(open(os.path.join(ROOT, "data", "commodities.json"), encoding="utf-8"))["wb"]
    g = out["gold"]
    old_ = [(m + "-01", v) for m, v in zip(w["m"], w["s"]["gold"]) if v and m < g["s"]]
    out["gold"] = series(old_ + [(m, v) for m, v in months(g)])
    # what the index did after the first move of every rate cycle, and around every recession
    F = D["fred"]
    P = [float(v) for v in D_.values]
    import bisect
    X = [d.strftime("%Y-%m-%d") for d in D_.index]
    on = lambda d: P[bisect.bisect_right(X, d) - 1]  # noqa: E731

    def after(d, m):
        n = int(d[:4]) * 12 + int(d[5:7]) - 1 + m
        return f"{n // 12}-{n % 12 + 1:02d}-{d[8:]}"
    out["cycles"] = [dict(k=k, a=a, b=b, r0=r0, r1=r1, p=[round((on(after(a, m)) / on(a) - 1) * 100, 1) for m in range(25) if after(a, m) <= X[-1]]) for k, a, b, r0, r1 in cycles(F["target"])]
    rec, st = [], None
    R = [(d[:7], v) for d, v in months(F["USREC"])]
    for i, (m, v) in enumerate(R):
        if v and st is None:
            st = m
        if not v and st:
            e = R[i - 1][0]
            if st > "1948":
                hi = low = 0
                for x, y in zip(X, P):
                    if after(st + "-01", -12) <= x < after(e + "-01", 7):
                        hi = max(hi, y)
                        low = min(low, y / hi - 1)
                rec.append([st, e, round(low * 100)])
            st = None
    out["rec"] = rec + ([[st, None, None]] if st else [])
    return out


def months(s):
    k, st = int(s["s"][:4]) * 12 + int(s["s"][5:7]) - 1, {"m": 1, "q": 3, "y": 12}[s["f"]]
    for i, v in enumerate(s["v"]):
        n = k + i * st
        yield f"{n // 12}-{n % 12 + 1:02d}-01", v


def main():
    global D
    sys.stdout.reconfigure(encoding="utf-8")
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    at = D.setdefault("at", {})
    parts = dict(fred=fred, cn=cn, wb=wb, bis=bis, money=money, tsy=tsy, px=px)
    want = sys.argv[1:] or list(parts)

    def run(k):
        try:
            return k, parts[k](D.get(k)), None
        except Exception as e:                                        # noqa: BLE001  keep the last figures
            return k, None, repr(e)[:200]
    with ThreadPoolExecutor(4) as p:
        for k, r, e in p.map(run, want):
            if e:
                print(f"  {k} failed, keeping the last figures: {e}")
            else:
                D[k], at[k] = r, TODAY.isoformat()
                print(f"  {k} ok")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(D, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote data/macro.json {os.path.getsize(OUT) / 1e3:.0f} KB")


if __name__ == "__main__":
    main()
