"""Daily data for /gold/ and /btc/: Yahoo Finance closes, FRED real yields.

    load() -> dict(px=DataFrame of daily closes, tips=Series, info={ticker: {...}}, fetched=str)
    ASSETS_CACHE=path.pkl reuses / saves a download.
"""
import concurrent.futures
import datetime
import io
import json
import os
import pickle
import re
import time
import urllib.request
import warnings

import pandas as pd

warnings.filterwarnings("ignore")

# ticker, zh name, en name, market, currency
GOLD_ETFS = [
    ("GLD", "SPDR 黄金 ETF", "SPDR Gold Shares", "us", "USD"),
    ("IAU", "iShares 黄金信托", "iShares Gold Trust", "us", "USD"),
    ("GLDM", "SPDR 黄金迷你 ETF", "SPDR Gold MiniShares", "us", "USD"),
    ("IAUM", "iShares 黄金信托迷你", "iShares Gold Trust Micro", "us", "USD"),
    ("SGOL", "abrdn 实物黄金 ETF", "abrdn Physical Gold Shares", "us", "USD"),
    ("AAAU", "高盛实物黄金 ETF", "Goldman Sachs Physical Gold", "us", "USD"),
    ("OUNZ", "VanEck Merk 黄金信托", "VanEck Merk Gold Trust", "us", "USD"),
    ("BAR", "GraniteShares 黄金信托", "GraniteShares Gold Trust", "us", "USD"),
    ("2840.HK", "SPDR 金 ETF（GLD 港股份额）", "SPDR Gold Shares (HK line)", "hk", "HKD"),
    ("3081.HK", "价值黄金 ETF", "Value Gold ETF", "hk", "HKD"),
    ("GDX", "金矿股 ETF", "Gold Miners ETF", "miner", "USD"),
    ("GDXJ", "小型金矿股 ETF", "Junior Gold Miners ETF", "miner", "USD"),
]
# mainland gold funds: code with exchange, manager zh, manager en. Prices, size, turnover and fees come from cn_funds().
CN_GOLD = [("sh518880", "华安", "Huaan"), ("sz159937", "博时", "Bosera"), ("sh518800", "国泰", "Guotai"), ("sz159934", "易方达", "E Fund"), ("sh518850", "华夏", "ChinaAMC"),
           ("sh518660", "工银瑞信", "ICBC Credit Suisse"), ("sh518680", "富国", "Fullgoal"), ("sh518600", "广发", "GF"), ("sh518860", "建信", "CCB Principal"), ("sz159830", "天弘", "Tianhong"),
           ("sh518890", "中银", "BOC"), ("sz159831", "嘉实", "Harvest"), ("sz159834", "南方", "Southern"), ("sz159812", "前海开源", "First Seafront")]
BTC_ETFS = [
    ("IBIT", "贝莱德 iShares 比特币信托", "iShares Bitcoin Trust", "us", "USD"),
    ("FBTC", "富达比特币 ETF", "Fidelity Wise Origin Bitcoin", "us", "USD"),
    ("GBTC", "灰度比特币信托", "Grayscale Bitcoin Trust", "us", "USD"),
    ("BTC", "灰度比特币迷你信托", "Grayscale Bitcoin Mini Trust", "us", "USD"),
    ("ARKB", "ARK 21Shares 比特币 ETF", "ARK 21Shares Bitcoin ETF", "us", "USD"),
    ("BITB", "Bitwise 比特币 ETF", "Bitwise Bitcoin ETF", "us", "USD"),
    ("HODL", "VanEck 比特币 ETF", "VanEck Bitcoin ETF", "us", "USD"),
    ("MSBT", "摩根士丹利比特币信托", "Morgan Stanley Bitcoin Trust", "us", "USD"),
    ("BRRR", "CoinShares 比特币 ETF", "CoinShares Bitcoin ETF", "us", "USD"),
    ("EZBC", "富兰克林比特币 ETF", "Franklin Bitcoin ETF", "us", "USD"),
    ("BTCO", "景顺 Galaxy 比特币 ETF", "Invesco Galaxy Bitcoin ETF", "us", "USD"),
    ("BTCW", "WisdomTree 比特币基金", "WisdomTree Bitcoin Fund", "us", "USD"),
    ("3042.HK", "华夏比特币 ETF", "ChinaAMC Bitcoin ETF", "hk", "HKD"),
    ("3439.HK", "嘉实比特币现货 ETF", "Harvest Bitcoin Spot ETF", "hk", "HKD"),
    ("3008.HK", "博时 HashKey 比特币 ETF", "Bosera HashKey Bitcoin ETF", "hk", "HKD"),
    ("BITO", "ProShares 比特币期货 ETF", "ProShares Bitcoin Strategy (futures)", "fut", "USD"),
    ("MSTR", "Strategy（原 MicroStrategy）", "Strategy (MicroStrategy)", "stock", "USD"),
    ("COIN", "Coinbase", "Coinbase", "stock", "USD"),
    ("MARA", "MARA 矿企", "MARA Holdings", "stock", "USD"),
]
CORE = ["GC=F", "SI=F", "DX-Y.NYB", "CNY=X", "HKD=X", "^SP500TR", "BTC-USD"]
TICKERS = CORE + [t for t, *_ in GOLD_ETFS + BTC_ETFS]
INFO = [t for t, _, _, m, _ in GOLD_ETFS + BTC_ETFS if m in ("us", "miner", "fut")] + ["3042.HK", "3439.HK", "3008.HK", "2840.HK", "3081.HK"]


