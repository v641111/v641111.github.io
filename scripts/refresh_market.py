#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Refresh the ETF / stock / crypto pages with live figures.

Those 364 pages (182 x2 languages) were built from Python literals last touched
2026-03-08 and carried no date, so prices were off by a median of 39% - PLTR at
$28 against $168, BTC at $97k against $61k. This pulls current numbers and
rebuilds only those three sections.

    python scripts/refresh_market.py            # fetch + rebuild
    MARKET_CACHE=x.pkl python scripts/refresh_market.py --offline  # rebuild from data/market.json and saved histories

Deliberately does NOT run generate_site.py's __main__: that writes into
OUT="zxcapital-site" (a stale copy of the site, now deleted) after rmtree-ing
it, and its page list has no cb/, us-stock/ or valuation/, so a full run would
drop those sections. This imports the page builders, points OUT at the repo
root, and regenerates exactly the three sections it refreshed.
"""
import datetime
import json
import os
import pickle
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "market.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

OFFLINE = "--offline" in sys.argv

sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, ["refresh_market"]
os.chdir(ROOT)
import generate_site as g  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import asset_page  # noqa: E402
sys.argv = _argv
CACHE = os.environ.get("MARKET_CACHE")       # a file to keep the price histories in, for --offline

# CoinGecko lists a few of our symbols under a different id or outside the top
# 500 by market cap; look those up directly.
GECKO_IDS = {"MKR": "maker"}

# The site uses the exchange spelling in its URLs; Yahoo wants a dash.
YAHOO_ALIAS = {"BRK.B": "BRK-B", "BRK.A": "BRK-A", "BF.B": "BF-B",
               # SPDR renamed SPLG to SPYM in Oct 2025; the page keeps its old URL
               "SPLG": "SPYM",
               # Barrick moved from NYSE: GOLD to B in May 2025; GOLD is now
               # Gold.com, which put a bullion dealer's figures on Barrick's page
               "GOLD": "B"}


# ---------------------------------------------------------------- formatting
def money(v, dp=2):
    if v is None:
        return None
    v = float(v)
    for cut, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= cut:
            return f"${v / cut:.{1 if cut >= 1e9 else 0}f}{suf}"
    return f"${v:,.{dp}f}"


def plain(v, dp=2):
    return None if v is None else f"${float(v):,.{dp}f}"


def pct(v, dp=1, sign=True):
    if v is None:
        return None
    s = f"{float(v):+.{dp}f}%" if sign else f"{float(v):.{dp}f}%"
    return s


def num(v, dp=1):
    return None if v is None else f"{float(v):.{dp}f}"


def count(v):
    if v is None:
        return None
    v = float(v)
    for cut, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= cut:
            return f"{v / cut:.1f}{suf}"
    return f"{v:.0f}"


def ok(v):
    """Yahoo hands back None, NaN and inf; treat all three as missing."""
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if f != f or f in (float("inf"), float("-inf")) else f


# ---------------------------------------------------------------- yahoo
def returns_from_history(hist):
    """YTD plus the seven windows the ETF template shows.

    1m/3m/6m/1y are cumulative; 3y/5y/10y are annualised, which is how the
    page's existing figures read and the convention for fund returns. A window
    longer than the fund's history yields None so the template prints N/A —
    the old value must not survive, or the page keeps publishing a number from
    March behind a December date.
    """
    out = {k: None for k in ("1m", "3m", "6m", "1y", "3y", "5y", "10y")}
    if hist is None or hist.empty or "Close" not in hist:
        return out, None
    closes = hist["Close"].dropna()
    if len(closes) < 2:
        return out, None
    last = float(closes.iloc[-1])

    jan = closes[closes.index >= f"{closes.index[-1].year}-01-01"]
    ytd = (last / float(jan.iloc[0]) - 1) * 100 if len(jan) else None

    for label, days in (("1m", 21), ("3m", 63), ("6m", 126), ("1y", 252)):
        if len(closes) > days:
            out[label] = pct((last / float(closes.iloc[-days - 1]) - 1) * 100)
    for label, years in (("3y", 3), ("5y", 5), ("10y", 10)):
        days = 252 * years
        if len(closes) > days:
            total = last / float(closes.iloc[-days - 1])
            if total > 0:
                out[label] = pct((total ** (1 / years) - 1) * 100)
    return out, ytd


def history_stats(hist):
    """Raw figures the detail pages turn into prose: drawdowns, volatility,
    calendar-year returns, distance from the 52-week range and the 200-day
    average. Numbers stay unformatted here; scripts/page_analysis.py words them.
    """
    try:
        c = hist["Close"].dropna()
    except Exception:  # noqa: BLE001
        return None
    if len(c) < 130:
        return None
    last = float(c.iloc[-1])
    d = lambda ts: str(ts.date())
    st = {"start": d(c.index[0]), "end": d(c.index[-1]), "n": len(c)}
    ten = c[c.index >= c.index[-1] - __import__("pandas").DateOffset(years=10)]
    peak = ten.cummax()
    dd = ten / peak - 1
    t = dd.idxmin()
    p = ten[:t].idxmax()
    after = ten[t:]
    rec = after[after >= float(ten[p])]
    st.update(mdd=round(float(dd.min()) * 100, 1), mdd_peak=d(p), mdd_trough=d(t),
              mdd_rec=d(rec.index[0]) if len(rec) else None,
              dd_now=round((last / float(ten.max()) - 1) * 100, 1))
    y1 = c.iloc[-253:]
    hi, lo = float(y1.max()), float(y1.min())
    lr = (y1 / y1.shift(1)).dropna().apply(__import__("math").log)
    st.update(hi52=hi, lo52=lo, off_hi52=round((last / hi - 1) * 100, 1),
              over_lo52=round((last / lo - 1) * 100, 1),
              vol1y=round(float(lr.std()) * (252 ** .5) * 100, 1))
    if len(c) >= 200:
        st["vs_ma200"] = round((last / float(c.iloc[-200:].mean()) - 1) * 100, 1)
    ye = c.groupby(c.index.year).last()
    yrs = {}
    for y in ye.index[1:]:
        if y == c.index[-1].year:
            continue
        yrs[str(y)] = round((float(ye[y]) / float(ye[y - 1]) - 1) * 100, 1) if (y - 1) in ye.index else None
    st["years"] = {k: v for k, v in list(yrs.items())[-6:] if v is not None}
    allyrs = {k: v for k, v in yrs.items() if v is not None}
    if allyrs:
        b, w = max(allyrs, key=allyrs.get), min(allyrs, key=allyrs.get)
        st.update(best_y=[b, allyrs[b]], worst_y=[w, allyrs[w]],
                  up_y=sum(v > 0 for v in allyrs.values()), n_y=len(allyrs))
    me = ten.groupby([ten.index.year, ten.index.month]).last()
    mr = (me / me.shift(1) - 1).dropna()
    if len(mr) >= 12:
        st.update(up_m=round(float((mr > 0).mean()) * 100), n_m=len(mr))
    raw = {}
    for label, days, yrs_ in (("1y", 252, 1), ("3y", 756, 3), ("5y", 1260, 5), ("10y", 2520, 10)):
        if len(c) > days:
            tot = last / float(c.iloc[-days - 1])
            raw[label] = round(((tot ** (1 / yrs_)) - 1) * 100, 1) if tot > 0 else None
    st["r"] = raw
    return st


def quarterly_revenue(tk):
    """Last four quarters of revenue, as the template's (label, text, bar) rows."""
    try:
        q = tk.quarterly_income_stmt
        if q is None or q.empty or "Total Revenue" not in q.index:
            return None
        pts = []
        for col in list(q.columns)[:4]:
            v = q.loc["Total Revenue", col]
            v = ok(v)
            if v is None or v <= 0:
                continue
            # calendar quarter of the period end, which is how the old labels read
            qn = (col.month - 1) // 3 + 1
            pts.append((f"Q{qn}'{str(col.year)[2:]}", v))
        if not pts:
            return None
        top = max(v for _, v in pts)
        return [[lab, money(v), int(round(v / top * 120))] for lab, v in pts]
    except Exception:  # noqa: BLE001
        return None


