"""Header photos for the metro pages (/realestate/metros/<slug>/).

    python scripts/fetch_metro_images.py [N] [slug ...]   # the N largest metros (default 300); slugs to redo

For each metro's principal city, take a photo from its English Wikipedia
article: the lead image if it is a plain photo, otherwise the first photo in
the article (skipping maps, seals, flags, logos and collages). Only files on
Wikimedia Commons under a free licence are used, and the author and licence
are recorded for the credit line on the page.

Photos are cropped to 1200x480, saved as WebP in assets/metro/<slug>.webp and
served from this site (Wikimedia is not reachable from mainland China).
Credits go to data/metro_images.json. Run by hand; the files are committed and
the daily build never fetches images. Metros already done are skipped.
"""
import concurrent.futures as cf
import csv
import html
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "metro")
CRED = os.path.join(ROOT, "data", "metro_images.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
RDC = "https://econdata.s3-us-west-2.amazonaws.com/Reports/Core/RDC_Inventory_Core_Metrics_Metro.csv"

STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
          "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
          "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
          "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
          "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
          "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
          "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
          "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
          "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
          "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico"}
SPECIAL = {"Washington, DC": "Washington, D.C.", "Urban Honolulu, HI": "Honolulu", "New York, NY": "New York City"}
SKIP = re.compile(r"map|seal|flag|logo|locator|montage|collage|coat_of_arms|svg$|png$|census|diagram|chart|banner|sign|icon",
                  re.I)
# looked at and rejected (not the city: a zoo sign, an old train, a single building) or replaced
BLOCK = set(['82d_Training_Wing_Memorial_Day_Parade.jpg', 'Boise_Zoo_(Julia_Davis_Park).jpg', 'Deltona_Middle_School.jpg', 'Deltona_city_hall_deltona_florida.jpg', 'Huntsville_Art_Museum_-_front_façade_and_stairs_2023.jpg', 'Lubys_memorial_killeen.jpg', 'North_Port_Public_Library_Side.JPG', 'SwampRabbitGRNV1890s.jpg', 'The_Twin_Spans_Bridge.jpg', 'Transit_Orange_Gillig.jpg', 'Tulare_St_at_Fulton_Mall_Downtown_Fresno_-_140724_8AM_(14773627983)_(cropped).jpg', 'Workers_weighing_and_sacking_sugar_at_the_Pacific_Sugar_Company,_Visalia,_Tulare_County,_California,_ca.1900_(CHS-5392).jpg'])
OVERRIDE = {"los-angeles-ca": "Los_Angeles_with_Mount_Baldy.jpg"}
PREFER = re.compile(r"skyline|downtown|aerial|panorama|cityscape|overlook|from_above|city_view|night", re.I)
FREE = re.compile(r"^(cc[ -]by|cc0|public domain|pd)", re.I)


def principal(title):
    """'Seattle-Tacoma-Bellevue, WA' -> ('Seattle', 'WA')"""
    cities, _, st = title.rpartition(",")
    city = re.split(r"[-/]", cities)[0].strip()
    return city, st.strip().split("-")[0]


def slug(title):
    city, st = principal(title)
    return re.sub(r"[^a-z0-9]+", "-", f"{city}-{st}".lower()).strip("-")


def fetch(url):
    """polite GET: one request at a time, ~1 per second, and wait out 429s (Retry-After)"""
    for i in range(6):
        time.sleep(1.0)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            wait = int(e.headers.get("retry-after") or 0) if e.code == 429 else 0
            time.sleep(max(wait, 5 * (i + 1)))
        except Exception:  # noqa: BLE001
            time.sleep(5 * (i + 1))
    return None


def jget(url):
    raw = fetch(url)
    return json.loads(raw) if raw else None


