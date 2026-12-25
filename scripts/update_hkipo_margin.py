#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Margin-subscription multiples for Hong Kong IPOs still in their offer period
(孖展认购倍数).

The final over-subscription figure only appears with the allotment results,
a day or two after the book closes. While the book is open the number people
watch is the margin multiple: how many times the public tranche the brokers'
margin loans already cover.

First choice is Vbkr (華盛証券, an SFC-licensed broker), whose public IPO list
prints a running estimate of the whole market all day. Its robots.txt allows
every path and a plain GET reads it. When a bot check answers instead (it did
on 2026-12-22), nothing is tried against it: that run uses the second source
and the next slot simply asks again.

Second is Zhitong Finance (智通财经), which reports how much brokers have lent
for each open book: a round-up every trading evening (新股孖展统计) and now and then a story
on a single IPO. Its robots.txt allows every path. Only the amounts are taken;
the multiple is worked out here as

    amount lent / (shares in the public tranche x top of the offer price)

because the printed multiple is sometimes left over from the day before
(06678 on 2026-12-22). When the two disagree the amount has to look like a
continuation of the last reading, otherwise it is skipped.

Both count the same broker loans: 06155 was 165.51x and 03917 141.61x in either
source on the afternoon of 2026-12-22.

Everything else is already on hand: the list of open books, the closing and
listing dates and the public tranche come from data/hkipo.json, prospectus
links from HKEX's own new-listing page (read only when a link is missing).

Writes data/hkipo_margin.json:

    {"changed_utc": "...", "source": "...",
     "rows": {"09875": {"name": "...", "rate": 219.72, "phase": "open",
                        "close": "2026-12-23 10:00", "list_date": "2026-12-29",
                        "prospectus": "https://...pdf",
                        "hist": [["2026-12-21T07:30Z", 180.1], ...]}}}

`changed_utc` is the time of the newest reading, `source` the page it came from;
with Vbkr an unchanged multiple is still current, so only changes are kept. The file is rewritten only
when something moves. Exit code 0 either way; 2 when neither source could be
read, in which case dates and phases are still brought up to date.

    python scripts/update_hkipo_margin.py
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "hkipo_margin.json")
IPO = os.path.join(ROOT, "data", "hkipo.json")
SITE = "https://www.zhitongcaijing.com"
URL = SITE + "/shares.html"
VBKR = "https://www.vbkr.com/ipo/hk/v2/ipo-hk-index"
HKEX = ("https://www2.hkexnews.hk/New-Listings/New-Listing-Information/"
        "Main-Board?sc_lang=zh-HK")
UA = "static-site-build/1.0 (python-urllib)"
HKT = datetime.timezone(datetime.timedelta(hours=8))
MARGIN_CLOSE = "10:00"  # brokers stop margin applications on closing morning
KEEP_DAYS = 45          # history is kept this long after listing
HIST_MAX = 200          # points per IPO; a book is open for about a week

ITEM_RE = re.compile(r'info-item-content-title.*?href="([^"]+)"[^>]*>(.*?)</a>'
                     r'.*?<span>(\d{4}-\d\d-\d\d \d\d:\d\d)</span>', re.S)
NAME_RE = re.compile(r"([^\s、，。；：()（）|｜]+)[(（](\d{5})(?:\.HK)?[)）]")
LENT_RE = re.compile(r"为([^，。；]{1,40}?)(?:合计)?借出(?:孖展)?([\d.]+)\s*亿(?:港元|元)?"
                     r"(?:孖展)?(?:，(?:超购|超额认购)[^\d，。；]{0,4}([\d.]+)\s*倍)?")
ONE_RE = re.compile(r"(?:融资|孖展)(?:融资)?(?:申购|认购)?(?:金额|总额|额)"
                    r"[^，。；\d]{0,8}([\d.]+)\s*亿")
TIMES_RE = re.compile(r"([\d.]+)\s*倍")


def fetch(url, tries=3):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9", "Accept": "text/html"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            if attempt == tries - 1:
                raise
            print(f"  retry: {str(e)[:60]}", flush=True)
            time.sleep(3 * (attempt + 1))


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


# ── the Nuxt state is `(function(a,b,...){return {...}}(v1,v2,...))`; values
# that repeat are hoisted into parameters, so a field may read `applyEndTime:r`
# and the date sits in the argument list. Resolve those, nothing else.
STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')


def js_str(s):
    return json.loads('"' + s + '"')


def split_args(src):
    """Top-level comma split of a JS argument list of plain literals."""
    out, depth, cur, i = [], 0, [], 0
    while i < len(src):
        ch = src[i]
        if ch == '"':
            m = STR_RE.match(src, i)
            cur.append(m.group(0))
            i = m.end()
            continue
        if ch in "[{(":
            depth += 1
        elif ch in "]})":
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    if cur:
        out.append("".join(cur).strip())
    return out


