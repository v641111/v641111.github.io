# -*- coding: utf-8 -*-
"""Numbers behind /industry/ai/ (AI compute), written to data/compute.json.

    python scripts/update_compute.py              # everything
    python scripts/update_compute.py sec rent     # only these parts

sec     quarterly accounts of the five big clouds, the chip makers and CoreWeave, SEC company facts, once a day
epoch   chip sales, owners, users, imports, components and AI-company revenue: Epoch AI (CC BY 4.0), every two days
rent    list, reserved and spot prices of GPU servers: Azure's and Oracle's public price lists, once a day; keeps one row a month
cn      quarterly accounts of the listed Chinese AI-chip designers, East Money
stocks  share prices, Yahoo Finance
A part that fails keeps the figures of the last run. Guidance, contracts, roadmaps and rules are in content/compute.json, by hand.
"""
import collections
import csv
import datetime as dt
import io
import json
import os
import sys
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
import update_industry_ai as U  # noqa: E402

OUT = os.path.join(ROOT, "data", "compute.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
TODAY = dt.date.today()
EPOCH = "https://epoch.ai/data/"
CIK = dict(MSFT="0000789019", GOOGL="0001652044", AMZN="0001018724", META="0001326801", ORCL="0001341439", NVDA="0001045810", AMD="0000002488", AVGO="0001730168", CRWV="0001769628")
FLOW = dict(capex=U.CAPEX_TAGS, ocf=["NetCashProvidedByUsedInOperatingActivities"], rev=U.REV_TAGS, dep=["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndOther", "Depreciation", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet"],
            ni=["NetIncomeLoss", "ProfitLoss"], int=["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"])
STOCK = dict(rpo=["RevenueRemainingPerformanceObligation"], debt=["LongTermDebtNoncurrent", "LongTermNotesAndLoans"], inv=["InventoryNet"])
AZ = {"A100": ("Standard_ND96amsr_A100_v4", 8), "H100": ("Standard_ND96isr_H100_v5", 8), "H200": ("Standard_ND96isr_H200_v5", 8), "GB200": ("Standard_ND128isr_NDR_GB200_v6", 4), "MI300X": ("Standard_ND96isr_MI300X_v5", 8), "H100s": ("Standard_NC40ads_H100_v5", 1)}
US = {"eastus", "eastus2", "westus", "westus2", "westus3", "centralus", "northcentralus", "southcentralus"}
OCI = {"B95907": "A100", "B98415": "H100", "B110519": "H200", "B110978": "B200", "B110979": "GB200", "B112237": "B300", "B112140": "GB300", "B109485": "MI300X", "B111758": "MI355X"}
CN = [("688256", "Cambricon", "寒武纪"), ("688041", "Hygon", "海光信息"), ("688795", "Moore Threads", "摩尔线程"), ("688802", "MetaX", "沐曦股份")]


def get(u, t=90):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t).read()


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def cq(end):
    """The calendar quarter an ISO date ends or falls in."""
    return f"{end[:4]}Q{(int(end[5:7]) + 2) // 3}"


# ------------------------------------------------------------ company accounts
def sec(old):
    def one(t):
        F = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK[t]}.json"))
        r = {}
        for k, tags in FLOW.items():
            q = {}
            for e, v in U.quarters(F, tags).items():
                if e >= "2022-02":
                    q[U.cal_q(e)] = round(v / 1e9, 3)
            r[k] = dict(sorted(q.items()))
        g = F["facts"].get("us-gaap", {})
        for k, tags in STOCK.items():
            d = {}
            for tag in tags:                                             # the first tag that is still in use
                u = [x for x in g.get(tag, {}).get("units", {}).get("USD", []) if x["end"] >= "2022-02"]
                if u and max(x["end"] for x in u) >= (TODAY - dt.timedelta(days=200)).isoformat():
                    d = {U.cal_q(x["end"]): round(x["val"] / 1e9, 1) for x in sorted(u, key=lambda x: (x["end"], x.get("filed", "")))}
                    break
            r[k] = d
        r["end"] = max((x["end"] for tg in FLOW["rev"] for x in g.get(tg, {}).get("units", {}).get("USD", [])), default=None)
        return t, r
    with ThreadPoolExecutor(4) as p:
        c = dict(p.map(one, CIK))
    if any(not c[t]["capex"] for t in CIK):
        raise ValueError("no investment figures for " + ", ".join(t for t in CIK if not c[t]["capex"]))
    return c


