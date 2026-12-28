# -*- coding: utf-8 -*-
"""Sector leaders of the mainland and Hong Kong markets: /zh/a-share/leaders/ (Chinese only) and /hk/leaders/, a page per sector.

    python scripts/leaders_cn.py            both markets, about a minute
    python scripts/leaders_cn.py a          one of them
    python scripts/leaders_cn.py hk --offline   rebuild from data/leaders_hk.json, without the network
    python scripts/leaders_cn.py hk --due       only once a session has closed that the pages do not show yet
    python scripts/leaders_cn.py --audit    texts to write, shares that may be missing from a list, texts at odds with results

content/leaders_a.txt and leaders_hk.txt hold the sectors, their sub-sectors, the candidates and what is said about each
company; the format is explained at the top of each. The first three by the chosen measure are the leaders:
  cap  market value of the whole company at this market's share price
  rev  revenue over four quarters, times the share of the named lines of business in the latest report that lists them
Look and behaviour are the US pages' (gen_leaders.py, assets/zx/leaders.css and .js).

Sources: Tencent quotes; daily closes from Tencent (mainland, adjusted for dividends) and Yahoo (Hong Kong, likewise);
results and lines of business from Eastmoney. data/leaders_<m>.json keeps what was last read, so a figure that cannot be
fetched stays as it was; without enough quotes or prices the pages are left alone.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["leaders_cn"]
import seo  # noqa: E402
import zx_ui as ui  # noqa: E402
from gen_leaders import RANK, lead_line, markets, mv, on, sp as _sp  # noqa: E402
from hk_market import get, quotes  # noqa: E402
from market_board import history, sym  # noqa: E402
sys.argv = _argv
esc = ui.esc
D = dt.date.fromisoformat
DOMAIN = "https://zxcapitalgroup.com"
CN = dt.timezone(dt.timedelta(hours=8))
API = "https://datacenter-web.eastmoney.com/api/data/v1/get?source=WEB&client=WEB&pageSize=500&reportName="
CUR = {"人民币": "CNY", "人民币元": "CNY", "港元": "HKD", "港币": "HKD", "美元": "USD", "欧元": "EUR", "新加坡元": "SGD", "日元": "JPY", "英镑": "GBP", "澳元": "AUD", "加元": "CAD", "澳门元": "MOP"}
MK = {"a": dict(path="/a-share/leaders/", home="/a-share/", langs=("zh",), n=("A股", "A-share"), unit=("亿元", "CNY"), sign="¥"),
      "hk": dict(path="/hk/leaders/", home="/hk/", langs=("en", "zh"), n=("港股", "Hong Kong"), unit=("亿港元", "HK$"), sign="HK$")}


# ---------------------------------------------------------------- the lists
def read(m):
    """(sectors, companies): sectors as [{id, n: [zh, en], d, subs: [{id, n, by, d, w, pool: [(code, [lines of business])]}]}],
    companies as {code: {n: [zh, en] or None, w: [what zh, en, strength zh, en, risk zh, en]}}."""
    L, C, two = [], {}, m == "hk"
    A = {}
    if two:                      # "=600519": the Chinese text is the one on the mainland page
        A = read("a")[1]
    for i, line in enumerate(open(os.path.join(ROOT, "content", f"leaders_{m}.txt"), encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line.strip() or line[0] == ";":
            continue
        try:
            if line.startswith("## "):
                f = line[3:].split("|")
                if two:
                    k, nz, ne, by, dz, de, wz, we, pool = f
                else:
                    (k, nz, by, dz, wz, pool), ne, de, we = f, "", "", ""
                assert by in ("cap", "rev"), by
                P = [(x.split(":")[0], x.split(":")[1].split("+") if ":" in x else None) for x in pool.split(" ")]
                L[-1]["subs"].append(dict(id=k, n=[nz, ne], by=by, d=[dz, de], w=[wz, we], pool=P))
            elif line.startswith("# "):
                f = line[2:].split("|")
                L.append(dict(id=f[0], n=[f[1], f[2] if two else ""], d=[f[3], f[4]] if two else [f[2], ""], subs=[]))
            else:
                f = line.split("|")
                if two:
                    zh = A[f[3][1:]]["w"][0::2] if f[3][0] == "=" else f[3].split("^")
                    en = f[4].split("^")
                    dual = f[3][1:] if f[3][0] == "=" else None
                    C[f[0]] = dict(n=[f[1], f[2]], w=[x for p in zip(zh, en, strict=True) for x in p], a=dual)
                else:
                    c, a, b, r = f
                    C[c] = dict(n=None, w=[a, "", b, "", r, ""])
        except (ValueError, IndexError, KeyError, AssertionError) as e:
            sys.exit(f"content/leaders_{m}.txt line {i}: {e!r}\n{line[:120]}")
    return L, C


# ---------------------------------------------------------------- figures
def rows(report, cols, codes, extra, sort):
    """A report's lines for these codes, 40 at a time. Raises when a part cannot be read, so figures are never half new."""
    def one(c):
        out, page = [], 1
        while True:
            f = "(SECURITY_CODE in (%s))%s" % (",".join(f'"{x}"' for x in c), extra)
            o = json.loads(get(f"{API}{report}&columns={cols}&pageNumber={page}&sortColumns={sort}&sortTypes=1,1&filter={urllib.parse.quote(f)}"))
            res = o.get("result") or {}
            if not res and o.get("code") not in (0, 9201):       # 9201: nothing matches
                raise ValueError(o.get("message"))
            out += res.get("data") or []
            if page >= (res.get("pages") or 1):
                return out
            page += 1
    with ThreadPoolExecutor(3) as ex:
        return [r for x in ex.map(one, [codes[i:i + 40] for i in range(0, len(codes), 40)]) for r in x]


