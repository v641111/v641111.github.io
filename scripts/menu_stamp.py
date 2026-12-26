# -*- coding: utf-8 -*-
"""Run after changing assets/zx/zx.js (the menu): gives the home pages and every page the menu leads to the new version
number, so that returning visitors do not keep the old menu from their browser's cache for up to four hours. Stock
pages and the like are left alone; they pick the number up when they are next built.

    python scripts/menu_stamp.py
"""
import hashlib
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    with open(os.path.join(ROOT, "assets", "zx", "zx.js"), "rb") as f:
        js = f.read().replace(b"\r\n", b"\n")
    v = hashlib.md5(js).hexdigest()[:8].encode()
    paths = {"/"} | set(re.findall(r"""['"](/[a-z0-9][\w\-/.]*?(?:/|\.html))(?:#[\w-]*)?['"]""", js.decode("utf-8")))
    n = seen = 0
    for p in sorted(paths):
        p = re.sub(r"^/zh/", "/", p)
        for q in (p, "/zh" + p):
            f = os.path.join(ROOT, *(q + ("index.html" if q.endswith("/") else "")).strip("/").split("/"))
            if not os.path.isfile(f):
                continue
            with open(f, "rb") as h:
                a = h.read()
            seen += b"/assets/zx/zx.js?v=" in a
            b = re.sub(rb"(/assets/zx/zx\.js\?v=)[0-9a-f]{8}", rb"\g<1>" + v, a)
            if a != b:
                with open(f, "wb") as h:
                    h.write(b)
                n += 1
    print(f"menu version {v.decode()}: {n} pages changed, {seen} carry the menu")


if __name__ == "__main__":
    main()
