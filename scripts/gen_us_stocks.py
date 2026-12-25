"""A page for every S&P 500 and Nasdaq-100 stock, plus a list page.

    python scripts/gen_us_stocks.py            # fetch everything, write pages
    US_CACHE=x.pkl python scripts/gen_us_stocks.py   # reuse / save the download

    /stock/<T>.html, /zh/stock/<T>.html   one per ticker
    /stock/list/, /zh/stock/list/        every constituent, sortable

The page itself is stock_page.py (new design). The hand-written picks from
gen_picks.py keep their own pages; this script only links to them.

Sources
  * S&P 500 members, GICS sector and sub-industry, headquarters, date added:
    Wikipedia's "List of S&P 500 companies" table.
  * Nasdaq-100 members: Nasdaq's own list API.
  * Chinese names and industry labels, founding year, employees: Eastmoney's
    US company profile report (names and labels only, none of its prose).
  * Prices: Yahoo Finance daily bars (10 years) through yfinance, in bulk.
  * Quarterly revenue, profit and earnings per share: SEC filings (sec_quarters.py).
  * Fundamentals and analyst targets: Yahoo Finance quote summary per ticker.
    A ticker whose request fails keeps yesterday's figures from
    data/us_stocks.json, and its page says how old they are.

The company paragraph is written here from those figures, so no vendor text is
copied.
"""
import concurrent.futures as cf
import datetime
import io
import json
import math
import os
import pickle
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_us_stocks"]
import gen_home as gh  # noqa: E402
import zx_ui  # noqa: E402
import fresh  # noqa: E402
import sec_quarters  # noqa: E402
import stock_page  # noqa: E402
import us_list_page  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

DATA = os.path.join(ROOT, "data", "us_stocks.json")
DOMAIN = "https://zxcapitalgroup.com"
UA_BOT = {"User-Agent": "ZXCapital research (static site build)"}
UA_WEB = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
          "Accept": "application/json"}
WIKI = "https://en.wikipedia.org/w/index.php?title=List_of_S%26P_500_companies&action=render"
NDX = "https://api.nasdaq.com/api/quote/list-type/nasdaq100"
EM = ("https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_USF10_INFO_ORGPROFILE"
      "&columns=SECURITY_CODE,SECURITY_NAME_ABBR,ORG_NAME,BELONG_INDUSTRY,FOUND_DATE,EMP_NUM"
      "&pageSize=500&source=WEB&client=WEB&filter=")

SEC_ZH = {"Information Technology": "信息技术", "Health Care": "医疗保健", "Financials": "金融",
          "Consumer Discretionary": "可选消费", "Communication Services": "通信服务", "Industrials": "工业",
          "Consumer Staples": "日常消费", "Energy": "能源", "Utilities": "公用事业",
          "Real Estate": "房地产", "Materials": "原材料"}
YAHOO_SEC = {"Technology": "Information Technology", "Healthcare": "Health Care",
             "Financial Services": "Financials", "Consumer Cyclical": "Consumer Discretionary",
             "Consumer Defensive": "Consumer Staples", "Basic Materials": "Materials"}
REC_ZH = {"strong_buy": "强烈买入", "buy": "买入", "hold": "持有", "underperform": "跑输大盘",
          "sell": "卖出", "none": "—"}
REC_EN = {"strong_buy": "strong buy", "buy": "buy", "hold": "hold", "underperform": "underperform",
          "sell": "sell", "none": "—"}
INFO_KEYS = ["longName", "shortName", "marketCap", "trailingPE", "forwardPE", "priceToSalesTrailing12Months",
             "priceToBook", "dividendRate", "beta", "totalRevenue", "revenueGrowth", "earningsGrowth",
             "grossMargins", "operatingMargins", "profitMargins", "returnOnEquity", "trailingEps", "forwardEps",
             "targetMeanPrice", "targetHighPrice", "targetLowPrice", "numberOfAnalystOpinions",
             "recommendationKey", "fullTimeEmployees", "city", "state", "country", "sector", "industry",
             "exchange", "freeCashflow", "debtToEquity"]


def T(zh, a, b):
    return a if zh else b


