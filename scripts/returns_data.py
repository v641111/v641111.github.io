# -*- coding: utf-8 -*-
"""data/returns.json: how some forty assets have done this year and over 1, 3, 5 and 10 years.

    python scripts/returns_data.py

Closes come from Yahoo, mainland indexes and the Hang Seng Tech from Tencent. Every series
stops on the S&P 500's last session, so all rows cover the same days. Shares and stock
indexes, REITs included, count price moves only; bonds and cash count their interest, without
which they would look like nothing happened. An asset whose download fails keeps its old row.
"""
import datetime as dt
import json
import os
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "returns.json")
UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}

# key, source symbol, kind, currency, Chinese name, English name, page on this site ("zh:" when only Chinese)
ASSETS = [
    ("spx", "^GSPC", "ix", "USD", "标普500", "S&P 500", "/etf/VOO.html"),
    ("qqq", "QQQ", "ix", "USD", "纳指100 QQQ", "Nasdaq-100 QQQ", "/etf/QQQ.html"),
    ("dji", "^DJI", "ix", "USD", "道琼斯", "Dow Jones", ""),
    ("rut", "^RUT", "ix", "USD", "美国小盘股", "US small caps", ""),
    ("sh", "tx:sh000001", "ix", "CNY", "上证指数", "Shanghai Comp.", ""),
    ("sz", "tx:sz399001", "ix", "CNY", "深证成指", "Shenzhen Comp.", ""),
    ("hs300", "tx:sh000300", "ix", "CNY", "沪深300", "CSI 300", ""),
    ("zz500", "tx:sh000905", "ix", "CNY", "中证500", "CSI 500", ""),
    ("cyb", "tx:sz399006", "ix", "CNY", "创业板指", "ChiNext", ""),
    ("kc50", "tx:sh000688", "ix", "CNY", "科创50", "STAR 50", ""),
    ("hsi", "^HSI", "ix", "HKD", "恒生指数", "Hang Seng", ""),
    ("hstech", "tx:hkHSTECH", "ix", "HKD", "恒生科技", "Hang Seng Tech", ""),
    ("kweb", "KWEB", "ix", "USD", "中概互联网", "China internet", ""),
    ("n225", "^N225", "ix", "JPY", "日经225", "Nikkei 225", ""),
    ("kospi", "^KS11", "ix", "KRW", "韩国综指", "Korea KOSPI", ""),
    ("twii", "^TWII", "ix", "TWD", "台湾加权", "Taiwan TAIEX", ""),
    ("sensex", "^BSESN", "ix", "INR", "印度股市", "India Sensex", ""),
    ("dax", "^GDAXI", "ix", "EUR", "德国DAX", "Germany DAX", ""),
    ("ftse", "^FTSE", "ix", "GBP", "英国富时", "UK FTSE 100", ""),
    ("bvsp", "^BVSP", "ix", "BRL", "巴西股市", "Brazil Bovespa", ""),
    ("gold", "GC=F", "cm", "USD", "黄金", "Gold", "/gold/"),
    ("silver", "SI=F", "cm", "USD", "白银", "Silver", ""),
    ("copper", "HG=F", "cm", "USD", "铜", "Copper", ""),
    ("oil", "BZ=F", "cm", "USD", "布伦特原油", "Brent crude", ""),
    ("gas", "NG=F", "cm", "USD", "天然气", "Natural gas", ""),
    ("coffee", "KC=F", "cm", "USD", "咖啡豆", "Coffee", ""),
    ("btc", "BTC-USD", "cr", "USD", "比特币", "Bitcoin", "/btc/"),
    ("eth", "ETH-USD", "cr", "USD", "以太坊", "Ether", "/crypto/ETH.html"),
    ("mt", "tx:sh600519", "co", "CNY", "贵州茅台", "Kweichow Moutai", "zh:/a-share/stock/600519.html"),
    ("lv", "MC.PA", "co", "EUR", "LV 集团", "LVMH", ""),
    ("rms", "RMS.PA", "co", "EUR", "爱马仕", "Hermès", ""),
    ("race", "RACE", "co", "USD", "法拉利", "Ferrari", ""),
    ("nvda", "NVDA", "co", "USD", "英伟达", "Nvidia", "/stock/NVDA.html"),
    ("tsla", "TSLA", "co", "USD", "特斯拉", "Tesla", "/stock/TSLA.html"),
    ("aapl", "AAPL", "co", "USD", "苹果", "Apple", "/stock/AAPL.html"),
    ("tcehy", "0700.HK", "co", "HKD", "腾讯", "Tencent", ""),
    ("brk", "BRK-B", "co", "USD", "伯克希尔", "Berkshire", "/stock/BRK.B.html"),
    ("ko", "KO", "co", "USD", "可口可乐", "Coca-Cola", "/stock/KO.html"),
    ("ntdoy", "7974.T", "co", "JPY", "任天堂", "Nintendo", ""),
    ("nke", "NKE", "co", "USD", "耐克", "Nike", "/stock/NKE.html"),
    ("tlt", "TLT", "bd", "USD", "美国长期国债", "Long Treasuries", ""),
    ("cash", "BIL", "bd", "USD", "美元现金", "US cash", ""),
    ("cgb", "511010.SS", "bd", "CNY", "中国国债", "China bonds", ""),
    ("reit", "VNQ", "bd", "USD", "美国地产股", "US REITs", ""),
]
PAYS = {"tlt", "cash", "cgb"}      # adjusted closes: coupons reinvested. REITs trade as shares, so price only like the rest
SPAN = {"y1": 1, "y3": 3, "y5": 5, "y10": 10}
FX = ["CNY", "HKD", "JPY", "KRW", "TWD", "INR", "EUR", "GBP", "BRL"]


