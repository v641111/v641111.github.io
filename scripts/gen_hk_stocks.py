# -*- coding: utf-8 -*-
"""A page for each followed Hong Kong share, plus a list: /hk/stock/<code>.html, /zh/hk/stock/<code>.html.

    python scripts/gen_hk_stocks.py                  # fetch, write pages: 2 to 4 minutes; nothing without a new close
    HK_CACHE=x.pkl python scripts/gen_hk_stocks.py   # reuse / save the download; HK_ONLY=00700,00005 writes only those

Shares: everything mainland investors hold through Stock Connect, plus the shares of content/leaders_hk.txt and
hk_market.py. A share that has a page keeps it while it is quoted. English pages exist for the companies those two lists
describe in English; the others are Chinese only.

Sources
  Tencent quotes       last price, value of the company, price to book, lot size, trailing P/E (used as a check on ours)
  Yahoo Finance        ten years of daily closes, split and dividend adjusted; splits; exchange rates; Tencent for the few
                       new listings Yahoo lacks. The Tracker Fund (2800) stands in for the Hang Seng with dividends.
  Eastmoney            results by kind of company (four reports, in the currency they were published in), lines of business,
                       dividends, company facts, holdings through Stock Connect (HKEX's daily figures)
data/hk_stocks.json    {asof, codes, names, look, fetched_utc}
data/hk_south.json     {d: [last day of each week], c: {code: [% of the Hong Kong listed shares held through Stock Connect]}},
                       two years at first, one more point a week; the last point moves daily
"""
import bisect
import datetime as dt
import json
import os
import pickle
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]
_argv, sys.argv = sys.argv, ["gen_hk_stocks"]
import fresh  # noqa: E402
import hk_list_page  # noqa: E402
import hk_market as hm  # noqa: E402
import hk_stock_page  # noqa: E402
import leaders_cn as lc  # noqa: E402
import sitemap_extra  # noqa: E402
import stock_page as sp  # noqa: E402
import zx_ui as ui  # noqa: E402
sys.argv = _argv

DATA = os.path.join(ROOT, "data", "hk_stocks.json")
SOUTH = os.path.join(ROOT, "data", "hk_south.json")
DOMAIN = "https://zxcapitalgroup.com"
CN = lc.CN
CUR = dict(lc.CUR, **{"澳大利亚元": "AUD", "加拿大元": "CAD", "马来西亚元": "MYR", "马来西亚林吉特": "MYR", "林吉特": "MYR", "泰铢": "THB", "印尼卢比": "IDR", "瑞士法郎": "CHF"})
T0 = time.time()


def log(s):
    print(f"[{time.time() - T0:5.0f}s] {s}", flush=True)


# ---------------------------------------------------------------- fetch
def report(name, filt, cols, sort):
    """Every line of an Eastmoney report; raises rather than returning part of it."""
    out, page = [], 1
    while True:
        o = json.loads(hm.get(f"{lc.API}{name}&columns={cols}&pageNumber={page}&sortColumns={sort}&sortTypes={','.join('1' for _ in sort.split(','))}&filter={urllib.parse.quote(filt)}", n=4) or "{}")
        res = o.get("result") or {}
        if not res and o.get("code") not in (0, 9201):       # 9201: nothing matches
            raise ValueError(f"{name}: {o.get('message')}")
        out += res.get("data") or []
        if page >= (res.get("pages") or 1):
            return out
        page += 1


def many(name, codes, extra, cols, sort):
    part = [codes[i:i + 40] for i in range(0, len(codes), 40)]
    with ThreadPoolExecutor(4) as ex:
        return [r for x in ex.map(lambda c: report(name, "(SECURITY_CODE in (%s))%s" % (",".join(f'"{x}"' for x in c), extra), cols, sort), part) for r in x]


def south_day(d):
    return {r["SECURITY_CODE"]: r for r in report("RPT_MUTUAL_STOCK_HOLDRANKS", f"(HOLD_DATE='{d}')(INTERVAL_TYPE=\"1\")(MUTUAL_TYPE=\"004\")", "SECURITY_CODE,SECURITY_NAME,INDUSTRY,HOLD_SHARES_RATIO,HOLD_MARKET_CAP", "SECURITY_CODE")}


