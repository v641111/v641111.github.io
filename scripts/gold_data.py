# -*- coding: utf-8 -*-
"""Figures behind the gold sub-pages -> data/gold_more.json. Pages: scripts/gold_more.py.

    python scripts/gold_data.py

Each part keeps its previous figures when its source does not answer. Sources:
  cb      gold held by each central bank, yearly: World Bank WDI (CC BY 4.0), reserves with and without gold. The
          figures are dollars at the year-end price; the US holding has stood at 8,133.46 tonnes for decades, so
          its value gives that price exactly and every other country's tonnes follow.
  cn      China's gold in 10,000 ounces, by month: the State Administration of Foreign Exchange's yearly spreadsheet; the
          finished years are in content/china_gold.json, read from its older tables
  bk      what that gold cost, 100 million yuan by month: "Monetary Gold" on the People's Bank balance sheet. It is
          booked at the price paid: it stood still from 2019-09 to 2022-10 while gold rose, and the sum added for each
          purchase is within 3% of that month's price (median). Finished years: content/china_gold_book.json
  us      where the US Treasury's gold lies: fiscaldata.treasury.gov
  cot     futures positions by kind of trader, weekly from 2006: CFTC (public domain)
  px      gold by month since 1833: content/gold_monthly.csv (World Bank and older tables) to August 2000, then futures;
  cpi     US consumer prices (FRED)
  st      gold miners, royalty companies and jewellers: Yahoo
"""
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "gold_more.json")
UA = "static-site-build/1.0 (python-urllib)"
US_T, OZ_T = 8133.46, 32150.7466
NOW = dt.datetime.now(dt.timezone.utc)
# ticker, group, Chinese, English, market
STOCKS = [("NEM", "m", "纽蒙特", "Newmont", "us"), ("AEM", "m", "伊格尔矿业", "Agnico Eagle", "us"), ("B", "m", "巴里克", "Barrick", "us"),
          ("AU", "m", "盎格鲁黄金", "AngloGold Ashanti", "us"), ("GFI", "m", "金田", "Gold Fields", "us"), ("KGC", "m", "金罗斯", "Kinross", "us"),
          ("AGI", "m", "阿拉莫斯", "Alamos Gold", "us"), ("HMY", "m", "哈莫尼", "Harmony", "us"),
          ("WPM", "r", "惠顿贵金属", "Wheaton", "us"), ("FNV", "r", "弗兰科-内华达", "Franco-Nevada", "us"), ("RGLD", "r", "皇家黄金", "Royal Gold", "us"),
          ("601899.SS", "c", "紫金矿业", "Zijin Mining", "cn"), ("2259.HK", "c", "紫金黄金国际", "Zijin Gold Intl", "hk"), ("600547.SS", "c", "山东黄金", "Shandong Gold", "cn"),
          ("600489.SS", "c", "中金黄金", "Zhongjin Gold", "cn"), ("600988.SS", "c", "赤峰黄金", "Chifeng Gold", "cn"), ("1818.HK", "c", "招金矿业", "Zhaojin Mining", "hk"),
          ("6181.HK", "j", "老铺黄金", "Laopu Gold", "hk"), ("1929.HK", "j", "周大福", "Chow Tai Fook", "hk"), ("0590.HK", "j", "六福集团", "Luk Fook", "hk"),
          ("600612.SS", "j", "老凤祥", "Lao Feng Xiang", "cn"), ("600916.SS", "j", "中国黄金", "China National Gold", "cn")]


def get(url, timeout=40):
    for k in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8.0" if "stlouisfed" in url else UA}), timeout=timeout).read()
        except Exception:
            if k == 2:
                raise
            time.sleep(3 + 4 * k)


def js(url):
    return json.loads(get(url))


