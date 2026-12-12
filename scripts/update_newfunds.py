#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Monthly new mutual-fund issuance in China, as a gauge of fresh money.

Sources
  Eastmoney 天天基金 新成立基金   FundNewIssue.aspx?t=xcln   (from Jan 2023)
  Eastmoney 天天基金 在售新基金   FundNewIssue.aspx?t=zs
  Eastmoney CSI 300 monthly close (push2his kline, secid 1.000300)

Each share class (A / C / E / I / Y ...) is listed as its own row carrying the
whole fund's raise, so rows are folded into one fund by company, inception
date, size and the name minus its class letter. Checked against the industry
totals: 2023 gives 1,104 funds / 1.07万亿份 and 2024 1,088 / 1.16万亿份,
within about 5% of the published 1,144 / 1.15万亿 and 1,143 / 1.18万亿.

Writes data/newfunds.json (sizes in 亿份; new funds launch at 1.00, so 亿份 is
亿元 raised).

    python scripts/update_newfunds.py
"""
import datetime
import json
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "newfunds.json")
UA = "ZXCapital research (static site build)"
ISSUE = "https://fund.eastmoney.com/data/FundNewIssue.aspx?t={t}&sort=jzrgq,desc&y=&page=1,{n}&isbuy={b}&v=0.1"
KLINE = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=1.000300&klt=103&fqt=0"
         "&lmt=120&end=20500101&fields1=f1&fields2=f51,f53")

TENCENT = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=sh000300,month,,,80,qfq"

# category key, zh, en; order fixed so colours never reshuffle
CATS = [("active", "主动权益", "Active equity"),
        ("index", "指数与 ETF", "Index & ETF"),
        ("overseas", "QDII 与海外", "QDII & overseas"),
        ("bond", "债券与固收", "Bonds & fixed income"),
        ("other", "FOF、REITs 等", "FOF, REITs, other")]


def cat(t, name=""):
    if "主动ETF" in name:            # listed as 指数型 by the feed, but stock-picked
        return "active"
    if not t and "债" in name:        # new closed-end bond funds come untyped
        return "bond"
    if t in ("股票型", "混合型-偏股", "混合型-灵活", "混合型-平衡"):
        return "active"
    if t == "指数型-股票":            # 指数型-其他 is REIT indexes, kept in other
        return "index"
    if t.startswith("QDII") or t == "指数型-海外股票":
        return "overseas"
    if t.startswith(("债券型", "货币型")) or t in ("混合型-偏债", "指数型-固收"):
        return "bond"
    return "other"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://fund.eastmoney.com/"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def rows(text):
    s = text[text.index("["):text.rindex("]") + 1]
    s = re.sub(r",(?=[,\]])", ',""', s)   # the feed leaves empty fields bare
    return json.loads(s)


def base(name):
    return re.sub(r"[A-Z]$", "", name.strip())


def fetch_established():
    d = rows(get(ISSUE.format(t="xcln", n=20000, b=0)))
    funds = {}
    for r in d:
        if len(r) < 11 or not r[5] or not r[6]:
            continue   # a class added later carries no size; a fund not yet set up has no date
        try:
            size = float(r[5])
        except ValueError:
            continue
        k = (r[2], r[6], r[5], base(r[1]))
        if k not in funds:
            funds[k] = dict(code=r[0], name=base(r[1]), co=r[2], type=r[4], cat=cat(r[4], r[1]),
                            size=size, date=r[6], period=r[10], mgr=r[8])
    return len(d), sorted(funds.values(), key=lambda f: f["date"])


def fetch_raising():
    d = rows(get(ISSUE.format(t="zs", n=1000, b=1)))
    out = {}
    for r in d:
        if len(r) < 9:
            continue
        k = (r[2], r[5], base(r[1]))
        if k not in out:
            out[k] = dict(code=r[0], name=base(r[1]), co=r[2], type=r[4], cat=cat(r[4], r[1]),
                          period=r[5], mgr=r[7])
    return list(out.values())


def fetch_csi300():
    """Eastmoney's push2 servers often refuse requests from outside China (the
    GitHub runner), so Tencent's monthly bars stand in (Yahoo's 000300.SS
    monthly history comes back as a single bar)."""
    try:
        j = json.loads(get(KLINE))
        return {k.split(",")[0][:7]: float(k.split(",")[1]) for k in j["data"]["klines"]}
    except Exception as e:
        print("Eastmoney CSI 300 failed, trying Tencent:", e)
        j = json.loads(get(TENCENT))
        return {r[0][:7]: float(r[2]) for r in j["data"]["sh000300"]["month"]}


def main():
    n_rows, funds = fetch_established()
    if n_rows < 5000 or len(funds) < 3000:
        sys.exit(f"only {n_rows} rows / {len(funds)} funds; keeping the old file")
    funds = [f for f in funds if f["date"] >= "2023-01-01"]
    today = datetime.date.today()
    months = []
    y, m = 2023, 1
    while (y, m) <= (today.year, today.month):
        months.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    agg = {mo: {c: 0.0 for c, *_ in CATS} for mo in months}
    cnt = {mo: {c: 0 for c, *_ in CATS} for mo in months}
    big = {mo: 0 for mo in months}   # equity funds raising 20亿 or more
    for f in funds:
        mo = f["date"][:7]
        if mo in agg:
            agg[mo][f["cat"]] += f["size"]
            cnt[mo][f["cat"]] += 1
            if f["cat"] in ("active", "index") and f["size"] >= 20:
                big[mo] += 1
    # top equity launches per month
    top = {}
    for mo in months:
        eq = [f for f in funds if f["date"][:7] == mo and f["cat"] in ("active", "index", "overseas")]
        top[mo] = [{k: f[k] for k in ("code", "name", "co", "type", "cat", "size", "date", "mgr")}
                   for f in sorted(eq, key=lambda f: -f["size"])[:12]]
    try:
        csi = fetch_csi300()
    except Exception as e:  # the overlay is optional
        print("CSI 300 failed:", e)
        old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
        csi = old.get("csi300", {})
    try:
        raising = fetch_raising()
    except Exception as e:
        print("raising list failed:", e)
        raising = []
    out = dict(
        asof=today.isoformat(),
        fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        cats=[dict(k=k, zh=z, en=e) for k, z, e in CATS],
        months=months,
        size={mo: {c: round(v, 2) for c, v in agg[mo].items()} for mo in months},
        count=cnt, big=big, top=top,
        csi300={mo: csi[mo] for mo in months if mo in csi},
        raising=raising, rows=n_rows, funds=len(funds),
    )
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    last = months[-2]
    eq = agg[last]["active"] + agg[last]["index"]
    print(f"{len(funds)} funds since 2023-01 from {n_rows} rows; {last} equity {eq:.0f}亿; raising now {len(raising)}")


if __name__ == "__main__":
    main()
