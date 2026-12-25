"""One page per listed convertible bond: /zh/cb/<code>/, built daily after gen_cb.py.

    python scripts/gen_cb_bonds.py            # fetch terms + history, write pages
    python scripts/gen_cb_bonds.py --offline  # no network: reuse each page's own history

Quotes, premium, YTM and status come from data/cb.json (written by gen_cb.py a
step earlier). On top of that this script reads, from Eastmoney's data centre:

  * the bond terms (RPT_BOND_CB_LIST): initial conversion price, the call and
    put clauses, coupons, dates and the rating agency;
  * the daily history of every bond (RPTA_WEB_KZZ_LS): close, conversion
    value, pure-bond value and premium since listing.

Each page keeps its own (thinned) history in a JSON block, so if one bond's
history request fails the chart is carried over from yesterday's page instead
of disappearing. Pages of bonds that have left the list are deleted, and the
sitemap is rewritten to match.

Chinese only, like the rest of the convertible section (see ZH_ONLY in
generate_site.py).
"""
import concurrent.futures as cf
import datetime
import html as _html
import json
import os
import re
import shutil
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_cb_bonds"]
import gen_cb as cb  # noqa: E402
import zx_ui as zui  # noqa: E402
import seo  # noqa: E402
sys.argv = _argv
gh, g, esc = cb.gh, cb.g, cb.esc

UA = {"User-Agent": "Mozilla/5.0 (compatible; ZXCapital research; static site build)"}
TERMS = ("https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_BOND_CB_LIST"
         "&columns=SECURITY_CODE,INITIAL_TRANSFER_PRICE,REDEEM_CLAUSE,RESALE_CLAUSE,INTEREST_RATE_EXPLAIN,"
         "VALUE_DATE,LISTING_DATE,TRANSFER_END_DATE,PARTY_NAME,DELIST_DATE,ISSUE_YEAR"
         "&pageSize=500&pageNumber={}&sortColumns=PUBLIC_START_DATE&sortTypes=-1&source=WEB&client=WEB")
HIST = ("https://datacenter.eastmoney.com/api/data/get?type=RPTA_WEB_KZZ_LS"
        "&sty=DATE,FCLOSE,SWAPVALUE,SWAPOR,PUREBONDVALUE&source=WEB&p=1&ps=3000&sr=1&st=date"
        "&filter=(zcode=%22{}%22)")
OUTDIR = os.path.join(ROOT, "zh", "cb")
DOMAIN = "https://zxcapitalgroup.com"
CNUM = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001 - any network hiccup: retry, then give up
            if i == tries - 1:
                raise
            time.sleep(1.5 * (i + 1))


def fetch_terms():
    out = {}
    for page in range(1, 8):
        res = (get(TERMS.format(page)).get("result") or {})
        for r in res.get("data") or []:
            out.setdefault(r["SECURITY_CODE"], r)
        if page >= (res.get("pages") or 1):
            break
    return out


def fetch_hist(code):
    rows = (get(HIST.format(code)).get("result") or {}).get("data") or []
    d, p, v, b, r = [], [], [], [], []
    for x in rows:
        if x.get("FCLOSE") is None or x.get("SWAPVALUE") is None:
            continue
        d.append(x["DATE"][:10])
        p.append(round(x["FCLOSE"], 3))
        v.append(round(x["SWAPVALUE"], 2))
        b.append(round(x["PUREBONDVALUE"], 2) if x.get("PUREBONDVALUE") is not None else None)
        r.append(round(x["SWAPOR"], 2) if x.get("SWAPOR") is not None else None)
    return thin({"d": d, "p": p, "v": v, "b": b, "r": r}) if d else None


def thin(h, recent=260, step=5):
    """Every day for the last year, every fifth day before that."""
    n = len(h["d"])
    if n <= recent + 60:
        return h
    keep = [i for i in range(0, n - recent) if (n - recent - 1 - i) % step == 0] + list(range(n - recent, n))
    return {k: [h[k][i] for i in keep] for k in h}


OLD = re.compile(r'<script type="application/json" id="hd">(.*?)</script>', re.S)


def old_hist(code):
    f = os.path.join(OUTDIR, code, "index.html")
    if not os.path.exists(f):
        return None
    m = OLD.search(open(f, encoding="utf-8").read())
    try:
        return json.loads(_html.unescape(m.group(1))) if m else None
    except ValueError:
        return None


# ---------------------------------------------------------------- clauses
def cn_int(s):
    if s.isdigit():
        return int(s)
    if s in CNUM:
        return CNUM[s]
    m = re.fullmatch(r"([一二两三四五六七八九]?)十([一二三四五六七八九]?)", s)
    if m:
        return (CNUM.get(m.group(1), 1) if m.group(1) else 1) * 10 + (CNUM.get(m.group(2), 0) if m.group(2) else 0)
    return None