def cb(old):
    """{countries: {code: [first year, tonnes...]}, share: gold as a part of reserves, latest year}"""
    if old and (NOW.date() - dt.date.fromisoformat(old["on"])).days < 7:
        return old
    end = NOW.year
    reg = {c["id"]: c for c in js("https://api.worldbank.org/v2/country?format=json&per_page=400")[1]}
    real = {k: c["name"] for k, c in reg.items() if c["region"]["id"] != "NA"}

    def series(i):
        o = {}
        for x in js(f"https://api.worldbank.org/v2/country/all/indicator/{i}?format=json&per_page=20000&date=2000:{end}")[1]:
            if x["value"] is not None and x["countryiso3code"] in real:
                o[x["countryiso3code"], int(x["date"])] = x["value"]
        return o
    a, b = series("FI.RES.TOTL.CD"), series("FI.RES.XGLD.CD")
    years = [y for y in range(2000, end) if ("USA", y) in a and ("USA", y) in b]
    unit = {y: US_T / (a["USA", y] - b["USA", y]) for y in years}
    t, share = {}, {}
    for c in real:
        row = [round((a[c, y] - b[c, y]) * unit[y], 1) if (c, y) in a and (c, y) in b else None for y in years]
        if any(v and v > 5 for v in row):
            t[c] = row
            y = max((y for y in years if (c, y) in a and (c, y) in b), default=None)
            share[c] = round((1 - b[c, y] / a[c, y]) * 100, 1)
    assert len(t) > 60 and 2200 < next(v for v in reversed(t["CHN"]) if v) < 4000 and 3300 < t["DEU"][-1] < 3400
    return dict(on=NOW.date().isoformat(), y=years, t=t, share=share, n={c: real[c] for c in t})


def cells(raw):
    """The first sheet of an xlsx as rows of text (openpyxl is not on the build machine)."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    tx = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()  # noqa: E731
    ss = [tx(m) for m in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8"), re.S)]
    sheet = min(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n))
    out = []
    for row in re.findall(r"<row[^>]*>(.*?)</row>", z.read(sheet).decode("utf-8"), re.S):
        r = []
        for at, v in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
            m = re.search(r"<v>(.*?)</v>", v or "", re.S)
            r.append("" if not m else ss[int(m[1])] if 't="s"' in at else m[1])
        out.append(r)
    return out


def cn(old):
    """China's gold in 10,000 ounces, by month."""
    o = dict(old or {})
    for y, v in json.load(open(os.path.join(ROOT, "content", "china_gold.json"), encoding="utf-8")).items():
        for m, x in enumerate(v, 1):
            if x:
                o[f"{y}-{m:02d}"] = x
    base = "https://www.safe.gov.cn"
    last = max(o)
    due = (NOW.date().replace(day=1) - dt.timedelta(1)).isoformat()[:7]
    if last >= due or (NOW.day < 7 and last >= (dt.date.fromisoformat(due + "-01") - dt.timedelta(1)).isoformat()[:7]):
        return o
    idx = get(base + "/safe/whcb/index.html").decode("utf-8")
    pages = {y: u for u, y in re.findall(r'href="([^"]+)"[^>]*>\s*官方储备资产（(\d{4})年）', idx)}
    for y in sorted(pages):
        if y < last[:4] or (y == last[:4] and last[5:] == "12"):
            continue
        h = get(base + pages[y]).decode("utf-8")
        for f in dict.fromkeys(re.findall(r'href="([^"]+\.xlsx)"', h)):
            rows = cells(get(base + f))
            oz = next((r for r in rows if any("万盎司" in c for c in r)), None)
            if not oz:
                continue
            v = [float(re.sub(r"[^\d.]", "", c)) for c in oz if "万盎司" in c]
            assert v[::2] == v[1::2] and len(v) <= 24, "each month has a dollar and an SDR column"
            for m, x in enumerate(v[::2], 1):
                assert 5900 < x < 12000, (y, m, x)
                o[f"{y}-{m:02d}"] = x
            break
        time.sleep(1)
    assert o, "no ounces found"
    return o


