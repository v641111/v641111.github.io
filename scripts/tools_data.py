"""Real data behind the calculators in /calculator/.

* Monthly total returns for eight assets from Yahoo Finance (dividends
  reinvested via adjusted closes; cash from the 13-week T-bill yield).
* US CPI from FRED (CPIAUCSL), to turn nominal returns into real ones.
* Household-consumption PPP and exchange rates from the World Bank, for the
  cost-of-living comparison.

    load()  -> dict, cached to TOOLS_CACHE (a pickle path) when that is set.
"""
import datetime
import io
import json
import os
import pickle
import urllib.request
import warnings

import pandas as pd

warnings.filterwarnings("ignore")

# key, yahoo ticker, zh, en, short zh, short en, what it stands for
ASSETS = [
    ("spx", "^SP500TR", "标普500（含分红）", "S&P 500 (total return)", "标普500", "S&P 500",
     "标普 500 全收益指数", "S&P 500 Total Return index"),
    ("ndx", "QQQ", "纳斯达克100", "Nasdaq-100", "纳指100", "Nasdaq-100",
     "QQQ 复权价（含分红）", "QQQ, adjusted for dividends"),
    ("intl", "VGTSX", "美国以外股票", "International stocks", "国际股票", "Intl stocks",
     "先锋全球除美股指数基金 VGTSX 复权价", "Vanguard Total International Stock Index (VGTSX), adjusted"),
    ("hsi", "2800.HK", "港股恒指", "Hang Seng", "恒指", "Hang Seng",
     "盈富基金 2800.HK 复权价（港元）", "Tracker Fund 2800.HK, adjusted (HKD)"),
    ("csi", "510300.SS", "A股沪深300", "CSI 300", "沪深300", "CSI 300",
     "华泰柏瑞沪深300ETF 510300 复权价（人民币）", "Huatai-PineBridge CSI 300 ETF 510300, adjusted (CNY)"),
    ("bond", "VBMFX", "美国债券", "US bonds", "美债", "US bonds",
     "先锋全债券市场指数基金 VBMFX 复权价", "Vanguard Total Bond Market Index (VBMFX), adjusted"),
    ("gold", "GLD", "黄金", "Gold", "黄金", "Gold",
     "SPDR 黄金 ETF GLD", "SPDR Gold Shares (GLD)"),
    ("cash", "^IRX", "现金（美国短债）", "Cash (T-bills)", "现金", "Cash",
     "13 周美国国库券收益率，按月计息", "13-week US T-bill yield, accrued monthly"),
]

