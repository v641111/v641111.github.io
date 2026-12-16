"""A page for each larger A-share, plus a list: /zh/a-share/stock/<code>.html.

    python scripts/gen_a_stocks.py               # fetch, write pages
    A_CACHE=x.pkl python scripts/gen_a_stocks.py # reuse / save the download

Universe: the 1,000 largest A-shares by total market value, every stock with a
listed convertible bond (data/cb.json), and every stock with a lockup expiry
in the next 90 days. Once a stock has a page it keeps it (the list only
grows) until it stops trading.

Sources, all reachable from outside China (the build runs in GitHub Actions):
  * Eastmoney data centre
      RPT_VALUEANALYSIS_DET  price, market value, PE TTM, PB, PS, industry
                             (whole market in ~12 requests; per stock for the
                             5-year history, only the first time a stock is
                             seen; after that each page carries its own weekly
                             PE/PB history forward and today's value is added)
      RPT_LICO_FN_CPD        results: revenue, profit, growth, ROE, margin,
                             dividend plan and yield (whole market per period)
      RPT_F10_ORG_BASICINFO  company facts: full name, province, listing date,
                             chairman, controlling holder, revenue mix, concepts
                             (no profile prose is copied)
      RPT_LIFT_STAGE         lockup expiries in the next year
  * Tencent fqkline: 5 years of forward-adjusted (qfq) daily closes per stock.

Chinese only, like the rest of /a-share/ (ZH_ONLY in generate_site.py).
"""
import concurrent.futures as cf
import datetime
import html as _html
import json
import os
import pickle
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_a_stocks"]
import gen_home as gh  # noqa: E402
import gen_cb as cb  # noqa: E402
import gen_cb_bonds as cbb  # noqa: E402
import gen_us_stocks as us  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
g, esc = gh.g, gh.esc

DATA = os.path.join(ROOT, "data", "a_stocks.json")
OUTDIR = os.path.join(ROOT, "zh", "a-share", "stock")
DOMAIN = "https://zxcapitalgroup.com"
EM = "https://datacenter-web.eastmoney.com/api/data/v1/get"
UA = {"User-Agent": "Mozilla/5.0 (compatible; ZXCapital research; static site build)",
      "Referer": "https://data.eastmoney.com/"}
TOP_N = 1000
CN = datetime.timezone(datetime.timedelta(hours=8))


T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:6.0f}s] {msg}", flush=True)


def get(url, tries=3, deadline=60, headers=None):
    """JSON from url. A slow server can trickle bytes forever under a plain
    socket timeout, so the whole read also has a deadline."""
    for i in range(tries):
        try:
            t = time.time()
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or UA), timeout=20) as r:
                buf = b""
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    buf += chunk
                    if time.time() - t > deadline:
                        raise TimeoutError("read deadline")
                return json.loads(buf.decode("utf-8", errors="replace"))
        except Exception:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def em(report, filt, cols="ALL", size=500, sort=None):
    """Every page of a data-centre report."""
    out, page = [], 1
    while True:
        q = dict(reportName=report, columns=cols, pageSize=size, pageNumber=page, source="WEB", client="WEB",
                 filter=filt)
        if sort:
            q["sortColumns"], q["sortTypes"] = sort
        res = get(EM + "?" + urllib.parse.urlencode(q, safe="(),'=", quote_via=urllib.parse.quote)).get("result") or {}
        out += res.get("data") or []
        if page >= (res.get("pages") or 1):
            return out
        page += 1


def wan(v):
    """Eastmoney lockup figures are in 万 (shares or yuan)."""
    v = num(v)
    return v * 1e4 if v is not None else None


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


# ---------------------------------------------------------------- fetch
def latest_valuation():
    """Whole-market valuation on the last date that has a full set."""
    for back in range(0, 10):
        d = (datetime.datetime.now(CN).date() - datetime.timedelta(days=back)).isoformat()
        rows = em("RPT_VALUEANALYSIS_DET", f"(TRADE_DATE='{d}')",
                  "SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,BOARD_NAME,TOTAL_MARKET_CAP,NOTLIMITED_MARKETCAP_A,"
                  "CLOSE_PRICE,CHANGE_RATE,PE_TTM,PE_LAR,PB_MRQ,PS_TTM,TRADE_DATE")
        if len(rows) > 4000:
            return d, {r["SECURITY_CODE"]: r for r in rows}
    raise SystemExit("no full valuation day in the last 10 days")


def results(dates):
    out = {}
    for d in dates:
        try:
            rows = em("RPT_LICO_FN_CPD", f"(REPORTDATE='{d}')",
                      "SECURITY_CODE,REPORTDATE,BASIC_EPS,TOTAL_OPERATE_INCOME,PARENT_NETPROFIT,WEIGHTAVG_ROE,YSTZ,SJLTZ,"
                      "BPS,XSMLL,ASSIGNDSCRPT,ZXGXL,DATATYPE,NOTICE_DATE,MGJYXJJE")
        except Exception as e:  # noqa: BLE001
            print(f"  results {d} failed: {str(e)[:60]}")
            continue
        for r in rows:
            out.setdefault(r["SECURITY_CODE"], {})[d] = r
    return out


def report_dates(today):
    """The latest quarter that most companies have published, plus five years-ends."""
    y = today.year
    q = [f"{y}-09-30", f"{y}-06-30", f"{y}-03-31", f"{y - 1}-12-31", f"{y - 1}-09-30"]
    latest = None
    for d in q:
        if d >= today.isoformat():
            continue
        try:
            res = get(EM + "?" + urllib.parse.urlencode(dict(reportName="RPT_LICO_FN_CPD", columns="SECURITY_CODE",
                                                             pageSize=1, source="WEB", client="WEB", filter=f"(REPORTDATE='{d}')"),
                                                        safe="(),'=")).get("result") or {}
            if (res.get("count") or 0) > 4000:
                latest = d
                break
        except Exception:  # noqa: BLE001
            pass
    ends = [f"{y - k}-12-31" for k in range(1, 6)]
    return ([latest] if latest and latest not in ends else []) + ends