def _get(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def tips(sid="DFII10"):
    """FRED daily series: DFII10 = 10-year TIPS yield (real rate), DGS2 = 2-year Treasury yield."""
    df = pd.read_csv(io.StringIO(_get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}").decode()))
    df.columns = ["date", "v"]
    df["v"] = pd.to_numeric(df["v"], errors="coerce")
    df = df.dropna()
    return pd.Series(df["v"].values, index=pd.to_datetime(df["date"]))


def _ret(k, days=None, year=None):
    """% change of a list of (date, close) against `days` ago or the last close of `year`; None if it began later."""
    cut = f"{year}-12-31" if year else (datetime.date.fromisoformat(k[-1][0]) - datetime.timedelta(days=days)).isoformat()
    old = [c for t, c in k if t <= cut]
    return round((k[-1][1] / old[-1] - 1) * 100, 2) if old else None


def cn_funds():
    """Mainland gold funds: [{t, zh, en, px, asof, cap (yuan), amt (yuan), ytd, y1, fee}].
    Prices from Tencent: Yahoo's history of 518800 is 6% too low before April 2026. Fees (management plus custody) from
    the fund pages of Eastmoney. gold/funds.json keeps the last good answer for whatever fails."""
    file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gold", "funds.json")
    try:
        with open(file, encoding="utf-8") as fh:
            old = {r["t"]: r for r in json.load(fh)}
    except (OSError, ValueError):
        old = {}
    ua = {"User-Agent": "Mozilla/5.0"}

    def get(u, enc="utf-8"):
        with urllib.request.urlopen(urllib.request.Request(u, headers=ua), timeout=12) as r:
            return r.read().decode(enc, "ignore")

    try:
        q = {f[2]: f for f in (ln.split("~") for ln in get("https://qt.gtimg.cn/q=" + ",".join(c for c, *_ in CN_GOLD), "gbk").splitlines()) if len(f) > 45}
    except Exception as e:  # noqa: BLE001
        print("mainland fund quotes failed:", e)
        q = {}

    def one(x):
        code, zh, en = x
        t = code[2:]
        r = dict(old.get(t) or {}, t=t, zh=zh, en=en)
        try:
            j = json.loads(get(f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,,,420,qfq"))["data"][code]
            k = [(b[0], float(b[2])) for b in (j.get("qfqday") or j["day"])]
            f = q[t]
            r.update(px=float(f[3]), asof=k[-1][0], cap=float(f[45]) * 1e8, amt=float(f[37]) * 1e4, ytd=_ret(k, year=int(k[-1][0][:4]) - 1), y1=_ret(k, days=365))
        except Exception as e:  # noqa: BLE001
            print("mainland fund", t, "kept from last time:", repr(e)[:80])
        return r

    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(one, CN_GOLD))
    # fees hardly ever change and the site turns away quick callers: one at a time, once a week
    today = datetime.date.today()
    for r in rows:
        if r.get("fee") is not None and (today - datetime.date.fromisoformat(r.get("fee_on") or "2000-01-01")).days < 7:
            continue
        try:
            h = re.sub(r"<[^>]+>", " ", get(f"https://fundf10.eastmoney.com/jbgk_{r['t']}.html"))
            r.update(fee=round(sum(float(re.search(n + r"\s*([\d.]+)%", h)[1]) for n in ("管理费率", "托管费率")), 2), fee_on=today.isoformat())
        except Exception as e:  # noqa: BLE001
            print("fee of", r["t"], "kept from last time:", repr(e)[:80])
        time.sleep(1)
    rows = [r for r in rows if r.get("cap") and r.get("fee") is not None]
    if rows:
        with open(file, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    return rows


def whole_days(d):
    """Bitcoin's daily bars without the UTC day still in progress. A recent day Yahoo's daily series lacks is put
    together from its hourly bars (its volume, counted differently there, becomes the median of the 20 days before),
    also in the closing prices the other pages use."""
    df = d.get("ohlc", {}).get("BTC-USD")
    if df is None:
        return None
    df = df[df.index < pd.Timestamp(d["fetched"][:10])].copy()
    miss = pd.date_range(df.index[0], pd.Timestamp(d["fetched"][:10]) - pd.Timedelta(days=1)).difference(df.index)
    miss = miss[miss > pd.Timestamp(d["fetched"][:10]) - pd.Timedelta(days=700)]
    if not len(miss):
        return df
    try:
        import yfinance as yf
        h = yf.download("BTC-USD", start=miss[0], end=miss[-1] + pd.Timedelta(days=1), interval="1h", auto_adjust=False, progress=False)
        h.columns = [c[0] if isinstance(c, tuple) else c for c in h.columns]
        h.index = h.index.tz_convert("UTC").tz_localize(None)
        for day in miss:
            x = h[h.index.normalize() == day]
            if len(x) < 23:
                continue
            df.loc[day, ["Open", "High", "Low", "Close", "Volume"]] = [x["Open"].iloc[0], x["High"].max(), x["Low"].min(), x["Close"].iloc[-1], df["Volume"][df.index < day].iloc[-20:].median()]
            d["px"].loc[day, "BTC-USD"] = x["Close"].iloc[-1]
            print("BTC day filled from hourly bars:", day.date())
    except Exception as e:  # noqa: BLE001
        print("hourly BTC bars failed:", e)
    d["px"] = d["px"].sort_index()
    return df.sort_index()


def load():
    cache = os.environ.get("ASSETS_CACHE")
    if cache and os.path.exists(cache):
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    import yfinance as yf
    raw = yf.download(TICKERS, period="max", interval="1d", auto_adjust=True, progress=False, threads=True)
    px = raw["Close"]
    px.index = pd.to_datetime(px.index).tz_localize(None)
    # dollars traded a day in the US spot bitcoin funds
    us = [t for t, _z, _e, m, _c in BTC_ETFS if m == "us"]
    turn = (raw["Volume"][us] * raw["Close"][us]).sum(axis=1)
    turn.index = px.index
    info = {}
    for t in INFO:
        try:
            i = yf.Ticker(t).info
            info[t] = dict(fee=i.get("netExpenseRatio"), aum=i.get("totalAssets"), name=i.get("longName"))
        except Exception:  # noqa: BLE001
            info[t] = {}
    # The HK listing of GLD reports the US fund's size; keep only the fee.
    if "2840.HK" in info:
        info["2840.HK"]["aum"] = None
    try:
        tp = tips()
    except Exception as e:  # noqa: BLE001
        print("FRED DFII10 failed:", e)
        tp = pd.Series(dtype=float)
    # daily bars for the technical section (unadjusted OHLC; neither pays dividends)
    ohlc = {}
    try:
        raw = yf.download(["GC=F", "BTC-USD"], period="max", interval="1d", auto_adjust=False, progress=False, threads=True)
        for t in ("GC=F", "BTC-USD"):
            df = pd.DataFrame({k: raw[k][t] for k in ("Open", "High", "Low", "Close", "Volume")}).dropna(subset=["Close"])
            df.index = pd.to_datetime(df.index).tz_localize(None)
            ohlc[t] = df[df.index >= "2003-01-01"]
    except Exception as e:  # noqa: BLE001
        print("OHLC download failed:", e)
    try:
        y2 = tips("DGS2")
    except Exception as e:  # noqa: BLE001
        print("FRED DGS2 failed:", e)
        y2 = pd.Series(dtype=float)
    d = dict(px=px, turn=turn, tips=tp, y2=y2, ohlc=ohlc, info=info, cn=cn_funds(), fetched=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"))
    if cache:
        with open(cache, "wb") as fh:
            pickle.dump(d, fh)
    return d


if __name__ == "__main__":
    d = load()
    px = d["px"]
    for t in TICKERS:
        s = px[t].dropna()
        print(t, s.index[0].date(), s.index[-1].date(), round(float(s.iloc[-1]), 2))
    print("tips", d["tips"].index[-1].date(), d["tips"].iloc[-1])
    for t, v in d["info"].items():
        print(t, v)
