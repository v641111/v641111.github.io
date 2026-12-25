# -*- coding: utf-8 -*-
"""The "more" block of data/memory_stocks.json behind the pages under /industry/memory/; update_memory_stocks.py calls block().

books  Micron (from 2009) and Sandisk (from 2023), quarter by quarter from SEC XBRL (data.sec.gov): $ million
fin    the makers that report in Asia: revenue, gross and operating profit, stock, spending; Yahoo gives five quarters, older ones stay
week   weekly closes from 2016, adjusted; falls: Micron's drops of 40% or more; peaks: highs by window
react  the day after each Micron and Sandisk report (8-K item 2.02), with the month before and after
val    forward P/E and price to book; peers: quotes of CXMT, Nanya, Longsys, Biwin and Seagate
Each part keeps its last good value when a source fails.
"""
import datetime as dt
import json
import math
import urllib.request

UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
SEC = "https://data.sec.gov/"
CIK = {"MU": "0000723125", "SNDK": "0002023554"}
REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"]
FLOW = {"rev": REV, "gp": ["GrossProfit"], "op": ["OperatingIncomeLoss"], "ni": ["NetIncomeLoss"], "cogs": ["CostOfGoodsAndServicesSold", "CostOfRevenue", "CostOfGoodsSold"],
        "rd": ["ResearchAndDevelopmentExpense"], "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"], "ocf": ["NetCashProvidedByUsedInOperatingActivities"]}
POINT = {"inv": ["InventoryNet"], "eq": ["StockholdersEquity"]}
WEEK = ["MU", "SNDK", "005930.KS", "000660.KS", "285A.T", "2408.TW", "WDC", "^SOX"]
FIN = ["005930.KS", "000660.KS", "285A.T", "2408.TW", "603986.SS", "688825.SS"]
# makers and module brands shown on the shares page only: name, business
PEERS = [("688825.SS", "长鑫存储", "CXMT", "DRAM", "DRAM", "CNY"), ("2408.TW", "南亚科", "Nanya", "DRAM", "DRAM", "TWD"), ("301308.SZ", "江波龙", "Longsys", "存储模组", "Memory modules", "CNY"),
         ("688525.SS", "佰维存储", "Biwin", "存储模组", "Memory modules", "CNY"), ("STX", "希捷", "Seagate", "机械硬盘", "Hard drives", "USD")]
# Micron's price cycles, each from one trough in margins to the next
CYCLES = [("2009-01", "2012-06"), ("2012-06", "2016-06"), ("2016-06", "2019-12"), ("2019-12", "2023-06"), ("2023-06", "2099-12")]


def get(url, timeout=90):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read())


def days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def num(v, d=5):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return float(f"{v:.{d}g}") if math.isfinite(v) else None


def books(t):
    G = get(f"{SEC}api/xbrl/companyfacts/CIK{CIK[t]}.json")["facts"]["us-gaap"]

    def rows(tag, unit="USD"):
        return sorted(G.get(tag, {}).get("units", {}).get(unit, []), key=lambda x: x["filed"])

    def quarters(tags, unit="USD"):
        """A quarter as filed, or a year-to-date figure less the one a quarter shorter."""
        out = {}
        for tag in tags:
            S = {(x["start"], x["end"]): x["val"] for x in rows(tag, unit) if x.get("start")}
            got = {}
            for (a, b), v in S.items():
                if 80 <= days(a, b) <= 100:
                    got[b] = v
            for (a, b), v in S.items():
                if days(a, b) > 100 and b not in got:
                    p = [c for (s, c) in S if s == a and 80 <= days(c, b) <= 100]
                    if p:
                        got[b] = v - S[a, p[0]]
            for b, v in got.items():
                out.setdefault(b, v)
        return out
    F = {k: quarters(v) for k, v in FLOW.items()}
    P = {}
    for k, tags in POINT.items():
        P[k] = {}
        for tag in tags:
            for x in rows(tag):
                P[k][x["end"]] = x["val"]
    sh = {x["end"]: x["val"] for x in rows("WeightedAverageNumberOfDilutedSharesOutstanding", "shares") if x.get("start") and 80 <= days(x["start"], x["end"]) <= 100}
    ends = sorted(e for e in F["rev"] if e >= "2008-11" and e in F["ni"])
    m = lambda D, e: None if D.get(e) is None else round(D[e] / 1e6)  # noqa: E731
    out = {"q": ends, **{k: [m(D, e) for e in ends] for k, D in {**F, **P}.items()}, "sh": [m(sh, e) for e in ends]}
    for i in range(len(ends)):  # gross profit is not always tagged
        r, c = out["rev"][i], out["cogs"][i]
        if out["gp"][i] is None and r and c:
            out["gp"][i] = r - c
        if c is None and r and out["gp"][i] is not None:
            out["cogs"][i] = r - out["gp"][i]
    if len(ends) < 8 or not out["rev"][-1]:
        raise RuntimeError(f"{t}: {len(ends)} quarters")
    return out