def get(url, headers, tries=3, raw=False):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=40) as r:
                b = r.read()
            return b.decode("utf-8") if raw else json.loads(b)
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


# ---------------------------------------------------------------- universe
def universe(old):
    """[{t, n, sec, sub, hq, added, founded, idx}] or the cached one."""
    import pandas as pd
    out = {}
    try:
        tb = pd.read_html(io.StringIO(get(WIKI, UA_BOT, raw=True)))[0]
        for _, r in tb.iterrows():
            t = str(r["Symbol"]).strip()
            out[t] = dict(t=t, n=str(r["Security"]), sec=str(r["GICS Sector"]), sub=str(r["GICS Sub-Industry"]),
                          hq=str(r["Headquarters Location"]), added=str(r["Date added"])[:10],
                          founded=re.sub(r"\s*\(.*", "", str(r["Founded"]))[:20], idx=["sp"], cik=int(r["CIK"]))
        if len(out) < 480:
            raise ValueError(f"only {len(out)} rows")
        rows = ndx_rows()
        if len(rows) < 95:
            # membership changes about once a year: keep yesterday's list
            rows = [dict(symbol=x["t"], companyName=x["n"]) for x in old.get("universe", []) if "ndx" in x["idx"]]
            print(f"  Nasdaq-100 list unavailable; reusing {len(rows)} cached members")
            if len(rows) < 95:
                raise ValueError("no Nasdaq-100 list")
        for r in rows:
            t = r["symbol"].replace("/", ".").strip()
            if t in out:
                out[t]["idx"].append("ndx")
            else:
                out[t] = dict(t=t, n=re.sub(r"\s+(Common Stock|Class [A-C].*|Ordinary Shares.*|American Depositary.*|"
                                            r"ADS|Depositary.*)$", "", r["companyName"]).strip(),
                              sec=None, sub=None, hq=None, added=None, founded=None, idx=["ndx"])
        return sorted(out.values(), key=lambda x: x["t"])
    except Exception as e:  # noqa: BLE001
        print(f"  universe fetch failed ({str(e)[:80]}); using the cached list")
        return old.get("universe") or []


def ndx_rows():
    """Nasdaq's API turns away Python's TLS client but answers curl."""
    import subprocess
    try:
        r = subprocess.run(["curl", "-s", "-m", "30", "-A", UA_WEB["User-Agent"], "-H", "Accept: application/json", NDX],
                           capture_output=True, timeout=45)
        return json.loads(r.stdout)["data"]["data"]["rows"]
    except Exception as e:  # noqa: BLE001
        print(f"  Nasdaq-100 fetch failed ({str(e)[:60]})")
        return []


def zh_profiles(tickers):
    out = {}
    for i in range(0, len(tickers), 120):
        chunk = tickers[i:i + 120]
        f = "(SECURITY_CODE in (%s))" % ",".join('"%s"' % t.replace(".", "_") for t in chunk)
        try:
            res = get(EM + urllib.parse.quote(f), {"User-Agent": "Mozilla/5.0"}).get("result") or {}
        except Exception as e:  # noqa: BLE001
            print(f"  eastmoney profiles failed for a chunk ({str(e)[:60]})")
            continue
        for r in res.get("data") or []:
            t = r["SECURITY_CODE"].replace("_", ".")
            out[t] = dict(n=r.get("SECURITY_NAME_ABBR"), org=r.get("ORG_NAME"), ind=r.get("BELONG_INDUSTRY"),
                          found=(r.get("FOUND_DATE") or "")[:4] or None, emp=r.get("EMP_NUM"))
    return out


def yahoo(t):
    return t.replace(".", "-")


def fetch_info(t):
    import yfinance as yf
    for i in range(3):
        try:
            info = yf.Ticker(yahoo(t)).info or {}
            if not (info.get("shortName") or info.get("longName")):
                raise ValueError("empty")
            return {k: info.get(k) for k in INFO_KEYS if info.get(k) is not None}
        except Exception:  # noqa: BLE001
            time.sleep(1.5 * (i + 1))
    return None


