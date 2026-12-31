# -*- coding: utf-8 -*-
"""Portraits for /industry/creators/: Wikimedia Commons -> assets/creators/*.webp and credits.json. Run by hand (needs Pillow).

    python scripts/creator_pics.py            only what is new
    python scripts/creator_pics.py --all      everything again

Which file: "pics" in content/creators.json, key -> [Commons file name, x, y, size]. x, y and size (shares of the picture's
width and height) are the middle and the side of the square to cut; without them the square sits at the top middle, where
faces usually are; [file name, "fit"] keeps a wide logo whole. Only free licences are taken, and the author and licence are kept for the credits line on the page.
Whoever has no free picture gets a coloured letter, so a missing one is not an error.
"""
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "assets", "creators")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
SIDE = 96
FREE = re.compile(r"^(cc[ -]?by|cc[ -]?0|cc-zero|public domain|pd|attribution|copyrighted free use)", re.I)


def get(url):
    for i in range(6):
        try:
            time.sleep(1.2)
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            print("asked to wait", e.headers.get("Retry-After"), url[:90], flush=True)
            time.sleep(min(60, int(e.headers.get("Retry-After") or 15) + 2))
    raise OSError("too many refusals")


def strip(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def main():
    with open(os.path.join(ROOT, "content", "creators.json"), encoding="utf-8") as f:
        C = json.load(f)
    os.makedirs(DIR, exist_ok=True)
    F = os.path.join(DIR, "credits.json")
    P = json.load(open(F, encoding="utf-8")) if os.path.exists(F) else {}
    names = {f"{r[0]}:{r[1]}": r[2] for r in C["youtube"]} | {"h:" + r["k"]: r["en"] for r in C["yt_hand"]} | {"x:" + r["h"].lower(): r["en"] for r in C["x"]}
    want = {k: v if isinstance(v, list) else [v] for k, v in C["pics"].items() if k in names}
    P = {k: v for k, v in P.items() if k in want}
    todo = [k for k in want if "--all" in sys.argv or k not in P or P[k]["cut"] != want[k] or not os.path.exists(os.path.join(DIR, P[k]["file"]))]
    files, info = sorted({want[k][0] for k in todo}), {}
    for i in range(0, len(files), 40):
        r = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", titles="|".join("File:" + f for f in files[i:i + 40]), prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=330, format="json", formatversion=2))))["query"]
        to = {x["to"]: x["from"] for x in r.get("normalized", [])}
        for p in r["pages"]:
            if "imageinfo" in p:
                info[to.get(p["title"], p["title"])[5:]] = p["imageinfo"][0]
    pix = {}
    for k in todo:
        f = want[k][0]
        n = info.get(f)
        m = n["extmetadata"] if n else {}
        lic = strip(m.get("LicenseShortName", {}).get("value"))
        if not n or not FREE.match(lic):
            print("no free picture:", k, f, lic, flush=True)
            continue
        name = (re.sub(r"[^a-z0-9]+", "-", names[k].lower()).strip("-") or re.sub(r"[^a-z0-9]+", "", k.encode("punycode").decode().lower())) + ".webp"
        if any(v["file"] == name and v["cut"] != want[k] for x, v in P.items() if x != k):      # the same name with another picture
            name = "b-" + name
        if f not in pix:
            pix[f] = Image.open(io.BytesIO(get(n.get("thumburl") or n["url"]))).convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", pix[f].size, "white"), pix[f]).convert("RGB")
        w, h = im.size
        if want[k][1:] == ["fit"]:                                      # a wide logo: whole, on white
            s = round(max(w, h) * 1.12)
            sq = Image.new("RGB", (s, s), "white")
            sq.paste(im, ((s - w) // 2, (s - h) // 2))
            im, box = sq, (0, 0, s, s)
        elif len(want[k]) == 4:
            _, x, y, s = want[k]
            s = s * min(w, h)
            box = (x * w - s / 2, y * h - s / 2, x * w + s / 2, y * h + s / 2)
        else:
            s = min(w, h)
            box = ((w - s) / 2, 0, (w + s) / 2, s) if h > w else ((w - s) / 2, 0, (w + s) / 2, h)
        im.crop(tuple(map(round, box))).resize((SIDE, SIDE), Image.LANCZOS).save(os.path.join(DIR, name), "WEBP", quality=80, method=6)
        P[k] = dict(file=name, name=names[k], page=n["descriptionurl"], artist=strip(m.get("Artist", {}).get("value"))[:80] or "Wikimedia Commons", license=lic, cut=want[k])
        with open(F, "w", encoding="utf-8", newline="\n") as o:
            json.dump(P, o, ensure_ascii=False, indent=0, sort_keys=True)
    used = {v["file"] for v in P.values()} | {"credits.json"}
    for x in os.listdir(DIR):
        if x.endswith(".webp") and x not in used:
            os.remove(os.path.join(DIR, x))
    print(len(P), "pictures,", len(names) - len(P), "without")


if __name__ == "__main__":
    main()
