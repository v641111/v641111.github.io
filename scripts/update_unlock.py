#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fetch the next 12 months of A-share lockup expiries and aggregate them by board.

Source: Eastmoney data centre, reportName=RPT_LIFT_STAGE (限售股解禁).
Writes data/unlock.json: monthly totals, per-board totals and the board x month
matrix, all in 亿元 and 亿股.

    python scripts/update_unlock.py
"""
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "unlock.json")
BASE = "https://datacenter-web.eastmoney.com/api/data/v1/get"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

# Board order is fixed so colours, columns and legends never reshuffle between
# runs when one board happens to have no expiries in a month.
BOARDS = ["沪市主板", "深市主板", "创业板", "科创板", "北交所"]
BOARDS_EN = {"沪市主板": "Shanghai Main", "深市主板": "Shenzhen Main",
             "创业板": "ChiNext", "科创板": "STAR Market", "北交所": "BSE"}


def board_of(code):
    """MARKET_TYPE is null for every BSE stock in this report, so classify from
    the code, which is unambiguous. 689 is a STAR-market CDR/red-chip listing."""
    c = str(code or "")
    if c.startswith(("688", "689")):
        return "科创板"
    if c.startswith(("300", "301", "302")):
        return "创业板"
    if c.startswith("60"):
        return "沪市主板"
    if c.startswith(("000", "001", "002", "003", "004")):
        return "深市主板"
    if c.startswith(("82", "83", "87", "88", "89", "920", "43")):
        return "北交所"
    return None


def query(page, start, end, size=500):
    params = {
        "reportName": "RPT_LIFT_STAGE",
        "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,FREE_DATE,"
                   "CURRENT_FREE_SHARES,LIFT_MARKET_CAP,FREE_SHARES_TYPE",
        "pageNumber": page, "pageSize": size,
        "sortColumns": "FREE_DATE", "sortTypes": 1,
        "source": "WEB", "client": "WEB",
        "filter": f"(FREE_DATE>='{start}')(FREE_DATE<'{end}')",
    }
    url = BASE + "?" + urllib.parse.urlencode(params, safe="(),'")
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": "https://data.eastmoney.com/"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def fetch_all(start, end):
    rows, page = [], 1
    while True:
        for attempt in range(3):
            try:
                j = query(page, start, end)
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    raise
                print(f"  retry page {page}: {str(e)[:60]}", flush=True)
                time.sleep(2 * (attempt + 1))
        res = j.get("result") or {}
        data = res.get("data") or []
        rows += data
        pages = res.get("pages") or 1
        print(f"  page {page}/{pages}  +{len(data)}  (total {len(rows)})", flush=True)
        if page >= pages or not data:
            break
        page += 1
        time.sleep(0.4)
    return rows


def main():
    today = datetime.date.today()
    # exactly 12 month buckets: this month (from today) through month +11.
    # The end is the first day of month +12 and exclusive, so there is never a
    # trailing empty bucket covering a single boundary day.
    start = today.isoformat()
    ey, em = (today.year + (today.month + 11) // 12, (today.month + 11) % 12 + 1)
    end = datetime.date(ey, em, 1).isoformat()
    print(f"Fetching lockup expiries {start} -> {end} ...", flush=True)
    rows = fetch_all(start, end)

    # month buckets, 12 of them, starting with the current month
    months = []
    y, m = today.year, today.month
    for _ in range(12):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m, y = 1, y + 1

    firms = set()
    matrix = {b: {mo: 0.0 for mo in months} for b in BOARDS}
    shares = {b: {mo: 0.0 for mo in months} for b in BOARDS}
    counts = {b: {mo: 0 for mo in months} for b in BOARDS}
    skipped = 0

    for r in rows:
        b = board_of(r.get("SECURITY_CODE"))
        mo = str(r.get("FREE_DATE") or "")[:7]
        if b is None or mo not in matrix[BOARDS[0]]:
            skipped += 1
            continue
        cap = r.get("LIFT_MARKET_CAP") or 0      # 万元
        shr = r.get("CURRENT_FREE_SHARES") or 0  # 万股
        matrix[b][mo] += float(cap) / 10000.0    # -> 亿元
        shares[b][mo] += float(shr) / 10000.0    # -> 亿股
        counts[b][mo] += 1
        firms.add(r.get("SECURITY_CODE"))

    board_total = {b: round(sum(matrix[b].values()), 2) for b in BOARDS}
    grand = sum(board_total.values())
    month_total = {mo: round(sum(matrix[b][mo] for b in BOARDS), 2) for mo in months}

    payload = {
        "asof": today.isoformat(),
        "fetched_utc": datetime.datetime.now(datetime.timezone.utc)
                               .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window": {"start": start, "end": end},
        "records": len(rows), "skipped": skipped,
        # 一家公司可能有多批解禁，所以批次数 != 公司数
        "companies": len(firms),
        "boards": BOARDS, "boards_en": BOARDS_EN,
        "months": months,
        "matrix": {b: {mo: round(v, 2) for mo, v in matrix[b].items()} for b in BOARDS},
        "shares": {b: {mo: round(v, 3) for mo, v in shares[b].items()} for b in BOARDS},
        "counts": counts,
        "board_total": board_total,
        "board_share": {b: (round(board_total[b] / grand * 100, 2) if grand else 0)
                        for b in BOARDS},
        "month_total": month_total,
        "grand_total": round(grand, 2),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    print(f"\nwrote {OUT}")
    print(f"  {len(rows)} 条记录, 跳过 {skipped}, 合计 {grand:,.0f} 亿元")
    for b in BOARDS:
        print(f"    {b:8} {board_total[b]:10,.0f} 亿元  "
              f"{payload['board_share'][b]:5.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