def call_rule(text):
    m = re.search(r"连续\s*([0-9一二三四五六七八九十两]+)\s*个?交易日(?:中|内)?\s*至少(?:有)?\s*([0-9一二三四五六七八九十两]+)\s*个?交易日"
                  r"[^。;；]*?(?<![\d.])(\d{3})(?:\.\d+)?\s*%", text or "")
    if not m:
        return None
    a, b = cn_int(m.group(1)), cn_int(m.group(2))
    return (a, b, int(m.group(3))) if a and b else None


def put_rule(text):
    t = text or ""
    y = re.search(r"最后\s*([一二两三四五0-9])\s*个?计息年度", t)
    m = re.search(r"连续\s*([0-9一二三四五六七八九十两]+)\s*个?交易日[^。;；]*?低于[^。;；]*?(?<![\d.])(\d{2})(?:\.\d+)?\s*%", t)
    if not m:
        return None
    return (cn_int(y.group(1)) if y else None, cn_int(m.group(1)), int(m.group(2)))


def years_before(iso, n):
    d = datetime.date.fromisoformat(iso)
    try:
        return d.replace(year=d.year - n)
    except ValueError:
        return d.replace(year=d.year - n, day=28)


# ---------------------------------------------------------------- chart
def chart(h):
    """Static SVG (works without JS); the hover readout is added by BOND_JS."""
    W, H1, H2, L, R, T, GAP, B = 1080, 300, 120, 52, 18, 14, 34, 26
    n = len(h["d"])
    xs = lambda i: L + (i / max(n - 1, 1)) * (W - L - R)
    vals = [x for k in ("p", "v", "b") for x in h[k] if x is not None]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.06 or 5
    lo, hi = lo - pad, hi + pad
    y1 = lambda v: T + (1 - (v - lo) / (hi - lo)) * H1
    pr = [x for x in h["r"] if x is not None] or [0]
    rlo, rhi = min(min(pr), 0), max(max(pr), 5)
    rpad = (rhi - rlo) * 0.08
    rlo, rhi = rlo - rpad, rhi + rpad
    top2 = T + H1 + GAP
    y2 = lambda v: top2 + (1 - (v - rlo) / (rhi - rlo)) * H2
    total = top2 + H2 + B

    def line(key, yf, cls):
        pts, segs = [], []
        for i, v in enumerate(h[key]):
            if v is None:
                if pts:
                    segs.append(pts)
                pts = []
                continue
            pts.append(f"{xs(i):.1f},{yf(v):.1f}")
        if pts:
            segs.append(pts)
        return "".join(f'<polyline class="{cls}" points="{" ".join(s)}"/>' for s in segs)

    o = [f'<svg viewBox="0 0 {W} {total}" class="bc-svg" role="img" aria-label="转债价格、转股价值与溢价率走势">']
    step = nice((hi - lo) / 5)
    v = (lo // step + 1) * step
    while v < hi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y1(v):.1f}" y2="{y1(v):.1f}" class="{"ax" if abs(v - 100) < 1e-9 else "gl"}"/>'
                 f'<text x="{L - 8}" y="{y1(v) + 4:.1f}" class="tk" text-anchor="end">{v:g}</text>')
        v += step
    rstep = nice((rhi - rlo) / 3)
    v = (rlo // rstep + 1) * rstep
    while v < rhi:
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{y2(v):.1f}" y2="{y2(v):.1f}" class="{"ax" if abs(v) < 1e-9 else "gl"}"/>'
                 f'<text x="{L - 8}" y="{y2(v) + 4:.1f}" class="tk" text-anchor="end">{v:g}%</text>')
        v += rstep
    # x ticks: each January, or each quarter for short histories
    span = (datetime.date.fromisoformat(h["d"][-1]) - datetime.date.fromisoformat(h["d"][0])).days
    seen = set()
    for i, d in enumerate(h["d"]):
        key = d[:4] if span > 600 else d[:7] if d[5:7] in ("01", "04", "07", "10") else None
        if key and key not in seen and i > 0:
            seen.add(key)
            lab = d[:4] if span > 600 else d[:7]
            o.append(f'<line x1="{xs(i):.1f}" x2="{xs(i):.1f}" y1="{T}" y2="{top2 + H2}" class="gl"/>'
                     f'<text x="{xs(i):.1f}" y="{top2 + H2 + 18}" class="tk" text-anchor="middle">{lab}</text>')
    o.append(f'<text x="{L + 6}" y="{top2 - 8}" class="al">转股溢价率</text>')
    o.append(line("b", y1, "lb") + line("v", y1, "lv") + line("p", y1, "lp") + line("r", y2, "lr"))
    o.append(f'<line class="hx-l" x1="0" x2="0" y1="{T}" y2="{top2 + H2}" style="display:none"/>')
    o.append(f'<rect class="hit" x="{L}" y="{T}" width="{W - L - R}" height="{top2 + H2 - T}" fill="transparent"/>')
    o.append("</svg>")
    return "".join(o)


