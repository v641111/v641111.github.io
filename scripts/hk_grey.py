#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Grey-market prices of Hong Kong IPOs and how the first day compared.

On the evening before an IPO lists, a few brokers let clients trade it among
themselves (暗盘, 16:15 to 18:30). The exchange publishes nothing about it.
Zhitong Finance files two short reports per stock: one a minute or two after the
start and one after the close, quoting Livermore Securities (a few quote Futu and carry
a fourth item, "futu"). Only the price,
the time and the link are taken from them. robots.txt allows every path.
Not used, because their terms rule it out: the quote tables on AAStocks (Phillip's
and Futu's own data) and on etnet.

First-day open, high, low and close come from Yahoo.

Writes data/hk_grey.json, one line per IPO:

    "06800": {"list": "2026-12-18", "date": "2026-12-17", "px": 218.0, "lot": 50,
              "o": ["16:21", 273.0, "/content/detail/1539233.html"],
              "c": ["18:38", 275.2, "/content/detail/1539397.html"],
              "d": [open, high, low, close]}      only the close where Yahoo has lost the first bars

    python scripts/hk_grey.py             reads the newest report pages, and only when something is due
    python scripts/hk_grey.py --pages 40  goes further back
"""
import concurrent.futures as cf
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
OUT = os.path.join(ROOT, "data", "hk_grey.json")
IPOS = os.path.join(ROOT, "data", "hkipo_pages.json")
SITE = "https://www.zhitongcaijing.com"
UA = "static-site-build/1.0 (python-urllib)"
HK = datetime.timezone(datetime.timedelta(hours=8))
ITEM = re.compile(r'info-item-content-title.*?href="([^"]+)"[^>]*>(.*?)</a>.*?<span>(\d{4}-\d\d-\d\d \d\d:\d\d)</span>', re.S)
CODE = re.compile(r"[(（](\d{5})(?:\.HK)?[)）]")
PRICE = re.compile(r"报价?(?:为)?\s*([\d,]+(?:\.\d+)?)\s*港元.{0,6}?(?:较|比|与)(?:招股|发行|发售|定)[^\d]{0,4}([\d,]+(?:\.\d+)?)\s*港元")
# the wordier reports: the last price only, never the "highest" one; the offer price then comes from our own data
LAST = re.compile(r"(?:截至发稿[^。]{0,12}?(?:暂报|报)|(?:最终|暗盘)(?:收报|收于|报收))\s*([\d,]+(?:\.\d+)?)\s*港元")
LOT = re.compile(r"每手\s*([\d,]+)\s*股")


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save(G):
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(c)}: {json.dumps(G[c], ensure_ascii=False, separators=(',', ':'))}" for c in sorted(G)) + "\n}\n")
    os.replace(tmp, OUT)


def get(url, ua=UA):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if k == 2:
                raise
            print(f"  retry {url[-40:]}: {str(e)[:60]}")
            time.sleep(2 * (k + 1))


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def report(title, when, body, link):
    """One news report -> (code, 'o' or 'c', fields), or None when it is not a plain price report."""
    m, p = CODE.search(title), PRICE.search(body)
    last = None if p else LAST.search(body)
    if "暗盘" not in title or not m or not (p or last):
        return None
    k = "c" if re.search(r"暗盘(?:交易)?(?:收|报收)|收盘|收涨|收跌", title) or "截至收盘" in body or "最终收" in body else "o"
    n = lambda s: float(s.replace(",", ""))  # noqa: E731
    lot = LOT.search(body)
    return m.group(1), k, dict(date=when[:10], px=n(p.group(2)) if p else None, lot=int(n(lot.group(1))) if lot else None,
                              q=[when[11:16], n((p or last).group(1)), link] + (["futu"] if "富途" in body and "利弗莫尔" not in body else []))


def merge(G, A, code, k, r):
    """A report belongs to the listing it came just before; the offer price has to agree with ours."""
    a = A.get(code) or {}
    if not a.get("list") or not 0 < (datetime.date.fromisoformat(a["list"]) - datetime.date.fromisoformat(r["date"])).days <= 10:
        print(f"  {code} {r['date']}: no listing to match")
        return False
    if not r["px"]:
        r["px"] = a.get("px")
        if not r["px"]:
            return False
    if a.get("px") and abs(r["px"] / a["px"] - 1) > .005:
        print(f"  {code}: report says {r['px']} offered at, we have {a['px']}; the report's own figure is not used")
        r["px"] = a["px"]
    e = G.setdefault(code, {})
    before = json.dumps(e)
    e.update(list=a["list"], date=r["date"], px=r["px"], lot=r["lot"] or a.get("lot"))
    if k not in e or e[k][0] > r["q"][0] and k == "o":
        e[k] = r["q"]
    return json.dumps(e) != before


def due(G, A, now):
    """Codes whose reports should be out and are not here yet."""
    out = []
    for c, a in A.items():
        if not a.get("list"):
            continue
        gd, e = a.get("grey"), G.get(c, {})
        if not gd:                                 # no date known: the weekday before
            d = datetime.date.fromisoformat(a["list"]) - datetime.timedelta(days=1)
            while d.weekday() > 4:
                d -= datetime.timedelta(days=1)
            gd = d.isoformat()
        if not re.match(r"\d{4}-", gd):
            continue
        t = datetime.datetime.fromisoformat(gd + "T16:16").replace(tzinfo=HK)
        if t <= now <= t + datetime.timedelta(days=3) and ("o" not in e or "c" not in e and now >= t + datetime.timedelta(hours=2, minutes=14)):
            out.append(c)
    return out


def first_day(code, a):
    """Open, high, low, close of the listing day at the prices of that day, or None."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{code.lstrip('0').zfill(4)}.HK?range=2y&interval=1d&events=split"
    x = json.loads(get(u, "Mozilla/5.0"))["chart"]["result"][0]
    day = lambda t: datetime.datetime.fromtimestamp(t, HK).date().isoformat()  # noqa: E731
    f = 1.0
    for s in ((x.get("events") or {}).get("splits") or {}).values():
        f *= s["numerator"] / s["denominator"] if day(s["date"]) > a["list"] else 1
    q = x["indicators"]["quote"][0]
    for i, t in enumerate(x["timestamp"]):
        if day(t) == a["list"]:
            v = [q[k][i] for k in ("open", "high", "low", "close")]
            return [float(f"{y * f:.5g}") for y in v] if all(v) else None
    return None


def main():
    pages = int(sys.argv[sys.argv.index("--pages") + 1]) if "--pages" in sys.argv else 0
    G, A, now, moved = load(OUT), load(IPOS), datetime.datetime.now(HK), 0
    want = due(G, A, now)
    if want or pages:
        print("grey market reports due:", " ".join(want) or "none")
        with cf.ThreadPoolExecutor(3) as ex:
            lists = list(ex.map(lambda n: get(f"{SITE}/shares.html?page={n}"), range(1, (pages or 2) + 1)))
        seen = {e[k][2] for e in G.values() for k in "oc" if k in e}
        todo = {}
        for s in lists:
            for link, t, when in ITEM.findall(s):
                if "暗盘" in t and CODE.search(plain(t)) and link not in seen:
                    todo[link] = (plain(t), when)
        with cf.ThreadPoolExecutor(3) as ex:
            for (link, (t, when)), s in zip(todo.items(), ex.map(lambda x: get(SITE + x), todo)):
                m = re.search(r"智通财经APP获悉.*?智通声明", plain(s))
                r = report(t, when, m.group(0) if m else "", link)
                if r:
                    moved += merge(G, A, *r)
                else:
                    print("  not a price report:", t[:60])
    # the listing day, once it is over
    last = (now - datetime.timedelta(hours=16, minutes=30)).date().isoformat()
    todo = [c for c, e in G.items() if "d" not in e and e["list"] <= last and (now.date() - datetime.date.fromisoformat(e["list"])).days < (400 if pages else 15)]

    def one(c):
        try:
            return first_day(c, G[c])
        except Exception as e:  # noqa: BLE001
            print(f"  first day {c}: {str(e)[:70]}")
    with cf.ThreadPoolExecutor(4) as ex:
        for c, v in zip(todo, ex.map(one, todo)):
            a, e = A.get(c) or {}, G[c]
            d1 = a.get("d1a", a.get("d1"))
            if d1 is not None:
                close = e["px"] * (1 + d1 / 100)
                f = (a.get("s") or {}).get("f", 1)
                if v and abs(v[3] / f / close - 1) < .02:      # a split Yahoo lists but never applied
                    v = [float(f"{y / f:.5g}") for y in v]
                elif v and abs(v[3] / close - 1) > .02:
                    print(f"  first day {c}: Yahoo closes at {v[3]}, AAStocks says {d1}%; only the close is kept")
                    v = None
                if not v and (now.date() - datetime.date.fromisoformat(e["list"])).days > 3:
                    v = [None, None, None, float(f"{close:.4g}")]
            if v:
                G[c]["d"] = v
                moved += 1
    if moved:
        save(G)
    print(f"grey market: {len(G)} IPOs, {moved} changes, {sum('d' in e for e in G.values())} with a first day")


if __name__ == "__main__":
    main()