def profiles(codes):
    out = {}
    cols = ("SECURITY_CODE,ORG_NAME,ORG_NAME_EN,PROVINCE,LISTING_DATE,FOUND_DATE,TRADE_MARKET,CHAIRMAN,REAL_CONTROLER,"
            "CONTROL_HOLDER,CONTROL_DIRECT_RATIO,STR_CODEH,BOARD_NAME_1LEVEL,BOARD_NAME_2LEVEL,BOARD_NAME_3LEVEL,"
            "BLGAINIAN,INCOME_STRU_NAMENEW,INCOME_STRU_RATIONEW,MAX_DATE,TOTAL_NUM,ACCOUNT_FIRM")
    for i in range(0, len(codes), 100):
        f = "(SECURITY_CODE in (%s))" % ",".join(f'"{c}"' for c in codes[i:i + 100])
        try:
            for r in em("RPT_F10_ORG_BASICINFO", f, cols):
                out[r["SECURITY_CODE"]] = {k: v for k, v in r.items() if v not in (None, "", "--")}
        except Exception as e:  # noqa: BLE001
            print(f"  profiles chunk failed: {str(e)[:60]}")
    return out


def lifts(today):
    end = (today + datetime.timedelta(days=366)).isoformat()
    try:
        rows = em("RPT_LIFT_STAGE", f"(FREE_DATE>='{today.isoformat()}')(FREE_DATE<'{end}')",
                  "SECURITY_CODE,FREE_DATE,CURRENT_FREE_SHARES,LIFT_MARKET_CAP,FREE_SHARES_TYPE,FREE_RATIO,TOTAL_RATIO",
                  sort=("FREE_DATE", 1))
    except Exception as e:  # noqa: BLE001
        print(f"  lockups failed: {str(e)[:60]}")
        return {}
    out = {}
    for r in rows:
        out.setdefault(r["SECURITY_CODE"], []).append(r)
    return out


def tx_symbol(secucode):
    c, m = secucode.split(".")
    return {"SH": "sh", "SZ": "sz", "BJ": "bj"}.get(m, "sz") + c


def prices(secucode, start):
    """Forward-adjusted daily closes since start. newfqkline returns at most
    640 days ending at the given date, so walk back in pieces (the old
    fqkline endpoint now answers 501)."""
    s = tx_symbol(secucode)
    rows, end = {}, ""
    for _ in range(4):
        d = get(f"https://web.ifzq.gtimg.cn/appstock/app/newfqkline/get?param={s},day,{start},{end},640,qfq",
                headers={"User-Agent": "Mozilla/5.0"})
        k = (d.get("data") or {}).get(s) or {}
        got = [r for r in (k.get("qfqday") or k.get("day") or []) if len(r) > 2]
        new = [r for r in got if r[0] not in rows]
        for r in got:
            rows[r[0]] = float(r[2])
        if len(got) < 600 or not new or got[0][0] <= start:
            break
        end = (datetime.date.fromisoformat(got[0][0]) - datetime.timedelta(days=1)).isoformat()
    return sorted((d_, p_) for d_, p_ in rows.items() if d_ >= start)


def val_hist(code, start):
    rows = em("RPT_VALUEANALYSIS_DET", f'(SECURITY_CODE="{code}")(TRADE_DATE>=\'{start}\')',
              "TRADE_DATE,PE_TTM,PB_MRQ", size=1500, sort=("TRADE_DATE", 1))
    return [(r["TRADE_DATE"][:10], num(r["PE_TTM"]), num(r["PB_MRQ"])) for r in rows]


# ---------------------------------------------------------------- series
def wk(d):
    y, w, _ = datetime.date.fromisoformat(d).isocalendar()
    return f"{y}-{w:02d}"


def weekly(pairs):
    """[(date, v...)] -> {week: (last date, v...)}"""
    out = {}
    for row in pairs:
        out[wk(row[0])] = row
    return out


OLD = re.compile(r'<script type="application/json" id="hd">(.*?)</script>', re.S)


def old_hist(code):
    f = os.path.join(OUTDIR, f"{code}.html")
    if not os.path.exists(f):
        return None
    m = OLD.search(open(f, encoding="utf-8").read())
    try:
        return json.loads(_html.unescape(m.group(1))) if m else None
    except ValueError:
        return None


def pctl(xs, v):
    xs = [x for x in xs if x is not None and x > 0]
    if v is None or v <= 0 or len(xs) < 50:
        return None
    return sum(1 for x in xs if x <= v) / len(xs) * 100


def stats(px):
    """px: [(date, qfq close)] daily."""
    if len(px) < 30:
        return None
    end = datetime.date.fromisoformat(px[-1][0])
    last = px[-1][1]

    def back(days=None, since=None):
        lim = since or (end - datetime.timedelta(days=days)).isoformat()
        xs = [p for d, p in px if d >= lim]
        if not xs or (days and px[0][0] > (end - datetime.timedelta(days=days - 10)).isoformat()):
            return None
        return (last / xs[0] - 1) * 100
    yr = [p for d, p in px if d >= (end - datetime.timedelta(days=365)).isoformat()]
    peak, mdd, mdd_d = 0, 0, None
    for d, p in px:
        peak = max(peak, p)
        if p / peak - 1 < mdd:
            mdd, mdd_d = p / peak - 1, d
    yrs = (end - datetime.date.fromisoformat(px[0][0])).days / 365.25
    return dict(r1y=back(365), ytd=back(since=f"{end.year}-01-01"), r1m=back(31),
                cagr=((last / px[0][1]) ** (1 / yrs) - 1) * 100 if yrs > 2 and px[0][1] > 0 else None,
                hi=max(yr), lo=min(yr), mdd=mdd * 100, mdd_d=(mdd_d or "")[:7], now_dd=(last / peak - 1) * 100,
                yrs=yrs, end=px[-1][0])


