# -*- coding: utf-8 -*-
"""Run after changing assets/zx/zx.js (the menu): gives the home pages and every page the menu leads to the new version
number, so that returning visitors do not keep the old menu from their browser's cache for up to four hours. Stock
pages and the like are left alone; they pick the number up when they are next built.

Two pushes, not one: GitHub goes on serving the old zx.js for up to ten minutes after a push, whatever the number behind
the "?". A reader who opens a new page in that time stores the OLD menu under the NEW number for four hours (seen on
2026-12-26). So push zx.js alone, wait, then run this; it stops if the site does not serve the new file yet.

    python scripts/menu_stamp.py
"""
import hashlib
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def live():
    """Hash of the zx.js the site serves, and how many minutes ago the file was last committed. The deploy time in the
    response headers is no use here: every data push renews it."""
    q = urllib.request.Request(f"https://zxcapitalgroup.com/assets/zx/zx.js?check={time.time():.0f}", headers={"User-Agent": "static-site-build/1.0 (python-urllib)"})
    with urllib.request.urlopen(q, timeout=30) as r:
        on = hashlib.md5(r.read()).hexdigest()[:8]
    t = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%ct", "--", "assets/zx/zx.js"], capture_output=True, text=True, check=True).stdout
    return on, (time.time() - int(t)) / 60


def main():
    with open(os.path.join(ROOT, "assets", "zx", "zx.js"), "rb") as f:
        js = f.read().replace(b"\r\n", b"\n")
    v = hashlib.md5(js).hexdigest()[:8].encode()
    on, age = live()
    if on != v.decode() or age < 20:  # a few minutes to deploy, then ten of GitHub's cache
        sys.exit(f"not yet: the site serves {on}, committed {age:.0f} minutes ago; push zx.js ({v.decode()}) alone and run this again 20 minutes later")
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