# ------------------------------------------------------------ Epoch AI
def epoch(old):
    def z(name):
        a = zipfile.ZipFile(io.BytesIO(get(EPOCH + name, 180)))
        return lambda f: list(csv.DictReader(io.StringIO(a.read(next(n for n in a.namelist() if n.split("/")[-1] == f)).decode("utf-8-sig"))))
    N = ["ai_chip_sales.zip", "ai_chip_owners.zip", "ai_chip_users.zip", "ai_chip_components.zip", "ai_chip_trade/ai_chip_trade.zip", "ai_companies.zip"]
    with ThreadPoolExecutor(3) as p:
        sales, own, users, comp, trade, cos = p.map(z, N)
    H, W, USD = "Compute estimate in H100e (median)", "Total TDP (W)", "Cost Estimate (USD)"
    out = {}
    # what each maker sold in a quarter: thousands of H100 equivalents, thousands of chips, GW, $ billions
    s, types, open_ = {}, {}, set()
    for r in sales("timelines_by_chip.csv"):
        q, m = cq(r["End date"]), r["Chip manufacturer"]
        a = s.setdefault(q, {}).setdefault(m, [0, 0, 0, 0])
        for i, v in enumerate((num(r[H]) / 1e3, num(r["Number of Units"]) / 1e3, num(r[W]) / 1e9, num(r[USD]) / 1e9)):
            a[i] += v
        t = types.setdefault(q, {}).setdefault(r["Chip type"], [m, 0, 0])
        t[1] += num(r[H]) / 1e3
        t[2] += num(r["Number of Units"]) / 1e3
        if r["Incomplete"]:
            open_.add(f"{q} {m}")
    rd = lambda v, d=2: [round(x, d) if isinstance(x, float) else x for x in v]  # noqa: E731
    out["sales"] = {q: {m: rd(v, 3) for m, v in d.items()} for q, d in sorted(s.items())}
    out["types"] = {q: {t: rd(v, 1) for t, v in d.items()} for q, d in sorted(types.items())}
    out["part"] = sorted(open_)
    cum = {}
    for r in sales("cumulative_timelines_by_designer.csv"):
        cum.setdefault(cq(r["End date"]), {})[r["Chip manufacturer"]] = [round(num(r[H]) / 1e3), round(num(r["Power in MW (median)"]))]
    out["cum"] = dict(sorted(cum.items()))
    out["chips"] = [dict(n=r["Name"], m=r["Designer"], cn=bool(r["Primarily for Chinese market"]), w=num(r["TDP (W) (from ML Hardware (linked))"]) or num(r["Unofficial estimated TDP (W)"]) or None, op=num(r["8-bit OP/s"]) / 1e12 or None, mem=num(r["Memory"]) / 1e9 or None,
                         bw=num(r["Memory bandwidth"]) / 1e12 or None, h=round(num(r["H100e"]), 3), usd=num(r["Cost per chip (approx.)"]) or None, d=r["Release date"]) for r in sales("chip_types.csv")]
    # who holds it, at the end of each quarter with every owner filled in
    o, bad = {}, set()
    for r in own("cumulative_by_designer.csv"):
        q = cq(r["End date"])
        a = o.setdefault(q, {})
        a[r["Owner"]] = a.get(r["Owner"], 0) + num(r[H]) / 1e3
        if r["Incomplete"]:
            bad.add(q)
    out["own"] = {q: {k: round(v) for k, v in d.items()} for q, d in sorted(o.items()) if q not in bad}
    mk = collections.defaultdict(lambda: collections.defaultdict(float))
    q0 = max(out["own"])
    for r in own("cumulative_by_designer.csv"):
        if cq(r["End date"]) == q0:
            mk[r["Owner"]][r["Chip manufacturer"]] += num(r[H]) / 1e3
    out["ownby"] = {k: {a: round(b) for a, b in v.items()} for k, v in mk.items()}
    out["use"] = {}
    for r in users("year_end_by_lab.csv"):
        out["use"].setdefault(r["Year"], {})[r["Lab"]] = [round(num(r[k]) / 1e3) for k in ("h100e_med", "h100e_p5", "h100e_p95")]
    # supply: share of the world's packaging and memory, and what goes into one chip
    qk = lambda s: s[3:] + s[:2]  # noqa: E731
    sh = {}
    for r in comp("quarterly_by_designer.csv"):
        a = [num(r.get(k)) for k in ("CoWoS share (%) (median)", "HBM share (%) (median)", "Logic share (%) (median)", "CoWoS wafers (median)")]
        if a[0]:                                                        # the last quarter is still being counted
            sh.setdefault(qk(r["Quarter"]), {})[r["Designer"]] = rd(a, 1)
    out["share"] = dict(sorted(sh.items()))
    out["cowos"] = {qk(r["Quarter"]): round(num(r["CoWoS supply (median)"])) for r in comp("supply_denominators.csv") if num(r["CoWoS supply (median)"])}
    last = max(out["share"])
    bom = {}
    for r in comp("quarterly_by_chip.csv"):
        if qk(r["Quarter"]) != last or not r.get("Chip type"):
            continue
        u = out["types"].get(last, {}).get(r["Chip type"], [0, 0, 0])[2] * 1e3
        c = [num(r[f"{k} cost (USD) (median)"]) for k in ("Logic", "CoWoS", "HBM", "Auxiliary")]
        if u > 2e4 and c[0]:
            bom[r["Chip type"]] = [round(x / u) for x in c]
    out["bom"] = bom
    # imports: $ billions and thousands of H100 equivalents
    im, by = {}, collections.defaultdict(float)
    for r in trade("by_country.csv"):
        v = num(r["Quarterly compute capacity (H100e)"]) / 1e3
        if v >= 5 or r["Country"] in ("China", "United States"):
            im.setdefault(r["Quarter"].replace(" ", ""), {})[r["Country"]] = [round(num(r["Quarterly trade value (USD)"]) / 1e9, 2), round(v), round(num(r["Cumulative compute capacity (H100e)"]) / 1e3)]
    out["imp"] = dict(sorted(im.items()))
    q1 = max(im)
    for r in trade("by_country_breakdown.csv"):
        if r["Quarter"].replace(" ", "") == q1 and r["Country"] == "China":
            by[r["Designer"]] += num(r["Quarterly compute capacity (H100e)"]) / 1e3
    out["cnby"] = {k: round(v) for k, v in by.items() if v >= 1}
    # yearly rate of revenue, whole companies, $ billions
    rv = {}
    for r in cos("ai_companies_revenue_reports.csv"):
        v = num(r["Annualized revenue (USD)"])
        if v and r["Date"] and r["Scope"] == "Full company" and r["Confidence"] in ("Confident", "Likely"):
            rv.setdefault(r["Company"], {})[r["Date"]] = round(v / 1e9, 3)
    out["rev"] = {k: sorted(v.items()) for k, v in rv.items()}
    if len(out["sales"]) < 15 or len(out["own"]) < 12 or not out["bom"]:
        raise ValueError("short tables")
    return out


