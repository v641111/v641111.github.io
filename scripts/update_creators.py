# -*- coding: utf-8 -*-
"""Subscribers, views and followers for /industry/creators/ -> data/creators.json. Once a day at most; about 25 requests, a minute and a half.

    python scripts/update_creators.py [--force]

Which channels and accounts: content/creators.json. YouTube figures come from the info box of each creator's Wikipedia page
(CC BY-SA), which editors copy from the channel with a date; X followers, and subscribers of some channels
without a page, from Wikidata (CC0) and Wikipedia's list of the
most-followed accounts. No page of YouTube or X is read: their terms do not allow automated reading.

With the key YT_API_KEY in the environment (a GitHub secret, kept nowhere else) YouTube's own Data API is read too, once a day, about
1,000 of the 10,000 units that are free. How far is set by `yt_api` in content/creators.json:
  off   nothing is asked, even with a key
  find  new Chinese channels are found by rule (find_creators.py) and only collected: no figure is kept and the page does not change,
        because kinds, rankings and income from API data count as derived metrics
  full  found channels join the ranking; every channel gets its figures daily, with a point a week for 36 months. Only for audited
        clients whose use as analytics YouTube has accepted, so this must not be set before that
https://developers.google.com/youtube/terms/derived-metrics-policy
Every dated reading is kept, because the views of a month are the difference between two of them. A reading that jumps in a
way no channel does (a typing slip or vandalism) is left out until a later one replaces it.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import find_creators

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "creators.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}
KEEP = 14                                                               # readings kept for each channel


def api(host, **p):
    """One request at a time, slowly: the wikis limit an address that hurries."""
    for i in range(4):
        time.sleep(3)
        try:
            q = urllib.request.Request(f"https://{host}/w/api.php?" + urllib.parse.urlencode(dict(p, format="json", formatversion=2)), headers=UA)
            return json.load(urllib.request.urlopen(q, timeout=30))
        except urllib.error.HTTPError as e:
            time.sleep(min(90, int(e.headers.get("Retry-After") or 20) + 2))
        except (OSError, ValueError):
            time.sleep(10)
    raise SystemExit(f"creators: {host} does not answer, last figures kept")


# ---------------------------------------------------------------- reading an info box
def clean(s):
    s = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?(</ref>|$)", "", s or "", flags=re.S).replace("&nbsp;", " ").replace("{{nbsp}}", " ")
    return re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s).strip()


def num(s):
    """'533 million', '1,234,567', '24億5003萬1705次', '671萬'."""
    s = re.sub(r"\{\{(?:nowrap|formatnum:?|val)\|?|\}\}|[,，]", "", clean(s))
    m = re.search(r"(\d+(?:\.\d+)?)\s*[億亿]\s*(?:(\d+(?:\.\d+)?)\s*[萬万])?\s*(\d+)?", s)
    if m:
        return float(m[1]) * 1e8 + float(m[2] or 0) * 1e4 + float(m[3] or 0)
    m = re.search(r"(\d+(?:\.\d+)?)\s*[萬万]\s*(\d+)?", s)
    if m:
        return float(m[1]) * 1e4 + float(m[2] or 0)
    m = re.search(r"(\d+(?:\.\d+)?)\s*(billion|million|thousand|[BMK]\b)?", s, re.I)
    return float(m[1]) * {"b": 1e9, "m": 1e6, "t": 1e3, "k": 1e3}.get((m[2] or " ")[0].lower(), 1) if m else None


MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def date(s):
    s = clean(s)
    m = re.search(r"(20\d\d)\s*[年|\-/.]\s*(\d{1,2})\s*[月|\-/.]\s*(\d{1,2})", s)
    if m:
        a = m[1], m[2], m[3]
    elif m := re.search(r"([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)", s):
        a = m[3], MON.get(m[1].lower(), 0), m[2]
    elif m := re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3})[a-z]*,?\s+(20\d\d)", s):
        a = m[3], MON.get(m[2].lower(), 0), m[1]
    elif m := re.search(r"(\d{1,2})/(\d{1,2})/(20\d\d)", s):
        a = (m[3], m[1], m[2]) if int(m[1]) <= 12 else (m[3], m[2], m[1])
    else:
        return None
    try:
        d = dt.date(*map(int, a))
    except ValueError:
        return None
    return d.isoformat() if d <= dt.date.today() + dt.timedelta(1) else None


def reading(w):
    """[day, subscribers, views] of the main channel in a page's info box, or None."""
    f = {}
    for m in re.finditer(r"\|\s*([a-z_ ]+\d?)\s*=[ \t]*([^\n]*)", w):
        f.setdefault(m[1].strip(), m[2])
    g = lambda *k: next((f[x] for x in k if clean(f.get(x, ""))), "")  # noqa: E731
    d, s, v = date(g("youtube_view_date", "youtube_subscriber_date", "stats_update")), num(g("youtube_subscribers")), num(g("youtube_views"))
    return [d, int(s), int(v)] if d and s and v else None


