"""Monthly revenue of Taiwan's chip and AI-server companies, for /industry/taiwan-revenue/.

    python scripts/update_tw_revenue.py

Listed companies in Taiwan must publish each month's revenue by the 10th of the
next. The Taiwan Stock Exchange's open data (t187ap05_L) carries the newest month
of every company with its own remark on large changes, plus the month before and
the year-ago month as they stand now, so restatements are picked up too. It comes
out once the round is complete; in the first half of a month the companies that
have already reported are read from FinMind, which also supplied the history.
Checked on 2026-12-23: all 32 companies agreed between the two sources to the
thousand, for the newest month and the year-ago one.

Writes data/tw_revenue.json: NT$ thousand by month from 2015-01, null = none.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import ssl
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "tw_revenue.json")
TWSE = "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"
FIN = "https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockMonthRevenue&data_id=%s&start_date=%s"
Y0 = 2015
TICKERS = ("2330 2303 6770 3711 2449 6239 2360 2454 3443 3661 2379 3034 2408 2344 2337 2317 2382 3231 6669 2356 2376 4938 2357 "
           "2308 2301 2345 3017 3653 2383 2368 3037 8046").split()


# the exchange's certificate lacks a key identifier, which Python 3.13 rejects as a
# matter of form; the chain and the host name are still verified
CTX = ssl.create_default_context()
CTX.verify_flags &= ~getattr(ssl, "VERIFY_X509_STRICT", 0)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "static-site-build/1.0 (python-urllib)"})
    with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
        return json.load(r)


def main():
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).date()
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"cos": {}}
    V = {t: list(old["cos"].get(t, {}).get("v", [])) for t in TICKERS}
    N = {t: old["cos"].get(t, {}).get("note") for t in TICKERS}

    def put(t, y, m, v):
        i = (y - Y0) * 12 + m - 1
        if v and v > 0 and i >= 0:
            V[t] += [None] * (i + 1 - len(V[t]))
            V[t][i] = int(v)

    def finmind(t, start):
        try:
            for r in get(FIN % (t, start))["data"]:
                put(t, r["revenue_year"], r["revenue_month"], round(r["revenue"] / 1000))
        except Exception as e:  # noqa: BLE001
            print(f"  [FinMind] {t}: {str(e)[:80]}")

    last = (today.year - Y0) * 12 + today.month - 1          # how many months are over
    try:
        for r in get(TWSE):
            t = r["公司代號"]
            if t not in V:
                continue
            y, m = int(r["資料年月"][:-2]) + 1911, int(r["資料年月"][-2:])
            num = lambda k: int(float(r[k] or 0))  # noqa: E731
            put(t, y, m, num("營業收入-當月營收"))
            put(t, y - (m == 1), m - 1 or 12, num("營業收入-上月營收"))
            put(t, y - 1, m, num("營業收入-去年當月營收"))
            s = " ".join((r.get("備註") or "").split())
            N[t] = [f"{y}-{m:02d}", s] if len(s) > 3 else None
    except Exception as e:  # noqa: BLE001
        print(f"  [TWSE] {str(e)[:80]}; keeping what we have")
    new = [t for t in TICKERS if len(V[t]) < 24]
    due = [t for t in TICKERS if t not in new and len(V[t]) < last]
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda t: finmind(t, f"{Y0}-02-01"), new))
        list(ex.map(lambda t: finmind(t, today.replace(day=1).isoformat()), due))
    if any(len(V[t]) < 24 for t in TICKERS):
        raise SystemExit("history missing for " + ", ".join(t for t in TICKERS if len(V[t]) < 24))
    cos = {t: {"v": V[t], "note": N[t]} for t in TICKERS}
    if cos == old["cos"]:
        print("no new monthly revenue")
        return
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write('{"start":"%d-01","read":"%s","cos":{\n' % (Y0, today) + ",\n".join(f'"{t}":' + json.dumps(c, ensure_ascii=False, separators=(",", ":")) for t, c in cos.items()) + "\n}}\n")
    print(f"tw_revenue: {len(cos)} companies, {len(due)} still due, newest month index {max(len(v) for v in V.values()) - 1}")


if __name__ == "__main__":
    main()
