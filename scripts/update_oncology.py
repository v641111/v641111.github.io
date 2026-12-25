"""Trial status and share prices for /industry/cancer-vaccine/ and /industry/pancreatic/.

    python scripts/update_oncology.py

Reads the trial list (NCT numbers under cancers[].programs[].trials) and tickers
from content/oncology.json and
writes data/oncology.json: each trial's status, phase, enrolment, primary
completion date and last registry update from the ClinicalTrials.gov API (v2,
public, no key), and daily quotes from Yahoo Finance. Run by industry_loop.py.
A failed source keeps its previous values, so a bad day never blanks a page.
"""
import datetime
import json
import os
import sys
import urllib.parse
import urllib.request
import warnings

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import update_memory_stocks as ms  # noqa: E402  (quote(), num(), r())

CONTENT = os.path.join(ROOT, "content", "oncology.json")
OUT = os.path.join(ROOT, "data", "oncology.json")
API = "https://clinicaltrials.gov/api/v2/studies?"
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}


def trials(ids):
    out = {}
    for i in range(0, len(ids), 40):
        q = urllib.parse.urlencode({"filter.ids": ",".join(ids[i:i + 40]), "pageSize": 100,
                                    "fields": "NCTId,BriefTitle,Acronym,OverallStatus,WhyStopped,Phase,EnrollmentCount,EnrollmentType,"
                                              "PrimaryCompletionDate,PrimaryCompletionDateType,StartDate,LastUpdatePostDate,LeadSponsorName"})
        j = json.loads(urllib.request.urlopen(urllib.request.Request(API + q, headers=UA), timeout=60).read())
        for s in j.get("studies", []):
            p = s["protocolSection"]
            idm, st, d = p["identificationModule"], p["statusModule"], p.get("designModule", {})
            pc = st.get("primaryCompletionDateStruct", {})
            out[idm["nctId"]] = dict(
                title=idm.get("briefTitle"), acronym=idm.get("acronym"), status=st.get("overallStatus"), why=st.get("whyStopped"),
                phases=d.get("phases") or [], n=(d.get("enrollmentInfo") or {}).get("count"), n_type=(d.get("enrollmentInfo") or {}).get("type"),
                pcd=pc.get("date"), pcd_type=pc.get("type"), start=(st.get("startDateStruct") or {}).get("date"),
                updated=(st.get("lastUpdatePostDateStruct") or {}).get("date"),
                sponsor=((p.get("sponsorCollaboratorsModule") or {}).get("leadSponsor") or {}).get("name"))
    return out


def stocks(tickers, old):
    import yfinance as yf
    px = yf.download(tickers, period="2y", auto_adjust=True, progress=False, threads=True)["Close"]
    out = {}
    for t in tickers:
        try:
            q = ms.quote(px[t], None)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::oncology: no prices for {t} ({e})")
            if t in old:
                out[t] = old[t]
            continue
        tk = yf.Ticker(t)
        info, nd = {}, None
        try:
            info = tk.info or {}
        except Exception:  # noqa: BLE001
            pass
        try:
            cal = tk.calendar or {}
            e = cal.get("Earnings Date") if isinstance(cal, dict) else None
            nd = e[0].isoformat() if isinstance(e, (list, tuple)) and e else None
        except Exception:  # noqa: BLE001
            pass
        pe = ms.num(info.get("trailingPE"))
        mcap = ms.num(info.get("marketCap"))
        out[t] = dict(q, pe=ms.r(pe, 3) if pe and 0 < pe < 1000 else None, mcap_usd=ms.r(mcap, 4) if mcap else None, next=nd)
        if t in old and old[t].get("asof", "") > out[t]["asof"]:
            out[t] = old[t]  # Yahoo sometimes drops the latest bar; never go backwards
    return out


def main():
    C = json.load(open(CONTENT, encoding="utf-8"))
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    ids = sorted({t[0] for c in C["cancers"] for pr in c["programs"] for t in pr.get("trials", [])})
    tick = sorted({s[0] for s in C["stocks"]})
    out = dict(old)
    out["_doc"] = "Written by scripts/update_oncology.py: ClinicalTrials.gov status and Yahoo Finance quotes."
    try:
        T = trials(ids)
        missing = [i for i in ids if i not in T]
        if missing:
            print(f"::warning::oncology: registry returned nothing for {missing}")
        out["trials"] = {**(old.get("trials") or {}), **T}
        out["trials_fetched"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::oncology: ClinicalTrials.gov fetch failed ({e}); keeping last data")
    try:
        out["stocks"] = stocks(tick, old.get("stocks") or {})
        out["stocks_fetched"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::oncology: price download failed ({e}); keeping last data")
    if not out.get("trials"):
        print("::warning::oncology: no trial data at all; not writing")
        return
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print(f"oncology: {len(out['trials'])} trials, {len(out.get('stocks') or {})} stocks")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
