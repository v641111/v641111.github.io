"""Tell search engines which pages changed, through IndexNow.

IndexNow is read by Bing (which ChatGPT search and Copilot draw on), Yandex,
Seznam and Naver; one submission reaches all of them. Google does not use it
and still finds pages through the sitemap.

    python scripts/indexnow.py                  # pages changed in the last commit
    python scripts/indexnow.py --range A..B     # pages changed between two commits
    python scripts/indexnow.py --all            # every URL in sitemap.xml
    python scripts/indexnow.py --dry-run ...    # print, do not send

The key is public by design: search engines fetch /<KEY>.txt to check that
whoever submits owns the site.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "zxcapitalgroup.com"
KEY = "dc08cf7b03fd7402bd8a1b15c26eb832"
ENDPOINT = "https://api.indexnow.org/indexnow"
PAGE = re.compile(r"\.(html|xml|txt)$")
SKIP = re.compile(r"^(scripts|data|content|assets|\.github)/|^README|^" + KEY)


def to_url(path):
    path = path.replace("\\", "/")
    if SKIP.search(path) or not PAGE.search(path) or not os.path.exists(os.path.join(ROOT, path)):
        return None
    if path.endswith(".html"):   # pages kept out of search are not announced either
        with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as fh:
            if 'name="robots" content="noindex' in fh.read(6000):
                return None
    if path.endswith("index.html"):
        path = path[: -len("index.html")]
    return f"https://{HOST}/{path}"


def changed(rng):
    out = subprocess.run(["git", "diff", "--name-only", rng], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [u for u in (to_url(p) for p in out.split()) if u]


def sitemap():
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as fh:
        return re.findall(r"<loc>([^<]+)</loc>", fh.read())


def send(urls):
    for i in range(0, len(urls), 9000):
        body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt",
                           "urlList": urls[i:i + 9000]}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                print(f"IndexNow: sent {len(urls[i:i + 9000])} URLs, HTTP {r.status}")
        except urllib.error.HTTPError as e:
            # 202 = accepted, key not yet verified; 403 = key file not found; 422 = URL not on host
            print(f"IndexNow: HTTP {e.code} {e.read()[:200]!r}")
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--range", default="HEAD~1..HEAD")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    urls = sitemap() if a.all else changed(a.range)
    urls = list(dict.fromkeys(urls))
    if not urls:
        print("IndexNow: nothing changed")
        return
    if a.dry_run:
        print("\n".join(urls[:20]), f"\n... {len(urls)} URLs")
        return
    if not send(urls):
        sys.exit(0)  # never fail a build over a ping


if __name__ == "__main__":
    main()
