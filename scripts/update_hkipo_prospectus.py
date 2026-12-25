#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Three facts per Hong Kong IPO, read straight from the prospectus text:

  scheme        allocation mechanism under HKEX Guide chapter 4.14 (A or B)
  pool_b        shares and amount payable of the smallest pool-B application
  ladder        every number of shares one may apply for, smallest first
  chapter       18A (biotech) / 18C (specialist technology) listing, if any
  total_shares  shares in issue right after the offer, which with the offer
                price range gives the market-cap range

No model involved: each is a fixed phrase in a regulated document. The
summary's offering-statistics note always says the market cap "is based on
N shares", and the structure-of-the-offering section names the mechanism
("根據新上市申請人指南第4.14章第2段所載機制B" / "Mechanism B set out under
paragraph 2 of Chapter 4.14"). If a phrase is not found the field stays null.

A prospectus is final when published, so each code is read once and cached
in data/hkipo_prospectus.json. Prospectus URLs come from the margin file
(scripts/update_hkipo_margin.py), which lists every IPO in its offer period.

Needs PyMuPDF (`pip install pymupdf`).

    python scripts/update_hkipo_prospectus.py            # new codes only
    python scripts/update_hkipo_prospectus.py --code 09875
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "hkipo_prospectus.json")
MARGIN = os.path.join(ROOT, "data", "hkipo_margin.json")
UA = "static-site-build/1.0 (python-urllib)"
MAX_PER_RUN = 6

MECH_RE = re.compile(r"機制\s*([AB])|Mechanism\s+([AB])")
CH18C_RE = re.compile(r"第\s*18C\s*章|Chapter\s+18C")
CH18A_RE = re.compile(r"第\s*18A\s*章|Chapter\s+18A")
# the sentence in the offering-statistics note that says what the market cap
# is computed on; some issuers split it ("X unlisted shares converted plus Y
# new H shares"), so every share count in that one sentence is collected
SHARES_RE = [
    re.compile(r"市值(?:的計算)?(?:乃|是)?(?:根據|基於|按)([^。]{0,200})"),
    re.compile(r"market capitali[sz]ation is (?:calculated )?(?:based )?on ([^.]{0,240})", re.I),
]
COUNT_RE = re.compile(r"([\d,]{7,})\s*(?:股|Shares|H Shares)")
CH18C_MOD = re.compile(r"經(?:上市規則)?第\s*18C\.09\s*條修[訂改]|modified by Rule 18C\.09", re.I)


NUM_RE = re.compile(r"(?<![\d,.])\d{1,3}(?:,\d{3})*(?:\.\d\d)?(?![\d,.])")
FEES = 1.010085  # brokerage 1%, SFC 0.0027%, AFRC 0.00015%, exchange 0.00565%


def sizes(pages):
    """(pool_b, ladder): [shares, amount payable] of the smallest application that
    falls in pool B, and all permitted numbers of shares.

    The table of permitted applications lists shares against the amount payable
    (fees included). Pool B starts above HK$5m *before* fees, so that is what is
    tested. Some PDFs give the table row by row and some column by column, so
    order is ignored: every amount is some listed share count times one unit
    price, and the unit price that explains the most amounts is the real one."""
    for t in pages:
        tok = [x.replace(",", "") for x in NUM_RE.findall(t)]
        shares, pay = {int(x) for x in tok if "." not in x}, sorted({float(x) for x in tok if "." in x})
        if len(pay) < 20:
            continue
        best = []
        for unit in {a / n for a in pay[:4] for n in shares if n >= 50}:
            rows = [(round(a / unit), a) for a in pay
                    if round(a / unit) in shares and abs(a / unit - round(a / unit)) < 1e-4 * a / unit]
            best = max(best, rows, key=len)
        big = [r for r in best if r[1] / FEES > 5e6]
        if len(best) >= 20 and big:
            return list(big[0]), sorted({n for n, _ in best})
    return None, None


def fetch_pdf(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)


def read(url):
    import fitz  # PyMuPDF
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "p.pdf")
        fetch_pdf(url, path)
        doc = fitz.open(path)
        texts = [p.get_text() for p in doc]
        txt = "".join(texts)
        pages = doc.page_count
        doc.close()
    txt = re.sub(r"[ \t]+", " ", txt)
    flat = txt.replace("\n", "")

    votes = {"A": 0, "B": 0}
    for m in MECH_RE.finditer(flat):
        votes[m.group(1) or m.group(2)] += 1
    scheme = None
    if votes["A"] or votes["B"]:
        scheme = "A" if votes["A"] > votes["B"] else "B"

    n18c, n18a = len(CH18C_RE.findall(flat)), len(CH18A_RE.findall(flat))
    chapter = None
    if CH18C_MOD.search(flat) or (n18c >= 5 and re.search(r"特專科技|Specialist Technology", flat)):
        chapter = "18C"
    elif n18a >= 5 and re.search(r"生物科技公司|Biotech Company", flat):
        chapter = "18A"

    total = None
    for rx in SHARES_RE:
        for m in rx.finditer(flat):
            nums = [int(x.replace(",", "")) for x in COUNT_RE.findall(m.group(1))]
            if not nums:
                continue
            # "X shares, comprising A and B": the total is stated, keep it
            seg = m.group(1)
            big = max(nums)
            if re.search(r"compris|consist|包括|其中|包含", seg) and nums[0] == big:
                total = big                      # total first, then its parts
            elif len(nums) > 1 and sum(nums) - big == big:
                total = big
            else:
                total = sum(nums)                # "X converted + Y new shares"
            break
        if total:
            break
    if chapter == "18C":
        # 18C books use their own clawback table (PN18 4.2 as modified by
        # 18C.09), not mechanism A or B
        scheme = None
    pool_b, ladder = sizes(texts)
    return {"scheme": scheme, "chapter": chapter, "total_shares": total,
            "pool_b": pool_b, "ladder": ladder,
            "votes": votes, "n18c": n18c, "n18a": n18a, "pages": pages}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code")
    a = ap.parse_args()
    try:
        cache = json.load(open(OUT, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        cache = {}
    try:
        rows = json.load(open(MARGIN, encoding="utf-8")).get("rows", {})
    except Exception:  # noqa: BLE001
        rows = {}
    todo = [c for c, r in rows.items()
            if r.get("prospectus") and (c == a.code or (not a.code and "ladder" not in cache.get(c, {})))]
    if not todo:
        print("  prospectus: nothing new")
        return 0
    try:
        import fitz  # noqa: F401
    except ImportError:
        print("  [WARN] PyMuPDF missing; skipping prospectus reads", file=sys.stderr)
        return 0
    for c in todo[:MAX_PER_RUN]:
        url = rows[c]["prospectus"]
        try:
            f = read(url)
        except Exception as e:  # noqa: BLE001
            print(f"  {c}: {str(e)[:80]}", flush=True)
            continue
        f["url"] = url
        f["read_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        cache[c] = f
        print(f"  {c} {rows[c].get('name')}: {f}", flush=True)
    with open(OUT, "w", encoding="utf-8") as fo:
        json.dump(cache, fo, ensure_ascii=False, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
