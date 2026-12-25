"""Data for the curated ETF and stock pages (/etf/<T>.html, /stock/<T>.html).

    load() -> dict(px, pr, div, info, hold, fin, fetched)
      px   total-return closes (dividends reinvested), one column per ticker
      pr   price-only closes
      div  {ticker: Series of cash distributions per share}
      info {ticker: yfinance .info subset}
      hold {etf: dict(top=[(sym, name, pct)], sec=[(sector, pct)])}
      fin  {stock: dict(years=[...], rev=[...], ni=[...], fcf=[...])}
    PICKS_CACHE=path.pkl reuses / saves a download.

Logos and headquarters photos are fetched once into assets/picks/ and then
committed, so the daily build never depends on those hosts.
"""
import datetime
import json
import os
import pickle
import urllib.parse
import urllib.request
import warnings

import pandas as pd

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET_DIR = os.path.join(ROOT, "assets", "picks")

ETF_T = ["VOO", "VT", "QQQ", "SCHD", "SPYI", "QQQI", "JEPI", "JEPQ", "SOXX", "SMH", "SGOV"]
STOCK_T = ["AAPL", "GOOGL", "META", "TSLA", "JPM", "BRK.B", "JNJ", "MAR", "MU", "SNDK", "BE"]  # last three: seasonal picks
BENCH = ["SPY"]
# ETFs that also get the technical section (the S&P 500 card on the homepage
# links to VOO's arrows)
TA_ETF = ["VOO"]
YAHOO = {"BRK.B": "BRK-B"}

# Wikimedia Commons file for each company's headquarters / campus.
PHOTOS = {
    "AAPL": "Aerial_view_of_Apple_Park_dllu.jpg",
    "GOOGL": "Google_Campus,_Mountain_View,_CA.jpg",
    "META": "Meta_HQ_2023.png",
    "TSLA": "Gigafactory_Texas_Building_1_June_2022.jpg",
    "JPM": "270parkave_from_empirestate_03_14_2025_(cropped).jpg",
    "BRK.B": "OmahaKiewitPlaza.jpg",
    "JNJ": "Johnson_&_Johnson_(J&J)_(55143119004).jpg",
    "MAR": "Marriott_International_Headquarters_01.jpg",
    "MU": "Micron_Fab_in_Taichung,_Taiwan.jpeg",
    "SNDK": "SanDisk_headquarters_in_Milpitas.gk.jpg",
    "BE": "Bloom_Energy_Servers_at_eBay_HQ.jpg",
}
UA = {"User-Agent": "ZXCapitalSiteBuilder/1.0 (static site build script)"}

INFO_KEYS = ["longName", "netExpenseRatio", "totalAssets", "fundInceptionDate", "fundFamily", "category",
             "marketCap", "trailingPE", "forwardPE", "dividendYield", "trailingAnnualDividendRate", "payoutRatio",
             "totalRevenue", "revenueGrowth", "profitMargins", "operatingMargins", "returnOnEquity",
             "fiftyTwoWeekHigh", "fiftyTwoWeekLow", "beta", "fullTimeEmployees", "priceToBook", "bookValue",
             "regularMarketPrice", "previousClose", "sector", "industry", "website", "city", "state"]


def ysym(t):
    return YAHOO.get(t, t)


