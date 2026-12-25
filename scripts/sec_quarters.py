# -*- coding: utf-8 -*-
"""Quarterly revenue, profit and trailing-year earnings per share from SEC filings.

    get(universe, info, splits) -> {ticker: {"q": [[end, revenue, net income] x 24], "e": [[public from, EPS TTM]], "s": date}}

Figures are the ones first filed (XBRL company facts at data.sec.gov), so a
price-earnings history built on "e" uses only what was public on each day.
Fiscal fourth quarters are never filed on their own: the year minus its first
three quarters. Which XBRL tag a company uses varies, so each candidate is
compared with Yahoo's trailing figure and one that disagrees is dropped rather
than shown. Companies that file 20-F or 40-F have no quarters here.

data/us_quarters.json keeps the result; an entry is fetched again after 20 hours.
"""
import concurrent.futures as cf
import datetime as dt
import gzip
import json
import os
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "us_quarters.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)", "Accept-Encoding": "gzip"}
REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenuesNetOfInterestExpense",
       "RegulatedAndUnregulatedOperatingRevenue", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet",
       "RealEstateRevenueNet", "OperatingLeaseLeaseIncome", "ElectricUtilityRevenue"]
NI = ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic", "NetIncomeLossAvailableToCommonStockholdersDiluted", "ProfitLoss"]
SH = ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfShareOutstandingBasicAndDiluted"]
D = dt.date.fromisoformat
BEFORE = {"XOM": 34088}   # filings made under an earlier SEC number


def quarters(F, tag, unit, add=True, last=False):
    """{period end: (value, filed)}. add=False for averages such as share counts, where the year stands in for Q4.
    last=True takes the latest filing of each figure, so that sold businesses are out of every quarter alike."""
    q, y, cum, q2, cum2 = {}, {}, {}, {}, {}
    for e in F.get(tag, {}).get("units", {}).get(unit, []):
        if "start" not in e or not e["form"].startswith(("10-Q", "10-K")):
            continue
        n = (D(e["end"]) - D(e["start"])).days
        if 70 <= n <= 125:
            if e["end"] not in q2 or e["filed"] > q2[e["end"]][1]:
                q2[e["end"]] = (e["val"], e["filed"], e["start"])
            if e["end"] not in q or e["filed"] < q[e["end"]][1]:
                q[e["end"]] = (e["val"], e["filed"], e["start"])
        elif 160 <= n <= 380:
            k = (e["start"], e["end"])
            if k not in cum2 or e["filed"] > cum2[k][1]:
                cum2[k] = (e["val"], e["filed"])
            if k not in cum or e["filed"] < cum[k][1]:
                cum[k] = (e["val"], e["filed"])
            if n >= 350 and (e["end"] not in y or e["filed"] < y[e["end"]][1]):
                y[e["end"]] = (e["val"], e["filed"], e["start"])
    # an annual figure filed under a three-month period
    for k, x in list(q.items()):
        if add and k in y and x[0] == y[k][0] and x[0]:
            q.pop(k), q2.pop(k, None)
    if last:
        q, cum = q2, cum2
    if add:
        # a quarter nobody filed on its own (always the fourth) is the longer period minus the quarters known inside it
        for (s, end), (v, fl) in sorted(cum.items(), key=lambda x: (x[0][1], -D(x[0][0]).toordinal())):
            want = round((D(end) - D(s)).days / 91.3)
            ins = sorted(k for k in q if s < k <= end and (D(q[k][2]) - D(s)).days > -6)
            if len(ins) != want - 1:
                continue
            gap = end
            if end in ins:                 # the hole is earlier: it ends the day before the next quarter starts
                at = [s] + [(D(k) + dt.timedelta(days=1)).isoformat() for k in ins]
                hole = next((q[k][2] for k, x in zip(ins, at) if (D(q[k][2]) - D(x)).days > 60), None)
                if not hole:
                    continue
                gap = (D(hole) - dt.timedelta(days=1)).isoformat()
            got = sum(q[k][0] for k in ins)
            # quarters restated before the year was filed (a business sold, say) come off on the year's own basis
            new = sum(q2.get(k, q[k])[0] for k in ins)
            if not last and abs(new - got) > .02 * abs(got) and near(cum2[(s, end)][0], v, .01):
                got = new
            q[gap] = (v - got, fl, s if want == 1 else (D(gap) - dt.timedelta(days=90)).isoformat())
    else:
        for end, (v, fl, s) in y.items():
            if end not in q or q[end][1] > fl:
                q[end] = (v, fl, s)
    return {k: q[k][:2] for k in sorted(q)}