def since(w):
    """The year the creator started, from the info box; None if it is missing or the creator has stopped."""
    m = re.search(r"\|\s*(?:youtube_|channel_)?years_active\d?\s*=[ \t]*([^\n]*)", w)
    s = clean(m[1]) if m else ""
    y = re.findall(r"20[012]\d", s)
    if not y or "inactive" in s or (len(y) > 1 and not re.search("至今|現|现|present|now", s)):
        return None
    return int(y[0])


def believable(old, new):
    """No channel loses a tenth of its views or triples them between two readings a few months apart."""
    if not old:
        return True
    d = max(30, (dt.date.fromisoformat(new[0]) - dt.date.fromisoformat(old[0])).days)
    return old[2] * .97 <= new[2] <= old[2] * (1.5 + d / 200) and old[1] * .8 <= new[1] <= old[1] * (1.4 + d / 200)


# ---------------------------------------------------------------- the two platforms
def youtube(C, D):
    H, bad = D.setdefault("yt", {}), []
    for w in ("en", "zh"):
        T = [r[1] for r in C["youtube"] if r[0] == w]
        for i in range(0, len(T), 40):
            r = api(f"{w}.wikipedia.org", action="query", titles="|".join(T[i:i + 40]), redirects=1, prop="revisions", rvprop="content", rvslots="main", rvsection=0)["query"]
            to = {x["from"]: x["to"] for k in ("normalized", "redirects") for x in r.get(k, [])}
            P = {p["title"]: p["revisions"][0]["slots"]["main"]["content"] for p in r["pages"] if "revisions" in p}
            for t in T[i:i + 40]:
                n = to.get(t, t)
                z = reading(P.get(to.get(n, n), ""))
                h = H.setdefault(f"{w}:{t}", [])
                if y := since(P.get(to.get(n, n), "")):
                    D.setdefault("since", {})[f"{w}:{t}"] = y
                if not z or (h and z[0] <= h[-1][0]):
                    continue
                if believable(h[-1] if h else None, z):
                    h.append(z)
                    del h[:-KEEP]
                else:
                    bad.append((t, h[-1], z))
    for k, o in C["also"].items():                                      # the other language's page is kept up better
        w, t = o.split(":", 1)
        p = api(f"{w}.wikipedia.org", action="query", titles=t, redirects=1, prop="revisions", rvprop="content", rvslots="main", rvsection=0)["query"]["pages"][0]
        z, h = reading(p["revisions"][0]["slots"]["main"]["content"]) if "revisions" in p else None, H.setdefault(k, [])
        if z and (not h or z[0] > h[-1][0]) and believable(h[-1] if h else None, z):
            h.append(z)
            del h[:-KEEP]
    for b in bad:
        print("creators: reading left out", *b)