def literal(tok):
    if tok.startswith('"'):
        return js_str(tok[1:-1])
    if tok in ("true", "false"):
        return tok == "true"
    if tok in ("null", "void 0", ""):
        return None
    try:
        return float(tok)
    except ValueError:
        return tok


def vbkr(doc):
    """[{code, rate}] from the state the page is rendered with, or ValueError when
    something else (a bot check, a new layout) came back instead."""
    i = doc.find("window.__NUXT__")
    if i < 0:
        raise ValueError("no __NUXT__ state")
    j = doc.find("</script>", i)
    js = doc[i:j]
    m = re.match(r"window\.__NUXT__=\(function\(([^)]*)\)\{", js)
    if not m:
        raise ValueError("unexpected __NUXT__ shape")
    params = m.group(1).split(",")
    k = js.rfind("}(")
    end = js.rfind("))")
    args = [literal(t) for t in split_args(js[k + 2:end])]
    env = dict(zip(params, args))
    body = js[m.end():k]

    def val(obj, key):
        mm = re.search(r"[{,]" + key + r':("(?:[^"\\]|\\.)*"|[\w$.]+)', obj)
        if not mm:
            return None
        t = mm.group(1)
        if t.startswith('"'):
            return js_str(t[1:-1])
        if re.fullmatch(r"[A-Za-z_$][\w$]*", t) and t not in ("true", "false", "null"):
            return env.get(t)
        return literal(t)

    rows = []
    for lst, phase in (("enableApplyList", "open"), ("prepareListed", "pending")):
        a = body.find(lst + ":[")
        if a < 0:
            continue
        # walk the array, one top-level {...} at a time
        p, depth, start = a + len(lst) + 2, 0, None
        while p < len(body):
            ch = body[p]
            if ch == '"':
                p = STR_RE.match(body, p).end()
                continue
            if ch == "{":
                if depth == 0:
                    start = p
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0 and start is not None:
                    obj = body[start:p + 1]
                    code = val(obj, "securityCode") or ""
                    mc = re.match(r"(\d{5})\.HK", str(code))
                    rate = val(obj, "applyRate")
                    try:
                        rate = float(rate) if rate not in (None, "", "--") else None
                    except (TypeError, ValueError):
                        rate = None
                    if mc:
                        rows.append({"code": mc.group(1), "phase": phase, "rate": rate})
                    start = None
            elif ch == "]" and depth == 0:
                break
            p += 1
    return rows


def articles(doc):
    """[(url, title, published)] from the IPO news list, oldest first."""
    out = []
    for href, title, when in ITEM_RE.findall(doc):
        t = datetime.datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=HKT)
        out.append((href if href.startswith("http") else SITE + href, plain(title), t))
    return sorted(out, key=lambda x: x[2])


def body(doc):
    m = re.search(r'<div class="news-body-content">(.*?)<div class="news-declare-box">', doc, re.S)
    if not m:
        raise ValueError("no article body")
    return plain(m.group(1))


def near(rate, printed):
    """Does a printed multiple agree with ours? 'X times over-subscribed' is
    one less than 'covered X times', and stories use both."""
    return any(abs(rate - p) <= max(0.06, 0.02 * rate) for p in (printed, printed + 1))


def roundup(text, tranche, last):
    """{code: multiple} from an evening round-up."""
    names = {}
    for name, code in NAME_RE.findall(text):
        for n in (name, re.sub(r"^[及和与]", "", name)):
            names[n] = code
    out = {}
    for who, amt, printed in LENT_RE.findall(text):
        code = names.get(who.strip())
        if not tranche.get(code):
            continue
        rate = float(amt) * 1e8 / tranche[code]
        if printed and not near(rate, float(printed)):
            prev = last.get(code)
            ok = prev and prev * 0.95 <= rate <= prev * 30
            print(f"  {code}: printed {printed}x, amount gives {rate:.2f}x"
                  f" -> {'using the amount' if ok else 'skipped'}")
            if not ok:
                continue
        out[code] = round(rate, 2)
    return out


def single(title, text, tranche):
    """{code: multiple} from a story about one IPO; the amount counts only if a
    multiple in the same story confirms it."""
    codes = {c for _, c in NAME_RE.findall(title)}
    if len(codes) != 1:
        return {}
    code = codes.pop()
    m = ONE_RE.search(text)
    if not (m and tranche.get(code)):
        return {}
    rate = float(m.group(1)) * 1e8 / tranche[code]
    if any(near(rate, float(x)) for x in TIMES_RE.findall(text)):
        return {code: round(rate, 2)}
    print(f"  {code}: story amount gives {rate:.2f}x, no matching multiple -> skipped")
    return {}


