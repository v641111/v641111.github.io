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

from t2s import t2s

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "hkipo.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
UPCOMING = "https://www.aastocks.com/tc/stocks/market/ipo/upcomingipo.aspx"
LISTED = "https://www.aastocks.com/tc/stocks/market/ipo/listedipo.aspx"
SPONSOR = "https://www.aastocks.com/tc/stocks/market/ipo/sponsor.aspx"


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
        plo, phi = lo_hi(c[2])
        lot = num(c[3])
        out.append({"code": code, "name": name, "sc": t2s(name), "tag": tag,
                    "industry": clean(c[1]), "price": clean(c[2]),
                    "price_lo": plo, "price_hi": phi,
                    "lot": lot, "entry_fee": num(c[4]),
                    # one lot costs this much at each end of the range, which is
                    # what you actually tie up per application
                    "lot_cost_lo": round(plo * lot, 2) if (plo and lot) else None,
                    "lot_cost_hi": round(phi * lot, 2) if (phi and lot) else None,
                    "close_date": clean(c[5]), "grey_date": clean(c[6]),
                    "list_date": clean(c[7])})
    return out, bad


INFO = "https://www.aastocks.com/tc/stocks/market/ipo/upcomingipo/ipo-info?symbol={code}"


def text_lines(doc):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", doc, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", t))
    return [x.strip() for x in t.split("\n") if x.strip()]


def parse_info(doc):
    """The per-IPO 招股資料 tab: market cap range and the public tranche.

    Each label is followed by its value a line or two later (a footnote
    marker '2' sits in between on some), so take the first line after the
    label that looks like a number.
    """
    lines = text_lines(doc)
    try:
        start = lines.index("招股資料", lines.index("同業比較") - 10)
    except ValueError:
        start = 0
    out = {}

    def after(label, pat):
        for i in range(start, len(lines)):
            if lines[i] == label:
                for v in lines[i + 1:i + 4]:
                    m = re.match(pat, v)
                    if m:
                        return m
                return None
        return None

    m = after("市值", r"^([\d,]+)\s*-\s*([\d,]+)$|^([\d,]+)$")
    if m:
        lo = m.group(1) or m.group(3)
        hi = m.group(2) or m.group(3)
        out["mcap_hkd_lo"] = float(lo.replace(",", ""))
        out["mcap_hkd_hi"] = float(hi.replace(",", ""))
    m = after("香港/公開發售股數", r"^([\d,]+)\s*\(([\d.]+)%\)")
    if m:
        out["public_shares"] = int(m.group(1).replace(",", ""))
        out["public_pct"] = float(m.group(2))
    m = after("全球發售股數", r"^([\d,]{3,})$")
    if m:
        out["offer_shares"] = int(m.group(1).replace(",", ""))
    return out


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
        mlo, mhi = lo_hi(c[3])
        olo, ohi = lo_hi(c[4])
        lot = num(c[2])
        out.append({"code": code, "name": name, "tag": tag,
                    "list_date": clean(c[1]), "lot": lot,
                    "mcap": clean(c[3]), "mcap_lo": mlo, "mcap_hi": mhi,
                    "offer_price": clean(c[4]),
                    "offer_lo": olo, "offer_hi": ohi,
                    "lot_cost": round(ohi * lot, 2) if (ohi and lot) else None,
                    "list_price": num(c[5]), "oversub": num(c[6]),
                    "safe_lots": clean(c[7]), "hit_rate": num(c[8]),
                    "price": num(c[9]), "day1": num(c[10]), "cum": num(c[11])})
    return out, bad


def parse_sponsors(doc):
    """Sponsor league table: how every underwriter's past deals actually did.

    Per-IPO underwriter lists are not published anywhere free and parseable, so
    this aggregate is the sponsor factor: it still answers "do this bank's deals
    tend to pop", which is the question the name is a proxy for.
    """
    rows = pick(doc, ["保薦人", "首日"], min_codes=0)
    if not rows:
        return []
    out = []
    for r in rows[1:]:
        c = [x for x in cells(r)]
        c = c[1:] if c and not c[0] else c
        if len(c) < 6 or not c[0]:
            continue
        n_all, n_up, n_dn = num(c[1]), num(c[2]), num(c[3])
        if not n_all:
            continue
        out.append({"name": c[0], "deals": int(n_all),
                    "up": int(n_up or 0), "down": int(n_dn or 0),
                    "win_rate": round((n_up or 0) / n_all * 100, 1),
                    "avg_day1": num(c[4]), "avg_cum": num(c[5]),
                    "best": c[6] if len(c) > 6 else None,
                    "best_day1": num(c[7]) if len(c) > 7 else None,
                    "worst": c[8] if len(c) > 8 else None,
                    "worst_day1": num(c[9]) if len(c) > 9 else None})
    return out


RANGE_RE = re.compile(r"^\s*([\d.]+)\s*-\s*([\d.]+)\s*$")


def lo_hi(v):
    """'12.07-15.69' -> (12.07, 15.69); '52' -> (52.0, 52.0)."""
    v = clean(v)
    if v is None:
        return None, None
    m = RANGE_RE.match(v)
    if m:
        return float(m.group(1)), float(m.group(2))
    try:
        f = float(v.replace(",", ""))
        return f, f
    except ValueError:
        return None, None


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
    sp_doc = fetch(SPONSOR)
    upcoming, up_bad = parse_upcoming(up_doc)
    for r in upcoming:
        try:
            info = parse_info(fetch(INFO.format(code=r["code"])))
        except Exception as e:  # noqa: BLE001
            print(f"  info {r['code']}: {str(e)[:60]}", flush=True)
            info = {}
        r.update(info)
        if r.get("public_shares") and r.get("lot"):
            r["public_lots"] = int(r["public_shares"] // r["lot"])
        print(f"  info {r['code']}: {info}", flush=True)
    listed, li_bad = parse_listed(li_doc)
    sponsors = parse_sponsors(sp_doc)
    print(f"  sponsors: {len(sponsors)} rows")
    print(f"  upcoming: {len(upcoming)} rows ({up_bad} skipped)")
    print(f"  listed:   {len(listed)} rows ({li_bad} skipped)")

    prev = load_previous()
    if not listed:
        # a layout change should not silently blank the page
        print("  [WARN] listed table did not parse; keeping the previous data",
              file=sys.stderr)
        listed = prev.get("listed") or []
    if not sponsors:
        sponsors = prev.get("sponsors") or []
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
        "upcoming": upcoming, "listed": listed, "sponsors": sponsors,
        "stats": stats,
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
