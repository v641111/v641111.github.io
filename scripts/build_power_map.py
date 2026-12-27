# -*- coding: utf-8 -*-
"""One-off: the simplified US map used by /industry/power/ -> data/power_states.json and data/power_plants.json.

    python scripts/build_power_map.py path/to/egrid2023_data_rev2.xlsx

State outlines come from assets/us-counties-10m.json, power plants and each state's generation from the EPA's eGRID
workbook (public domain). Run again when a newer eGRID is out; nothing here changes day to day, so it is not in any workflow.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = 960
FUEL = {"GAS": 0, "COAL": 1, "NUCLEAR": 2, "HYDRO": 3, "WIND": 4, "SOLAR": 5}  # everything else is 6
MIN_MW = 100


def albers(lon, lat, p1, p2, lat0, lon0):
    r = math.radians
    n = (math.sin(r(p1)) + math.sin(r(p2))) / 2
    c = math.cos(r(p1)) ** 2 + 2 * n * math.sin(r(p1))
    rho = lambda a: math.sqrt(c - 2 * n * math.sin(r(a))) / n  # noqa: E731
    dl = (lon - lon0 + 540) % 360 - 180
    t = n * r(dl)
    return rho(lat) * math.sin(t), rho(lat0) - rho(lat) * math.cos(t)


def xy(lon, lat):
    """Albers USA on a 960 x 600 sheet, Alaska and Hawaii in the lower left. gen_industry_power.py imports it."""
    if lat > 50 and (lon < -125 or lon > 170):
        x, y = albers(lon, lat, 55, 65, 50, -154)
        return 125 + x * 350, 590 - y * 350
    if lat < 25 and lon < -140:
        x, y = albers(lon, lat, 8, 18, 20.5, -157.5)
        return 292 + x * 1000, 560 - y * 1000
    x, y = albers(lon, lat, 29.5, 45.5, 38, -96)
    return 480 + x * 1200, 290 - y * 1200


def simplify(P, tol):
    if len(P) < 3:
        return P
    (x0, y0), (x1, y1) = P[0], P[-1]
    d = math.hypot(x1 - x0, y1 - y0)
    best, k = 0, 0
    for i in range(1, len(P) - 1):
        x, y = P[i]
        e = abs((y1 - y0) * x - (x1 - x0) * y + x1 * y0 - y1 * x0) / d if d > 1e-9 else math.hypot(x - x0, y - y0)
        if e > best:
            best, k = e, i
    return simplify(P[:k + 1], tol)[:-1] + simplify(P[k:], tol) if best > tol else [P[0], P[-1]]


def states(fips):
    t = json.load(open(os.path.join(ROOT, "assets", "us-counties-10m.json"), encoding="utf-8"))
    s, tr = t["transform"]["scale"], t["transform"]["translate"]
    A = []
    for a in t["arcs"]:
        x = y = 0
        L = []
        for p in a:
            x += p[0]
            y += p[1]
            L.append(xy(x * s[0] + tr[0], y * s[1] + tr[1]))
        A.append(simplify(L, .45))
    out = {}
    for g in t["objects"]["states"]["geometries"]:
        c = fips.get(str(g["id"]).zfill(2))
        if not c:
            continue
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        d, big = "", (0, None)
        for poly in polys:
            for ring in poly:
                P = []
                for i in ring:
                    a = A[~i][::-1] if i < 0 else A[i]
                    P += a[1:] if P else a
                area = sum(P[k][0] * P[(k + 1) % len(P)][1] - P[(k + 1) % len(P)][0] * P[k][1] for k in range(len(P))) / 2
                if abs(area) < 3 and c not in ("DC", "RI", "HI"):
                    continue
                if abs(area) > abs(big[0]):
                    cx = sum((P[k][0] + P[(k + 1) % len(P)][0]) * (P[k][0] * P[(k + 1) % len(P)][1] - P[(k + 1) % len(P)][0] * P[k][1]) for k in range(len(P))) / 6 / area
                    cy = sum((P[k][1] + P[(k + 1) % len(P)][1]) * (P[k][0] * P[(k + 1) % len(P)][1] - P[(k + 1) % len(P)][0] * P[k][1]) for k in range(len(P))) / 6 / area
                    big = (area, [round(cx), round(cy)])
                d += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in P) + "Z"
        out[c] = [d.replace(".0 ", " ").replace(".0L", "L").replace(".0Z", "Z"), big[1]]
    return out


def main():
    import openpyxl      # here, not above: the build machine imports this file for xy() and has no openpyxl
    wb = openpyxl.load_workbook(sys.argv[1], read_only=True)
    num = lambda v: float(v) if isinstance(v, (int, float)) else 0.0  # noqa: E731
    it = wb["ST23"].iter_rows(values_only=True)
    next(it)
    h = {k: i for i, k in enumerate(next(it))}
    fips, mix = {}, {}
    for r in it:
        c = r[h["PSTATABB"]]
        if c == "PR":
            continue
        fips[str(r[h["FIPSST"]]).zfill(2)] = c
        v = [num(r[h["STGENA" + k]]) for k in ("GS", "CL", "NC", "HY", "WI", "SO")]
        tot = num(r[h["STNGENAN"]])
        mix[c] = [round(tot / 1e6, 2)] + [round(max(0, x) / tot * 100, 1) for x in v]
    it = wb["PLNT23"].iter_rows(values_only=True)
    next(it)
    h = {k: i for i, k in enumerate(next(it))}
    P, use = [], {}
    for r in it:
        mw = num(r[h["NAMEPCAP"]])
        if mw and r[h["PSTATABB"]] != "PR":  # how hard each kind of plant really ran that year
            u = use.setdefault(FUEL.get(r[h["PLFUELCT"]], 6), [0, 0])
            u[0] += mw
            u[1] += num(r[h["PLNGENAN"]])
        if mw < MIN_MW or r[h["PSTATABB"]] == "PR" or not r[h["LAT"]]:
            continue
        x, y = xy(num(r[h["LON"]]), num(r[h["LAT"]]))
        P.append([round(x), round(y), round(mw), FUEL.get(r[h["PLFUELCT"]], 6), str(r[h["PNAME"]]).strip(), r[h["PSTATABB"]]])
    P.sort(key=lambda p: -p[2])
    S = states(fips)
    cf = [round(use[k][1] / use[k][0] / 8760 * 100, 1) for k in range(6)]
    for name, o in (("power_states", dict(year=2023, states=S, mix=mix, cf=cf)), ("power_plants", P)):
        f = os.path.join(ROOT, "data", name + ".json")
        with open(f, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(o, fh, ensure_ascii=False, separators=(",", ":"))
        print(name, os.path.getsize(f) // 1024, "KB")
    print(len(S), "states;", len(P), "plants", sum(p[2] for p in P) // 1000, "GW; capacity factors", cf)


if __name__ == "__main__":
    main()