def fetch_prices(tickers):
    import yfinance as yf
    out = {}
    syms = [yahoo(t) for t in tickers] + ["SPY"]
    for i in range(0, len(syms), 120):
        chunk = syms[i:i + 120]
        for attempt in range(3):
            try:
                df = yf.download(chunk, period="10y", auto_adjust=False, actions=True, progress=False, threads=True, group_by="ticker")
                break
            except Exception:  # noqa: BLE001
                time.sleep(5 * (attempt + 1))
        else:
            continue
        for s in chunk:
            try:
                sub = df[s][["Close", "Adj Close", "Stock Splits"]].dropna(subset=["Close", "Adj Close"])
            except Exception:  # noqa: BLE001
                continue
            if len(sub) > 30:
                out[s.replace("-", ".") if s != "SPY" else "SPY"] = sub
    return out


# ---------------------------------------------------------------- numbers
def money(v, zh):
    if v is None:
        return "—"
    if zh:
        if abs(v) >= 1e12:
            return f"{v / 1e12:.2f} 万亿美元"
        if abs(v) >= 1e8:
            return f"{v / 1e8:,.0f} 亿美元" if abs(v) >= 1e10 else f"{v / 1e8:.1f} 亿美元"
        return f"{v / 1e4:,.0f} 万美元"
    for div, s in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(v) >= div:
            return f"{'-' if v < 0 else ''}${abs(v) / div:,.{2 if div == 1e12 else 1}f}{s}"
    return f"{'-' if v < 0 else ''}${abs(v):,.0f}"