def bk(old):
    """The People's Bank's gold at cost, 100 million yuan, by month."""
    o = dict(old or {})
    for y, v in json.load(open(os.path.join(ROOT, "content", "china_gold_book.json"), encoding="utf-8")).items():
        o.update({f"{y}-{m}": x for m, x in v.items()})
    last = max(o)
    due = (NOW.date().replace(day=1) - dt.timedelta(1)).isoformat()[:7]
    if last >= due or (NOW.day < 13 and last >= (dt.date.fromisoformat(due + "-01") - dt.timedelta(1)).isoformat()[:7]):
        return o
    base, link = "http://www.pbc.gov.cn", r"""href=["']([^"']+)["'][^>]*>\s*"""
    idx = get(base + "/diaochatongjisi/116219/116319/index.html").decode("utf-8")
    pages = {y: u for u, y in re.findall(link + r"(\d{4})年统计数据", idx)}
    for y in sorted(pages):
        if y < last[:4] or (y == last[:4] and last[5:] == "12"):
            continue
        m = re.search(link + "货币统计概览", get(base + pages[y]).decode("utf-8"))
        s = get(base + m[1]).decode("utf-8") if m else ""
        t = re.search(r"""href=["']([^"']+\.html?)["']""", s[s.find("货币当局资产负债表"):][:2500]) if "货币当局资产负债表" in s else None
        if not t:
            continue
        rows = [[re.sub(r"<[^>]+>|&nbsp;|\s", "", c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
                for r in re.findall(r"<tr[^>]*>(.*?)</tr>", get(base + t[1]).decode("gb18030", "replace"), re.S)]
        hd = next(r for r in rows if sum(bool(re.fullmatch(r"\d{4}\.\d\d", c)) for c in r) > 5)
        go = next(r for r in rows if any("MonetaryGold" in c for c in r))
        for k, v in zip([c for c in hd if re.fullmatch(r"\d{4}\.\d\d", c)], go[next(i for i, c in enumerate(go) if "MonetaryGold" in c) + 1:]):
            if v:
                assert k[:4] == y and o[last] * .8 < float(v) < o[last] * 2, (k, v)
                o[k.replace(".", "-")] = float(v)
        time.sleep(1)
    return o


def us(old):
    d = js("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/gold_reserve?sort=-record_date&page%5Bsize%5D=40")["data"]
    day = d[0]["record_date"]
    o = {}
    for r in d:
        if r["record_date"] == day:
            k = r["location_desc"] if "Deep" in r["facility_desc"] else "other"
            o[k] = o.get(k, 0) + float(r["fine_troy_ounce_qty"]) / OZ_T
    assert 8100 < sum(o.values()) < 8200, sum(o.values())
    return dict(on=day, t={k: round(v, 1) for k, v in o.items()})


def cot(old):
    """Weekly contracts of 100 ounces, long minus short by kind of trader, and managed money's two sides."""
    q = ("https://publicreporting.cftc.gov/resource/72hh-3qpy.json?cftc_contract_market_code=088691&$limit=5000&$order=report_date_as_yyyy_mm_dd&$select="
         "report_date_as_yyyy_mm_dd%20as%20d,open_interest_all%20as%20oi,m_money_positions_long_all%20as%20ml,m_money_positions_short_all%20as%20ms,"
         "prod_merc_positions_long%20as%20pl,prod_merc_positions_short%20as%20ps,swap_positions_long_all%20as%20sl,swap__positions_short_all%20as%20ss,"
         "other_rept_positions_long%20as%20ol,other_rept_positions_short%20as%20os,nonrept_positions_long_all%20as%20nl,nonrept_positions_short_all%20as%20ns")
    R = js(q)
    assert len(R) > 1000 and (not old or R[-1]["d"][:10] >= old["d"][-1])
    n = lambda r, k: int(float(r.get(k) or 0))  # noqa: E731
    return dict(d=[r["d"][:10] for r in R], oi=[n(r, "oi") for r in R], ml=[n(r, "ml") for r in R], ms=[n(r, "ms") for r in R],
                p=[n(r, "pl") - n(r, "ps") for r in R], s=[n(r, "sl") - n(r, "ss") for r in R], o=[n(r, "ol") - n(r, "os") for r in R], n=[n(r, "nl") - n(r, "ns") for r in R])


def fred(i):
    s = pd.read_csv(io.BytesIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}", 60)), index_col=0)
    s.index = pd.to_datetime(s.index)
    return pd.to_numeric(s.iloc[:, 0], errors="coerce").dropna()


def px(old):
    """Daily futures since 2000, the S&P 500 by month and by day, US prices and recessions."""
    import yfinance as yf
    day = lambda s: s.set_axis(pd.to_datetime([x.date() for x in s.index]))  # noqa: E731
    g, sp = (day(yf.Ticker(t).history(period="max", auto_adjust=False)["Close"].dropna()) for t in ("GC=F", "^GSPC"))
    assert len(g) > 6000 and len(sp) > 20000
    if g.index[-1].date() >= NOW.date():                      # a session still running
        g = g[:-1]
    sp = sp[sp.index <= g.index[-1]]
    c, rec = fred("CPIAUCNS"), fred("USREC")
    m = lambda s: {d.strftime("%Y-%m"): round(float(v), 2) for d, v in s.resample("MS").mean().dropna().items()}  # noqa: E731
    s0 = sp[sp.index >= "2000-08-01"]
    fx = day(yf.Ticker("CNY=X").history(period="max", auto_adjust=False)["Close"].dropna())
    assert len(fx) > 5000
    return dict(cny={k: v for k, v in m(fx).items() if k >= "2002"}, d=[x.strftime("%Y-%m-%d") for x in g.index], g=[round(float(v), 1) for v in g], sd=[x.strftime("%Y-%m-%d") for x in s0.index], sg=[round(float(v), 1) for v in s0],
                sm={k: v for k, v in m(sp).items() if k >= "1960"}, cpi={k: v for k, v in m(c).items() if k >= "1913"},
                rec=[k for k, v in m(rec).items() if v and k >= "1960"])


def st(old):
    """Miners: price moves over fixed spans, how much they move with gold, and the accounts Yahoo has."""
    import yfinance as yf
    sym = [s[0] for s in STOCKS] + ["GC=F", "GDX", "GDXJ", "HKD=X", "CNY=X"]
    P = yf.download(sym, period="10y", auto_adjust=True, progress=False, threads=4)["Close"]
    P.index = pd.to_datetime([x.date() for x in P.index])
    g = P["GC=F"].dropna()
    if g.index[-1].date() >= NOW.date():
        P = P[P.index < g.index[-1]]
        g = g[:-1]
    fx = {"us": 1, "hk": float(P["HKD=X"].dropna().iloc[-1]), "cn": float(P["CNY=X"].dropna().iloc[-1])}

    def info(t):
        for k in range(3):
            try:
                i = yf.Ticker(t).info
                if i.get("marketCap"):
                    return i
            except Exception:
                pass
            time.sleep(2 + 2 * k)
        return {}
    with ThreadPoolExecutor(4) as p:
        I = dict(zip([s[0] for s in STOCKS], p.map(info, [s[0] for s in STOCKS])))
    was = {r["t"]: r for r in (old or {}).get("rows", [])}

    def moves(s):
        e, o = s.index[-1], {}
        for k, a in (("y", pd.Timestamp(e.year - 1, 12, 31)), ("1", e - pd.DateOffset(years=1)), ("3", e - pd.DateOffset(years=3)), ("5", e - pd.DateOffset(years=5))):
            q = s[s.index <= a]
            o[k] = round((float(s.iloc[-1] / q.iloc[-1]) - 1) * 100, 1) if len(q) else None
        return o
    wk = lambda s: s.resample("W-FRI").last().pct_change(fill_method=None)  # noqa: E731
    gw, rows = wk(g), []
    for t, grp, zh, en, mk in STOCKS:
        s, i = P[t].dropna(), I[t]
        if len(s) < 120:
            if t in was:
                rows.append(was[t])
            continue
        x = pd.concat([wk(s), gw], axis=1, keys="sg").dropna().iloc[-104:]
        r = dict(t=t, d=s.index[-1].strftime("%Y-%m-%d"), p=round(float(s.iloc[-1]), 2), c=round((float(s.iloc[-1] / s.iloc[-2]) - 1) * 100, 2), m=moves(s),
                 b=round(float(x.s.cov(x.g) / x.g.var()), 2) if len(x) > 60 else None)
        cur = {"USD": 1, "HKD": fx["hk"], "CNY": fx["cn"]}
        r["cap"] = round(i["marketCap"] / cur[i.get("currency", "USD")] / 1e9, 1) if i.get("marketCap") else was.get(t, {}).get("cap")
        for k, f, z in (("pe", "trailingPE", 1), ("om", "operatingMargins", 100), ("gm", "grossMargins", 100)):
            v = i.get(f)
            r[k] = round(v * z, 1) if v and v > 0 else was.get(t, {}).get(k) if not i else None
        rows.append(r)
    assert len(rows) > 15
    j = P.loc[g.index, ["GC=F", "GDX", "GDXJ"]].ffill().dropna()
    w = j.resample("W-FRI").last().dropna()
    w.index = [min(x, j.index[-1]) for x in w.index]
    return dict(on=g.index[-1].strftime("%Y-%m-%d"), rows=rows, gold=moves(g), hkd=round(fx["hk"], 4), w=dict(d=[x.strftime("%Y-%m-%d") for x in w.index], **{k: [round(float(v), 2) for v in w[c]] for k, c in (("g", "GC=F"), ("x", "GDX"), ("j", "GDXJ"))}))


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    parts = dict(cb=cb, cn=cn, bk=bk, us=us, cot=cot, px=px, st=st)
    out = dict(old)
    for k in sys.argv[1:] or parts:
        try:
            out[k] = parts[k](old.get(k))
        except Exception as e:  # noqa: BLE001
            print(f"::warning::gold {k} kept as it was: {type(e).__name__} {str(e)[:120]}")
    out["on"] = NOW.strftime("%Y-%m-%dT%H:%MZ")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("gold:", {k: len(json.dumps(v)) // 1024 for k, v in out.items()})


if __name__ == "__main__":
    main()
