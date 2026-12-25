# -*- coding: utf-8 -*-
"""Exchange trading volumes for /btc/exchanges.html, from CoinGecko's free API. Nothing here is kept by hand.

    python scripts/exchanges_data.py            skips itself when the last fetch is under 2.5 hours old
    python scripts/exchanges_data.py --force
    python scripts/exchanges_data.py --backfill 40    fetch up to 40 missing one-year histories (slow: rate limit)

data/exchanges.json       the last 24 hours, every exchange worth listing
assets/ex/<exchange>.webp their logos, fetched once each from the same lists
data/exchanges_hist.json  one figure a day per exchange for a year, in $ million: {id: {"p": [...], "s": [...]}}

Which exchanges the page shows by default follows two rules, applied afresh each run:
  - CoinGecko trust score of 9 or 10 on any day of the past month, or
  - CoinGecko files it as decentralised and it has derivatives volume (Hyperliquid, Lighter, Aster ...).
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW_F, HIST_F = (os.path.join(ROOT, "data", f) for f in ("exchanges.json", "exchanges_hist.json"))
LOGO = os.path.join(ROOT, "assets", "ex")
API = "https://api.coingecko.com/api/v3"
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
KEEP, DAYS, GAP = 60, 365, 13
DAY = 86400
_last = [0.0]


def get(path, tries=6):
    for i in range(tries):
        pause = 10 * (i + 1)
        time.sleep(max(0, _last[0] + GAP - time.time()))      # the free tier allows a handful of calls a minute
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, headers=UA), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500 or i == tries - 1:
                raise
            pause = max(pause, int(e.headers.get("Retry-After") or 0) + 3)
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1:
                raise
        finally:
            _last[0] = time.time()
        time.sleep(pause)


def load(f, default):
    try:
        with open(f, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def save(f, o):
    with open(f + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(o, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(f + ".tmp", f)


def name(n):
    n = re.sub(r"\s*\((futures|derivatives|spot)\)\s*$", "", n.strip(), flags=re.I)
    return re.sub(r"\s+(futures|derivatives|spot|exchange)$", "", n, flags=re.I).strip()


def key(n):
    """The spot and derivatives arms of one exchange are listed apart under almost the same name."""
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\.(com|io)$", "", name(n).lower()))


# ---------------------------------------------------------------- logos
def flat(raw):
    """A square 72-pixel tile without transparency: see-through logos go on white, or on dark when they are pale."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    box = im.getchannel("A").point(lambda a: 255 if a > 16 else 0).getbbox()
    if not box:
        return None
    clear = im.getchannel("A").resize((40, 40)).getextrema()[0] < 128
    im = im.crop(box) if clear else im
    side = max(im.size)
    if clear:
        seen = [(p[0] * 299 + p[1] * 587 + p[2] * 114) / 1000 for p in im.resize((40, 40)).getdata() if p[3] > 128]
        pale = seen and sum(seen) / len(seen) > 185
        bg, side = ((24, 26, 56, 255) if pale else (255, 255, 255, 255)), round(side * 1.24)
    else:
        bg = im.getpixel((1, 1))
    tile = Image.new("RGBA", (side, side), bg)
    tile.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    out = io.BytesIO()
    tile.convert("RGB").resize((72, 72), Image.LANCZOS).save(out, "WEBP", quality=88, method=6)
    return out.getvalue()


def logos(rows, src):
    """Keep one small file per listed exchange in assets/ex, fetched again only when CoinGecko's address for it changes."""
    try:
        import PIL  # noqa: F401
    except ImportError:
        return print("logos: Pillow is not installed; keeping those already here")
    os.makedirs(LOGO, exist_ok=True)
    for r in rows:
        u, f = src.get(r["k"]), os.path.join(LOGO, r["k"] + ".webp")
        seen = load(os.path.join(LOGO, "src.json"), {})
        if not u or seen.get(r["k"]) == u and os.path.exists(f):
            continue
        try:
            raw = b""
            for size in ("large", "small"):
                try:
                    with urllib.request.urlopen(urllib.request.Request(u.replace("/small/", f"/{size}/"), headers=UA), timeout=20) as q:
                        raw = q.read(3_000_000)
                    break
                except urllib.error.HTTPError:
                    pass
            tile = flat(raw)
            if tile:
                with open(f, "wb") as fh:
                    fh.write(tile)
                save(os.path.join(LOGO, "src.json"), dict(sorted({**seen, r["k"]: u}.items())))
        except Exception as x:  # noqa: BLE001
            print("no logo:", r["n"], x)


