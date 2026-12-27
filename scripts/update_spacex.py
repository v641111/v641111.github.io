# -*- coding: utf-8 -*-
"""Numbers behind /industry/spacex/, written to data/spacex.json.

    python scripts/update_spacex.py              # everything
    python scripts/update_spacex.py px launch    # only these parts

px      SPCX and companies around it, Yahoo Finance; analysts' averages
launch  the public launch log of Jonathan McDowell (planet4589.org, CC BY 4.0), once a day
star    Starlink satellites in orbit, same author
next    upcoming launches, Launch Library 2 (The Space Devs), twice a day at most
A part that fails keeps the figures of the last run. Accounts and unlock dates are in content/spacex.json, by hand.
"""
import collections
import datetime as dt
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
OUT = os.path.join(ROOT, "data", "spacex.json")
C = json.load(open(os.path.join(ROOT, "content", "spacex.json"), encoding="utf-8"))
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()


def px(old):
    import update_power as up
    import yfinance as yf
    t = yf.Ticker("SPCX")
    s = t.history(period="max", auto_adjust=False)["Close"].dropna()
    assert len(s) > 100 and str(s.index[0].date()) == "2026-06-12", (len(s), s.index[0])
    b = yf.Ticker("QQQ").history(start="2026-06-12", auto_adjust=False)["Close"].dropna()
    b.index = [str(d.date()) for d in b.index]
    x = [str(d.date()) for d in s.index]
    i = t.info
    est = {}
    try:
        r = t.revenue_estimate
        est = {k: [round(float(r.loc[k, q]) / 1e6) for q in ("avg", "low", "high")] + [int(r.loc[k, "numberOfAnalysts"])] for k in r.index}
    except Exception as e:  # noqa: BLE001
        print("spacex estimates:", e)
        est = (old or {}).get("est", {})
    up.C = C
    st = up.stocks((old or {}).get("stocks"))
    st.pop("week", None)
    st.pop("x", None)
    cal = (t.calendar or {}).get("Earnings Date") or []
    e = t.earnings_estimate.loc["+1y"]                     # Yahoo's own forwardPE jumps between requests, so work it out from the average estimate
    ny = (cal[0].year - (cal[0].month < 4) if cal else dt.date.today().year) + 1      # the fiscal year after the one now running
    eps = [ny, round(float(e["avg"]), 2), round(float(e["low"]), 2), round(float(e["high"]), 2), int(e["numberOfAnalysts"])]
    return dict(x=x, y=[round(float(v), 2) for v in s], qqq=[round(float(b[d]), 2) if d in b.index else None for d in x], day=x[-1], sh=i.get("impliedSharesOutstanding"), eps=eps, tgt=[i.get("targetLowPrice"), i.get("targetMeanPrice"), i.get("targetHighPrice"), i.get("numberOfAnalystOpinions")], short=round((i.get("shortPercentOfFloat") or 0) * 100, 1), earn=str(cal[0]) if cal else None, est=est, stocks=st)