def ask_youtube(key, what="channels", **p):
    """The key goes in a header, so that no message ever shows it."""
    q = urllib.request.Request(f"https://www.googleapis.com/youtube/v3/{what}?" + urllib.parse.urlencode(p), headers=dict(UA, **{"X-Goog-Api-Key": key}))
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(q, timeout=30)).get("items", [])
        except urllib.error.HTTPError as e:
            if e.code == 404:                                           # this one channel or list is gone
                return []
            t = e.read()[:600].decode("utf-8", "replace")
            if e.code == 403 and what in ("channelSections", "playlistItems") and "quota" not in t.lower() and "ratelimit" not in t.lower():      # this one is private
                return []
            if e.code < 500:                                            # a wrong key or a used-up quota does not get better by asking again
                raise SystemExit(f"YouTube API answers {e.code}: {t[:500]}") from None
        except (OSError, ValueError):
            pass
        time.sleep(5 * (i + 1))
    raise SystemExit("YouTube API does not answer")


def youtube_api(C, D, key):
    """D['api'][channel] = [[day, subscribers, views], ...], a point a week and today's; a channel that is gone is forgotten.
    Channels found by rule have the key c:<channel id>."""
    full, today = C["yt_api"] == "full", dt.datetime.now(dt.timezone.utc).date()
    U = {f"{r[0]}:{r[1]}": D["url"].get(f"{r[0]}:{r[1]}", "") for r in C["youtube"]} | {"h:" + r["k"]: r["u"] for r in C["yt_hand"]}
    ids = D["ids"] = {k: v for k, v in D.get("ids", {}).items() if k in U}
    for k, u in U.items():
        u = urllib.parse.unquote(re.sub(r"^.*youtube\.com/", "", u or "")).split("?")[0].strip("/} ")
        if m := re.match(r"channel/(UC[\w-]{22})", u):
            ids[k] = m[1]
        elif u and k not in ids:
            n = re.sub(r"^(c|user)/", "", u).split("/")[0]
            r = ask_youtube(key, part="id", forUsername=n) if u.startswith("user/") else ask_youtube(key, part="id", forHandle=n)
            if r:
                ids[k] = r[0]["id"]
            else:
                print("creators: no channel at this address", k, u)
    names = {find_creators.norm(n): k for k, n in [(f"{r[0]}:{r[1]}", n) for r in C["youtube"] for n in r[2:4]] + [("h:" + r["k"], r[z]) for r in C["yt_hand"] for z in ("en", "zh")] if k not in ids}
    find_creators.find(C, D, lambda what, **p: ask_youtube(key, what, **p), today, {c: k for k, c in ids.items()}, names)
    G = {"c:" + c: c for c in D["found"]} | (ids if full else {})
    A, new, L = D.get("api", {}) if full else {}, {}, sorted(set(G.values()))
    S, rules = {}, find_creators.load()
    for i in range(0, len(L), 50):
        for c in ask_youtube(key, part="snippet,statistics", id=",".join(L[i:i + 50]), maxResults=50):
            z = c["statistics"]
            if not z.get("hiddenSubscriberCount") and int(z.get("viewCount") or 0) and int(z.get("subscriberCount") or 0):
                S[c["id"]] = [today.isoformat(), int(z["subscriberCount"]), int(z["viewCount"])]
            if c["id"] in D["found"]:
                f, s = D["found"][c["id"]], c["snippet"]
                f[0], f[2], f[3] = s["title"], s.get("country", ""), s.get("customUrl", "")      # names may be kept 30 days at most: renewed daily
                if c["id"] not in rules["allow"] and (why := find_creators.mark(rules, s["title"], s.get("description", ""))):      # a rule added since
                    D["held"][c["id"]] = [today.isoformat(), why]
                    S.pop(c["id"], None)
                if full:
                    f[1] = find_creators.kind(rules, s["title"] + " " + s.get("description", ""), {f[1]: 1} if f[1] else {})
    for c in [c for c in D["found"] if c not in S]:
        del D["found"][c]
    for k, c in G.items():
        if c in S:
            h = [r for r in A.get(k, []) if (today - dt.date.fromisoformat(r[0])).days < 1080 and r[0] < S[c][0]]
            if len(h) > 1 and (dt.date.fromisoformat(h[-1][0]) - dt.date.fromisoformat(h[-2][0])).days < 7:
                h.pop()                                                 # yesterday's point, unless a week has passed since the one before it
            new[k] = h[-60:] + [S[c]]
    D["api"] = new if full else {}
    print("creators: YouTube API", len(new), "of", len(G), "channels")


