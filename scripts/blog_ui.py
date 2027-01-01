"""What the blog's own pages and the homepage share: reading the posts' headers, covers and cards.

Standard library only: the homepage is built by a job that does not install the Markdown package.
The look is in assets/zx/blog.css, the tag filter and the contents list in assets/zx/blog.js.
"""
import html
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "content", "blog")
START, END = "<!--blog-->", "<!--/blog-->"
esc = html.escape


def front(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return meta, text[m.end():]


def files(zh=True):
    """(file name, header, body, slug, date, tags, cover) of every published post, newest first.
    English posts are in content/blog/en/, under the same file name as the Chinese one."""
    src = SRC if zh else os.path.join(SRC, "en")
    out = []
    for fn in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        if not fn.endswith(".md") or fn.startswith("_") or fn.lower() == "readme.md":
            continue
        with open(os.path.join(src, fn), encoding="utf-8") as fh:
            meta, body = front(fh.read())
        if meta.get("draft", "").lower() in ("true", "yes", "1"):
            continue
        m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)\.md$", fn)
        date = meta.get("date") or (m.group(1) if m else None)
        slug = meta.get("slug") or (m.group(2) if m else fn[:-3])
        if not date or not meta.get("title"):
            print(f"  skipped {fn}: needs a title and a date")
            continue
        tags = [t.strip() for t in re.split(r"[,，、]", meta.get("tags", "").strip("[]")) if t.strip()]
        out.append(dict(zh=zh, file=fn, meta=meta, body=body, slug=slug, date=date, title=meta["title"],
                        summary=meta.get("summary", ""), tags=tags, cover=cover(meta.get("cover"), tags)))
    return sorted(out, key=lambda p: (p["date"], p["file"]), reverse=True)


def cover(own, tags):
    """A post's own picture, or one of the three stock ones (scripts/blog_cover.py) by its tags."""
    if own:
        return own
    if {"美股复盘", "港股打新", "A股", "大盘", "Market recap", "Hong Kong IPOs"} & set(tags):
        return "/assets/blog/cover-market.jpg"
    return f'/assets/blog/cover-{"chip" if {"存储", "芯片", "半导体", "美光", "英伟达", "Memory", "Chips", "Micron", "Nvidia"} & set(tags) else "wave"}.jpg'


def day(d, zh=True):
    y, m, x = d.split("-")
    if not zh:
        return f"{'January February March April May June July August September October November December'.split()[int(m) - 1]} {int(x)}, {y}"
    return f"{y} 年 {int(m)} 月 {int(x)} 日"


def card(p, big=False, tag="h2"):
    """One post as a picture with its title; `big` is the newest one, picture and text side by side."""
    return (f'<a class="pc{" big" if big else ""}" href="{"/zh" if p["zh"] else ""}/blog/{p["slug"]}.html" data-tags="{esc("|".join(p["tags"]))}">'
            f'<span class="im"><img src="{p["cover"]}" alt="" width="1280" height="720"{"" if big else " loading=lazy"}></span>'
            f'<span class="tx"><small><time datetime="{p["date"]}">{day(p["date"], p["zh"])}</time>{"".join(f"<i>{esc(t)}</i>" for t in p["tags"][:3])}</small>'
            f'<{tag}>{esc(p["title"])}</{tag}><span class="su">{esc(p["summary"])}</span></span></a>')


def home_block(zh=True):
    """The blog on the homepage: the three newest posts."""
    ps = files(zh)[:3]
    if not ps:
        return START + END
    return (START + f'<section id="blog"><div class="hd"><h2>{"博客" if zh else "Blog"}</h2><a class="go" href="{"/zh" if zh else ""}/blog/">{"全部文章" if zh else "All posts"}</a></div>'
            f'<div class="pcs hm">{"".join(card(p, tag="h3") for p in ps)}</div></section>' + END)


def patch_home():
    """Put the current posts on both homepages without rebuilding the rest of them."""
    for zh in (True, False):
        f = os.path.join(ROOT, *(["zh"] if zh else []), "index.html")
        with open(f, encoding="utf-8", newline="") as fh:
            h = fh.read()
        a, z = h.find(START), h.find(END)
        if a < 0 or z < 0:
            print(f"  {f} has no blog block yet")
            continue
        new = h[:a] + home_block(zh) + h[z + len(END):]
        if new != h:
            with open(f, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
