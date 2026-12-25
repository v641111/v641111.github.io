"""Cancer burden and trend statistics for /industry/cancer-vaccine/.

    python scripts/update_cancer_stats.py          # refresh if older than 7 days
    python scripts/update_cancer_stats.py --force

Writes data/cancer_stats.json from three public sources, all read without a key:

  * IARC Global Cancer Observatory, Cancer Today (GLOBOCAN): new cases, deaths
    and 5-year prevalence for the world, China and the US, one estimate year for
    all three. The release year is read from the Cancer Today page, so a new
    GLOBOCAN edition is picked up by itself.
  * IARC Cancer Over Time (WHO Mortality Database): US age-standardised death
    rates (world standard population, per 100,000) by year since 1950; from
    them the average annual change over the last ten years (log-linear fit).
  * NCI SEER*Explorer: US 5-year relative survival by year of diagnosis since
    1975 (SEER 8), and the latest pooled figure overall and by stage at
    diagnosis.

Source credit and terms: IARC material may be reproduced in extracts for
non-commercial purposes with the source credited; SEER is US government data.
Each source and each cancer fails on its own and keeps its previous values, so a
bad day never blanks the page. Run by industry_loop.py.
"""
import datetime
import json
import math
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "cancer_stats.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}

# key -> (GLOBOCAN codes summed, Cancer Over Time code, SEER*Explorer site)
MAP = {
    "pancreas": ([13], 9, 40), "liver": ([11], 7, 35), "esophagus": ([6], 2, 17), "lung": ([15], 11, 47),
    "brain": ([31], 23, 76), "stomach": ([7], 3, 18), "ovary": ([25], 18, 61), "colorectum": ([41], 106, 20),
    "leukemia": ([36], 28, 90), "cervix": ([23], 16, 57), "bladder": ([30], 22, 71), "kidney": ([29], 21, 72),
    "breast": ([20], 14, 55), "melanoma": ([16], 12, 53), "prostate": ([27], 19, 66), "nhl": ([34], 26, 86),
    "hodgkin": ([33], 25, 83), "thyroid": ([32], 24, 80), "oral": ([1, 3, 5], 1, 3), "larynx": ([14], 10, 46),
    "uterus": ([24], (15, 16), 58), "myeloma": ([35], 27, 89), "testis": ([28], 20, 67), "nasopharynx": ([4], None, None),
    "gallbladder": ([12], 8, 38), "mesothelioma": ([18], None, 111), "bone": ([], None, 50),
    "_all": ([39], 0, 1),
}
# SEER sex filter: 1 both, 2 male, 3 female (sex-specific sites need their own, or SEER silently picks one)
SEX = {"breast": 3, "cervix": 3, "uterus": 3, "ovary": 3, "prostate": 2, "testis": 2}
POPS = {"world": 900, "china": 156, "us": 840}
SEER = "https://seer.cancer.gov/statistics-network/explorer/source/content_writers/"


def get(url, tries=3):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode("utf-8")
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


def jget(url):
    t = get(url)
    j = json.loads(t)
    return json.loads(j) if isinstance(j, str) else j   # SEER wraps its JSON in a JSON string


def globocan():
    env = get("https://gco.iarc.who.int/today/en")
    m = re.search(r'"default_db":\s*"?(\d{4})', env)
    ver = m.group(1) if m else "2024"
    base = f"https://canapi.iarc.who.int/api/globocan/v3/{ver}/"
    out = {"version": ver}
    for name, code in POPS.items():
        rows = jget(base + f"data/rate/0_1_2/0_1_2/{code}/all/?group_CRC=1&include_nmsc=1&include_nmsc_other=1")["dataset"]
        tot = {}
        for r in rows:
            if r["sex"] == 0:
                tot.setdefault(r["cancer_code"], {})[r["type"]] = r["total"]
        d = {"all": [tot[39][0], tot[39][1]]}
        for k, (codes, _, _) in MAP.items():
            if codes and all(c in tot for c in codes):
                d[k] = [sum(tot[c].get(t, 0) for c in codes) for t in (0, 1, 2)]   # cases, deaths, 5-year prevalence
        out[name] = d
    return out