def x(C, D):
    """D['x'][handle] = [day, followers]; the newest of Wikidata, Wikipedia's list and the hand-kept figure wins.
    D['xh'][handle] = every dated reading met so far, oldest first: followers gained are the difference between two."""
    X, H = D.setdefault("x", {}), D.setdefault("xh", {})

    def put(h, day, n):
        h = h.lower()
        try:
            dt.date.fromisoformat(day)                                  # Wikidata also has days such as 2021-01-00
        except ValueError:
            return
        if h in want and n and day not in [r[0] for r in H.setdefault(h, [])]:
            H[h] = sorted(H[h] + [[day, int(n)]])[-KEEP:]
        if h in want and n and (h not in X or day > X[h][0]):
            X[h] = [day, int(n)]
    want = {r["h"].lower(): r for r in C["x"]}
    for r in C["x"]:
        if r.get("n"):
            put(r["h"], *r["n"])
    ids = sorted({r["q"] for r in C["x"] if r.get("q")})
    for i in range(0, len(ids), 50):
        E = api("www.wikidata.org", action="wbgetentities", ids="|".join(ids[i:i + 50]), props="claims")["entities"]
        for q, e in E.items():
            c, by = e.get("claims", {}), {}
            for s in c.get("P2002", []):
                for a in s.get("qualifiers", {}).get("P6552", []):
                    if "datavalue" in a and "datavalue" in s["mainsnak"]:
                        by[a["datavalue"]["value"]] = s["mainsnak"]["datavalue"]["value"]
            for s in c.get("P8687", []):
                k = s.get("qualifiers", {})
                if "P585" not in k or "datavalue" not in s["mainsnak"] or "datavalue" not in k["P585"][0]:
                    continue
                who = [by.get(a["datavalue"]["value"], a["datavalue"]["value"]) for p in ("P6552", "P2002") for a in k.get(p, []) if "datavalue" in a]
                if who:
                    put(who[0], k["P585"][0]["datavalue"]["value"]["time"][1:11], float(s["mainsnak"]["datavalue"]["value"]["amount"]))
    p = api("en.wikipedia.org", action="query", titles="List of most-followed Twitter accounts", redirects=1, prop="revisions", rvprop="content|timestamp", rvslots="main")["query"]["pages"][0]["revisions"][0]
    w = p["slots"]["main"]["content"]
    m = re.search(r"\{\{[Aa]s of\|(20\d\d)\|(\d{1,2})(?:\|(\d{1,2}))?", w)       # {{As of|2026|11}}
    day = f"{m[1]}-{int(m[2]):02}-{int(m[3] or 1):02}" if m else p["timestamp"][:10]
    for h, n in re.findall(r"\[https?://(?:x|twitter)\.com/(\w+)[^\]]*\].*?center\"\s*\|\s*([\d.]+)", w, re.S):
        put(h, day, float(n) * 1e6)


def wikidata(C, D):
    """D['wd'][k] = [[day, subscribers], ...] for the hand-kept channels with a Wikidata number `q`, oldest first."""
    want = {r["q"]: r for r in C["yt_hand"] if r.get("q")}
    ids, H = sorted(want), {}
    for i in range(0, len(ids), 50):
        for q, e in api("www.wikidata.org", action="wbgetentities", ids="|".join(ids[i:i + 50]), props="claims")["entities"].items():
            ch, c, by = want[q]["u"].split("/")[-1], e.get("claims", {}), {}
            for s in c.get("P8687", []) + c.get("P2397", []):           # the count is a statement of its own, or a qualifier of the channel
                k, v = s.get("qualifiers", {}), s["mainsnak"].get("datavalue", {}).get("value")
                own = isinstance(v, str)
                n = k.get("P3744", [{}])[0].get("datavalue", {}).get("value") if own else v
                who = v if own else k.get("P2397", [{}])[0].get("datavalue", {}).get("value")
                day = k.get("P585", [{}])[0].get("datavalue", {}).get("value", {}).get("time", "")[1:11]
                if who == ch and n and re.fullmatch(r"20\d\d-(?!00)\d\d-(?!00)\d\d", day):
                    by[day] = int(float(n["amount"]))
            h = []
            for d in sorted(by):
                if not h or h[-1][1] * .8 <= by[d] <= h[-1][1] * (1.4 + (dt.date.fromisoformat(d) - dt.date.fromisoformat(h[-1][0])).days / 60):
                    h.append([d, by[d]])
            if h:
                H[want[q]["k"]] = h[-KEEP:]
    D["wd"] = H


