"""Data for the AI pages of /industry/: compute, optical modules and power.

    python scripts/update_industry_ai.py            # all sources
    INDUSTRY_SKIP=prices python scripts/...         # skip yfinance

Writes data/industry_ai.json. Every source is fetched on its own; one that
fails keeps the previous run's block (marked "stale") so a bad day never
blanks a page.

Sources
- Epoch AI, Frontier Data Centers hub (CC BY): every tracked AI data centre's
  power and H100-equivalents over time, with Epoch's build-out estimates.
- SEC EDGAR company facts: hyperscaler capital spending (cash paid for
  property and equipment) and US optical vendors' revenue, quarter by quarter.
- East Money data centre (业绩报表): A-share optical module makers' revenue
  and profit, quarter by quarter.
- FRED: US average residential electricity price (APU000072610).
- Yahoo Finance via yfinance: share prices of the optical and power baskets.
Hand-kept facts with their sources (Leopold Aschenbrenner's tables, PJM
auctions, LBNL/IEA/EIA figures, market-research numbers) live in
content/industry_ai.json, not here.
"""
import csv
import datetime
import io
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "industry_ai.json")
UA = "ZXCapital research (static site build)"
TODAY = datetime.date.today().isoformat()

HYPERSCALERS = [("MSFT", "Microsoft", "微软", "0000789019"), ("GOOGL", "Alphabet", "谷歌", "0001652044"),
                ("AMZN", "Amazon", "亚马逊", "0001018724"), ("META", "Meta", "Meta", "0001326801"),
                ("ORCL", "Oracle", "甲骨文", "0001341439")]
CAPEX_TAGS = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]
REV_TAGS = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "RevenueFromContractWithCustomerIncludingAssessedTax"]
US_OPTICAL = [("COHR", "Coherent", "Coherent", "0000820318"), ("LITE", "Lumentum", "Lumentum", "0001633978"),
              ("FN", "Fabrinet", "Fabrinet", "0001408710")]
CN_OPTICAL = [("300308", "Innolight", "中际旭创"), ("300502", "Eoptolink", "新易盛"), ("300394", "TFC Optical", "天孚通信"),
              ("002281", "Accelink", "光迅科技"), ("000988", "HGTECH", "华工科技")]
BASKETS = {
    "optical": [("300308.SZ", "中际旭创", "Innolight"), ("300502.SZ", "新易盛", "Eoptolink"), ("300394.SZ", "天孚通信", "TFC"),
                ("COHR", "Coherent", "Coherent"), ("LITE", "Lumentum", "Lumentum"), ("FN", "Fabrinet", "Fabrinet")],
    "power": [("GEV", "GE Vernova", "GE Vernova"), ("VST", "Vistra", "Vistra"), ("CEG", "Constellation", "Constellation"),
              ("TLN", "Talen", "Talen"), ("NRG", "NRG", "NRG"), ("VRT", "Vertiv", "Vertiv"), ("ETN", "伊顿", "Eaton")],
    "bench": [("^GSPC", "标普500", "S&P 500"), ("SOXX", "费城半导体ETF", "SOXX"), ("XLU", "公用事业ETF", "XLU")],
}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")