def south():
    """(latest day's rows, the weekly record brought up to date)."""
    days = sorted({r["HOLD_DATE"][:10] for r in report("RPT_MUTUAL_STOCK_HOLDRANKS", '(SECURITY_CODE="00700")(MUTUAL_TYPE="004")(INTERVAL_TYPE="1")', "HOLD_DATE", "HOLD_DATE")})
    old = json.load(open(SOUTH, encoding="utf-8")) if os.path.exists(SOUTH) else dict(d=[], c={})
    wk = lambda d: dt.date.fromisoformat(d).isocalendar()[:2]  # noqa: E731
    want = sorted({wk(d): d for d in days}.values())
    want = sorted(set(want) | {d for d in old["d"] if d < days[0]})
    have = {d: {c: v[i] for c, v in old["c"].items()} for i, d in enumerate(old["d"])}
    now = south_day(days[-1])
    if len(now) < 400:
        raise ValueError(f"only {len(now)} shares held through Stock Connect on {days[-1]}")
    need = [d for d in want if d not in have and d != days[-1]]
    with ThreadPoolExecutor(4) as ex:
        for d, x in zip(need, ex.map(south_day, need)):
            have[d] = {c: r["HOLD_SHARES_RATIO"] for c, r in x.items()}
    have[days[-1]] = {c: r["HOLD_SHARES_RATIO"] for c, r in now.items()}
    codes = sorted({c for d in want for c in have[d]})
    return now, dict(d=want, c={c: [have[d].get(c) for d in want] for c in codes})


def yahoo(sym, days=3665):
    t = int(time.time())
    s = hm.get(f"https://query{1 + sum(map(ord, sym)) % 2}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1={t - days * 86400}&period2={t + 86400}&interval=1d&events=div%2Csplits")
    try:
        r = json.loads(s)["chart"]["result"][0]
        q = r["indicators"]
        adj = (q.get("adjclose") or [{}])[0].get("adjclose") or q["quote"][0]["close"]
        day = lambda x: dt.datetime.fromtimestamp(x, CN).date().isoformat()  # noqa: E731
        return dict(p={day(a): (c, b) for a, c, b in zip(r["timestamp"], q["quote"][0]["close"], adj) if c and b},
                    sp=[(day(v["date"]), v["numerator"] / v["denominator"]) for v in (r.get("events", {}).get("splits") or {}).values() if v["denominator"]])
    except (TypeError, KeyError, IndexError, ValueError):
        return None


def prices(c):
    y = yahoo(c[1:] + ".HK")
    if y and len(y["p"]) > 5:
        return y
    try:
        r = json.loads(hm.get(f"https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?param=hk{c},day,,,640,qfq"))["data"]["hk" + c]
        return dict(p={x[0]: (float(x[2]), float(x[2])) for x in r.get("qfqday") or r["day"]}, sp=[])
    except (TypeError, KeyError, IndexError, ValueError):
        return None


def results(codes, since):
    """{code: [report]} oldest first, each {s, e, at: from when the market knew it, cur, rev, np, eps, bps, gy: revenue on the
    year, gp, gm: gross margin, roe}, in the currency of the report. Eastmoney files companies under one of four reports."""
    base = "SECURITY_CODE,START_DATE,REPORT_DATE,NOTICE_DATE,CURRENCY,BASIC_EPS,BPS,HOLDER_PROFIT,HOLDER_PROFIT_YOY,"
    out = {}
    for name, cols in (("G", "OPERATE_INCOME,OPERATE_INCOME_YOY,GROSS_PROFIT_RATIO,ROE_AVG"), ("B", "TOTAL_OPERATE_INCOME,TOTAL_OPERATE_INCOME_YOY,ROE"),
                       ("I", "OPERATE_INCOME,OPERATE_INCOME_YOY,ROE_AVG"), ("S", "TOTAL_OPERATE_INCOME,TOTAL_OPERATE_INCOME_YOY,ROE")):
        for r in many(f"RPT_HKF10_FN_{name}MAININDICATOR", codes, f"(REPORT_DATE>='{since}')", base + cols, "SECURITY_CODE,REPORT_DATE"):
            if not r["START_DATE"] or r["HOLDER_PROFIT"] is None:
                continue
            s, e = r["START_DATE"][:10], r["REPORT_DATE"][:10]
            n = (dt.date.fromisoformat(e) - dt.date.fromisoformat(s)).days
            late = (dt.date.fromisoformat(e) + dt.timedelta(days=90 if n > 350 else 60)).isoformat()
            told = (r["NOTICE_DATE"] or "9999")[:10]         # of an old report: the day its figures were last repeated
            cur = CUR.get(r["CURRENCY"], r["CURRENCY"])
            out.setdefault(r["SECURITY_CODE"], {})[s, e] = dict(s=s, e=e, n=n, at=min(told, late), told=told if told < "9999" else late, cur=cur, rev=r.get("OPERATE_INCOME") or r.get("TOTAL_OPERATE_INCOME"), np=r["HOLDER_PROFIT"], eps=r["BASIC_EPS"], bps=r["BPS"],
                                                                gy=r.get("OPERATE_INCOME_YOY") if "OPERATE_INCOME_YOY" in r else r.get("TOTAL_OPERATE_INCOME_YOY"), gp=r["HOLDER_PROFIT_YOY"], gm=r.get("GROSS_PROFIT_RATIO"), roe=r.get("ROE_AVG") if "ROE_AVG" in r else r.get("ROE"))
    return {c: sorted(v.values(), key=lambda r: (r["e"], r["n"])) for c, v in out.items()}