def wikidata_counts(C, D):
    """D['wq'][channel] = [day, subscribers] from Wikidata, for channels with a wiki page whose info box is older. Views are not kept there."""
    Q, W = ("SELECT ?t ?n ?d WHERE { VALUES ?t { %s } ?a schema:name ?t ; schema:isPartOf <https://%s.wikipedia.org/> ; schema:about ?i . "
            "?i p:P8687 ?f . ?f ps:P8687 ?n ; pq:P585 ?d ; pq:P2397 ?c }"), {}
    for w in ("en", "zh"):
        T = [r[1] for r in C["youtube"] if r[0] == w]
        for i in range(0, len(T), 120):
            names = {t.split("#")[0].replace("_", " "): t for t in T[i:i + 120]}
            q = Q % (" ".join(json.dumps(t, ensure_ascii=False) + "@" + w for t in names), w)
            for n in range(3):
                try:
                    r = urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode(dict(query=q, format="json")).encode(), UA)
                    for b in json.load(urllib.request.urlopen(r, timeout=60))["results"]["bindings"]:
                        W.setdefault(f"{w}:{names[b['t']['value']]}", []).append((b["d"]["value"][:10], int(float(b["n"]["value"]))))
                    break
                except (OSError, ValueError):
                    time.sleep(20 * (n + 1))
            else:
                return print("creators: Wikidata's query service does not answer, last counts kept")
            time.sleep(2)
    N, today = {}, dt.datetime.now(dt.timezone.utc).date().isoformat()
    for k, L in W.items():
        h = (D["yt"].get(k) or [None])[-1]
        # a person's second channel is there too: only a count that fits the last one of this channel
        ok = [x for x in L if h and h[0] < x[0] <= today and h[1] * .85 <= x[1] <= h[1] * (1.3 + (dt.date.fromisoformat(x[0]) - dt.date.fromisoformat(h[0])).days / 200)]
        if ok:
            day = max(x[0] for x in ok)
            N[k] = [day, min((x[1] for x in ok if x[0] == day), key=lambda n: abs(n - h[1]))]
    D["wq"] = N


def main():
    with open(os.path.join(ROOT, "content", "creators.json"), encoding="utf-8") as f:
        C = json.load(f)
    D = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            D = json.load(f)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    force, only = "--force" in sys.argv, "--youtube" in sys.argv          # --youtube: YouTube's interface alone (.github/workflows/creators.yml)
    key = C["yt_api"] != "off" and os.environ.get("YT_API_KEY", "").strip()
    if key and (force or D.get("asked") != today):                       # once a day, apart from the wikis: the key may come later in the day
        try:
            youtube_api(C, D, key)
            D["asked"] = today
        except (SystemExit, KeyError, ValueError) as e:                  # the page keeps the last figures, and the wikis are still read
            print("creators:", repr(e))
    elif only or D.get("read") == today and not force:
        return print("creators: nothing to do", "(no key)" if only and not key else "(already read today)")
    if not only and (force or D.get("read") != today):
        youtube(C, D)
        wikidata(C, D)
        wikidata_counts(C, D)
        x(C, D)
        D["read"] = today
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(D, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print("creators:", sum(bool(v) for v in D["yt"].values()), "channels,", len(D["x"]), "X accounts")


if __name__ == "__main__":
    main()
