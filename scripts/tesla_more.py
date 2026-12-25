# -*- coding: utf-8 -*-
"""The extra blocks of data/tesla.json behind the seven Tesla pages; update_tesla.py calls them.

fleet   from the same Robotaxi Log answer as `robotaxi`: new cars a week, cars by city, the state
        registries by date, and what a ride costs beside UberX (weekly medians of its price log)
crash   NHTSA's Standing General Order file: every crash reported for a driverless Tesla
books   Tesla's quarterly totals from SEC XBRL (data.sec.gov), Q4 worked out as the year less nine months
stock   split-adjusted closes, the day after each earnings and delivery report (dates from SEC filings),
        analyst estimates, short interest, and the move the options price in for the next report
"""
import csv
import datetime as dt
import io
import json
import statistics
import urllib.request
from collections import Counter, defaultdict

UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
RL = "https://robotaxilog.com/api/"
SEC = "https://data.sec.gov/"
CIK = "0001318605"


def get(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def monday(s):
    d = dt.date.fromisoformat(s)
    return (d - dt.timedelta(days=d.weekday())).isoformat()


# ---------------------------------------------------------------- robotaxi
def city_at(c, day):
    """Where a car ran on a day: its city now, or the one it had before."""
    if day >= (c.get("citySince") or c["firstSeen"]):
        return c.get("city") or ""
    for p in c.get("pastCities") or []:
        if day < p["until"]:
            return p["city"]
    return c.get("city") or ""


def fleet(old, counted):
    cars = [c for c in json.loads(get(RL + "cars"))["cars"] if counted(c) and c.get("firstSeen")]
    today = json.loads(get(RL + "summary"))["day"]
    new = defaultdict(lambda: [0, 0])
    for c in cars:
        new[monday(c["firstSeen"])][c.get("model") == "cybercab"] += 1
    d, weeks = dt.date.fromisoformat(monday(min(c["firstSeen"] for c in cars))), []
    while d.isoformat() <= today:
        weeks.append(d.isoformat())
        d += dt.timedelta(days=7)

    def live(k):
        return [c for c in cars if c["firstSeen"] <= k and (not c.get("deprecated") or (c.get("lastSeen") or c["firstSeen"]) >= k)]
    ends = [min((dt.date.fromisoformat(w) + dt.timedelta(days=6)).isoformat(), today) for w in weeks]
    by = [Counter(city_at(c, e) for c in live(e)) for e in ends]
    ago = Counter(city_at(c, k) for k in [(dt.date.fromisoformat(today) - dt.timedelta(days=30)).isoformat()] for c in live(k))
    first = {}
    for c in cars:
        for n, s in [(c.get("city"), c.get("citySince") or c["firstSeen"])] + [(p["city"], c["firstSeen"]) for p in (c.get("pastCities") or [])[:1]]:
            if n:
                first[n] = min(first.get(n, "9"), s)
    names = sorted((n for n in by[-1] if n), key=lambda n: -by[-1][n])
    reg = defaultdict(lambda: [0, 0])
    for u in ("registry", "registry/fl"):
        R = json.loads(get(RL + u))
        m = R.get("models") or {}
        for v, day in (R.get("dates") or {}).items():
            reg[day][(m.get(v) or "").lower() == "cybercab"] += 1
    tot, cum = [0, 0], []
    for day in sorted(reg):
        tot = [tot[0] + reg[day][0], tot[1] + reg[day][1]]
        cum.append([day, *tot])
    return {"day": today, "weeks": weeks, "new_y": [new[w][0] for w in weeks], "new_c": [new[w][1] for w in weeks],
            "city": {n: [b[n] for b in by] for n in names}, "first": {n: first[n] for n in names}, "ago30": {n: ago[n] for n in names},
            "ago30_all": sum(ago.values()), "registry": cum, "fares": fares()}


def fares():
    """Weekly medians: {trip: {vehicle: [[monday, fare, wait, quotes]]}}. 'usual' is a trip of about a mile, 'long' about fourteen."""
    F, W, D = defaultdict(list), defaultdict(list), defaultdict(list)
    for q in json.loads(get(RL + "quotes?since=2026-08"))["quotes"]:
        kind = "usual" if q.get("trip") == "usual" else q.get("named")
        if kind not in ("usual", "long"):
            continue
        w = monday(q["at"][:10])
        if q.get("miles"):
            D[kind].append(q["miles"])
        for o in q["options"]:
            k = {"model_y": "tesla", "cybercab": "tesla", "uber_x": "uber"}.get(o["vehicle"])
            if k and o.get("fare"):
                F[kind, k, w].append(o["fare"])
                if o.get("waitMin") is not None:
                    W[kind, k, w].append(o["waitMin"])
    out = {"miles": {k: round(statistics.median(v), 1) for k, v in D.items()}}
    for kind, k, w in sorted(F):
        v = F[kind, k, w]
        if len(v) >= 8:
            out.setdefault(kind, {}).setdefault(k, []).append([w, round(statistics.median(v), 2), statistics.median(W[kind, k, w] or [0]), len(v)])
    return out


# ---------------------------------------------------------------- crashes
MON = {m: i for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}


def crash(old):
    today = dt.date.today().isoformat()
    if old and old.get("read", "") > (dt.date.today() - dt.timedelta(days=6)).isoformat():
        return old
    rows = list(csv.DictReader(io.StringIO(get("https://static.nhtsa.gov/odi/ffdd/sgo-2021-01/SGO-2021-01_Incident_Reports_ADS.csv", 120))))
    seen, all_ = {}, defaultdict(set)
    for r in rows:
        k = r["Same Incident ID"] or r["Report ID"]
        all_[r["Reporting Entity"]].add(k)
        if r["Reporting Entity"].startswith("Tesla") and (k not in seen or int(r["Report Version"] or 0) > int(seen[k]["Report Version"] or 0)):
            seen[k] = r
    if not seen:
        raise RuntimeError("no Tesla rows in the NHTSA file")

    def ym(s):
        return f"{s[4:]}-{MON[s[:3]]:02d}"
    T = list(seen.values())
    hurt = [r for r in T if any(w in r["Highest Injury Severity Alleged"] for w in ("Minor", "Moderate", "Serious", "Fatal"))]
    speed = [int(r["SV Precrash Speed (MPH)"]) for r in T if r["SV Precrash Speed (MPH)"].isdigit()]
    return {"read": today, "last": max(ym(r["Incident Date"]) for r in rows if r["Incident Date"][:3] in MON), "n": len(T),
            "months": dict(sorted(Counter(ym(r["Incident Date"]) for r in T if r["Incident Date"][:3] in MON).items())),
            "city": Counter(r["City"] for r in T).most_common(6), "with": Counter(r["Crash With"] for r in T).most_common(12),
            "doing": Counter(r["SV Pre-Crash Movement"] for r in T).most_common(12), "hurt": len(hurt),
            "worst": Counter(r["Highest Injury Severity Alleged"] for r in hurt).most_common(), "speed": sorted(speed),
            "others": {"Waymo": len(all_.get("Waymo LLC", ())), "Zoox": len(all_.get("Zoox, Inc.", ()))}}


# ---------------------------------------------------------------- quarterly books
FLOW = {"rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"], "gp": ["GrossProfit"], "op": ["OperatingIncomeLoss"], "ni": ["NetIncomeLossAvailableToCommonStockholdersBasic", "NetIncomeLoss"],
        "rd": ["ResearchAndDevelopmentExpense"], "ocf": ["NetCashProvidedByUsedInOperatingActivities"], "capex": ["PaymentsToAcquirePropertyPlantAndEquipment"],
        "sbc": ["ShareBasedCompensation"], "tax": ["IncomeTaxExpenseBenefit"],
        "int": ["InterestExpenseNonoperating", "InterestExpense"]}