def article(city, st):
    t = SPECIAL.get(f"{city}, {st}") or f"{city}, {STATES.get(st, st)}"
    s = jget("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(t.replace(" ", "_")))
    if not s or s.get("type") == "disambiguation":
        s = jget("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(city.replace(" ", "_")))
    return s if s and s.get("type") == "standard" else None


def commons_name(src):
    """file name if the URL is a Commons file, else None (local enwiki files may be non-free)"""
    if "/wikipedia/commons/" not in src:
        return None
    path = urllib.parse.urlparse(src).path
    parts = path.split("/")
    name = parts[-2] if "/thumb/" in path else parts[-1]
    return urllib.parse.unquote(name)


def candidates(s):
    out = []
    lead = (s.get("originalimage") or {}).get("source", "")
    n = lead and commons_name(lead)
    if n:
        out.append(n)
    ml = jget("https://en.wikipedia.org/api/rest_v1/page/media-list/" + urllib.parse.quote(s["title"].replace(" ", "_")))
    for it in (ml or {}).get("items", []):
        if it.get("type") != "image":
            continue
        srcs = it.get("srcset") or []
        if srcs:
            n = commons_name("https:" + srcs[0]["src"] if srcs[0]["src"].startswith("//") else srcs[0]["src"])
            if n and n not in out:
                out.append(n)
    ok = [n for n in out if re.search(r"\.jpe?g$", n, re.I) and not SKIP.search(n)]
    # a skyline or street view says "city" better than a museum front: try those first
    return [n for n in ok if PREFER.search(n)] + [n for n in ok if not PREFER.search(n)]


def meta(name):
    q = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=extmetadata|size"
         "&titles=" + urllib.parse.quote("File:" + name))
    j = jget(q)
    if not j:
        return None
    page = next(iter(j["query"]["pages"].values()))
    ii = (page.get("imageinfo") or [{}])[0]
    m = ii.get("extmetadata") or {}
    lic = (m.get("LicenseShortName") or {}).get("value", "")
    if not FREE.search(lic):
        return None
    if ii.get("width", 0) < 1000 or ii.get("width", 0) < ii.get("height", 1):  # want a wide photo
        return None
    artist = re.sub(r"<[^>]+>", "", html.unescape((m.get("Artist") or {}).get("value", ""))).strip()
    return dict(license=lic, license_url=(m.get("LicenseUrl") or {}).get("value", ""), artist=artist[:80] or "Unknown",
                page="https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_")))


def save(name, path):
    url = "https://commons.wikimedia.org/w/index.php?title=Special:FilePath/" + urllib.parse.quote(name) + "&width=1600"
    raw = fetch(url)
    if not raw:
        raise RuntimeError("download failed")
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = im.size
    tw, th = 1200, 480
    sc = max(tw / w, th / h)
    im = im.resize((round(w * sc), round(h * sc)), Image.LANCZOS)
    w, h = im.size
    top = int((h - th) * 0.45)  # a little above centre: skylines sit high
    im = im.crop(((w - tw) // 2, top, (w - tw) // 2 + tw, top + th))
    im.save(path, "WEBP", quality=62, method=6)


def one(m):
    sl = slug(m["cbsa_title"])
    city, st = principal(m["cbsa_title"])
    s = article(city, st)
    if not s:
        return sl, None
    cands = [n for n in candidates(s) if n not in BLOCK]
    if sl in OVERRIDE:
        cands = [OVERRIDE[sl]] + cands
    for n in cands[:10]:
        md = meta(n)
        if md:
            try:
                save(n, os.path.join(OUT, sl + ".webp"))
            except Exception as e:  # noqa: BLE001
                print("save failed", sl, n, e, file=sys.stderr)
                continue
            md.update(file=n, article=s["title"])
            return sl, md
    return sl, None


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    os.makedirs(OUT, exist_ok=True)
    cred = json.load(open(CRED, encoding="utf-8")) if os.path.exists(CRED) else {}
    rows = [r for r in csv.DictReader(io.StringIO(urllib.request.urlopen(RDC, timeout=120).read().decode()))
            if r["cbsa_code"][:1].isdigit() and r.get("HouseholdRank")]
    rows.sort(key=lambda r: float(r["HouseholdRank"]))
    for a in sys.argv[2:]:  # slugs to fetch again, e.g. after adding to BLOCK
        cred.pop(a, None)
    todo = [r for r in rows[:n] if slug(r["cbsa_title"]) not in cred]
    print(len(todo), "to fetch", file=sys.stderr)
    with cf.ThreadPoolExecutor(1) as ex:  # Wikimedia rate-limits parallel clients
        for sl, md in ex.map(one, todo):
            if md:
                cred[sl] = md
                print("ok  ", sl, md["file"][:60], md["license"], file=sys.stderr)
            else:
                print("none", sl, file=sys.stderr)
            json.dump(cred, open(CRED, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(cred), "metros with photos", file=sys.stderr)


if __name__ == "__main__":
    main()