def fetch():
    day = f"{dt.datetime.now(CN):%Y-%m-%d}"
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    L, C = lc.read("hk")
    pool = {c for s in L for x in s["subs"] for c, _ in x["pool"]} | {c for m in hm.SEC.values() for c in m}
    held, weeks = south()
    log(f"Stock Connect: {len(held)} shares, {len(weeks['d'])} weeks to {weeks['d'][-1]}")
    codes = sorted(set(held) | pool | set(old.get("codes", [])))
    Q = hm.quotes(["hk" + c for c in codes])
    if len(Q) < .95 * len(codes):
        sys.exit(f"only {len(Q)} of {len(codes)} quotes, pages left as they are")
    codes = [c for c in codes if "hk" + c in Q and float(Q["hk" + c][45] or 0)]
    ah = {v["STR_CODEH"][:5]: c for c, v in json.load(open(os.path.join(ROOT, "data", "a_stocks.json"), encoding="utf-8"))["prof"].items() if v.get("STR_CODEH")}
    ah = {h: a for h, a in ah.items() if h in set(codes)}
    AQ = hm.quotes([lc.sym("a", a) for a in ah.values()])
    since = f"{int(day[:4]) - 11}-01-01"
    with ThreadPoolExecutor(5) as ex:                       # Eastmoney's reports side by side, while Yahoo's prices load
        jobs = dict(R=ex.submit(results, codes, since),
                    P=ex.submit(many, "RPT_HKF10_INFO_ORGPROFILE", codes, "", "SECURITY_CODE,ORG_NAME,ORG_EN_ABBR,BELONG_INDUSTRY,INDUSTRY_TYPE,LISTING_DATE,FOUND_DATE,CHAIRMAN,EMP_NUM,ADDRESS,ORG_TYPE,TRADE_UNIT", "SECURITY_CODE"),
                    S=ex.submit(many, "RPT_HKF10_INFO_SECURITYINFO", codes, "", "SECURITY_CODE,GANGGUTONGBIAODISHEN,GANGGUTONGBIAODIHU,TRADE_UNIT,LISTING_DATE,BOARD,SECURITY_TYPE", "SECURITY_CODE"),
                    M=ex.submit(many, "RPT_HKF10_INFO_PRODUCTSTRUCTURE", codes, f"(REPORT_DATE>='{int(day[:4]) - 2}-01-01')", "SECURITY_CODE,START_DATE,REPORT_DATE,PRODUCT_NAME_SIMPLE,MAIN_BUSINESS_INCOME,MBI_RATIO,IS_TOTAL", "SECURITY_CODE,REPORT_DATE"),
                    V=ex.submit(many, "RPT_HKF10_MAIN_DIVBASIC", codes, f"(NOTICE_DATE>='{int(day[:4]) - 6}-01-01')", "SECURITY_CODE,YEAR,REPORT_TYPE,EX_DIVIDEND_DATE,DIVIDEND_DATE,PLAN_EXPLAIN,NOTICE_DATE", "SECURITY_CODE,NOTICE_DATE"))
        with ThreadPoolExecutor(8) as yx:
            H = dict(zip(codes, yx.map(prices, codes)))
        log(f"prices for {sum(bool(h) for h in H.values())} of {len(codes)}")
        X = {k: j.result() for k, j in jobs.items()}
    log("results {}, profiles {}, lines of business {}, dividends {}".format(*(len(X[k]) for k in "RPMV")))
    if sum(bool(h) for h in H.values()) < .95 * len(codes) or len(X["R"]) < .9 * len(codes) or len(X["P"]) < .9 * len(codes):
        sys.exit("too little came back, pages left as they are")
    FX = {}
    for cur in sorted({r["cur"] for v in X["R"].values() for r in v} | {"CNY", "USD"}):
        if cur != "HKD":
            y = yahoo("HKD=X" if cur == "USD" else cur + "HKD=X", 4100)
            if y:
                FX[cur] = sorted((d, v[0]) for d, v in y["p"].items())
            else:
                print(f"::warning::no exchange rate for {cur}")
    group = {}
    for r in X["P"]:
        group[r["SECURITY_CODE"]] = r
    for r in X["S"]:
        group.setdefault(r["SECURITY_CODE"], {}).update({"SH": r["GANGGUTONGBIAODIHU"], "SZ": r["GANGGUTONGBIAODISHEN"], "BOARD": r["BOARD"], "TRADE_UNIT": r["TRADE_UNIT"] or group.get(r["SECURITY_CODE"], {}).get("TRADE_UNIT"), "LISTING_DATE": r["LISTING_DATE"]})
    mix, div = {}, {}
    for r in X["M"]:
        if r["MAIN_BUSINESS_INCOME"] is not None and r["MBI_RATIO"] is not None and r["IS_TOTAL"] != "1" and r["START_DATE"]:
            mix.setdefault(r["SECURITY_CODE"], {}).setdefault((r["START_DATE"][:10], r["REPORT_DATE"][:10]), {})[r["PRODUCT_NAME_SIMPLE"]] = (r["MAIN_BUSINESS_INCOME"], r["MBI_RATIO"] * 100)
    for r in X["V"]:
        div.setdefault(r["SECURITY_CODE"], []).append(r)
    return dict(codes=codes, Q=Q, H=H, R=X["R"], P=group, M=mix, V=div, FX=FX, S=held, W=weeks, AH=ah, AQ=AQ, BM=prices("02800"))


