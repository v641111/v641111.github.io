"""Daily data for /gold/ and /btc/: Yahoo Finance closes, FRED real yields.

    load() -> dict(px=DataFrame of daily closes, tips=Series, info={ticker: {...}}, fetched=str)
    ASSETS_CACHE=path.pkl reuses / saves a download.
"""
import datetime
import io
import os
import pickle
import urllib.request
import warnings

import pandas as pd

warnings.filterwarnings("ignore")

# ticker, zh name, en name, market, currency
GOLD_ETFS = [
    ("GLD", "SPDR 黄金 ETF", "SPDR Gold Shares", "us", "USD"),
    ("IAU", "iShares 黄金信托", "iShares Gold Trust", "us", "USD"),
    ("GLDM", "SPDR 黄金迷你 ETF", "SPDR Gold MiniShares", "us", "USD"),
    ("SGOL", "abrdn 实物黄金 ETF", "abrdn Physical Gold Shares", "us", "USD"),
    ("AAAU", "高盛实物黄金 ETF", "Goldman Sachs Physical Gold", "us", "USD"),
    ("2840.HK", "SPDR 金 ETF（GLD 港股份额）", "SPDR Gold Shares (HK line)", "hk", "HKD"),
    ("3081.HK", "价值黄金 ETF", "Value Gold ETF", "hk", "HKD"),
    ("518880.SS", "华安黄金 ETF", "Huaan Gold ETF", "cn", "CNY"),
    ("159934.SZ", "易方达黄金 ETF", "E Fund Gold ETF", "cn", "CNY"),
    ("518800.SS", "国泰黄金 ETF", "Guotai Gold ETF", "cn", "CNY"),
    ("159937.SZ", "博时黄金 ETF", "Bosera Gold ETF", "cn", "CNY"),
    ("GDX", "金矿股 ETF", "Gold Miners ETF", "miner", "USD"),
    ("GDXJ", "小型金矿股 ETF", "Junior Gold Miners ETF", "miner", "USD"),
]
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
INFO = [t for t, _, _, m, _ in GOLD_ETFS + BTC_ETFS if m in ("us", "miner", "fut")] + ["3042.HK", "3439.HK", "3008.HK"]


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
    d = dict(px=px, turn=turn, tips=tp, y2=y2, ohlc=ohlc, info=info, fetched=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"))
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
