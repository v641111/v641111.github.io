#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Add the /valuation/ link to the site navigation.

Two jobs, both idempotent:
  1. patch generate_site.py so regenerated pages carry the link;
  2. patch the HTML already on disk, since the site is not fully regenerated
     on every change (only 474 of 916 pages currently carry the /cb/ link).

The anchor is the Tools/calculator link, which every page has. Run with
--check to see what would change without writing.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = "--check" in sys.argv

GEN = os.path.join(ROOT, "generate_site.py")

# generate_site.py: label dict + the two nav templates + the footer template
GEN_PATCHES = [
    ("'us':'美股策略' if lang=='zh' else 'US Tech',",
     "'us':'美股策略' if lang=='zh' else 'US Tech',"
     "'val':'估值' if lang=='zh' else 'Valuation',"),
    ("""<a href="{p}/calculator/">{lbl['calc']}</a>""",
     """<a href="{p}/valuation/">{lbl['val']}</a><a href="{p}/calculator/">{lbl['calc']}</a>"""),
    ('<a href="{p}/calculator/">{"工具" if lang=="zh" else "Tools"}</a>',
     '<a href="{p}/valuation/">{"估值" if lang=="zh" else "Valuation"}</a>'
     '<a href="{p}/calculator/">{"工具" if lang=="zh" else "Tools"}</a>'),
    ("""        add(f'{p}/calculator/', 'weekly', '0.9')""",
     """        add(f'{p}/valuation/', 'hourly', '0.9')\n"""
     """        add(f'{p}/calculator/', 'weekly', '0.9')"""),
]

# The footer nav is a non-wrapping flex row. It already overflowed 375px-wide
# screens with eight links; a ninth makes it worse, so let it wrap.
FOOTER_OLD = '<nav style="display:flex;gap:20px;font-size:12px;color:var(--td)">'
FOOTER_NEW = '<nav style="display:flex;flex-wrap:wrap;gap:10px 20px;font-size:12px;color:var(--td)">'

SITEMAP = os.path.join(ROOT, "sitemap.xml")


def patch_sitemap():
    """gen_sitemap() is only run on a full regeneration, so add the two URLs
    to the sitemap already on disk too."""
    if not os.path.exists(SITEMAP):
        print("sitemap.xml: not found, skipped")
        return
    src = open(SITEMAP, encoding="utf-8").read()
    if "/valuation/" in src:
        print("sitemap.xml: already listed")
        return
    added = 0
    for pre in ("", "/zh"):
        anchor = f"<loc>https://zxcapitalgroup.com{pre}/calculator/</loc>"
        i = src.find(anchor)
        if i < 0:
            print(f"  !! sitemap anchor not found for {pre or '/'}")
            continue
        start = src.rfind("<url>", 0, i)
        entry = (f"  <url><loc>https://zxcapitalgroup.com{pre}/valuation/</loc>"
                 f"<changefreq>hourly</changefreq><priority>0.9</priority></url>\n")
        src = src[:start - 2] + entry + src[start - 2:]
        added += 1
    if not CHECK:
        open(SITEMAP, "w", encoding="utf-8", newline="").write(src)
    print(f"sitemap.xml: {added} urls added")


def patch_generator():
    src = out = open(GEN, encoding="utf-8").read()
    for old, new in GEN_PATCHES + [(FOOTER_OLD, FOOTER_NEW)]:
        if new in out:                       # idempotent
            continue
        n = out.count(old)
        if n == 0:
            print(f"  !! anchor not found: {old[:60]}")
            continue
        out = out.replace(old, new)
        print(f"  patched {n}x  {old[:52]}...")
    if out == src:
        print("generate_site.py: already patched")
        return
    if not CHECK:
        open(GEN, "w", encoding="utf-8", newline="").write(out)
    print("generate_site.py: done")


# Existing HTML. The rendered link is <a href="/calculator/"> or
# <a href="/zh/calculator/">; insert the matching valuation link before it.
LINK_RE = re.compile(r'<a href="(/zh)?/calculator/">')


def patch_html():
    changed = skipped = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", ".claude")]
        for fn in filenames:
            if not fn.endswith(".html"):
                continue
            p = os.path.join(dirpath, fn)
            src = out = open(p, encoding="utf-8").read()

            # Look for the nav link itself, not the canonical/og URLs the
            # valuation pages carry, which also end in /valuation/">.
            has_link = ('/valuation/">Valuation</a>' in src
                        or '/valuation/">估值</a>' in src)
            if not has_link:
                def ins(m):
                    pre = m.group(1) or ""
                    lbl = "估值" if pre == "/zh" else "Valuation"
                    return f'<a href="{pre}/valuation/">{lbl}</a>{m.group(0)}'
                out = LINK_RE.sub(ins, out)

            out = out.replace(FOOTER_OLD, FOOTER_NEW)

            if out != src:
                if not CHECK:
                    open(p, "w", encoding="utf-8", newline="").write(out)
                changed += 1
            else:
                skipped += 1
    print(f"html: {changed} patched, {skipped} skipped (already linked or no nav)")


if __name__ == "__main__":
    if CHECK:
        print("--- dry run ---")
    patch_generator()
    patch_html()
    patch_sitemap()