def nice(x):
    import math
    if x <= 0:
        return 1
    e = 10 ** math.floor(math.log10(x))
    for m in (1, 2, 2.5, 5, 10):
        if x <= m * e:
            return m * e
    return 10 * e


BOND_CSS = """
.bd-top{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;flex-wrap:wrap}
.bd-px{font-family:'Space Mono',monospace;font-size:40px;font-weight:700;color:#f1f5f9;letter-spacing:-.03em}
.bd-px span{font-size:16px;margin-left:10px}
.bd-tags{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.bd-tags a,.bd-tags span{font-size:12.5px;padding:5px 11px;border-radius:8px;border:1px solid #1c2433;background:#0e131b;color:#cbd5e1}
.bd-tags a:hover{border-color:#334155;color:#fff}
.alert{border:1px solid rgba(240,160,80,.45);background:rgba(240,160,80,.08);color:#f6c38b;border-radius:12px;padding:14px 18px;font-size:14px;line-height:1.8;margin:0 0 20px}
.alert b{color:#ffd7a8}
.story{font-size:15px;color:#cbd5e1;line-height:1.95;margin:0 0 22px}
.prog{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.prog>div{border:1px solid #161d2a;border-radius:14px;padding:16px 18px;background:#0b0f16}
.prog h3{font-size:13px;color:#94a3b8;font-weight:600;margin-bottom:10px}
.prog .big{font-family:'Space Mono',monospace;font-size:22px;color:#f1f5f9;font-weight:700}
.prog .bar{height:6px;border-radius:3px;background:#161d2a;margin:10px 0 8px;position:relative;overflow:hidden}
.prog .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:3px;background:#00dc82}
.prog .bar.w i{background:#f0a050}.prog .bar.r i{background:#f43f5e}
.prog p{font-size:12.5px;color:#64748b;line-height:1.7}
.bc-wrap{position:relative}
.bc-svg{width:100%;height:auto;display:block}
.bc-svg .gl{stroke:#161d2a;stroke-width:1}.bc-svg .ax{stroke:#334155;stroke-width:1.2;stroke-dasharray:3 3}
.bc-svg .tk{fill:#64748b;font-size:11px;font-family:'Space Mono',monospace}.bc-svg .al{fill:#64748b;font-size:12px}
.bc-svg polyline{fill:none;stroke-width:1.8;stroke-linejoin:round}
.bc-svg .lp{stroke:#f1f5f9}.bc-svg .lv{stroke:#00dc82}.bc-svg .lb{stroke:#64748b;stroke-dasharray:4 3;stroke-width:1.4}.bc-svg .lr{stroke:#f0a050}
.bc-svg .hx-l{stroke:#475569;stroke-width:1}
.bc-tip{position:absolute;pointer-events:none;background:#0e131b;border:1px solid #2a3446;border-radius:10px;padding:9px 12px;font-size:12.5px;color:#cbd5e1;line-height:1.7;white-space:nowrap;display:none;z-index:5}
.bc-tip b{color:#f1f5f9;font-family:'Space Mono',monospace}
.lg2{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:#94a3b8;margin:0 0 8px 4px}
.lg2 i{display:inline-block;width:14px;height:2px;margin-right:6px;vertical-align:3px}
.terms{display:grid;grid-template-columns:repeat(2,1fr);gap:0;border:1px solid #161d2a;border-radius:14px;overflow:hidden;background:#0b0f16}
.terms div{display:flex;justify-content:space-between;gap:16px;padding:11px 18px;box-shadow:inset 0 -1px 0 #161d2a;font-size:13.5px}
.terms span{color:#64748b}.terms b{color:#e2e8f0;font-weight:500;text-align:right}
details.cl{border:1px solid #161d2a;border-radius:12px;background:#0b0f16;margin-top:10px}
details.cl summary{cursor:pointer;padding:12px 18px;font-size:13.5px;color:#cbd5e1}
details.cl p{padding:0 18px 16px;font-size:13px;color:#94a3b8;line-height:1.9}
@media(max-width:900px){.prog{grid-template-columns:1fr}.terms{grid-template-columns:1fr}.bd-px{font-size:32px}}
"""

