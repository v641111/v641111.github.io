# -*- coding: utf-8 -*-
"""What each US-listed company earns its revenue from, and results of the ones that file no 10-Q.

    segments(tickers)              -> {ticker: {cur, start, end, tot, ptot, seg: [[raw name, value, a year earlier]]}}
    rows(o, zh, ticker)            -> what a page shows: [[label, share %, change %, value]], largest first
    results(tickers, ...)          -> quarters and trailing earnings in the shape of sec_quarters.get(), in dollars
    rates(currencies)              -> {currency: [[month, units per dollar], ...]}

Figures: the latest report of each company as tabulated by Eastmoney. Its segment names are machine
translations, so content/us_segment_names.json holds a checked Chinese and English name for each ("T:name"
where one ticker means something else by it). A name not in the file yet is shown as it comes on Chinese
pages and joins "Other" on English ones; `python scripts/us_segments.py` lists those.

data/us_segments.json keeps everything; a request that fails leaves the last figures in place.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "us_segments.json")
API = "https://datacenter-web.eastmoney.com/api/data/v1/get?source=WEB&client=WEB&pageSize=500&reportName="
D = dt.date.fromisoformat
NAMES = json.load(open(os.path.join(ROOT, "content", "us_segment_names.json"), encoding="utf-8"))
BANK = ("利息收入", "利息费用")
_mem = {}


def load():
    if not _mem:
        _mem.update(json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {})
        for k in ("seg", "q", "fx"):
            _mem.setdefault(k, {})
    return _mem


def save():
    json.dump(load(), open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


def fresh(k):
    lim = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=20)).strftime("%Y-%m-%dT%H:%MZ")
    return load().get(k + "_at", "") > lim


def stamp(k):
    load()[k + "_at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def query(report, cols, flt, sort):
    out, page = [], 1
    while True:
        u = API + f"{report}&columns={cols}&pageNumber={page}&sortColumns={sort}&sortTypes={','.join(['1'] + ['-1'] * sort.count(','))}&filter=" + urllib.parse.quote(flt)
        for i in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                    res = json.loads(r.read()).get("result") or {}
                break
            except Exception:  # noqa: BLE001
                if i == 2:
                    raise
                time.sleep(2 * (i + 1))
        out += res.get("data") or []
        if page >= (res.get("pages") or 1):
            return out
        page += 1


def chunks(tick, one):
    """Three requests at a time; a chunk that fails is skipped and keeps its old figures."""
    def safe(c):
        try:
            return one("(SECURITY_CODE in (%s))" % ",".join('"%s"' % t.replace(".", "_") for t in c))
        except Exception as e:  # noqa: BLE001
            print(f"  company reports: a chunk failed ({str(e)[:60]})")
            return []
    with cf.ThreadPoolExecutor(3) as ex:
        return [r for d in ex.map(safe, [tick[i:i + 40] for i in range(0, len(tick), 40)]) for r in d]


def segments(tick):
    m = load()
    if fresh("seg") and all(t in m["seg"] or t in m.get("none", []) for t in tick):
        return m["seg"]
    since = (dt.date.today() - dt.timedelta(days=800)).isoformat()
    raw = chunks(tick, lambda f: query("RPT_USF10_INFO_PRODUCTSTRUCTURE", "SECURITY_CODE,START_DATE,REPORT_DATE,CURRENCY,PRODUCT_NAME,MAIN_BUSINESS_INCOME,IS_TOTAL",
                                       f + f"(REPORT_DATE>='{since}')", "SECURITY_CODE,REPORT_DATE"))
    T = {}
    for r in raw:
        if r["MAIN_BUSINESS_INCOME"] is not None and r["START_DATE"]:
            T.setdefault(r["SECURITY_CODE"].replace("_", "."), {}).setdefault((r["START_DATE"][:10], r["REPORT_DATE"][:10]), []).append(r)
    for t, per in T.items():
        for k in sorted(per, key=lambda k: (k[1], k[0]), reverse=True):
            part = {r["PRODUCT_NAME"]: r["MAIN_BUSINESS_INCOME"] for r in per[k] if str(r["IS_TOTAL"]) != "1"}
            tot = next((r["MAIN_BUSINESS_INCOME"] for r in per[k] if str(r["IS_TOTAL"]) == "1"), None)
            # only a table whose parts add up to its own total
            if not tot or tot <= 0 or abs(sum(part.values()) / tot - 1) > .02:
                continue
            n, before = (D(k[1]) - D(k[0])).days, {}
            for q in per:
                if abs((D(q[1]) - D(q[0])).days - n) < 10 and 355 <= (D(k[1]) - D(q[1])).days <= 375:
                    before = {r["PRODUCT_NAME"]: r["MAIN_BUSINESS_INCOME"] for r in per[q]}
            m["seg"][t] = dict(cur=per[k][0]["CURRENCY"], start=k[0], end=k[1], tot=tot, ptot=before.get("总计"),
                               seg=sorted(([a, b, before.get(a)] for a, b in part.items()), key=lambda x: -x[1]))
            break
    if len(T) > .8 * len(tick):
        m["none"] = [t for t in tick if t not in m["seg"]]
        stamp("seg")
    save()
    return m["seg"]


def name(raw, t):
    return NAMES.get(f"{t}:{raw}") or NAMES.get(raw)


def rows(o, zh, t, most=7):
    """Interest paid comes off interest earned; parts under 2% and names not yet translated go to Other;
    eliminations between divisions are left out, so shares can pass 100%."""
    S = {a: [b, c] for a, b, c in o["seg"]}
    if all(k in S for k in BANK):
        a, b = S.pop(BANK[0]), S.pop(BANK[1])
        S["净利息收入"] = [a[0] + b[0], a[1] + b[1] if a[1] is not None and b[1] is not None else None]
    out, rest = {}, [0, 0]
    for raw, (v, p) in sorted(S.items(), key=lambda x: -x[1][0]):
        nm = name(raw, t)
        lab = nm[0 if zh else 1] if nm else raw if zh else None
        other = lab in (None, "其他", "Other", "All other")
        if v <= 0:
            continue
        if other or v / o["tot"] < .02 or len(out) >= most and lab not in out:
            rest[0] += v
            rest[1] = rest[1] + p if p is not None and rest[1] is not None else None
        elif lab in out:
            out[lab] = [out[lab][0] + v, out[lab][1] + p if p is not None and out[lab][1] is not None else None]
        else:
            out[lab] = [v, p]
    if rest[0] / o["tot"] >= .01 and out:
        out["其他" if zh else "Other"] = rest
    ch = lambda v, p: (v / p - 1) * 100 if p and p > 0 else None  # noqa: E731
    return [[k, v / o["tot"] * 100, ch(v, p), v] for k, (v, p) in out.items()]


def share(o, raws):
    """The part of revenue, 0 to 1, that the named segments bring in; None when the company now splits it another way."""
    v = [b for a, b, _ in o["seg"] if a in raws]
    return sum(v) / o["tot"] if v else None


def rates(curs):
    """Month-end units of each currency per dollar over ten years, the latest rate last."""
    import yfinance as yf
    m = load()
    for c in sorted(set(curs) - {"USD", None}):
        if c in m["fx"] and fresh("fx"):
            continue
        try:
            s = yf.Ticker(f"{c}=X").history(period="10y")["Close"].dropna()
            if len(s) > 200:
                last = {}
                for d, v in s.items():
                    last[d.strftime("%Y-%m")] = round(float(v), 5)
                m["fx"][c] = [[k, last[k]] for k in sorted(last)]
        except Exception as e:  # noqa: BLE001
            print(f"  exchange rate {c}: {str(e)[:60]}")
    stamp("fx")
    save()
    return m["fx"]


def dollars(inf, fx):
    """Yahoo gives revenue and cash flow of foreign companies in their own currency; put them in dollars."""
    c = inf.get("financialCurrency")
    if not c or c == "USD" or inf.get("_usd"):
        return
    r = fx[c][-1][1] if c in fx else None
    for k in ("totalRevenue", "freeCashflow"):
        if inf.get(k) is not None:
            inf[k] = inf[k] / r if r else None
    inf["priceToSalesTrailing12Months"] = inf["marketCap"] / inf["totalRevenue"] if inf.get("marketCap") and inf.get("totalRevenue") else None
    inf.pop("priceToBook", None)          # a dollar price over a book value in another currency
    inf["_usd"] = c


def results(tick, info, splits, fx):
    """Quarterly revenue, profit and trailing earnings per listed share, in dollars, for companies without SEC quarters."""
    m = load()
    if not (fresh("q") and all(t in m["q"] for t in tick)):
        raw = chunks(tick, lambda f: query("RPT_USF10_FN_GMAININDICATOR", "SECURITY_CODE,START_DATE,REPORT_DATE,CURRENCY_ABBR,OPERATE_INCOME,PARENT_HOLDER_NETPROFIT,DILUTED_EPS,BASIC_EPS",
                                           f + '(DATE_TYPE="单季报")(REPORT_DATE>=\'2014-01-01\')', "SECURITY_CODE,REPORT_DATE"))
        got = {}
        for r in raw:
            got.setdefault(r["SECURITY_CODE"].replace("_", "."), {}).setdefault(r["REPORT_DATE"][:10], [r["OPERATE_INCOME"], r["PARENT_HOLDER_NETPROFIT"], r["DILUTED_EPS"] if r["DILUTED_EPS"] is not None else r["BASIC_EPS"], r["CURRENCY_ABBR"]])
        for t in tick:
            if t in got:
                m["q"][t] = [[k, *got[t][k]] for k in sorted(got[t])]
            elif len(got) > .5 * len(tick):
                m["q"].setdefault(t, [])
        stamp("q")
        save()
    out = {}
    for t in tick:
        Q = m["q"].get(t) or []
        # an unbroken run up to the latest quarter, reported in one currency
        i = len(Q) - 1
        while i > 0 and 70 <= (D(Q[i][0]) - D(Q[i - 1][0])).days <= 115 and Q[i - 1][4] == Q[-1][4]:
            i -= 1
        Q = Q[max(i, 0):]
        if not Q or (dt.date.today() - D(Q[-1][0])).days > 250:
            continue
        cur = Q[-1][4]
        if cur != "USD" and cur not in fx:
            continue
        now = fx[cur][-1][1] if cur != "USD" else 1
        month = dict(fx.get(cur, []))
        r = {"src": "em", "cur": cur, "rate": now, "s": dt.date.today().isoformat()}
        q = [[k, round(a / now / 1e6, 1), round(b / now / 1e6, 1)] for k, a, b, *_ in Q[-24:] if a and b is not None]
        want = info.get(t, {}).get("totalRevenue")
        if len(q) >= 6 and len(q) == len(Q[-24:]) and want and abs(sum(x[1] for x in q[-4:]) * 1e6 / want - 1) < .25:
            r["q"] = q
        r["e"] = earnings(Q, splits.get(t, []), info.get(t, {}).get("trailingEps"), now, month) or []
        if not r["e"]:
            r.pop("e")
        if "q" in r or "e" in r:
            out[t] = r
    return out


def earnings(Q, splits, eps_now, now, month):
    """[[public from, earnings per listed share over four quarters]]. How many ordinary shares one listed share
    stands for is read off Yahoo's current figure, and the series is dropped when no whole ratio fits."""
    E = []
    for i in range(3, len(Q)):
        four = Q[i - 3:i + 1]
        if any(x[3] is None or x[2] is None for x in four):
            E.clear()
            continue
        E.append([four[3][0], sum(x[3] for x in four), four[3][2] / four[3][3] if four[3][3] else None])
    if len(E) < 4 or not eps_now or not E[-1][1]:
        return None
    # a split shows as a jump in the share count that profit and earnings per share imply
    for i in range(len(E) - 1, 0, -1):
        a, b = E[i - 1][2], E[i][2]
        if a and b and a > 0 and b > 0:
            for _d, s in splits:
                if s > 1 and .8 < b / a / s < 1.25:
                    for x in E[:i]:
                        x[1], x[2] = x[1] / s, x[2] * s if x[2] else None
                    break
    # a jump that no split of the listed share explains (the home shares were split): keep what follows it
    n = [(i, x[2]) for i, x in enumerate(E) if x[2] and x[2] > 0]
    for (_, a), (j, b) in reversed(list(zip(n, n[1:]))):
        if not .6 < b / a < 1.7:
            E = E[j:]
            break
    if len(E) < 4:
        return None
    k = eps_now * now / E[-1][1]
    fit = min((1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 25, 30, 40, 50, .5, .25, .2, .1, 1 / 3), key=lambda x: abs(math_log(k / x)) if k > 0 else 9)
    if k <= 0 or abs(k / fit - 1) > .12:
        return None
    out = []
    for end, v, _ in E:
        day = D(end) + dt.timedelta(days=45)
        out.append([day.isoformat(), round(v * fit / (month.get(day.strftime("%Y-%m")) or now), 4)])
    return [x for x in out if x[0] <= dt.date.today().isoformat()]


def math_log(x):
    import math
    return math.log(x)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    miss = [(t, a) for t, o in load()["seg"].items() for a, v, _ in o["seg"] if v / o["tot"] >= .02 and not name(a, t)]
    print(f"{len(load()['seg'])} companies; {len(miss)} segment names to translate")
    print("\n".join(f"{t}\t{a}" for t, a in miss))
