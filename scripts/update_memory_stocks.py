"""Memory-chip stocks for /industry/memory/: daily quotes, next earnings date,
and a dated record of each new quarterly result.

    python scripts/update_memory_stocks.py

Writes data/memory_stocks.json. Run by industry_loop.py at 18:40 and 23:40
Taipei, after Seoul, Tokyo and Shanghai have closed and the previous US
session is in.

Earnings: Yahoo's own list of past report dates is stale for these names, so
the script keeps its own record. Each run notes the next report date from
Yahoo's calendar; when a newer fiscal quarter shows up in the quarterly
statements, it logs a result event dated with the report date it had noted
(or today, if it had none). Those events become the auto-written "latest
developments" items. On any fetch problem the old file is left alone.
"""
import datetime
import json
import math
import os
import sys
import warnings

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "memory_stocks.json")

# ticker, zh name, en name, zh business, en business, local page (or None), files with the SEC (net income is reliable)
STOCKS = [
    ("MU", "美光科技", "Micron", "DRAM、HBM、NAND", "DRAM, HBM, NAND", "/stock/MU.html", True),
    ("SNDK", "闪迪", "Sandisk", "NAND、SSD", "NAND, SSDs", "/stock/SNDK.html", True),
    ("WDC", "西部数据", "Western Digital", "机械硬盘", "Hard drives", "/stock/WDC.html", True),
    ("005930.KS", "三星电子", "Samsung Electronics", "DRAM、NAND、HBM、手机", "DRAM, NAND, HBM, phones", None, False),
    ("000660.KS", "SK 海力士", "SK hynix", "DRAM、HBM、NAND", "DRAM, HBM, NAND", None, False),
    ("285A.T", "铠侠", "Kioxia", "NAND、SSD", "NAND, SSDs", None, False),
    ("603986.SS", "兆易创新", "GigaDevice", "NOR 闪存、利基 DRAM", "NOR flash, niche DRAM", None, False),
]
FX = {"KRW": "KRW=X", "JPY": "JPY=X", "CNY": "CNY=X"}  # local units per US dollar


def num(v):
    try:
        v = float(v)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def r(v, d=4):
    return None if v is None else float(f"{v:.{d}g}")


def at_or_before(s, day):
    s = s[s.index <= day]
    return float(s.iloc[-1]) if len(s) else None


def quote(s, today):
    s = s.dropna()
    last, end = float(s.iloc[-1]), s.index[-1]
    yr = s[s.index > end - datetime.timedelta(days=365)]
    hi_d = yr.idxmax()
    ye = at_or_before(s, datetime.datetime(end.year - 1, 12, 31))
    w = yr.resample("W-FRI").last().dropna()
    return dict(asof=end.strftime("%Y-%m-%d"), px=r(last, 6), prev=r(float(s.iloc[-2]), 6),
                d1=r((last / float(s.iloc[-2]) - 1) * 100),
                m1=r((last / at_or_before(s, end - datetime.timedelta(days=30)) - 1) * 100),
                ytd=r((last / ye - 1) * 100) if ye else None,
                y1=r((last / float(yr.iloc[0]) - 1) * 100) if (end - s.index[0]).days > 360 else None,
                hi=r(float(yr.max()), 6), hi_date=hi_d.strftime("%Y-%m-%d"), dd=r((last / float(yr.max()) - 1) * 100),
                spark=[r(float(x), 5) for x in w])


def quarters(tk):
    q = tk.quarterly_income_stmt
    out = []
    for c in sorted(q.columns, reverse=True)[:5]:
        def row(*names):
            for n in names:
                if n in q.index:
                    v = num(q.loc[n, c])
                    if v is not None:
                        return v
            return None
        out.append([c.strftime("%Y-%m-%d"), row("Total Revenue", "Operating Revenue"), row("Gross Profit"), row("Net Income")])
    return [x for x in out if x[1]]