BOND_JS = """
(function(){
var el=document.getElementById('hd');if(!el)return;var h=JSON.parse(el.textContent);
var svg=document.querySelector('.bc-svg'),tip=document.querySelector('.bc-tip'),ln=svg.querySelector('.hx-l'),hit=svg.querySelector('.hit');
var vb=svg.viewBox.baseVal,L=+hit.getAttribute('x'),W=+hit.getAttribute('width'),n=h.d.length;
function f(v,d){return v==null?'-':v.toFixed(d)}
function show(e){var r=svg.getBoundingClientRect(),sx=vb.width/r.width,x=(e.clientX-r.left)*sx;
 var i=Math.round((x-L)/W*(n-1));if(i<0)i=0;if(i>n-1)i=n-1;var px=L+i/(n-1)*W;
 ln.setAttribute('x1',px);ln.setAttribute('x2',px);ln.style.display='';
 tip.innerHTML=h.d[i]+'<br>价格 <b>'+f(h.p[i],2)+'</b><br>转股价值 <b>'+f(h.v[i],2)+'</b><br>纯债价值 <b>'+f(h.b[i],2)+'</b><br>溢价率 <b>'+f(h.r[i],1)+'%</b>';
 tip.style.display='block';var left=px/sx+12;if(left+tip.offsetWidth>r.width)left=px/sx-tip.offsetWidth-12;
 tip.style.left=left+'px';tip.style.top='10px';}
hit.addEventListener('mousemove',show);hit.addEventListener('touchstart',function(e){show(e.touches[0])},{passive:true});
hit.addEventListener('mouseleave',function(){tip.style.display='none';ln.style.display='none'});
})();
"""


def mkt(code):
    return "sh" if code.startswith("11") else "sz"


def smkt(code):
    return "sh" if (code or "").startswith(("6", "9")) else "sz"


def pct(a, b):
    return (a / b - 1) * 100 if a and b else None


def bar(frac, cls=""):
    frac = max(0.0, min(1.0, frac))
    return f'<div class="bar {cls}"><i style="width:{frac * 100:.0f}%"></i></div>'