SECTOR_LABEL = {"technology": "Technology", "financial_services": "Financials",
                "healthcare": "Healthcare", "consumer_cyclical": "Consumer Disc.",
                "communication_services": "Communication", "industrials": "Industrials",
                "consumer_defensive": "Consumer Stap.", "energy": "Energy",
                "utilities": "Utilities", "realestate": "Real Estate",
                "basic_materials": "Materials"}


def fund_mix(tk):
    """Top-10 holdings and sector weights from the fund's latest filing.

    Bond and commodity funds have no equity holdings / sectors; those come back
    empty and the page keeps what it had."""
    out = {}
    try:
        fd = tk.funds_data
        th = fd.top_holdings
        if th is not None and len(th):
            top = [(str(sym), round(float(w) * 100, 1))
                   for sym, w in th["Holding Percent"].head(10).items() if w and w > 0]
            if len(top) >= 5:
                out["top"] = top
        sw = fd.sector_weightings or {}
        sec = sorted(((SECTOR_LABEL.get(k, k), round(float(v) * 100, 1))
                      for k, v in sw.items() if v and v > 0.005), key=lambda x: -x[1])[:8]
        if len(sec) >= 3:
            out["sec"] = sec
    except Exception:  # noqa: BLE001
        pass
    return out


def with_last_close(raw, info):
    """Yahoo leaves the newest daily bar of many funds blank until the next morning,
    though the quote already has that close. Take it from there."""
    import pandas as pd
    t, p = info.get("regularMarketTime"), ok(info.get("regularMarketPrice"))
    if t and p and len(raw):
        day = pd.Timestamp(t, unit="s", tz="UTC").tz_convert(raw.index.tz).normalize()
        if day >= raw.index[-1] and (day not in raw.index or pd.isna(raw.at[day, "Close"])):
            raw.loc[day, ["Close", "Adj Close"]] = p
    return raw.dropna(subset=["Close", "Adj Close"])