def launch(old):
    if old and old.get("got", "") >= (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=20)).isoformat():
        return old
    H, R = None, []
    for ln in get("https://planet4589.org/space/gcat/tsv/launch/launch.tsv").decode("utf-8", "replace").splitlines():
        if ln.startswith("#Launch_Tag"):
            H = ln[1:].split("\t")
        if ln[0] == "#":
            continue
        r = dict(zip(H, (c.strip() for c in ln.split("\t"))))
        if r["Launch_Date"][:4] >= "2010" and r["LaunchCode"][:1] == "O":
            m = re.match(r"(\d{4}) (\w{3})\s+(\d+)", r["Launch_Date"])
            r["d"] = f"{m[1]}-{MON[m[2]]:02d}-{int(m[3]):02d}"
            R.append(r)
    ours = lambda r: r["LV_Type"].startswith(("Falcon", "Starship"))  # noqa: E731
    year = R[-1]["d"][:4] if R[-1]["d"][5:7] != "01" else str(int(R[-1]["d"][:4]) - 1)      # January still shows the year just ended
    assert len(R) > 2300 and int(year) >= 2026, (len(R), year)
    ys = {}
    for r in R:
        y = ys.setdefault(r["d"][:4], [0, 0, 0.0, 0.0])
        y[0] += 1
        y[1] += ours(r)
        if not r["LV_Type"].startswith("Starship"):                  # test flights are logged with the ship's own mass
            y[2] += float(r["OrbPay"] or 0)
            y[3] += float(r["OrbPay"] or 0) * ours(r)
    fam = collections.Counter()
    for r in R:
        if r["d"][:4] == year:
            v = r["LV_Type"]
            fam[next((k for k in ("Falcon", "Starship", "Chang Zheng", "Electron", "Soyuz", "Ariane", "Atlas", "Vulcan", "New Glenn", "Zhuque", "Kuaizhou", "Lijian", "Jielong", "Vega", "H3", "PSLV", "LVM3") if v.startswith(k)), "other")] += 1
    cum = {}
    for r in R:
        if ours(r) and int(year) - 3 <= int(r["d"][:4]) <= int(year):
            cum.setdefault(r["d"][:4], []).append(dt.date.fromisoformat(r["d"]).timetuple().tm_yday)
    bo, age = collections.defaultdict(list), {}
    for r in R:
        for b, n in re.findall(r"B(\d{4})\.(\d+)", r["Flight_ID"]):
            bo[b].append((int(n), r["d"]))
            if r["LV_Type"] == "Falcon 9":
                age.setdefault(r["d"][:4], []).append(int(n))
    top = sorted(([b, max(v)[0], max(v)[1]] for b, v in bo.items()), key=lambda q: (-q[1], q[2]))[:10]
    gap = []
    for v in bo.values():
        v.sort()
        gap += [(dt.date.fromisoformat(b[1]) - dt.date.fromisoformat(a[1])).days for a, b in zip(v, v[1:]) if b[1][:4] == year]
    gap.sort()
    a = age[year]
    gov = re.compile(r"USSF|NROL|USA |Tranche|T\dT|SDA|GPS|WGS|Starshield|SBST|TOPAZ")

    def kind(r):
        n = r["Flight"] + " " + r["Mission"]
        return "ship" if r["LV_Type"].startswith("Starship") else "star" if "Starlink" in n else "crew" if "ISS" in r["Category"] else "gov" if gov.search(n) else "com"

    def name(r):
        return re.sub(r"\s+", " ", r["Mission"] if r["Mission"][:1] not in "-" and not re.match(r"USSF|NROL|Starship", r["Flight"]) else r["Flight"])
    qk = {}
    for r in R:
        if ours(r) and int(r["d"][:4]) >= int(year) - 1:
            qk.setdefault(f"{r['d'][:4]}Q{(int(r['d'][5:7]) + 2) // 3}", collections.Counter())[kind(r)] += 1
    mine = [r for r in R if ours(r)]
    return dict(got=dt.datetime.now(dt.timezone.utc).isoformat(), day=R[-1]["d"], y=year, ys=[[y, *(round(v) for v in q)] for y, q in sorted(ys.items())], fam=fam.most_common(), cum=cum, top=top, nb=len({b for b, v in bo.items() if max(v)[1][:4] == year}), gap=[gap[len(gap) // 2], gap[0]], old10=round(sum(n > 10 for n in a) / len(a) * 100), age=round(sum(a) / len(a), 1),
                pads=collections.Counter(r["Launch_Pad"] for r in mine if r["d"][:4] == year).most_common(), kind=collections.Counter(kind(r) for r in mine if r["d"][:4] == year), qk=qk, last=[[r["d"], r["LV_Type"], name(r), r["Launch_Pad"], (re.findall(r"B\d{4}\.(\d+)", r["Flight_ID"]) or [None])[0]] for r in mine[-10:]][::-1])


def star(old):
    t = get("https://planet4589.org/space/con/star/stats.html").decode("utf-8", "replace")
    i = t.index("Total Star")
    n = [int(v) for v in re.findall(r">\s*(\d+)\s*<", re.sub(r"<(?!/?T)[^>]*>", "", t[i:i + 2500]))][:19]
    assert 12000 < n[0] < 60000 and n[5] + n[6] == n[0] and n[6] > 9000, n
    out = dict(got=dt.date.today().isoformat(), launched=n[0], down=n[5], orbit=n[6], working=n[10], ops=n[18])
    h = dict((old or {}).get("h", {}))
    h[out["got"][:7]] = [out["orbit"], out["ops"]]
    return dict(out, h=h)


def nxt(old):
    if old and old.get("got", "") >= (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=9)).isoformat():
        return old
    j = json.loads(get("https://ll.thespacedevs.com/2.2.0/launch/upcoming/?search=SpaceX&limit=25&mode=list&hide_recent_previous=true"))
    r = [[x["net"], x["name"], x["status"]["abbrev"], (x.get("net_precision") or {}).get("abbrev") if isinstance(x.get("net_precision"), dict) else None, x.get("pad")] for x in j["results"] if x.get("lsp_name", "") == "SpaceX"]
    assert r
    return dict(got=dt.datetime.now(dt.timezone.utc).isoformat(), n=j["count"], r=r)


def main():
    D = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    want = sys.argv[1:]
    for f in (px, launch, star, nxt):
        k = "next" if f is nxt else f.__name__
        if want and k not in want:
            continue
        try:
            D[k] = f(D.get(k))
            print("ok", k)
        except Exception as e:  # noqa: BLE001
            print(f"spacex: {k} kept from the last run: {type(e).__name__} {e}")
    json.dump(D, open(OUT, "w", encoding="utf-8", newline=""), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
