# -*- coding: utf-8 -*-
"""US and mainland markets: indexes, sectors and stocks over six periods, for /us/ and /a-share/ (scripts/zx_hub.py).

    python scripts/market_board.py us          about a minute; does nothing when there is no new session (see due())
    python scripts/market_board.py a --force

Hong Kong has its own script (hk_market.py), whose helpers are used here. The page reads live quotes itself.
Which stocks and their sectors come from the stock pages' files: data/us_stocks.json, data/a_screen.json, a_stocks.json.
Sources: Yahoo Finance daily closes for the US; Tencent for quotes and for mainland closes, which are adjusted for
dividends and splits. US closes are adjusted for splits only.

data/<us|a>_market.json
    updated, asof (time of the last quote, New York or Beijing)
    ix   {key: {p, chg, r: [week, month, quarter, this year, year] %, hi: % off the year's high}}
    st   {code: [sector, price, day %, value (US$bn, or CNY 100m), P/E (forward for the US), r, hi, [first day, change] or null]}
    sec  {sector: {n: stocks, r, pe: median}}                       weighted by market value
data/<us|a>_lines.json   {days, ix: {key: [closes]}, c: {code: [closes]}} for the charts: the largest stocks and the ones named here
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

from hk_market import ROOT, back, get, save

NLINES, NMAP = 150, 600
MAG7 = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"]
# key: (history symbol, live quote symbol or none, Chinese, English)
INDEX = {
    "us": {"spx": ("^GSPC", "usINX", "标普 500", "S&P 500"), "ixic": ("^IXIC", "usIXIC", "纳斯达克", "Nasdaq"), "dji": ("^DJI", "usDJI", "道琼斯", "Dow Jones"),
           "ndx": ("^NDX", "usNDX", "纳斯达克 100", "Nasdaq-100"), "rut": ("^RUT", None, "罗素 2000", "Russell 2000"), "sox": ("^SOX", None, "费城半导体", "Semiconductors"),
           "mag7": (None, None, "七姐妹", "Magnificent 7")},
    "a": {"sse": ("sh000001", "sh000001", "上证指数", "SSE Composite"), "szc": ("sz399001", "sz399001", "深证成指", "SZSE Component"), "cyb": ("sz399006", "sz399006", "创业板指", "ChiNext"),
          "kc50": ("sh000688", "sh000688", "科创 50", "STAR 50"), "hs300": ("sh000300", "sh000300", "沪深 300", "CSI 300"), "zz500": ("sh000905", "sh000905", "中证 500", "CSI 500"),
          "zz1000": ("sh000852", "sh000852", "中证 1000", "CSI 1000"), "div": ("sh000922", "sh000922", "中证红利", "CSI Dividend")}}
SETS = {
    "us": [("科技四巨头", "Big four tech", ["AAPL", "MSFT", "GOOGL", "AMZN"]), ("英伟达、Meta、特斯拉", "Nvidia, Meta, Tesla", ["NVDA", "META", "TSLA"]), ("AI 芯片", "AI chips", ["NVDA", "AVGO", "AMD", "INTC"]),
           ("存储", "Memory", ["MU", "SNDK", "WDC", "STX"]), ("软件", "Software", ["MSFT", "ORCL", "PLTR", "CRM"]), ("银行", "Banks", ["JPM", "BAC", "WFC", "GS"]),
           ("医药", "Drug makers", ["LLY", "JNJ", "ABBV", "MRK"]), ("零售消费", "Consumer", ["WMT", "COST", "KO", "MCD"])],
    "a": [("白酒", "Baijiu", ["600519", "000858", "000568", "600809"]), ("银行", "Banks", ["601398", "601939", "601288", "600036"]), ("新能源", "New energy", ["300750", "002594", "300274", "601012"]),
          ("芯片", "Chips", ["688981", "688256", "688041", "002371"]), ("光模块", "Optical modules", ["300308", "300502", "300394"]), ("券商保险", "Brokers, insurers", ["600030", "300059", "601318", "601628"]),
          ("家电", "Appliances", ["000333", "000651", "600690"]), ("去年以来上市", "Newly listed", ["688825", "688836", "688795", "688802"])]}
CARDS = {"us": ["NVDA", "AAPL", "GOOGL", "MSFT", "AMZN", "META", "TSLA", "AVGO", "MU", "AMD", "PLTR", "LLY"],
         "a": ["600519", "300750", "688825", "601398", "002594", "688981", "688256", "300308", "688836", "601318", "600036", "601899"]}
MK = {"us": dict(tz=ZoneInfo("America/New_York"), close=dt.time(16, 25)), "a": dict(tz=ZoneInfo("Asia/Shanghai"), close=dt.time(15, 40))}


def files(m):
    return [os.path.join(ROOT, "data", f"{m}_{x}.json") for x in ("market", "lines")]


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def due(old, m, now):
    """Once after each weekday's close."""
    last = dt.datetime.strptime(old["updated"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
    marks = [dt.datetime.combine(now.date() - dt.timedelta(days=d), MK[m]["close"], MK[m]["tz"]) for d in range(5)]
    return any(last < q <= now and q.weekday() < 5 for q in marks)


def universe(m):
    """{code: (sector, forward P/E)}, largest first."""
    if m == "us":
        import zx_hub
        rows = [r for r in load("data/us_stocks.json")["rows"] if r.get("mcap") and r["t"] not in zx_hub.SAME]
        return {r["t"]: (r["sec"], r.get("fpe"), r["mcap"] / 1e9) for r in sorted(rows, key=lambda r: -r["mcap"])}
    prof = load("data/a_stocks.json")["prof"]
    rows = [r for r in load("data/a_screen.json")["factors"] if r.get("mc") and (prof.get(r["c"]) or {}).get("BOARD_NAME_1LEVEL")]
    return {r["c"]: (prof[r["c"]]["BOARD_NAME_1LEVEL"], None, r["mc"] / 1e8) for r in sorted(rows, key=lambda r: -r["mc"])[:NMAP]}


def sym(m, c):
    """Tencent's symbol for a stock."""
    return "us" + c if m == "us" else ("sh" if c[0] in "69" and c[:2] != "92" else "bj" if c[0] in "489" else "sz") + c


def quotes(syms):
    out = {}
    B = [syms[i:i + 60] for i in range(0, len(syms), 60)]
    with ThreadPoolExecutor(4) as ex:
        for s in ex.map(lambda b: get("https://qt.gtimg.cn/q=" + ",".join(b), "gbk") or "", B):
            for line in s.split(";"):
                f = line.split("~")
                if len(f) > 60 and float(f[3] or 0):
                    out[re.search(r"v_([\w.]+)=", f[0]).group(1)] = f
    return out


def history(m, s, now):
    """{date: close} for a little over a year."""
    a = (now.date() - dt.timedelta(days=400)).isoformat()
    try:
        if m == "us":
            t = int(now.timestamp())
            r = json.loads(get(f"https://query{1 + len(s) % 2}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1={t - 400 * 86400}&period2={t + 86400}&interval=1d"))["chart"]["result"][0]
            return {dt.datetime.fromtimestamp(x, MK[m]["tz"]).date().isoformat(): c for x, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}
        k = json.loads(get(f"https://web.ifzq.gtimg.cn/appstock/app/newfqkline/get?param={s},day,{a},,330,qfq"))["data"][s]
        return {r[0]: float(r[2]) for r in k.get("qfqday") or k["day"] if r[0] >= a}
    except (TypeError, KeyError, IndexError, ValueError):
        print("  no history", s)
        return {}


def main(m):
    now = dt.datetime.now(MK[m]["tz"])
    FILE, LINES = files(m)
    if os.path.exists(FILE) and "--force" not in sys.argv:
        with open(FILE, encoding="utf-8") as f:
            old = json.load(f)
        if not due(old, m, now):
            return print(m, "nothing new since", old["updated"])
    U, IX = universe(m), INDEX[m]
    Q = quotes([v[1] for v in IX.values() if v[1]] + [sym(m, c) for c in U])
    if len(Q) < len(U) * .9:
        sys.exit(f"only {len(Q)} quotes, keeping the old file")
    with ThreadPoolExecutor(8) as ex:
        hx = {k: ex.submit(history, m, v[0], now) for k, v in IX.items() if v[0]}
        hs = {c: ex.submit(history, m, c.replace(".", "-") if m == "us" else sym(m, c), now) for c in U}
        hx, hs = {k: v.result() for k, v in hx.items()}, {k: v.result() for k, v in hs.items()}
    lead = next(iter(IX))
    q = Q[sym(m, "AAPL" if m == "us" else "600519")][30]
    asof = q[:16] if "-" in q else f"{q[:4]}-{q[4:6]}-{q[6:8]} {q[8:10]}:{q[10:12]}"
    days = sorted(d for d in set(hx[lead]) | {asof[:10]} if d <= asof[:10])
    if len(days) < 200 or sum(len(h) > 5 for h in hs.values()) < len(U) * .9:
        sys.exit("too little history, keeping the old file")

    def line(h, last=None):
        c, p = [], None
        for d in days:
            p = h.get(d, p)
            c.append(p)
        if last:
            c[-1] = last
        return c

    def off(c):
        return round((c[-1] / max(x for x in c[-250:] if x) - 1) * 100, 1)

    def chain(G):
        """An index of [(shares, closes)]; a stock counts from its first day of trading."""
        v = [100.0]
        for i in range(1, len(days)):
            a = [(w * c[i], w * c[i - 1]) for w, c in G if c[i - 1]]
            v.append(v[-1] * sum(x for x, _ in a) / sum(y for _, y in a) if a else v[-1])
        return v
    st, L = {}, {}
    for c, (sec, fpe, mc) in U.items():
        q = Q.get(sym(m, c))
        if not q or len(hs[c]) < 2:
            print("::warning::left out:", c)
            continue
        L[c] = line(hs[c], float(q[3]))
        r = back(L[c], days)
        i = next(i for i, x in enumerate(L[c]) if x)
        pe = fpe if m == "us" else float(q[39] or 0)
        st[c] = [sec, float(q[3]), float(q[32]), round(mc if m == "us" else float(q[45] or 0) or mc, 1 if m == "us" else 0), round(pe, 1) if pe and pe > 0 else None, r, off(L[c]),
                 [days[i], round((L[c][-1] / L[c][i] - 1) * 100, 1)] if r[3] is None else None]
    sec = {}
    for s in {v[0] for v in st.values()}:
        G = [c for c in st if st[c][0] == s]
        pes = sorted(st[c][4] for c in G if st[c][4])
        sec[s] = dict(n=len(G), r=back(chain([(st[c][3] / L[c][-1], L[c]) for c in G]), days), pe=pes[len(pes) // 2] if len(pes) * 2 >= len(G) else None)
    ix, X = {}, {}
    for k, v in IX.items():
        if v[0] is None:                    # the Magnificent 7, weighted by market value
            c = chain([(st[t][3] / L[t][-1], L[t]) for t in MAG7])
        else:
            q = Q.get(v[1])
            c = line(hx[k], q and float(q[3]))
        if not c[-1] or not c[-2]:
            print("::warning::no index", k)
            continue
        ix[k] = dict(p=round(c[-1], 2), chg=float(Q[v[1]][32]) if v[1] in Q else round((c[-1] / c[-2] - 1) * 100, 2), r=back(c, days), hi=off(c))
        X[k] = [x and round(x, 1) for x in c]
    keep = [*dict.fromkeys([*sorted(st, key=lambda c: -st[c][3])[:NLINES], *CARDS[m], *(c for x in SETS[m] for c in x[2])])]
    miss = [c for c in keep if c not in L]
    if miss:
        print("::warning::named here but not in the market file:", miss)
    save(FILE, dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof, ix=ix, st=st, sec=sec))
    save(LINES, dict(days=days, ix=X, c={c: [x and float(f"{x:.4g}") for x in L[c]] for c in keep if c in L}))
    print(m, len(st), "stocks,", len(sec), "sectors,", len(days), "days,", asof, {k: (v["p"], v["chg"], v["r"][3]) for k, v in ix.items()})


if __name__ == "__main__":
    for x in [a for a in sys.argv[1:] if a in MK] or list(MK):
        main(x)