def before(d):
    return (D(d).replace(year=D(d).year - 1) if d[5:] != "02-29" else D(d) - dt.timedelta(days=366)).isoformat()


def near(R, a, b):
    """The report covering the days from a to b, give or take a week."""
    return next((v for (s, e), v in R.items() if abs((D(s) - D(a)).days) < 8 and abs((D(e) - D(b)).days) < 8), None)


def year_of(R):
    """(over the latest four quarters, growth of the latest report on the year, its end) from {(start, end): value}."""
    s, e = max(R, key=lambda k: (k[1], k[0] and -D(k[0]).toordinal()))
    v, n = R[s, e], (D(e) - D(s)).days
    p = near(R, before(s), before(e))
    yoy = (v / p - 1) * 100 if p and p > 0 else None
    if n > 350:
        return v, yoy, e
    last = next((x for (a, b), x in sorted(R.items(), reverse=True) if abs((D(b) - D(s)).days) < 8 and (D(b) - D(a)).days > 350), None)
    if last is not None and p is not None:
        return v + last - p, yoy, e
    return (last if last is not None else v * 365 / n), yoy, e


def results(m, codes):
    """{code: {rev, np, cur, yoy, end}}, revenue and profit over four quarters in the reporting currency."""
    since = (dt.date.today() - dt.timedelta(days=950)).isoformat()
    R, P, cur = {}, {}, {}
    if m == "a":
        for r in rows("RPT_LICO_FN_CPD", "SECURITY_CODE,REPORTDATE,TOTAL_OPERATE_INCOME,PARENT_NETPROFIT", codes, f"(REPORTDATE>='{since}')", "SECURITY_CODE,REPORTDATE"):
            k = (r["REPORTDATE"][:4] + "-01-01", r["REPORTDATE"][:10])
            for t, f in ((R, "TOTAL_OPERATE_INCOME"), (P, "PARENT_NETPROFIT")):
                if r[f] is not None:
                    t.setdefault(r["SECURITY_CODE"], {})[k] = r[f]
    else:
        for r in rows("RPT_HKF10_FN_GMAININDICATOR", "SECURITY_CODE,START_DATE,REPORT_DATE,CURRENCY,OPERATE_INCOME,HOLDER_PROFIT", codes, f"(REPORT_DATE>='{since}')", "SECURITY_CODE,REPORT_DATE"):
            k = (r["START_DATE"][:10], r["REPORT_DATE"][:10])
            cur[r["SECURITY_CODE"]] = r["CURRENCY"]
            for t, f in ((R, "OPERATE_INCOME"), (P, "HOLDER_PROFIT")):
                if r[f] is not None:
                    t.setdefault(r["SECURITY_CODE"], {})[k] = r[f]
    out = {}
    for c in R:
        v, yoy, end = year_of(R[c])
        out[c] = dict(rev=v, yoy=yoy, end=end, np=year_of(P[c])[0] if c in P else None, cur=CUR.get(cur[c], cur[c]) if m == "hk" else "CNY")
    return out