def result_event(t, date, qs, sec):
    """Numbers for the newest quarter in qs: revenue, y/y, gross margin, net income."""
    qe, rev, gp, ni = qs[0]
    yoy = None
    for qe2, rev2, _, _ in qs[1:]:
        if 350 <= (datetime.date.fromisoformat(qe) - datetime.date.fromisoformat(qe2)).days <= 380 and rev2:
            yoy = (rev / rev2 - 1) * 100
    gm = gp / rev * 100 if gp is not None and rev else None
    if gm is not None and not -50 < gm < 95:
        gm = None
    return dict(date=date, tk=t, qend=qe, rev=rev, yoy=r(yoy), gm=r(gm), ni=ni if sec else None)


def main():
    import yfinance as yf
    today = datetime.date.today().isoformat()
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    syms = [s[0] for s in STOCKS] + list(FX.values())
    try:
        px = yf.download(syms, period="2y", auto_adjust=True, progress=False, threads=True)["Close"]
    except Exception as e:  # noqa: BLE001
        print(f"::warning::memory stocks: price download failed ({e}); keeping last data")
        return
    fx = {c: at_or_before(px[s].dropna(), px.index[-1]) for c, s in FX.items()}
    stocks, earn, events = {}, old.get("earn", {}), list(old.get("events", []))
    for t, zn, en, zb, eb, page, sec in STOCKS:
        try:
            q = quote(px[t], today)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::memory stocks: no prices for {t} ({e})")
            if t in old.get("stocks", {}):
                stocks[t] = old["stocks"][t]
            continue
        tk = yf.Ticker(t)
        info = {}
        try:
            info = tk.info or {}
        except Exception:  # noqa: BLE001
            pass
        cur = info.get("currency") or "USD"
        mcap = num(info.get("marketCap"))
        rate = 1.0 if cur == "USD" else fx.get(cur)
        pe = num(info.get("trailingPE"))
        stocks[t] = dict(q, zh=zn, en=en, biz_zh=zb, biz_en=eb, page=page, cur=cur,
                         pe=r(pe, 3) if pe and 0 < pe < 1000 else None,
                         mcap_usd=r(mcap / rate, 4) if mcap and rate else None)
        e = earn.setdefault(t, {})
        try:
            cal = tk.calendar or {}
            nd = cal.get("Earnings Date") if isinstance(cal, dict) else None
            nd = nd[0] if isinstance(nd, (list, tuple)) and nd else None
            if nd:
                nd = nd.isoformat()
                # the date we had noted has come and gone: remember it as the
                # last report date, for dating the quarter when it shows up
                if e.get("next") and e["next"] <= today and e["next"] != nd:
                    e["last_report"] = e["next"]
                e["next"] = nd
        except Exception:  # noqa: BLE001
            pass
        try:
            qs = quarters(tk)
        except Exception:  # noqa: BLE001
            qs = []
        if qs:
            newest = qs[0][0]
            if e.get("last_q") and newest > e["last_q"]:
                cands = [x for x in (e.get("next"), e.get("last_report")) if x and newest < x <= today]
                d = max(cands) if cands else today
                events.append(result_event(t, d, qs, sec))
                print(f"{t}: new quarter {newest}, report dated {d}")
            e["last_q"] = newest
            e["q"] = qs
    if not stocks:
        print("::warning::memory stocks: nothing fetched; keeping last data")
        return
    cut = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
    events = [x for x in events if x["date"] >= cut]
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import memory_more
        more = memory_more.block(old.get("more"))
    except Exception as e:  # noqa: BLE001
        print(f"::warning::memory stocks: extra blocks failed ({e}); keeping last data")
        more = old.get("more")
    out = {"_doc": "Memory-chip stocks for /industry/memory/, written by scripts/update_memory_stocks.py; \"more\" by scripts/memory_more.py.",
           "fetched": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "fx": {k: r(v, 6) for k, v in fx.items()}, "stocks": stocks, "earn": earn, "events": events, "more": more}
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print(f"memory stocks: {len(stocks)} quotes, {len(events)} result events")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