def aapc(years, vals, span=10):
    pts = [(y, v) for y, v in zip(years, vals) if v and v > 0][-span:]
    if len(pts) < 6:
        return None, None
    n = len(pts)
    xs, ys = [p[0] for p in pts], [math.log(p[1]) for p in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return round((math.exp(b) - 1) * 100, 1), f"{pts[0][0]}–{pts[-1][0]}"


def mortality(old):
    out = {}
    for k, (_, oc, _) in MAP.items():
        if oc is None:
            continue
        try:
            def series(c):
                rows = jget(f"https://canapi.iarc.who.int/api/overtime/v2/22/data/population/1/0/840/({c})/?ages_group=0_17&year_start=1950&year_end=2030")["dataset"]
                return {r["year"]: r["asr"] for r in rows if r.get("asr") is not None}
            if isinstance(oc, tuple):   # uterus: C53-55 minus cervix C53 = corpus + uterus NOS, as the ACS counts it
                a_, b_ = series(oc[0]), series(oc[1])
                rows = sorted((y, round(a_[y] - b_[y], 3)) for y in a_ if y in b_)
            else:
                rows = sorted((y, round(v, 3)) for y, v in series(oc).items())
            if len(rows) < 10:
                raise ValueError("short series")
            ys, vs = [r[0] for r in rows], [r[1] for r in rows]
            a, per = aapc(ys, vs)
            out[k] = {"years": ys, "asr": vs, "aapc10": a, "period": per}
        except Exception as e:
            print(f"  mortality {k}: {e} (kept previous)")
            if k in old:
                out[k] = old[k]
        time.sleep(0.5)
    return out


def seer(old, ranges):
    out = {}
    for k, (_, _, site) in MAP.items():
        if site is None:
            continue
        try:
            d = {}
            sx = SEX.get(k, 1)
            t = jget(SEER + f"render_region_5.php?site={site}&data_type=4&graph_type=1&compareBy=sex&chk_sex_{sx}=1"
                            "&relative_survival_interval=5&race=1&age_range=1")["data"]
            ser = next(v for kk, v in t.items() if kk.split("_")[1] == str(sx))["data_series"]
            d["years"] = [r[0] for r in ser if r[1] is not None]
            d["rate"] = [round(float(r[1]), 1) for r in ser if r[1] is not None]
            d["modeled"] = [round(float(r[5]), 1) if r[5] is not None else None for r in ser if r[1] is not None]
            t = jget(SEER + f"render_region_5.php?site={site}&data_type=4&graph_type=5&compareBy=stage"
                            f"&chk_stage_101=1&chk_stage_104=1&chk_stage_105=1&chk_stage_106=1&relative_survival_interval=5&sex={sx}&race=1&age_range=1")["data"]
            st = {}
            for key, v in t.items():
                if key.split("_")[0] != str(sx):
                    continue
                code = key.split("_")[3]
                s = v["data_series"][0]
                if s[0] is not None:
                    st[code] = round(float(s[0]), 1)
                d["period"] = ranges.get(str(v.get("year_range")), "")
            d["now"] = st.get("101")
            d["stage"] = [st.get("104"), st.get("105"), st.get("106")]
            if d["now"] is None or len(d["years"]) < 10:
                raise ValueError("incomplete")
            out[k] = d
        except Exception as e:
            print(f"  seer {k}: {e} (kept previous)")
            if k in old:
                out[k] = old[k]
        time.sleep(0.5)
    return out


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    if "--force" not in sys.argv and old.get("fetched"):
        age = (datetime.date.today() - datetime.date.fromisoformat(old["fetched"])).days
        if age < 7:
            print(f"cancer stats: {age} days old, skipped")
            return
    new = dict(old)
    try:
        new["globocan"] = globocan()
    except Exception as e:
        print(f"  globocan: {e} (kept previous)")
    new["mortality_us"] = mortality(old.get("mortality_us", {}))
    try:
        ranges = jget(SEER + "get_var_formats.php")["VariableFormats"]["year_range"]
    except Exception:
        ranges = {}
    new["seer"] = seer(old.get("seer", {}), ranges)
    new["fetched"] = datetime.date.today().isoformat()
    tmp = OUT + ".tmp"
    json.dump(new, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    g = new.get("globocan", {})
    print(f"cancer stats: GLOBOCAN {g.get('version')} ({len(g.get('world', {}))} sites), "
          f"US mortality {len(new['mortality_us'])}, SEER {len(new['seer'])}")


if __name__ == "__main__":
    main()