# ------------------------------------------------------------ rental prices
def rent(old):
    def azure(sku):
        u = "https://prices.azure.com/api/retail/prices?$filter=" + urllib.parse.quote(f"serviceName eq 'Virtual Machines' and armSkuName eq '{sku}'")
        r = []
        while u and len(r) < 1500:
            d = json.loads(get(u))
            r += d["Items"]
            u = d.get("NextPageLink")
        return [x for x in r if x["armRegionName"] in US and "Windows" not in x["productName"] and x["retailPrice"] > 0]
    A = {}
    for k, (sku, n) in AZ.items():
        R = azure(sku)
        f = lambda c: min((x for x in R if c(x)), key=lambda x: x["retailPrice"], default=None)  # noqa: E731, B023
        spot = f(lambda x: "Spot" in x["meterName"])
        od = f(lambda x: x["type"] == "Consumption" and "Spot" not in x["meterName"] and "Low Priority" not in x["meterName"])
        res = {t: f(lambda x: x["type"] == "Reservation" and x.get("reservationTerm") == t) for t in ("1 Year", "3 Years")}  # noqa: B023
        if not od:
            continue
        A[k] = dict(od=round(od["retailPrice"] / n, 2), since=min(x["effectiveStartDate"][:10] for x in R if x["type"] == "Consumption" and x["retailPrice"] == od["retailPrice"]),
                    y1=res["1 Year"] and round(res["1 Year"]["retailPrice"] / n / 8760, 2), y3=res["3 Years"] and round(res["3 Years"]["retailPrice"] / n / 26280, 2),
                    spot=round(spot["retailPrice"] / n, 2) if spot and spot["retailPrice"] < od["retailPrice"] * .9 else None)
    if "H100" not in A:
        raise ValueError("no Azure prices")
    try:
        O = {}
        for r in json.loads(get("https://apexapps.oracle.com/pls/apex/cetools/api/v1/products/?currencyCode=USD"))["items"]:
            if r["partNumber"] in OCI:
                O[OCI[r["partNumber"]]] = max(p["value"] for c in r["currencyCodeLocalizations"] for p in c["prices"])
    except Exception as e:  # noqa: BLE001
        print("  oracle", repr(e)[:90])
        O = (old or {}).get("oci", {})
    h = (old or {}).get("h", {})
    h[TODAY.isoformat()[:7]] = {k: [v["od"], v["y1"], v["spot"]] for k, v in A.items()}
    return dict(day=TODAY.isoformat(), az=A, oci=O, h=h)


def cn(old):
    U.CN_OPTICAL = CN
    return U.eastmoney()


def stocks(old):
    import update_power as up
    up.C = json.load(open(os.path.join(ROOT, "content", "compute.json"), encoding="utf-8"))
    return up.stocks(old)


def main():
    want = sys.argv[1:]
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    at = D.setdefault("at", {})
    for k, f, days in (("sec", sec, 1), ("epoch", epoch, 2), ("rent", rent, 1), ("cn", cn, 1), ("stocks", stocks, 0)):
        if want and k not in want:
            continue
        if not want and k in D and at.get(k) and (TODAY - dt.date.fromisoformat(at[k])).days < days:
            continue
        try:
            D[k] = f(D.get(k))
            at[k] = TODAY.isoformat()
            print("ok", k)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::compute {k} not refreshed: {e!r}"[:300])
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(D, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")


if __name__ == "__main__":
    main()