def snapshot(old):
    px = get("/simple/price?ids=bitcoin&vs_currencies=usd")["bitcoin"]["usd"]
    usd = lambda v: round(float(v or 0) * px / 1e6, 2)  # noqa: E731
    spot = [x for p in (1, 2) for x in get(f"/exchanges?per_page=250&page={p}")]
    der = [x for p in (1, 2) for x in get(f"/derivatives/exchanges?per_page=100&page={p}&order=trade_volume_24h_btc_desc")]
    m, src = {}, {}
    for x in spot + der:
        if str(x.get("image") or "").startswith("https://") and "/small/" in x["image"]:
            src.setdefault(key(x["name"]), x["image"])
    for x in spot:
        e = m.setdefault(key(x["name"]), dict(n=name(x["name"]), p=0, s=0, oi=0))
        if "sid" not in e:
            e.update(sid=x["id"], s=usd(x["trade_volume_24h_btc"]), t=x["trust_score"])
    for x in der:
        e = m.setdefault(key(x["name"]), dict(n=name(x["name"]), p=0, s=0, oi=0))
        if "did" not in e:
            e.update(did=x["id"], p=usd(x["trade_volume_24h_btc"]), oi=usd(x["open_interest_btc"]))
    if len(spot) < 200 or len(der) < 50 or not {"binance", "hyperliquid"} <= set(m) or not m["binance"]["p"] or not m["hyperliquid"]["p"]:
        raise SystemExit("exchange lists look incomplete; keeping the previous file")
    today, seen, dex = dt.datetime.now(dt.timezone.utc).date(), old.get("trusted", {}), old.get("dex", {})
    trusted = {k: d for k, d in seen.items() if (today - dt.date.fromisoformat(d)).days <= 30}
    for k, e in m.items():
        if (e.get("t") or 0) >= 9:
            trusted[k] = today.isoformat()
    top = sorted(m, key=lambda k: -(m[k]["p"] + m[k]["s"]))
    # whether an exchange is on-chain is on its own page only: asked once per exchange, then remembered
    for k in top[:120]:
        e = m[k]
        if e.get("sid") and e["p"] > 50 and (e.get("t") or 0) <= 4 and k not in dex:
            try:
                dex[k] = not get(f"/exchanges/{e['sid']}")["centralized"]
            except Exception as x:  # noqa: BLE001
                print("on-chain or not:", k, x)
    for k, e in m.items():
        e.update(k=k, main=k in trusted and e["p"] + e["s"] > 0 or bool(dex.get(k)) and e["p"] > 50, dex=bool(dex.get(k)))
    rows = [m[k] for k in top if m[k]["main"]] + [m[k] for k in top[:KEEP] if not m[k]["main"]]
    rows.sort(key=lambda e: -(e["p"] + e["s"]))
    logos(rows, src)
    return dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), btc=px, rows=rows, trusted=trusted, dex=dex)


def series(chart, px, last):
    """CoinGecko stamps the past 24 hours at midnight UTC, so a point belongs to the day before."""
    by = {}
    for t, v in chart:
        d = int(t // 1000 // DAY)
        if px.get(d):
            by[d - 1] = round(float(v or 0) * px[d] / 1e6)
    return [by.get(last - DAYS + 1 + i) for i in range(DAYS)]


def history(now, h, backfill):
    """Slide every series to today, write today's figure, then fill in what is missing."""
    last = int(time.time() // DAY)
    first = h.get("first", last - DAYS + 1)
    shift, x = last - DAYS + 1 - first, h.setdefault("x", {})
    if shift > 0:
        for e in x.values():
            for q in e.values():
                q[:] = (q[shift:] + [None] * min(shift, DAYS))[-DAYS:]
    h["first"] = last - DAYS + 1
    for r in now["rows"]:
        for q, i in (("p", "did"), ("s", "sid")):
            if r.get(i):
                x.setdefault(r["k"], {}).setdefault(q, [None] * DAYS)[-1] = round(r[q])
    tried = h.setdefault("tried", {})
    want = sorted((r for r in now["rows"]), key=lambda r: not r["main"])
    todo = [(r, q, r[i]) for r in want for q, i in (("p", "did"), ("s", "sid"))
            if r.get(i) and sum(v is not None for v in x[r["k"]][q][:-1]) < 60 and last - tried.get(r["k"] + q, 0) > 30][:backfill]
    if todo:
        px = {int(t // 1000 // DAY): v for t, v in get(f"/coins/bitcoin/market_chart?vs_currency=usd&days={DAYS}&interval=daily")["prices"]}
        for r, q, i in todo:
            try:
                got = series(get(f"/exchanges/{i}/volume_chart?days={DAYS}"), px, last)
            except Exception as e:  # noqa: BLE001
                print("no history:", r["n"], q, e)
                tried[r["k"] + q] = last
                continue
            a = x[r["k"]][q]
            a[:] = [b if b is not None else c for b, c in zip(a, got)]
            tried[r["k"] + q] = last
            print("history:", r["n"], q, sum(v is not None for v in a), flush=True)
            save(HIST_F, h)
    # an exchange that has not been listed for a year has nothing left to show
    for k in [k for k, e in x.items() if not any(v is not None for q in e.values() for v in q)]:
        del x[k]
    return h


def main():
    a = sys.argv[1:]
    old = load(NOW_F, {})
    if old and "--force" not in a and "--backfill" not in a:
        age = dt.datetime.now(dt.timezone.utc) - dt.datetime.strptime(old["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
        if age < dt.timedelta(hours=2.5):
            print("exchange volumes are", age, "old; nothing to do")
            return
    now = snapshot(old)
    save(NOW_F, now)
    save(HIST_F, history(now, load(HIST_F, {}), int(a[a.index("--backfill") + 1]) if "--backfill" in a else 4))
    print(len(now["rows"]), "exchanges,", sum(r["main"] for r in now["rows"]), "shown by default; bitcoin", now["btc"])


if __name__ == "__main__":
    main()
