"""Pull today's memory spot prices from the DRAMeXchange home page.

    python scripts/update_memory_spot.py

Writes the latest quotes into content/memory_prices.json (spot_now) and adds
one row per update day to data/memory_spot.json, the daily history that
/industry/memory/ charts. If the month of the quote is already in the monthly
series (its contract price is in), that month's spot value is set too, so the
last run of a month leaves the month-end reading there.

DRAMeXchange publishes DRAM spot around 18:10 Taipei time on trading days.
Flash and wafer tables lag on the free page, so they carry their own date.
On any fetch or parse problem it leaves the files alone and exits 0 with a
warning, so a bad day never blanks the page.
"""
import datetime
import html
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICES = os.path.join(ROOT, "content", "memory_prices.json")
HIST = os.path.join(ROOT, "data", "memory_spot.json")
URL = "https://www.dramexchange.com/"

DRAM = ["DDR5 16Gb (2Gx8) 4800/5600", "DDR4 16Gb (2Gx8) 3200", "DDR4 8Gb (1Gx8) 3200", "DDR4 8Gb (1Gx8) eTT"]
WAFER = ["512Gb TLC", "256Gb TLC", "128Gb TLC"]
NUM = r"\s+([\d.]+)"
MON = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def warn(msg):
    print(f"::warning::memory spot not refreshed: {msg}")
    sys.exit(0)


def text_of(raw):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t))


def section(t, title, nxt):
    """Text of one price table, from its title to the next table's title."""
    i = t.find(title + " Last Update")
    if i < 0:
        return None, None
    j = t.find(nxt, i + len(title)) if nxt else -1
    s = t[i:j if j > 0 else i + 4000]
    m = re.search(r"Last Update:\s*([A-Z][a-z]{2})\.(\d{1,2}) (\d{4})", s)
    d = datetime.date(int(m.group(3)), MON[m.group(1)], int(m.group(2))).isoformat() if m else None
    return s, d


def rows(s, names):
    out = []
    for n in names:
        # daily/weekly high, low, session high, low, session average, change %
        m = re.search(re.escape(n) + NUM * 5 + r"\s+(-?[\d.]+)\s*%", s)
        if not m:
            return None
        avg, chg = float(m.group(5)), float(m.group(6))
        if not (0 < avg < 10000) or abs(chg) > 60:
            return None
        out.append([n, avg, chg])
    return out


def main():
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (ZX Capital site build)"})
        raw = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        warn(f"fetch failed ({e})")
    t = text_of(raw)
    ds, dd = section(t, "DRAM Spot Price", "Module Spot Price")
    ws, wd = section(t, "Wafer Spot Price", "eMMC Spot Price")
    if not ds or not dd:
        warn("DRAM spot table not found")
    dram = rows(ds, DRAM)
    if not dram:
        warn("DRAM spot rows did not parse")
    wafer = rows(ws, WAFER) if ws else None

    M = json.load(open(PRICES, encoding="utf-8"))
    S = M["spot_now"]
    S["date"], S["rows"] = dd, dram
    if wafer and wd:
        S["wafer_date"], S["wafer"] = wd, wafer
    # the month-end spot point, once that month's contract price is in
    avg8 = next(v for n, v, _ in dram if n == "DDR4 8Gb (1Gx8) 3200")
    if dd[:7] in M["months"]:
        M["dram_spot"][M["months"].index(dd[:7])] = avg8
    M["updated"] = datetime.date.today().isoformat()
    with open(PRICES, "w", encoding="utf-8") as fh:
        json.dump(M, fh, ensure_ascii=False, indent=1)
        fh.write("\n")

    H = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else {"_doc": "DRAMeXchange daily DRAM spot session averages, $ per chip, by quote date (Taipei).", "days": {}}
    H["days"][dd] = {n: v for n, v, _ in dram}
    H["days"] = dict(sorted(H["days"].items()))
    with open(HIST, "w", encoding="utf-8") as fh:
        json.dump(H, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"memory spot {dd}: " + ", ".join(f"{n} {v}" for n, v, _ in dram) + (f" | wafer {wd}" if wafer else ""))


if __name__ == "__main__":
    main()