def prospectuses(doc):
    """{code: prospectus PDF} from HKEX's list: the columns are code, company,
    announcement, prospectus, allotment results."""
    out = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", doc, re.S):
        td = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(td) < 4 or not re.fullmatch(r"\d{1,5}", plain(td[0])):
            continue
        m = re.search(r'href="(https://www1\.hkexnews\.hk/[^"]+\.pdf)"', td[3])
        if m:
            out[plain(td[0]).zfill(5)] = m.group(1)
    return out


def main():
    now = datetime.datetime.now(HKT)
    try:
        prev = json.load(open(OUT, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        prev = {}
    old = prev.get("rows", {})
    new, tranche = {}, {}
    for r in json.load(open(IPO, encoding="utf-8")).get("upcoming", []):
        code, o = r["code"], old.get(r["code"], {})
        close = o.get("close")
        if r.get("close_date"):
            close = r["close_date"].replace("/", "-") + " " + MARGIN_CLOSE
        listing = (r.get("list_date") or "").replace("/", "-") or o.get("list_date")
        phase = ("done" if listing and listing <= now.date().isoformat() else
                 "pending" if close and close <= now.strftime("%Y-%m-%d %H:%M") else "open")
        new[code] = {"name": r["name"], "rate": o.get("rate"), "phase": phase, "close": close,
                     "list_date": listing, "prospectus": o.get("prospectus"),
                     "hist": list(o.get("hist", []))}
        if r.get("public_shares") and r.get("price_hi"):
            tranche[code] = r["public_shares"] * r["price_hi"]
    # IPOs that have left the table keep their last reading for a while, so the
    # page can still show what the book looked like at the end
    cutoff = (now.date() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    for code, o in old.items():
        if code not in new and (o.get("list_date") or "9999") >= cutoff:
            new[code] = {**o, "phase": "done"}

    if any(not v.get("prospectus") for v in new.values() if v["phase"] != "done"):
        try:
            links = prospectuses(fetch(HKEX))
            for code, v in new.items():
                v["prospectus"] = v.get("prospectus") or links.get(code)
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] HKEX list unreadable: {e}", file=sys.stderr)

    failed = 0
    live = {c for c, v in new.items() if v["phase"] != "done"}
    try:
        doc = fetch(VBKR, tries=1)
        live_now = {r["code"]: r["rate"] for r in vbkr(doc) if r["rate"] is not None and r["code"] in live}
        if live and not live_now:
            raise ValueError("no multiples on the page")
        source = VBKR
    except Exception as e:  # noqa: BLE001
        print(f"[WARN] Vbkr not readable ({str(e)[:80]}); using Zhitong", file=sys.stderr)
        live_now, source = {}, URL
    stamp = now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    for code, rate in live_now.items():
        if new[code]["rate"] != rate:
            new[code]["hist"] = (new[code]["hist"] + [[stamp, rate]])[-HIST_MAX:]
            new[code]["rate"] = rate
    since = {c: (new[c]["hist"][-1][0] if new[c]["hist"] else "") for c in live}
    try:
        items = articles(fetch(URL)) if source == URL else []
        if not items and source == URL:
            raise ValueError("no stories found, layout changed?")
    except Exception as e:  # noqa: BLE001
        print(f"[WARN] news list unreadable: {e}", file=sys.stderr)
        items, failed = [], 2
    for url, title, when in items:
        stamp = when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        if "孖展统计" in title:
            want = {c for c in live if since[c] < stamp}
        elif re.search("孖展|融资|认购|超购", title):
            want = {c for _, c in NAME_RE.findall(title) if c in live and since[c] < stamp}
        else:
            continue
        if not want or now - when > datetime.timedelta(days=10):
            continue
        try:
            text = body(fetch(url))
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] {url}: {e}", file=sys.stderr)
            continue
        last = {c: new[c]["rate"] for c in live}
        got = (roundup(text, tranche, last) if "孖展统计" in title
               else single(title, text, tranche))
        print(f"  {stamp} {title[:30]}: {got}")
        for code in want & set(got):
            if new[code]["rate"] != got[code]:
                new[code]["hist"] = (new[code]["hist"] + [[stamp, got[code]]])[-HIST_MAX:]
                new[code]["rate"] = got[code]
            since[code] = stamp

    print("  " + ", ".join(f'{c} {v["rate"]} {v["phase"]}' for c, v in new.items()))
    if new == old and prev.get("source") == source:
        print("  no change")
        return failed
    stamps = [v["hist"][-1][0] for v in new.values() if v.get("hist")]
    payload = {"changed_utc": max(stamps) if stamps else prev.get("changed_utc"),
               "source": source, "rows": new}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print(f"  wrote {OUT}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