# ---------------------------------------------------------------- figures
def rate(FX, cur, d):
    """Hong Kong dollars per unit on that day."""
    if cur == "HKD":
        return 1
    x = FX.get(cur)
    return x and x[max(0, bisect.bisect_right(x, (d, 1e9)) - 1)][1]


class Day(str):
    """A date that is already text: formatting ten years of real ones for every share took half the run."""

    def strftime(self, _):
        return str(self)


class Frame:
    """The two columns stock_page.history() reads, without pandas."""

    def __init__(self, days, close, adj):
        self.index, self.c = [Day(d) for d in days], {"Close": close, "Adj Close": adj}

    def __getitem__(self, k):
        return self.c[k]


def ttm(R):
    """[(day it was known, earnings per share over four quarters, currency)], from cumulative reports."""
    F, out = {(r["s"], r["e"]): r for r in R}, []
    for r in R:
        if r["eps"] is None or r["n"] < 80:
            continue
        v = r["eps"]
        if r["n"] <= 350:
            full = next((x for x in reversed(R) if x["n"] > 350 and abs((dt.date.fromisoformat(r["s"]) - dt.date.fromisoformat(x["e"])).days) < 8), None)
            prev = lc.near(F, lc.before(r["s"]), lc.before(r["e"]))
            if not full or not prev or full["eps"] is None or prev["eps"] is None or len({x["cur"] for x in (r, full, prev)}) > 1:
                continue
            v += full["eps_"] - prev["eps_"]
        out.append((r["at"], v, r["cur"], r["e"]))
    return out


