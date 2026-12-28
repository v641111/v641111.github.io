"""Do thousands of daily pages need writing again?

Every rewrite of the ~2,600 stock pages stays in the git history for good
(4 MB for the A-share pages, 2 MB for the US ones), so a run that finds no
new close leaves them alone. They are rebuilt when there is a newer close,
when a script that shapes them changed, or with REBUILD=1.
"""
import datetime
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = ["../generate_site.py", "zx_ui.py", "seo.py"]          # menu, frame, head tags


def look(*files):
    """Fingerprint of the scripts behind a page; line endings do not count."""
    h = hashlib.sha1()
    for f in SHARED + list(files):
        with open(os.path.join(HERE, f), "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def verdict(old, asof, mark, closed, n=0):
    """'build', 'same' (nothing new) or 'older' (the source went back a day).

    closed: UTC time, HH:MM, by which that market's day is over. Pages written
    before it hold prices from during the session and are written again.
    n: how many tickers have reached asof; more than last time is new data.
    """
    if os.environ.get("REBUILD") or not old.get("asof"):
        return "build"
    if asof < old["asof"]:
        return "older"
    if asof > old["asof"] or old.get("look") != mark or n > old.get("at", 0) + 5:
        return "build"
    return "same" if old.get("fetched_utc", "") >= f"{asof}T{closed}Z" else "build"


def checked(path, old):
    """Nothing new: only note that the source was asked just now."""
    old["fetched_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":       # python scripts/fresh.py data/cb.json 18: exit 0 when that file was fetched within 18 hours
    import sys
    with open(sys.argv[1], encoding="utf-8") as f:
        t = datetime.datetime.strptime(json.load(f)["fetched_utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=datetime.timezone.utc)
    age = (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds() / 3600
    print(f"{sys.argv[1]} is {age:.1f} hours old")
    sys.exit(0 if age < float(sys.argv[2]) else 1)
