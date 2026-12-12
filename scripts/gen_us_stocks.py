"""A page for every S&P 500 and Nasdaq-100 stock, plus a list page.

    python scripts/gen_us_stocks.py            # fetch everything, write pages
    US_CACHE=x.pkl python scripts/gen_us_stocks.py   # reuse / save the download

    /stock/<T>.html, /zh/stock/<T>.html   one per ticker that has no page yet
    /stock/list/, /zh/stock/list/        every constituent, sortable

The 63 tickers that already have pages (generate_site.STOCKS, written by
refresh_market.py, and the hand-written picks from gen_picks.py) keep them;
this script only links to them.

Sources
  * S&P 500 members, GICS sector and sub-industry, headquarters, date added:
    Wikipedia's "List of S&P 500 companies" table.
  * Nasdaq-100 members: Nasdaq's own list API.
  * Chinese names and industry labels, founding year, employees: Eastmoney's
    US company profile report (names and labels only, none of its prose).
  * Prices: Yahoo Finance daily bars (5 years) through yfinance, in bulk.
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
import gen_cb as cb  # noqa: E402  (table CSS + sorting JS)
import gen_cb_bonds as cbb  # noqa: E402  (chart CSS)
import seo  # noqa: E402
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
                          founded=re.sub(r"\s*\(.*", "", str(r["Founded"]))[:20], idx=["sp"])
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
                df = yf.download(chunk, period="5y", auto_adjust=False, progress=False, threads=True, group_by="ticker")
                break
            except Exception:  # noqa: BLE001
                time.sleep(5 * (attempt + 1))
        else:
            continue
        for s in chunk:
            try:
                sub = df[s][["Close", "Adj Close"]].dropna()
            except Exception:  # noqa: BLE001
                continue
            if len(sub) > 30:
                out[s.replace("-", ".") if s != "SPY" else "SPY"] = sub
    return out


# ---------------------------------------------------------------- numbers
def stats(df, spy):
    c, a = df["Close"], df["Adj Close"]
    end = c.index[-1]
    last = float(c.iloc[-1])

    def ret(days=None, since=None):
        s = a[a.index >= since] if since is not None else a[a.index >= end - datetime.timedelta(days=days)]
        if len(s) < 2 or (days and (s.index[0] - (end - datetime.timedelta(days=days))).days > 10):
            return None
        return (float(a.iloc[-1]) / float(s.iloc[0]) - 1) * 100
    yr = c[c.index >= end - datetime.timedelta(days=365)]
    y5 = a.iloc[0]
    yrs = (end - a.index[0]).days / 365.25
    peak = a.cummax()
    dd = (a / peak - 1) * 100
    o = dict(price=last, chg=(last / float(c.iloc[-2]) - 1) * 100, end=end.strftime("%Y-%m-%d"),
             r1m=ret(31), r1y=ret(365), ytd=ret(since=datetime.datetime(end.year, 1, 1)),
             cagr=((float(a.iloc[-1]) / float(y5)) ** (1 / yrs) - 1) * 100 if yrs > 2 else None, yrs=yrs,
             hi=float(yr.max()), lo=float(yr.min()), mdd=float(dd.min()), mdd_d=dd.idxmin().strftime("%Y-%m"),
             now_dd=float(dd.iloc[-1]),
             vol=float(a.pct_change().tail(252).std() * math.sqrt(252) * 100))
    if spy is not None:
        sa = spy["Adj Close"]
        o["spy1y"] = (float(sa.iloc[-1]) / float(sa[sa.index >= end - datetime.timedelta(days=365)].iloc[0]) - 1) * 100
    # weekly series for the chart: price, and value relative to SPY (start = 100)
    w = c.resample("W-FRI").last().dropna()
    wa = a.resample("W-FRI").last().dropna()
    rel = None
    if spy is not None:
        ws = spy["Adj Close"].resample("W-FRI").last().reindex(wa.index).ffill()
        base = float(wa.iloc[0]) / float(ws.iloc[0])
        rel = [round(float(x) / float(y) / base * 100, 1) if y == y else None for x, y in zip(wa, ws)]
    o["h"] = dict(d=[x.strftime("%Y-%m-%d") for x in w.index], p=[round(float(x), 2) for x in w],
                  r=rel if rel and len(rel) == len(w) else None)
    return o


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
            return f"${v / div:.2f}{s}" if div == 1e12 else f"${v / div:,.1f}{s}"
    return f"${v:,.0f}"


def pc(v, d=1, sign=True):
    return "—" if v is None else (f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%")


def x_(v, d=1):
    return "—" if v is None or v <= 0 else f"{v:.{d}f}"


def cls(v):
    return "" if v is None else "up" if v > 0 else "dn" if v < 0 else ""


# ---------------------------------------------------------------- chart
def chart(h, zh):
    W, H1, H2, L, R, T_, GAP, B = 1080, 300, 120, 56, 18, 14, 34, 26
    n = len(h["d"])
    xs = lambda i: L + i / max(n - 1, 1) * (W - L - R)
    lo, hi = min(h["p"]), max(h["p"])
    pad = (hi - lo) * 0.06 or 1
    lo, hi = lo - pad, hi + pad
    y1 = lambda v: T_ + (1 - (v - lo) / (hi - lo)) * H1
    rr = [x for x in (h["r"] or []) if x is not None]
    top2 = T_ + H1 + GAP
    total = top2 + H2 + B if rr else T_ + H1 + B
    o = [f'<svg viewBox="0 0 {W} {total}" class="bc-svg" role="img" aria-label="{T(zh, "股价走势", "Share price")}">']
    step = cbb.nice((hi - lo) / 5)
    v = (lo // step + 1) * step
    while v < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y1(v):.1f}" y2="{y1(v):.1f}" class="gl"/>'
                 f'<text x="{L - 8}" y="{y1(v) + 4:.1f}" class="tk" text-anchor="end">{v:,.0f}</text>')
        v += step
    if rr:
        rlo, rhi = min(rr), max(rr)
        rpad = (rhi - rlo) * 0.08 or 5
        rlo, rhi = min(rlo - rpad, 95), max(rhi + rpad, 105)
        y2 = lambda v: top2 + (1 - (v - rlo) / (rhi - rlo)) * H2
        rs = cbb.nice((rhi - rlo) / 3)
        v = (rlo // rs + 1) * rs
        while v < rhi:
            o.append(f'<line x1="{L}" x2="{W - R}" y1="{y2(v):.1f}" y2="{y2(v):.1f}" class="{"ax" if abs(v - 100) < 1e-9 else "gl"}"/>'
                     f'<text x="{L - 8}" y="{y2(v) + 4:.1f}" class="tk" text-anchor="end">{v:g}</text>')
            v += rs
        o.append(f'<text x="{L + 6}" y="{top2 - 8}" class="al">{T(zh, "相对标普 500（含分红，起点 = 100，向上 = 跑赢）", "Against the S&P 500 (total return, start = 100; rising = beating it)")}</text>')
    seen = set()
    bottom = (top2 + H2) if rr else (T_ + H1)
    for i, d in enumerate(h["d"]):
        if d[:4] not in seen and i > 0 and d[5:7] == "01":
            seen.add(d[:4])
            o.append(f'<line x1="{xs(i):.1f}" x2="{xs(i):.1f}" y1="{T_}" y2="{bottom}" class="gl"/>'
                     f'<text x="{xs(i):.1f}" y="{bottom + 18}" class="tk" text-anchor="middle">{d[:4]}</text>')
    o.append('<polyline class="lp" points="' + " ".join(f"{xs(i):.1f},{y1(v):.1f}" for i, v in enumerate(h["p"])) + '"/>')
    if rr:
        o.append('<polyline class="lv" points="' + " ".join(f"{xs(i):.1f},{y2(v):.1f}" for i, v in enumerate(h["r"]) if v is not None) + '"/>')
    o.append(f'<line class="hx-l" x1="0" x2="0" y1="{T_}" y2="{bottom}" style="display:none"/>')
    o.append(f'<rect class="hit" x="{L}" y="{T_}" width="{W - L - R}" height="{bottom - T_}" fill="transparent"/></svg>')
    return "".join(o)


JS = """
(function(){
var el=document.getElementById('hd');if(!el)return;var h=JSON.parse(el.textContent),zh=document.documentElement.lang=='zh';
var svg=document.querySelector('.bc-svg'),tip=document.querySelector('.bc-tip'),ln=svg.querySelector('.hx-l'),hit=svg.querySelector('.hit');
var vb=svg.viewBox.baseVal,L=+hit.getAttribute('x'),W=+hit.getAttribute('width'),n=h.d.length;
function show(e){var r=svg.getBoundingClientRect(),sx=vb.width/r.width,x=(e.clientX-r.left)*sx;
 var i=Math.round((x-L)/W*(n-1));if(i<0)i=0;if(i>n-1)i=n-1;var px=L+i/(n-1)*W;
 ln.setAttribute('x1',px);ln.setAttribute('x2',px);ln.style.display='';
 tip.innerHTML=(zh?'周 ':'Week of ')+h.d[i]+'<br>'+(zh?'收盘 ':'Close ')+'<b>$'+h.p[i].toFixed(2)+'</b>'+(h.r&&h.r[i]!=null?'<br>'+(zh?'相对标普 ':'vs S&P ')+'<b>'+h.r[i].toFixed(1)+'</b>':'');
 tip.style.display='block';var left=px/sx+12;if(left+tip.offsetWidth>r.width)left=px/sx-tip.offsetWidth-12;
 tip.style.left=left+'px';tip.style.top='10px';}
hit.addEventListener('mousemove',show);hit.addEventListener('touchstart',function(e){show(e.touches[0])},{passive:true});
hit.addEventListener('mouseleave',function(){tip.style.display='none';ln.style.display='none'});
})();
"""

CSS = """
.us .hub-h h1 small{display:block;font-size:15px;color:#64748b;font-weight:500;margin-top:6px;letter-spacing:0}
.us .story{font-size:15px;color:#cbd5e1;line-height:1.95;margin:0 0 22px}
.us .mg{display:grid;grid-template-columns:repeat(4,1fr);gap:0;border:1px solid #161d2a;border-radius:14px;overflow:hidden;background:#0b0f16}
.us .mg div{padding:13px 18px;box-shadow:inset -1px -1px 0 #161d2a}
.us .mg small{display:block;font-size:12px;color:#64748b;margin-bottom:4px}.us .mg b{font-family:'Space Mono',monospace;font-size:16px;color:#e2e8f0;font-weight:600}
.us .an{display:grid;grid-template-columns:1.2fr 1fr;gap:14px}
.us .an>div{border:1px solid #161d2a;border-radius:14px;padding:18px 20px;background:#0b0f16}
.us .rng{position:relative;height:8px;border-radius:4px;background:#161d2a;margin:22px 0 30px}
.us .rng i{position:absolute;top:-5px;width:3px;height:18px;border-radius:2px}
.us .rng span{position:absolute;top:16px;font-size:11px;color:#64748b;transform:translateX(-50%);white-space:nowrap;font-family:'Space Mono',monospace}
.us .an p{font-size:13.5px;color:#94a3b8;line-height:1.8}.us .an b{color:#e2e8f0}
.us .chipz{display:flex;gap:8px;flex-wrap:wrap;margin:-4px 0 22px}
.us .chipz a,.us .chipz span{font-size:12.5px;padding:5px 11px;border-radius:8px;border:1px solid #1c2433;background:#0e131b;color:#cbd5e1}
.us .chipz a:hover{border-color:#334155;color:#fff}
.us .src{font-size:12.5px;color:#64748b;line-height:1.8;border-top:1px solid #161d2a;padding-top:18px;margin:30px 0 50px}
@media(max-width:900px){.us .mg{grid-template-columns:repeat(2,1fr)}.us .an{grid-template-columns:1fr}}
"""


# ---------------------------------------------------------------- pages
def name_of(u, z, zh):
    if zh and z and z.get("n"):
        return re.sub(r"-[A-C]$", "", z["n"]) if u["t"] not in ("GOOGL", "GOOG", "FOX", "FOXA", "NWS", "NWSA", "BRK.B") else z["n"]
    return u["n"]


def stock_page(lang, u, z, inf, st, peers, d, names):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    t = u["t"]
    path = f"{p}/stock/{t}.html"
    nm = name_of(u, z, zh)
    sec = u["sec"]
    secl = (SEC_ZH.get(sec, sec) if zh else sec) if sec else None
    ind = (z or {}).get("ind") if zh else (u.get("sub") or inf.get("industry"))
    price, mcap = st["price"], inf.get("marketCap")
    pe, fpe = inf.get("trailingPE"), inf.get("forwardPE")
    dy = inf["dividendRate"] / price * 100 if inf.get("dividendRate") and price else None
    tgt, nan = inf.get("targetMeanPrice"), inf.get("numberOfAnalystOpinions")
    up = (tgt / price - 1) * 100 if tgt and price else None
    emp = inf.get("fullTimeEmployees") or (z or {}).get("emp")
    founded = u.get("founded") or (z or {}).get("found")
    hq = u.get("hq") or ", ".join(x for x in (inf.get("city"), inf.get("state") or inf.get("country")) if x)
    idx = [T(zh, "标普 500", "S&P 500") if "sp" in u["idx"] else None, T(zh, "纳斯达克 100", "Nasdaq-100") if "ndx" in u["idx"] else None]
    idx = [x for x in idx if x]
    stale = inf.get("_d") and inf["_d"] < d["today"]

    # ---- paragraph
    if zh:
        s = f"{nm}（{t}）是{'和'.join(idx)} 成分股"
        if secl:
            s += f"，属于{secl}板块" + (f"（{ind}）" if ind else "")
        bits = []
        if hq:
            bits.append(f"总部位于 {hq}")
        if founded and re.match(r"\d{4}", str(founded)):
            bits.append(f"成立于 {str(founded)[:4]} 年")
        if emp:
            bits.append(f"员工约 {emp / 1e4:.1f} 万人" if emp >= 1e4 else f"员工约 {emp:,} 人")
        s += ("，" + "，".join(bits)) if bits else ""
        s += f"。最近收盘价 {price:,.2f} 美元"
        if mcap:
            s += f"，市值约 {money(mcap, True)}"
        if pe:
            s += f"，过去 12 个月市盈率 {pe:.1f} 倍" + (f"、预期市盈率 {fpe:.1f} 倍" if fpe and fpe > 0 else "")
        s += "。"
        if st.get("r1y") is not None:
            s += f"近一年股价{'涨' if st['r1y'] >= 0 else '跌'} {abs(st['r1y']):.1f}%（含分红）"
            if st.get("spy1y") is not None:
                s += f"，同期标普 500 {'涨' if st['spy1y'] >= 0 else '跌'} {abs(st['spy1y']):.1f}%"
            s += "。"
        if tgt and nan:
            s += f"{nan} 位分析师的平均目标价 {tgt:,.2f} 美元，较现价{'高' if up >= 0 else '低'} {abs(up):.1f}%。"
        if dy:
            s += f"按过去一年的派息，股息率约 {dy:.2f}%。"
    else:
        s = f"{nm} ({t}) is in the {' and '.join(idx)}"
        if secl:
            s += f", in the {secl} sector" + (f" ({ind})" if ind else "")
        bits = []
        if hq:
            bits.append(f"headquartered in {hq}")
        if founded and re.match(r"\d{4}", str(founded)):
            bits.append(f"founded in {str(founded)[:4]}")
        if emp:
            bits.append(f"about {emp:,} employees")
        s += (", " + ", ".join(bits)) if bits else ""
        s += f". Last close ${price:,.2f}"
        if mcap:
            s += f", market cap about {money(mcap, False)}"
        if pe:
            s += f", trailing P/E {pe:.1f}" + (f", forward P/E {fpe:.1f}" if fpe and fpe > 0 else "")
        s += ". "
        if st.get("r1y") is not None:
            s += f"Over the past year the stock returned {st['r1y']:+.1f}% with dividends"
            if st.get("spy1y") is not None:
                s += f", against {st['spy1y']:+.1f}% for the S&P 500"
            s += ". "
        if tgt and nan:
            s += f"The average target of {nan} analysts is ${tgt:,.2f}, {abs(up):.1f}% {'above' if up >= 0 else 'below'} the price. "
        if dy:
            s += f"On the last year's dividends it yields about {dy:.2f}%."
    story = s.strip()

    title = T(zh, f"{nm}（{t}）美股股价、市盈率、股息率与分析师目标价 | 珍兴资本",
              f"{nm} ({t}) Stock Price, P/E Ratio, Dividend Yield & Analyst Targets | ZX Capital")
    out = gh.shell(lang, title, story[:155], path, "/stock/list/")
    out = out.replace("</head>", f"<style>{cb.CB_CSS}{cbb.BOND_CSS}{CSS}</style></head>")
    out += '<div class="hx cb us">'
    when = st["end"]
    meta = (T(zh, f'<b>{when} 收盘</b> · Yahoo Finance · 美股收盘后每日更新', f'<b>Close of {when}</b> · Yahoo Finance · updated after each US close')
            + (T(zh, f' · 基本面数据为 {inf["_d"]} 的', f' · fundamentals as of {inf["_d"]}') if stale else ""))
    bc = (f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T(zh, "美股", "US")}</a> <span>/</span> '
          f'<a href="{p}/stock/list/">{T(zh, "全部个股", "All stocks")}</a> <span>/</span> <span>{t}</span>')
    sub = u["n"] if zh else inf.get("longName")
    out += (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{esc(nm)} {t}'
            + (f'<small>{esc(sub)}</small>' if sub and sub != nm else "") + f'</h1><div class="meta">{meta}</div></header>')
    out += (f'<div class="bd-top"><div class="bd-px">${price:,.2f}<span class="{cls(st["chg"])}">{st["chg"]:+.2f}%</span></div></div>')
    chips = [f"<span>{x}</span>" for x in idx]
    if secl:
        chips.append(f'<a href="{p}/stock/list/#s-{re.sub(r"[^a-z]", "", sec.lower())}">{esc(secl)}</a>')
    if ind:
        chips.append(f"<span>{esc(ind)}</span>")
    if u.get("added") and "sp" in u["idx"] and re.match(r"\d{4}-\d\d-\d\d", u["added"]):
        chips.append(f'<span>{T(zh, "纳入标普 500：", "In the S&P 500 since ")}{u["added"]}</span>')
    out += f'<div class="chipz" style="margin-top:12px">{"".join(chips)}</div>'
    mc = money(mcap, zh)
    kp = [(T(zh, "市值", "Market cap"), mc[:-2] if zh and mcap else mc, "美元" if zh and mcap else ""),
          (T(zh, "市盈率 TTM", "P/E (TTM)"), x_(pe), ""),
          (T(zh, "预期市盈率", "Forward P/E"), x_(fpe), ""),
          (T(zh, "股息率", "Dividend yield"), f"{dy:.2f}" if dy else T(zh, "不派息", "None"), "%" if dy else ""),
          (T(zh, "近 1 年", "1 year"), pc(st.get("r1y")), ""),
          (T(zh, "今年以来", "Year to date"), pc(st.get("ytd")), ""),
          (T(zh, "5 年年化", "5-yr annual"), pc(st.get("cagr")), ""),
          (T(zh, "5 年最大回撤", "5-yr worst fall"), pc(st["mdd"], 1, False), ""),
          (T(zh, "市销率", "Price/sales"), x_(inf.get("priceToSalesTrailing12Months")), ""),
          ("Beta", f'{inf["beta"]:.2f}' if inf.get("beta") is not None else "—", "")]
    out += '<div class="kp">' + "".join(f"<div><small>{a}</small><b>{b}</b><em>{c}</em></div>" for a, b, c in kp) + "</div>"
    out += f'<p class="story">{esc(story)}</p>'

    # ---- 52-week range + analysts
    lo, hi = st["lo"], st["hi"]
    span = (hi - lo) or 1
    pos = lambda v: max(0, min(100, (v - lo) / span * 100))
    rng = (f'<div class="rng"><i style="left:{pos(price):.1f}%;background:#f1f5f9"></i>'
           f'<span style="left:0;transform:none">${lo:,.2f}</span><span style="left:100%;transform:translateX(-100%)">${hi:,.2f}</span></div>')
    left = (f'<div><h3 style="font-size:13px;color:#94a3b8;margin-bottom:4px">{T(zh, "52 周区间", "52-week range")}</h3>{rng}'
            f'<p>{T(zh, f"现价在区间的 {pos(price):.0f}% 位置，距 52 周高点 {pc((price / hi - 1) * 100)}；距 5 年内的最高点 {pc(st["now_dd"])}。", f"The price sits {pos(price):.0f}% of the way up the range, {pc((price / hi - 1) * 100)} from the 52-week high and {pc(st["now_dd"])} from the five-year peak.")}'
            f'{T(zh, f" 近一年年化波动率 {st["vol"]:.0f}%。", f" One-year volatility {st["vol"]:.0f}%.")}</p></div>')
    if tgt and nan:
        tl, th_ = inf.get("targetLowPrice") or tgt, inf.get("targetHighPrice") or tgt
        a_lo, a_hi = min(tl, price), max(th_, price)
        sp_ = (a_hi - a_lo) or 1
        ps = lambda v: (v - a_lo) / sp_ * 100
        arng = (f'<div class="rng"><i style="left:{ps(price):.1f}%;background:#f1f5f9"></i><i style="left:{ps(tgt):.1f}%;background:#00dc82"></i>'
                f'<span style="left:0;transform:none">${tl:,.0f}</span><span style="left:100%;transform:translateX(-100%)">${th_:,.0f}</span></div>')
        rec = inf.get("recommendationKey") or "none"
        right = (f'<div><h3 style="font-size:13px;color:#94a3b8;margin-bottom:4px">{T(zh, "分析师目标价", "Analyst targets")}</h3>{arng}'
                 f'<p>{T(zh, f"{nan} 位分析师，平均 <b>${tgt:,.2f}</b>（{pc(up)}），最低 ${tl:,.2f}、最高 ${th_:,.2f}；综合评级：{REC_ZH.get(rec, rec)}。白线是现价，绿线是平均目标价。", f"{nan} analysts, average <b>${tgt:,.2f}</b> ({pc(up)}), low ${tl:,.2f}, high ${th_:,.2f}; consensus: {REC_EN.get(rec, rec)}. White is the price, green the average target.")}</p></div>')
    else:
        right = f'<div><h3 style="font-size:13px;color:#94a3b8">{T(zh, "分析师目标价", "Analyst targets")}</h3><p>{T(zh, "暂无分析师覆盖数据。", "No analyst coverage in the data.")}</p></div>'
    out += f'<section class="cbsec"><h2>{T(zh, "价格位置与分析师预期", "Where the price sits")}</h2><div class="an">{left}{right}</div></section>'

    # ---- chart
    h = st["h"]
    out += (f'<section class="cbsec"><h2>{T(zh, "近 5 年走势", "Five years")}</h2>'
            f'<p class="sub">{T(zh, "周收盘价（已按拆股调整）；下图是含分红的总回报相对标普 500 的比值。", "Weekly close, split-adjusted; below, total return relative to the S&P 500.")}</p>'
            f'<div class="panel chart"><div class="lg2"><span><i style="background:#f1f5f9"></i>{T(zh, "股价", "Price")}</span>'
            + (f'<span><i style="background:#00dc82"></i>{T(zh, "相对标普 500", "Relative to S&P 500")}</span>' if h["r"] else "")
            + f'</div><div class="bc-wrap">{chart(h, zh)}<div class="bc-tip"></div></div></div></section>'
            f'<script type="application/json" id="hd">{json.dumps(h, separators=(",", ":"))}</script>')

    # ---- fundamentals
    def m(v, pct_=True, d_=1):
        return "—" if v is None else (f"{v * 100:.{d_}f}%" if pct_ else v)
    fin = [(T(zh, "营收（TTM）", "Revenue (TTM)"), money(inf.get("totalRevenue"), zh)),
           (T(zh, "营收增长（最近季度同比）", "Revenue growth (latest qtr, y/y)"), m(inf.get("revenueGrowth"))),
           (T(zh, "盈利增长（最近季度同比）", "Earnings growth (latest qtr, y/y)"), m(inf.get("earningsGrowth"))),
           (T(zh, "毛利率", "Gross margin"), m(inf.get("grossMargins"))),
           (T(zh, "营业利润率", "Operating margin"), m(inf.get("operatingMargins"))),
           (T(zh, "净利率", "Net margin"), m(inf.get("profitMargins"))),
           (T(zh, "净资产收益率", "Return on equity"), m(inf.get("returnOnEquity"))),
           (T(zh, "自由现金流（TTM）", "Free cash flow (TTM)"), money(inf.get("freeCashflow"), zh)),
           (T(zh, "每股收益 TTM", "EPS (TTM)"), f'${inf["trailingEps"]:.2f}' if inf.get("trailingEps") is not None else "—"),
           (T(zh, "预期每股收益", "Forward EPS"), f'${inf["forwardEps"]:.2f}' if inf.get("forwardEps") is not None else "—"),
           (T(zh, "市净率", "Price/book"), x_(inf.get("priceToBook"))),
           (T(zh, "负债/权益", "Debt/equity"), f'{inf["debtToEquity"]:.0f}%' if inf.get("debtToEquity") is not None else "—")]
    out += (f'<section class="cbsec"><h2>{T(zh, "财务与估值", "Financials and valuation")}</h2>'
            f'<p class="sub">{T(zh, "过去 12 个月（TTM）或最近一个季度，来自公司财报经 Yahoo Finance 汇总。", "Trailing twelve months or latest quarter, from company filings via Yahoo Finance.")}</p>'
            '<div class="mg">' + "".join(f"<div><small>{a}</small><b>{b}</b></div>" for a, b in fin) + "</div></section>")

    # ---- peers
    if peers:
        rows = ""
        for q in peers:
            qn = names[q["t"]][0 if zh else 1]
            rows += (f'<tr><td class="nm" data-v="{esc(qn)}"><a class="bn" href="{p}/stock/{q["t"]}.html">{esc(qn)}</a><span class="cd">{q["t"]}</span></td>'
                     f'<td data-v="{q["price"]}">${q["price"]:,.2f}</td><td data-v="{q.get("r1y") or ""}" class="{cls(q.get("r1y"))}">{pc(q.get("r1y"))}</td>'
                     f'<td data-v="{q.get("mcap") or ""}">{money(q.get("mcap"), zh)}</td><td data-v="{q.get("pe") or ""}">{x_(q.get("pe"))}</td>'
                     f'<td data-v="{q.get("dy") or ""}">{f"{q["dy"]:.2f}%" if q.get("dy") else "—"}</td></tr>')
        th = "".join(f'<th data-k="{i}" class="{"nm" if i == 0 else ""}">{c}</th>' for i, c in enumerate(
            [T(zh, "公司", "Company"), T(zh, "价格", "Price"), T(zh, "近1年", "1Y"), T(zh, "市值", "Mkt cap"), T(zh, "市盈率", "P/E"), T(zh, "股息率", "Yield")]))
        out += (f'<section class="cbsec"><h2>{T(zh, f"同板块（{secl}）市值相近的公司", f"Similar-sized companies in {secl}")}</h2>'
                f'<div class="cbt"><table id="pe"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div></section>')

    out += (f'<div class="chipz"><a href="{p}/stock/list/">{T(zh, "全部标普 500 / 纳斯达克 100 个股 →", "All S&P 500 / Nasdaq-100 stocks →")}</a>'
            f'<a href="{p}/valuation/">{T(zh, "美股估值看板", "Valuation dashboard")}</a><a href="{p}/us-stock/">{T(zh, "技术面筛选", "Technical screener")}</a>'
            f'<a href="https://finance.yahoo.com/quote/{yahoo(t)}" target="_blank" rel="noopener nofollow">Yahoo Finance ↗</a></div>')
    out += ('<p class="src">' + T(zh,
            "数据来源：股价、财务和分析师目标价来自 Yahoo Finance；标普 500 成分、GICS 板块、总部与纳入日期来自维基百科的标普 500 成分股列表；纳斯达克 100 成分来自纳斯达克官网；中文名称与行业名称来自东方财富。收益率按复权价（含分红再投资）计算。本页由程序每日生成，仅供研究参考，不构成投资建议。",
            "Sources: prices, financials and analyst targets from Yahoo Finance; S&P 500 membership, GICS sector, headquarters and date added from Wikipedia's list of S&P 500 companies; Nasdaq-100 membership from Nasdaq. Returns use adjusted prices with dividends reinvested. Generated daily; for research, not investment advice.")
            + "</p></div>")
    qas = []
    if pe is not None or fpe is not None:
        zp = ([f"市盈率（TTM）为 {x_(pe)} 倍"] if pe is not None else []) + ([f"按分析师预期盈利计算的预期市盈率为 {x_(fpe)} 倍"] if fpe else [])
        ep = ([f"{x_(pe)} times trailing earnings"] if pe is not None else []) + ([f"{x_(fpe)} times forward earnings"] if fpe else [])
        qas.append((T(zh, f"{nm}（{t}）的市盈率是多少？", f"What is the P/E ratio of {nm} ({t})?"),
                    T(zh, f"截至 {when}，{nm}的" + "，".join(zp) + "。", f"As of {when}, {nm} trades at " + " and ".join(ep) + ".")))
    qas.append((T(zh, f"{nm}分红吗？股息率多少？", f"Does {nm} ({t}) pay a dividend?"),
                T(zh, f"按过去一年的分红计算，股息率约 {dy:.2f}%。" if dy else f"{nm}目前不派发现金股息。",
                  f"Yes. On the last year's dividends it yields about {dy:.2f}%." if dy else f"{nm} does not currently pay a cash dividend.")))
    if tgt and nan and up is not None:
        qas.append((T(zh, f"分析师对{nm}的目标价是多少？", f"What is the analyst price target for {nm} ({t})?"),
                    T(zh, f"{nan} 位分析师的平均目标价为 ${tgt:,.2f}，比现价 ${price:,.2f} {'高' if up >= 0 else '低'} {abs(up):.1f}%。",
                      f"The average target of {nan} analysts is ${tgt:,.2f}, {abs(up):.1f}% {'above' if up >= 0 else 'below'} the ${price:,.2f} price.")))
    if st.get("r1y") is not None:
        qas.append((T(zh, f"{nm}近一年涨了多少？", f"How has {nm} ({t}) stock performed over the past year?"),
                    T(zh, f"含分红的总回报近一年为 {pc(st['r1y'])}" + (f"，近 5 年年化 {pc(st['cagr'])}" if st.get("cagr") is not None else "")
                      + f"，5 年内最大回撤 {pc(st['mdd'], 1, False)}。",
                      f"Its total return over the past year is {pc(st['r1y'])}" + (f", {pc(st['cagr'])} a year over five years" if st.get("cagr") is not None else "")
                      + f", with a worst fall of {pc(st['mdd'], 1, False)}.")))
    out = out.replace('<p class="src">', seo.faq_html(qas, T(zh, "常见问题", "Questions")) + '<p class="src">', 1)
    crumbs = [(T(zh, "首页", "Home"), f"{p}/"), (T(zh, "美股", "US"), f"{p}/us/"),
              (T(zh, "全部个股", "All stocks"), f"{p}/stock/list/"), (nm, path)]
    out = gh.close(out, lang, seo.ld({"@type": "Corporation", "name": inf.get("longName") or u["n"], "tickerSymbol": t,
                                      "url": DOMAIN + path, "description": story[:300]}, crumbs, qas, when))
    out = out.replace("</body>", f"<script>{cb.CB_JS}{JS}</script></body>")
    g.page(path.lstrip("/"), out)
    return path


def list_page(lang, rows, d, have):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/stock/list/"
    n = len(rows)
    title = T(zh, f"美股个股大全：标普 500 与纳斯达克 100 全部 {n} 只成分股 | 珍兴资本",
              f"All {n} S&P 500 and Nasdaq-100 stocks: price, P/E, yield, returns | ZX Capital")
    lede = T(zh, f"标普 500 和纳斯达克 100 的全部 {n} 只成分股，每只都有单独页面：股价、市值、市盈率、股息率、近 5 年走势、分析师目标价和同板块对比。点表头排序，可按代码、中英文名称或板块搜索。",
             f"Every one of the {n} S&P 500 and Nasdaq-100 stocks, each with its own page: price, market cap, P/E, yield, five-year chart, analyst targets and sector peers. Click a header to sort; search by ticker, name or sector.")
    out = gh.shell(lang, title, lede, path, "/stock/list/")
    out = out.replace("</head>", f"<style>{cb.CB_CSS}{CSS}</style></head>")
    out += '<div class="hx cb us">'
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a> <span>/</span> <a href="{p}/us/">{T(zh, "美股", "US")}</a> <span>/</span> <span>{T(zh, "全部个股", "All stocks")}</span>'
    out += (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{T(zh, "美股个股大全", "All S&P 500 and Nasdaq-100 stocks")}</h1>'
            f'<p>{esc(lede)}</p><div class="meta"><b>{d["asof"]} {T(zh, "收盘", "close")}</b> · Yahoo Finance · {T(zh, "美股收盘后每日更新", "updated after each US close")}</div></header>')
    secs = {}
    for r in rows:
        secs.setdefault(r["sec"] or "Other", []).append(r)
    chips = "".join(f'<a href="#s-{re.sub(r"[^a-z]", "", s.lower())}">{esc(SEC_ZH.get(s, "其他") if zh else s)} <span class="mut">{len(v)}</span></a>'
                    for s, v in sorted(secs.items(), key=lambda kv: -sum(x.get("mcap") or 0 for x in kv[1])))
    out += f'<div class="chipz">{chips}</div>'
    cols = [T(zh, "公司", "Company"), T(zh, "板块", "Sector"), T(zh, "价格", "Price"), T(zh, "涨跌", "Chg"), T(zh, "近1年", "1Y"),
            T(zh, "今年", "YTD"), T(zh, "市值", "Mkt cap"), T(zh, "市盈率", "P/E"), T(zh, "预期PE", "Fwd P/E"), T(zh, "股息率", "Yield"), T(zh, "指数", "Index")]
    th = "".join(f'<th data-k="{i}" class="{"nm" if i == 0 else ""}">{c}</th>' for i, c in enumerate(cols))
    body = ""
    for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0)):
        nm = r["zh"] if zh else r["en"]
        other = r["en"] if zh else ""
        sl = (SEC_ZH.get(r["sec"], "—") if zh else (r["sec"] or "—"))
        ix = "/".join(x for x in (("S&P" if "sp" in r["idx"] else ""), ("NDX" if "ndx" in r["idx"] else "")) if x)
        body += (f'<tr><td class="nm" data-v="{esc(nm)}"><a class="bn" href="{p}/stock/{r["t"]}.html">{esc(nm)}</a>'
                 f'<span class="cd">{r["t"]}{" · " + esc(other) if other and other != nm else ""}</span></td>'
                 f'<td data-v="{esc(sl)}" class="mut" id="">{esc(sl)}</td><td data-v="{r["price"]}">${r["price"]:,.2f}</td>'
                 f'<td data-v="{r["chg"]:.2f}" class="{cls(r["chg"])}">{r["chg"]:+.2f}%</td>'
                 f'<td data-v="{"" if r.get("r1y") is None else round(r["r1y"], 1)}" class="{cls(r.get("r1y"))}">{pc(r.get("r1y"))}</td>'
                 f'<td data-v="{"" if r.get("ytd") is None else round(r["ytd"], 1)}" class="{cls(r.get("ytd"))}">{pc(r.get("ytd"))}</td>'
                 f'<td data-v="{r.get("mcap") or ""}">{money(r.get("mcap"), zh)}</td>'
                 f'<td data-v="{r.get("pe") or ""}">{x_(r.get("pe"))}</td><td data-v="{r.get("fpe") or ""}">{x_(r.get("fpe"))}</td>'
                 f'<td data-v="{r.get("dy") or ""}">{f"{r["dy"]:.2f}%" if r.get("dy") else "—"}</td><td class="mut" data-v="{ix}">{ix}</td></tr>')
    out += (f'<div class="tool"><input id="usq" type="search" placeholder="{T(zh, "搜索代码、名称或板块", "Search ticker, name or sector")}">'
            f'<span><b id="cbn">{n}</b> {T(zh, "只", "stocks")}</span></div>'
            f'<div class="cbt" style="max-height:none"><table id="all"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')
    # per-sector anchor lists: crawlable links grouped by sector
    out += f'<section class="cbsec"><h2>{T(zh, "按板块", "By sector")}</h2>'
    for s, v in sorted(secs.items(), key=lambda kv: -sum(x.get("mcap") or 0 for x in kv[1])):
        links = " · ".join(f'<a href="{p}/stock/{r["t"]}.html">{esc(r["zh"] if zh else r["en"])}</a>'
                           for r in sorted(v, key=lambda r: -(r.get("mcap") or 0)))
        out += (f'<h3 id="s-{re.sub(r"[^a-z]", "", s.lower())}" style="font-size:15px;color:#e2e8f0;margin:22px 0 8px">'
                f'{esc(SEC_ZH.get(s, "其他") if zh else s)}（{len(v)}）</h3><p style="font-size:13.5px;line-height:2;color:#94a3b8">{links}</p>')
    out += "</section>"
    out += ('<p class="src">' + T(zh, "成分股名单：标普 500 来自维基百科的成分股列表，纳斯达克 100 来自纳斯达克官网；行情和估值来自 Yahoo Finance，收益率含分红再投资。仅供研究参考，不构成投资建议。",
                                  "Membership: S&P 500 from Wikipedia's constituent list, Nasdaq-100 from Nasdaq; prices and valuations from Yahoo Finance, returns with dividends reinvested. For research, not investment advice.") + "</p></div>")
    out = gh.close(out, lang, {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": lede, "url": DOMAIN + path})
    search = """(function(){var q=document.getElementById('usq'),tb=document.querySelector('#all tbody'),n=document.getElementById('cbn');
q.addEventListener('input',function(){var s=q.value.trim().toLowerCase(),c=0;Array.prototype.forEach.call(tb.rows,function(r){
var hit=!s||(r.cells[0].textContent+' '+r.cells[1].textContent).toLowerCase().indexOf(s)>=0;r.style.display=hit?'':'none';if(hit)c++});n.textContent=c});})();"""
    out = out.replace("</body>", f"<script>{cb.CB_JS}{search}</script></body>")
    g.page(path.strip("/") + "/index.html", out)
    return path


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


def main():
    g.OUT = ROOT
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    cache = os.environ.get("US_CACHE")
    if cache and os.path.exists(cache):
        U, Z, INFO, PX = pickle.load(open(cache, "rb"))
    else:
        U = universe(old)
        if len(U) < 450:
            sys.exit(f"universe has {len(U)} names; keeping the old pages")
        tick = [u["t"] for u in U]
        Z = zh_profiles(tick) or old.get("zh", {})
        PX = fetch_prices(tick)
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
    ST = {}
    for u in U:
        if u["t"] in PX:
            ST[u["t"]] = stats(PX[u["t"]], spy)
    # Yahoo's sector for the Nasdaq-100 names that are not in the S&P 500
    for u in U:
        if not u["sec"] and INFO.get(u["t"], {}).get("sector"):
            u["sec"] = YAHOO_SEC.get(INFO[u["t"]]["sector"], INFO[u["t"]]["sector"])
        if not u.get("hq") and INFO.get(u["t"]):
            i = INFO[u["t"]]
            u["hq"] = ", ".join(x for x in (i.get("city"), i.get("state") or i.get("country")) if x) or None
    asof = max(s["end"] for s in ST.values())
    d = {"today": datetime.date.today().isoformat(), "asof": asof}
    names = {u["t"]: (name_of(u, Z.get(u["t"]), True), u["n"]) for u in U}
    rows = []
    for u in U:
        st, inf = ST.get(u["t"]), INFO.get(u["t"], {})
        if not st:
            continue
        rows.append(dict(t=u["t"], zh=names[u["t"]][0], en=u["n"], sec=u["sec"], idx=u["idx"], price=st["price"],
                         chg=st["chg"], r1y=st.get("r1y"), ytd=st.get("ytd"), mcap=inf.get("marketCap"),
                         pe=inf.get("trailingPE"), fpe=inf.get("forwardPE"),
                         dy=inf["dividendRate"] / st["price"] * 100 if inf.get("dividendRate") else None))
    by_sec = {}
    for r in rows:
        by_sec.setdefault(r["sec"], []).append(r)
    have = {x["t"] for x in g.STOCKS} | {"MAR"}
    made = 0
    for u in U:
        t = u["t"]
        if t in have or t not in ST:
            continue
        mine = sorted(by_sec.get(u["sec"], []), key=lambda r: -(r.get("mcap") or 0))
        i = next((k for k, r in enumerate(mine) if r["t"] == t), 0)
        peers = [r for r in mine[max(0, i - 5): i + 6] if r["t"] != t][:10]
        for lang in ("en", "zh"):
            stock_page(lang, u, Z.get(t), INFO.get(t, {}), ST[t], peers, d, names)
        made += 1
    for lang in ("en", "zh"):
        list_page(lang, rows, d, have)
    sitemap([u["t"] for u in U if u["t"] in ST])
    json.dump(dict(fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof,
                   universe=U, zh=Z, info=INFO,
                   rows=[{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]),
              open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(U)} constituents, {len(ST)} with prices, {sum(1 for t in INFO if INFO[t].get('_d') == d['today'])} fresh "
          f"fundamentals, {len(Z)} Chinese names; wrote {made * 2} stock pages + 2 list pages")


if __name__ == "__main__":
    main()