# ISO3 -> (zh, en, currency code, currency symbol). Only these are offered in
# the cost-of-living tool; the World Bank publishes more, but a list a reader
# can scan beats 170 entries, and every one here needs a Chinese name.
COUNTRIES = {
    "CHN": ("中国内地", "China", "CNY", "¥"), "HKG": ("中国香港", "Hong Kong SAR", "HKD", "HK$"),
    "MAC": ("中国澳门", "Macao SAR", "MOP", "MOP$"), "USA": ("美国", "United States", "USD", "$"),
    "CAN": ("加拿大", "Canada", "CAD", "C$"), "MEX": ("墨西哥", "Mexico", "MXN", "MX$"),
    "BRA": ("巴西", "Brazil", "BRL", "R$"), "ARG": ("阿根廷", "Argentina", "ARS", "AR$"),
    "CHL": ("智利", "Chile", "CLP", "CLP$"), "COL": ("哥伦比亚", "Colombia", "COP", "COL$"),
    "PER": ("秘鲁", "Peru", "PEN", "S/"), "CRI": ("哥斯达黎加", "Costa Rica", "CRC", "₡"),
    "PAN": ("巴拿马", "Panama", "PAB", "B/."), "GBR": ("英国", "United Kingdom", "GBP", "£"),
    "IRL": ("爱尔兰", "Ireland", "EUR", "€"), "FRA": ("法国", "France", "EUR", "€"),
    "DEU": ("德国", "Germany", "EUR", "€"), "NLD": ("荷兰", "Netherlands", "EUR", "€"),
    "BEL": ("比利时", "Belgium", "EUR", "€"), "LUX": ("卢森堡", "Luxembourg", "EUR", "€"),
    "CHE": ("瑞士", "Switzerland", "CHF", "CHF "), "AUT": ("奥地利", "Austria", "EUR", "€"),
    "ITA": ("意大利", "Italy", "EUR", "€"), "ESP": ("西班牙", "Spain", "EUR", "€"),
    "PRT": ("葡萄牙", "Portugal", "EUR", "€"), "GRC": ("希腊", "Greece", "EUR", "€"),
    "DNK": ("丹麦", "Denmark", "DKK", "kr "), "SWE": ("瑞典", "Sweden", "SEK", "kr "),
    "NOR": ("挪威", "Norway", "NOK", "kr "), "FIN": ("芬兰", "Finland", "EUR", "€"),
    "ISL": ("冰岛", "Iceland", "ISK", "kr "), "POL": ("波兰", "Poland", "PLN", "zł "),
    "CZE": ("捷克", "Czechia", "CZK", "Kč "), "HUN": ("匈牙利", "Hungary", "HUF", "Ft "),
    "ROU": ("罗马尼亚", "Romania", "RON", "lei "), "BGR": ("保加利亚", "Bulgaria", "BGN", "лв "),
    "HRV": ("克罗地亚", "Croatia", "EUR", "€"), "EST": ("爱沙尼亚", "Estonia", "EUR", "€"),
    "SVN": ("斯洛文尼亚", "Slovenia", "EUR", "€"), "CYP": ("塞浦路斯", "Cyprus", "EUR", "€"),
    "MLT": ("马耳他", "Malta", "EUR", "€"), "TUR": ("土耳其", "Türkiye", "TRY", "₺"),
    "RUS": ("俄罗斯", "Russia", "RUB", "₽"), "ISR": ("以色列", "Israel", "ILS", "₪"),
    "ARE": ("阿联酋", "United Arab Emirates", "AED", "AED "), "SAU": ("沙特阿拉伯", "Saudi Arabia", "SAR", "SAR "),
    "QAT": ("卡塔尔", "Qatar", "QAR", "QAR "), "KWT": ("科威特", "Kuwait", "KWD", "KWD "),
    "EGY": ("埃及", "Egypt", "EGP", "E£"), "ZAF": ("南非", "South Africa", "ZAR", "R "),
    "NGA": ("尼日利亚", "Nigeria", "NGN", "₦"), "KEN": ("肯尼亚", "Kenya", "KES", "KSh "),
    "MAR": ("摩洛哥", "Morocco", "MAD", "MAD "), "JPN": ("日本", "Japan", "JPY", "¥"),
    "KOR": ("韩国", "South Korea", "KRW", "₩"), "SGP": ("新加坡", "Singapore", "SGD", "S$"),
    "MYS": ("马来西亚", "Malaysia", "MYR", "RM "), "THA": ("泰国", "Thailand", "THB", "฿"),
    "VNM": ("越南", "Vietnam", "VND", "₫"), "IDN": ("印度尼西亚", "Indonesia", "IDR", "Rp "),
    "PHL": ("菲律宾", "Philippines", "PHP", "₱"), "IND": ("印度", "India", "INR", "₹"),
    "PAK": ("巴基斯坦", "Pakistan", "PKR", "Rs "), "BGD": ("孟加拉国", "Bangladesh", "BDT", "৳"),
    "LKA": ("斯里兰卡", "Sri Lanka", "LKR", "Rs "), "KHM": ("柬埔寨", "Cambodia", "KHR", "៛"),
    "MNG": ("蒙古", "Mongolia", "MNT", "₮"), "KAZ": ("哈萨克斯坦", "Kazakhstan", "KZT", "₸"),
    "AUS": ("澳大利亚", "Australia", "AUD", "A$"), "NZL": ("新西兰", "New Zealand", "NZD", "NZ$"),
}

WB_PPP = "PA.NUS.PRVT.PP"   # LCU per international $, household final consumption
WB_FX = "PA.NUS.FCRF"       # LCU per US$, period average
WB_GDP = "NY.GDP.PCAP.PP.CD"  # GDP per capita, PPP, current international $


def _get(url, timeout=40, tries=3):
    # FRED stalls on browser-like user agents from scripts; a plain one works.
    err = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            err = e
    raise err