SHARE = {"basic": ["WeightedAverageNumberOfSharesOutstandingBasic"], "eps": ["EarningsPerShareDiluted"]}
POINT = {"cash": ["CashAndCashEquivalentsAtCarryingValue"], "sti": ["ShortTermInvestments"], "inv": ["InventoryNet"], "btc": ["CryptoAssetFairValueNoncurrent", "CryptoAssetFairValue"]}


def books(old):
    facts = json.loads(get(f"{SEC}api/xbrl/companyfacts/CIK{CIK}.json", 120))["facts"]
    G = facts["us-gaap"]

    def span(tag, unit="USD"):
        """{(start, end): value}, the latest filing winning."""
        out = {}
        for x in sorted(G.get(tag, {}).get("units", {}).get(unit, []), key=lambda x: x["filed"]):
            out[x.get("start"), x["end"]] = x["val"]
        return out

    def quarters(tags):
        out = {}
        for tag in tags:
            S = span(tag)
            for (a, b), v in S.items():
                if a is None:
                    continue
                n = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
                if 80 <= n <= 100:
                    out.setdefault(b, v)
                elif n > 100 and a.endswith("-01-01"):
                    # a year-to-date figure less the one a quarter shorter
                    p = {"06-30": "03-31", "09-30": "06-30", "12-31": "09-30"}.get(b[5:])
                    if p and (a, b[:5] + p) in S:
                        out.setdefault(b, v - S[a, b[:5] + p])
        return out
    F = {k: quarters(t) for k, t in FLOW.items()}
    # per share and share counts: the quarter as filed; a fourth quarter is not filed on its own
    F_ = {k: {b: v for (a, b), v in span(t[0], u).items() if a and 80 <= (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days <= 100} for (k, t), u in zip(SHARE.items(), ("shares", "USD/shares"))}
    P = {}
    for k, tags in POINT.items():
        P[k] = {}
        for tag in tags:
            for (_a, b), v in span(tag).items():
                P[k].setdefault(b, v)
    ends = sorted(e for e in F["rev"] if e >= "2022-01-01" and e in F["ni"])
    shares = sorted({(x["end"], x["val"]) for x in facts["dei"]["EntityCommonStockSharesOutstanding"]["units"]["shares"] if x["end"] > "2023"})
    m = 1e6
    return {"q": [f"{e[:4]}Q{int(e[5:7]) // 3}" for e in ends], **{k: [round(F[k][e] / m) if e in F[k] else None for e in ends] for k in F},
            "basic": [round(F_["basic"][e] / m) if e in F_["basic"] else None for e in ends], "eps": [F_["eps"].get(e) for e in ends],
            **{k: [round(P[k][e] / m) if e in P[k] else None for e in ends] for k in P}, "shares": shares}


# ---------------------------------------------------------------- the share
def stock(old):
    import yfinance as yf
    t = yf.Ticker("TSLA")
    h = t.history(period="max", interval="1d", auto_adjust=False)
    if len(h) < 3000:
        raise RuntimeError("short TSLA history")
    D = [d.strftime("%Y-%m-%d") for d in h.index]
    C = [round(float(v), 4) for v in h["Close"]]
    ix = {d: i for i, d in enumerate(D)}

    def after(day):
        return next((i for i, d in enumerate(D) if d >= day), None)

    # reports: 8-Ks with item 2.02; those of the first days of a quarter are deliveries, the rest earnings
    R = json.loads(get(f"{SEC}submissions/CIK{CIK}.json"))["filings"]["recent"]
    earn, deliv = [], []
    for form, day, at, items in zip(R["form"], R["filingDate"], R["acceptanceDateTime"], R["items"]):
        if form != "8-K" or "2.02" not in items or day < "2019-07":
            continue
        d = dt.date.fromisoformat(day)
        first = d.month in (1, 4, 7, 10) and d.day <= 9
        # published before the open (13:30 or 14:30 UTC): the same day's move; otherwise the next day's
        i = after(day)
        if i is None:
            continue
        if D[i] == day and int(at[11:13]) >= 18:
            i += 1
        if i < 1 or i >= len(C):
            continue
        prev = f"{d.year if d.month > 3 else d.year - 1}Q{(d.month - 1) // 3 or 4}"
        (deliv if first else earn).append([prev, D[i], round((C[i] / C[i - 1] - 1) * 100, 2)])
    years = {}
    for d, c in zip(D, C):
        years[d[:4]] = c
    ys = sorted(years)
    ann = [[y, round((years[y] / (years[ys[i - 1]] if i else C[0]) - 1) * 100, 1)] for i, y in enumerate(ys)]
    # falls of 40% or more from a record, until the record is passed
    falls, top, low = [], 0, 0
    for i, c in enumerate(C + [None]):
        if c is None or c >= C[top]:
            if low > top and C[low] / C[top] <= .6:
                falls.append([D[top], D[low], round((C[low] / C[top] - 1) * 100, 1), D[i] if c is not None else None])
            top = low = i if c is not None else top
        elif c < C[low]:
            low = i
    wk = list(range(0, len(D), 5))
    if wk[-1] != len(D) - 1:
        wk.append(len(D) - 1)
    out = {"weekly": [[D[i], round(C[i], 2)] for i in wk], "last": [D[-1], round(C[-1], 2)], "top": [D[top], round(C[top], 2)], "earn": sorted(earn, key=lambda r: r[1]), "deliv": sorted(deliv, key=lambda r: r[1]), "years": ann, "falls": falls}
    # price and share count at each quarter's end, for the price-to-sales history
    n = sorted({(x["end"], x["val"]) for x in json.loads(get(f"{SEC}api/xbrl/companyconcept/CIK{CIK}/dei/EntityCommonStockSharesOutstanding.json"))["units"]["shares"]})
    out["shares_q"] = []
    for y in range(2023, dt.date.today().year + 1):
        for q in (1, 2, 3, 4):
            e = f"{y}-{q * 3:02d}-{31 if q in (1, 4) else 30}"
            i, c = max((j for j, d in enumerate(D) if d <= e), default=None), next((v for d, v in n if d > e), None)
            if c and D[-1] > e:
                out["shares_q"].append([f"{y}Q{q}", round(C[i], 2), c])
    k = len(D) - 1
    m6 = (dt.date.fromisoformat(D[k]) - dt.timedelta(days=182)).isoformat()
    m1 = (dt.date.fromisoformat(D[k]) - dt.timedelta(days=30)).isoformat()
    out["avg6"] = round(statistics.mean(C[ix_] for ix_ in range(k + 1) if D[ix_] > m6), 2)
    out["avg30"] = round(statistics.mean(C[ix_] for ix_ in range(k + 1) if D[ix_] > m1), 2)
    i = t.info
    num = {a: i.get(b) for a, b in {"shares": "sharesOutstanding", "pe": "trailingPE", "fpe": "forwardPE", "short": "sharesShort", "short_prev": "sharesShortPriorMonth", "short_pct": "shortPercentOfFloat",
                                   "short_day": "dateShortInterest", "inst": "heldPercentInstitutions", "insider": "heldPercentInsiders", "debt": "totalDebt"}.items()}
    if num["short_day"]:
        num["short_day"] = dt.datetime.fromtimestamp(num["short_day"], dt.timezone.utc).strftime("%Y-%m-%d")
    out["info"] = num
    try:
        p = t.analyst_price_targets
        out["target"] = {k_: p.get(k_) for k_ in ("low", "mean", "median", "high")}
        r = t.recommendations.iloc[0]
        out["rating"] = [int(r[x]) for x in ("strongBuy", "buy", "hold", "sell", "strongSell")]
        e, v = t.earnings_estimate, t.revenue_estimate
        out["est"] = {q: {"eps": float(e.loc[q, "avg"]), "eps_low": float(e.loc[q, "low"]), "eps_high": float(e.loc[q, "high"]), "n": int(e.loc[q, "numberOfAnalysts"]), "rev": float(v.loc[q, "avg"])} for q in ("0q", "0y", "+1y")}
    except Exception as x:  # noqa: BLE001
        print("tesla estimates:", x)
        for q in ("target", "rating", "est"):
            if old and old.get(q):
                out[q] = old[q]
    peers = []
    for s_, zh, en in (("TM", "丰田", "Toyota"), ("GM", "通用", "GM"), ("RACE", "法拉利", "Ferrari"), ("F", "福特", "Ford"), ("HMC", "本田", "Honda"), ("STLA", "Stellantis", "Stellantis")):
        try:
            j = yf.Ticker(s_).info
            peers.append([s_, zh, en, j["marketCap"], j.get("forwardPE")])
        except Exception as x:  # noqa: BLE001
            print("tesla peer", s_, x)
    out["peers"] = peers if len(peers) == 6 else (old or {}).get("peers", [])
    try:
        out["implied"] = implied()
    except Exception as x:  # noqa: BLE001
        print("tesla options:", x)
        if old and old.get("implied"):
            out["implied"] = old["implied"]
    return out


def implied():
    """The price of a straddle at the money, as a share of the stock, on the first expiry after the next report."""
    j = json.loads(get("https://usoption.zxcapitalgroup.com/data/t/TSLA.json"))
    S, e = j["spot"]["price"], j.get("earn")
    k = next(i for i, x in enumerate(j["exps"]) if x[0] > e)
    q = {}
    for r in j["c"]:
        if r[0] == k and r[3] and r[4]:
            q.setdefault(r[2], {})[r[1]] = (r[3] + r[4]) / 2
    K = min((s for s in q if len(q[s]) == 2), key=lambda s: abs(s - S))
    return {"day": j["spot"]["time"][:10], "earn": e, "exp": j["exps"][k][0], "strike": K, "move": round(sum(q[K].values()) / S * 100, 1)}
