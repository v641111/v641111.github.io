"""The menu as data, read from `var MENU` in assets/zx/zx.js, the one place it is written.

The menu itself is drawn by script, so a page that is only there has no plain link a search
engine can follow at once. zx_home.py writes these into the homepage's "Every tool" list.
"""
import functools
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@functools.cache
def menu():
    with open(os.path.join(ROOT, "assets", "zx", "zx.js"), encoding="utf-8") as f:
        s = f.read()
    a = s.index("var MENU=") + 9
    b = s[a:s.index("};", a) + 1]
    return json.loads(re.sub(r"'((?:[^'\\]|\\.)*)'", lambda m: json.dumps(m[1].replace("\\'", "'"), ensure_ascii=False), b))


def links(section, zh):
    """[(address, label)] under one heading. A group without a page of its own gives its members."""
    p, out = "/zh" if zh else "", []
    for u, en, cn, *sub in menu()[section]:
        for x in sub[0] if sub and ("#" in u or sub[0][0][0] == u) else [(u, en, cn)]:
            if x[0].replace("/zh/", "/") != section:
                out.append((x[0] if x[0].startswith(("/zh/", "http")) else p + x[0], x[2] if zh else x[1]))
    return out