def num(x):
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- Epoch AI
def epoch():
    base = "https://epoch.ai/data/data_centers/"
    dcs = list(csv.DictReader(io.StringIO(get(base + "data_centers.csv"))))
    tl = list(csv.DictReader(io.StringIO(get(base + "data_center_timelines.csv"))))
    info = {}
    for r in dcs:
        info[r["Name"]] = {
            "owner": r["Owner"].split("#")[0].strip().rstrip(","), "users": [u.split("#")[0].strip() for u in r["Users"].split(",") if u.strip()],
            "country": r["Country"], "chips": r["All chip types"], "project": r["Project"],
            "now_mw": num(r["Current power (MW)"]) or 0, "now_h100e": num(r["Current H100 equivalents"]) or 0,
            "now_cost": num(r["Current total capital cost (2025 USD billions)"]) or 0}
    series = {}
    for r in tl:
        d = r["Date"][:10]
        series.setdefault(r["Data center"], []).append((d, num(r["Power (MW)"]) or 0, num(r["H100 equivalents"]) or 0,
                                                     num(r["Total capital cost (2025 USD billions)"]) or 0))
    for s in series.values():
        s.sort()

    def at(name, day):
        """Power, H100e, cost of a data centre on a day: last timeline point on or before it."""
        p = (0, 0, 0)
        for d, mw, h, c in series[name]:
            if d > day:
                break
            p = (mw, h, c)
        return p

    # month-end grid from 2022 to the end of Epoch's projections
    last = max(d for s in series.values() for d, *_ in s)
    days, y, m = [], 2022, 1
    while f"{y}-{m:02d}" <= last[:7]:
        nxt = datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)
        days.append(nxt.isoformat())
        y, m = y + m // 12, m % 12 + 1
    largest, total = [], []
    for d in days:
        best, tot = ("", 0, 0, 0), 0
        for n in series:
            mw, h, c = at(n, d)
            tot += mw
            if mw > best[1]:
                best = (n, mw, h, c)
        largest.append([d, best[0], round(best[1]), round(best[2]), round(best[3], 1)])
        total.append([d, round(tot)])
    # "Current power" in Epoch's site table is IT power; the timelines carry total facility power,
    # which is what Leopold's numbers mean (about 1 kW per H100 including overhead). Use facility power throughout.
    for n, v in info.items():
        v["it_mw"] = v.pop("now_mw")
        if n in series:
            v["now_mw"], v["now_h100e"], v["now_cost"] = at(n, TODAY)
        else:
            v["now_mw"] = v["it_mw"]
    top = sorted(info.items(), key=lambda kv: -kv[1]["now_mw"])
    # biggest planned size of each site (its last timeline point)
    peak = {n: max(s, key=lambda x: x[1]) for n, s in series.items()}
    rows = []
    for n, v in top:
        pk = peak.get(n, (None, 0, 0, 0))
        rows.append({"name": n, **v, "plan_mw": round(pk[1]), "plan_date": pk[0], "plan_h100e": round(pk[2]), "plan_cost": round(pk[3], 1)})
    return {"asof": TODAY, "largest": largest, "total": total, "sites": rows[:40], "n_sites": len(info),
            "source": "Epoch AI, Frontier Data Centers Hub (CC BY 4.0)", "url": "https://epoch.ai/data/ai-data-centers"}


# ---------------------------------------------------------------- SEC EDGAR
def quarters(facts, tags):
    """{period end: (start, value)} of single quarters for the first tag with recent data.
    10-Q cash flows are year to date, so a quarter is the difference of two cumulative figures."""
    g = facts["facts"].get("us-gaap", {})
    best = None
    for t in tags:
        us = g.get(t, {}).get("units", {}).get("USD", [])
        if us and (best is None or max(u["end"] for u in us) > max(u["end"] for u in best)):
            best = us
    if not best:
        return {}
    span = {}
    for u in sorted(best, key=lambda u: u.get("filed", "")):
        span[(u["start"], u["end"])] = u["val"]  # later filings win
    dur = lambda s, e: (datetime.date.fromisoformat(e) - datetime.date.fromisoformat(s)).days
    q = {}
    for (s, e), v in span.items():
        if 80 <= dur(s, e) <= 100:
            q[e] = v
    by_start = {}
    for (s, e), v in span.items():
        by_start.setdefault(s, []).append((e, v))
    for s, lst in by_start.items():
        lst.sort()
        prev_e, prev_v = None, None
        for e, v in lst:
            if prev_e is None:
                if 80 <= dur(s, e) <= 100:
                    prev_e, prev_v = e, v
                continue
            if 80 <= dur(prev_e, e) <= 100 and e not in q:
                q[e] = v - prev_v
            prev_e, prev_v = e, v
    return q


def cal_q(end):
    """Calendar quarter a fiscal quarter mostly falls in, from its end date (Oracle's ends Aug/Nov/Feb/May)."""
    d = datetime.date.fromisoformat(end) - datetime.timedelta(days=45)
    return f"{d.year}Q{(d.month - 1) // 3 + 1}"


def edgar(cos, tags, since="2021Q1"):
    out = {}
    for tk, en, zh, cik in cos:
        f = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", 90))
        q = quarters(f, tags)
        ser = {}
        for e, v in q.items():
            cq = cal_q(e)
            if cq >= since:
                ser[cq] = round(v / 1e9, 3)
        out[tk] = {"en": en, "zh": zh, "q": dict(sorted(ser.items())), "last_end": max(q) if q else None}
    return out


