#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hong Kong IPO data: what is open for subscription now, and how recent listings
actually did.

Source: AAStocks IPO pages (traditional Chinese). HKEX publishes the prospectus
documents but not the subscription multiple or the allocation rate, which are
the two numbers anyone deciding whether to subscribe actually wants.

Writes data/hkipo.json.

    python scripts/update_hkipo.py

The source is scraped HTML, so a layout change will break parsing rather than
produce wrong numbers: rows whose shape does not match are dropped and counted,
and if a whole table comes back empty the previous file is kept.
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "hkipo.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
UPCOMING = "https://www.aastocks.com/tc/stocks/market/ipo/upcomingipo.aspx"
LISTED = "https://www.aastocks.com/tc/stocks/market/ipo/listedipo.aspx"


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "zh-HK,zh;q=0.9",
        "Accept": "text/html,application/xhtml+xml"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
            print(f"  retry {url.rsplit('/', 1)[-1]}: {str(e)[:50]}", flush=True)
            time.sleep(2 * (attempt + 1))


def cells(row):
    out = []
    for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S):
        out.append(re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip())
    return out


def tables(doc, min_codes=2):
    """Candidate tables, those carrying at least a few HK stock codes."""
    return [t for t in re.findall(r"<table[^>]*>.*?</table>", doc, re.S)
            if len(re.findall(r"\b\d{5}\b", t)) >= min_codes]


def pick(doc, header_must_have, min_codes=2):
    for t in tables(doc, min_codes):
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)
        if len(rows) < 2:
            continue
        head = " ".join(cells(rows[0]))
        if all(k in head for k in header_must_have):
            return rows
    return None


CODE_RE = re.compile(r"^(.*?)\s*(\d{5})\.HK\s*(.*)$")


def split_name(cell):
    """'先通醫藥－Ｂ 09941.HK 跌穿上市價' -> name, code, tag."""
    m = CODE_RE.match(cell)
    if not m:
        return cell.strip(), None, ""
    return m.group(1).strip(), m.group(2), m.group(3).strip()


def clean(v):
    v = (v or "").strip()
    return None if v in ("", "N/A", "-", "--") else v


def num(v):
    v = clean(v)
    if v is None:
        return None
    try:
        return float(v.replace(",", "").replace("%", "").replace("+", ""))
    except ValueError:
        return None


def parse_upcoming(doc):
    rows = pick(doc, ["招股價", "入場費", "上市日期"])
    if not rows:
        return [], 0
    out, bad = [], 0
    for r in rows[1:]:
        c = [x for x in cells(r)]
        # the body rows carry a leading spacer cell the header does not have
        c = c[1:] if c and not c[0] else c
        if len(c) < 8:
            bad += 1
            continue
        name, code, tag = split_name(c[0])
        if not code:
            bad += 1
            continue
        out.append({"code": code, "name": name, "tag": tag,
                    "industry": clean(c[1]), "price": clean(c[2]),
                    "lot": num(c[3]), "entry_fee": num(c[4]),
                    "close_date": clean(c[5]), "grey_date": clean(c[6]),
                    "list_date": clean(c[7])})
    return out, bad


def parse_listed(doc):
    rows = pick(doc, ["上市日期", "超額", "中籤率"], min_codes=5)
    if not rows:
        return [], 0
    out, bad = [], 0
    for r in rows[1:]:
        c = [x for x in cells(r)]
        c = c[1:] if c and not c[0] else c
        if len(c) < 12:
            bad += 1
            continue
        name, code, tag = split_name(c[0])
        if not code:
            bad += 1
            continue
        out.append({"code": code, "name": name, "tag": tag,
                    "list_date": clean(c[1]), "lot": num(c[2]),
                    "mcap": clean(c[3]), "offer_price": clean(c[4]),
                    "list_price": num(c[5]), "oversub": num(c[6]),
                    "safe_lots": clean(c[7]), "hit_rate": num(c[8]),
                    "price": num(c[9]), "day1": num(c[10]), "cum": num(c[11])})
    return out, bad


def load_previous():
    try:
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def main():
    print("Fetching Hong Kong IPO pages ...", flush=True)
    up_doc = fetch(UPCOMING)
    li_doc = fetch(LISTED)
    upcoming, up_bad = parse_upcoming(up_doc)
    listed, li_bad = parse_listed(li_doc)
    print(f"  upcoming: {len(upcoming)} rows ({up_bad} skipped)")
    print(f"  listed:   {len(listed)} rows ({li_bad} skipped)")

    prev = load_previous()
    if not listed:
        # a layout change should not silently blank the page
        print("  [WARN] listed table did not parse; keeping the previous data",
              file=sys.stderr)
        listed = prev.get("listed") or []
    if not upcoming and prev.get("upcoming"):
        print("  [WARN] upcoming table did not parse; keeping the previous data",
              file=sys.stderr)
        upcoming = prev["upcoming"]

    # what the retrospective is for: does a hot book predict a first-day gain?
    scored = [r for r in listed if r.get("oversub") and r.get("day1") is not None]
    hot = [r for r in scored if r["oversub"] >= 100]
    cold = [r for r in scored if r["oversub"] < 100]

    def avg(rows):
        return round(sum(r["day1"] for r in rows) / len(rows), 2) if rows else None

    stats = {
        "listed_n": len(listed),
        "scored_n": len(scored),
        "win_rate": (round(sum(1 for r in scored if r["day1"] > 0) / len(scored) * 100, 1)
                     if scored else None),
        "avg_day1": avg(scored),
        "hot_n": len(hot), "hot_avg_day1": avg(hot),
        "cold_n": len(cold), "cold_avg_day1": avg(cold),
    }

    payload = {
        "asof": datetime.date.today().isoformat(),
        "fetched_utc": datetime.datetime.now(datetime.timezone.utc)
                               .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "upcoming": upcoming, "listed": listed, "stats": stats,
        "skipped": {"upcoming": up_bad, "listed": li_bad},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print()
    print(f"wrote {OUT}")
    print(f"  招股中/即将上市 {len(upcoming)} 只, 近期已上市 {len(listed)} 只")
    if stats["win_rate"] is not None:
        print(f"  首日上涨比例 {stats['win_rate']}%  平均首日 {stats['avg_day1']}%")
        print(f"    超购>=100倍: {stats['hot_n']} 只, 平均首日 {stats['hot_avg_day1']}%")
        print(f"    超购<100倍:  {stats['cold_n']} 只, 平均首日 {stats['cold_avg_day1']}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
