"""Refresh the data behind /industry/tesla/.

    python scripts/update_tesla.py

Writes data/tesla.json. Each block is fetched on its own; a failed source keeps
its last good data, marked "stale", and the script still exits 0, so a bad day
never blanks the page.

robotaxi  The Robotaxi Log (robotaxilog.com, free to use with credit): every
          Tesla robotaxi logged by plate in Texas and Florida, the state
          registries, and Tesla's own robotaxi mileage counter. The fleet's
          history is rebuilt from each car's first and last sighting, with the
          site's own rule: test cars never count, and a car whose VIN is on a
          state list counts only when read in service. Today's headline numbers
          are also kept day by day in "daily".
china     Tesla China wholesale (exports included), CPCA via CnEVPost's monthly
          article, which carries a 2024-to-date month table.
europe    ACEA's monthly press-release PDF, "EU + EFTA + UK" manufacturer table:
          Tesla's month and the same month a year earlier. Months already read
          are kept; only missing ones are fetched.
tsla      TSLA last close and market cap (yfinance), when it is installed.
fleet, crash, books, stock: see tesla_more.py.

Global deliveries, FSD customers and the market notes are quarterly and hand-kept
in content/tesla.json.
"""
import datetime
import html
import io
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tesla_more  # noqa: E402
OUT = os.path.join(ROOT, "data", "tesla.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
RL = "https://robotaxilog.com/api/"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
ABBR = {m[:3].lower(): i for i, m in enumerate(MONTHS, 1)}


def get(url, timeout=40, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
        ctype = r.headers.get("Content-Type", "")
    return (b, ctype) if binary else b.decode("utf-8", "replace")


def text_of(raw):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t))


# ------------------------------------------------------------------ robotaxi
def counted(c):
    return not c.get("testVehicle") and c.get("service") not in ("not-in-service", "not-read")


def robotaxi(old):
    S = json.loads(get(RL + "summary"))
    C = json.loads(get(RL + "cars", timeout=60))
    cars = [c for c in C["cars"] if counted(c) and c.get("firstSeen")]
    day0 = min(c["firstSeen"] for c in cars)
    today = S["day"]
    d, end = datetime.date.fromisoformat(day0), datetime.date.fromisoformat(today)
    days, act, cyb = [], [], []
    while d <= end:
        k = d.isoformat()
        live = [c for c in cars if c["firstSeen"] <= k and (not c.get("deprecated") or (c.get("lastSeen") or c["firstSeen"]) >= k)]
        days.append(k)
        act.append(len(live))
        cyb.append(sum(1 for c in live if c.get("model") == "cybercab"))
        d += datetime.timedelta(days=1)
    F = S["fleet"]
    cities = []
    for st in F.get("byState", []):
        for c in st.get("cities", []):
            cities.append([c["city"], st["state"], c["active"], c["byModel"].get("cybercab", 0), c["byModel"].get("modelY", 0)])
    cities.sort(key=lambda r: -r[2])
    R, M, Q = S.get("registry") or {}, S.get("miles") or {}, S.get("quotes") or {}
    hh = Q.get("headToHead") or {}
    out = {
        "day": today, "at": S.get("at"),
        "active": F["active"], "cybercab": F["byModel"].get("cybercab", 0), "modelY": F["byModel"].get("modelY", 0),
        "everSpotted": F.get("everSpotted"), "retired": F.get("retired"), "newThisWeek": F.get("newThisWeek"),
        "states": [[s["state"], s["active"]] for s in F.get("byState", [])],
        "cities": cities,
        "registry": {"total": R.get("total"), "cybercab": R.get("cybercab"), "modelY": R.get("modelY"),
                     "texas": (R.get("texas") or {}).get("count"), "states": R.get("states"),
                     "lastChange": R.get("lastChange")},
        "miles": {"estimate": M.get("estimate"), "next": M.get("next"), "reported": (M.get("basis") or {}).get("miles"), "day": (M.get("basis") or {}).get("day"),
                  "pace": None},
        "fare": {"days": hh.get("days"), "robotaxi": hh.get("robotaxi"), "uber": hh.get("uber"), "uberName": hh.get("uberName")},
        "series": {"days": days, "active": act, "cybercab": cyb},
    }
    try:
        pts = json.loads(get(RL + "miles")).get("points") or []
        if pts:
            out["miles"]["pace"] = pts[-1].get("pace")
    except Exception as e:  # noqa: BLE001
        print(f"robotaxi miles pace: {e}")
    daily = dict((old or {}).get("daily", {}))
    daily[today] = {"active": out["active"], "cybercab": out["cybercab"], "registry": out["registry"]["total"],
                    "miles": out["miles"]["reported"]}
    out["daily"] = {k: daily[k] for k in sorted(daily)[-800:]}
    return out


# ------------------------------------------------------------------ china
def china(old):
    idx = get("https://cnevpost.com/tesla/")
    urls = sorted(set(re.findall(r"https://cnevpost.com/20\d\d/\d\d/\d\d/tesla-china-[a-z0-9-]*wholesale[a-z0-9-]*/", idx)))
    if not urls:
        raise RuntimeError("no wholesale article on the Tesla topic page")
    url = urls[-1]
    if old and old.get("url") == url and old.get("months"):
        return old
    t = text_of(get(url))
    m = re.search(r"Tesla China Monthly Sales \(Exports Included\) (\d{4}(?:-\d{4})?) Month ((?:\d{4} ?)+)(.*?)Source: CPCA", t)
    if not m:
        raise RuntimeError("month table not found in " + url)
    years = [int(y) for y in m.group(2).split()]
    vals = {}
    for mon in MONTHS:
        r = re.search(mon + r" ((?:[\d,]+ ?){1,%d})" % len(years), m.group(3))
        if not r:
            continue
        for y, v in zip(years, r.group(1).split()):
            vals[f"{y}-{MONTHS.index(mon) + 1:02d}"] = int(v.replace(",", ""))
    months = sorted(vals)
    prev = {k: v for k, v in zip((old or {}).get("months", []), (old or {}).get("wholesale", []))}
    prev.update(vals)
    months = sorted(prev)
    return {"url": url, "months": months, "wholesale": [prev[k] for k in months]}


