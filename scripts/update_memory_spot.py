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

Contract prices, as a backup to the hand-kept rows: TrendForce's public price
pages show the DDR4 8Gb and NAND 128Gb MLC contract averages one month late
(paying members see the newest month). When both name a month after the last
one in the file, that month is appended and marked in "auto"; a value that is
null in the file is filled in. Hand-entered values are never overwritten.
The series is kept to the last 24 months.

The extra products of the ZX memory price index ("items" in the prices file)
follow the same rules: spot items take the last board print of each month,
recorded day by day under "items" in data/memory_spot.json; contract items
take TrendForce's public 2H table, filling nulls and new months only.
"""
import datetime
import html
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memory_tables as mt  # noqa: E402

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


TF = "https://www.trendforce.com/price/"
KEEP = 24
# index products: id -> item-name pattern on the DRAMeXchange board / TrendForce 2H contract tables
SPOT_RX = {"ddr5_16g_spot": r"^DDR5 16Gb? \(2Gx8\) 4800/5600$", "ddr4_16g_spot": r"^DDR4 16Gb \(2Gx8\) ?3200$",
           "gddr6_8g_spot": r"^GDDR6 8Gb$", "wafer_256_spot": r"^256Gb TLC$", "mlc_64g_spot": r"^MLC 64Gb 8GBx8$"}
CONTRACT_RX = {"ddr4_16g_contract": ("dram/dram_contract", r"^DDR4 16Gb 2Gx8$"),
               "ddr5_8gb_sodimm_contract": ("dram/dram_contract", r"^DDR5 8GB SO-DIMM$"),
               "nand_64_contract": ("flash/flash_contract", r"^NAND 64Gb 8Gx8 MLC$")}


def board_items(tabs):
    """{id: (date, value)} for the index's spot items found on the board."""
    out = {}
    for tb in tabs:
        if tb.get("half"):
            continue
        for name, v, _ in tb["rows"]:
            for k, rx in SPOT_RX.items():
                if k not in out and re.search(rx, name) and 0 < v < 100000:
                    out[k] = (tb["date"], v)
    return out


def tf_items():
    """{id: ('YYYY-MM', value)} from TrendForce's public 2H contract tables."""
    out, pages = {}, {}
    for k, (page, rx) in CONTRACT_RX.items():
        if page not in pages:
            pages[page] = mt.tables(fetch(TF + page))
        for tb in pages[page]:
            if tb.get("half") != "2H" or not tb.get("half_mon"):
                continue
            y = int(tb["date"][:4]) - (1 if tb["half_mon"] == 12 and tb["date"][5:7] == "01" else 0)
            for name, v, _ in tb["rows"]:
                if re.search(rx, name) and 0 < v < 100000:
                    out.setdefault(k, (f"{y}-{tb['half_mon']:02d}", v))
    return out


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (ZX Capital site build)"})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")


def contract(page, title, item):
    """(month 'YYYY-MM', average) from a TrendForce contract table, or None.

    Only the second-half ("2H") table is taken: that is the month's final
    figure, the one the press reports; a "1H" table is a mid-month reading.
    """
    t = text_of(fetch(TF + page))
    h = re.search(re.escape(title) + r"[^(]{0,20}\((1H|2H) ([A-Z][a-z]{2})\.?\)", t)
    if not h or h.group(1) != "2H":
        return None
    s = t[h.start():h.start() + 1500]
    d = re.search(r"Last Update (\d{4})-(\d{2})-\d{2}", s)
    m = re.search(re.escape(item) + NUM * 3, s)
    if not d or not m:
        return None
    mon, y = MON[h.group(2)], int(d.group(1))
    if mon == 12 and d.group(2) == "01":
        y -= 1  # a December table posted in January
    v = float(m.group(3))
    return (f"{y}-{mon:02d}", v) if 0 < v < 1000 else None


def next_month(ym):
    y, m = int(ym[:4]), int(ym[5:])
    return f"{y + m // 12}-{m % 12 + 1:02d}"