def lines(m, need):
    """{code|names: [share of revenue, growth on the year]} for the companies ranked by part of their business."""
    codes = sorted({c for c, _ in need})
    since = (dt.date.today() - dt.timedelta(days=950)).isoformat()
    if m == "a":
        raw = [(r["SECURITY_CODE"], (r["REPORT_DATE"][:4] + "-01-01", r["REPORT_DATE"][:10]), r["ITEM_NAME"], r["MAIN_BUSINESS_INCOME"], r["MBI_RATIO"]) for r in
               rows("RPT_F10_FN_MAINOP", "SECURITY_CODE,REPORT_DATE,ITEM_NAME,MAIN_BUSINESS_INCOME,MBI_RATIO", codes, f"(MAINOP_TYPE=\"2\")(REPORT_DATE>='{since}')", "SECURITY_CODE,REPORT_DATE")]
    else:
        raw = [(r["SECURITY_CODE"], (r["START_DATE"][:10], r["REPORT_DATE"][:10]), r["PRODUCT_NAME_SIMPLE"], r["MAIN_BUSINESS_INCOME"], r["MBI_RATIO"]) for r in
               rows("RPT_HKF10_INFO_PRODUCTSTRUCTURE", "SECURITY_CODE,START_DATE,REPORT_DATE,PRODUCT_NAME_SIMPLE,MAIN_BUSINESS_INCOME,MBI_RATIO", codes, f"(REPORT_DATE>='{since}')", "SECURITY_CODE,REPORT_DATE")]
    T, out = {}, {}
    for c, k, name, v, r in raw:
        if v is not None and r is not None:
            T.setdefault(c, {}).setdefault(k, {})[name] = (v, r)
    for c, want in need:
        for k in sorted(T.get(c, {}), key=lambda k: (k[1], k[0]), reverse=True):
            x = T[c][k]
            if any(w in x for w in want):
                old = near(T[c], before(k[0]), before(k[1])) or {}
                p = sum(old[w][0] for w in want if w in old)
                out[c + "|" + "+".join(want)] = [sum(x[w][1] for w in want if w in x), (sum(x[w][0] for w in want if w in x) / p - 1) * 100 if p > 0 and all(w in old for w in want) else None]
                if (dt.date.today() - D(k[1])).days > 400:
                    print(f"::warning::leaders {m}: {c} last listed {want} on {k[1]}")
                break
        else:
            print(f"::warning::leaders {m}: {c} does not list {want}; it lists {[list(x) for x in list(T.get(c, {}).values())[-1:]]}")
    return out


def hk_history(c):
    """{date: close adjusted for dividends and splits}."""
    t = int(time.time())
    s = get(f"https://query{1 + int(c) % 2}.finance.yahoo.com/v8/finance/chart/{c[1:]}.HK?period1={t - 400 * 86400}&period2={t + 86400}&interval=1d")
    try:
        r = json.loads(s)["chart"]["result"][0]
        h = {dt.datetime.fromtimestamp(a, CN).date().isoformat(): v for a, v in zip(r["timestamp"], r["indicators"]["adjclose"][0]["adjclose"]) if v}
        if len(h) > 5:
            return h
    except (TypeError, KeyError, IndexError, ValueError):
        pass
    try:                         # Yahoo has no prices for some of the newest listings
        r = json.loads(get(f"https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?param=hk{c},day,,,320,qfq"))["data"]["hk" + c]
        return {x[0]: float(x[2]) for x in r.get("qfqday") or r["day"]}
    except (TypeError, KeyError, IndexError, ValueError):
        print("  no history", c)
        return {}


def fx(cur):
    """Hong Kong dollars per unit."""
    s = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{cur}HKD=X?range=5d&interval=1d"))
    return s["chart"]["result"][0]["meta"]["regularMarketPrice"]


def short(n):
    """Full-width letters made plain, without the exchange's marks (-U not yet profitable, -W weighted votes)."""
    return re.sub(r"[-－](U|W|UW|WD)$", "", re.sub(r"\s", "", unicodedata.normalize("NFKC", n)))


def store(m):
    return os.path.join(ROOT, "data", f"leaders_{m}.json")