def fetch_yahoo(ticker, kind):
    import yfinance as yf
    symbol = YAHOO_ALIAS.get(ticker, ticker)
    last_err = None
    for attempt in range(3):
        try:
            tk = yf.Ticker(symbol)
            info = tk.info or {}
            if not (info.get("shortName") or info.get("longName")):
                raise ValueError("empty info")
            raw = with_last_close(tk.history(period="11y", auto_adjust=False), info)
            hist = raw.assign(Close=raw["Adj Close"])       # the figures below include dividends
            if kind == "etf":
                asset_page.HIST[kind, ticker] = raw[["Close", "Adj Close"]]
            rets, ytd = returns_from_history(hist)
            price = ok(info.get("currentPrice")) or ok(info.get("regularMarketPrice"))
            row = {"t": ticker, "price": price, "ret": rets,
                   "ytd": ytd if ytd is not None else ok(info.get("ytdReturn")),
                   "stats": history_stats(hist)}
            if kind == "etf":
                row.update({
                    "aum": ok(info.get("totalAssets")) or ok(info.get("netAssets")),
                    "pe": ok(info.get("trailingPE")),
                    "yld": ok(info.get("trailingAnnualDividendYield")),
                    "beta": ok(info.get("beta3Year")) or ok(info.get("beta")),
                })
                row.update(fund_mix(tk))
            else:
                row.update({
                    "ch": ok(info.get("regularMarketChangePercent")),
                    "mcap": ok(info.get("marketCap")),
                    "pe": ok(info.get("trailingPE")),
                    "ps": ok(info.get("priceToSalesTrailing12Months")),
                    "pb": ok(info.get("priceToBook")),
                    "rev": ok(info.get("totalRevenue")),
                    "rg": ok(info.get("revenueGrowth")),
                    "eps": ok(info.get("trailingEps")),
                    "dy": ok(info.get("trailingAnnualDividendYield")),
                    "beta": ok(info.get("beta")),
                    "emp": ok(info.get("fullTimeEmployees")),
                    "sec": info.get("sector"),
                    "ind": info.get("industry"),
                    "qr": quarterly_revenue(tk),
                })
            return row
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    print(f"    [FAIL] {ticker}: {str(last_err)[:90]}", flush=True)
    return {"t": ticker, "err": str(last_err)[:120]}


