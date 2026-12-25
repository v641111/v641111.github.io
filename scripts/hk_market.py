# -*- coding: utf-8 -*-
"""Hong Kong market: indexes, sectors, well-known shares and mainland money, for /hk/ (scripts/gen_hk.py).

    python scripts/hk_market.py            about 15 s; does nothing when there is nothing new (see due())
    python scripts/hk_market.py --force

Runs after the close and again in the evening; during the day the page reads Tencent's quotes itself (assets/zx/mkt.js).
Sources: Yahoo Finance daily closes; Tencent quotes for the last price, market value and P/E; Eastmoney for the Hang
Seng Tech history (Yahoo has none) and Southbound trading.

data/hk_market.json
    updated, asof (time of Tencent Holdings' last quote, Hong Kong)
    ix   {key: {p, chg, r, hi}}                                         INDEX
    st   {code: {n: Chinese name, p, chg, mc: value of the Hong Kong listed shares, tm: whole company, both in HK$100m,
          pe: trailing, r: [week, month, quarter, this year, one year] in %, hi: distance from the year's high in %,
          sl: [first trading day, change since that close] for shares listed this year}}
    sec  {sector: {chg, r, mc, pe: median}}                             weighted by the value of the listed shares
    sb   {d: [dates], v: [net buying a day, HK$100m], top: [[code, name, net, change %]], td}
data/hk_lines.json   {days, ix: {key: [closes]}, c: {code: [closes]}}    for the charts, fetched by the page
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "data", "hk_market.json")
LINES = os.path.join(ROOT, "data", "hk_lines.json")
UA = {"User-Agent": "Mozilla/5.0"}
HK = dt.timezone(dt.timedelta(hours=8))
INDEX = {"hsi": ("^HSI", "hkHSI"), "hstech": (None, "hkHSTECH"), "hscei": ("^HSCE", "hkHSCEI"),
         "fin": ("^HSNF", None), "prop": ("^HSNP", None), "util": ("^HSNU", None), "comm": ("^HSNC", None)}
# Large and closely followed shares by line of business. English names here; Chinese names come with the quotes.
SEC = {
    "net": {"00700": "Tencent", "09988": "Alibaba", "03690": "Meituan", "09618": "JD.com", "09999": "NetEase", "09888": "Baidu", "01024": "Kuaishou", "09961": "Trip.com", "02423": "KE Holdings", "09626": "Bilibili", "01698": "Tencent Music", "00772": "China Literature", "06618": "JD Health", "00241": "Ali Health"},
    "ai": {"02513": "Zhipu (Z.ai)", "00100": "MiniMax", "00020": "SenseTime", "09660": "Horizon Robotics", "06682": "4Paradigm", "00268": "Kingdee", "03888": "Kingsoft", "09880": "UBTech", "02533": "Black Sesame"},
    "chip": {"00981": "SMIC", "01347": "Hua Hong", "01810": "Xiaomi", "00992": "Lenovo", "02382": "Sunny Optical", "02018": "AAC", "00285": "BYD Electronic", "00522": "ASMPT", "01385": "Fudan Micro", "03986": "GigaDevice", "06082": "Biren"},
    "car": {"01211": "BYD", "03750": "CATL", "00175": "Geely", "02015": "Li Auto", "09868": "XPeng", "09866": "NIO", "09863": "Leapmotor", "02333": "Great Wall", "02238": "GAC", "01772": "Ganfeng", "03931": "CALB"},
    "cons": {"09992": "Pop Mart", "02020": "Anta", "02331": "Li Ning", "06862": "Haidilao", "09633": "Nongfu Spring", "00291": "CR Beer", "02319": "Mengniu", "06181": "Laopu Gold", "02097": "Mixue", "06690": "Haier", "00300": "Midea", "01929": "Chow Tai Fook", "00168": "Tsingtao", "00322": "Tingyi", "09987": "Yum China", "01876": "Budweiser APAC", "00288": "WH Group"},
    "game": {"00027": "Galaxy", "01928": "Sands China", "02282": "MGM China", "01128": "Wynn Macau", "01179": "H World"},
    "med": {"01276": "Hengrui", "02269": "WuXi Bio", "02359": "WuXi AppTec", "02268": "WuXi XDC", "06160": "BeOne", "01177": "Sino Biopharm", "01093": "CSPC", "09926": "Akeso", "01801": "Innovent", "03692": "Hansoh", "00013": "Hutchmed", "01530": "3SBio"},
    "bank": {"00005": "HSBC", "00939": "CCB", "01398": "ICBC", "03988": "Bank of China", "01288": "AgBank", "03968": "CMB", "01658": "PSBC", "03328": "BoCom", "00998": "CITIC Bank", "02388": "BOC Hong Kong", "02888": "StanChart"},
    "ins": {"01299": "AIA", "00388": "HKEX", "02318": "Ping An", "02628": "China Life", "02601": "CPIC", "01336": "New China Life", "02328": "PICC P&C", "01339": "PICC", "06030": "CITIC Sec", "06060": "ZhongAn", "00966": "China Taiping", "03908": "CICC"},
    "prop": {"00016": "SHK Properties", "01113": "CK Asset", "00823": "Link REIT", "01109": "CR Land", "00688": "COLI", "01209": "CR Mixc", "00012": "Henderson", "01997": "Wharf REIC", "00017": "New World", "00960": "Longfor", "02202": "Vanke", "06098": "CG Services"},
    "tel": {"00941": "China Mobile", "00762": "China Unicom", "00728": "China Telecom", "00788": "China Tower", "00002": "CLP", "00003": "HK & China Gas", "00006": "Power Assets", "01038": "CKI", "02688": "ENN Energy", "00836": "CR Power", "01816": "CGN Power"},
    "oil": {"00883": "CNOOC", "00857": "PetroChina", "00386": "Sinopec", "01088": "Shenhua", "01898": "China Coal", "01171": "Yankuang"},
    "metal": {"02899": "Zijin Mining", "02259": "Zijin Gold Intl", "03993": "CMOC", "01818": "Zhaojin", "01787": "Shandong Gold", "00358": "Jiangxi Copper", "02600": "Chalco", "01378": "Hongqiao"},
    "ind": {"00001": "CK Hutchison", "00669": "Techtronic", "00267": "CITIC", "00066": "MTR", "01919": "COSCO Shipping", "00316": "OOIL", "02057": "ZTO", "02618": "JD Logistics", "06936": "SF Holding", "00390": "China Railway"},
}
NAME = {"01398": "工商银行", "00386": "中国石化", "00388": "港交所", "01928": "金沙中国", "02777": "富力", "00267": "中信股份", "00002": "中电", "00836": "华润电力", "01339": "中国人保", "00688": "中国海外", "02513": "智谱", "00100": "MiniMax", "00005": "汇丰", "03988": "中国银行"}
LOOK = 400


def due(old, now):
    """Once after the close (16:40) and once for Southbound's evening figures (20:00), on weekdays."""
    last = dt.datetime.strptime(old["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc).astimezone(HK)
    marks = [dt.datetime.combine(now.date() - dt.timedelta(days=d), t, HK) for d in range(0, 4) for t in (dt.time(16, 40), dt.time(20, 0))]
    return any(last < q <= now and q.weekday() < 5 for q in marks)


def get(url, enc="utf-8", n=3):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                return r.read().decode(enc, "replace")
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(1.5 * (i + 1))
    print("  failed", url[:90], err)
    return None


def yahoo(sym):
    """{date: close} over LOOK days."""
    t = int(time.time())
    s = get(f"https://query{1 + hash(sym) % 2}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1={t - LOOK * 86400}&period2={t + 86400}&interval=1d")
    try:
        r = json.loads(s)["chart"]["result"][0]
        return {dt.datetime.fromtimestamp(a, HK).date().isoformat(): c for a, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
    except (TypeError, KeyError, IndexError, ValueError):
        print("  no history", sym)
        return {}


def hstech():
    s = get("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=124.HSTECH&fields1=f1,f2,f3&fields2=f51,f53&klt=101&fqt=0&end=20500101&lmt=290")
    try:
        return {k.split(",")[0]: float(k.split(",")[1]) for k in json.loads(s)["data"]["klines"]}
    except (TypeError, KeyError, ValueError):
        print("::warning::no Hang Seng Tech history")
        return {}


def quotes(codes):
    out = {}
    for i in range(0, len(codes), 60):
        for line in (get("https://qt.gtimg.cn/q=" + ",".join(codes[i:i + 60]), "gbk") or "").split(";"):
            f = line.split("~")
            if len(f) > 60 and float(f[3] or 0):
                out[re.search(r"v_(\w+)=", f[0]).group(1)] = f
    return out


def south():
    B = "https://datacenter-web.eastmoney.com/api/data/v1/get?columns=ALL&source=WEB&client=WEB&pageNumber=1&sortColumns=TRADE_DATE&sortTypes=-1&"
    q = json.loads(get(B + "reportName=RPT_MUTUAL_DEAL_HISTORY&pageSize=270&filter=" + urllib.parse.quote('(MUTUAL_TYPE="006")')))["result"]["data"]
    rows = [(r["TRADE_DATE"][:10], round(r["NET_DEAL_AMT"] / 100, 1)) for r in q if r["NET_DEAL_AMT"] is not None][::-1][-250:]
    top, day = {}, None
    for k in ("002", "004"):                        # the ten busiest shares through Shanghai, and through Shenzhen
        for r in json.loads(get(B + "reportName=RPT_MUTUAL_TOP10DEAL&pageSize=10&filter=" + urllib.parse.quote(f'(MUTUAL_TYPE="{k}")')))["result"]["data"]:
            day = day or r["TRADE_DATE"][:10]
            if r["TRADE_DATE"][:10] == day:
                t = top.setdefault(r["SECURITY_CODE"], [r["SECURITY_CODE"], r["SECURITY_NAME"], 0, round(r["CHANGE_RATE"], 2)])
                t[2] += r["NET_BUY_AMT"] / 1e8
    return dict(d=[r[0] for r in rows], v=[r[1] for r in rows], td=day, top=sorted(([a, b, round(v, 1), c] for a, b, v, c in top.values()), key=lambda r: -r[2]))


def back(c, days):
    """Changes over a week, a month, a quarter, since New Year and over a year; None where there is no price that far back."""
    out = []
    last, today = c[-1], dt.date.fromisoformat(days[-1])
    for d in (7, 30, 91, None, 365):
        a = dt.date(today.year - 1, 12, 31) if d is None else today - dt.timedelta(days=d)
        i = max((i for i, s in enumerate(days) if s <= a.isoformat()), default=None)
        out.append(None if i is None or c[i] is None else round((last / c[i] - 1) * 100, 1))
    return out


def name(s):
    """Without the exchange's marks (-W weighted votes, -S secondary listing and so on) and company-form words."""
    s = re.sub(r"\(.*?\)$|（.*?）$", "", s.strip())
    s = re.sub(r"[-－](SW|W|S|B|P|R)$", "", s)
    return re.sub(r"(股份有限公司|有限公司|股份|控股|集团)$", "", s) or s


def save(path, d):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


def main():
    now = dt.datetime.now(HK)
    old = {}
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            old = json.load(f)
        if "--force" not in sys.argv and not due(old, now):
            print("nothing new since", old["updated"])
            return
    codes = [c for m in SEC.values() for c in m]
    Q = quotes([v[1] for v in INDEX.values() if v[1]] + ["hk" + c for c in codes])
    if "hkHSI" not in Q or len(Q) < len(codes) * .8:
        sys.exit(f"only {len(Q)} quotes, keeping the old file")
    with ThreadPoolExecutor(6) as ex:
        hx = {k: ex.submit(yahoo, v[0]) if v[0] else ex.submit(hstech) for k, v in INDEX.items()}
        hs = {c: ex.submit(yahoo, c[1:] + ".HK") for c in codes}
        hx, hs = {k: v.result() for k, v in hx.items()}, {k: v.result() for k, v in hs.items()}
    asof = Q["hk00700"][30].replace("/", "-")
    day = asof[:10]
    days = sorted(set(hx["hsi"]) | {day})
    if len(days) < 200:
        sys.exit("no index history, keeping the old file")
    if not hx["hstech"] and os.path.exists(LINES):
        with open(LINES, encoding="utf-8") as f:
            o = json.load(f)
        hx["hstech"] = {d: c for d, c in zip(o["days"], o["ix"].get("hstech", [])) if c}

    def line(h, last=None):
        """Closes on the index's trading days; a halted share keeps its last price."""
        c, p = [], None
        for d in days:
            p = h.get(d, p)
            c.append(p)
        if last:
            c[-1] = last
        return c
    ix, X = {}, {}
    for k, (_y, t) in INDEX.items():
        q = Q.get(t)
        c = line(hx[k], q and float(q[3]))
        if c[-1] and c[-2]:
            ix[k] = dict(p=round(c[-1], 2), chg=float(q[32]) if q else round((c[-1] / c[-2] - 1) * 100, 2), r=back(c, days), hi=round((c[-1] / max(x for x in c[-250:] if x) - 1) * 100, 1))
            X[k] = [x and round(x, 1) for x in c]
    st, L = {}, {}
    for c in codes:
        q = Q.get("hk" + c)
        if not q or not float(q[44] or 0) or len(hs[c]) < 5:
            print("::warning::left out:", c, q and q[1])
            continue
        L[c] = line(hs[c], float(q[3]))
        pe = float(q[57] or 0)
        yr = [x for x in L[c][-250:] if x]
        st[c] = dict(n=NAME.get(c) or name(q[1]), p=float(q[3]), chg=float(q[32]), mc=round(float(q[44])), tm=round(float(q[45])), pe=round(pe, 1) if pe > 0 else None, r=back(L[c], days), hi=round((yr[-1] / max(yr) - 1) * 100, 1))
        if st[c]["r"][3] is None:
            i = next(i for i, x in enumerate(L[c]) if x)
            st[c]["sl"] = [days[i], round((L[c][-1] / L[c][i] - 1) * 100, 1)]
    sec = {}
    for k, m in SEC.items():
        G = [(st[c]["mc"] / L[c][-1], L[c]) for c in m if c in st]      # a share counts from its first day of trading
        v = [100.0]
        for i in range(1, len(days)):
            a = [(w * c[i], w * c[i - 1]) for w, c in G if c[i - 1]]
            v.append(v[-1] * sum(x for x, _ in a) / sum(y for _, y in a) if a else v[-1])
        w = sum(st[c]["mc"] for c in m if c in st)
        prev = sum(st[c]["mc"] / (1 + st[c]["chg"] / 100) for c in m if c in st)
        pes = sorted(st[c]["pe"] for c in m if c in st and st[c]["pe"])
        sec[k] = dict(chg=round((w / prev - 1) * 100, 2), r=back(v, days), mc=w, pe=pes[len(pes) // 2] if len(pes) * 2 >= len(G) else None)
    try:
        sb = south()
    except (TypeError, KeyError, ValueError) as e:
        print("::warning::Southbound figures not refreshed:", e)
        sb = old.get("sb")
    save(FILE, dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof[:16], ix=ix, st=st, sec=sec, sb=sb))
    save(LINES, dict(days=days, ix=X, c={c: [x and float(f"{x:.4g}") for x in v] for c, v in L.items()}))
    print(len(st), "shares,", len(days), "days,", asof, {k: (v["p"], v["chg"], v["r"][3]) for k, v in ix.items()})


if __name__ == "__main__":
    main()
