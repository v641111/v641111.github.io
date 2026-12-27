# -*- coding: utf-8 -*-
"""Data for /industry/biotech/ -> data/biotech.json, run by industry_loop.py.

    python scripts/update_biotech.py [part ...] [--full]

trials  every active company-run drug trial on ClinicalTrials.gov sorted by disease and kind of drug (biotech_sort.py), the largest
        pipelines, phase 3 trials about to finish; once a day at most
starts  company-run trials by start year, kind and "has a site in China"; only the last two years are read again (--full: since 2015)
fda     this year's new drugs from the FDA's own page; companies from openFDA. Earlier years are in content/biotech.json
stocks  quotes of the companies listed in content/biotech.json (groups of the stocks page, rows of the CRO / CDMO page)
cxo     latest reported revenue, growth and margin of the CRO / CDMO companies (Eastmoney for mainland and Hong Kong, SEC for US filers) and the
        median growth of the mainland ones quarter by quarter
A part that fails keeps its last figures. ClinicalTrials.gov and openFDA are US government data, free to use.
"""
import collections
import datetime as dt
import html
import json
import math
import os
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request
import warnings
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import biotech_sort

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "biotech.json")
C = json.load(open(os.path.join(ROOT, "content", "biotech.json"), encoding="utf-8"))
TODAY = dt.date.today()
API = "https://clinicaltrials.gov/api/v2/studies?"
BASE = "AREA[StudyType]INTERVENTIONAL AND AREA[LeadSponsorClass]INDUSTRY AND (AREA[InterventionType]DRUG OR AREA[InterventionType]BIOLOGICAL OR AREA[InterventionType]GENETIC) AND (AREA[Phase]PHASE1 OR AREA[Phase]PHASE2 OR AREA[Phase]PHASE3 OR AREA[Phase]EARLY_PHASE1)"
FIELDS = "NCTId,BriefTitle,Acronym,Condition,Keyword,InterventionType,InterventionName,InterventionDescription,InterventionOtherName,Phase,LeadSponsorName,LeadSponsorClass,StartDate,PrimaryCompletionDate,EnrollmentCount"
LIVE = "RECRUITING,NOT_YET_RECRUITING,ACTIVE_NOT_RECRUITING,ENROLLING_BY_INVITATION"


def get(u, ua="static-site-build/1.0 (python-urllib)"):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=90).read().decode("utf-8")
        except Exception:  # noqa: BLE001
            if i == 3:
                raise
            time.sleep(4 * (i + 1))


def studies(fields, extra="", **q):
    out, tok = [], None
    while True:
        p = {"filter.advanced": BASE + extra, "fields": fields, "pageSize": 1000, **{k.replace("_", "."): v for k, v in q.items()}}
        if tok:
            p["pageToken"] = tok
        d = json.loads(get(API + urllib.parse.urlencode(p)))
        out += d["studies"]
        tok = d.get("nextPageToken")
        if not tok:
            return out


def ids(L):
    return {s["protocolSection"]["identificationModule"]["nctId"] for s in L}


def kinds(L):
    with ProcessPoolExecutor(min(4, os.cpu_count() or 2)) as p:
        return list(p.map(biotech_sort.sort, L, chunksize=250))


def phase(s):
    f = s["protocolSection"].get("designModule", {}).get("phases", [])
    return 3 if "PHASE3" in f else 2 if "PHASE2" in f else 1


OWN = [(k, re.compile(p, re.I)) for k, p in C["owners"]]


KNOWN = {k for k, _ in OWN}


def owner(s):
    n = s["protocolSection"]["sponsorCollaboratorsModule"]["leadSponsor"]["name"]
    return next((k for k, r in OWN if r.search(n)), None) or re.sub(r",? (Inc|Ltd|LLC|Corp|Co|Limited|Corporation|S\.?A|AG|GmbH|plc|N\.?V|B\.?V|A/S|Pty|Holdings?|SE)\b\.?", "", re.sub(r"\s*\(.*?\)", "", n), flags=re.I).strip(" ,.")