def fetch(m, L):
    old = json.load(open(store(m), encoding="utf-8")) if os.path.exists(store(m)) else {}
    codes = sorted({c for s in L for x in s["subs"] for c, _ in x["pool"]})
    sy = {c: sym("a", c) if m == "a" else "hk" + c for c in codes}
    Q = quotes(list(sy.values()))
    if len(Q) < .95 * len(codes):
        sys.exit(f"leaders {m}: only {len(Q)} of {len(codes)} quotes, pages left as they are")
    now = dt.datetime.now(CN)
    with ThreadPoolExecutor(8) as ex:
        H = dict(zip(codes, ex.map((lambda c: history("a", sy[c], now)) if m == "a" else hk_history, codes)))
    if sum(len(h) > 5 for h in H.values()) < .95 * len(codes):
        sys.exit(f"leaders {m}: too little price history, pages left as they are")
    day = max(q[30][:8] if q[30][:8].isdigit() else q[30][:10].replace("/", "") for q in Q.values())
    asof = f"{day[:4]}-{day[4:6]}-{day[6:]}"
    end = D(asof)
    weeks = [before(asof)] + [(end - dt.timedelta(days=7 * i)).isoformat() for i in range(51, -1, -1)]
    ny = f"{end.year - 1}-12-31"
    st = {}
    NM = json.load(open(os.path.join(ROOT, "data", "a_stocks.json"), encoding="utf-8"))["names"] if m == "a" else {}    # a quote's name gains XD and the like for a day
    for c in codes:
        q, h = Q.get(sy[c]), {d: v for d, v in H[c].items() if d <= asof}
        if not q or len(h) < 5 or not float(q[45] or 0):
            print(f"::warning::leaders {m}: left out {c} {q and q[1]}")
            continue
        ds = sorted(h)

        def at(d):
            i = [x for x in ds[-400:] if x <= d]
            return h[i[-1]] if i and (D(d) - D(i[-1])).days < 40 else None
        last, a, b = h[ds[-1]], at(ny), at(weeks[0])
        w = [at(d) for d in weeks]
        base = b or h[ds[0]]
        pe = float(q[39 if m == "a" else 57] or 0)
        st[c] = dict(n=short(NM.get(c) or q[1]), p=float(q[3]), chg=float(q[32]), mc=float(q[45]) * 1e8, pe=round(pe, 1), ytd=(last / a - 1) * 100 if a else None,
                     r1y=(last / b - 1) * 100 if b else None, y=[x and round(x / base, 3) for x in w], first=ds[0] if (D(ds[0]) - D(weeks[0])).days > 5 else None)
    need = [(c, r) for s in L for x in s["subs"] for c, r in x["pool"] if r]
    new = {}
    for k, f in (("res", lambda: results(m, codes)), ("seg", lambda: lines(m, need) if need else {})):
        try:
            new[k] = {**old.get(k, {}), **f()}
        except Exception as e:  # noqa: BLE001
            print(f"::warning::leaders {m}: {k} not refreshed: {str(e)[:90]}")
            new[k] = old.get(k, {})
    rate = dict(old.get("fx", {}), HKD=1)
    if m == "hk":
        for cur in sorted({r["cur"] for r in new["res"].values()} - {"HKD"}):
            try:
                rate[cur] = round(fx(cur), 5)
            except Exception as e:  # noqa: BLE001
                print(f"::warning::leaders hk: rate {cur} not refreshed: {str(e)[:60]}")
    o = dict(asof=asof, weeks=weeks, st=st, fx=rate, **new)
    with open(store(m), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"), default=str)
    return o


def rank(m, L, O):
    for sec in L:
        for s in sec["subs"]:
            out = []
            for c, raws in s["pool"]:
                x, r = O["st"].get(c), O["res"].get(c)
                if not x:
                    continue
                e = dict(t=c, v=x["mc"], own=None, yoy=None)
                if s["by"] == "rev":
                    seg = O["seg"].get(c + "|" + "+".join(raws)) if raws else [1, r and r["yoy"]]
                    if not r or not seg:
                        print(f"::warning::leaders {m}: no revenue for {c} in {s['id']}")
                        continue
                    e.update(v=r["rev"] * (O["fx"][r["cur"]] if m == "hk" else 1) * seg[0], own=seg[0] if raws else None, yoy=seg[1])
                out.append(e)
            s["r"] = sorted(out, key=lambda x: -x["v"])
            if len(s["r"]) < 3:
                print(f"::warning::leaders {m}: {sec['id']}/{s['id']} has fewer than three and is not shown")
        sec["subs"] = [s for s in sec["subs"] if len(s["r"]) >= 3]


# ---------------------------------------------------------------- pages
def sp(s):
    return _sp(s).replace("A 股", "A股")


class Site:
    def __init__(self, m, L, C, O, lang):
        self.m, self.L, self.C, self.O, self.lang, self.zh = m, L, C, O, lang, lang == "zh"
        self.k, self.p, self.M = 0 if self.zh else 1, "/zh" if self.zh else "", MK[m]
        self.base = self.p + self.M["path"]
        self.asof, self.st = O["asof"], O["st"]
        self.other = "/a-share/" if m == "a" else None

    def T(self, a, b):
        return a if self.zh else b

    def nm(self, c):
        n = self.C[c]["n"]
        return n[self.k] if n else self.st[c]["n"]

    def money(self, v):
        if self.zh:
            u = self.M["unit"][0]
            return f"{v / 1e12:.2f} 万{u}" if v >= 1e12 else f"{v / 1e8:,.0f} {u}" if v >= 1e10 else f"{v / 1e8:.1f} {u}"
        return f"HK${v / 1e12:.2f}T" if v >= 1e12 else f"HK${v / 1e9:,.0f}B" if v >= 1e10 else f"HK${v / 1e9:.1f}B"

    def stock(self, c):
        """Address of the share's own page: every mainland share has one, in Hong Kong only the recent listings do."""
        f = f"zh/a-share/stock/{c}.html" if self.m == "a" else f"{self.p[1:]}/hk/ipo/{c}.html".lstrip("/")
        return "/" + f if os.path.exists(os.path.join(ROOT, f)) else None

    def link(self, c, inner):
        u = self.stock(c)
        return f'<a href="{u}">{inner}</a>' if u else inner

    def growth(self, v):
        if v is None:
            return ""
        if v >= 300:
            return self.T(f"是去年同期的 {v / 100 + 1:.1f} 倍", f"{v / 100 + 1:.1f} times a year earlier")
        return self.T(f"同比 {mv(v, 0)}", f"{mv(v, 0)} on the year")

    def chips(self, on=None):
        T = self.T
        return (markets(self.m, self.zh) + f'<nav class="sc" aria-label="{T("板块", "Sectors")}">' + "".join(f'<a href="{self.base}{x["id"]}.html"{" aria-current=page" if x["id"] == on else ""}>{esc(x["n"][self.k])}</a>' for x in self.L) + "</nav>")

    def crumbs(self, *last):
        T, p = self.T, self.p
        c = [(T("首页", "Home"), f"{p}/"), (self.M["n"][self.k], p + self.M["home"]), (T("板块龙头", "Sector leaders"), self.base), *last]
        return c, '<div class="bc">' + " <span>/</span> ".join(f'<a href="{u}">{esc(n)}</a>' for n, u in c[:-1]) + f" <span>/</span> <span>{esc(c[-1][0])}</span></div>"

    def order(self):
        return self.T("多数按市值排，一家公司做很多生意的，只按这块业务的年收入排。", "Most are ranked by market value; where companies do many things, only the revenue from that business counts.")

    def overview(self):
        T, k, L, st, nm, mk = self.T, self.k, self.L, self.st, self.nm, self.M["n"][self.k]
        n = sum(len(s["subs"]) for s in L)
        top = {}
        for sec in L:
            for s in sec["subs"]:
                top.setdefault(s["r"][0]["t"], []).append(s["n"][k])
        multi = sorted(((t, v) for t, v in top.items() if len(v) >= 2), key=lambda x: (-len(x[1]), -st[x[0]]["mc"]))
        ex = [L[0]["subs"][0], L[1]["subs"][0], L[2]["subs"][0]]
        three = lambda s: T("、", ", ").join(nm(r["t"]) for r in s["r"][:3])  # noqa: E731
        title = T(f"{mk}板块龙头：{len(L)} 个板块、{n} 个子板块的龙一、龙二、龙三 | 珍兴资本", f"Hong Kong sector leaders: the top three stocks in {n} industries | ZX Capital")
        desc = T(f"{mk} {len(L)} 个板块、{n} 个子板块，每个选出龙一、龙二、龙三：" + "，".join(f"{s['n'][0]}是{three(s)}" for s in ex) + "。附公司介绍、优势和风险，排名每天更新。",
                 f"The first, second and third stock in {n} Hong Kong industries: " + "; ".join(f"{s['n'][1]}: {three(s)}" for s in ex) + ".")
        cr, bc = self.crumbs()
        b = (f'<main class="ldr"><header class="lh">{bc}<h1>{T(mk + "板块龙头", "Hong Kong sector leaders")}</h1><p class="sub">'
             + T(f"{len(L)} 个板块、{n} 个子板块，每个选出龙一、龙二、龙三。", f"{len(L)} sectors, {n} industries, three leaders each. ") + self.order() + "</p>" + self.chips() + "</header>"
             f'<section class="map" id="map"><div class="hd"><h2>{T("谁是龙头", "Who leads")}</h2><div class="sg" id="per"><button type="button" class="on" data-v="0">{on(self.asof, self.zh)}</button><button type="button" data-v="1">{T("今年以来", "This year")}</button><button type="button" data-v="2">{T("近一年", "1 year")}</button></div></div><p class="sub" id="say"></p>')
        for sec in L:
            u = f"{self.base}{sec['id']}.html"
            b += f'<div class="sr" id="{sec["id"]}"><h3><a href="{u}">{esc(sec["n"][k])}</a></h3><div class="lt">'
            for s in sec["subs"]:
                b += f'<a class="s" href="{u}#{s["id"]}">{esc(s["n"][k])}</a>'
                for r in s["r"][:3]:
                    b += f'<a class="c" href="{(self.stock(r["t"]) if self.m == "a" else None) or u + "#" + s["id"]}" data-t="{r["t"]}"><b>{esc(nm(r["t"]))}</b><span class="n">{mv(st[r["t"]]["chg"])}</span></a>'
            b += "</div></div>"
        b += f'<p class="nt">{T(f"{self.asof} 收盘，每个交易日更新。颜色是涨跌。仅供研究参考，不构成投资建议。", f"As of the {self.asof} close, updated every trading day. Colours show price moves. For research, not investment advice.")}</p></section>'
        if multi:
            m = "".join(f'<li>{self.link(t, f"<b>{esc(nm(t))}</b>")}<i>{T(f"{len(v)} 个第一", f"first in {len(v)}")}</i><p>{esc(T("、", ", ").join(v))}</p></li>' for t, v in multi)
            b += f'<section class="light mu"><h2>{T("一家公司，几个第一", "First in more than one")}</h2><ul>{m}</ul></section>'
        qa = [(T("什么是龙一、龙二、龙三？", "How are the three leaders chosen?"),
               T("同一门生意里规模排前三的公司。" + self.order() + ("比如宁德时代在储能里只算储能系统的收入，不算动力电池。" if self.m == "a" else "比如阿里巴巴在云计算里只算云业务的收入，不算电商。"),
                 "They are the three largest in one line of business. " + self.order() + " Alibaba, for example, is ranked under cloud by its cloud revenue alone.")),
              (T("排名多久变一次？", "How often does the order change?"), T("市值每个交易日更新，业务收入在公司发新财报后更新，名次跟着自动调整。", "Market values update every trading day and business revenue after each new report, and the order follows.")),
              (T("两地上市的公司，市值怎么算？", "How are companies listed in two places valued?"),
               T("用全公司的股本乘以A股股价，H 股部分也按A股价格算。" if self.m == "a" else "用全公司的股本乘以港股股价，在内地或美国上市的部分也按港股价格算，所以和A股页面的数字不一样。",
                 "The whole company's shares are counted at the Hong Kong price, including those listed on the mainland or in the US.")),
              (T("龙头就值得买吗？", "Is a leader a good buy?"), T("不一定。龙头说明生意做得大，不说明股价便宜，也不说明以后还是龙头。", "Not necessarily. Size says nothing about whether the shares are cheap or whether the lead will last."))]
        b += f'<section class="qa"><h2>{T("常见问题", "Questions")}</h2><div>' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in qa) + "</div></section></main>"
        rd = lambda v: None if v is None else round(v, 1)  # noqa: E731
        J = dict(asof=self.asof, mk=mk, sec=[[x["n"][k], [[s["n"][k], [r["t"] for r in s["r"][:3]]] for s in x["subs"]]] for x in L],
                 s={t: [nm(t), t, rd(st[t]["chg"]), rd(st[t]["ytd"]), rd(st[t]["r1y"])] for t in sorted({r["t"] for x in L for s in x["subs"] for r in s["r"][:3]})})
        ld = seo.ld({"@type": "CollectionPage", "name": title, "description": desc, "url": DOMAIN + self.base}, cr, qa, self.asof)
        ui.page(self.lang, title, desc, self.base, b, "leaders", J, current=self.M["home"], ld=ld, other=self.other)

    def card(self, i, r, rev):
        T, k, c = self.T, self.k, r["t"]
        w, x = self.C[c]["w"], self.st[c]
        label = T("这块业务一年的收入", "a year from this business") if r["own"] else T("一年的收入", "revenue a year")
        ex = [T(f"占公司收入 {r['own'] * 100:.0f}%", f"{r['own'] * 100:.0f}% of the company") if r["own"] and r["own"] < .995 else "", T("最新一期", "Latest report ") + self.growth(r["yoy"]) if r["yoy"] is not None else ""] if rev else []
        ex = "".join(f"<span>{e}</span>" for e in ex if e)
        cl = lambda v: "" if not v else "up" if v > 0 else "dn"  # noqa: E731
        a = f'<a class="al" href="/zh/a-share/stock/{self.C[c]["a"]}.html">A股 {self.C[c]["a"]}</a>' if self.zh and self.C[c].get("a") else ""
        since = T("上市以来", "Since listing") if x["r1y"] is None and x["first"] else T("近一年", "1 year")
        y1 = x["r1y"] if x["r1y"] is not None else (next(v for v in reversed(x["y"]) if v) - 1) * 100
        return (f'<article class="k{i}"><div class="rk">{T(RANK[i], f"No. {i + 1}")}</div><h3>{self.link(c, esc(self.nm(c)) + f"<span class=n>{c}</span>")}{a}</h3><p class="wt">{esc(w[k])}</p>'
                f'<div class="bg"><b class="n">{self.money(r["v"])}</b><small>{label if rev else T("市值", "market value")}</small>{f"<p>{ex}</p>" if ex else ""}</div>'
                f'<dl><dt>{T("优势", "Strength")}</dt><dd>{esc(w[2 + k])}</dd><dt>{T("风险", "Risk")}</dt><dd>{esc(w[4 + k])}</dd></dl>'
                f'<div class="ft n"><span><small>{T("股价", "Price")}</small>{self.M["sign"]}{self.price(x["p"])}</span><span><small>{on(self.asof, self.zh)}</small><i class="{cl(x["chg"])}">{mv(x["chg"])}</i></span>'
                f'<span><small>{since}</small><i class="{cl(y1)}">{mv(y1, 0)}</i></span><span><small>{T("市盈率", "P/E")}</small>{f"{x["pe"]:.0f}" if 0 < x["pe"] < 1000 else T("亏损", "Loss") if x["pe"] < 0 else "—"}</span></div></article>')

    def price(self, v):
        """Hong Kong shares under ten dollars trade in thousandths."""
        s = f"{v:,.{2 if self.m == 'a' or 10 <= v < 100 else 3 if v < 10 else 1}f}"
        return s[:-1] if self.m == "hk" and v < 10 and s[-1] == "0" else s

    def sector(self, sec):
        T, k, L, nm = self.T, self.k, self.L, self.nm
        N, mk = sec["n"][k], self.M["n"][k]
        path = f"{self.base}{sec['id']}.html"
        first = T("；", "; ").join(f"{s['n'][k]}{T('：', ': ')}{T('、', ', ').join(nm(r['t']) for r in s['r'][:3])}" for s in sec["subs"])
        few = sec["subs"][0]["n"][1]
        for x in sec["subs"][1:]:
            few += ", " + x["n"][1] if len(N + few + x["n"][1]) < 46 else ""
        title = T(sp(f"{mk}{N}龙头股：{'、'.join(s['n'][0] for s in sec['subs'][:4])}的龙一龙二龙三 | 珍兴资本"), f"Top Hong Kong stocks in {N if N[:2].isupper() else N[0].lower() + N[1:]}: {few} | ZX Capital")
        desc = T(sp(f"{mk}{N}板块龙头。{first}。"), f"Hong Kong {N} leaders. {first}.")
        desc = desc if len(desc) < 160 else desc[:157] + "…"
        cr, bc = self.crumbs((N, path))
        b = (f'<main class="ldr one"><header class="lh">{bc}<h1>{esc(sp(mk + N + "龙头") if self.zh else N + " leaders")}</h1><p class="sub">{esc(sec["d"][k])}</p>' + self.chips(sec["id"])
             + '<div class="toc">' + "".join(f'<a href="#{s["id"]}"><span>{esc(s["n"][k])}</span><b>{esc(nm(s["r"][0]["t"]))}</b></a>' for s in sec["subs"]) + "</div></header>")
        J, qa = dict(asof=self.asof, mk=mk, sec=N, sub=[]), []
        for s in sec["subs"]:
            R, rev = s["r"], s["by"] == "rev"
            line = lead_line(s, nm, self.zh)
            how = (T("按这块业务的年收入排", "Ranked by annual revenue from this business") if any(r["own"] for r in R) else T("按年收入排", "Ranked by annual revenue")) if rev else T("按市值排", "Ranked by market value")
            b += (f'<section class="sb" id="{s["id"]}"><div class="hd"><div><h2>{esc(s["n"][k])}</h2></div></div>'
                  f'<div class="in"><p>{esc(s["d"][k])}</p><p><b>{T("看什么", "What to watch")}</b>{esc(s["w"][k])}</p></div><div class="pd">' + "".join(self.card(i, r, rev) for i, r in enumerate(R[:3])) + "</div>")
            bars = "".join(f'<div><span><em>{i + 1}</em>{self.link(r["t"], esc(nm(r["t"])))}</span><u><i class="k{min(i, 3)}" style="width:{max(.6, r["v"] / R[0]["v"] * 100):.1f}%"></i></u><b class="n">{self.money(r["v"])}</b></div>' for i, r in enumerate(R))
            b += (f'<div class="cp"><div><h4>{how}</h4><p class="ll">{esc(line)}</p><div class="br">{bars}</div></div>'
                  f'<div><h4>{T("近一年回报，含分红", "One-year return with dividends")}</h4><p class="ll lgs">' + "".join(f'<span><i class="k{i}"></i>{esc(nm(r["t"]))}</span>' for i, r in enumerate(R[:3])) + f'</p><svg class="ln" id="l-{s["id"]}" role="img" aria-label="{T("近一年回报", "One-year return")}"></svg></div></div></section>')
            y1 = lambda c: None if self.st[c]["r1y"] is None else round(self.st[c]["r1y"])  # noqa: E731
            J["sub"].append(dict(id=s["id"], n=s["n"][k], how=how, line=line, r=[[nm(r["t"]), r["t"], self.money(r["v"]), self.C[r["t"]]["w"][k], y1(r["t"])] for r in R[:3]],
                                 y=dict(d=self.O["weeks"], s=[self.st[r["t"]]["y"] for r in R[:3]])))
            a = [f"{nm(r['t'])}（{r['t']}）" if self.zh else f"{nm(r['t'])} ({r['t']})" for r in R[:3]]
            en = s["n"][1] if s["n"][1][:2].isupper() else s["n"][1][:1].lower() + s["n"][1][1:]
            qa.append((T(sp(f"{mk}{s['n'][0]}的龙头股是哪几只？"), f"Which Hong Kong stocks lead in {en}?"), T(f"{how}，龙一是{a[0]}，龙二是{a[1]}，龙三是{a[2]}。{line}", f"{how}: {a[0]}, {a[1]} and {a[2]}. {line}")))
        nx = L[(next(i for i, x in enumerate(L) if x is sec) + 1) % len(L)]
        note = T(f"{self.asof} 收盘，每个交易日更新。业务收入按最新一期列出业务的财报里的占比，乘以最近四个季度的总收入估算" + ("，外币按最新汇率折成港元" if self.m == "hk" else "") + "。仅供研究参考，不构成投资建议。",
                 f"As of the {self.asof} close, updated every trading day. Revenue of one business is its share in the latest report that lists it, applied to four quarters of revenue; other currencies are converted at the latest rate. For research, not investment advice.")
        b += (f'<section class="nx"><a href="{self.base}{nx["id"]}.html"><small>{T("下一个板块", "Next sector")}</small><b>{esc(nx["n"][k])}</b><span>{esc(T("、", ", ").join(s["n"][k] for s in nx["subs"]))}</span></a><p class="nt">{note}</p></section></main>')
        ld = seo.ld({"@type": "CollectionPage", "name": title, "description": desc, "url": DOMAIN + path}, cr, qa, self.asof)
        ui.page(self.lang, title, desc, path, b, "leaders", J, current=self.M["home"], ld=ld, other=self.other)


