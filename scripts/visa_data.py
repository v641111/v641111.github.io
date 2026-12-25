# -*- coding: utf-8 -*-
"""Green card dates: adds the newest State Department Visa Bulletin to data/visa.json.

    python scripts/visa_data.py              looks for the bulletins after the last one held
    python scripts/visa_data.py rebuild DIR  starts over from a folder of PDFs named YYYY-MM.pdf

The bulletin web page turns scripts away, the PDF of the same bulletin does not. A bulletin
comes out around the middle of the month before. Only complete charts are accepted.

hist[chart][category][area] lists [month number, value] for every change, months counted from
2015-10, when the second chart (dates for filing) began. Values: a date, "C" current, "U" unavailable.

Forecast: distance to go divided by the average speed since 2015-10, times a correction. The
correction comes from replaying the same rule at every past month: q holds the 20th, 50th and
80th percentile of actual wait / plain estimate, for short, middling and long distances. Waits
that have not ended yet are counted as such (Kaplan-Meier), not dropped.
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import visa_parse  # noqa: E402
OUT = os.path.join(ROOT, "data", "visa.json")
UA = "static-site-build/1.0 (python-urllib)"
PDF = "https://travel.state.gov/content/dam/visas/Bulletins/visabulletin_{}.pdf"
USCIS = ("https://www.uscis.gov/green-card/green-card-processes-and-procedures/visa-availability-priority-dates/"
         "adjustment-of-status-filing-charts-from-the-visa-bulletin")
MONTHS = "January February March April May June July August September October November December".split()
CATS = ["EB1", "EB2", "EB3", "EW", "EB4", "EB5", "EB5R", "EB5H", "EB5I", "F1", "F2A", "F2B", "F3", "F4"]
MUST = [c for c in CATS if c not in ("EB5R", "EB5H", "EB5I")]      # set-asides exist since 2022
AREAS = ["CN", "IN", "MX", "PH", "ROW"]
DAY = 30.4375
GAPS = {"4": (3, 4, 5, 6), "18": (12, 18, 24), "48": (36, 48, 60)}      # months to go, by the bucket's centre
GROUPS = {"CN": lambda c, a: c in ("EB1", "EB2", "EB3", "EW") and a == "CN", "IN": lambda c, a: c in ("EB1", "EB2", "EB3", "EW") and a == "IN",
          "EB": lambda c, a: c[:2] in ("EB", "EW") and c not in ("EB5R", "EB5H", "EB5I"), "F": lambda c, a: c[0] == "F"}


def label(i):
    y, m = divmod(2015 * 12 + 9 + i, 12)
    return f"{y}-{m + 1:02}"


def number(ym):
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1 - (2015 * 12 + 9)


def get(url):
    """(status, body). Both sites now and then refuse a request that follows another closely, hence the pause."""
    time.sleep(2)
    r = subprocess.run(["curl", "-sL", "-m", "30", "-A", UA, "-w", "%{http_code}", url], capture_output=True, check=True).stdout
    return int(r[-3:]), r[:-3]


def fetch(ym):
    n = MONTHS[int(ym[5:]) - 1] + ym[:4]
    for t in (n, n + "_vF", "%20" + n, n.lower()):         # the file name is not always spelled the same
        code, b = get(PDF.format(t))
        if b[:4] == b"%PDF":
            return b
        if code != 404:
            raise OSError(f"answered {code}")
    return None


def warns(b):
    """The bulletin says dates moved up because fewer visas are being issued, and may go back."""
    import fitz
    t = re.sub(r"\s+", " ", " ".join(p.get_text() for p in fitz.open(stream=b, filetype="pdf")))
    return bool(re.search(r"issuance rates have decreased", t) and re.search(r"retrogression may be necessary", t))


def complete(r):
    return all(set(r[k].get(c, {})) >= set(AREAS) for k in r for c in MUST)


def add(d, ym, r):
    i = number(ym)
    for k in ("FA", "DF"):
        for c in CATS:
            for a in AREAS:
                v = r[k].get(c, {}).get(a)
                h = d["hist"][k].setdefault(c, {}).setdefault(a, [])
                if v and (not h or h[-1][1] != v):
                    h.append([i, v])
    d["last"] = ym


def series(h, n):
    """Position of the cut-off at every month, in months; None before the first value. Current = the month itself."""
    start = dt.date(2015, 10, 1).toordinal() / DAY
    out, cur, j, pos = [], [], 0, None
    val = None
    for i in range(n):
        while j < len(h) and h[j][0] <= i:
            val = h[j][1]
            j += 1
        if val == "C":
            pos = start + i
        elif val and val != "U":
            pos = dt.date.fromisoformat(val).toordinal() / DAY
        out.append(pos)
        cur.append(val == "C")
    return out, cur


def quantiles(rows, qs):
    rows, n, s, out = sorted(rows), len(rows), 1.0, []
    qs = list(qs)
    for i, (r, open_) in enumerate(rows):
        if not open_:
            s *= 1 - 1 / (n - i)
        while qs and 1 - s >= qs[0]:
            out.append(r)
            qs.pop(0)
    return out + [None] * len(qs)


def calibrate(d):
    n = number(d["last"]) + 1
    start = dt.date(2015, 10, 1).toordinal() / DAY
    S = {(k, c, a): series(h, n) for k in d["hist"] for c, x in d["hist"][k].items() for a, h in x.items()}
    q = {}
    for g, ok in GROUPS.items():
        q[g] = {}
        for b, gaps in GAPS.items():
            rows = []
            for (k, c, a), (v, cur) in S.items():
                if not ok(c, a) or v[0] is None and all(x is None for x in v):
                    continue
                f = next(i for i, x in enumerate(v) if x is not None)
                for i in range(f + 36, n - 6, 3):
                    if cur[i]:
                        continue
                    speed = max((v[i] - v[f]) / (i - f), .08)
                    for gap in gaps:
                        if v[i] + gap > start + i:           # nobody has that priority date yet
                            continue
                        hit = next((j for j in range(i + 1, n) if v[j] > v[i] + gap), None)
                        rows.append((((hit or n - 1) - i) / (gap / speed), hit is None))
            q[g][b] = [round(x, 2) if x else None for x in quantiles(rows, (.2, .5, .8))] + [len(rows)]
    d["q"] = q


def uscis(d):
    """Which chart USCIS takes I-485s by, per month: {"2027-01": ["DF", "DF"]} for family, employment."""
    code, b = get(USCIS)
    if code != 200:
        raise OSError(f"answered {code}")
    page = b.decode("utf-8", "replace")
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|&nbsp;", " ", page))
    for i, kind in enumerate(("family-sponsored", "employment-based")):
        for chart, m, y in re.findall(rf"all {kind} preference categories, you must use the\s+(Dates for Filing|Final Action Dates) chart in the "
                                      rf"Department of State Visa Bulletin for (\w+) (\d{{4}})", t, re.I):
            ym = f"{y}-{MONTHS.index(m.capitalize()) + 1:02}"
            d["use"].setdefault(ym, ["", ""])[i] = "DF" if chart.lower().startswith("dates") else "FA"
    d["use"] = dict(sorted(d["use"].items())[-6:])


def main():
    if sys.argv[1:2] == ["rebuild"]:
        d = {"last": "", "hist": {"FA": {}, "DF": {}}, "use": {}}
        have = []
        for f in sorted(glob.glob(os.path.join(sys.argv[2], "20*.pdf"))):
            b, ym = open(f, "rb").read(), os.path.basename(f)[:7]
            r = visa_parse.parse(b)
            assert complete(r), f
            add(d, ym, r)
            d["warn"] = warns(b)
            have.append(ym)
        d["miss"] = [label(i) for i in range(number(have[-1])) if label(i) not in have]
        was = None
    else:
        d = json.load(open(OUT, encoding="utf-8"))
        was = json.dumps([d["last"], d["use"]])
        for i in range(number(d["last"]) + 1, number(dt.date.today().isoformat()) + 2):
            try:
                b = fetch(label(i))
            except Exception as e:  # noqa: BLE001
                print(f"::warning::visa bulletin {label(i)}: {str(e)[:80]}")
                break
            if not b:
                break
            r = visa_parse.parse(b)
            if not complete(r):
                print(f"::warning::visa bulletin {label(i)}: charts not read completely, not used")
                break
            add(d, label(i), r)
            d["warn"] = warns(b)
            print("added", label(i))
    try:
        uscis(d)
    except Exception as e:  # noqa: BLE001
        print(f"  USCIS page: {str(e)[:80]}")
    if d["last"] < dt.date.today().isoformat()[:7]:
        print(f"::warning::visa bulletin stuck at {d['last']}")
    if d["last"] not in d["use"]:
        print(f"  USCIS has not said which chart it uses for {d['last']}")
    if json.dumps([d["last"], d["use"]]) == was:
        print("nothing new, still", d["last"])
        return
    calibrate(d)
    d["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print("bulletin", d["last"], "chart in use", d["use"].get(d["last"]))


if __name__ == "__main__":
    main()