def page(b, t, h, today, d, res, by_dl, rank_dl):
    code, name = b["code"], b["name"]
    path = f"/zh/cb/{code}/"
    tdy = today.isoformat()
    init = cb.num(t.get("INITIAL_TRANSFER_PRICE")) if t else None
    crule = call_rule(t.get("REDEEM_CLAUSE")) if t else None
    prule = put_rule(t.get("RESALE_CLAUSE")) if t else None
    put_from = (years_before(b["expire"], prule[0]).isoformat()
                if prule and prule[0] and b["expire"] else None)
    in_conv = not b["conv_start"] or b["conv_start"] <= tdy
    st = b["status"]
    call_gap = pct(b["call_trig"], b["sp"])   # how far the stock must rise
    put_gap = pct(b["sp"], b["put_trig"])     # how far above the put line it is
    chg_conv = pct(b["conv"], init) if init and b["conv"] else None

    # ------------------------------------------------ story (plain sentences)
    s = [f'{name}（{code}）最近一个交易日收于 {b["price"]:.3f} 元']
    if b["chg"] is not None:
        s[-1] += f'，{"涨" if b["chg"] > 0 else "跌" if b["chg"] < 0 else "平"} {abs(b["chg"]):.2f}%'
    if b["value"] is not None and b["prem"] is not None:
        s.append(f'转股价值 {b["value"]:.2f}，转股溢价率 {b["prem"]:.2f}%')
    if b["sp"] and b["conv"]:
        s.append(f'正股{b["stock"]}收于 {b["sp"]:.2f} 元，是转股价 {b["conv"]:.2f} 元的 {b["ratio"]:.0f}%')
    story = "，".join(s) + "。"
    if b["ytm"] is not None:
        story += (f'按现价买入持有到 {b["expire"]} 到期，税前年化收益率约 {b["ytm"]:.2f}%'
                  + ("（为负，说明到期拿回的钱比现价少）" if b["ytm"] < 0 else "") + "。")
    if st and st[0] == "called":
        story += "公司已公告强制赎回，见上方提示。"
    elif call_gap is not None and in_conv and call_gap > 60:
        story += f'正股离强赎触发价 {b["call_trig"]:.2f} 元还很远。'
    elif call_gap is not None and in_conv:
        story += (f'正股已在强赎触发价 {b["call_trig"]:.2f} 元上方，' if call_gap <= 0 else
                  f'正股再涨 {call_gap:.1f}% 达到强赎触发价 {b["call_trig"]:.2f} 元，') + \
                 ("但最近已公告不强赎。" if st and st[0] == "waived" else
                  "满足天数条件后公司可以选择强赎。" if call_gap <= 0 else "之后还要满足天数条件。")
    if put_gap is not None and put_gap <= 0 and prule and put_from and put_from <= tdy:
        story += (f'正股已低于回售触发价 {b["put_trig"]:.2f} 元，且已进入回售期：连续 {prule[1]} 个交易日都低于触发价后，'
                  '持有人可以按面值加当期利息回售一次，公司也常在此前下修转股价来避免回售。')
    elif put_gap is not None and put_gap <= 0 and put_from:
        story += f'正股已低于回售触发价 {b["put_trig"]:.2f} 元，但回售期 {put_from} 才开始。'
    story += f'评级 {b["rating"]}，剩余 {b["years"]:.2f} 年。' if b["years"] is not None else ""

    # ------------------------------------------------ alert
    alert = ""
    if st and st[0] == "called":
        alert = (f'<div class="alert"><b>已公告强制赎回</b>'
                 f'{"，赎回登记日 " + st[1] if st[1] else ""}{"，赎回价 " + f"{st[2]:.3f}" + " 元" if st[2] else ""}。'
                 f'登记日之后仍未卖出或转股的部分会按赎回价被收回'
                 + (f'：按现价 {b["price"]:.2f} 元买入、等到被赎回，每张将损失约 {(1 - st[2] / b["price"]) * 100:.1f}%' if st[2] and b["price"] > st[2] else "")
                 + '。最后交易日和最后转股日以公司公告为准。</div>')
    elif st and st[0] == "maturing":
        alert = (f'<div class="alert"><b>临近到期</b>{"，到期登记日 " + st[1] if st[1] else ""}'
                 f'{"，到期赎回价 " + f"{st[2]:.3f}" + " 元" if st[2] else ""}。</div>')

    # ------------------------------------------------ three progress cards
    cards = []
    # call
    if st and st[0] == "called":
        cb_txt, cb_big, cb_bar = "已公告强赎", "已触发", bar(1, "w")
    elif not in_conv:
        cb_txt, cb_big, cb_bar = f'转股期 {b["conv_start"]} 开始，之前不计算强赎天数。', "未进入转股期", bar(0)
    elif call_gap is None:
        cb_txt, cb_big, cb_bar = "缺少触发价数据。", "-", bar(0)
    else:
        cb_big = "已在触发价上方" if call_gap <= 0 else f"还差 {call_gap:.1f}%"
        cb_txt = (f'触发价 {b["call_trig"]:.2f} 元（转股价 × {crule[2] if crule else 130}%）。'
                  + (f'条件：连续 {crule[0]} 个交易日中至少 {crule[1]} 天收盘价不低于触发价。' if crule else "")
                  + (f' {st[1]} 公告过不强赎。' if st and st[0] == "waived" else ""))
        cb_bar = bar((b["sp"] / b["call_trig"]) if b["call_trig"] else 0, "w" if call_gap <= 0 else "")
    cards.append(f'<div><h3>强赎进度</h3><div class="big">{cb_big}</div>{cb_bar}<p>{esc(cb_txt)}</p></div>')
    # reset (downward revision)
    r = b["ratio"]
    if r is None:
        rs_big, rs_txt, rs_bar = "-", "缺少数据。", bar(0)
    else:
        rs_big = f"正股/转股价 {r:.0f}%"
        rs_txt = ("低于 85%，处在常见的下修条款触发区间；是否下修由董事会提议、股东大会表决，以公告为准。"
                  if r < 85 else "高于 85%，一般不满足下修条款。")
        rs_bar = bar(r / 130, "w" if r < 85 else "")
    if chg_conv is not None and abs(chg_conv) >= 0.5:
        rs_txt += f' 转股价已从初始 {init:.2f} 元调整为 {b["conv"]:.2f} 元（{chg_conv:+.1f}%，含下修和分红、送转等调整）。'
    elif init:
        rs_txt += f' 转股价与初始 {init:.2f} 元相同或仅有小幅除息调整。'
    cards.append(f'<div><h3>下修观察</h3><div class="big">{rs_big}</div>{rs_bar}<p>{esc(rs_txt)}</p></div>')
    # put
    if t and t.get("RESALE_CLAUSE") and not prule:
        pu_big, pu_txt, pu_bar = "无有条件回售", "条款里没有“股价跌破转股价一定比例即可回售”的约定，只在募集资金用途变更时可回售一次。", bar(0)
    elif put_gap is None:
        pu_big, pu_txt, pu_bar = "-", "缺少回售触发价数据。", bar(0)
    else:
        pu_big = f"高于回售线 {put_gap:.1f}%" if put_gap > 0 else "低于回售线"
        when = ("" if not put_from else
                (f"已进入回售期（{put_from} 起）。" if put_from <= tdy else f"回售期 {put_from} 起。"))
        pu_txt = (f'回售触发价 {b["put_trig"]:.2f} 元（转股价 × {prule[2] if prule else 70}%）。'
                  + (f'条件：连续 {prule[1]} 个交易日收盘价低于触发价。' if prule and prule[1] else "") + when)
        pu_bar = bar(1 - min(max(put_gap, 0), 100) / 100, "r" if put_gap <= 10 else "")
    cards.append(f'<div><h3>回售观察</h3><div class="big">{pu_big}</div>{pu_bar}<p>{esc(pu_txt)}</p></div>')

    # ------------------------------------------------ screens it is in
    names = {k: z for k, z, *_ in cb.STRATS}
    member = [k for k, rows in res.items() if any(x["code"] == code for x in rows)]
    tags = [f'<a href="/zh/cb/{k}.html">入选：{names[k]}</a>' for k in member]
    if rank_dl:
        tags.append(f'<span>双低排名 {rank_dl} / {len(by_dl)}</span>')
    tags.append(f'<a href="https://quote.eastmoney.com/bond/{mkt(code)}{code}.html" target="_blank" rel="noopener">东方财富行情 ↗</a>')
    if b["stock_code"] and os.path.exists(os.path.join(ROOT, "zh", "a-share", "stock", f'{b["stock_code"]}.html')):
        tags.append(f'<a href="/zh/a-share/stock/{b["stock_code"]}.html">正股页：{esc(b["stock"] or "")}</a>')
    if b["stock_code"]:
        tags.append(f'<a href="https://quote.eastmoney.com/{smkt(b["stock_code"])}{b["stock_code"]}.html" target="_blank" rel="noopener">正股 {esc(b["stock"] or "")} ↗</a>')

    # ------------------------------------------------ neighbours by double-low
    near = ""
    if rank_dl:
        i = rank_dl - 1
        pick = [x for x in by_dl[max(0, i - 4): i + 5] if x["code"] != code][:8]
        if pick:
            near = (f'<section class="cbsec"><h2>双低值相近的转债</h2>'
                    f'<p class="sub">按双低值排序，排在{esc(name)}前后的几只。</p>'
                    + cb.table(pick, ["name", "price", "prem", "dl", "ytm", "years", "rating"], True, "nb") + "</section>")

    # ------------------------------------------------ terms table
    def cell(k, v):
        return f'<div><span>{k}</span><b>{v}</b></div>'
    rows = [cell("正股", f'{esc(b["stock"] or "-")}（{b["stock_code"] or "-"}）'),
            cell("信用评级", f'{esc(b["rating"])}{"（" + esc(t["PARTY_NAME"]) + "）" if t and t.get("PARTY_NAME") else ""}'),
            cell("发行规模", f'{b["scale"]:.2f} 亿元' if b["scale"] else "-"),
            cell("当前转股价", f'{b["conv"]:.2f} 元' if b["conv"] else "-"),
            cell("初始转股价", f'{init:.2f} 元' if init else "-"),
            cell("强赎触发价", f'{b["call_trig"]:.2f} 元' if b["call_trig"] else "-"),
            cell("回售触发价", f'{b["put_trig"]:.2f} 元' if b["put_trig"] and (prule or not t) else "-"),
            cell("到期赎回价", f'{b["redeem"]:.0f} 元（含最后一期利息）' if b["redeem"] else "-"),
            cell("上市日", cb.day(t.get("LISTING_DATE")) or "-" if t else "-"),
            cell("转股起始日", b["conv_start"] or "-"),
            cell("到期日", b["expire"] or "-"),
            cell("回售期起始", put_from or "-")]
    coupons = esc(t.get("INTEREST_RATE_EXPLAIN") or "") if t else ""
    if coupons:
        rows.append(f'<div style="grid-column:1/-1"><span>票面利率</span><b>{coupons}</b></div>')
    terms = '<div class="terms">' + "".join(rows) + "</div>"
    clauses = ""
    for k, lab in (("REDEEM_CLAUSE", "赎回条款原文"), ("RESALE_CLAUSE", "回售条款原文")):
        if t and t.get(k):
            clauses += f'<details class="cl"><summary>{lab}</summary><p>{esc(t[k])}</p></details>'

    # ------------------------------------------------ chart
    chart_html = ""
    if h and len(h["d"]) >= 5:
        chart_html = (f'<section class="cbsec"><h2>价格、转股价值与溢价率</h2>'
                      f'<p class="sub">上市以来每日收盘（近一年逐日，更早每五个交易日取一个点）。'
                      f'把鼠标放在图上看当天数字。</p>'
                      f'<div class="panel chart"><div class="lg2"><span><i style="background:#f1f5f9"></i>转债价格</span>'
                      f'<span><i style="background:#00dc82"></i>转股价值</span><span><i style="background:#64748b"></i>纯债价值</span>'
                      f'<span><i style="background:#f0a050"></i>转股溢价率（下图）</span></div>'
                      f'<div class="bc-wrap">{chart(h)}<div class="bc-tip"></div></div></div></section>'
                      f'<script type="application/json" id="hd">{json.dumps(h, separators=(",", ":"))}</script>')

    # ------------------------------------------------ assemble
    title = f"{name}（{code}）强赎、下修、回售进度，溢价率与到期收益率 | 珍兴资本"
    desc = story[:150]
    out = gh.shell("zh", title, desc, path, "/cb/")
    out = re.sub(r'<link rel="alternate" hreflang="(?:en|x-default)"[^>]*>\n?', "", out)
    out = out.replace("</head>", f"<style>{cb.CB_CSS}{BOND_CSS}</style></head>")
    out += '<div class="hx cb">'
    chg = b["chg"]
    chg_html = (f'<span class="{"up" if chg > 0 else "dn" if chg < 0 else ""}">{chg:+.2f}%</span>'
                if chg is not None else "")
    out += cb.header(True, "/zh", ['<a href="/zh/cb/">可转债</a>', f"<span>{esc(name)}</span>"],
                     f"{name} {code}", f'正股 {b["stock"] or "-"}（{b["stock_code"] or "-"}）· 评级 {b["rating"]}', d)
    out += (f'<div class="bd-top"><div class="bd-px">{b["price"]:.3f}{chg_html}</div></div>'
            f'<div class="bd-tags">{"".join(tags)}</div><div style="height:22px"></div>')
    out += alert
    kp = [("转股价值", f'{b["value"]:.2f}' if b["value"] is not None else "-", ""),
          ("转股溢价率", f'{b["prem"]:.2f}' if b["prem"] is not None else "-", "%"),
          ("双低值", f'{b["dl"]:.1f}' if b["dl"] is not None else "-", ""),
          ("到期收益率", f'{b["ytm"]:.2f}' if b["ytm"] is not None else "-", "%" if b["ytm"] is not None else ""),
          ("剩余年限", f'{b["years"]:.2f}' if b["years"] is not None else "-", "年")]
    if h and h["b"] and h["b"][-1] is not None:
        kp.append(("纯债价值", f'{h["b"][-1]:.2f}', ""))
    kp += [("正股价", f'{b["sp"]:.2f}' if b["sp"] else "-", "元"),
           ("正股涨跌", f'{b["schg"]:+.2f}' if b["schg"] is not None else "-", "%"),
           ("转股价", f'{b["conv"]:.2f}' if b["conv"] else "-", "元"),
           ("发行规模", f'{b["scale"]:.2f}' if b["scale"] else "-", "亿")]
    out += '<div class="kp">' + "".join(f'<div><small>{a}</small><b>{v}</b><em>{u}</em></div>' for a, v, u in kp[:10]) + "</div>"
    out += f'<p class="story">{esc(story)}</p>'
    out += f'<section class="cbsec"><h2>强赎、下修、回售</h2><div class="prog">{"".join(cards)}</div></section>'
    out += chart_html
    out += f'<section class="cbsec"><h2>主要条款</h2>{terms}{clauses}</section>'
    out += near
    # ------------------------------------------------ questions people search for
    qas = []
    if st and st[0] == "called":
        a = "已经公告强制赎回" + (f"，赎回登记日 {st[1]}" if st[1] else "") + (f"，赎回价 {st[2]:.3f} 元" if st[2] else "") + "。登记日后未卖出或转股的部分按赎回价收回。"
    elif not in_conv:
        a = f"还没进入转股期（{b['conv_start']} 开始），在此之前不计算强赎天数。"
    elif call_gap is None:
        a = ""
    elif call_gap <= 0:
        a = (f"正股 {b['sp']:.2f} 元已在强赎触发价 {b['call_trig']:.2f} 元上方"
             + (f"，满足连续 {crule[0]} 个交易日中 {crule[1]} 天不低于触发价后公司可以选择强赎" if crule else "")
             + ("；但公司最近已公告不强赎" if st and st[0] == "waived" else "") + "。是否强赎以公司公告为准。")
    else:
        a = (f"目前离强赎还差 {call_gap:.1f}%：正股 {b['sp']:.2f} 元，强赎触发价 {b['call_trig']:.2f} 元"
             + (f"（转股价的 {crule[2]}%）" if crule else "") + "。")
    qas.append((f"{name}会强赎吗？", a))
    if b["prem"] is not None and b["value"] is not None:
        qas.append((f"{name}的转股溢价率是多少？", f"最近收盘价 {b['price']:.3f} 元，转股价值 {b['value']:.2f}，转股溢价率 {b['prem']:.2f}%"
                    + (f"，双低值 {b['dl']:.1f}，在全部 {len(by_dl)} 只转债里从低到高排第 {rank_dl}" if b["dl"] is not None and rank_dl else "") + "。"))
    if b["ytm"] is not None:
        qas.append((f"{name}的到期收益率是多少？", f"按现价买入持有到 {b['expire']} 到期"
                    + (f"（到期按 {b['redeem']:.0f} 元赎回，含最后一期利息）" if b["redeem"] else "")
                    + f"，税前年化收益率约 {b['ytm']:.2f}%" + (f"，剩余 {b['years']:.2f} 年。" if b["years"] is not None else "。")))
    if r is not None:
        qas.append((f"{name}会下修转股价吗？", f"正股价是转股价的 {r:.0f}%，"
                    + ("低于常见下修条款的 85% 线，具备提议下修的条件，但下修要董事会提议、股东大会通过，以公告为准。" if r < 85
                       else "高于常见下修条款的 85% 线，一般不满足下修条件。")))
    if t and t.get("RESALE_CLAUSE") and not prule:
        qas.append((f"{name}可以回售吗？", "没有“股价跌破转股价一定比例即可回售”的有条件回售条款，只有募集资金用途变更时的附加回售。"))
    elif prule and b["put_trig"]:
        qas.append((f"{name}可以回售吗？", ((f"已进入回售期（{put_from} 起）" if put_from <= tdy else f"回售期 {put_from} 起") if put_from else "有条件回售")
                    + f"，回售触发价 {b['put_trig']:.2f} 元（转股价的 {prule[2]}%）"
                    + (f"，正股目前高于回售线 {put_gap:.1f}%" if put_gap is not None and put_gap > 0 else "，正股目前已低于回售线" if put_gap is not None else "") + "。"))
    out += seo.faq_html(qas)
    out += cb.disclaimer(True) + "</div>"
    crumbs = [("首页", "/zh/"), ("可转债", "/zh/cb/"), (name, path)]
    out = gh.close(out, "zh", seo.ld({"@type": "Dataset", "name": f"{name}（{code}）可转债数据", "description": desc,
                                      "url": DOMAIN + path, "creator": {"@type": "Organization", "name": "ZX Capital"}},
                                     crumbs, qas, d["fetched_utc"]))
    out = out.replace("</body>", f"<script>{cb.CB_JS}{BOND_JS}</script></body>")
    g.page(f"zh/cb/{code}/index.html", zui.reskin(out, "zh", path, "/cb/", other="/cb/", js=("cb-one.js",)))
    return path