def named(s, kind, who):
    """The tested drug as the sponsor calls it: the one of the trial's own kind."""
    for i in s["protocolSection"].get("armsInterventionsModule", {}).get("interventions", []):
        n = re.sub(r"\s*\(.*?\)|®|™|\bExperimental( drug| arm)?:?|\bActive\b:?", "", i.get("name", "")).strip()
        n = re.split(r"\s+(?:combined with|in combination|monotherapy|plus|and|with|higher dose|high dose|low dose|dose)\b|\s*[+/:;,]", n, flags=re.I)[0]
        n = re.sub(r"\s+(injection|suspension|tablets?|capsules?|for injection|cream|ointment|solution|oral|inhalation|mg|Q\d?W|group|arm|\d[\d.]* ?(mg|µg|mcg|%)).*$", "", n, flags=re.I).strip()
        if i.get("type") not in ("DRUG", "BIOLOGICAL", "GENETIC") or not 2 < len(n) < 34 or biotech_sort.IGN.search(n) or biotech_sort.BACK.search(n) or any(r.search(n) and who not in o.split("|") for r, o in biotech_sort.OWNED):
            continue
        k = biotech_sort.kind_of(n)
        if k == kind or (k is None and kind in ("small", "cell", "gene", "vac")):
            return n[0].upper() + n[1:]
    return None


def trials(old):
    if (old or {}).get("read") == TODAY.isoformat() and "--full" not in sys.argv:
        return old
    with ThreadPoolExecutor(2) as p:
        a, b = p.submit(studies, FIELDS, filter_overallStatus=LIVE), p.submit(studies, "NCTId", filter_overallStatus=LIVE, query_locn="China")
        L, cn = a.result(), ids(b.result())
    if len(L) < 8000:
        raise ValueError(f"only {len(L)} trials")
    K = kinds(L)
    cell, who, late = {}, {}, {}
    co = {}
    soon = []
    for s, (area, kind) in zip(L, K):
        p = s["protocolSection"]
        f, o, c = phase(s), owner(s), p["identificationModule"]["nctId"] in cn
        ks = (area + "." + kind, area + ".", "." + kind)   # one cell, the whole row, the whole column
        for k in ks:
            x = cell.setdefault(k, [0, 0, 0, 0])           # phase 1, 2, 3, with a site in China
            x[f - 1] += 1
            x[3] += c
            who.setdefault(k, collections.Counter())[o] += 1
        y = co.setdefault(o, dict(n=[0, 0, 0], k=collections.Counter(), a=collections.Counter()))
        y["n"][f - 1] += 1
        y["k"][kind] += 1
        y["a"][area] += 1
        end = p.get("statusModule", {}).get("primaryCompletionDateStruct", {}).get("date", "")
        size = p.get("designModule", {}).get("enrollmentInfo", {}).get("count") or 0
        if f == 3:
            n = named(s, kind, o)
            if n:
                for k in ks[:3 if o in KNOWN else 1]:
                    late.setdefault(k, []).append((size, n, o))
                if TODAY.isoformat()[:7] <= end[:7] <= (TODAY + dt.timedelta(days=200)).isoformat()[:7] and o in C["big"] and size >= 400 and kind != "vac":
                    soon.append([end[:10], o, n, area, kind, size, p["identificationModule"]["nctId"], p["identificationModule"].get("acronym") or ""])
    det = {}
    for k in cell:
        seen, top = set(), []
        for size, n, o in sorted(late.get(k, []), reverse=True):
            if n.lower() not in seen and len(top) < 6:
                seen.add(n.lower())
                top.append([n, o])
        det[k] = [who[k].most_common(5), top]
    big = sorted(co.items(), key=lambda t: -sum(t[1]["n"]))[:40]
    one, rows = set(), []
    for r in sorted(soon, key=lambda r: (r[0], -r[5])):
        if (r[1], r[2].lower()) not in one:
            one.add((r[1], r[2].lower()))
            rows.append(r)
    return dict(read=TODAY.isoformat(), n=len(L), cn=sum(1 for s in L if s["protocolSection"]["identificationModule"]["nctId"] in cn), firms=len(co), cell=cell, det=det,
                co=[[o, v["n"], v["k"].most_common(3), v["a"].most_common(3)] for o, v in big], soon=rows)


