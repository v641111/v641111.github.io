"""Photos for the city pages: python scripts/city_photos.py RAW_DIR

RAW_DIR holds meta3.json (a record per Wikipedia title: pool = the article's own picture and others from a Commons
search, more = pictures of related articles, all free-licensed) and raw/ (the thumbnails). Writes assets/city/*.webp and content/cities/photos.json, which carries the
author and licence shown on the pages. PICK is the choice made by eye: a number for another picture of the pool, "g0" for a related one, None for no picture.
"""
import glob, hashlib, html, json, os, re, sys
from PIL import Image, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_city import credit
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PICK = json.load(open(os.path.join(ROOT, "content", "cities", "picks.json"), encoding="utf-8"))
SIZE = {"hero": (1700, 56), "P": (720, 56)}          # the rest: 560 px


def main(raw):
    O = json.load(open(raw + "/meta3.json", encoding="utf-8"))
    out, keep, lost = {}, set(), []
    os.makedirs(ROOT + "/assets/city", exist_ok=True)
    for t, o in O.items():
        j = PICK.get(t, 0)
        if j is None:
            continue
        h = hashlib.md5(t.encode()).hexdigest()[:10]
        f = f"{raw}/raw/{h}-{j}.img"
        q = o.get("more", []) if isinstance(j, str) else o["pool"]
        k = int(str(j).lstrip("g"))
        m = q[k] if k < len(q) else None
        if not m or not os.path.exists(f):
            lost.append(t)
            continue
        kind = "hero" if t.startswith("hero:") else "S" if t.startswith("sch:") else (o.get("use") or [["", "F"]])[0][1]
        w, q = SIZE.get(kind, (560, 54))
        im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        im.thumbnail((w, w * 3 // 2) if kind != "hero" else (w, w), Image.LANCZOS)
        n = h + "-" + str(j) + ".webp"
        if not os.path.exists(f"{ROOT}/assets/city/{n}"):
            im.save(f"{ROOT}/assets/city/{n}", "WEBP", quality=q, method=6)
        keep.add(n)
        out[t] = dict(f="/assets/city/" + n, by=credit(html.unescape(re.sub(r"<[^>]+>", "", m.get("by") or ""))), lic=m["lic"], page=m["page"], t=re.sub(r"^sch:|^hero:", "", t))
    for f in glob.glob(ROOT + "/assets/city/*.webp"):
        if os.path.basename(f) not in keep:
            os.remove(f)
    json.dump(out, open(ROOT + "/content/cities/photos.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=0)
    print(len(out), "photos,", sum(os.path.getsize(f"{ROOT}/assets/city/{n}") for n in keep) // 1024, "KB; without:", lost)


if __name__ == "__main__":
    main(sys.argv[1])
