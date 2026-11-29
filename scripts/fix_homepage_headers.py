#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fix the ETF table headers on the homepage.

The line that builds the header row in gen_homepage() is a plain string where
every line around it is an f-string, so three headers shipped to the live site
as raw template text: {"名称" if is_zh else "Name"} and the same for Expense
and Yield. Patch the generator and the two homepages already on disk.
Idempotent.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HEAD_ROW = ('<div class="tw"><table><thead><tr><th>Ticker</th>'
            '<th>{"名称" if is_zh else "Name"}</th>'
            '<th>{"费率" if is_zh else "Expense"}</th>'
            '<th>{"收益" if is_zh else "Yield"}</th>'
            '<th>YTD</th><th>AUM</th></tr></thead><tbody>')

LABELS = {
    '{"名称" if is_zh else "Name"}':    ("Name", "名称"),
    '{"费率" if is_zh else "Expense"}': ("Expense", "费率"),
    '{"收益" if is_zh else "Yield"}':   ("Yield", "收益"),
}


def fix_generator():
    p = os.path.join(ROOT, "generate_site.py")
    src = open(p, encoding="utf-8").read()
    old = "h += '" + HEAD_ROW + "'"
    new = "h += f'" + HEAD_ROW + "'"
    if new in src:
        print("generate_site.py: already an f-string")
        return
    if old not in src:
        print("  !! header row not found in generate_site.py")
        return
    open(p, "w", encoding="utf-8", newline="").write(src.replace(old, new))
    print("generate_site.py: added the missing f prefix")


def fix_pages():
    for rel, idx in (("index.html", 0), (os.path.join("zh", "index.html"), 1)):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        src = out = open(p, encoding="utf-8").read()
        for tmpl, langs in LABELS.items():
            out = out.replace(tmpl, langs[idx])
        if out == src:
            print(f"{rel}: already clean")
            continue
        open(p, "w", encoding="utf-8", newline="").write(out)
        print(f"{rel}: replaced {sum(src.count(t) for t in LABELS)} leaked headers")


if __name__ == "__main__":
    fix_generator()
    fix_pages()
