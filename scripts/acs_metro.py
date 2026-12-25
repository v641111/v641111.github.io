"""Income and property tax by metro area, from the Census Bureau's American Community Survey.

    python scripts/acs_metro.py [--force]

Writes data/metro_acs.json: {"y1": 2025, "y5": 2024, "m": {cbsa: [median household income,
median yearly property tax, median home value, survey year]}, "us": [...]}.

The one-year tables cover metros of 65,000 people and more; smaller ones come from the five-year
tables. Both are plain files on www2.census.gov and need no key. One-year tables come out each
September for the year before, five-year tables around the turn of the year, so gen_realestate.py
calls ensure(), which downloads only when a newer year should be out.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "metro_acs.json")
BASE = "https://www2.census.gov/programs-surveys/acs/summary_file/%d/table-based-SF/data/%s/acsdt%s%d-%s.dat"
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
TABLES = ("b19013", "b25103", "b25077")   # income, property tax paid, home value


def table(year, kind, name):
    url = BASE % (year, "1YRData" if kind == "1y" else "5YRData", kind, year, name)
    text = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read().decode("utf-8", "replace")
    out = {}
    for line in text.splitlines()[1:]:
        c = line.split("|", 2)
        m = re.match(r"310[A-Z]\d+US(\d{5})$", c[0])
        k = m[1] if m else "us" if c[0] == "0100000US" else None
        try:
            v = float(c[1])
        except (ValueError, IndexError):
            continue
        if k and v > 0:   # missing values are large negative numbers
            out[k] = round(v)
    return out


def due(today):
    return today.year - (1 if today.month >= 10 else 2), today.year - 2


def build(y1, y5):
    jobs = [(y, k, t) for y, k in ((y5, "5y"), (y1, "1y")) for t in TABLES]
    with cf.ThreadPoolExecutor(6) as ex:
        got = dict(zip(jobs, ex.map(lambda j: table(*j), jobs)))
    m = {}
    for y, k in ((y5, "5y"), (y1, "1y")):   # the newer one-year figure replaces the five-year one
        a, b, c = (got[(y, k, t)] for t in TABLES)
        for code in a.keys() & b.keys() & c.keys():
            m[code] = [a[code], b[code], c[code], y]
    if len(m) < 800 or "us" not in m:
        raise ValueError(f"only {len(m)} areas")
    return dict(y1=y1, y5=y5, us=m.pop("us"), m=dict(sorted(m.items())))


def ensure(force=False):
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else None
    y1, y5 = due(dt.date.today())
    if old and not force and old["y1"] >= y1 and old["y5"] >= y5:
        return old
    try:
        new = build(y1, y5)
    except Exception as e:  # noqa: BLE001 - not out yet or unreachable: last year's figures still serve
        print("ACS not refreshed:", repr(e)[:120])
        if old:
            return old
        raise
    json.dump(new, open(OUT, "w", encoding="utf-8", newline="\n"), separators=(",", ":"))
    return new


if __name__ == "__main__":
    d = ensure("--force" in sys.argv)
    print(f"{len(d['m'])} metros, one-year {d['y1']}, five-year {d['y5']}; US {d['us']}")
