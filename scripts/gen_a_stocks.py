"""A page for each larger A-share, plus a list: /zh/a-share/stock/<code>.html.

    python scripts/gen_a_stocks.py               # fetch, write pages
    A_CACHE=x.pkl python scripts/gen_a_stocks.py # reuse / save the download

Universe: the 1,000 largest A-shares by total market value, every stock with a
listed convertible bond (data/cb.json), and every stock with a lockup expiry
in the next 90 days. Once a stock has a page it keeps it (the list only
grows) until it stops trading.

Sources, all reachable from outside China (the build runs in GitHub Actions):
  * Eastmoney data centre
      RPT_VALUEANALYSIS_DET  price, market value, PE TTM, PB, PS, industry
                             (whole market in ~12 requests; per stock for the
                             5-year history, only the first time a stock is
                             seen; after that each page carries its own weekly
                             PE/PB history forward and today's value is added)
      RPT_LICO_FN_CPD        results: revenue, profit, growth, ROE, margin,
                             dividend plan and yield (whole market per period)
      RPT_F10_ORG_BASICINFO  company facts: full name, province, listing date,
                             chairman, controlling holder, revenue mix, concepts
                             (no profile prose is copied)
      RPT_LIFT_STAGE         lockup expiries in the next year
      dividends, report days, forecasts, shareholders: see a_stock_more.py
  * Tencent fqkline: 5 years of forward-adjusted (qfq) daily closes per stock.

Chinese only, like the rest of /a-share/ (ZH_ONLY in generate_site.py).
"""
import concurrent.futures as cf
import datetime
import html as _html
import json
import os
import pickle
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_a_stocks"]
import gen_home as gh  # noqa: E402
import gen_cb as cb  # noqa: E402
import gen_us_stocks as us  # noqa: E402
import seo  # noqa: E402
import zx_ui  # noqa: E402
import a_stock_page  # noqa: E402
import a_stock_more  # noqa: E402
import fresh  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

DATA = os.path.join(ROOT, "data", "a_stocks.json")
OUTDIR = os.path.join(ROOT, "zh", "a-share", "stock")
DOMAIN = "https://zxcapitalgroup.com"
EM = "https://datacenter-web.eastmoney.com/api/data/v1/get"
UA = {"User-Agent": "Mozilla/5.0 (compatible; ZXCapital research; static site build)",
      "Referer": "https://data.eastmoney.com/"}
TOP_N = 1000
CN = datetime.timezone(datetime.timedelta(hours=8))


T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)


def get(url, tries=3, deadline=60, headers=None):
    """JSON from url. A slow server can trickle bytes forever under a plain
    socket timeout, so the whole read also has a deadline."""
    for i in range(tries):
        try:
            t = time.time()
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or UA), timeout=20) as r:
                buf = b""
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    buf += chunk
                    if time.time() - t > deadline:
                        raise TimeoutError("read deadline")
                return json.loads(buf.decode("utf-8", errors="replace"))
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def em(report, filt, cols="ALL", size=500, sort=None):
    """Every page of a data-centre report."""
    out, page = [], 1
    while True:
        q = dict(reportName=report, columns=cols, pageSize=size, pageNumber=page, source="WEB", client="WEB",
                 filter=filt)
        if sort:
            q["sortColumns"], q["sortTypes"] = sort
        res = get(EM + "?" + urllib.parse.urlencode(q, safe="(),'=", quote_via=urllib.parse.quote)).get("result") or {}
        out += res.get("data") or []
        if page >= (res.get("pages") or 1):
            return out
        page += 1


def wan(v):
    """Eastmoney lockup figures are in 万 (shares or yuan)."""
    v = num(v)
    return v * 1e4 if v is not None else None


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


# ---------------------------------------------------------------- fetch
def latest_valuation():
    """Whole-market valuation on the last date that has a full set."""
    for back in range(0, 10):
        d = (datetime.datetime.now(CN).date() - datetime.timedelta(days=back)).isoformat()
        rows = em("RPT_VALUEANALYSIS_DET", f"(TRADE_DATE='{d}')",
                  "SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,BOARD_NAME,TOTAL_MARKET_CAP,NOTLIMITED_MARKETCAP_A,"
                  "CLOSE_PRICE,CHANGE_RATE,PE_TTM,PE_LAR,PB_MRQ,PS_TTM,TRADE_DATE")
        if len(rows) > 4000:
            return d, {r["SECURITY_CODE"]: r for r in rows}
    raise SystemExit("no full valuation day in the last 10 days")