def fetch_all_yahoo(tickers, kind):
    # Yahoo starts returning 429 past roughly 20 requests a second; 4 workers
    # with the retry above usually stays clear. On 2026-12-10 it still
    # rate-limited 24 ETFs, so whatever failed gets one slow, serial pass.
    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(lambda t: fetch_yahoo(t, kind), tickers))
    bad = [i for i, r in enumerate(rows) if "err" in r]
    if bad:
        print(f"    retrying {len(bad)} {kind}s one at a time ...", flush=True)
        time.sleep(20)
        for i in bad:
            rows[i] = fetch_yahoo(tickers[i], kind)
            time.sleep(1.5)
    return rows


def carry_forward(rows, prev_rows, key, prev_asof):
    """A ticker that failed today keeps its last good row, flagged, so its page
    keeps its figures and written analysis and says they are not today's."""
    old = {r[key]: r for r in prev_rows or [] if "err" not in r}
    out = []
    for r in rows:
        if "err" in r and r[key] in old:
            o = dict(old[r[key]])
            o["carried"] = o.get("carried") or prev_asof
            out.append(o)
        else:
            out.append(r)
    return out


# ---------------------------------------------------------------- coingecko
def gecko(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_crypto(symbols):
    """One batched call per page beats 35 single lookups, and CoinGecko carries
    rank, dominance and all-time high, which Yahoo's crypto quotes do not."""
    want = {s.upper() for s in symbols}
    rows = []
    for page in (1, 2):
        rows += gecko("https://api.coingecko.com/api/v3/coins/markets"
                      f"?vs_currency=usd&order=market_cap_desc&per_page=250&page={page}"
                      "&price_change_percentage=24h,7d")
        time.sleep(2.5)                      # free tier is rate limited
    bysym = {}
    for r in rows:
        s = (r.get("symbol") or "").upper()
        if s in want and s not in bysym:     # sorted by cap, so keep the biggest
            bysym[s] = r

    for s in sorted(want - set(bysym)):
        cid = GECKO_IDS.get(s)
        if not cid:
            print(f"    [MISS] {s}: no CoinGecko match", flush=True)
            continue
        try:
            got = gecko("https://api.coingecko.com/api/v3/coins/markets"
                        f"?vs_currency=usd&ids={cid}&price_change_percentage=24h,7d")
            if got:
                bysym[s] = got[0]
            time.sleep(2.5)
        except Exception as e:  # noqa: BLE001
            print(f"    [FAIL] {s}: {str(e)[:80]}", flush=True)

    dom = {}
    try:
        dom = {k.upper(): v for k, v in
               gecko("https://api.coingecko.com/api/v3/global")["data"]["market_cap_percentage"].items()}
    except Exception as e:  # noqa: BLE001
        print(f"    [WARN] dominance unavailable: {str(e)[:70]}", flush=True)

    out = []
    for s in symbols:
        r = bysym.get(s.upper())
        if not r:
            continue
        out.append({
            "s": s, "price": r.get("current_price"), "mc": r.get("market_cap"),
            "vol": r.get("total_volume"), "rank": r.get("market_cap_rank"),
            "ch24": r.get("price_change_percentage_24h_in_currency"),
            "ch7": r.get("price_change_percentage_7d_in_currency"),
            "supply": r.get("circulating_supply"), "max": r.get("max_supply"),
            "ath": r.get("ath"), "athd": (r.get("ath_date") or "")[:10],
            "dom": dom.get(s.upper()),
        })
    return out


# ---------------------------------------------------------------- overlay
def overlay():
    """Write the fetched numbers over the literals in generate_site.py.

    Only fields that actually move are replaced, plus ETF top holdings and
    sector mix from the latest filing. Descriptions, issuer, inception, CEO and
    headquarters stay as written — they are profile copy, not quotes.
    """
    d = json.load(open(DATA, encoding="utf-8"))
    etf = {r["t"]: r for r in d["etfs"] if "err" not in r}
    stk = {r["t"]: r for r in d["stocks"] if "err" not in r}
    cry = {r["s"]: r for r in d["cryptos"]}

    # A page we could not refresh must not carry today's date — that would just
    # replace an undated stale number with a dated lie.
    stale = set()
    for r in d["etfs"]:
        if r.get("carried"):
            stale.add(f"etf/{r['t']}.html")
    for r in d["stocks"]:
        if r.get("carried"):
            stale.add(f"stock/{r['t']}.html")

    n = 0
    for e_ in g.ETFS:
        r = etf.get(e_["t"])
        if not r or not r.get("price"):
            stale.add(f"etf/{e_['t']}.html")
            continue
        e_["price"] = plain(r["price"])
        if r.get("ytd") is not None:
            e_["ytd"] = pct(r["ytd"])
        if r.get("aum"):
            e_["aum"] = money(r["aum"])
        if r.get("pe"):
            e_["pe"] = num(r["pe"], 1)
        if r.get("yld") is not None:
            e_["yld"] = pct(r["yld"] * 100, 2, sign=False)
        if r.get("beta"):
            e_["beta"] = num(r["beta"], 2)
        if r.get("ret"):
            # replace wholesale: a window we could not compute becomes N/A
            e_["ret"] = {k: v for k, v in r["ret"].items() if v}
        # holdings were hand-written once and never moved; take the filing's
        if r.get("top"):
            e_["top"] = [tuple(x) for x in r["top"]]
        if r.get("sec"):
            e_["sec"] = [tuple(x) for x in r["sec"]]
        n += 1

    m = 0
    for s_ in g.STOCKS:
        r = stk.get(s_["t"])
        if not r or not r.get("price"):
            stale.add(f"stock/{s_['t']}.html")
            continue
        s_["p"] = plain(r["price"])
        for key, src, fmt in (("ch", "ch", lambda v: pct(v, 2)),
                              ("mcap", "mcap", money),
                              ("pe", "pe", lambda v: num(v, 1)),
                              ("ps", "ps", lambda v: num(v, 1)),
                              ("pb", "pb", lambda v: num(v, 1)),
                              ("rev", "rev", money),
                              ("rg", "rg", lambda v: pct(v * 100)),
                              ("eps", "eps", lambda v: plain(v)),
                              ("dy", "dy", lambda v: pct(v * 100, 1, sign=False)),
                              ("beta", "beta", lambda v: num(v, 2)),
                              ("emp", "emp", count),
                              ("sec", "sec", lambda v: v),
                              ("ind", "ind", lambda v: v)):
            v = r.get(src)
            if v is not None and v != "":
                s_[key] = fmt(v)
        # the revenue bars are dated quarters: if this run could not read them,
        # blank them rather than show March's quarters under December's date
        if "qr" in r:
            s_["qr"] = [tuple(x) for x in r["qr"]] if r["qr"] else []
        m += 1

    k = 0
    for c_ in g.CRYPTOS:
        r = cry.get(c_["s"])
        if not r or not r.get("price"):
            stale.add(f"crypto/{c_['s']}.html")
            continue
        c_["p"] = plain(r["price"], 2 if r["price"] < 100 else 0)
        if r.get("mc"):
            c_["mc"] = money(r["mc"])
        if r.get("vol"):
            c_["vol"] = money(r["vol"])
        if r.get("ch24") is not None:
            c_["ch24"] = pct(r["ch24"])
        if r.get("ch7") is not None:
            c_["ch7"] = pct(r["ch7"])
        if r.get("supply"):
            c_["supply"] = count(r["supply"])
        c_["max"] = count(r["max"]) if r.get("max") else ("∞" if not c_.get("max") else c_["max"])
        if r.get("rank"):
            c_["rank"] = r["rank"]
        if r.get("dom") is not None:
            c_["dom"] = pct(r["dom"], 1, sign=False)
        if r.get("ath"):
            c_["ath"] = plain(r["ath"], 2 if r["ath"] < 100 else 0)
        if r.get("athd"):
            c_["athd"] = r["athd"]
        k += 1

    print(f"  overlaid: {n}/{len(g.ETFS)} ETFs, {m}/{len(g.STOCKS)} stocks, "
          f"{k}/{len(g.CRYPTOS)} cryptos")
    if stale:
        print(f"  not refreshed (page will say so): {sorted(stale)}")
    return d["asof"], stale


# ---------------------------------------------------------------- rebuild
def rebuild(asof, stale):
    g.OUT = ROOT                 # write in place; OUT points at the stale copy
    g.DATA_ASOF = None           # each page carries the date of its own last price
    # /etf/, /stock/ and the curated tickers' pages belong to gen_picks.py and
    # every other /stock/ page to gen_us_stocks.py, both of which run after
    # this; writing templates over them would undo it whenever those fail.
    d = json.load(open(DATA, encoding="utf-8"))
    print(f"  rebuilt {asset_page.build(d)} pages (etf / crypto, both languages)")


def main():
    if not OFFLINE:
        print(f"Fetching {len(g.ETFS)} ETFs ...", flush=True)
        etfs = fetch_all_yahoo([x["t"] for x in g.ETFS], "etf")
        print(f"Fetching {len(g.STOCKS)} stocks ...", flush=True)
        stocks = fetch_all_yahoo([x["t"] for x in g.STOCKS], "stock")
        print(f"Fetching {len(g.CRYPTOS)} cryptos ...", flush=True)
        cryptos = fetch_crypto([x["s"] for x in g.CRYPTOS])
        asset_page.coins([x["s"] for x in g.CRYPTOS])
        if CACHE:
            pickle.dump(asset_page.HIST, open(CACHE, "wb"))

        bad = sum(1 for r in etfs + stocks if "err" in r)
        got = len(etfs) + len(stocks) + len(cryptos) - bad
        if got < 0.7 * (len(g.ETFS) + len(g.STOCKS) + len(g.CRYPTOS)):
            print("ERROR: fetched too little to be worth publishing; keeping "
                  "the previous data", file=sys.stderr)
            return 1

        os.makedirs(os.path.dirname(DATA), exist_ok=True)
        if os.path.exists(DATA):
            prev = json.load(open(DATA, encoding="utf-8"))
            etfs = carry_forward(etfs, prev.get("etfs"), "t", prev.get("asof"))
            stocks = carry_forward(stocks, prev.get("stocks"), "t", prev.get("asof"))
        payload = {"asof": datetime.date.today().isoformat(),
                   "fetched_utc": datetime.datetime.now(datetime.timezone.utc)
                                          .strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "etfs": etfs, "stocks": stocks, "cryptos": cryptos}
        with open(DATA, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
        print(f"  wrote {DATA}  ({bad} failed)")

    elif CACHE:
        asset_page.HIST.update(pickle.load(open(CACHE, "rb")))

    asof, stale = overlay()
    rebuild(asof, stale)
    print(f"\nDone. Data as of {asof}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