def starts(old):
    out = dict(old or {})
    full = "--full" in sys.argv or not out.get("years")
    if not full and out.get("read") == TODAY.isoformat():
        return out
    ys = out.setdefault("years", {})
    for y in range(2015 if full else TODAY.year - 1, TODAY.year + 1):
        end = min(dt.date(y, 12, 31), TODAY).isoformat()
        ex = f" AND AREA[StartDate]RANGE[{y}-01-01,{end}]"
        with ThreadPoolExecutor(2) as p:
            a, b = p.submit(studies, FIELDS, ex), p.submit(studies, "NCTId", ex, query_locn="China")
            L, cn = a.result(), ids(b.result())
        k, kc = collections.Counter(), collections.Counter()
        for s, (_, kind) in zip(L, kinds(L)):
            k[kind] += 1
            kc[kind] += s["protocolSection"]["identificationModule"]["nctId"] in cn
        ys[str(y)] = dict(n=len(L), cn=len(cn), k=dict(k), kc=dict(kc))
        print("  ", y, len(L), len(cn))
    out["read"] = TODAY.isoformat()
    return out


def fda(old):
    y = TODAY.year
    was = {r[0]: r for r in (old or {}).get("rows", [])} if (old or {}).get("year") == y else {}
    t = get(f"https://www.fda.gov/drugs/novel-drug-approvals-fda/novel-drug-approvals-{y}")
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(c) < 5 or not re.match(r"\d+/\d+/\d{4}", c[3]):
            continue
        m, d, yy = map(int, re.match(r"(\d+)/(\d+)/(\d{4})", c[3]).groups())
        rows.append([c[1], c[2], dt.date(yy, m, d).isoformat(), re.sub(r"\s*(Press Release|Drug Trials Snapshot|See .*)\s*$", "", c[4]), ""])
    if len(rows) < len(was):
        raise ValueError("FDA page changed")

    def firm(r):
        if was.get(r[0], [""] * 5)[4]:
            return was[r[0]][4]
        try:
            q = urllib.parse.quote(f'products.brand_name:"{r[0]}"')
            return json.loads(get(f"https://api.fda.gov/drug/drugsfda.json?search={q}&limit=1"))["results"][0]["sponsor_name"].title()
        except Exception:  # noqa: BLE001
            return ""
    with ThreadPoolExecutor(3) as p:
        for r, f in zip(rows, p.map(firm, rows)):
            r[4] = f
    rows.sort(key=lambda r: r[2], reverse=True)
    return dict(year=y, rows=rows, day=TODAY.isoformat())


def num(v):
    try:
        v = float(v)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def stocks(old):
    import yfinance as yf
    G = [s[0] for g in C["stocks"] for s in g["rows"]]
    T = list(dict.fromkeys(G + [r[0] for r in C["cxo"]["rows"]]))
    FX = {"INR": "INR=X", "EUR": "EURUSD=X", "GBP": "GBPUSD=X", "JPY": "JPY=X", "CNY": "CNY=X", "HKD": "HKD=X", "DKK": "DKK=X", "CHF": "CHF=X", "KRW": "KRW=X"}
    px = yf.download([*T, "^GSPC", "XBI", *FX.values()], start=(TODAY - dt.timedelta(days=1105)).isoformat(), auto_adjust=True, progress=False, threads=4)["Close"]
    q = {k: float(px[v].dropna().iloc[-1]) for k, v in FX.items()}
    fx = {"USD": 1} | {k: v if FX[k].endswith("USD=X") else 1 / v for k, v in q.items()}

    def info(t):
        try:
            i = yf.Ticker(t).info
            return t, {k: num(i.get(k)) for k in ("marketCap", "trailingPE", "forwardPE", "dividendYield")} | {"currency": i.get("currency")}
        except Exception as e:  # noqa: BLE001
            print("  info", t, repr(e)[:80])
            return t, {}
    with ThreadPoolExecutor(6) as p:
        I = dict(p.map(info, T))
    was = (old or {}).get("rows", {})
    rows, week = {}, {}
    wk = px.resample("W-FRI").last()
    x = [min(d.date(), TODAY).isoformat() for d in wk.index]
    for t in [*T, "^GSPC", "XBI"]:
        s = px[t].dropna()
        if len(s) < 30:
            if t in was:
                rows[t] = was[t]
            continue
        if t in G or t[0] == "^" or t == "XBI":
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


CIK = {"IQV": 1478242, "CRL": 1100682, "MEDP": 1668397, "FTRE": 1965040, "ICLR": 1060955, "TMO": 97745, "DHR": 313616, "RGEN": 730272}