def sitemap(codes):
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\s*<url><loc>https://zxcapitalgroup\.com/zh/cb/\d{6}/</loc>.*?</url>", "", s)
    add = [f"  <url><loc>{DOMAIN}/zh/cb/{c}/</loc><changefreq>daily</changefreq><priority>0.6</priority></url>"
           for c in sorted(codes)]
    s = s.replace("</urlset>", "\n".join(add) + "\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)


def main():
    g.OUT = ROOT
    offline = "--offline" in sys.argv
    d = json.load(open(cb.DATA, encoding="utf-8"))
    today = datetime.date.fromisoformat(d["today"])
    bs = [b for b in d["bonds"] if re.fullmatch(r"\d{6}", b["code"] or "")]
    if len(bs) < 100:
        sys.exit(f"only {len(bs)} bonds in cb.json; keeping the old pages")
    res = {k: fn(bs, today) for k, fn in cb.SCREEN.items()}
    by_dl = sorted([b for b in bs if b["dl"] is not None], key=lambda b: b["dl"])
    rank = {b["code"]: i + 1 for i, b in enumerate(by_dl)}

    terms, hist, fresh = {}, {}, 0
    if not offline:
        try:
            terms = fetch_terms()
        except Exception as e:  # noqa: BLE001
            print(f"terms fetch failed ({e}); pages carry fewer terms today")
        with cf.ThreadPoolExecutor(6) as ex:
            futs = {ex.submit(fetch_hist, b["code"]): b["code"] for b in bs}
            for f in cf.as_completed(futs):
                try:
                    hist[futs[f]] = f.result()
                    fresh += hist[futs[f]] is not None
                except Exception:  # noqa: BLE001
                    pass
    made = []
    for b in bs:
        h = hist.get(b["code"]) or old_hist(b["code"])
        made.append(page(b, terms.get(b["code"]), h, today, d, res, by_dl, rank.get(b["code"])))
    keep = {b["code"] for b in bs}
    gone = 0
    for x in os.listdir(OUTDIR):
        if re.fullmatch(r"\d{6}", x) and x not in keep and os.path.isdir(os.path.join(OUTDIR, x)):
            shutil.rmtree(os.path.join(OUTDIR, x), ignore_errors=True)  # OneDrive can hold on to the empty folder
            gone += 1
    sitemap(keep)
    print(f"{len(made)} bond pages ({fresh} with fresh history, {len(terms)} terms); removed {gone}; sitemap updated")


if __name__ == "__main__":
    main()
