"""WeChat articles for the site: content/wechat.json -> data/wechat.json + assets/wechat/*.jpg

    python scripts/update_wechat.py

content/wechat.json lists what to show:
    {"albums": ["<album_id>", ...],   # 合集: every article in it is picked up automatically
     "links":  ["https://mp.weixin.qq.com/s/...", ...]}   # single articles added by hand

WeChat has no public "latest articles" feed (the account history needs a
logged-in session), but a 合集's article list is public JSON, so tagging new
articles into a 合集 is what makes this automatic. Each article page is read
once for title, summary, date and cover; covers are copied here because
mmbiz.qpic.cn refuses images embedded on other sites.
"""
import datetime
import html
import io
import json
import os
import re
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "wechat.json")
OUT = os.path.join(ROOT, "data", "wechat.json")
IMG = os.path.join(ROOT, "assets", "wechat")
BIZ = "MzIwMDc5MjAyNA=="          # 珍兴资本
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
KEEP = 30


def get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


def album_urls(album_id):
    """Every article URL in a 合集, newest first (paged by 20)."""
    out, last = [], None
    for _ in range(10):
        q = (f"https://mp.weixin.qq.com/mp/appmsgalbum?action=getalbum&__biz={BIZ}&album_id={album_id}"
             f"&count=20&f=json" + (f"&begin_msgid={last[0]}&begin_itemidx={last[1]}" if last else ""))
        d = json.loads(get(q))
        r = d.get("getalbum_resp") or {}
        lst = r.get("article_list") or []
        if isinstance(lst, dict):
            lst = [lst]
        if not lst:
            if d.get("base_resp", {}).get("ret") not in (0, None):
                print(f"  album {album_id}: ret={d['base_resp'].get('ret')}")
            break
        out += [html.unescape(a["url"]) for a in lst if a.get("url")]
        last = (lst[-1].get("msgid"), lst[-1].get("itemidx"))
        if str(r.get("continue_flag", "0")) != "1":
            break
    return out


def js_var(page, name):
    m = re.search(r"var %s = (?:htmlDecode\()?[\"']([^\"']*)[\"']" % name, page)
    return html.unescape(m.group(1)) if m else ""


def read_article(url):
    page = get(url).decode("utf-8", "replace")
    title = js_var(page, "msg_title") or (re.search(r'og:title" content="([^"]*)', page) or [None, ""])[1]
    desc = js_var(page, "msg_desc")
    cover = js_var(page, "msg_cdn_url")
    ct = js_var(page, "ct")
    mid = js_var(page, "appmsgid") or re.sub(r"\W", "", url)[-16:]
    idx = js_var(page, "idx") or "1"
    if not title or not ct:
        raise ValueError("not an article page (deleted, or blocked)")
    aid = f"{mid}_{idx}"
    if cover:
        f = os.path.join(IMG, aid + ".jpg")
        if not os.path.exists(f):
            from PIL import Image
            im = Image.open(io.BytesIO(get(cover))).convert("RGB")
            if im.width > 720:
                im = im.resize((720, int(im.height * 720 / im.width)), Image.LANCZOS)
            im.save(f, "JPEG", quality=80, optimize=True, progressive=True)
    return dict(id=aid, title=html.unescape(title).strip(), desc=desc.strip(), url=url,
                date=datetime.datetime.fromtimestamp(int(ct), datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d"),
                ts=int(ct), cover=f"/assets/wechat/{aid}.jpg" if cover else "")


def main():
    os.makedirs(IMG, exist_ok=True)
    src = json.load(open(SRC, encoding="utf-8"))
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {"articles": []}
    known = {a["url"]: a for a in old.get("articles", [])}
    urls = list(src.get("links", []))
    for al in src.get("albums", []):
        try:
            urls += album_urls(al)
        except Exception as e:
            print(f"  album {al}: {e}")
    arts, seen = [], set()
    for u in urls:
        try:
            a = known.get(u) or read_article(u)
        except Exception as e:
            print(f"  skip {u}: {e}")
            continue
        if a["id"] not in seen:
            seen.add(a["id"])
            arts.append(a)
    if not arts and old.get("articles"):
        print("nothing read; keeping the previous list")
        return
    arts.sort(key=lambda a: -a["ts"])
    json.dump(dict(fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                   articles=arts[:KEEP]), open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(arts)} articles; newest: {arts[0]['date']} {arts[0]['title']}")


if __name__ == "__main__":
    main()
