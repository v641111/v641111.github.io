# -*- coding: utf-8 -*-
"""Facts for the city pages (/realestate/metros/<slug>/): people, jobs, output, schools, weather and the ZIP code maps.

    python scripts/city_data.py RAW_DIR          # by hand, once a year when the Census Bureau's five-year tables come out

RAW_DIR holds the downloads listed in SOURCES plus the ACS tables, which --acs fetches. Writes data/cities.json (read
by gen_city.py) and assets/metro/geo/<slug>.json (the map: ZIP code outlines with income, degree and Chinese share;
listing prices are added by the page, so these files change once a year). Standard library and openpyxl.
"""
import collections
import concurrent.futures as cf
import csv
import io
import json
import math
import os
import re
import struct
import sys
import tarfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
SOURCES = {
    "zcta.zip": "https://www2.census.gov/geo/tiger/GENZ2020/shp/cb_2020_us_zcta520_500k.zip",
    "zcta_county.txt": "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_county20_natl.txt",
    "cbsa.xlsx": "https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx",
    "cbp.zip": "https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23msa.zip",
    "cbpus.zip": "https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23us.zip",
    "gdp.zip": "https://apps.bea.gov/regional/zip/CAGDP2.zip",
    "normals.tgz": "https://www.ncei.noaa.gov/data/normals-monthly/1991-2020/archive/us-climate-normals_1991-2020_v1.0.1_monthly_multivariate_by-station_c20230404.tar.gz",
    "hd.zip": "https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip",
    "efd.zip": "https://nces.ed.gov/ipeds/datacenter/data/EFFY2024.zip"}
ACS = "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-%s.dat"
E = lambda a, b=None: ["E%03d" % i for i in range(a, (b or a) + 1)]  # noqa: E731
TABLES = {"b19013": E(1), "b01003": E(1), "b15003": E(1) + E(22, 25), "b05002": E(1) + E(13), "b08301": E(1) + E(10) + E(19) + E(21),
          "b01002": E(1), "b25003": E(1) + E(3), "c24030": E(1, 55), "b02015": E(1, 2), "b08303": E(1, 13)}
# farming & mining, building, making, wholesale, retail, transport & power, information, finance & property, professional, education & health, leisure, other, government: men's line in C24030 (the women's line is 27 further down)
SECT = (3, 6, 7, 8, 9, 10, 13, 14, 17, 21, 24, 27, 28)
SIZE = 1000


def acs(raw):
    def one(t):
        r, out, hd = urllib.request.urlopen(urllib.request.Request(ACS % t, headers=UA), timeout=110), {}, None
        for ln in r:
            ln = ln.decode("utf-8", "replace").rstrip("\n")
            if hd is None:
                hd = ln.split("|")
                keep = [hd.index(f"{t.upper()}_{c}") for c in TABLES[t]]
                continue
            k = ln[:ln.index("|")]
            if k.startswith(("860Z200US", "310M", "160")) and (k[0] != "1" or t in ("b01003", "b02015")) or k == "0100000US":
                c = ln.split("|")
                out[k] = [c[i] for i in keep]
        json.dump(out, open(os.path.join(raw, f"acs-{t}.json"), "w"))
        return t, len(out)
    with cf.ThreadPoolExecutor(5) as ex:
        for x in ex.map(one, TABLES):
            print(*x)


