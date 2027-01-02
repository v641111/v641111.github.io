#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fetch A-share lockup expiries either side of today and aggregate them by board.

Twelve months back as well as twelve forward: the coming year means nothing
without the year behind it to say whether it is heavy or light.

Sources
  Eastmoney data centre, reportName=RPT_LIFT_STAGE   (限售股解禁)
  Shanghai Stock Exchange, COMMON_SSE_SJ_SCGM_C      (主板A / 科创板 市值)
  Shenzhen Stock Exchange, CATALOGID=1803_sczm       (主板A股 / 创业板A股 市值)

Board market value turns the expiry into a ratio: 2,000亿 means one thing on a
50万亿 board and quite another on a 1.4万亿 one. The Beijing exchange publishes
its own figures behind a certificate chain this machine will not verify, so its
ratio is left empty rather than guessed.

Writes data/unlock.json, all values in 亿元 / 亿股.

    python scripts/update_unlock.py
"""
import datetime
import json
import os
import sys
import time
import re
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "unlock.json")
FIRMS = os.path.join(ROOT, "data", "unlock_firms.json")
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


SSE_URL = ("https://query.sse.com.cn/commonQuery.do?sqlId=COMMON_SSE_SJ_SCGM_C")
SZSE_URL = ("https://www.szse.cn/api/report/ShowReport/data?SHOWTYPE=JSON"
            "&CATALOGID=1803_sczm&TABKEY=tab1&txtQueryDate={date}")


def _get(url, referer, timeout=25):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Referer": referer,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def _num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def board_market_value(today):
    """{board: {'total': 亿元, 'float': 亿元}} for the boards we can source."""
    out = {}
    try:
        j = json.loads(_get(SSE_URL, "https://www.sse.com.cn/"))
        for row in j.get("result") or []:
            name = row.get("PRODUCT_NAME")
            tgt = {"主板A": "沪市主板", "科创板": "科创板"}.get(name)
            if tgt:
                out[tgt] = {"total": _num(row.get("TOTAL_VALUE")),
                            "float": _num(row.get("NEGO_VALUE"))}
    except Exception as e:  # noqa: BLE001
        print(f"  [WARN] SSE market value unavailable: {str(e)[:70]}", flush=True)

    # the Shenzhen report is empty without an explicit trading date, so walk back
    for back in range(1, 8):
        d = (today - datetime.timedelta(days=back)).isoformat()
        try:
            j = json.loads(_get(SZSE_URL.format(date=d),
                                "https://www.szse.cn/market/overview/index.html"))
            rows = (j[0].get("data") if isinstance(j, list) and j else None) or []
            got = {}
            for row in rows:
                name = re.sub(r"&nbsp;|\s", "", str(row.get("lbmc") or ""))
                tgt = {"主板A股": "深市主板", "创业板A股": "创业板"}.get(name)
                if tgt:
                    got[tgt] = {"total": _num(row.get("sjzz")),
                                "float": _num(row.get("ltsz"))}
            if got:
                out.update(got)
                break
        except Exception as e:  # noqa: BLE001
            if back == 7:
                print(f"  [WARN] SZSE market value unavailable: {str(e)[:70]}", flush=True)
            time.sleep(1)
    return out


def query(page, start, end, size=500):
    params = {
        "reportName": "RPT_LIFT_STAGE",
        "columns": "SECURITY_CODE,SECURITY_NAME_ABBR,FREE_DATE,"
                   "CURRENT_FREE_SHARES,LIFT_MARKET_CAP,FREE_SHARES_TYPE,FREE_RATIO",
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


KIND = (("首发原股东", "原股东"), ("首发战略", "战略配售"), ("首发机构", "网下配售"), ("定向增发", "定增"), ("股权激励", "股权激励"), ("追加承诺", "追加承诺"), ("股权分置", "股改"))


def firms_ahead(rows, today):
    """One row per company and day from today on, 1亿元 and up, largest first."""
    by = {}
    for r in rows:
        d, c = str(r.get("FREE_DATE") or "")[:10], r.get("SECURITY_CODE")
        if d < today or board_of(c) is None:
            continue
        x = by.setdefault((c, d), dict(c=c, n=r.get("SECURITY_NAME_ABBR") or c, d=d, b=board_of(c), k=[], sh=0.0, v=0.0, fr=0.0))
        x["sh"] += float(r.get("CURRENT_FREE_SHARES") or 0) / 1e4          # 亿股
        x["v"] += float(r.get("LIFT_MARKET_CAP") or 0) / 1e4              # 亿元
        x["fr"] += float(r.get("FREE_RATIO") or 0) * 100                  # % of the float before it
        for a, b in KIND:
            if a in str(r.get("FREE_SHARES_TYPE") or "") and b not in x["k"]:
                x["k"].append(b)
    out = sorted((x for x in by.values() if x["v"] >= 1), key=lambda x: (-x["v"], x["c"]))
    return [dict(x, k="、".join(x["k"]) or "其他", sh=round(x["sh"], 4), v=round(x["v"], 2), fr=round(x["fr"], 1)) for x in out], len(by)


def month_add(y, m, delta):
    t = (y * 12 + (m - 1)) + delta
    return t // 12, t % 12 + 1


def main():
    today = datetime.date.today()
    # 24 buckets: the twelve months behind us and the twelve ahead. The past
    # half is what makes the forward half readable — 3兆 means nothing until
    # you can see whether last year was 2兆 or 5兆.
    sy, sm = month_add(today.year, today.month, -12)
    ey, em = month_add(today.year, today.month, 12)
    start = datetime.date(sy, sm, 1).isoformat()
    end = datetime.date(ey, em, 1).isoformat()
    print(f"Fetching lockup expiries {start} -> {end} ...", flush=True)
    rows = fetch_all(start, end)

    months = []
    y, m = sy, sm
    for _ in range(24):
        months.append(f"{y:04d}-{m:02d}")
        y, m = month_add(y, m, 1)
    this_month = f"{today.year:04d}-{today.month:02d}"

    firms = set()
    fwd_firms = set()
    matrix = {b: {mo: 0.0 for mo in months} for b in BOARDS}
    shares = {b: {mo: 0.0 for mo in months} for b in BOARDS}
    counts = {b: {mo: 0 for mo in months} for b in BOARDS}
    # the headline is the next twelve months measured from today, not from the
    # first of this month, so it is summed from the rows rather than the buckets
    fwd = {b: 0.0 for b in BOARDS}
    skipped = 0

    for r in rows:
        b = board_of(r.get("SECURITY_CODE"))
        date = str(r.get("FREE_DATE") or "")[:10]
        mo = date[:7]
        if b is None or mo not in matrix[BOARDS[0]]:
            skipped += 1
            continue
        cap = float(r.get("LIFT_MARKET_CAP") or 0) / 10000.0   # 万元 -> 亿元
        shr = float(r.get("CURRENT_FREE_SHARES") or 0) / 10000.0
        matrix[b][mo] += cap
        shares[b][mo] += shr
        counts[b][mo] += 1
        firms.add(r.get("SECURITY_CODE"))
        if date >= today.isoformat():
            fwd[b] += cap
            fwd_firms.add(r.get("SECURITY_CODE"))

    month_total = {mo: round(sum(matrix[b][mo] for b in BOARDS), 2) for mo in months}
    fwd_total = {b: round(fwd[b], 2) for b in BOARDS}
    fwd_grand = sum(fwd_total.values())
    past_grand = round(sum(v for mo, v in month_total.items() if mo < this_month), 2)

    print("Fetching board market value ...", flush=True)
    mv = board_market_value(today)
    for b in BOARDS:
        got = mv.get(b)
        print(f"    {b:8} " + (f"总市值 {got['total']:,.0f} 亿  流通 {got['float']:,.0f} 亿"
                               if got and got.get("total") else "市值不可得"))

    # the ratio that actually says something: a year of unlocking measured
    # against the free float it lands on, since that is what it dilutes
    ratio = {}
    for b in BOARDS:
        got = mv.get(b) or {}
        f = got.get("float")
        ratio[b] = round(fwd_total[b] / f * 100, 2) if f else None

    payload = {
        "asof": today.isoformat(),
        "fetched_utc": datetime.datetime.now(datetime.timezone.utc)
                               .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window": {"start": start, "end": end, "today": today.isoformat(),
                   "this_month": this_month},
        "records": len(rows), "skipped": skipped,
        # one company can have several batches, so batches != companies
        "companies": len(firms), "companies_fwd": len(fwd_firms),
        "boards": BOARDS, "boards_en": BOARDS_EN,
        "months": months,
        "matrix": {b: {mo: round(v, 2) for mo, v in matrix[b].items()} for b in BOARDS},
        "shares": {b: {mo: round(v, 3) for mo, v in shares[b].items()} for b in BOARDS},
        "counts": counts,
        "month_total": month_total,
        "board_total": fwd_total,
        "board_share": {b: (round(fwd_total[b] / fwd_grand * 100, 2) if fwd_grand else 0)
                        for b in BOARDS},
        "market_value": mv,
        "float_ratio": ratio,
        "grand_total": round(fwd_grand, 2),
        "past_total": past_grand,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    top, batches = firms_ahead(rows, today.isoformat())
    with open(FIRMS, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"asof": today.isoformat(), "all": batches}, ensure_ascii=False)[:-1] + ',"rows":[\n'
                + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in top) + "\n]}\n")

    print()
    print(f"wrote {OUT}")
    print(f"  {len(rows)} 条记录, 跳过 {skipped}")
    print(f"  过去12个月 {past_grand:,.0f} 亿  未来12个月 {fwd_grand:,.0f} 亿")
    for b in BOARDS:
        r = ratio[b]
        print(f"    {b:8} {fwd_total[b]:9,.0f} 亿  占比 {payload['board_share'][b]:5.1f}%  "
              f"占流通市值 " + (f"{r:.2f}%" if r is not None else "—"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