def results(dates):
    def one(d):
        try:
            return em("RPT_LICO_FN_CPD", f"(REPORTDATE='{d}')",
                      "SECURITY_CODE,REPORTDATE,BASIC_EPS,TOTAL_OPERATE_INCOME,PARENT_NETPROFIT,WEIGHTAVG_ROE,YSTZ,SJLTZ,"
                      "BPS,XSMLL,ASSIGNDSCRPT,ZXGXL,DATATYPE,NOTICE_DATE,MGJYXJJE")
        except Exception as e:  # noqa: BLE001
            print(f"  results {d} failed: {str(e)[:60]}")
            return None
    out = {}
    with cf.ThreadPoolExecutor(4) as ex:
        got = dict(zip(dates, ex.map(one, dates)))
    for d in dates:
        rows = got[d] if got[d] is not None else one(d)
        if rows is None:    # a missing year would shorten every dividend record and empty the dividend screens
            raise RuntimeError(f"no results for {d}; keeping the old pages")
        for r in rows:
            out.setdefault(r["SECURITY_CODE"], {})[d] = r
    return out


def report_dates(today):
    """The latest quarter that most companies have published, plus five years-ends."""
    y = today.year
    q = [f"{y}-09-30", f"{y}-06-30", f"{y}-03-31", f"{y - 1}-12-31", f"{y - 1}-09-30"]
    latest = None
    for d in q:
        if d >= today.isoformat():
            continue
        try:
            res = get(EM + "?" + urllib.parse.urlencode(dict(reportName="RPT_LICO_FN_CPD", columns="SECURITY_CODE",
                                                             pageSize=1, source="WEB", client="WEB", filter=f"(REPORTDATE='{d}')"),
                                                        safe="(),'=")).get("result") or {}
            if (res.get("count") or 0) > 4000:
                latest = d
                break
        except Exception:  # noqa: BLE001
            pass
    ends = [f"{y - k}-12-31" for k in range(1, 6)]
    return ([latest] if latest and latest not in ends else []) + ends


def profiles(codes):
    out = {}
    cols = ("SECURITY_CODE,ORG_NAME,ORG_NAME_EN,PROVINCE,LISTING_DATE,FOUND_DATE,TRADE_MARKET,CHAIRMAN,REAL_CONTROLER,"
            "CONTROL_HOLDER,CONTROL_DIRECT_RATIO,STR_CODEH,BOARD_NAME_1LEVEL,BOARD_NAME_2LEVEL,BOARD_NAME_3LEVEL,"
            "BLGAINIAN,INCOME_STRU_NAMENEW,INCOME_STRU_RATIONEW,MAX_DATE,TOTAL_NUM,ACCOUNT_FIRM")
    for i in range(0, len(codes), 100):
        f = "(SECURITY_CODE in (%s))" % ",".join(f'"{c}"' for c in codes[i:i + 100])
        try:
            for r in em("RPT_F10_ORG_BASICINFO", f, cols):
                out[r["SECURITY_CODE"]] = {k: v for k, v in r.items() if v not in (None, "", "--")}
        except Exception as e:  # noqa: BLE001
            print(f"  profiles chunk failed: {str(e)[:60]}")
    return out


def lifts(today):
    end = (today + datetime.timedelta(days=366)).isoformat()
    try:
        rows = em("RPT_LIFT_STAGE", f"(FREE_DATE>='{today.isoformat()}')(FREE_DATE<'{end}')",
                  "SECURITY_CODE,FREE_DATE,CURRENT_FREE_SHARES,LIFT_MARKET_CAP,FREE_SHARES_TYPE,FREE_RATIO,TOTAL_RATIO",
                  sort=("FREE_DATE", 1))
    except Exception as e:  # noqa: BLE001
        print(f"  lockups failed: {str(e)[:60]}")
        return {}
    out = {}
    for r in rows:
        out.setdefault(r["SECURITY_CODE"], []).append(r)
    return out


def tx_symbol(secucode):
    c, m = secucode.split(".")
    return {"SH": "sh", "SZ": "sz", "BJ": "bj"}.get(m, "sz") + c