def audit(m, L, C, O):
    """For whoever keeps the lists: nothing here stops a build."""
    pool = {c for s in L for x in s["subs"] for c, _ in x["pool"]}
    print("no text:", sorted(pool - set(C)), "| text not used:", sorted(set(C) - pool))
    for s in L:
        for x in s["subs"]:
            print(f"{s['id']}/{x['id']} {x['by']}: " + "  ".join(f"{(C[r['t']]['n'] or [O['st'][r['t']]['n']])[0]}{r['v'] / 1e8:.0f}" for r in x["r"]))
    for c in sorted(pool & set(O["st"]) & set(C)):
        r, t = O["res"].get(c) or {}, "".join(C[c]["w"][::2])
        if r.get("np") is not None and ((r["np"] < 0) != ("亏" in t)):
            print(f"  {c} {O['st'][c]['n']} profit {r['np'] / 1e8:.1f} revenue {r['rev'] / 1e8:.0f} {r['yoy'] or 0:+.0f}% to {r['end']}: {t[:120]}")


def due(m):
    """True after the close of a session the pages do not show yet. The day comes from a busy share's own quote, so holidays need no list."""
    now = dt.datetime.now(CN)
    if now.strftime("%H%M") < ("1515" if m == "a" else "1625"):
        return False
    q = next(iter(quotes(["sh600519" if m == "a" else "hk00700"]).values()), None)
    day = q and re.sub(r"\D", "", q[30])[:8]
    return day == now.strftime("%Y%m%d") and json.load(open(store(m), encoding="utf-8"))["asof"].replace("-", "") < day