def monthly_returns():
    import yfinance as yf
    out = {}
    today = datetime.date.today()
    for key, tk, *_ in ASSETS:
        d = yf.download(tk, period="max", interval="1mo", auto_adjust=True, progress=False)
        c = d["Close"]
        if isinstance(c, pd.DataFrame):
            c = c.iloc[:, 0]
        c = c.dropna()
        c.index = pd.to_datetime(c.index).to_period("M")
        c = c[~c.index.duplicated(keep="last")]
        # the current month is still moving; keep complete months only
        c = c[c.index < pd.Period(today, "M")]
        c = _fill(c)
        if key == "cash":
            r = (c / 100.0 / 12.0)           # yield in % p.a. -> one month of interest
        else:
            r = c.pct_change().dropna()
        out[key] = r.astype(float)
    return out


def cpi():
    raw = _get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL").decode()
    df = pd.read_csv(io.StringIO(raw))
    df.columns = ["date", "v"]
    df = df[pd.to_numeric(df["v"], errors="coerce").notna()]
    s = pd.Series(df["v"].astype(float).values, index=pd.to_datetime(df["date"]).dt.to_period("M"))
    return _fill(s).pct_change().dropna()


def _fill(s):
    """Put every month in the index; a missing one (October 2025 CPI was never
    published) would otherwise shift every later month by one."""
    full = pd.period_range(s.index[0], s.index[-1], freq="M")
    if len(full) != len(s):
        print(f"filling {len(full) - len(s)} missing month(s) in a series ending {s.index[-1]}")
        s = s.reindex(full).interpolate()
    return s


def wb(ind):
    u = f"https://api.worldbank.org/v2/country/all/indicator/{ind}?format=json&per_page=20000&date=2015:2030"
    rows = json.loads(_get(u))[1]
    best = {}
    for r in rows:
        iso = r.get("countryiso3code")
        if iso not in COUNTRIES or r["value"] is None:
            continue
        y = int(r["date"])
        if iso not in best or y > best[iso][0]:
            best[iso] = (y, float(r["value"]))
    return best


def countries():
    ppp, fx, gdp = wb(WB_PPP), wb(WB_FX), wb(WB_GDP)
    # Hong Kong pegs to the dollar and the World Bank sometimes lags on its FX
    # series; the same goes for Panama, which uses the dollar outright.
    out = []
    for iso, (zh, en, cur, sym) in COUNTRIES.items():
        if iso not in ppp:
            continue
        y, p = ppp[iso]
        f = fx.get(iso)
        if not f:
            continue
        # PPP and FX should describe the same year; take FX for the PPP year
        # when we have it, else the latest.
        out.append(dict(iso=iso, zh=zh, en=en, cur=cur, sym=sym, year=y, ppp=p, fx=f[1], fxyear=f[0],
                        level=round(p / f[1] * 100, 1), gdp=round(gdp[iso][1]) if iso in gdp else None,
                        gdpyear=gdp[iso][0] if iso in gdp else None))
    return out


def fx_same_year():
    """FX by country and year, so PPP and FX can be matched on one year."""
    u = f"https://api.worldbank.org/v2/country/all/indicator/{WB_FX}?format=json&per_page=20000&date=2015:2030"
    rows = json.loads(_get(u))[1]
    d = {}
    for r in rows:
        if r["value"] is not None:
            d[(r["countryiso3code"], int(r["date"]))] = float(r["value"])
    return d


def load():
    cache = os.environ.get("TOOLS_CACHE")
    if cache and os.path.exists(cache):
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    rets = monthly_returns()
    infl = cpi()
    cs = countries()
    fxy = fx_same_year()
    for c in cs:
        f = fxy.get((c["iso"], c["year"]))
        if f:
            c["fx"], c["fxyear"] = f, c["year"]
            c["level"] = round(c["ppp"] / f * 100, 1)
    d = dict(rets=rets, cpi=infl, countries=cs,
             fetched=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"))
    if cache:
        with open(cache, "wb") as fh:
            pickle.dump(d, fh)
    return d


if __name__ == "__main__":
    d = load()
    for k, s in d["rets"].items():
        print(k, s.index[0], s.index[-1], len(s), f"cagr {((1 + s).prod() ** (12 / len(s)) - 1) * 100:.1f}%")
    print("cpi", d["cpi"].index[0], d["cpi"].index[-1])
    cs = sorted(d["countries"], key=lambda c: c["level"])
    print(len(cs), "countries;", [(c["zh"], c["level"], c["year"]) for c in cs[:4]], "...",
          [(c["zh"], c["level"], c["year"]) for c in cs[-4:]])
    us = [c for c in cs if c["iso"] in ("USA", "CHN", "HKG")]
    print(us)