def update_contracts(M, H):
    try:
        dr = contract("dram/dram_contract", "DRAM Contract Price", "DDR4 8Gb 1Gx8")
        na = contract("flash/flash_contract", "NAND Flash Contract Price in Memory Card/UFD", "NAND 128Gb 16Gx8 MLC")
    except Exception as e:  # noqa: BLE001
        print(f"::warning::contract backup skipped: fetch failed ({e})")
        return
    if not dr or not na:
        print("::warning::contract backup skipped: TrendForce tables did not parse")
        return
    print(f"TrendForce public contract: DDR4 8Gb {dr}, NAND 128Gb MLC {na}")
    try:
        ti = tf_items()
    except Exception as e:  # noqa: BLE001
        print(f"::warning::index contract items skipped ({e})")
        ti = {}
    auto = M.setdefault("auto", [])
    ms = M["months"]
    items = M.get("items", {})
    for k, (ym, v) in ti.items():
        if k in items and ym in ms and items[k]["values"][ms.index(ym)] is None:
            items[k]["values"][ms.index(ym)] = v
            auto.append(f"{ym}:{k}")
    for (ym, v), key in ((dr, "dram_contract"), (na, "nand_contract")):
        if ym in ms and M[key][ms.index(ym)] is None:
            M[key][ms.index(ym)] = v
            auto.append(f"{ym}:{key}")
    # a new month only when both series have it, so the newest row is never half empty
    if dr[0] == na[0] and dr[0] > ms[-1]:
        while ms[-1] < dr[0]:
            ym = next_month(ms[-1])
            ms.append(ym)
            new = ym == dr[0]
            M["dram_contract"].append(dr[1] if new else None)
            M["nand_contract"].append(na[1] if new else None)
            days = sorted(d for d in H.get("days", {}) if d[:7] == ym)
            M["dram_spot"].append(H["days"][days[-1]].get("DDR4 8Gb (1Gx8) 3200") if days else None)
            if "nand_spot" in M:
                wds = sorted(d for d in H.get("wafer", {}) if d[:7] == ym)
                M["nand_spot"].append(H["wafer"][wds[-1]].get("512Gb TLC") if wds else None)
            for k, it in items.items():
                if k in CONTRACT_RX:
                    v = ti[k][1] if k in ti and ti[k][0] == ym else None
                    if v is not None:
                        auto.append(f"{ym}:{k}")
                else:
                    ids = sorted(d for d, r in H.get("items", {}).items() if d[:7] == ym and k in r)
                    v = H["items"][ids[-1]][k] if ids else None
                it["values"].append(v)
            if new:
                auto += [f"{ym}:dram_contract", f"{ym}:nand_contract"]
            print(f"appended {ym} from TrendForce's public page")
    cut = max(0, len(ms) - KEEP)
    if cut:
        for k in ("months", "dram_contract", "dram_spot", "nand_contract", "nand_spot"):
            if k not in M:
                continue
            M[k] = M[k][cut:]
        for it in items.values():
            it["values"] = it["values"][cut:]
    M["auto"] = sorted({a for a in auto if a[:7] >= M["months"][0]})


def main():
    try:
        raw = fetch(URL)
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
        # month-end NAND spot (512Gb TLC wafer), same rule as DRAM below
        if wd[:7] in M["months"] and "nand_spot" in M:
            M["nand_spot"][M["months"].index(wd[:7])] = next(v for n, v, _ in wafer if n == "512Gb TLC")
    # the month-end spot point, once that month's contract price is in
    avg8 = next(v for n, v, _ in dram if n == "DDR4 8Gb (1Gx8) 3200")
    if dd[:7] in M["months"]:
        M["dram_spot"][M["months"].index(dd[:7])] = avg8
    H = json.load(open(HIST, encoding="utf-8")) if os.path.exists(HIST) else {"_doc": "DRAMeXchange spot session averages by quote date (Taipei): days = DRAM $ per chip, wafer = NAND wafers.", "days": {}, "wafer": {}}
    H["days"][dd] = {n: v for n, v, _ in dram}
    H["days"] = dict(sorted(H["days"].items()))
    if wafer and wd:
        H.setdefault("wafer", {})[wd] = {n: v for n, v, _ in wafer}
        H["wafer"] = dict(sorted(H["wafer"].items()))
    try:
        tabs = mt.tables(raw)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::board tables did not parse ({e})")
        tabs = []
    for k, (d, v) in board_items(tabs).items():
        H.setdefault("items", {}).setdefault(d, {})[k] = v
        if k in M.get("items", {}) and d[:7] in M["months"]:
            M["items"][k]["values"][M["months"].index(d[:7])] = v
    if "items" in H:
        H["items"] = dict(sorted(H["items"].items()))
    update_contracts(M, H)
    M["updated"] = datetime.date.today().isoformat()
    with open(PRICES, "w", encoding="utf-8") as fh:
        json.dump(M, fh, ensure_ascii=False, indent=1)
        fh.write("\n")

    with open(HIST, "w", encoding="utf-8") as fh:
        json.dump(H, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"memory spot {dd}: " + ", ".join(f"{n} {v}" for n, v, _ in dram) + (f" | wafer {wd}" if wafer else ""))


if __name__ == "__main__":
    main()