def cxo(old):
    T = [r[0] for r in C["cxo"]["rows"]]
    co = dict((old or {}).get("co", {}))
    em = lambda **k: (json.loads(get("https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(k), "Mozilla/5.0")).get("result") or {})  # noqa: E731
    A = {t[:6]: t for t in T if t[-3:] in (".SS", ".SZ")}
    rows, n = [], 1
    while True:
        r = em(reportName="RPT_LICO_FN_CPD", columns="SECURITY_CODE,REPORTDATE,TOTAL_OPERATE_INCOME,YSTZ,PARENT_NETPROFIT,XSMLL", filter="(SECURITY_CODE in (" + ",".join(f'"{c}"' for c in A) + "))(REPORTDATE>='2021-01-01')",
               pageSize=500, pageNumber=n, sortColumns="REPORTDATE,SECURITY_CODE", sortTypes="-1,1")
        rows += r["data"]
        if n >= r["pages"]:
            break
        n += 1
    by = collections.defaultdict(dict)
    for x in rows:
        if x["TOTAL_OPERATE_INCOME"]:
            by[x["SECURITY_CODE"]][x["REPORTDATE"][:10]] = x
    rnd = lambda v, d=1: None if v is None else round(v, d)  # noqa: E731
    for c, d in by.items():
        e = max(d)
        x = d[e]
        co[A[c]] = dict(e=e, rev=round(x["TOTAL_OPERATE_INCOME"] / 1e6, 1), cur="CNY", yoy=rnd(x["YSTZ"]), gm=rnd(x["XSMLL"]), np=round((x["PARENT_NETPROFIT"] or 0) / 1e6, 1))

    def single(d, y, m):
        """Revenue of one quarter out of the figures reported since January."""
        was = {"06-30": "03-31", "09-30": "06-30", "12-31": "09-30"}.get(m)
        a, b = d.get(f"{y}-{m}"), d.get(f"{y}-{was}") if was else None
        return None if not a or was and not b else a["TOTAL_OPERATE_INCOME"] - (b["TOTAL_OPERATE_INCOME"] if b else 0)
    Q = collections.defaultdict(list)
    for d in by.values():
        for e in d:
            a, b = single(d, int(e[:4]), e[5:]), single(d, int(e[:4]) - 1, e[5:])
            if a and b and b > 0:
                Q[e].append((a / b - 1) * 100)
    # a quarter counts once most companies have reported it
    q = [[e, round(statistics.median(v), 1), sum(z > 0 for z in v), len(v)] for e, v in sorted(Q.items()) if len(v) >= len(A) * .75]
    for t in T:
        try:
            if t.endswith(".HK"):
                x = em(reportName="RPT_HKF10_FN_MAININDICATOR", columns="ALL", filter=f'(SECUCODE="0{t}")', pageSize=1, sortColumns="REPORT_DATE", sortTypes=-1)["data"][0]
                co[t] = dict(e=x["REPORT_DATE"][:10], rev=round(x["OPERATE_INCOME"] / 1e6, 1), cur="CNY", yoy=rnd(x["OPERATE_INCOME_YOY"]), gm=rnd(x["GROSS_PROFIT_RATIO"]), np=round((x["HOLDER_PROFIT"] or 0) / 1e6, 1))
            elif t in CIK:
                tag = "Including" if t == "RGEN" else "Excluding"
                v = json.loads(get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{CIK[t]:010d}/us-gaap/RevenueFromContractWithCustomer{tag}AssessedTax.json"))["units"]["USD"]
                P = {}
                for x in v:
                    a, b = dt.date.fromisoformat(x["start"]), dt.date.fromisoformat(x["end"])
                    if a.month == 1 and a.day < 9 or a.month == 12 and a.day > 24:                     # since the start of the year
                        P[b] = x["val"] / 1e6
                e = max(P)
                b = next(z for z in P if abs((e - z).days - 365) < 10)
                co[t] = dict(e=e.isoformat(), rev=round(P[e], 1), cur="USD", yoy=round((P[e] / P[b] - 1) * 100, 1), gm=None, np=None)
        except Exception as e:  # noqa: BLE001
            print("  cxo", t, repr(e)[:90])
    return dict(co={t: co[t] for t in T if t in co}, q=q)


def main():
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for f in (trials, starts, fda, stocks, cxo):
        k = f.__name__
        if (P := [a for a in sys.argv[1:] if a[0] != "-"]) and k not in P:
            continue
        try:
            D[k] = f(D.get(k))
            print("ok", k)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::biotech {k} not refreshed: {e!r}"[:300])
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(D, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")


if __name__ == "__main__":
    main()
