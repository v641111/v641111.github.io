# -*- coding: utf-8 -*-
"""Finds Chinese-language YouTube channels by rule instead of by hand, through YouTube's own Data API. Called by update_creators.py once a day.

Three ways in, every day a different part of the work, so that within a week or so every term has been searched and it starts again:
1. search.list: the most viewed videos of the last 30 days for a term (content/find_creators.json, by kind, simplified and traditional,
   in six regions), and the channels behind them. This is what people are watching now. 100 searches a day are free; 90 are used.
2. channelSections.list: the channels that a listed channel recommends on its own page. 1 unit each.
3. channels.list for everything met: subscribers, title, description. 1 unit for 50.
What gets in: Chinese title or description, at least `min` subscribers, a new video in the last `days` days, and no mark of a broadcaster,
newspaper, record label, party or politician in office (`hold`). Those go to D['held'] with the reason, to be looked at; `allow` lets one in, `block` keeps one out.
D['found'][channel id] = [title, kind of the terms that led here, country, handle, day it was found]; D['met'][id] = [day, reason] for what was turned down, forgotten after 30 days.
The kind shown on the page (kind(), once YouTube has accepted our use) also counts the words in the channel's own title and description.
"""
import collections
import datetime as dt
import json
import os
import re
import time

from t2s import t2s

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CJK, KANA, HANGUL = re.compile(r"[一-鿿]"), re.compile(r"[぀-ヿ]"), re.compile(r"[가-힯]")


def load():
    with open(os.path.join(ROOT, "content", "find_creators.json"), encoding="utf-8") as f:
        return json.load(f)


def norm(s):
    return re.sub(r"[\W_]", "", t2s(s or "")).lower()


def chinese(s):
    """Written in Chinese, and not Japanese (which has kana between the characters) or Korean."""
    c = len(CJK.findall(s))
    return c >= 2 and len(KANA.findall(s)) < c * .15 and len(HANGUL.findall(s)) < c * .3


def kind(F, text, votes):
    """Title and description count three for each word of a kind, the searches that led here one each."""
    n = collections.Counter(votes)
    s = t2s(text).lower()
    for t, words in F["kinds"].items():
        n[t] += 3 * sum(w in s for w in words)
    return max(F["kinds"], key=lambda t: n[t]) if any(n.values()) else "ent"


def mark(F, title, text=""):
    """The word that marks a broadcaster, company, party and so on, or ''."""
    title, text = t2s(title).lower(), t2s(title + " " + text).lower()
    return next((w for w in F["hold"] if w in title), "") or next((w for w in F["hold_text"] if w in text), "")


def jobs(F):
    """Every search there is: (kind, words, region). The regions change fastest, so that one day covers many kinds."""
    L = [(t, q, r) for t, Q in F["terms"].items() for q in Q for r in F["regions"]]
    return sorted(L, key=lambda j: (F["terms"][j[0]].index(j[1]), F["regions"].index(j[2]), j[0]))


def find(C, D, ask, today, known, names):
    """ask(what, **parameters) -> items. known: {channel id: key} of the channels listed by hand or from a wiki;
    names: {plain name: key} of those whose address is not known yet. Meeting one of them gives its address, not a second row."""
    F = load()
    found, met, held = D.setdefault("found", {}), D.setdefault("met", {}), D.setdefault("held", {})
    for L in (met, held):
        for c in [c for c, r in L.items() if (today - dt.date.fromisoformat(r[0])).days >= 30]:
            del L[c]
    for c in [c for c in found if c in known or c in F["block"]]:
        del found[c]
    votes, stop = collections.defaultdict(collections.Counter), ""
    done = D.setdefault("find", {"job": 0, "asked": {}})
    try:
        # 1. what is watched now
        J = jobs(F)
        since = (today - dt.timedelta(30)).isoformat() + "T00:00:00Z"
        for _ in range(min(F["searches"], len(J))):
            t, q, r = J[done["job"] % len(J)]
            for v in ask("search", part="snippet", type="video", order="viewCount", q=q, regionCode=r, relevanceLanguage="zh-Hans" if q == t2s(q) else "zh-Hant", publishedAfter=since, maxResults=50):
                votes[v["snippet"]["channelId"]][t] += 1
            done["job"] += 1
            time.sleep(F["pause"])                                      # all at once is refused after some 90 searches
    except SystemExit as e:                                             # the day's free searches are used up, or no answer: go on with what there is
        stop = re.sub(r"\s+", " ", str(e))
    try:
        # 2. whom they recommend; each channel once in 30 days
        asked = done["asked"]
        for c in [c for c, d in asked.items() if (today - dt.date.fromisoformat(d)).days >= 30]:
            del asked[c]
        zh = {"h:" + r["k"] for r in C["yt_hand"] if r["l"] == "zh"} | {f"{r[0]}:{r[1]}" for r in C["youtube"] if r[6] == "zh"}
        for c in [c for c in [*(c for c, k in known.items() if k in zh), *found] if c not in asked][:F["sections"]]:
            for s in ask("channelSections", part="contentDetails,snippet", channelId=c):
                for o in s.get("contentDetails", {}).get("channels", []):
                    votes[o]["?"] += 1
            asked[c] = today.isoformat()
    except SystemExit as e:
        stop = re.sub(r"\s+", " ", str(e))
    # 3. who they are
    new, n = [c for c in votes if c not in known and c not in found and c not in met and c not in held and c not in F["block"]], 0
    try:
        for i in range(0, len(new), 50):
            for c in ask("channels", part="snippet,statistics,contentDetails", id=",".join(new[i:i + 50]), maxResults=50):
                s, z, cid = c["snippet"], c["statistics"], c["id"]
                text = s["title"] + " " + s.get("description", "")
                no = lambda why: met.__setitem__(cid, [today.isoformat(), why])  # noqa: E731, B023
                if z.get("hiddenSubscriberCount") or int(z.get("subscriberCount") or 0) < F["min"]:
                    no("small")
                elif norm(s["title"]) in names:
                    D["ids"][names[norm(s["title"])]] = cid
                elif not chinese(s["title"] if len(CJK.findall(s["title"])) > 1 else text):
                    no("language")
                else:
                    up = ask("playlistItems", part="contentDetails", playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=5)
                    last = max((v["contentDetails"].get("videoPublishedAt", "") for v in up), default="")[:10]
                    why = mark(F, s["title"], text)
                    if last < (today - dt.timedelta(F["days"])).isoformat():
                        no("stopped")
                    elif why and cid not in F["allow"]:
                        held[cid] = [today.isoformat(), why]
                    else:
                        v = votes[cid]
                        v.pop("?", None)
                        found[cid] = [s["title"], max(v, key=v.get) if v else "", s.get("country", ""), s.get("customUrl", ""), today.isoformat()]
                        n += 1
    except SystemExit as e:
        stop = re.sub(r"\s+", " ", str(e))
    print(f"creators: {n} new channels found, {len(found)} in all, {len(held)} held back, {len(votes)} met today; search {done['job'] % len(jobs(F))} of {len(jobs(F))}", stop)