def fin(t, old):
    """{quarter end: {rev, gp, op, inv, capex}} in local currency, the last 12 kept."""
    import yfinance as yf
    k = yf.Ticker(t)
    out = dict(old or {})
    for df, names in ((k.quarterly_income_stmt, {"rev": "Operating Revenue", "gp": "Gross Profit", "op": "Operating Income", "cogs": "Cost Of Revenue"}), (k.quarterly_balance_sheet, {"inv": "Inventory"}), (k.quarterly_cashflow, {"capex": "Capital Expenditure"})):
        for c in df.columns:
            for a, b in names.items():
                v = num(df.loc[b, c]) if b in df.index else None
                if v is not None:
                    out.setdefault(c.strftime("%Y-%m-%d"), {})[a] = abs(v) if a == "capex" else v
    return {q: out[q] for q in sorted(out)[-12:]}


def shares():
    import yfinance as yf
    px = yf.download([t for t in WEEK], start="2008-10-01", auto_adjust=True, progress=False, threads=True)["Close"]
    S = {t: px[t].dropna() for t in WEEK}
    if len(S["MU"]) < 3000:
        raise RuntimeError("short MU history")
    week = {}
    for t, s in S.items():
        w = s[s.index >= "2016-01-01"].resample("W-FRI").last().dropna()
        week[t] = {"d": [x.strftime("%Y-%m-%d") for x in w.index[:-1]] + [s.index[-1].strftime("%Y-%m-%d")], "c": [num(v) for v in w]}
    s = S["MU"]
    D, C = [x.strftime("%Y-%m-%d") for x in s.index], [float(v) for v in s]
    falls, top, low = [], 0, 0
    for i, c in enumerate(C + [None]):
        if c is None or c >= C[top]:
            if low > top and C[low] / C[top] <= .6:
                falls.append([D[top], D[low], round((C[low] / C[top] - 1) * 100, 1), D[i] if c is not None else None])
            top = low = i if c is not None else top
        elif c < C[low]:
            low = i
    peaks = []
    for a, b in CYCLES:
        ix = [i for i, d in enumerate(D) if a <= d < b]
        k = max(ix, key=lambda i: C[i])
        peaks.append([a, b, D[k], round(C[k], 2)])
    mq = s.resample("ME").last().dropna()
    month = {x.strftime("%Y-%m"): num(v) for x, v in mq.items()}
    react = {}
    for t in CIK:
        R = get(f"{SEC}submissions/CIK{CIK[t]}.json")["filings"]["recent"]
        dd, cc = [x.strftime("%Y-%m-%d") for x in S[t].index], [float(v) for v in S[t]]
        rows = []
        for form, day, at, items in zip(R["form"], R["filingDate"], R["acceptanceDateTime"], R["items"]):
            if form != "8-K" or "2.02" not in items or day < "2019":
                continue
            i = next((j for j, d in enumerate(dd) if d >= day), None)
            if i is None:
                continue
            if dd[i] == day and int(at[11:13]) >= 18:
                i += 1
            if i < 1 or i >= len(cc):
                continue
            g = lambda a, b: round((cc[b] / cc[a] - 1) * 100, 1) if 0 <= a and b < len(cc) else None  # noqa: E731
            rows.append([dd[i], g(i - 1, i), g(i - 22, i - 1), g(i, i + 21)])
        react[t] = sorted(rows)[-20:]
    return dict(week=week, falls=falls, peaks=peaks, month=month, react=react)


def peers():
    """Quotes of the smaller names, in the shape update_memory_stocks.quote() gives."""
    import yfinance as yf
    from update_memory_stocks import quote
    px = yf.download([p[0] for p in PEERS] + ["CNY=X", "TWD=X"], period="2y", auto_adjust=True, progress=False, threads=True)["Close"]
    out = {}
    for t, zn, en, zb, eb, cur in PEERS:
        q = quote(px[t], None)
        q.pop("spark")
        i = yf.Ticker(t).info
        fx = 1 if cur == "USD" else float(px[cur + "=X"].dropna().iloc[-1])
        out[t] = dict(q, zh=zn, en=en, biz_zh=zb, biz_en=eb, cur=cur, pe=num(i.get("trailingPE"), 3), mcap_usd=num((i.get("marketCap") or 0) / fx, 4) or None)
    return out


def val():
    import yfinance as yf
    out = {}
    for t in ("MU", "SNDK", "005930.KS", "000660.KS", "285A.T", "2408.TW"):
        i = yf.Ticker(t).info
        out[t] = {"fpe": num(i.get("forwardPE"), 3), "pb": num(i.get("priceToBook"), 3), "pe": num(i.get("trailingPE"), 3)}
    if not out["MU"]["fpe"]:
        raise RuntimeError("no valuation")
    return out


def block(old):
    old = old or {}
    out = {k: old.get(k) for k in ("books", "fin", "week", "falls", "peaks", "month", "react", "val", "peers") if old.get(k)}
    out.setdefault("books", {})
    out.setdefault("fin", {})
    for t in CIK:
        try:
            out["books"][t] = books(t)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::memory books {t}: {e}")
    for t in FIN:
        try:
            out["fin"][t] = fin(t, out["fin"].get(t))
        except Exception as e:  # noqa: BLE001
            print(f"::warning::memory accounts {t}: {e}")
    for nm, f in (("shares", shares), ("valuation", val), ("peers", peers)):
        try:
            r = f()
            out.update(r if nm == "shares" else {"val" if nm == "valuation" else nm: r})
        except Exception as e:  # noqa: BLE001
            print(f"::warning::memory {nm}: {e}")
    return out


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    B = block({})
    print({k: len(json.dumps(v)) for k, v in B.items()})