def tencent(code):
    """Daily closes, two years a request."""
    out, year = {}, dt.date.today().year
    for y in range(year - 11, year + 1, 2):
        u = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={code},day,{y}-01-01,{y + 1}-12-31,640,"
        d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read())["data"]
        for r in (d.get(code, {}).get("day") or [] if isinstance(d, dict) else []):
            out[r[0]] = float(r[2])
    s = pd.Series(out)
    s.index = pd.to_datetime(s.index)
    return s.sort_index()


def fetch():
    import yfinance as yf
    ys = [s for _, s, *_ in ASSETS if not s.startswith("tx:")]
    start = (dt.date.today() - dt.timedelta(days=int(366 * 11.2))).isoformat()
    d = yf.download(ys + [c + "=X" for c in FX], start=start, auto_adjust=False, progress=False, threads=6)
    got = {}
    with ThreadPoolExecutor(2) as ex:
        jobs = {k: ex.submit(tencent, s[3:]) for k, s, *_ in ASSETS if s.startswith("tx:")}
        for k, f in jobs.items():
            try:
                got[k] = f.result()
            except Exception as e:  # noqa: BLE001
                print(f"  {k}: {str(e)[:80]}")
    for k, s, *_ in ASSETS:
        if k not in got and s in d["Close"]:
            got[k] = d["Adj Close" if k in PAYS else "Close"][s].dropna()
    fx = d["Close"][[c + "=X" for c in FX]].ffill()
    fx.columns = FX
    fx["USD"] = 1.0
    return got, fx


def before(s, day):
    s = s[:day]
    return s.iloc[-1] if len(s) else None


def stats(s, end):
    """{period: [change %, worst fall on the way %]} and {year: change %}"""
    r, y = {}, {}
    starts = {"ytd": pd.Timestamp(end.year - 1, 12, 31), **{k: end - pd.DateOffset(years=n) for k, n in SPAN.items()}}
    for k, d0 in starts.items():
        # a first close up to a week late is a holiday; later than that the asset is too young
        if s.index[0] > d0 + pd.Timedelta(days=7):
            continue
        p = s[max(s.index[0], s[:d0].index[-1] if len(s[:d0]) else s.index[0]):]
        r[k] = [round((p.iloc[-1] / p.iloc[0] - 1) * 100, 1), round((p / p.cummax() - 1).min() * 100, 1)]
    for n in range(end.year - 9, end.year + 1):
        a, b = before(s, pd.Timestamp(n - 1, 12, 31)), before(s, pd.Timestamp(n, 12, 31))
        if a and b:
            y[str(n)] = round((b / a - 1) * 100, 1)
    return r, y


def main():
    old = {}
    if os.path.exists(OUT):
        old = {r["k"]: r for r in json.load(open(OUT, encoding="utf-8"))["rows"]}
    got, fx = fetch()
    end, rows = got["spx"].index[-1], []
    for k, _, kind, cur, zh, en, url in ASSETS:
        s = got.get(k)
        s = s[:end] if s is not None else None
        if s is None or len(s) < 300 or (end - s.index[-1]).days > 12:
            print(f"  {k}: no fresh prices, {'kept the old row' if k in old else 'left out'}")
            if k in old:
                rows.append(old[k])
                if (end - pd.Timestamp(old[k]["d"])).days > 7:
                    print(f"::warning::asset ranking: {k} stuck at {old[k]['d']}")
            continue
        r = {}
        rate = fx.reindex(fx.index.union(s.index)).ffill().reindex(s.index)
        usd = (s / rate[cur]).dropna()
        for name, q in (("own", s), ("cny", (usd * rate["CNY"]).dropna()), ("usd", usd)):
            r[name], y = stats(q, end)
            if name == "own":
                years = y
        rows.append(dict(k=k, c=kind, cur=cur, zh=zh, en=en, u=url, px=float(f"{s.iloc[-1]:.6g}"), d=s.index[-1].strftime("%Y-%m-%d"),
                         since=s.index[0].strftime("%Y-%m") if "y10" not in r["own"] else "", r=r, y=years))
    if len(rows) < len(ASSETS) * .8:
        raise SystemExit("too few assets; keeping the old file")
    json.dump(dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=end.strftime("%Y-%m-%d"), rows=rows),
              open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    print(f"wrote returns.json: {len(rows)} assets to {end.date()}")


if __name__ == "__main__":
    main()