def merge(qs):
    """The first series with a recent year, its holes filled from others that agree with it where both exist."""
    lim = (dt.date.today() - dt.timedelta(days=160)).isoformat()
    base = next((q for q in qs if q and list(q)[-1] > lim), None)
    if not base:
        return {}
    out = dict(base)
    for q in qs:
        both = [abs(q[k][0] - base[k][0]) / max(abs(base[k][0]), 1) for k in q if k in base]
        if q is not base and len(both) >= 3 and sorted(both)[len(both) // 2] < .02:
            for k in q:
                out.setdefault(k, q[k])
    return {k: out[k] for k in sorted(out)}


def fours(q):
    """Every run of four consecutive quarters, as lists of period ends."""
    ends = list(q)
    for i in range(3, len(ends)):
        r = ends[i - 3:i + 1]
        if 230 <= (D(r[3]) - D(r[0])).days <= 310:
            yield r


def near(a, b, tol):
    return a is not None and b is not None and abs(a - b) <= tol * max(abs(b), 1e-9)


def build(F, inf, splits):
    def fac(day):
        f = 1.0
        for d, r in splits:
            if d > day:
                f *= r
        return f
    recent = (dt.date.today() - dt.timedelta(days=160)).isoformat()

    def ttm(q):
        r = [x for x in fours(q)]
        return (sum(q[k][0] for k in r[-1]), r[-1][3]) if r and r[-1][3] > recent else (None, "")
    out = {}
    # --- revenue and profit bars
    want = inf.get("totalRevenue")
    cand = [(abs(v / want - 1), i) for i, t in enumerate(REV) for v, _ in [ttm(quarters(F, t, "USD"))] if v and want]
    rev = {}
    if cand and min(cand)[0] < .12:
        i = min(cand)[1]
        rev = merge([quarters(F, t, "USD", last=True) for t in [REV[i]] + REV[:i] + REV[i + 1:]])
    nis = [quarters(F, t, "USD") for t in NI]
    nis = [merge(nis[i:i + 1] + nis[:i] + nis[i + 1:]) for i in range(len(nis))]
    ni = next((q for q in nis if ttm(q)[0] is not None), {})
    if rev:
        nl = merge([quarters(F, t, "USD", last=True) for t in NI])
        ni_ = {**ni, **nl}
        ks = [k for k in rev if k in ni_][-24:]
        # a quarter worked out from the year that is far from its neighbours mixes two bases: start after it
        direct = {(e["end"], e["val"]) for t in REV for e in F.get(t, {}).get("units", {}).get("USD", []) if "start" in e and 70 <= (D(e["end"]) - D(e["start"])).days <= 125}
        for i in range(len(ks) - 1, -1, -1):
            nb = sorted(rev[k][0] for k in ks[max(0, i - 3):i] + ks[i + 1:i + 4])
            if (ks[i], rev[ks[i]][0]) not in direct and nb and not .58 < rev[ks[i]][0] / max(nb[len(nb) // 2], 1) < 1.75:
                ks = ks[i + 1:]
                break
        # only an unbroken run up to the latest quarter
        for i in range(len(ks) - 1, 0, -1):
            if (D(ks[i]) - D(ks[i - 1])).days > 130:
                ks = ks[i:]
                break
        if len(ks) >= 6:
            out["q"] = [[k, round(rev[k][0] / 1e6, 1), round(ni_[k][0] / 1e6, 1)] for k in ks]
    # --- EPS over the trailing four quarters, in today's shares
    eps_now, best = inf.get("trailingEps"), None
    opts = []
    for sht in SH:
        sh = quarters(F, sht, "shares", add=False)
        # some filings give the count in thousands or millions
        if sh:
            adj = {k: x[0] * fac(x[1]) for k, x in sh.items()}
            mid = sorted(adj.values())[len(adj) // 2]
            for k, x in list(sh.items()):
                m = next((m for m in (1, 1e3, 1e6, 1e-3) if mid and .08 < adj[k] * m / mid < 12), None)
                sh[k] = (x[0] * m, x[1]) if m else (0, x[1])
        for q in nis:
            st = [(q[r[3]][1], sum(q[k][0] for k in r) / (sh[r[3]][0] * fac(sh[r[3]][1])), r[3]) for r in fours(q) if r[3] in sh and sh[r[3]][0] > 0]
            opts.append(st)
    e = quarters(F, "EarningsPerShareDiluted", "USD/shares")
    opts.append([(e[r[3]][1], sum(e[k][0] / fac(e[k][1]) for k in r), r[3]) for r in fours(e)])
    for st in opts:
        if len(st) >= 4 and st[-1][2] > recent and eps_now is not None:
            miss = abs(st[-1][1] - eps_now) / max(abs(eps_now), .05)
            if miss < .2 and (best is None or miss < best[0] - .04 or len(st) > len(best[1]) + 4):
                best = (miss, st)
    if best:
        seen = {}
        for fl, v, end in best[1]:
            if fl not in seen or end > seen[fl][1]:
                seen[fl] = (v, end)
        steps, last = [], ""
        for fl in sorted(seen):   # an old period first tagged years later must not displace newer figures
            if seen[fl][1] > last:
                last = seen[fl][1]
                steps.append([fl, round(seen[fl][0], 4)])
        out["e"] = steps
    return out


def fetch(cik):
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json"
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                b = r.read()
                return json.loads(gzip.decompress(b) if r.headers.get("Content-Encoding") == "gzip" else b)["facts"].get("us-gaap", {})
        except Exception:  # noqa: BLE001
            time.sleep(2 * (i + 1))
    return None


def get(uni, info, splits):
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    now = dt.datetime.now(dt.timezone.utc)
    lim = (now - dt.timedelta(hours=20)).strftime("%Y-%m-%dT%H:%MZ")
    todo = [u for u in uni if u.get("cik") and old.get(u["t"], {}).get("f", "") < lim]

    def one(u):
        F = fetch(u["cik"])
        if F is None:
            return u["t"], None
        if u["t"] in BEFORE:
            for tag, x in (fetch(BEFORE[u["t"]]) or {}).items():
                for un, rows in x["units"].items():
                    F.setdefault(tag, {"units": {}})["units"].setdefault(un, []).extend(rows)
        try:
            r = build(F, info.get(u["t"], {}), splits.get(u["t"], []))
        except Exception as e:  # noqa: BLE001
            print("  sec", u["t"], repr(e)[:80])
            return u["t"], None
        r.update(f=now.strftime("%Y-%m-%dT%H:%MZ"), s=now.date().isoformat())
        return u["t"], r
    out = {u["t"]: old[u["t"]] for u in uni if u["t"] in old}
    bad = 0
    with cf.ThreadPoolExecutor(4) as ex:      # data.sec.gov allows 10 requests a second
        for t, r in ex.map(one, todo):
            bad += r is None
            if r is not None:
                out[t] = r
    if todo:
        json.dump(out, open(DATA, "w", encoding="utf-8"), separators=(",", ":"))
    print(f"  SEC quarters: {len(todo)} fetched, {bad} failed; revenue for {sum('q' in v for v in out.values())}, EPS history for {sum('e' in v for v in out.values())}")
    return out