def trading(m):
    """During a session a quote is not a close: the daily job can start hours late and land in one."""
    now = dt.datetime.now(CN)
    if now.weekday() > 4 or not "0900" <= now.strftime("%H%M") < ("1515" if m == "a" else "1625"):
        return False
    q = next(iter(quotes(["sh600519" if m == "a" else "hk00700"]).values()), None)
    return bool(q) and re.sub(r"\D", "", q[30])[:8] == now.strftime("%Y%m%d")


def main():
    for m in [x for x in sys.argv[1:] if x in MK] or list(MK):
        if "--due" in sys.argv and not due(m):
            print(f"leaders {m}: nothing new")
            continue
        off = "--offline" in sys.argv or "--audit" in sys.argv
        if not off and trading(m):
            print(f"leaders {m}: the market is open, pages keep the last close")
            continue
        L, C = read(m)
        O = json.load(open(store(m), encoding="utf-8")) if off else fetch(m, L)
        rank(m, L, O)
        if "--audit" in sys.argv:
            audit(m, L, C, O)
            continue
        ui.g.OUT = ROOT
        for lang in MK[m]["langs"]:
            s = Site(m, L, C, O, lang)
            s.overview()
            for sec in L:
                s.sector(sec)
        print(f"leaders {m}: {len(L)} sectors, {sum(len(x['subs']) for x in L)} industries, {len(O['st'])} companies, {O['asof']}")


if __name__ == "__main__":
    main()