# ---------------------------------------------------------------- chart
def chart(h):
    W, H1, H2, L, R, T_, GAP, B = 1080, 280, 130, 56, 18, 14, 34, 26
    n = len(h["d"])
    xs = lambda i: L + i / max(n - 1, 1) * (W - L - R)
    ps = [x for x in h["p"] if x is not None]
    lo, hi = min(ps), max(ps)
    pad = (hi - lo) * 0.06 or 1
    lo, hi = lo - pad, hi + pad
    y1 = lambda v: T_ + (1 - (v - lo) / (hi - lo)) * H1
    es = [x for x in h["e"] if x is not None and x > 0]
    top2 = T_ + H1 + GAP
    bottom = top2 + H2 if es else T_ + H1
    o = [f'<svg viewBox="0 0 {W} {bottom + B}" class="bc-svg" role="img" aria-label="股价与市盈率走势">']
    step = cbb.nice((hi - lo) / 5)
    v = (lo // step + 1) * step
    while v < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y1(v):.1f}" y2="{y1(v):.1f}" class="gl"/>'
                 f'<text x="{L - 8}" y="{y1(v) + 4:.1f}" class="tk" text-anchor="end">{v:g}</text>')
        v += step
    if es:
        cap = sorted(es)[int(len(es) * 0.98) - 1] if len(es) > 50 else max(es)
        elo, ehi = 0, cap * 1.08
        y2 = lambda v: top2 + (1 - (min(v, ehi) - elo) / (ehi - elo)) * H2
        st = cbb.nice((ehi - elo) / 3)
        v = st
        while v < ehi:
            o.append(f'<line x1="{L}" x2="{W - R}" y1="{y2(v):.1f}" y2="{y2(v):.1f}" class="gl"/>'
                     f'<text x="{L - 8}" y="{y2(v) + 4:.1f}" class="tk" text-anchor="end">{v:g}</text>')
            v += st
        med = sorted(es)[len(es) // 2]
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y2(med):.1f}" y2="{y2(med):.1f}" class="ax"/>'
                 f'<text x="{W - R - 4}" y="{y2(med) - 6:.1f}" class="tk" text-anchor="end">中位数 {med:.1f}</text>')
        o.append(f'<text x="{L + 6}" y="{top2 - 8}" class="al">市盈率 TTM（倍，亏损期不画）</text>')
        segs, cur = [], []
        for i, v in enumerate(h["e"]):
            if v is None or v <= 0:
                if cur:
                    segs.append(cur)
                cur = []
            else:
                cur.append(f"{xs(i):.1f},{y2(v):.1f}")
        if cur:
            segs.append(cur)
        o += [f'<polyline class="lr" points="{" ".join(s)}"/>' for s in segs if len(s) > 1]
    seen = set()
    for i, d in enumerate(h["d"]):
        if d[:4] not in seen and i > 0 and d[5:7] == "01":
            seen.add(d[:4])
            o.append(f'<line x1="{xs(i):.1f}" x2="{xs(i):.1f}" y1="{T_}" y2="{bottom}" class="gl"/>'
                     f'<text x="{xs(i):.1f}" y="{bottom + 18}" class="tk" text-anchor="middle">{d[:4]}</text>')
    o.append('<polyline class="lp" points="' + " ".join(f"{xs(i):.1f},{y1(v):.1f}" for i, v in enumerate(h["p"]) if v is not None) + '"/>')
    o.append(f'<line class="hx-l" x1="0" x2="0" y1="{T_}" y2="{bottom}" style="display:none"/>')
    o.append(f'<rect class="hit" x="{L}" y="{T_}" width="{W - L - R}" height="{bottom - T_}" fill="transparent"/></svg>')
    return "".join(o)


JS = """
(function(){
var el=document.getElementById('hd');if(!el)return;var h=JSON.parse(el.textContent);
var svg=document.querySelector('.bc-svg'),tip=document.querySelector('.bc-tip'),ln=svg.querySelector('.hx-l'),hit=svg.querySelector('.hit');
var vb=svg.viewBox.baseVal,L=+hit.getAttribute('x'),W=+hit.getAttribute('width'),n=h.d.length;
function f(v,d){return v==null?'-':v.toFixed(d)}
function show(e){var r=svg.getBoundingClientRect(),sx=vb.width/r.width,x=(e.clientX-r.left)*sx;
 var i=Math.round((x-L)/W*(n-1));if(i<0)i=0;if(i>n-1)i=n-1;var px=L+i/(n-1)*W;
 ln.setAttribute('x1',px);ln.setAttribute('x2',px);ln.style.display='';
 tip.innerHTML=h.d[i]+'<br>收盘（前复权） <b>'+f(h.p[i],2)+'</b><br>市盈率 TTM <b>'+(h.e[i]!=null&&h.e[i]<=0?'亏损':f(h.e[i],1))+'</b><br>市净率 <b>'+f(h.b[i],2)+'</b>';
 tip.style.display='block';var left=px/sx+12;if(left+tip.offsetWidth>r.width)left=px/sx-tip.offsetWidth-12;
 tip.style.left=left+'px';tip.style.top='10px';}
hit.addEventListener('mousemove',show);hit.addEventListener('touchstart',function(e){show(e.touches[0])},{passive:true});
hit.addEventListener('mouseleave',function(){tip.style.display='none';ln.style.display='none'});
})();
"""

CSS = """
.as .mix{display:flex;flex-direction:column;gap:8px}
.as .mix div{display:grid;grid-template-columns:200px 1fr 64px;gap:12px;align-items:center;font-size:13.5px;color:#cbd5e1}
.as .mix i{display:block;height:8px;border-radius:4px;background:#00dc82;opacity:.8}
.as .mix b{font-family:'Space Mono',monospace;font-weight:500;color:#e2e8f0;text-align:right}
.as .rt td.up{color:#f04a5a}.as .rt td.dn{color:#16c784}
@media(max-width:700px){.as .mix div{grid-template-columns:120px 1fr 56px}}
"""


_CSS_HREF = None