def f(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if v < 0 else v


def sheet(path):
    import openpyxl
    for r in openpyxl.load_workbook(path, read_only=True).active.iter_rows(min_row=4, values_only=True):
        if r[0] and r[9]:
            yield str(r[0]), r[4 - 1], f"{r[9]}{r[10]}", r[11]


# ---------------------------------------------------------------- outlines
def shapes(path):
    """{ZCTA: (bbox, rings)} from the zipped shapefile"""
    z = zipfile.ZipFile(path)
    n = next(x for x in z.namelist() if x.endswith(".shp"))
    b, d = z.read(n), z.read(n[:-3] + "dbf")
    cnt, hl, rl = struct.unpack("<IHH", d[4:12])
    codes = [d[hl + i * rl + 1:hl + i * rl + 6].decode() for i in range(cnt)]
    out, o, i = {}, 100, 0
    while o < len(b):
        ln = struct.unpack(">i", b[o + 4:o + 8])[0] * 2
        c = b[o + 8:o + 8 + ln]
        if struct.unpack("<i", c[:4])[0] == 5:
            bb = struct.unpack("<4d", c[4:36])
            np_, nt = struct.unpack("<2i", c[36:44])
            ps = list(struct.unpack(f"<{np_}i", c[44:44 + 4 * np_])) + [nt]
            xy = struct.unpack(f"<{2 * nt}d", c[44 + 4 * np_:44 + 4 * np_ + 16 * nt])
            out[codes[i]] = bb, [[(xy[2 * j], xy[2 * j + 1]) for j in range(ps[k], ps[k + 1])] for k in range(np_)]
        o += 8 + ln
        i += 1
    return out


def clip(p, lo, hi):
    for ax, v, s in ((0, lo, 1), (0, hi, -1), (1, lo, 1), (1, hi, -1)):
        q = []
        for i, b in enumerate(p):
            a = p[i - 1]
            ia, ib = (a[ax] - v) * s >= 0, (b[ax] - v) * s >= 0
            if ia != ib:
                t = (v - a[ax]) / (b[ax] - a[ax])
                q.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            if ib:
                q.append(b)
        p = q
        if not p:
            return p
    return p


def simplify(p, tol):
    """Douglas-Peucker on a closed ring"""
    if len(p) < 5:
        return p
    far = max(range(len(p)), key=lambda i: (p[i][0] - p[0][0]) ** 2 + (p[i][1] - p[0][1]) ** 2)
    keep, st = {0, far, len(p) - 1}, [(0, far), (far, len(p) - 1)]
    while st:
        a, b = st.pop()
        (x1, y1), (x2, y2) = p[a], p[b]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        m, k = 0, -1
        for i in range(a + 1, b):
            x, y = p[i]
            e = abs(dy * (x - x1) - dx * (y - y1)) / L if L else math.hypot(x - x1, y - y1)
            if e > m:
                m, k = e, i
        if m > tol:
            keep.add(k)
            st += [(a, k), (k, b)]
    return [p[i] for i in sorted(keep)]


def path(rings, X, Y, tol):
    s = ""
    for r in rings:
        q = clip([(X(a), Y(b)) for a, b in r], -30, SIZE + 30)
        if len(q) < 4:
            continue
        q = simplify(q, tol)
        t, last = [], None
        for x, y in q:
            v = (round(x), round(y))
            if v != last:
                t.append(v)
                last = v
        if len(t) < 4 or abs(sum(t[i - 1][0] * t[i][1] - t[i][0] * t[i - 1][1] for i in range(len(t)))) < 30:
            continue
        s += f"M{t[0][0]} {t[0][1]}l" + " ".join(f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(t, t[1:])).replace(" -", "-") + "z"
    return s


# ---------------------------------------------------------------- weather
def stations(p):
    out = []
    t = tarfile.open(p)
    for m in t:
        n = m.name.split("/")[-1]
        if not n.endswith(".csv"):
            continue
        rs = list(csv.DictReader(io.TextIOWrapper(t.extractfile(m), encoding="utf-8")))
        g = lambda k: [f1(r.get(k)) for r in rs]  # noqa: E731
        hi, lo, pr, sn = g("MLY-TMAX-NORMAL"), g("MLY-TMIN-NORMAL"), g("MLY-PRCP-NORMAL"), g("MLY-SNOW-NORMAL")
        if len(rs) == 12 and None not in hi + lo:
            out.append((float(rs[0]["LATITUDE"]), float(rs[0]["LONGITUDE"]), n[:-4], rs[0]["NAME"], hi, lo, None if None in pr else round(sum(pr), 1), None if None in sn else round(sum(sn), 1)))
    return out


def f1(v):
    try:
        v = float(v)
        return None if v < -900 else v
    except (TypeError, ValueError):
        return None


def km(a, b, c, d):
    return math.hypot((a - c) * 111.2, (b - d) * 111.2 * math.cos(math.radians((a + c) / 2)))


def build(raw):
    R = lambda n: os.path.join(raw, n)  # noqa: E731
    A = {t: json.load(open(R(f"acs-{t}.json"))) for t in TABLES}
    re_ = json.load(open(os.path.join(ROOT, "data", "realestate.json"), encoding="utf-8"))
    cs = {c[0]: c for c in json.load(open(os.path.join(ROOT, "data", "re-cities.json"), encoding="utf-8"))["r"]}
    zp = json.load(open(os.path.join(ROOT, "data", "re-zip.json"), encoding="utf-8"))
    metros = re_["metros"]
    g310 = {re.search(r"US(\d{5})$", k)[1]: k for k in A["b01003"] if k.startswith("310M")}
    # counties
    cty, names = {}, {}
    for code, title, fips, ctr in sheet(R("cbsa.xlsx")):
        cty[fips] = code
        names[code] = title
    zc, best = {}, {}
    for r in csv.DictReader(open(R("zcta_county.txt"), encoding="utf-8-sig"), delimiter="|"):
        z, a = r["GEOID_ZCTA5_20"], int(r["AREALAND_PART"] or 0)
        if z and a > best.get(z, -1):
            best[z], zc[z] = a, r["GEOID_COUNTY_20"]
    print("metros", len(metros), "in ACS", sum(m[0] in g310 for m in metros), "in delineation", sum(m[0] in names for m in metros))
    # Connecticut: the 2023 metros are built from planning regions, the ZIP file still has counties
    ct = {"09001": "14860", "09003": "25540", "09007": "25540", "09013": "25540", "09009": "35300", "09011": "35980", "09005": "45860", "09015": "39480"}
    of = lambda z: cty.get(zc.get(z)) or ct.get(zc.get(z))  # noqa: E731
    # ---- business
    us = {}
    for r in csv.DictReader(io.TextIOWrapper(zipfile.ZipFile(R("cbpus.zip")).open("cbp23us.txt"))):
        if r["lfo"] == "-" and re.fullmatch(r"------|\d{4}//", r["naics"]):
            us[r["naics"][:4]] = int(r["emp"])
    biz = collections.defaultdict(dict)
    for r in csv.DictReader(io.TextIOWrapper(zipfile.ZipFile(R("cbp.zip")).open("cbp23msa.txt"))):
        if re.fullmatch(r"------|\d{4}//", r["naics"]) and r["emp_nf"] in ("G", "H", "J"):
            biz[r["msa"]][r["naics"][:4]] = int(r["emp"])
    # ---- output
    gdp = collections.defaultdict(lambda: [0.0] * 25)
    usg = None
    for r in csv.reader(io.TextIOWrapper(zipfile.ZipFile(R("gdp.zip")).open("CAGDP2__ALL_AREAS_2001_2025.csv"), encoding="latin-1")):
        if len(r) > 30 and r[4] == "1":
            fp = r[0].strip(' "')
            v = [f(x) for x in r[8:33]]
            if fp == "00000":
                usg = v
            c = cty.get(fp)
            if c and None not in v:
                for i, x in enumerate(v):
                    gdp[c][i] += x
    # ---- schools
    n = zipfile.ZipFile(R("efd.zip"))
    hc = {}
    for r in csv.DictReader(io.TextIOWrapper(n.open(next(x for x in n.namelist() if x.lower().endswith(".csv"))), encoding="latin-1")):
        r = {k.strip("\ufeffï»¿\"").strip(): v for k, v in r.items()}
        if r["EFFYALEV"].strip() == "1":
            hc[r["UNITID"]] = int(r["EFYTOTLT"])
    n = zipfile.ZipFile(R("hd.zip"))
    sch = collections.defaultdict(list)
    for r in csv.DictReader(io.TextIOWrapper(n.open(next(x for x in n.namelist() if x.lower().endswith(".csv"))), encoding="latin-1")):
        r = {k.strip("\ufeffï»¿\"").strip(): v for k, v in r.items()}
        c = r["COUNTYCD"].strip().zfill(5)
        c = cty.get(c)
        if c and r["ICLEVEL"].strip() == "1" and r["CONTROL"].strip() in ("1", "2") and hc.get(r["UNITID"], 0) >= 400:
            sch[c].append([r["INSTNM"], hc[r["UNITID"]], int(r["CONTROL"]), r["CITY"], r.get("C21BASIC", r.get("CARNEGIE", "")).strip(), r["UNITID"]])
    # ---- headquarters of the companies the site covers
    st2 = {}
    for ln in "Alabama AL|Alaska AK|Arizona AZ|Arkansas AR|California CA|Colorado CO|Connecticut CT|Delaware DE|District of Columbia DC|D.C. DC|Florida FL|Georgia GA|Hawaii HI|Idaho ID|Illinois IL|Indiana IN|Iowa IA|Kansas KS|Kentucky KY|Louisiana LA|Maine ME|Maryland MD|Massachusetts MA|Michigan MI|Minnesota MN|Mississippi MS|Missouri MO|Montana MT|Nebraska NE|Nevada NV|New Hampshire NH|New Jersey NJ|New Mexico NM|New York NY|North Carolina NC|North Dakota ND|Ohio OH|Oklahoma OK|Oregon OR|Pennsylvania PA|Rhode Island RI|South Carolina SC|South Dakota SD|Tennessee TN|Texas TX|Utah UT|Vermont VT|Virginia VA|Washington WA|West Virginia WV|Wisconsin WI|Wyoming WY".split("|"):
        st2[ln[:-3]] = ln[-2:]
    zcity = collections.defaultdict(collections.Counter)
    for z in zp:
        if of(z[0]):
            zcity[z[10].lower()][of(z[0])] += 1
    hq, miss = collections.defaultdict(list), []
    for u in json.load(open(os.path.join(ROOT, "data", "us_stocks.json"), encoding="utf-8"))["universe"]:
        a = re.split(r"\s*[;(]", u["hq"] or "")[0]
        city, _, st = a.rpartition(", ")
        if st in st2:
            k = HQ.get(a) or f"{city}, {st2[st]}".lower()
            c = zcity.get(k)
            if c:
                hq[c.most_common(1)[0][0]].append(u["t"])
            else:
                miss.append((u["t"], a))
    print("headquarters placed", sum(map(len, hq.values())), "not placed", miss)
    st = stations(R("normals.tgz"))
    print("weather stations", len(st))
    shp = shapes(R("zcta.zip"))
    print("outlines", len(shp))
    zv = {}
    for z in shp:
        k = "860Z200US" + z
        pop = f((A["b01003"].get(k) or [0])[0]) or 0
        inc, ed, cn = f((A["b19013"].get(k) or [None])[0]), [f(x) or 0 for x in A["b15003"].get(k) or [0] * 5], f((A["b02015"].get(k) or [0, 0])[1]) or 0
        ok = pop >= 300
        zv[z] = [round(pop), round(inc) if ok and inc else None, round(sum(ed[1:]) / ed[0] * 100) if ok and ed[0] else None, round(cn / pop * 100) if ok else None, round(cn)]
    bym = collections.defaultdict(list)
    for z in shp:
        if of(z):
            bym[of(z)].append(z)
    # industries that stand out are ranked by how far above the national share they are, weighted by size
    out = {}
    pops = sorted((f(A["b01003"][g310[m[0]]][0]) for m in metros if m[0] in g310), reverse=True)
    gr = sorted((gdp[m[0]][-1] for m in metros if m[0] in gdp), reverse=True)
    geo = os.path.join(ROOT, "assets", "metro", "geo")
    os.makedirs(geo, exist_ok=True)
    usa = A["c24030"]["0100000US"]
    job = lambda v: [float(v[i - 1]) + float(v[i + 26]) for i in SECT]  # noqa: E731
    for m in metros:
        code, sl = m[0], m[12]
        k, o = g310.get(code), {}
        if k:
            g = lambda t: [f(x) for x in A[t][k]]  # noqa: E731,B023
            pop, by, tr, tn, ed, j = g("b01003")[0], g("b05002"), g("b08301"), g("b25003"), g("b15003"), A["c24030"][k]
            cn, cm = g("b02015")[1] or 0, g("b08303")
            mid = (2.5, 7, 12, 17, 22, 27, 32, 37, 42, 52, 74.5, 100)
            o.update(pop=round(pop), pr=pops.index(pop) + 1, fb=round(by[1] / by[0] * 100, 1), cn=round(cn), age=g("b01002")[0], ba=round(sum(ed[1:]) / ed[0] * 100), rent=round(tn[1] / tn[0] * 100),
                     pt=round(tr[1] / tr[0] * 100, 1), wfh=round(tr[3] / tr[0] * 100), com=round(sum(a * b for a, b in zip(mid, cm[1:])) / cm[0]), jobs=[round(x / float(j[0]) * 100, 1) for x in job(j)], emp=round(float(j[0])))
        if code in gdp and gdp[code][-1]:
            v = gdp[code]
            o["gdp"] = [round(v[-1] / 1e6, 1), round((v[-1] / v[-6] - 1) * 100), gr.index(v[-1]) + 1, len(gr), [round(x / 1e6, 1) for x in v]]
        b = biz.get(code)
        if b:
            tot, ut, L = b["----"], us["----"], []
            for n_, e in b.items():
                if n_ != "----" and us.get(n_, 0) > 3000 and e >= max(150, tot * .003):
                    lq = e / tot / (us[n_] / ut)
                    if lq >= 1.35:
                        L.append((n_, e, round(lq, 1), math.log(lq) * math.sqrt(e / tot)))
            o["sp"] = [x[:3] for x in sorted(L, key=lambda x: -x[3])[:8]]
        if sch.get(code):
            S = sch[code]
            S.sort(key=lambda s: -(s[1] + 1e6 * (s[4] in ("15",)) + 5e5 * (s[4] == "16")))
            o["sch"] = [s[:5] for s in S[:9]]
            o["schn"] = len(S)
        if hq.get(code):
            o["hq"] = hq[code]
        c = cs.get(sl)
        la, lo = (c[4], c[5]) if c else (None, None)
        zs = [z for z in bym.get(code, ()) if zv[z][0] > 0]
        ctr = {z: ((shp[z][0][1] + shp[z][0][3]) / 2, (shp[z][0][0] + shp[z][0][2]) / 2) for z in zs}
        if zs:
            def med(i):
                L, t = sorted((ctr[z][i], zv[z][0]) for z in zs), 0  # noqa: B023
                h = sum(x[1] for x in L) / 2
                for v, w in L:
                    t += w
                    if t >= h:
                        return v
            cy, cx = med(0), med(1)
            if la is None:
                la, lo = cy, cx
            kx = 111.2 * math.cos(math.radians(cy))
            ds, tot, acc = sorted((max(abs(ctr[z][0] - cy) * 111.2, abs(ctr[z][1] - cx) * kx), zv[z][0]) for z in zs), sum(zv[z][0] for z in zs), 0
            for dist, w in ds:
                acc += w
                if acc >= .86 * tot:
                    break
            half = min(58, max(11, dist * 1.12))
            v = VIEW.get(sl)
            if v:
                cy, cx, half = v
                kx = 111.2 * math.cos(math.radians(cy))
            x0, y1 = cx - half / kx, cy + half / 111.2
            X, Y = lambda a: (a - x0) * kx / half / 2 * SIZE, lambda a: (y1 - a) * 111.2 / half / 2 * SIZE  # noqa: B023,E731
            Z = {}
            x1, y0 = cx + half / kx, cy - half / 111.2
            for z, (bb, rings) in shp.items():
                if bb[0] < x1 and bb[2] > x0 and bb[1] < y1 and bb[3] > y0:
                    q = path(rings, X, Y, 1.5)
                    if q:
                        Z[z] = [q, *zv[z][:4]]
            json.dump(dict(v=[round(cy, 4), round(cx, 4), round(half, 2)], z=Z), open(os.path.join(geo, sl + ".json"), "w", newline="\n"), separators=(",", ":"))
            o["zz"] = sorted(z for z in Z if of(z) == code)
            o["zn"] = len(Z)
            o["cz"] = sorted((z for z in zs if zv[z][0] >= 2000 and zv[z][3] and zv[z][3] >= 3), key=lambda z: -zv[z][4])[:4]
            o["iz"] = sorted((z for z in zs if zv[z][0] >= 1500 and zv[z][1]), key=lambda z: -zv[z][1])[:6]
        if la is not None:
            near = sorted((km(la, lo, s[0], s[1]) + (0 if s[2].startswith("USW") else 14), i) for i, s in enumerate(st) if abs(s[0] - la) < 1.2 and abs(s[1] - lo) < 1.5)
            if near and near[0][0] < 80:
                s = st[near[0][1]]
                o["wx"] = [[round((x - 32) / 1.8, 1) for x in s[4]], [round((x - 32) / 1.8, 1) for x in s[5]], s[6], s[7], s[3]]
        out[sl] = o
    ze = {z: v for z, v in ((z, zv[z][1:4]) for z in zv) if z in {q for o in out.values() for q in o.get("iz", []) + o.get("cz", [])}}
    j0 = [round(x / float(usa[0]) * 100, 1) for x in job(usa)]
    u = {t: [f(x) for x in A[t]["0100000US"]] for t in TABLES if t != "c24030"}
    nat = dict(pop=u["b01003"][0], fb=round(u["b05002"][1] / u["b05002"][0] * 100, 1), ba=round(sum(u["b15003"][1:]) / u["b15003"][0] * 100), rent=round(u["b25003"][1] / u["b25003"][0] * 100),
               pt=round(u["b08301"][1] / u["b08301"][0] * 100, 1), age=u["b01002"][0], jobs=j0, gdp5=round((usg[-1] / usg[-6] - 1) * 100), gdppc=round(usg[-1] * 1000 / u["b01003"][0]))
    json.dump(dict(us=nat, z=ze, m=out), open(os.path.join(ROOT, "data", "cities.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    return out, nat


HQ = {k: v for v, ks in {
    "new york, ny": ("New York City, New York", "Lake Success, New York"), "saint louis, mo": ("St. Louis, Missouri", "Ferguson, Missouri"),
    "allentown, pa": ("Upper Macungie Township, Pennsylvania",), "minneapolis, mn": ("Richfield, Minnesota", "Golden Valley, Minnesota"),
    "trenton, nj": ("Ewing, New Jersey",), "washington, dc": ("Tysons Corner, Virginia",), "cincinnati, oh": ("Evendale, Ohio",),
    "san francisco, ca": ("Foster City, California",), "saint petersburg, fl": ("St. Petersburg, Florida",), "las vegas, nv": ("Paradise, Nevada",),
    "cockeysville, md": ("Hunt Valley, Maryland",), "miami, fl": ("Aventura, Florida",), "north palm beach, fl": ("Juno Beach, Florida",),
    "beaverton, or": ("Washington County, Oregon",), "cleveland, oh": ("Mayfield Village, Ohio",), "roanoke, tx": ("Westlake, Texas",),
    "littleton, co": ("Highlands Ranch, Colorado",), "atlanta, ga": ("Sandy Springs, Georgia",)}.items() for k in ks}
VIEW = {"miami-fl": (26.2, -80.3, 66)}       # latitude, longitude and half the width in km, where the usual window cuts a written-up area off

if __name__ == "__main__":
    if "--acs" in sys.argv:
        acs(sys.argv[1])
    o, n_ = build(sys.argv[1])
    print(n_)
    print(len(o), {k: sum(k in v for v in o.values()) for k in ("pop", "gdp", "sp", "sch", "hq", "zz", "wx")})
