# -*- coding: utf-8 -*-
"""Lock-up expiries of US IPOs: data/us_unlock.json, read by gen_us_unlock.py.

No official table exists, so it is put together from
  Eastmoney data centre   listing date, offer price and shares offered of every US listing
  SEC full-text search    which final prospectuses (424B4, 424B1) contain "180 days after the date of this prospectus" and
                          the like: the length of the lock-up, and whether early release is mentioned. Only the search
                          index is asked; the documents themselves want a contact address in the request.
  Yahoo Finance           price and market value, so shares outstanding
Shares unlocking = shares outstanding - shares offered, the most that can come free. Blank-cheque companies (SIC 6770),
funds and companies whose old shares already traded elsewhere are left out. Companies that release in steps are in
content/us_unlock.json, SpaceX's in content/spacex.json.

    python scripts/us_unlock.py          last two weeks of filings, then prices
    python scripts/us_unlock.py --full   the last 19 months of filings (a minute)
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILINGS, OUT = (os.path.join(ROOT, "data", f) for f in ("us_ipo_filings.json", "us_unlock.json"))
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
SPAN = {180: ["180 days after the date of this prospectus", "180 days from the date of this prospectus", "180 days following the date of this prospectus", "180-day lock-up", "180-day restricted period", "period of 180 days",
              "within 180 days", "180th day after the date of this prospectus", "180 days after the closing", "180 days from the closing", "180 calendar days"],
        181: ["six months after the date of this prospectus", "period of six months", "six months from the date of this prospectus", "six-month lock-up", "six (6) months", "6 months from the", "six months after the closing"],
        90: ["period of 90 days", "90-day lock-up", "90-day restricted period", "period of three months", "three (3) months", "90 days from the closing"]}
EARLY = ["second trading day after", "early release", "first release", "blackout period"]
IPO = "initial public offering"
NOT = re.compile(r"\b(Units?|Cons of|Wts?|Warrants?|Rights?|Rts?|WI|Acquisitions?|Acqstn|Merger|SPAC|Fund)\b", re.I)
DULL = {"inc", "corp", "ltd", "plc", "holdings", "holding", "group", "co", "limited", "company", "the", "nv", "a", "class", "adr", "sa", "ag", "technologies", "therapeutics", "pharmaceuticals", "international", "and", "of"}
HOLI = {"2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
        "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
        "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04", "2028-09-04", "2028-11-23", "2028-12-25"}
day = dt.date.fromisoformat


def get(url, tries=4):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.loads(r.read())
        except Exception:  # noqa: BLE001
            if k == tries - 1:
                raise
            time.sleep(1.5 * (k + 1))


def load(f, d=None):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError:
        return d


def search(a):
    """Every final prospectus filed between two days that contains a phrase."""
    phrase, s, e = a
    out = []
    while True:
        h = get("https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode({"q": f'"{phrase}"', "forms": "424B4,424B1", "startdt": s, "enddt": e, "from": len(out)}))["hits"]
        out += h["hits"]
        if not h["hits"] or len(out) >= h["total"]["value"]:
            return phrase, out


def filings(full):
    """{accession: who, when, lock-up length}, kept in the repository and added to."""
    F, today = load(FILINGS, {}), dt.date.today()
    full = full or not F
    a = today - dt.timedelta(580 if full else 14)
    win = []
    while a <= today:
        b = min(a + dt.timedelta(80), today)
        win.append((a.isoformat(), b.isoformat()))
        a = b + dt.timedelta(1)
    jobs = [(p, s, e) for p in [IPO, *EARLY, *sum(SPAN.values(), [])] for s, e in win]
    hit = {}
    with ThreadPoolExecutor(5) as ex:                  # SEC allows ten requests a second
        for p, hs in ex.map(search, jobs):             # one failure stops here: half the phrases would give wrong lengths
            for h in hs:
                s = h["_source"]
                hit.setdefault(s["adsh"], (s, set()))[1].add(p)
    for k, (s, ps) in hit.items():
        if IPO in ps and "6770" not in s["sics"]:
            F[k] = dict(cik=s["ciks"][0], name=s["display_names"][0], d=s["file_date"], days=next((n for n, v in SPAN.items() if ps & set(v)), None), early=int(bool(ps & set(EARLY))))
    old = (today - dt.timedelta(580)).isoformat()
    F = {k: v for k, v in sorted(F.items(), key=lambda x: (x[1]["d"], x[0])) if v["d"] >= old}
    with open(FILINGS, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}" for k, v in F.items()) + "\n}\n")
    return F


def listings():
    """New US listings with an offer price, from Eastmoney; units, warrants and blank-cheque shares left out."""
    out, page, since = {}, 1, (dt.date.today() - dt.timedelta(575)).isoformat()
    while True:
        r = get("https://datacenter.eastmoney.com/securities/api/data/v1/get?" + urllib.parse.urlencode(dict(
            reportName="RPT_USF10_INFO_SECURITYINFO", columns="SECURITY_CODE,SECURITY_NAME_ABBR,LISTING_DATE,ISSUE_PRICE,ISSUE_NUM,TRADE_MARKET", pageNumber=page, pageSize=500,
            source="SECURITIES", client="PC", filter=f"(LISTING_DATE>='{since}')", sortColumns="LISTING_DATE,SECURITY_CODE", sortTypes="-1,1")))["result"]
        for x in r["data"]:
            if x["TRADE_MARKET"] in ("NYSE", "NASDAQ", "AMEX", "TXSE") and x["ISSUE_NUM"] and x["ISSUE_PRICE"] and "_" not in x["SECURITY_CODE"] and not NOT.search(x["SECURITY_NAME_ABBR"]):
                out.setdefault(x["SECURITY_CODE"], dict(t=x["SECURITY_CODE"], zh=re.sub(r"(-[A-Z](-\d)?| ADR)$", "", x["SECURITY_NAME_ABBR"]).strip(), d=x["LISTING_DATE"][:10], px=x["ISSUE_PRICE"], n=x["ISSUE_NUM"] / 1e6))
        if page >= r["pages"]:
            return out
        page += 1


def lead(s):
    """First two words of a company's name that say something; enough to tell two listings of one week apart."""
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\(.*", "", s).replace("'", "").replace("’", "").lower()).split() if w not in DULL][:2] or s


def tidy(s):
    s = re.sub(r"\s*\(.*", "", s).strip().rstrip(",")
    s = re.sub(r",? (Inc|Corp|Ltd|Co|PBC|LLC|N\.V|S\.A|AG|PLC|Limited|Corporation)\.?$", "", s, flags=re.I)
    return s.title() if s.isupper() and len(s) > 5 else s


def sell_day(d):
    while d.weekday() > 4 or d.isoformat() in HOLI:
        d += dt.timedelta(1)
    return d


def quotes(T):
    import yfinance as yf

    def one(t):
        for _ in range(2):
            try:
                i = yf.Ticker(t).get_info()
                p = i.get("currentPrice") or i.get("regularMarketPrice")
                return t, (p, i.get("marketCap") / p / 1e6) if p and i.get("marketCap") and i.get("currency") == "USD" else None
            except Exception:  # noqa: BLE001
                time.sleep(1)
        return t, None
    with ThreadPoolExecutor(8) as ex:
        Q = {t: q for t, q in ex.map(one, T) if q}
    H = yf.download(T, period="18mo", auto_adjust=False, progress=False, threads=8, actions=True)
    C = {t: {d.date().isoformat(): float(v) for d, v in H["Close"][t].dropna().items()} for t in T if t in H["Close"]}
    S = {t: [(d.date().isoformat(), float(v)) for d, v in H["Stock Splits"][t].items() if v and v == v] for t in T if t in H["Stock Splits"]}
    return Q, C, S


def main():
    man = load(os.path.join(ROOT, "content", "us_unlock.json"))
    spx = load(os.path.join(ROOT, "content", "spacex.json"))["unlock"]
    plans = dict(man["plans"], SPCX=[u for u in spx if u.get("k") != "ipo"])
    F = list(filings("--full" in sys.argv).values())
    L = listings()
    for x in man["add"]:
        L[x["t"]] = dict(x, zh=x["zh"])
    today = dt.date.today()
    rows, lost = [], []
    for t, x in L.items():
        if t in man["skip"]:
            continue
        d0 = day(x["d"])
        near = [f for f in F if abs((day(f["d"]) - d0).days) <= 5]
        m = [f for f in near if re.search(r"[(, ]%s[,)]" % re.escape(t), f["name"])] or [f for f in near if x["px"] != 10 and lead(f["name"]) == lead(x["zh"])]
        f = m[0] if m else None
        days = x.get("days") or (f or {}).get("days")
        if not days:
            if x["px"] != 10:                          # $10 and no prospectus of its own: a blank-cheque company
                lost.append(t)
            continue
        if days == 181:                                # six months by the calendar
            y, mo = d0.year + (d0.month + 5) // 12, (d0.month + 5) % 12 + 1
            e = min(dt.date(y, mo, 1) + dt.timedelta(d0.day - 1), dt.date(y + mo // 12, mo % 12 + 1, 1) - dt.timedelta(1))
        else:
            e = d0 + dt.timedelta(days)                # the prospectus is dated the day before the first trade
        e = sell_day(e)
        rows.append(dict(t=t, zh=man["names"].get(t) or (x["zh"] if re.search("[一-鿿]", x["zh"]) else x.get("name") or tidy(f["name"])), en=man["en"].get(t) or x.get("name") or tidy(f["name"]), ipo=x["d"], px0=x["px"], n0=round(x["n"], 3), days=180 if days == 181 else days, e=e.isoformat(), early=(f or {}).get("early", 0)))
    Q, C, S = quotes(sorted({r["t"] for r in rows}))
    was = {(r["t"], r["d"]): r for r in (load(OUT, {}) or {}).get("rows", [])}
    out, bare, merged = [], [], []
    for r in rows:
        t, q, c = r["t"], Q.get(r["t"]), C.get(r["t"]) or {}
        if not q or not c:
            bare.append(t)
            continue
        k = 1.0
        for d, v in S.get(t, []):
            if d > r["ipo"]:
                k *= v
        if k < 1:                                      # shares were merged since: today's count says nothing about that day
            merged.append(t)
            continue
        n0, px0 = r["n0"] * k, r["px0"] / k
        ds = sorted(c)
        steps = plans.get(t) or [dict(d=r["e"], n=q[1] - n0)]
        for s in steps:
            d, est = s["d"], len(s["d"]) == 7
            past = d <= today.isoformat() if not est else d < today.isoformat()[:7]
            n = s["n"]
            o = was.get((t, d))
            if past and not plans.get(t) and o and o.get("past") and k == o.get("k", 1):
                n = o["n"]                             # what was outstanding at the time; later share sales do not count
            if n <= 0:
                continue
            at = next((x for x in ds if x >= d), None) if past else None
            p = c[at] if at else q[0]
            row = dict(t=t, zh=r["zh"], en=r["en"], d=d, n=round(n, 2), v=round(n * p / 1e3, 4), pc=round(n / q[1] * 100, 1), x=round(n / n0, 1), ipo=r["ipo"], px0=round(px0, 2), px=round(q[0], 2), days=r["days"])
            if past:
                row["past"] = 1
                i = ds.index(at) if at else None
                if i and i + 20 < len(ds):
                    row["aft"] = round((c[ds[i + 20]] / c[ds[i - 1]] - 1) * 100, 1)   # from the close before to 20 sessions after
            if k != 1:
                row["k"] = k
            if s.get("zh"):
                row.update(szh=s["zh"], sen=s["en"])
            elif r["early"]:
                row["early"] = 1
            out.append(row)
    if len(out) < 100:
        raise SystemExit(f"only {len(out)} rows; keeping the old file")
    lo = dt.date(today.year - 1, today.month, 1).isoformat()
    out = sorted((r for r in out if r["d"] >= lo[:len(r["d"])]), key=lambda r: (r["d"], -r["v"], r["t"]))
    last = max(max(c) for c in C.values() if c)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(day=today.isoformat(), px=last, lost=sorted(lost), bare=sorted(bare), merged=sorted(merged)), ensure_ascii=False)[:-1] + ',"rows":[\n' + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in out) + "\n]}\n")
    print(f"{len(out)} expiries of {len({r['t'] for r in out})} companies, prices of {last}; no lock-up length: {lost}; no quote: {bare}; merged shares: {merged}")


if __name__ == "__main__":
    main()