def prices(secucode, start):
    """Forward-adjusted daily closes since start. newfqkline returns at most
    640 days ending at the given date, so walk back in pieces (the old
    fqkline endpoint now answers 501)."""
    s = tx_symbol(secucode)
    rows, end = {}, ""
    for _ in range(4):
        d = get(f"https://web.ifzq.gtimg.cn/appstock/app/newfqkline/get?param={s},day,{start},{end},640,qfq",
                headers={"User-Agent": "Mozilla/5.0"})
        k = (d.get("data") or {}).get(s) or {}
        got = [r for r in (k.get("qfqday") or k.get("day") or []) if len(r) > 2]
        new = [r for r in got if r[0] not in rows]
        for r in got:
            rows[r[0]] = float(r[2])
        if len(got) < 600 or not new or got[0][0] <= start:
            break
        end = (datetime.date.fromisoformat(got[0][0]) - datetime.timedelta(days=1)).isoformat()
    return sorted((d_, p_) for d_, p_ in rows.items() if d_ >= start)


def val_hist(code, start):
    rows = em("RPT_VALUEANALYSIS_DET", f'(SECURITY_CODE="{code}")(TRADE_DATE>=\'{start}\')',
              "TRADE_DATE,PE_TTM,PB_MRQ", size=1500, sort=("TRADE_DATE", 1))
    return [(r["TRADE_DATE"][:10], num(r["PE_TTM"]), num(r["PB_MRQ"])) for r in rows]


# ---------------------------------------------------------------- series
def wk(d):
    y, w, _ = datetime.date.fromisoformat(d).isocalendar()
    return f"{y}-{w:02d}"


def weekly(pairs):
    """[(date, v...)] -> {week: (last date, v...)}"""
    out = {}
    for row in pairs:
        out[wk(row[0])] = row
    return out


OLD = re.compile(r'<script type="application/json" id="hd">(.*?)</script>', re.S)


def old_hist(code):
    f = os.path.join(OUTDIR, f"{code}.html")
    if not os.path.exists(f):
        return None
    m = OLD.search(open(f, encoding="utf-8").read())
    try:
        return json.loads(_html.unescape(m.group(1))) if m else None
    except ValueError:
        return None


def pctl(xs, v):
    xs = [x for x in xs if x is not None and x > 0]
    if v is None or v <= 0 or len(xs) < 50:
        return None
    return sum(1 for x in xs if x <= v) / len(xs) * 100


def stats(px):
    """px: [(date, qfq close)] daily."""
    if len(px) < 30:
        return None
    end = datetime.date.fromisoformat(px[-1][0])
    last = px[-1][1]

    def since(day):
        """Return from the last close on or before `day`; None when the stock is younger."""
        xs = [p for d, p in px if d <= day]
        return (last / xs[-1] - 1) * 100 if xs and xs[-1] > 0 else None
    y1 = (end - datetime.timedelta(days=365)).isoformat()
    yr = [p for d, p in px if d >= y1]
    peak, pd, mdd, mp, mt = 0, None, 0, px[0][0], px[0][0]
    for d, p in px:
        if p > peak:
            peak, pd = p, d
        if p / peak - 1 < mdd:
            mdd, mp, mt = p / peak - 1, pd, d
    top = dict(px)[mp]
    rec = next((d for d, p in px if d > mt and p >= top), None)
    yrs = (end - datetime.date.fromisoformat(px[0][0])).days / 365.25
    ye = {}
    for d, p in px:
        ye[d[:4]] = p
    ks = sorted(ye)
    return dict(r1y=since(y1), ytd=since(f"{end.year - 1}-12-31"),
                cagr=((last / px[0][1]) ** (1 / yrs) - 1) * 100 if yrs > 2 and px[0][1] > 0 else None,
                hi=max(yr), lo=min(yr), mdd=mdd * 100, mdd_p=mp, mdd_t=mt,
                rec_days=(datetime.date.fromisoformat(rec) - datetime.date.fromisoformat(mp)).days if rec else None,
                now_dd=(last / peak - 1) * 100, years=[[b, round((ye[b] / ye[a] - 1) * 100, 1), None] for a, b in zip(ks, ks[1:]) if ye[a] > 0],
                yrs=yrs, end=px[-1][0])


def yi(v):
    if v is None:
        return "—"
    if abs(v) >= 1e12:
        return f"{v / 1e12:.2f} 万亿"
    if abs(v) >= 1e8:
        return f"{v / 1e8:,.0f} 亿" if abs(v) >= 1e10 else f"{v / 1e8:.2f} 亿"
    return f"{v / 1e4:,.0f} 万"