def css_href():
    """Shared stylesheet for the per-stock pages: one cached file instead of ~40KB inline on 1,500 pages."""
    global _CSS_HREF
    if _CSS_HREF is None:
        import hashlib
        body = cb.CB_CSS + cbb.BOND_CSS + us.CSS + CSS
        os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
        with open(os.path.join(ROOT, "assets", "a-stock.css"), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
        _CSS_HREF = "/assets/a-stock.css?v=" + hashlib.md5(body.encode("utf-8")).hexdigest()[:8]
    return _CSS_HREF



def yi(v):
    if v is None:
        return "—"
    if abs(v) >= 1e12:
        return f"{v / 1e12:.2f} 万亿"
    if abs(v) >= 1e8:
        return f"{v / 1e8:,.0f} 亿" if abs(v) >= 1e10 else f"{v / 1e8:.2f} 亿"
    return f"{v / 1e4:,.0f} 万"


def pc(v, d=1, sign=True):
    return "—" if v is None else (f"{v:+.{d}f}%" if sign else f"{v:.{d}f}%")


def xx(v, d=1):
    return "—" if v is None else ("亏损" if v <= 0 else f"{v:.{d}f}")


def cls(v):
    return "" if v is None else "up" if v > 0 else "dn" if v < 0 else ""


def market_of(secu):
    return {"SH": "上交所", "SZ": "深交所", "BJ": "北交所"}.get(secu.split(".")[-1], "")


def page(c, v, prof, res, lift, bond, st, h, peers, asof, names):
    code, name = c, v["SECURITY_NAME_ABBR"]
    path = f"/zh/a-share/stock/{code}.html"
    price, chg = num(v["CLOSE_PRICE"]), num(v["CHANGE_RATE"])
    mcap, fmc = num(v["TOTAL_MARKET_CAP"]), num(v["NOTLIMITED_MARKETCAP_A"])
    pe, pb, ps = num(v["PE_TTM"]), num(v["PB_MRQ"]), num(v["PS_TTM"])
    ind3 = [prof.get(k) for k in ("BOARD_NAME_1LEVEL", "BOARD_NAME_2LEVEL", "BOARD_NAME_3LEVEL") if prof.get(k)]
    board = prof.get("TRADE_MARKET") or market_of(v["SECUCODE"])
    pe_p = pctl(h["e"], pe) if h else None
    pb_p = pctl(h["b"], pb) if h else None
    rk = sorted(res.items(), reverse=True)  # [(date, row)]
    rk = rk[:1] + [x for x in rk[1:] if x[0].endswith("12-31")]  # latest report + year-ends only
    last = rk[0][1] if rk else None
    dy = num(last.get("ZXGXL")) if last else None
    plan = last.get("ASSIGNDSCRPT") if last else None
    listed = (prof.get("LISTING_DATE") or "")[:10]

    # ---- paragraph
    s = f"{name}（{code}）在{board}上市"
    if listed:
        s += f"（{listed[:4]} 年）"
    if ind3:
        s += f"，属于{'-'.join(ind3)}行业"
    if prof.get("PROVINCE"):
        s += f"，公司在{prof['PROVINCE']}"
    s += f"。最近收盘价 {price:.2f} 元，总市值 {yi(mcap)}元"
    if pe is not None:
        s += (f"，市盈率（TTM）{pe:.1f} 倍" if pe > 0 else "，过去 12 个月亏损、市盈率不适用")
        if pe_p is not None:
            s += f"，处在近 5 年 {pe_p:.0f}% 分位"
    if pb:
        s += f"，市净率 {pb:.2f} 倍" + (f"（近 5 年 {pb_p:.0f}% 分位）" if pb_p is not None else "")
    s += "。"
    if last and num(last.get("TOTAL_OPERATE_INCOME")):
        s += (f"{last.get('DATATYPE') or ''}营收 {yi(num(last['TOTAL_OPERATE_INCOME']))}元"
              + (f"，同比 {pc(num(last.get('YSTZ')))}" if last.get("YSTZ") is not None else "")
              + (f"；归母净利润 {yi(num(last.get('PARENT_NETPROFIT')))}元" if last.get("PARENT_NETPROFIT") is not None else "")
              + (f"，同比 {pc(num(last.get('SJLTZ')))}" if last.get("SJLTZ") is not None else "")
              + (f"；加权 ROE {num(last['WEIGHTAVG_ROE']):.2f}%" if last.get("WEIGHTAVG_ROE") is not None else "") + "。")
    if st and st.get("r1y") is not None:
        s += f"近一年股价（前复权）{'涨' if st['r1y'] >= 0 else '跌'} {abs(st['r1y']):.1f}%。"
    if plan:
        s += f"最近一次分红方案：{plan}" + (f"，股息率约 {dy:.2f}%" if dy else "") + "。"
    if lift:
        x = lift[0]
        s += f"{x['FREE_DATE'][:10]} 有一批限售股解禁，市值约 {yi(wan(x.get('LIFT_MARKET_CAP')))}元。"
    story = s

    title = f"{name}（{code}）市盈率、股息率与估值分位，业绩和分红 | 珍兴资本"
    out = gh.shell("zh", title, story[:155], path, "/a-share/stock/")
    out = re.sub(r'<link rel="alternate" hreflang="(?:en|x-default)"[^>]*>\n?', "", out)
    out = out.replace(f'href="/a-share/stock/{code}.html" class="lbtn"', 'href="/a-share/" class="lbtn"')
    out = out.replace("</head>", f'<link rel="stylesheet" href="{css_href()}"></head>')
    out += '<div class="hx cb us as">'
    bc = ('<a href="/zh/">首页</a> <span>/</span> <a href="/zh/a-share/">A股</a> <span>/</span> '
          f'<a href="/zh/a-share/stock/">A股个股</a> <span>/</span> <span>{esc(name)}</span>')
    sub = prof.get("ORG_NAME")
    out += (f'<header class="hub-h"><div class="bc" style="margin:0">{bc}</div><h1>{esc(name)} {code}'
            + (f"<small>{esc(sub)}</small>" if sub else "") +
            f'</h1><div class="meta"><b>{asof} 收盘</b> · 东方财富数据中心、腾讯行情 · 每个交易日更新</div></header>')
    out += (f'<div class="bd-top"><div class="bd-px">{price:.2f}<span class="{cls(chg)}">{pc(chg, 2)}</span></div></div>')
    chips = [f"<span>{esc(board)}</span>"] + [f"<span>{esc(x)}</span>" for x in ind3]
    if bond:
        chips.append(f'<a href="/zh/cb/{bond["code"]}/">可转债 {esc(bond["name"])} {bond["price"]:.2f}</a>')
    if lift:
        chips.append(f'<a href="/zh/a-share/unlock/">近期解禁 {lift[0]["FREE_DATE"][5:10]}</a>')
    if prof.get("STR_CODEH"):
        chips.append(f"<span>H 股 {esc(prof['STR_CODEH'])}</span>")
    out += f'<div class="chipz" style="margin-top:12px">{"".join(chips)}</div>'
    kp = [("总市值", yi(mcap).replace(" ", ""), "元"), ("流通市值", yi(fmc).replace(" ", ""), "元"),
          ("市盈率 TTM", xx(pe), ""), ("市盈率分位", f"{pe_p:.0f}" if pe_p is not None else "—", "%（近5年）" if pe_p is not None else ""),
          ("市净率", xx(pb, 2), ""), ("股息率", f"{dy:.2f}" if dy else "—", "%" if dy else ""),
          ("近 1 年", pc(st.get("r1y")) if st else "—", ""), ("今年以来", pc(st.get("ytd")) if st else "—", ""),
          ("5 年年化", pc(st.get("cagr")) if st else "—", ""), ("5 年最大回撤", pc(st["mdd"], 1, False) if st else "—", "")]
    out += '<div class="kp">' + "".join(f"<div><small>{a}</small><b>{b}</b><em>{c_}</em></div>" for a, b, c_ in kp) + "</div>"
    out += f'<p class="story">{esc(story)}</p>'

    # ---- valuation position
    if st:
        lo, hi = st["lo"], st["hi"]
        sp = (hi - lo) or 1
        pos = max(0, min(100, (price_q(h, price) - lo) / sp * 100))
        rng = (f'<div class="rng"><i style="left:{pos:.1f}%;background:#f1f5f9"></i>'
               f'<span style="left:0;transform:none">{lo:.2f}</span><span style="left:100%;transform:translateX(-100%)">{hi:.2f}</span></div>')
        left = (f'<div><h3 style="font-size:13px;color:#94a3b8;margin-bottom:4px">52 周区间（前复权）</h3>{rng}'
                f'<p>现价在区间的 {pos:.0f}% 位置；距 5 年内最高点 {pc(st["now_dd"])}，5 年最大回撤 {pc(st["mdd"], 1, False)}（{st["mdd_d"]}）。</p></div>')
    else:
        left = '<div><p>上市时间太短，暂无足够行情数据。</p></div>'
    if pe_p is not None or pb_p is not None:
        bars = ""
        for lab, p_ in (("市盈率 TTM 分位", pe_p), ("市净率分位", pb_p)):
            if p_ is None:
                continue
            col = "#16c784" if p_ < 30 else "#f04a5a" if p_ > 70 else "#f0a050"
            bars += (f'<div style="margin-bottom:14px"><div style="display:flex;justify-content:space-between;font-size:13px;color:#94a3b8">'
                     f'<span>{lab}</span><b style="color:#f1f5f9;font-family:Space Mono,monospace">{p_:.0f}%</b></div>'
                     f'<div class="bar" style="height:6px;border-radius:3px;background:#161d2a;margin-top:6px;position:relative;overflow:hidden">'
                     f'<i style="position:absolute;left:0;top:0;bottom:0;width:{p_:.0f}%;background:{col};border-radius:3px"></i></div></div>')
        right = (f'<div><h3 style="font-size:13px;color:#94a3b8;margin-bottom:12px">估值在近 5 年的位置</h3>{bars}'
                 f'<p>分位 = 近 5 年里有多少周的估值不高于现在。越低越便宜，但盈利下滑时市盈率也会被动抬高，要和业绩一起看。</p></div>')
    else:
        right = '<div><h3 style="font-size:13px;color:#94a3b8">估值在近 5 年的位置</h3><p>历史太短或处于亏损，暂不计算分位。</p></div>'
    out += f'<section class="cbsec"><h2>价格与估值位置</h2><div class="an">{left}{right}</div></section>'

    # ---- chart
    if h and len(h["d"]) > 10:
        out += ('<section class="cbsec"><h2>近 5 年股价与市盈率</h2>'
                '<p class="sub">周收盘价（前复权，已计入分红送转）；下图为市盈率 TTM，虚线是 5 年中位数。</p>'
                '<div class="panel chart"><div class="lg2"><span><i style="background:#f1f5f9"></i>股价（前复权）</span>'
                '<span><i style="background:#f0a050"></i>市盈率 TTM</span></div>'
                f'<div class="bc-wrap">{chart(h)}<div class="bc-tip"></div></div></div></section>'
                f'<script type="application/json" id="hd">{json.dumps(h, separators=(",", ":"))}</script>')

    # ---- results table
    if rk:
        rows = ""
        for d, r in rk:
            rows += (f'<tr><td class="nm">{esc(r.get("DATATYPE") or d)}</td><td>{yi(num(r.get("TOTAL_OPERATE_INCOME")))}</td>'
                     f'<td class="{cls(num(r.get("YSTZ")))}">{pc(num(r.get("YSTZ")))}</td><td>{yi(num(r.get("PARENT_NETPROFIT")))}</td>'
                     f'<td class="{cls(num(r.get("SJLTZ")))}">{pc(num(r.get("SJLTZ")))}</td>'
                     f'<td>{pc(num(r.get("WEIGHTAVG_ROE")), 2, False)}</td><td>{pc(num(r.get("XSMLL")), 1, False)}</td>'
                     f'<td>{"—" if r.get("BASIC_EPS") is None else f"{num(r["BASIC_EPS"]):.2f}"}</td></tr>')
        out += ('<section class="cbsec"><h2>业绩</h2><p class="sub">最新一期报告和近五个年报。季报为年初至报告期末的累计数；增速为同比。</p>'
                '<div class="cbt rt"><table><thead><tr><th class="nm">报告期</th><th>营业总收入</th><th>同比</th><th>归母净利润</th><th>同比</th>'
                f'<th>加权 ROE</th><th>毛利率</th><th>每股收益</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
    # ---- revenue mix
    if prof.get("INCOME_STRU_NAMENEW") and prof.get("INCOME_STRU_RATIONEW"):
        nm_ = [x.strip() for x in re.split(r"[；;]", prof["INCOME_STRU_NAMENEW"])]
        rt_ = [x.strip() for x in re.split(r"[；;]", prof["INCOME_STRU_RATIONEW"])]
        items = []
        for a, b in zip(nm_, rt_):
            try:
                items.append((a, float(b.rstrip("%"))))
            except ValueError:
                pass
        if items:
            mx = max(b for _, b in items) or 1
            out += (f'<section class="cbsec"><h2>收入构成</h2><p class="sub">按产品或业务划分，{esc((prof.get("MAX_DATE") or "")[:10])} 报告期。</p><div class="mix">'
                    + "".join(f'<div><span>{esc(a)}</span><i style="width:{b / mx * 100:.0f}%"></i><b>{b:.1f}%</b></div>' for a, b in items[:8])
                    + "</div></section>")
    # ---- lockups
    if lift:
        rows = "".join(f'<tr><td class="nm">{x["FREE_DATE"][:10]}</td><td>{esc(x.get("FREE_SHARES_TYPE") or "-")}</td>'
                       f'<td>{yi(wan(x.get("CURRENT_FREE_SHARES")))}股</td><td>{yi(wan(x.get("LIFT_MARKET_CAP")))}元</td>'
                       f'<td>{pc(num(x.get("FREE_RATIO")) * 100 if num(x.get("FREE_RATIO")) is not None else None, 1, False)}</td></tr>'
                       for x in lift[:8])
        out += ('<section class="cbsec"><h2>未来一年的限售股解禁</h2><p class="sub">解禁市值按最近收盘价估算。全市场日历见 <a href="/zh/a-share/unlock/" style="color:#00dc82">解禁日历</a>。</p>'
                '<div class="cbt rt"><table><thead><tr><th class="nm">解禁日</th><th>类型</th><th>解禁数量</th><th>解禁市值</th><th>占解禁前流通股</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div></section>')
    # ---- facts
    facts = [("公司全称", prof.get("ORG_NAME")), ("英文名", prof.get("ORG_NAME_EN")), ("上市板块", board),
             ("上市日期", listed or None), ("成立日期", (prof.get("FOUND_DATE") or "")[:10] or None), ("省份", prof.get("PROVINCE")),
             ("董事长", prof.get("CHAIRMAN")), ("实际控制人", prof.get("REAL_CONTROLER")),
             ("控股股东", (prof.get("CONTROL_HOLDER") or "") + (f"（{prof['CONTROL_DIRECT_RATIO']}）" if prof.get("CONTROL_DIRECT_RATIO") else "") or None),
             ("员工人数", f'{prof["TOTAL_NUM"]:,} 人' if isinstance(prof.get("TOTAL_NUM"), (int, float)) else None),
             ("市销率 TTM", xx(ps, 2)), ("东财行业", v.get("BOARD_NAME"))]
    out += ('<section class="cbsec"><h2>公司资料</h2><div class="terms">'
            + "".join(f'<div><span>{a}</span><b>{esc(str(b))}</b></div>' for a, b in facts if b) + "</div>")
    if prof.get("BLGAINIAN"):
        tags = [x for x in prof["BLGAINIAN"].split(",") if x][:16]
        out += '<div class="chipz" style="margin-top:14px">' + "".join(f"<span>{esc(x)}</span>" for x in tags) + "</div>"
    out += "</section>"
    # ---- peers
    if peers:
        rows = ""
        for q in peers:
            rows += (f'<tr><td class="nm" data-v="{esc(q["n"])}"><a class="bn" href="/zh/a-share/stock/{q["c"]}.html">{esc(q["n"])}</a><span class="cd">{q["c"]}</span></td>'
                     f'<td data-v="{q["p"]}">{q["p"]:.2f}</td><td data-v="{q.get("r1y") or ""}" class="{cls(q.get("r1y"))}">{pc(q.get("r1y"))}</td>'
                     f'<td data-v="{q["mc"] or ""}">{yi(q["mc"])}</td><td data-v="{q["pe"] or ""}">{xx(q["pe"])}</td><td data-v="{q["pb"] or ""}">{xx(q["pb"], 2)}</td></tr>')
        th = "".join(f'<th data-k="{i}" class="{"nm" if i == 0 else ""}">{x}</th>' for i, x in enumerate(["公司", "股价", "近1年", "总市值", "市盈率", "市净率"]))
        out += (f'<section class="cbsec"><h2>同行业（{esc(v.get("BOARD_NAME") or "")}）市值相近的公司</h2>'
                f'<div class="cbt"><table><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div></section>')
    # ---- questions people search for, answered from the numbers above
    med = sorted(x for x in h["e"] if x and x > 0)[len([x for x in h["e"] if x and x > 0]) // 2] if h and any(x and x > 0 for x in h["e"]) else None
    qas = []
    if pe is not None:
        a = (f"截至 {asof}，{name}的市盈率（TTM）为 {pe:.1f} 倍" if pe > 0 else f"截至 {asof}，{name}过去 12 个月归母净利润为负，市盈率不适用")
        if pe_p is not None:
            a += f"，处在近 5 年 {pe_p:.0f}% 分位（即近 5 年有 {pe_p:.0f}% 的周估值不高于现在）"
        if med:
            a += f"，5 年中位数约 {med:.1f} 倍"
        if pb:
            a += f"；市净率 {pb:.2f} 倍" + (f"，{pb_p:.0f}% 分位" if pb_p is not None else "")
        qas.append((f"{name}现在的市盈率是多少，历史上算高还是低？", a + "。"))
    if plan or dy:
        qas.append((f"{name}的股息率是多少？最近怎么分红？",
                    (f"按最近的分红和股价计算，股息率约 {dy:.2f}%。" if dy else "") + (f"最近一次分红方案：{plan}。" if plan else "")))
    if last and num(last.get("TOTAL_OPERATE_INCOME")):
        a = f"{last.get('DATATYPE') or ''}营业总收入 {yi(num(last['TOTAL_OPERATE_INCOME']))}元"
        if last.get("YSTZ") is not None:
            a += f"，同比 {pc(num(last.get('YSTZ')))}"
        if last.get("PARENT_NETPROFIT") is not None:
            a += f"；归母净利润 {yi(num(last.get('PARENT_NETPROFIT')))}元"
        if last.get("SJLTZ") is not None:
            a += f"，同比 {pc(num(last.get('SJLTZ')))}"
        qas.append((f"{name}最近的业绩怎么样？", a + "。"))
    if lift:
        x = lift[0]
        a = f"有。最近一批在 {x['FREE_DATE'][:10]} 解禁，类型为{x.get('FREE_SHARES_TYPE') or '限售股'}，按最近收盘价约 {yi(wan(x.get('LIFT_MARKET_CAP')))}元"
        if len(lift) > 1:
            a += f"；未来一年共 {len(lift)} 批"
        qas.append((f"{name}近期有限售股解禁吗？", a + "。"))
    else:
        qas.append((f"{name}近期有限售股解禁吗？", f"按东方财富的解禁数据，{name}未来一年没有限售股解禁安排。"))
    if bond:
        qas.append((f"{name}有可转债吗？", f"有：{bond['name']}（{bond['code']}），最近收盘 {bond['price']:.2f} 元"
                    + (f"，转股溢价率 {bond['prem']:.1f}%" if bond.get("prem") is not None else "") + "。条款、强赎和回售进度见可转债单券页。"))
    if st and st.get("r1y") is not None:
        qas.append((f"{name}近一年涨了多少？", f"按前复权价计算，近一年{'上涨' if st['r1y'] >= 0 else '下跌'} {abs(st['r1y']):.1f}%"
                    + (f"，今年以来 {pc(st['ytd'])}" if st.get("ytd") is not None else "")
                    + (f"；近 5 年年化 {pc(st['cagr'])}，期间最大回撤 {pc(st['mdd'], 1, False)}" if st.get("cagr") is not None else "") + "。"))
    out += seo.faq_html(qas)
    out += ('<div class="chipz"><a href="/zh/a-share/stock/">全部 A股个股 →</a><a href="/zh/a-share/unlock/">解禁日历</a>'
            '<a href="/zh/cb/">可转债</a><a href="/zh/a-share/new-funds/">新发基金</a>'
            f'<a href="https://quote.eastmoney.com/{v["SECUCODE"].split(".")[1].lower()}{code}.html" target="_blank" rel="noopener nofollow">东方财富行情 ↗</a></div>')
    out += ('<p class="src">数据来源：估值（市盈率、市净率、市值）、业绩、分红、公司资料和解禁来自东方财富数据中心；前复权行情来自腾讯证券。'
            '估值分位按近 5 年每周数据计算。本页由程序每个交易日生成，仅供研究参考，不构成投资建议。</p></div>')
    out = gh.close(out, "zh", seo.ld({"@type": "Corporation", "name": prof.get("ORG_NAME") or name, "alternateName": name,
                                      "tickerSymbol": code, "url": DOMAIN + path, "description": story[:300]},
                                     [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("A股个股", "/zh/a-share/stock/"), (name, path)],
                                     qas, asof))
    out = out.replace("</body>", f"<script>{cb.CB_JS}{JS}</script></body>")
    g.page(path.lstrip("/"), out)


def price_q(h, fallback):
    return h["p"][-1] if h and h["p"] and h["p"][-1] else fallback


def list_page(rows, asof):
    path = "/zh/a-share/stock/"
    n = len(rows)
    title = f"A股个股：{n} 只大中盘股的市盈率分位、业绩与股息 | 珍兴资本"
    lede = (f"市值前 {TOP_N} 的 A股，加上有可转债或近期有解禁的公司，共 {n} 只，每只都有单独页面：股价、市盈率和市净率在近 5 年的分位、"
            "最近的业绩与分红、收入构成、解禁安排和同行业对比。点表头排序，可按代码、名称或行业搜索。")
    out = gh.shell("zh", title, lede, path, "/a-share/stock/")
    out = re.sub(r'<link rel="alternate" hreflang="(?:en|x-default)"[^>]*>\n?', "", out)
    out = out.replace('href="/a-share/stock/" class="lbtn"', 'href="/a-share/" class="lbtn"')
    out = out.replace("</head>", f"<style>{cb.CB_CSS}{us.CSS}</style></head>")
    out += '<div class="hx cb us">'
    out += ('<header class="hub-h"><div class="bc" style="margin:0"><a href="/zh/">首页</a> <span>/</span> <a href="/zh/a-share/">A股</a>'
            f' <span>/</span> <span>A股个股</span></div><h1>A股个股</h1><p>{esc(lede)}</p>'
            f'<div class="meta"><b>{asof} 收盘</b> · 东方财富数据中心、腾讯行情 · 每个交易日更新</div></header>')
    try:
        import gen_a_screens as scr
        out += "<!--screens-->" + scr.nav_from_file() + "<!--/screens-->"
        out = out.replace("</head>", f"<style>{scr.CSS}</style></head>", 1)
    except Exception as e:  # noqa: BLE001
        print(f"  screens bar skipped: {str(e)[:60]}")
    cols = ["公司", "行业", "股价", "涨跌", "近1年", "总市值", "市盈率", "PE分位", "市净率", "股息率"]
    th = "".join(f'<th data-k="{i}" class="{"nm" if i == 0 else ""}">{c}</th>' for i, c in enumerate(cols))
    body = ""
    for r in sorted(rows, key=lambda r: -(r["mc"] or 0)):
        body += (f'<tr><td class="nm" data-v="{esc(r["n"])}"><a class="bn" href="/zh/a-share/stock/{r["c"]}.html">{esc(r["n"])}</a><span class="cd">{r["c"]}</span></td>'
                 f'<td class="mut" data-v="{esc(r["ind"] or "")}">{esc(r["ind"] or "—")}</td><td data-v="{r["p"]}">{r["p"]:.2f}</td>'
                 f'<td data-v="{r["chg"] or 0}" class="{cls(r["chg"])}">{pc(r["chg"], 2)}</td>'
                 f'<td data-v="{"" if r.get("r1y") is None else round(r["r1y"], 1)}" class="{cls(r.get("r1y"))}">{pc(r.get("r1y"))}</td>'
                 f'<td data-v="{r["mc"] or ""}">{yi(r["mc"])}</td><td data-v="{r["pe"] if r["pe"] and r["pe"] > 0 else ""}">{xx(r["pe"])}</td>'
                 f'<td data-v="{"" if r.get("pep") is None else round(r["pep"])}">{"—" if r.get("pep") is None else f"{r["pep"]:.0f}%"}</td>'
                 f'<td data-v="{r["pb"] or ""}">{xx(r["pb"], 2)}</td><td data-v="{r.get("dy") or ""}">{f"{r["dy"]:.2f}%" if r.get("dy") else "—"}</td></tr>')
    out += ('<div class="tool"><input id="usq" type="search" placeholder="搜索代码、名称或行业">'
            f'<span><b id="cbn">{n}</b> 只</span></div>'
            f'<div class="cbt" style="max-height:none"><table id="all"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')
    out += ('<p class="src">市盈率分位 = 近 5 年里有多少周的市盈率（TTM）不高于现在，亏损股不计算。数据来自东方财富数据中心与腾讯行情，'
            '仅供研究参考，不构成投资建议。</p></div>')
    out = gh.close(out, "zh", seo.ld({"@type": "CollectionPage", "name": title, "description": lede, "url": DOMAIN + path},
                                     [("首页", "/zh/"), ("A股", "/zh/a-share/"), ("A股个股", path)], (), asof))
    search = """(function(){var q=document.getElementById('usq'),tb=document.querySelector('#all tbody'),n=document.getElementById('cbn');
q.addEventListener('input',function(){var s=q.value.trim().toLowerCase(),c=0;Array.prototype.forEach.call(tb.rows,function(r){
var hit=!s||(r.cells[0].textContent+' '+r.cells[1].textContent).toLowerCase().indexOf(s)>=0;r.style.display=hit?'':'none';if(hit)c++});n.textContent=c});})();"""
    out = out.replace("</body>", f"<script>{cb.CB_JS}{search}</script></body>")
    g.page("zh/a-share/stock/index.html", out)


def sitemap(codes):
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\s*<url><loc>https://zxcapitalgroup\.com/zh/a-share/stock/[^<]*</loc>.*?</url>", "", s)
    add = [f"  <url><loc>{DOMAIN}/zh/a-share/stock/</loc><changefreq>daily</changefreq><priority>0.8</priority></url>"]
    add += [f"  <url><loc>{DOMAIN}/zh/a-share/stock/{c}.html</loc><changefreq>daily</changefreq><priority>0.6</priority></url>"
            for c in sorted(codes)]
    s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)


def main():
    g.OUT = ROOT
    today = datetime.datetime.now(CN).date()
    old = json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else {}
    cache = os.environ.get("A_CACHE")
    if cache and os.path.exists(cache):
        asof, V, R, P, LIFT, PX, VH = pickle.load(open(cache, "rb"))
    else:
        asof, V = latest_valuation()
        log(f"valuation {asof}: {len(V)} stocks")
        cbd = json.load(open(cb.DATA, encoding="utf-8"))
        top = sorted(V.values(), key=lambda r: -(num(r["TOTAL_MARKET_CAP"]) or 0))[:TOP_N]
        LIFT = lifts(today)
        soon = (today + datetime.timedelta(days=90)).isoformat()
        uni = {r["SECURITY_CODE"] for r in top}
        uni |= {b["stock_code"] for b in cbd["bonds"] if b.get("stock_code")}
        uni |= {c for c, xs in LIFT.items() if xs[0]["FREE_DATE"][:10] <= soon}
        uni |= set(old.get("codes", []))
        uni = sorted(c for c in uni if c in V)
        log(f"universe {len(uni)}; lockups for {len(LIFT)} stocks")
        import gen_a_screens as scr  # the screens need this year's interim reports too
        R = results(sorted(set(report_dates(today)) | set(scr.periods(today)), reverse=True))
        log(f"results for {len(R)} stocks")
        P = profiles(uni)
        log(f"profiles {len(P)}")
        start = (today - datetime.timedelta(days=5 * 365 + 10)).isoformat()
        PX, VH = {}, {}
        secu = {c: V[c]["SECUCODE"] for c in uni}

        def one(c):
            try:
                px = prices(secu[c], start)
            except Exception:  # noqa: BLE001
                px = None
            vh = None
            if not old_hist(c):  # first sighting: backfill the valuation history
                try:
                    vh = val_hist(c, start)
                except Exception:  # noqa: BLE001
                    vh = None
            return c, px, vh
        with cf.ThreadPoolExecutor(8) as ex:
            for k, (c, px, vh) in enumerate(ex.map(one, uni), 1):
                if px:
                    PX[c] = px
                if vh:
                    VH[c] = vh
                if k % 100 == 0 or k == len(uni):
                    log(f"prices {k}/{len(uni)} ({len(PX)} ok, {len(VH)} valuation histories)")
        if cache:
            pickle.dump((asof, V, R, P, LIFT, PX, VH), open(cache, "wb"))
    cbd = json.load(open(cb.DATA, encoding="utf-8"))
    bonds = {}
    for b in cbd["bonds"]:
        if b.get("stock_code") and (not b["status"] or b["status"][0] == "waived"):
            bonds.setdefault(b["stock_code"], b)
    uni = sorted(set(PX) | {c for c in old.get("codes", []) if c in V})
    cut = (today - datetime.timedelta(days=5 * 365 + 10)).isoformat()
    H, ST = {}, {}
    for c in uni:
        px = PX.get(c)
        prev = old_hist(c)
        pw = weekly(px) if px else ({wk(d): (d, p) for d, p in zip(prev["d"], prev["p"])} if prev else {})
        if not pw:
            continue
        ev = {}
        if prev:
            for d, e, b in zip(prev["d"], prev["e"], prev["b"]):
                ev[wk(d)] = (e, b)
        for d, e, b in VH.get(c, []):
            ev[wk(d)] = (e, b)
        ev[wk(asof)] = (num(V[c]["PE_TTM"]), num(V[c]["PB_MRQ"]))
        keys = sorted(k for k in pw if pw[k][0] >= cut)
        H[c] = dict(d=[pw[k][0] for k in keys], p=[round(pw[k][1], 2) for k in keys],
                    e=[(round(ev[k][0], 2) if ev.get(k) and ev[k][0] is not None else None) for k in keys],
                    b=[(round(ev[k][1], 3) if ev.get(k) and ev[k][1] is not None else None) for k in keys])
        if px:
            ST[c] = stats(px)
    rows = []
    for c in uni:
        if c not in H:
            continue
        v = V[c]
        h = H[c]
        r = R.get(c, {})
        last = r[max(r)] if r else {}
        rows.append(dict(c=c, n=v["SECURITY_NAME_ABBR"], ind=v.get("BOARD_NAME"), p=num(v["CLOSE_PRICE"]),
                         chg=num(v["CHANGE_RATE"]), mc=num(v["TOTAL_MARKET_CAP"]), pe=num(v["PE_TTM"]), pb=num(v["PB_MRQ"]),
                         r1y=(ST.get(c) or {}).get("r1y"), pep=pctl(h["e"], num(v["PE_TTM"])),
                         dy=num(last.get("ZXGXL")) if last else None))
    by_ind = {}
    for r in rows:
        by_ind.setdefault(r["ind"], []).append(r)
    names = {r["c"]: r["n"] for r in rows}
    for r in rows:
        c = r["c"]
        mine = sorted(by_ind.get(r["ind"], []), key=lambda x: -(x["mc"] or 0))
        i = next((k for k, x in enumerate(mine) if x["c"] == c), 0)
        peers = [x for x in mine[max(0, i - 5): i + 6] if x["c"] != c][:10]
        page(c, V[c], P.get(c) or (old.get("prof") or {}).get(c, {}), R.get(c, {}), LIFT.get(c, []),
             bonds.get(c), ST.get(c), H[c], peers, asof, names)
    try:  # classic screens (/zh/a-share/stock/<key>.html) from the same downloads
        import gen_a_screens as scr
        scr.run(asof, V, R, [r["c"] for r in rows], today)
    except Exception as e:  # noqa: BLE001
        print(f"::warning::A-share screens not refreshed: {str(e)[:120]}")
    list_page(rows, asof)
    keep = {r["c"] for r in rows}
    gone = 0
    for f in os.listdir(OUTDIR):
        if re.fullmatch(r"\d{6}\.html", f) and f[:6] not in keep and f[:6] not in V:
            os.remove(os.path.join(OUTDIR, f))  # delisted: no longer in the valuation report
            gone += 1
    sitemap(keep | {f[:6] for f in os.listdir(OUTDIR) if re.fullmatch(r"\d{6}\.html", f)})
    json.dump(dict(fetched_utc=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), asof=asof,
                   codes=sorted(keep), names={r["c"]: r["n"] for r in rows}, prof={c: P[c] for c in keep if c in P}),
              open(DATA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(rows)} A-share pages (asof {asof}; {len(PX)} with prices, {len(VH)} valuation backfills, "
          f"{len(P)} profiles, {len(R)} with results); removed {gone}")


if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)
    main()