def pc(v, d=1, sign=True):
    return "—" if v is None else (f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%")


def x_(v, d=1):
    return "—" if v is None or v <= 0 else f"{v:.{d}f}"


def cls(v):
    return "" if v is None else "up" if v > 0 else "dn" if v < 0 else ""


# ---------------------------------------------------------------- pages
def name_of(u, z, zh):
    if zh and z and z.get("n"):
        return re.sub(r"-[A-C]$", "", z["n"]) if u["t"] not in ("GOOGL", "GOOG", "FOX", "FOXA", "NWS", "NWSA", "BRK.B") else z["n"]
    return u["n"]


# Followed here though in neither index. `y` is the ticker to read when it has changed.
EXTRA = [dict(t="SNOW", n="Snowflake", sec="Information Technology", sub="Application Software", hq="Bozeman, Montana", added=None, founded="2012", idx=[], cik=1640147),
         dict(t="NET", n="Cloudflare", sec="Information Technology", sub="Internet Services & Infrastructure", hq="San Francisco, California", added=None, founded="2009", idx=[], cik=1477333),
         # Barrick moved from GOLD to B in May 2025; GOLD now belongs to another company
         dict(t="GOLD", y="B", show="B", was="GOLD", n="Barrick Mining", sec="Materials", sub="Gold", hq="Toronto, Canada", added=None, founded="1983", idx=[])]
# SEC numbers of the Nasdaq-100 names outside the S&P 500 table that file quarterly reports
CIK = {"ALAB": 1736297, "ALNY": 1178670, "CRWV": 1769628, "MSTR": 1050446, "RKLB": 1819994, "MELI": 1099590, "SPCX": 1181412, "SHOP": 1594805}


def peers_of(u, R, by_sec, sub):
    """Up to nine tickers, this one included: its sub-industry first, then its sector's companies nearest in size."""
    t = u["t"]
    mc = lambda x: R[x].get("mcap") or 0  # noqa: E731
    me = mc(t) if t in R else 0
    alias = {"GOOG", "FOX", "NWS"} - {t}                # second share classes of a company already listed
    pool = [r["t"] for r in by_sec.get(u["sec"], []) if r["t"] not in alias]
    same = sorted((x for x in pool if x != t and sub.get(x) and sub[x] == u.get("sub")), key=lambda x: -mc(x))[:8]
    rest = sorted((x for x in pool if x != t and x not in same and mc(x)), key=lambda x: abs(math.log(mc(x) / me)) if me else -mc(x))
    return [t] + (same + rest[:max(0, 8 - len(same))] if len(same) < 5 else same)


def peer_row(t, inf, r):
    f = lambda k: inf[k] * 100 if inf.get(k) is not None else None  # noqa: E731
    return dict(t=t, pe=inf.get("trailingPE"), ps=inf.get("priceToSalesTrailing12Months"), g=f("revenueGrowth"), m=f("profitMargins"), mcap=inf.get("marketCap"))


def sitemap(tickers):
    pth = os.path.join(ROOT, "sitemap.xml")
    s = open(pth, encoding="utf-8").read()
    s = re.sub(r'\s*<url><loc>https://zxcapitalgroup\.com(?:/zh)?/stock/list/</loc>.*?</url>', "", s)
    have = set(re.findall(r"<loc>https://zxcapitalgroup\.com((?:/zh)?/stock/[^<]+)</loc>", s))
    add = [f"  <url><loc>{DOMAIN}{x}/stock/list/</loc><changefreq>daily</changefreq><priority>0.8</priority></url>" for x in ("", "/zh")]
    for t in sorted(tickers):
        for x in ("", "/zh"):
            if f"{x}/stock/{t}.html" not in have:
                add.append(f"  <url><loc>{DOMAIN}{x}/stock/{t}.html</loc><changefreq>daily</changefreq><priority>0.6</priority></url>")
    s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
    open(pth, "w", encoding="utf-8").write(s)


def reached(PX):
    """The newest trading day in the download, and how many tickers have it."""
    ends = [df.index[-1].strftime("%Y-%m-%d") for df in PX.values() if len(df)]
    return max(ends), ends.count(max(ends))


def main():
    g.OUT = ROOT
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    from picks_content import STOCK_ORDER, SEASON_ORDER
    picks = set(STOCK_ORDER) | set(SEASON_ORDER)          # hand-written pages, gen_picks.py
    prof = {x["t"]: x for x in g.STOCKS}
    only = set(filter(None, os.environ.get("US_ONLY", "").split(",")))   # a few tickers, for trying out a change
    cache = os.environ.get("US_CACHE")
    mark = fresh.look("gen_us_stocks.py", "stock_page.py", "us_list_page.py", "sec_quarters.py")
    if cache and os.path.exists(cache):
        U, Z, INFO, PX = pickle.load(open(cache, "rb"))
    else:
        U = universe(old)
        if len(U) < 450:
            sys.exit(f"universe has {len(U)} names; keeping the old pages")
        tick = [u["t"] for u in U] + [x["t"] for x in EXTRA]
        Z = zh_profiles(tick) or old.get("zh", {})
        PX = fetch_prices(tick)
        if "SPY" in PX and len(PX) >= 400 and not only:
            last, at = reached(PX)
            v = fresh.verdict(old, last, mark, "21:15", at)
            if v == "older":
                print(f"::warning::Yahoo is back at {last}, pages have {old['asof']}; keeping them")
                return
            if v == "same":
                fresh.checked(DATA, old)
                print(f"no close after {last}; pages left as they are")
                return
        today = datetime.date.today().isoformat()
        INFO = {}
        with cf.ThreadPoolExecutor(4) as ex:
            for t, inf in zip(tick, ex.map(fetch_info, tick)):
                if inf:
                    inf["_d"] = today
                    INFO[t] = inf
        miss = [t for t in tick if t not in INFO]
        if miss:
            print(f"  retrying {len(miss)} fundamentals slowly ...")
            time.sleep(15)
            for t in miss:
                inf = fetch_info(t)
                if inf:
                    inf["_d"] = today
                    INFO[t] = inf
                time.sleep(1)
        for t in tick:  # carry yesterday's figures for whatever still failed
            if t not in INFO and t in old.get("info", {}):
                INFO[t] = old["info"][t]
        if cache:
            pickle.dump((U, Z, INFO, PX), open(cache, "wb"))
    spy = PX.get("SPY")
    if spy is None or len(PX) < 400:
        sys.exit(f"prices for only {len(PX)} tickers; keeping the old pages")
    ST, SPLIT = {}, {}
    for u in U:
        u.setdefault("cik", CIK.get(u["t"]))
    for u in U + EXTRA:
        t, src = u["t"], u.get("y") or u["t"]
        if src in PX:
            ST[t] = stock_page.history(PX[src], spy)
            SPLIT[t] = [(i.strftime("%Y-%m-%d"), float(v)) for i, v in PX[src]["Stock Splits"].items() if v and v == v]
            if src != t and src in INFO:
                INFO[t] = INFO[src]
    # Yahoo's sector for the Nasdaq-100 names that are not in the S&P 500
    for u in U:
        if not u["sec"] and INFO.get(u["t"], {}).get("sector"):
            u["sec"] = YAHOO_SEC.get(INFO[u["t"]]["sector"], INFO[u["t"]]["sector"])
        if not u.get("hq") and INFO.get(u["t"]):
            i = INFO[u["t"]]
            u["hq"] = ", ".join(x for x in (i.get("city"), i.get("state") or i.get("country")) if x) or None
    asof = max(s["end"] for s in ST.values())
    d = {"today": datetime.date.today().isoformat(), "asof": asof}
    Z["GOLD"] = {"n": "巴里克矿业", "ind": "黄金"}
    names = {u["t"]: (name_of(u, Z.get(u["t"]), True), u["n"]) for u in U + EXTRA}
    rows = []
    for u in U:
        st, inf = ST.get(u["t"]), INFO.get(u["t"], {})
        if not st:
            continue
        rows.append(dict(t=u["t"], zh=names[u["t"]][0], en=u["n"], sec=u["sec"], idx=u["idx"], price=st["price"],
                         chg=st["chg"], r1y=st["r1y"], ytd=st["rytd"], mcap=inf.get("marketCap"),
                         pe=inf.get("trailingPE"), fpe=inf.get("forwardPE"),
                         dy=inf["dividendRate"] / st["price"] * 100 if inf.get("dividendRate") else None))
    by_sec = {}
    for r in rows:
        by_sec.setdefault(r["sec"], []).append(r)
    QTR = sec_quarters.get(U + EXTRA, INFO, SPLIT)
    try:                                   # tickers with a perpetual contract on the after-hours page
        COIN = {r["t"]: r["coin"] if ":" in r["coin"] else "xyz:" + r["coin"] for r in json.load(open(os.path.join(ROOT, "data", "afterhours.json"), encoding="utf-8"))["rows"] if r.get("direct")}
    except (OSError, KeyError, ValueError):
        COIN = {}
    sub = {u["t"]: u.get("sub") for u in U + EXTRA}
    R = {r["t"]: r for r in rows}
    PEH = {t: stock_page.pe_history(ST[t], QTR.get(t), SPLIT[t], INFO.get(t, {}).get("trailingPE")) for t in ST}
    for r in rows:
        r["pep"] = (PEH.get(r["t"]) or {}).get("below")
    made = 0
    for u in U + EXTRA:
        t = u["t"]
        if t in picks or t not in ST or not INFO.get(t) or only and t not in only:
            continue
        inf, st = INFO[t], ST[t]
        group = peers_of(u, R, by_sec, sub)
        peers = [peer_row(x, INFO.get(x, {}), R.get(x)) for x in group]
        pe = PEH.get(t)
        by_pe = sorted(r["pe"] for r in by_sec.get(u["sec"], []) if r.get("pe") and r["pe"] > 0)
        for lang in ("en", "zh"):
            stock_page.write(lang, u, Z.get(t), inf, st, peers, d, names, pe, QTR.get(t), COIN.get(t), prof.get(t, {}), sys.modules[__name__], by_pe)
        made += 1
    for lang in ("en", "zh"):
        us_list_page.write(lang, rows, asof, sys.modules[__name__])
    sitemap([u["t"] for u in U + EXTRA if u["t"] in ST])
    json.dump(dict(fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof,
                   look=mark, at=reached(PX)[1], universe=U, zh=Z, info=INFO,
                   rows=[{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]),
              open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(U)} constituents, {len(ST)} with prices, {sum(1 for t in INFO if INFO[t].get('_d') == d['today'])} fresh "
          f"fundamentals, {len(Z)} Chinese names; wrote {made * 2} stock pages + 2 list pages")


if __name__ == "__main__":
    main()