def pc(v, d=1, sign=True):
    return "—" if v is None else (f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%")


def xx(v, d=1):
    return "—" if v is None else ("亏损" if v <= 0 else f"{v:.{d}f}")


def cls(v):
    return "" if v is None else "up" if v > 0 else "dn" if v < 0 else ""


def market_of(secu):
    return {"SH": "上交所", "SZ": "深交所", "BJ": "北交所"}.get(secu.split(".")[-1], "")


def sitemap(codes):
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\s*<url><loc>https://zxcapitalgroup\.com/zh/a-share/stock/(?:\d{6}\.html)?</loc>.*?</url>", "", s)
    add = [f"  <url><loc>{DOMAIN}/zh/a-share/stock/</loc><changefreq>daily</changefreq><priority>0.8</priority></url>"]
    add += [f"  <url><loc>{DOMAIN}/zh/a-share/stock/{c}.html</loc><changefreq>daily</changefreq><priority>0.6</priority></url>"
            for c in sorted(codes)]
    s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)


def main():
    g.OUT = ROOT
    today = datetime.datetime.now(CN).date()
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    cache = os.environ.get("A_CACHE")
    mark = fresh.look("gen_a_stocks.py", "a_stock_page.py", "a_stock_more.py", "stock_page.py", "gen_a_screens.py", "a_picks.py", "a_list_page.py")
    if cache and os.path.exists(cache):
        asof, V, R, P, LIFT, PX, VH, X = pickle.load(open(cache, "rb"))
    else:
        asof, V = latest_valuation()
        log(f"valuation {asof}: {len(V)} stocks")
        v = fresh.verdict(old, asof, mark, "08:00")
        if v == "older":
            print(f"::warning::valuation is back at {asof}, pages have {old['asof']}; keeping them")
            return
        if v == "same":
            fresh.checked(DATA, old)
            print(f"no close after {asof}; pages left as they are")
            return
        cbd = json.load(open(cb.DATA, encoding="utf-8"))
        top = sorted(V.values(), key=lambda r: -(num(r["TOTAL_MARKET_CAP"]) or 0))[:TOP_N]
        LIFT = lifts(today)
        soon = (today + datetime.timedelta(days=90)).isoformat()
        uni = {r["SECURITY_CODE"] for r in top}
        uni |= {b["stock_code"] for b in cbd["bonds"] if b.get("stock_code")}
        uni |= {c for c, xs in LIFT.items() if xs[0]["FREE_DATE"][:10] <= soon}
        uni |= set(old.get("codes", []))
        uni = sorted(c for c in uni if c in V)
        log(f"universe {len(uni)}; lockups for {len(LIFT)} stocks")
        import gen_a_screens as scr  # the screens need this year's interim reports too
        R = results(sorted(set(report_dates(today)) | set(scr.periods(today)), reverse=True))
        log(f"results for {len(R)} stocks")
        P = profiles(uni)
        log(f"profiles {len(P)}")
        X = a_stock_more.fetch(sys.modules[__name__], today)
        log(f"dividends {len(X['div'])}, booked report days {len(X['due'])}, forecasts {len(X['fc'])}, holders {len(X['hold'])}")
        start = (today - datetime.timedelta(days=5 * 365 + 10)).isoformat()
        PX, VH = {}, {}
        secu = {c: V[c]["SECUCODE"] for c in uni}

        def one(c):
            try:
                px = prices(secu[c], start)
            except Exception:  # noqa: BLE001
                px = None
            vh = None
            if not old_hist(c):  # first sighting: backfill the valuation history
                try:
                    vh = val_hist(c, start)
                except Exception:  # noqa: BLE001
                    vh = None
            return c, px, vh
        with cf.ThreadPoolExecutor(8) as ex:
            for k, (c, px, vh) in enumerate(ex.map(one, uni), 1):
                px = [x for x in px or [] if x[0] <= asof]      # no half-finished day
                if px:
                    PX[c] = px
                if vh:
                    VH[c] = vh
                if k % 100 == 0 or k == len(uni):
                    log(f"prices {k}/{len(uni)} ({len(PX)} ok, {len(VH)} valuation histories)")
        if cache:
            pickle.dump((asof, V, R, P, LIFT, PX, VH, X), open(cache, "wb"))
    cbd = json.load(open(cb.DATA, encoding="utf-8"))
    bonds = {}
    for b in cbd["bonds"]:
        if b.get("stock_code") and (not b["status"] or b["status"][0] == "waived"):
            bonds.setdefault(b["stock_code"], b)
    uni = sorted(set(PX) | {c for c in old.get("codes", []) if c in V})
    cut = (today - datetime.timedelta(days=5 * 365 + 10)).isoformat()
    H, ST = {}, {}
    for c in uni:
        px = PX.get(c)
        prev = old_hist(c)
        pw = weekly(px) if px else ({wk(d): (d, p) for d, p in zip(prev["d"], prev["p"])} if prev else {})
        if not pw:
            continue
        ev = {}
        if prev:
            for d, e, b in zip(prev["d"], prev["e"], prev["b"]):
                ev[wk(d)] = (e, b)
        for d, e, b in VH.get(c, []):
            ev[wk(d)] = (e, b)
        ev[wk(asof)] = (num(V[c]["PE_TTM"]), num(V[c]["PB_MRQ"]))
        keys = sorted(k for k in pw if pw[k][0] >= cut)
        H[c] = dict(d=[pw[k][0] for k in keys], p=[round(pw[k][1], 2) for k in keys],
                    e=[(round(ev[k][0], 2) if ev.get(k) and ev[k][0] is not None else None) for k in keys],
                    b=[(round(ev[k][1], 3) if ev.get(k) and ev[k][1] is not None else None) for k in keys])
        if px:
            ST[c] = stats(px)
    import gen_a_screens as scr
    F = scr.factors(asof, V, R, [c for c in uni if c in H], today, H)
    IN = {}
    for k, short, _, pick, *_ in scr.STRATS:
        for x in pick(F):
            IN.setdefault(x["c"], []).append((k, short))
    rows = []
    for c in uni:
        if c not in H:
            continue
        v = V[c]
        h = H[c]
        r = R.get(c, {})
        last = r[max(r)] if r else {}
        rows.append(dict(c=c, n=v["SECURITY_NAME_ABBR"], ind=v.get("BOARD_NAME"), p=num(v["CLOSE_PRICE"]),
                         chg=num(v["CHANGE_RATE"]), mc=num(v["TOTAL_MARKET_CAP"]), pe=num(v["PE_TTM"]), pb=num(v["PB_MRQ"]),
                         r1y=(ST.get(c) or {}).get("r1y"), pep=pctl(h["e"], num(v["PE_TTM"])),
                         dy=(lambda d: d / num(v["CLOSE_PRICE"]) * 100 if d and num(v["CLOSE_PRICE"]) else None)(scr.trailing(r)[0])))
    by_ind = {}
    for r in rows:
        by_ind.setdefault(r["ind"], []).append(r)
    for r in rows:
        c = r["c"]
        mine = sorted(by_ind.get(r["ind"], []), key=lambda x: -(x["mc"] or 0))
        i = next((k for k, x in enumerate(mine) if x["c"] == c), 0)
        peers = [x for x in mine[max(0, i - 5): i + 6] if x["c"] != c][:10]
        a_stock_page.write(c, V[c], P.get(c) or (old.get("prof") or {}).get(c, {}), R.get(c, {}), LIFT.get(c, []),
             bonds.get(c), ST.get(c), H[c], peers, asof, sys.modules[__name__], X, r["dy"], scr.trailing(R.get(c, {}))[1], IN.get(c, []))
    try:  # classic screens (/zh/a-share/stock/<key>.html) from the same downloads
        scr.run(asof, V, R, [r["c"] for r in rows], today, F=F)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::A-share screens not refreshed: {str(e)[:120]}")
    import a_list_page
    a_list_page.write(rows, asof, {c: P.get(c) or (old.get("prof") or {}).get(c) for c in uni}, sys.modules[__name__], scr,
                      json.load(open(scr.DATA, encoding="utf-8")))
    keep = {r["c"] for r in rows}
    gone = 0
    for f in os.listdir(OUTDIR):
        if re.fullmatch(r"\d{6}\.html", f) and f[:6] not in keep and f[:6] not in V:
            os.remove(os.path.join(OUTDIR, f))  # delisted: no longer in the valuation report
            gone += 1
    sitemap(keep | {f[:6] for f in os.listdir(OUTDIR) if re.fullmatch(r"\d{6}\.html", f)})
    json.dump(dict(fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof, look=mark,
                   codes=sorted(keep), names={r["c"]: r["n"] for r in rows}, prof={c: P[c] for c in keep if c in P}),
              open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(rows)} A-share pages (asof {asof}; {len(PX)} with prices, {len(VH)} valuation backfills, "
          f"{len(P)} profiles, {len(R)} with results); removed {gone}")


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    main()