def _get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def fetch_assets():
    """Download any logo / photo not yet on disk. Returns photo credits."""
    os.makedirs(os.path.join(ASSET_DIR, "logo"), exist_ok=True)
    os.makedirs(os.path.join(ASSET_DIR, "photo"), exist_ok=True)
    cred_path = os.path.join(ASSET_DIR, "credits.json")
    cred = json.load(open(cred_path, encoding="utf-8")) if os.path.exists(cred_path) else {}
    for t in ETF_T + STOCK_T:
        f = os.path.join(ASSET_DIR, "logo", t.replace(".", "-") + ".png")
        if not os.path.exists(f):
            try:
                b = _get(f"https://financialmodelingprep.com/image-stock/{ysym(t)}.png")
                if b[:4] == b"\x89PNG":
                    open(f, "wb").write(b)
            except Exception as e:  # a missing logo falls back to a letter badge
                print("  logo", t, e)
    for t, fn in PHOTOS.items():
        f = os.path.join(ASSET_DIR, "photo", t.replace(".", "-") + ".jpg")
        if os.path.exists(f) and t in cred:
            continue
        try:
            q = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo"
                 "&iiprop=url|extmetadata&iiurlwidth=1400&titles=" + urllib.parse.quote("File:" + fn))
            pg = next(iter(json.loads(_get(q))["query"]["pages"].values()))
            ii = pg["imageinfo"][0]
            md = ii.get("extmetadata", {})
            import re
            strip = lambda s: re.sub(r"<[^>]+>", "", s or "").strip()
            b = _get(ii["thumburl"])
            if fn.lower().endswith(".png"):  # re-encode as jpeg to keep the page light
                from PIL import Image
                import io
                im = Image.open(io.BytesIO(b)).convert("RGB")
                buf = io.BytesIO()
                im.save(buf, "JPEG", quality=82)
                b = buf.getvalue()
            open(f, "wb").write(b)
            cred[t] = dict(file=fn, page=ii["descriptionurl"], artist=strip(md.get("Artist", {}).get("value"))[:80],
                           license=strip(md.get("LicenseShortName", {}).get("value")))
        except Exception as e:
            print("  photo", t, e)
    json.dump(cred, open(cred_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return cred


def _holdings(tk):
    try:
        fd = tk.funds_data
        th = fd.top_holdings
        top = [(str(i), str(r.get("Name", i)), float(r.get("Holding Percent", 0)) * 100) for i, r in th.iterrows()]
        sw = fd.sector_weightings or {}
        sec = sorted(((k, float(v) * 100) for k, v in sw.items() if v), key=lambda x: -x[1])
        return dict(top=top, sec=sec)
    except Exception as e:
        print("  holdings", tk.ticker, e)
        return dict(top=[], sec=[])


def _fin(tk):
    try:
        inc = tk.income_stmt
        cf = tk.cashflow
        cols = sorted(inc.columns)[-4:]

        def row(df, names, c):
            for n in names:
                if n in df.index and c in df.columns:
                    v = df.loc[n, c]
                    if v == v:
                        return float(v)
            return None
        return dict(years=[c.year for c in cols],
                    rev=[row(inc, ["Total Revenue", "Operating Revenue"], c) for c in cols],
                    ni=[row(inc, ["Net Income", "Net Income Common Stockholders"], c) for c in cols],
                    fcf=[row(cf, ["Free Cash Flow"], c) for c in cols])
    except Exception as e:
        print("  financials", tk.ticker, e)
        return None


SEC_UA = {"User-Agent": "zxcapital-picks/1.0 (admin@example.com)"}
_CIK = {}


def _sec_earnings(t):
    """Earnings-release dates from SEC EDGAR: 8-K filings carrying item 2.02 (Results of Operations)."""
    import json
    import urllib.request
    try:
        if not _CIK:
            req = urllib.request.Request("https://www.sec.gov/files/company_tickers.json", headers=SEC_UA)
            for v in json.load(urllib.request.urlopen(req, timeout=30)).values():
                _CIK[v["ticker"].upper()] = int(v["cik_str"])
        cik = _CIK.get(t.replace(".", "-").upper()) or _CIK.get(t.replace(".", "").upper())
        if not cik:
            return []
        req = urllib.request.Request(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", headers=SEC_UA)
        r = json.load(urllib.request.urlopen(req, timeout=30))["filings"]["recent"]
        return sorted({r["filingDate"][i] for i in range(len(r["form"])) if r["form"][i] == "8-K" and "2.02" in (r["items"][i] or "")})
    except Exception as e:
        print("  sec", t, e)
        return []


def _street(tk):
    """Analyst actions (latest per firm), price targets, and insider trades."""
    out = dict(ratings=[], target={}, insider=[], earn=[])
    try:
        ed = tk.get_earnings_dates(limit=48)
        if ed is not None and len(ed):
            for dt, r in ed.iterrows():
                act = r.get("Reported EPS")
                if act != act or act is None:
                    continue   # upcoming report
                num = lambda x: None if x is None or x != x else round(float(x), 2)
                out["earn"].append(dict(date=pd.Timestamp(dt).tz_localize(None).strftime("%Y-%m-%d"), est=num(r.get("EPS Estimate")),
                                        act=num(act), sur=num(r.get("Surprise(%)"))))
    except Exception as e:
        print("  earnings", tk.ticker, e)
    try:   # the last four quarters, which get_earnings_dates sometimes lacks
        eh = tk.earnings_history
        if eh is not None and len(eh):
            for q, r in eh.iterrows():
                out.setdefault("eh", []).append(dict(q=pd.Timestamp(q).strftime("%Y-%m-%d"), act=round(float(r["epsActual"]), 2),
                                                     est=round(float(r["epsEstimate"]), 2), sur=round(float(r["surprisePercent"]) * 100, 2)))
    except Exception as e:
        print("  earnings_history", tk.ticker, e)
    sec = _sec_earnings(tk.ticker.replace("-", "."))
    if sec:   # SEC dates are authoritative; attach EPS from Yahoo where a report falls within 5 days
        yd = {x["date"]: x for x in out["earn"]}
        merged = []
        for dt in sec:
            m = next((v for k, v in yd.items() if abs((pd.Timestamp(k) - pd.Timestamp(dt)).days) <= 5), None)
            if m is None:
                m = next((dict(act=x["act"], est=x["est"], sur=x["sur"]) for x in out.get("eh", [])
                          if 0 < (pd.Timestamp(dt) - pd.Timestamp(x["q"])).days <= 75), {})
            merged.append(dict(date=dt, act=m.get("act"), est=m.get("est"), sur=m.get("sur")))
        # SEC's "recent" list can be short for heavy filers (JPM); fill older reports from Yahoo
        merged += [x for x in out["earn"] if all(abs((pd.Timestamp(x["date"]) - pd.Timestamp(y)).days) > 5 for y in sec)]
        out["earn"] = sorted(merged, key=lambda x: x["date"])
    try:
        ud = tk.upgrades_downgrades
        if ud is not None and len(ud):
            ud = ud.reset_index()
            dcol = [c for c in ud.columns if "date" in c.lower()][0]
            ud[dcol] = pd.to_datetime(ud[dcol]).dt.tz_localize(None)
            ud = ud[ud[dcol] >= ud[dcol].max() - pd.Timedelta(days=90)].sort_values(dcol, ascending=False).drop_duplicates("Firm")
            for _, r in ud.iterrows():
                out["ratings"].append(dict(date=r[dcol].strftime("%Y-%m-%d"), firm=str(r.get("Firm", "")), to=str(r.get("ToGrade", "")),
                                           frm=str(r.get("FromGrade", "") or ""), action=str(r.get("Action", "")),
                                           pt=float(r["currentPriceTarget"]) if "currentPriceTarget" in r and r["currentPriceTarget"] == r["currentPriceTarget"] and r["currentPriceTarget"] else None))
    except Exception as e:
        print("  ratings", tk.ticker, e)
    try:
        pt = tk.analyst_price_targets or {}
        out["target"] = {k: float(v) for k, v in pt.items() if isinstance(v, (int, float)) and v == v}
    except Exception as e:
        print("  targets", tk.ticker, e)
    try:
        it = tk.insider_transactions
        if it is not None and len(it):
            dcol = [c for c in it.columns if "date" in c.lower()][0]
            it[dcol] = pd.to_datetime(it[dcol])
            it = it[it[dcol] >= it[dcol].max() - pd.Timedelta(days=183)].sort_values(dcol, ascending=False)
            for _, r in it.head(40).iterrows():
                out["insider"].append(dict(date=r[dcol].strftime("%Y-%m-%d"), who=str(r.get("Insider", "")), pos=str(r.get("Position", "")),
                                           text=str(r.get("Text", "") or r.get("Transaction", "") or ""), shares=float(r.get("Shares") or 0),
                                           value=float(r.get("Value") or 0) if r.get("Value") == r.get("Value") else 0.0))
    except Exception as e:
        print("  insider", tk.ticker, e)
    return out


def load():
    cache = os.environ.get("PICKS_CACHE")
    if cache and os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    import yfinance as yf
    tick = ETF_T + STOCK_T + BENCH
    syms = [ysym(t) for t in tick]
    raw = yf.download(syms, period="max", auto_adjust=False, actions=True, progress=False, threads=True)
    back = {ysym(t): t for t in tick}
    adj = raw["Adj Close"].rename(columns=back)
    cl = raw["Close"].rename(columns=back)
    dv = raw["Dividends"].rename(columns=back)
    px = adj[tick].dropna(how="all")
    pr = cl[tick].dropna(how="all")
    div = {t: dv[t][dv[t] > 0].dropna() for t in tick}
    # daily bars for the technical section (split-adjusted, dividends not)
    ohlc = {}
    for t in STOCK_T + TA_ETF:
        df = pd.DataFrame({k: raw[k][ysym(t)] for k in ("Open", "High", "Low", "Close", "Volume")}).dropna()
        ohlc[t] = df[df.index >= "2004-01-01"]  # long history: the signal record goes back to 2005
    info, hold, fin, street = {}, {}, {}, {}
    for t in ETF_T + STOCK_T:
        tk = yf.Ticker(ysym(t))
        try:
            i = tk.info
        except Exception:
            i = {}
        info[t] = {k: i.get(k) for k in INFO_KEYS}
        if t in ETF_T:
            hold[t] = _holdings(tk)
        else:
            fin[t] = _fin(tk)
            street[t] = _street(tk)
    try:
        vix = yf.download("^VIX", period="max", auto_adjust=False, progress=False)["Close"]
        vix = vix.iloc[:, 0] if hasattr(vix, "columns") else vix
    except Exception as e:
        print("  vix", e)
        vix = None
    mkt = dict(spy=pr["SPY"].dropna(), vix=vix)
    d = dict(px=px, pr=pr, div=div, info=info, hold=hold, fin=fin, ohlc=ohlc, street=street, mkt=mkt,
             fetched=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    if cache:
        pickle.dump(d, open(cache, "wb"))
    return d


if __name__ == "__main__":
    print(fetch_assets())
    d = load()
    print(d["px"].tail(2).T)
    for t in ETF_T:
        print(t, d["hold"][t]["top"][:3], d["hold"][t]["sec"][:2], len(d["div"][t]))
    for t in STOCK_T:
        print(t, d["fin"][t])