def pe_line(R, splits, days, close, FX, quoted):
    """Weekly price-earnings ratios on the chart's days, and what the page says about them; None when they cannot be trusted."""
    R, ref = [dict(r) for r in R], None
    for r in R:                                   # some quarterly reports give the profit but no figure per share
        if r["eps"]:
            ref = r
        elif r["eps"] is None and ref and ref["np"] and ref["cur"] == r["cur"]:
            r["eps"] = r["np"] * ref["eps"] / ref["np"]
    for r in R:                                   # per-share figures as printed, to today's shares
        f = 1.0
        for d, k in splits:
            if d > r["told"]:
                f *= k
        r["eps_"] = r["eps"] = r["eps"] / f if r["eps"] is not None else None
    E = sorted(ttm(R))
    k, out = [x[0] for x in E], []
    for d, p in zip(days, close):
        i = bisect.bisect_right(k, d) - 1
        v = None
        if i >= 0 and (dt.date.fromisoformat(d) - dt.date.fromisoformat(E[i][3])).days < 400:
            q = rate(FX, E[i][2], d)
            v = p / (E[i][1] * q) if q and E[i][1] else None
        out.append(v)
    now = out[-1] if out else None
    if now is None or (now > 0) != (quoted > 0) or (now > 0 and abs(now / quoted - 1) > .25):
        return None
    f = next(i for i, v in enumerate(out) if v is not None)
    good = sorted(v for v in out if v and v > 0)
    known = sum(v is not None for v in out)
    if len(good) < 70 or known < .8 * (len(out) - f):
        return dict(now=now if now > 0 else None, md=None)
    yrs = max(1, min(10, round((dt.date.fromisoformat(days[-1]) - dt.date.fromisoformat(days[f])).days / 365.25)))
    return dict(now=now if now > 0 else None, md=good[len(good) // 2], lo=good[0], hi=good[-1], span=yrs, loss=(known - len(good)) / known * 100, v=[round(v, 1) if v and v > 0 else None for v in out],
                below=bisect.bisect_left(good, now) / len(good) * 100 if now > 0 else None)


def dividends(V, splits, FX, asof, price, told=0):
    """{n: [[ex-date, HK$ a share]] newest first, y: {year: sum}, ttm, dy, more: how often it went ex-dividend in the past year and the
    year before, when that is more, kind: the day within the year it handed out shares of another company, which the price
    record does not add back}; a plan with no ex-date yet is left out. told: what Tencent says was paid in 12 months, for
    the trusts Eastmoney has no plans for."""
    out = {}
    for r in V:
        d, t = (r["EX_DIVIDEND_DATE"] or "").replace("/", "-"), r["PLAN_EXPLAIN"] or ""
        if len(d) != 10:
            continue
        hk = [float(x) for x in re.findall(r"港[币元]\s*([\d.]+\d)", t)]
        if hk:
            v = sum(hk)
        else:
            v = 0
            for w, cur in (("人民币", "CNY"), ("美元", "USD")):
                q = rate(FX, cur, d)
                v += sum(float(x) for x in re.findall(w + r"\s*([\d.]+\d)", t)) * (q or 0)
        for s, k in splits:
            if s >= d:                                       # with a bonus issue on the same day, the cash is per old share
                v /= k
        if v:
            out[d, r["REPORT_TYPE"]] = max(v, out.get((d, r["REPORT_TYPE"]), 0))
    L = sorted(((d, v) for (d, _), v in out.items()), reverse=True)
    done = [x for x in L if x[0] <= asof]
    y = {}
    for d, v in done:
        y[d[:4]] = y.get(d[:4], 0) + v
    a = lc.before(asof)
    t = sum(v for d, v in done if d > a)
    n = [len({d for d, _ in done if d > a}), len({d for d, _ in done if lc.before(a) < d <= a})]
    if not V:
        t = told
    kind = max(((r["EX_DIVIDEND_DATE"] or "").replace("/", "-") for r in V if re.search(r"(获发|获分派|获派|分派).*(股份|股票|基金单位|合订单位)", re.sub(r"\(可选择以股代息\)", "", r["PLAN_EXPLAIN"] or ""))), default="")
    return dict(kind=kind if a < kind <= asof else None, n=done, y=y, ttm=t, dy=t / price * 100 if t else None, more=n if n[0] > n[1] > 0 else None, next=min((x for x in L if x[0] > asof), default=None))


def facts(c, o, cal, asof):
    """Everything a page says about one share; None when there is too little price history."""
    q, h = o["Q"]["hk" + c], o["H"][c]
    if not h:
        return None
    price, chg = float(q[3]), float(q[32])
    P = {d: v for d, v in h["p"].items() if d <= asof}
    if not P:
        return None
    k = max(P)
    if k < asof:                                             # Yahoo a day behind: today's close is the quote's
        P[asof] = (price, price * P[k][1] / P[k][0])
    else:
        P[asof] = (price, price * P[asof][1] / P[asof][0])
    first, days, cl, ad, last = min(P), [], [], [], None
    for d in cal:
        if d < first:
            continue
        last = P.get(d, last)
        days.append(d), cl.append(last[0]), ad.append(last[1])
    if len(days) < 10:
        return None
    st = sp.history(Frame(days, cl, ad), o["_bm"])
    st["price"], st["chg"] = price, chg
    # the days stock.js draws the weekly line on
    t, wd = dt.date.fromisoformat(st["w"]["s"]), [st["w"]["s"]]
    for g in st["w"]["k"]:
        t += dt.timedelta(days=int(g))
        wd.append(t.isoformat())
    at = dict(zip(days, cl))
    R = o["R"].get(c, [])
    quoted = float(q[57] or 0)
    pe = pe_line(R, h["sp"], wd, [at[d] for d in wd], o["FX"], quoted) if quoted else None
    p = o["P"].get(c, {})
    w = o["W"]["c"].get(c)
    held = o["S"].get(c)
    a = o["AH"].get(c)
    aq = a and o["AQ"].get(lc.sym("a", a))
    return dict(c=c, st=st, price=price, chg=chg, mc=float(q[45]) * 1e8, hmc=float(q[44] or 0) * 1e8, pe=pe["now"] if pe else quoted if quoted > 0 else None, loss=quoted < 0, ph=pe if pe and pe["md"] else None, pb=pb if (pb := float(q[58] or 0)) > 0 else None, R=R,
                M=o["M"].get(c, {}), dv=dividends(o["V"].get(c, []), h["sp"], o["FX"], asof, price, float(q[72] or 0)), prof=p, ind=p.get("BELONG_INDUSTRY") or (held or {}).get("INDUSTRY") or ("地产" if "房地产" in (p.get("INDUSTRY_TYPE") or "") else None),
                lot=int(float(q[60] or 0)) or p.get("TRADE_UNIT"), gt="是" in (p.get("SH"), p.get("SZ")), sb=dict(now=held["HOLD_SHARES_RATIO"], v=held["HOLD_MARKET_CAP"], w=w) if held and w and held["HOLD_SHARES_RATIO"] else None,
                ah=dict(a=a, p=(float(aq[3]) * rate(o["FX"], "CNY", asof) / price - 1) * 100) if aq and float(aq[3] or 0) else None)


# ---------------------------------------------------------------- write
def names(codes, C, Q, P):
    """{code: (Chinese, English or None)}; None keeps the page Chinese only."""
    en = {c: n for m in hm.SEC.values() for c, n in m.items()}
    out = {}
    for c in codes:
        n = C[c]["n"] if c in C else [hm.NAME.get(c) or lc.short(Q["hk" + c][1]), en.get(c)]
        out[c] = (re.sub(r"[-－](S|SW|W|B|P|R|U)$", "", n[0]), n[1])
    return out


def sitemap(gone):
    """Take pages that no longer exist out; add() puts the new ones in."""
    if gone:
        s = open(sitemap_extra.FILE, encoding="utf-8").read()
        s = re.sub(rf"\s*<url><loc>{DOMAIN}(?:/zh)?/hk/stock/(?:{'|'.join(gone)})\.html</loc>.*?</url>", "", s)
        open(sitemap_extra.FILE, "w", encoding="utf-8", newline="\n").write(s)
    sitemap_extra.add()


def main():
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    mark = fresh.look("gen_hk_stocks.py", "hk_stock_page.py", "hk_list_page.py", "stock_page.py")
    q = next(iter(hm.quotes(["hk00700"]).values()))
    asof = q[30][:10].replace("/", "-")
    cache = os.environ.get("HK_CACHE")
    if not cache or not os.path.exists(cache):
        if lc.trading("hk"):
            print("the market is open, pages keep the last close")
            return
        v = fresh.verdict(old, asof, mark, "08:20")
        if v == "older":
            print(f"nothing after {old['asof']}")
            return
        if v == "same":
            fresh.checked(DATA, old)
            print(f"no close after {asof}; pages left as they are")
            return
    if cache and os.path.exists(cache):
        o = pickle.load(open(cache, "rb"))
        asof = o["Q"]["hk00700"][30][:10].replace("/", "-")
    else:
        o = fetch()
        if cache:
            pickle.dump(o, open(cache, "wb"))
    bm = {d: v for d, v in o["BM"]["p"].items() if d <= asof}
    if asof not in bm:
        k = max(bm)
        ix = hm.quotes(["hk02800"])["hk02800"]
        bm[asof] = (float(ix[3]), float(ix[3]) * bm[k][1] / bm[k][0])
    # The chart's weekly points must be at most nine days apart; the New Year holiday can cut a week off on a Tuesday,
    # so that week gets one more day at the same price.
    wk = sorted({dt.date.fromisoformat(d).isocalendar()[:2]: d for d in sorted(bm)}.values())
    for a, b in zip(wk, wk[1:]):
        if (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days > 9:
            bm[(dt.date.fromisoformat(a) + dt.timedelta(days=3)).isoformat()] = bm[a]
    cal = sorted(bm)
    o["_bm"] = Frame(cal, [bm[d][0] for d in cal], [bm[d][1] for d in cal])
    L, C = lc.read("hk")
    N = names(o["codes"], C, o["Q"], o["P"])
    F = {}
    for c in o["codes"]:
        try:
            x = facts(c, o, cal, asof)
        except (ValueError, KeyError, ZeroDivisionError, StopIteration) as e:
            print(f"::warning::{c} {N[c][0]}: {e!r}")
            x = None
        if x:
            x["n"] = N[c]
            F[c] = x
    log(f"{len(F)} shares worked out, {sum(bool(x['ph']) for x in F.values())} with a price-earnings record")
    if len(F) < .93 * len(o["codes"]):
        sys.exit("too many shares failed, pages left as they are")
    LO = json.load(open(lc.store("hk"), encoding="utf-8"))
    lc.rank("hk", L, LO)
    spot = {}
    for s in L:
        for x in s["subs"]:
            for i, r in enumerate(x["r"][:3]):
                spot.setdefault(r["t"], []).append((s["id"], x["id"], x["n"], i))
    by = {}
    for x in F.values():
        by.setdefault(x["ind"], []).append(x)
    ui.g.OUT = ROOT
    A = {c for c in json.load(open(os.path.join(ROOT, "data", "a_stocks.json"), encoding="utf-8"))["codes"]}
    ipo = set(json.load(open(os.path.join(ROOT, "data", "hkipo_pages.json"), encoding="utf-8")))
    only = [x for x in os.environ.get("HK_ONLY", "").split(",") if x]
    en = [c for c in F if c in C and N[c][1]]
    for c in only or F:
        x = F[c]
        near = sorted((y for y in by[x["ind"]] if y is not x), key=lambda y: abs(y["mc"] / x["mc"] - 1) if y["mc"] > x["mc"] else abs(x["mc"] / y["mc"] - 1))
        for lang in ("zh", "en"):
            if lang == "zh" or c in en:
                peers = [y for y in near if lang == "zh" or y["c"] in en][:8]
                hk_stock_page.write(lang, x, peers, by[x["ind"]], C.get(c), spot.get(c, []), o["W"]["d"], o["FX"], asof, x["ah"] and x["ah"]["a"] in A, c in ipo, c in en)
    if only:
        return
    for lang in ("zh", "en"):
        hk_list_page.write(lang, [x for c, x in F.items() if lang == "zh" or c in en], asof)
    gone = set()
    for lang in ("", "zh/"):                                # a share that is no longer quoted
        d = os.path.join(ROOT, *(lang + "hk/stock").split("/"))
        for f in os.listdir(d):
            if re.fullmatch(r"\d{5}\.html", f) and f[:5] not in F and f[:5] not in o["codes"]:
                os.remove(os.path.join(d, f))
                gone.add(f[:5])
    hm.save(SOUTH, o["W"])
    hm.save(DATA, dict(fetched_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof, look=mark, codes=sorted(F), en=sorted(en), names={c: N[c][0] for c in F}))
    sitemap(gone)
    log(f"{len(F)} Hong Kong shares, {len(en)} in English too, {asof}")


if __name__ == "__main__":
    main()