# ---------------------------------------------------------------- East Money
def eastmoney():
    out = {}
    for code, en, zh in CN_OPTICAL:
        url = ("https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_LICO_FN_CPD"
               "&columns=SECURITY_CODE,REPORTDATE,TOTAL_OPERATE_INCOME,PARENT_NETPROFIT"
               f"&filter=(SECURITY_CODE%3D%22{code}%22)&pageSize=40&sortColumns=REPORTDATE&sortTypes=-1")
        rows = json.loads(get(url))["result"]["data"]
        cum = {r["REPORTDATE"][:10]: (r["TOTAL_OPERATE_INCOME"], r["PARENT_NETPROFIT"]) for r in rows}
        q = {}
        for d, (rev, np_) in cum.items():
            y, md = d[:4], d[5:]
            k = {"03-31": 1, "06-30": 2, "09-30": 3, "12-31": 4}.get(md)
            if not k or rev is None:
                continue
            prev = {2: "03-31", 3: "06-30", 4: "09-30"}.get(k)
            if prev:
                p = cum.get(f"{y}-{prev}")
                if not p or p[0] is None:
                    continue
                rev, np_ = rev - p[0], (np_ - p[1]) if np_ is not None and p[1] is not None else None
            if f"{y}Q{k}" >= "2021Q1":
                q[f"{y}Q{k}"] = [round(rev / 1e8, 2), None if np_ is None else round(np_ / 1e8, 2)]
        out[code] = {"en": en, "zh": zh, "q": dict(sorted(q.items()))}
    return out


# ---------------------------------------------------------------- FRED
def fred(series="APU000072610"):
    req = urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}", headers={"User-Agent": "curl/8.4"})
    t = urllib.request.urlopen(req, timeout=60).read().decode()
    rows = [l.split(",") for l in t.strip().splitlines()[1:]]
    return {"series": series, "m": [[d[:7], float(v)] for d, v in rows if v not in (".", "") and d >= "2015"]}


# ---------------------------------------------------------------- prices
def prices(old=None):
    """Weekly closes. A ticker Yahoo returns empty or patchy for (it happens to Shenzhen
    listings from US runners) keeps its last good closes, matched by date."""
    import yfinance as yf
    out = {}
    for grp, lst in BASKETS.items():
        tick = [t for t, *_ in lst]
        df = yf.download(tick, period="3y", interval="1wk", auto_adjust=True, progress=False)["Close"]
        df = df.dropna(how="all")
        out[grp] = {"dates": [d.strftime("%Y-%m-%d") for d in df.index],
                    "items": [{"t": t, "zh": zh, "en": en, "c": [None if v != v else round(float(v), 3) for v in df[t]] if t in df else []} for t, zh, en in lst]}
        prev = (old or {}).get(grp) or {}
        for it in out[grp]["items"]:
            if sum(v is not None for v in it["c"]) >= len(out[grp]["dates"]) / 2:
                continue
            po = next((x for x in prev.get("items", []) if x["t"] == it["t"]), None)
            if po:
                by = dict(zip(prev["dates"], po["c"]))
                it["c"] = [by.get(d) for d in out[grp]["dates"]]
                it["stale"] = True
                print(f"::warning::{it['t']}: no fresh prices, kept last good closes")
        out[grp]["items"] = [it for it in out[grp]["items"] if any(v is not None for v in it["c"])]
    return out


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    skip = set(os.environ.get("INDUSTRY_SKIP", "").split(","))
    D = {"updated": TODAY}
    jobs = [("epoch", epoch), ("capex", lambda: edgar(HYPERSCALERS, CAPEX_TAGS)), ("us_optical", lambda: edgar(US_OPTICAL, REV_TAGS)),
            ("cn_optical", eastmoney), ("elec_price", fred), ("prices", lambda: prices(old.get("prices")))]
    for k, fn in jobs:
        if k in skip:
            D[k] = old.get(k)
            continue
        try:
            D[k] = fn()
            print(f"ok {k}")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::industry {k} not refreshed: {e}")
            D[k] = dict(old.get(k) or {}, stale=True) if old.get(k) else None
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(D, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")


if __name__ == "__main__":
    main()