# ------------------------------------------------------------------ europe
def acea_month(y, mo):
    import fitz  # PyMuPDF
    names = [f"Press_release_car_registrations_{MONTHS[mo - 1]}_{y}.pdf"]
    if mo == 6:
        names.append(f"Press_release_car_registrations_H1_{y}.pdf")
    if mo == 12:
        names.append(f"Press_release_car_registrations_full_year_{y}.pdf")
    for n in names:
        try:
            b, ctype = get("https://www.acea.auto/files/" + n, timeout=60, binary=True)
        except Exception:  # noqa: BLE001
            continue
        if not b.startswith(b"%PDF"):
            continue
        doc = fitz.open(stream=io.BytesIO(b), filetype="pdf")
        for page in doc:
            t = re.sub(r"\s+", " ", page.get_text())
            if "EU + EFTA + UK" not in t or "Tesla" not in t:
                continue
            r = re.search(r"Tesla ([\d.]+) ([\d.]+) ([\d,]+) ([\d,]+) ([+\-−–][\d.]+|n\.a\.) ([\d.]+) ([\d.]+) ([\d,]+) ([\d,]+)", t)
            if r:
                n_ = lambda s: int(s.replace(",", ""))
                return {"m": n_(r.group(3)), "m_prev": n_(r.group(4)), "ytd": n_(r.group(8)), "ytd_prev": n_(r.group(9)), "file": n}
    return None


def europe(old):
    cache = dict((old or {}).get("raw", {}))
    today = datetime.date.today()
    y, mo = 2025, 1
    fetched = 0
    while (y, mo) < (today.year, today.month):
        k = f"{y}-{mo:02d}"
        if k not in cache and fetched < 30:
            fetched += 1
            r = acea_month(y, mo)
            if r:
                cache[k] = r
                print(f"ACEA {k}: Tesla {r['m']:,} (year before {r['m_prev']:,})")
        mo += 1
        if mo == 13:
            y, mo = y + 1, 1
    # A month whose PDF is missing (July 2026 was never posted) is worked back
    # from the year-to-date totals either side of it, and marked derived.
    derived = []
    for k in sorted(cache):
        yy, mm = map(int, k.split("-"))
        if mm < 3:
            continue
        mid, prv = f"{yy}-{mm - 1:02d}", f"{yy}-{mm - 2:02d}"
        if mid not in cache and prv in cache:
            v = cache[k]["ytd"] - cache[k]["m"] - cache[prv]["ytd"]
            if v > 0:
                cache[mid] = {"m": v, "m_prev": None, "ytd": cache[prv]["ytd"] + v, "ytd_prev": None, "derived": True}
    derived = sorted(k for k, r in cache.items() if r.get("derived"))
    units = {}
    for k, r in sorted(cache.items()):
        units[k] = r["m"]
        yy, mm = k.split("-")
        if r.get("m_prev"):
            units.setdefault(f"{int(yy) - 1}-{mm}", r["m_prev"])
    months = sorted(units)
    last = max(cache) if cache else None
    return {"raw": cache, "months": months, "units": [units[k] for k in months], "last": last, "derived": derived,
            "ytd": cache[last]["ytd"] if last else None, "ytd_prev": cache[last]["ytd_prev"] if last else None}


# ------------------------------------------------------------------ tsla
def tsla(old):
    import yfinance as yf
    t = yf.Ticker("TSLA")
    h = t.history(period="2y", interval="1d", auto_adjust=False)
    if h.empty:
        raise RuntimeError("no TSLA history")
    closes = [(d.strftime("%Y-%m-%d"), round(float(c), 2)) for d, c in zip(h.index, h["Close"])]
    cap = None
    try:
        cap = float(t.fast_info["market_cap"])
    except Exception:  # noqa: BLE001
        pass
    wk = closes[::5]
    if wk[-1] != closes[-1]:
        wk.append(closes[-1])
    return {"date": closes[-1][0], "close": closes[-1][1], "mcap": cap,
            "y1": closes[-253][1] if len(closes) > 253 else closes[0][1], "weekly": wk}


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    new = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}
    for name, fn in (("robotaxi", robotaxi), ("china", china), ("europe", europe), ("tsla", tsla),
                     ("fleet", lambda o: tesla_more.fleet(o, counted)), ("crash", tesla_more.crash), ("books", tesla_more.books), ("stock", tesla_more.stock)):
        try:
            new[name] = fn(old.get(name))
            new[name].pop("stale", None)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::tesla {name} not refreshed: {e}")
            if old.get(name):
                new[name] = dict(old[name], stale=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(new, fh, ensure_ascii=False, separators=(",", ":"))
    R = new.get("robotaxi") or {}
    print(f"tesla: robotaxi {R.get('active')} active on {R.get('day')}, china to {(new.get('china') or {}).get('months', ['?'])[-1]}, "
          f"europe to {(new.get('europe') or {}).get('last')}, TSLA {(new.get('tsla') or {}).get('close')}")


if __name__ == "__main__":
    main()
