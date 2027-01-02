#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the A-share lockup-expiry and Hong Kong IPO pages.

    /a-share/unlock/          /hk/ipo/
    plus the /zh/ mirror of each. The hubs, homepage and About are built by
    gen_home.py.

The charts are server-rendered SVG: the data changes once a day, so there is
nothing for the browser to fetch, the numbers are in the HTML for search
engines, and the page works with scripting off.

    python scripts/gen_sections.py
"""
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, ["gen_sections"]
os.chdir(ROOT)
import generate_site as g  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import seo  # noqa: E402
import zx_ui as zui
import zx_data as zd  # noqa: E402
from t2s import t2s  # noqa: E402
sys.argv = _argv

UNLOCK = os.path.join(ROOT, "data", "unlock.json")

# One hue throughout. Five boards cannot be told apart by colour on this dark
# surface — no five-way subset of a validated categorical palette clears the
# colour-blindness threshold — so identity is carried by position and labels,
# and the bars stay a single green.
INK = "#00dc82"
INK_DIM = "rgba(0,220,130,.28)"



PAGE_CSS = """
.wrapx{max-width:1120px;margin:0 auto;padding:0 24px}
.uhero{padding:30px 0 6px;position:relative}
.uhero::after{content:"";position:absolute;left:0;top:-24px;width:min(420px,100%);
 height:200px;background:radial-gradient(ellipse,rgba(0,220,130,.07),transparent 70%);pointer-events:none}
.uhero h1{position:relative;z-index:1;font-size:clamp(28px,4.4vw,44px);font-weight:700;
 letter-spacing:-.03em;line-height:1.1;margin:0 0 12px}
.uhero h1 em{font-style:normal;background:linear-gradient(135deg,#f1f5f9 25%,#7c8798);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.uhero h1 b{background:linear-gradient(135deg,var(--g),#39b98a);-webkit-background-clip:text;
 background-clip:text;-webkit-text-fill-color:transparent}
.uhero .lede{position:relative;z-index:1;color:var(--tm);font-size:14.5px;line-height:1.78;max-width:730px}
.ufind{display:flex;gap:12px;align-items:flex-start;background:linear-gradient(135deg,rgba(0,220,130,.07),rgba(0,220,130,.015));
 border:1px solid rgba(0,220,130,.22);border-radius:13px;padding:16px 18px;margin:24px 0 24px}
.ufind .ic{font-size:17px;line-height:1.3}
.ufind p{margin:0;color:var(--t);font-size:13.5px;line-height:1.75}
.ufind b{color:var(--g);font-family:'Space Mono',monospace}
.statbar{display:grid;grid-template-columns:repeat(4,1fr);background:var(--card);
 border:1px solid var(--bdr);border-radius:14px;overflow:hidden;margin-bottom:26px}
.statbar > div{padding:16px 18px;border-left:1px solid var(--bdr)}
.statbar > div:first-child{border-left:none}
.statbar .k{font-size:10px;color:var(--td);text-transform:uppercase;letter-spacing:.07em;
 white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.statbar .v{font-size:20px;font-weight:700;margin-top:7px;color:var(--tb);
 font-family:'Space Mono',monospace;letter-spacing:-.02em;white-space:nowrap}
.statbar .s{font-size:11px;color:var(--td);margin-top:3px;font-family:'Space Mono',monospace}
.ucard{background:var(--card);border:1px solid var(--bdr);border-radius:14px;
 padding:20px 22px;margin-bottom:20px}
.ucard h2{font-size:16px;font-weight:700;margin:0 0 3px;letter-spacing:-.01em}
.ucard .sub{color:var(--td);font-size:12px;margin:0 0 16px;line-height:1.6}
.ucard .svgwrap{overflow-x:auto}
.ucard svg{display:block;width:100%;height:auto;min-width:580px}
.fxbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 10px}
.seg2{display:inline-flex;background:#0a0e15;border:1px solid var(--bdr);border-radius:9px;overflow:hidden}
.seg2 button{background:none;border:none;color:var(--tm);padding:7px 13px;font-size:12px;
 cursor:pointer;font-family:inherit;transition:all .16s;white-space:nowrap}
.seg2 button+button{border-left:1px solid var(--bdr)}
.seg2 button:hover{color:var(--t)}
.seg2 button.on{background:var(--g);color:#06080d;font-weight:700}
.fxnote{color:var(--tm);font-size:12px;margin:0 0 10px;font-family:'Space Mono',monospace}
@media(max-width:760px){.seg2{width:100%;overflow-x:auto}.fxbar .seg2:last-child{margin-left:0!important}}
.lgd{display:flex;gap:16px;flex-wrap:wrap;margin:0 0 12px;font-size:11.5px;color:var(--tm)}
.lgd span{display:inline-flex;align-items:center;gap:6px}
.lgd i{width:11px;height:11px;border-radius:3px;display:inline-block}
.unote{color:var(--td);font-size:11.5px;line-height:1.75;margin:4px 0 0}
table.ut{width:100%;border-collapse:collapse;font-size:12.5px}
table.ut th{background:#0a0e15;color:var(--td);font-weight:600;font-size:10px;
 text-transform:uppercase;letter-spacing:.05em;padding:10px 9px;white-space:nowrap;
 border-bottom:1px solid var(--bdr)}
table.ut td{padding:9px 9px;border-bottom:1px solid rgba(22,29,42,.6);white-space:nowrap}
table.ut tbody tr:hover td{background:rgba(255,255,255,.022)}
table.ut .num{text-align:right;font-family:'Space Mono',monospace;font-variant-numeric:tabular-nums}
table.ut .nm{font-weight:600;position:sticky;left:0;background:var(--card)}
table.ut tbody tr:hover .nm{background:#11161f}
table.ut .tot td{font-weight:700;border-top:1px solid var(--bdr);background:rgba(255,255,255,.015)}
table.ut .past{color:#5a6678}
table.ut .div{border-left:2px solid rgba(0,220,130,.35)}
@media(max-width:760px){
  .wrapx{padding:0 16px}
  .statbar{grid-template-columns:repeat(2,1fr)}
  .statbar > div:nth-child(odd){border-left:none}
  .statbar > div:nth-child(-n+2){border-bottom:1px solid var(--bdr)}
  .statbar .v{font-size:17px}
  .ucard{padding:16px 14px}
}
"""


def esc(s):
    return g.e(str(s))


def fmt(v, dp=0):
    return f"{v:,.{dp}f}"


# One hue throughout. Five boards cannot be told apart by colour on this dark
# surface — no five-way subset of a validated categorical palette clears the
# colour-blindness threshold — so identity is carried by position and labels.
INK = "#00dc82"



HKIPO = os.path.join(ROOT, "data", "hkipo.json")
HKFACTS = os.path.join(ROOT, "data", "hkipo_facts.json")


def load_facts():
    """Prospectus fields read by Claude (scripts/extract_hkipo_facts.py).

    Absent or partial is normal: the HKEX index only carries prospectuses for
    stocks in or near their offer period, so the back catalogue fills in as
    today's subscriptions become history.
    """
    try:
        return json.load(open(HKFACTS, encoding="utf-8")).get("facts", {})
    except Exception:  # noqa: BLE001
        return {}


HKMARGIN = os.path.join(ROOT, "data", "hkipo_margin.json")


HKPROSP = os.path.join(ROOT, "data", "hkipo_prospectus.json")


def merge_margin(d):
    """Live margin multiples (update_hkipo_margin.py) and the three prospectus
    facts (update_hkipo_prospectus.py) onto the open IPOs."""
    try:
        m = json.load(open(HKMARGIN, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        m = {}
    try:
        pf = json.load(open(HKPROSP, encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pf = {}
    rows = m.get("rows", {})
    for r in d.get("upcoming", []):
        x = rows.get(r["code"]) or {}
        if x.get("rate") is not None:
            r["margin"] = x["rate"]
            r["margin_hist"] = x.get("hist") or []
        if x.get("prospectus"):
            r["prospectus"] = x["prospectus"]
        f = pf.get(r["code"]) or {}
        r["scheme"], r["chapter"] = f.get("scheme"), f.get("chapter")
        if f.get("total_shares") and r.get("price_lo"):
            r["mcap_lo"] = f["total_shares"] * r["price_lo"] / 1e8
            r["mcap_hi"] = f["total_shares"] * r["price_hi"] / 1e8
        elif r.get("mcap_hkd_lo"):
            r["mcap_lo"], r["mcap_hi"] = r["mcap_hkd_lo"] / 1e8, r["mcap_hkd_hi"] / 1e8
    d["margin_changed"] = m.get("changed_utc")
    return d


HEAT = [(1, "h0"), (20, "h1"), (100, "h2"), (1000, "h3"), (float("inf"), "h4")]


def heat(v, zh, small=False):
    """A subscription multiple as a chip whose fill says how hot the book is."""
    if v is None:
        return '<span style="color:var(--td)">—</span>'
    cls = next(c for lim, c in HEAT if v < lim)
    txt = (f"{v:,.0f}" if v >= 100 else (f"{v:.1f}" if v >= 10 else f"{v:.2f}"))
    return (f'<span class="heat {cls}{" sm" if small else ""}">{txt}'
            f'<small>{"倍" if zh else "x"}</small></span>')


def heat_legend(zh):
    labs = (["<1 认购不足", "1–20", "20–100", "100–1000", "≥1000"] if zh else
            ["<1 under", "1–20", "20–100", "100–1,000", "≥1,000"])
    return ('<div class="heatlg"><span class="hl">' + ("孖展热度" if zh else "Book heat")
            + '</span>' + ''.join(f'<span class="heat sm h{i}">{x}</span>'
                                  for i, x in enumerate(labs)) + '</div>')


SCHEME_TIP = {
    "B": ("机制B：公开发售比例事先锁定，无强制回拨", "Mechanism B: public tranche fixed up front, no mandatory clawback"),
    "A": ("机制A：初始公开发售较小，按超购倍数阶梯回拨", "Mechanism A: small initial tranche, stepped clawback"),
    "18C": ("18C 特专科技公司：适用 18C.09 修订后的回拨机制", "Chapter 18C specialist technology listing"),
    "18A": ("18A 未盈利生物科技公司", "Chapter 18A pre-revenue biotech listing"),
}


def scheme_cell(r, zh):
    chips = []
    if r.get("chapter"):
        c = r["chapter"]
        chips.append(f'<span class="sch s{c.lower()}" title="{SCHEME_TIP[c][0 if zh else 1]}">{c}</span>')
    if r.get("scheme"):
        c = r["scheme"]
        chips.append(f'<span class="sch s{c.lower()}" title="{SCHEME_TIP[c][0 if zh else 1]}">'
                     f'{"机制" if zh else "Mech "}{c}</span>')
    return '<td>' + (''.join(chips) or '<span style="color:var(--td)">—</span>') + '</td>'


def public_tranche(r):
    """(lots, pct, base_lots, base_pct) of the Hong Kong public tranche.

    Chapter 18C books claw back by Listing Rule 18C.09: 5% to start, 10% once
    the public tranche is 10-50x subscribed, 20% at 50x or more. While the book
    is open the margin multiple stands in for that subscription level, so the
    tranche shown follows it. Mechanism B is fixed up front and never moves.
    """
    lot, base_pct = r.get("lot"), r.get("public_pct")
    base = r.get("public_lots")
    if not (lot and base and base_pct):
        return base, base_pct, base, base_pct
    pct = base_pct
    m, offer = r.get("margin"), r.get("offer_shares")
    if r.get("chapter") == "18C" and m is not None and offer:
        pct = max(base_pct, 20.0 if m >= 50 else (10.0 if m >= 10 else base_pct))
    if pct == base_pct:
        return base, base_pct, base, base_pct
    return int(offer * pct / 100 // lot), pct, base, base_pct


def hkt(utc):
    """'2026-12-21T07:45Z' -> '12-21 15:45' in Hong Kong time."""
    import datetime as _dt
    try:
        t = _dt.datetime.strptime(utc, "%Y-%m-%dT%H:%MZ") + _dt.timedelta(hours=8)
        return t.strftime("%m-%d %H:%M")
    except Exception:  # noqa: BLE001
        return utc or ""


def rng(lo, hi, dp=0):
    if lo is None:
        return "—"
    a, b = fmt(lo, dp), fmt(hi, dp)
    return a if a == b else f'{a}<span class="dash">–</span>{b}'


def md(v):
    """'2026/12/23' -> '12/23'."""
    return (v or "—")[5:] if v and len(v) >= 10 else (v or "—")


def merge_facts(d):
    f = load_facts()
    for bucket in ("upcoming", "listed"):
        for r in d.get(bucket, []):
            g = f.get(r["code"])
            if not g:
                continue
            r["cornerstone_pct"] = g.get("cornerstone_pct")
            r["greenshoe"] = g.get("has_greenshoe")
            r["public_pct"] = g.get("public_tranche_pct")
            r["sponsors_list"] = g.get("sponsors") or []
            r["facts_conf"] = g.get("confidence")
            r["facts_pages"] = g.get("_source_pages")
            r["facts_total"] = g.get("_total_pages")
    return d



# ── interactive factor explorer ───────────────────────────────────────────
# The tables answer "what is on offer"; this answers "what has actually
# predicted a first-day gain". It runs in the browser over the same JSON the
# page is built from, so picking a different factor costs no round trip.
FACTOR_JS = r"""
(function(){
const L=__L__, D=__D__;
const $=s=>document.querySelector(s);
const INK='var(--up)', BAD='var(--dn)';
const FACTORS=__F__;
let fx=FACTORS[0].k, fy='day1';

const val=(r,k)=>{const v=r[k];return (v===null||v===undefined||v==='')?null:v;};
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
const fmt=(v,d)=>v==null?'—':(+v).toFixed(d==null?1:d);

function rows(){
  const f=FACTORS.find(x=>x.k===fx);
  return D.listed.filter(r=>val(r,fx)!==null && val(r,fy)!==null)
    .map(r=>({x:f.cat?String(r[fx]):+r[fx], y:+r[fy], name:r.name, code:r.code}));
}

function pearson(a){
  const n=a.length; if(n<3) return null;
  const mx=a.reduce((s,p)=>s+p.x,0)/n, my=a.reduce((s,p)=>s+p.y,0)/n;
  let sxy=0,sxx=0,syy=0;
  a.forEach(p=>{const dx=p.x-mx,dy=p.y-my;sxy+=dx*dy;sxx+=dx*dx;syy+=dy*dy;});
  return (sxx&&syy)?sxy/Math.sqrt(sxx*syy):null;
}

function buckets(a,f){
  if(f.cat){
    const m=new Map();
    a.forEach(p=>{if(!m.has(p.x))m.set(p.x,[]);m.get(p.x).push(p.y);});
    return [...m.entries()].filter(e=>e[1].length>=2)
      .map(([lab,ys])=>({lab,ys})).sort((p,q)=>q.ys.length-p.ys.length).slice(0,8);
  }
  const xs=a.map(p=>p.x).sort((u,v)=>u-v);
  const cuts=f.cuts||[xs[Math.floor(xs.length/3)],xs[Math.floor(xs.length*2/3)]];
  const names=f.labels||['低','中','高'];
  const out=names.map(n=>({lab:n,ys:[]}));
  a.forEach(p=>{
    let i=0; while(i<cuts.length && p.x>=cuts[i]) i++;
    out[Math.min(i,out.length-1)].ys.push(p.y);
  });
  return out.filter(b=>b.ys.length);
}

function scatter(a,f){
  const W=920,H=300,ml=58,mr=18,mt=16,mb=46,iw=W-ml-mr,ih=H-mt-mb;
  if(a.length<2) return '<div style="padding:40px;text-align:center;color:#64748b">'+L.few+'</div>';
  const logx=!!f.log && a.every(p=>p.x>0);
  const xs=a.map(p=>p.x);
  let lo=Math.min(...xs),hi=Math.max(...xs);
  if(logx){lo=Math.max(lo*0.7,1e-6);hi=hi*1.4;}else{const pad=(hi-lo)*0.08||1;lo-=pad;hi+=pad;}
  const X=v=>ml+(logx?(Math.log10(Math.min(hi,Math.max(lo,v)))-Math.log10(lo))/(Math.log10(hi)-Math.log10(lo))
                      :(Math.min(hi,Math.max(lo,v))-lo)/(hi-lo))*iw;
  const ys=a.map(p=>p.y);
  const ylo=Math.min(-15,Math.min(...ys)*1.12), yhi=Math.max(15,Math.max(...ys)*1.12);
  const Y=v=>mt+ih-(Math.min(yhi,Math.max(ylo,v))-ylo)/(yhi-ylo)*ih;
  let s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(f.label)+'">';
  const step=(yhi-ylo)<=160?20:50;
  for(let v=Math.ceil(ylo/step)*step;v<=yhi;v+=step){
    const y=Y(v);
    s+='<line x1="'+ml+'" y1="'+y.toFixed(1)+'" x2="'+(ml+iw)+'" y2="'+y.toFixed(1)+'" stroke="rgba(255,255,255,.05)"/>';
    s+='<text x="'+(ml-9)+'" y="'+(y+3.5).toFixed(1)+'" text-anchor="end" fill="#64748b" font-size="10" font-family="monospace">'+(v>0?'+':'')+v+'%</text>';
  }
  const ticks=[];
  if(logx){[1,2,5,10,25,50,100,250,500,1000,2500,5000,10000].forEach(v=>{if(v>=lo&&v<=hi)ticks.push(v);});}
  else{for(let i=0;i<=4;i++)ticks.push(lo+(hi-lo)*i/4);}
  ticks.forEach(v=>{const x=X(v);
    s+='<line x1="'+x.toFixed(1)+'" y1="'+mt+'" x2="'+x.toFixed(1)+'" y2="'+(mt+ih)+'" stroke="rgba(255,255,255,.04)"/>';
    s+='<text x="'+x.toFixed(1)+'" y="'+(mt+ih+16)+'" text-anchor="middle" fill="#64748b" font-size="9.5" font-family="monospace">'+
       (Math.abs(v)>=1000?(v/1000).toFixed(v%1000?1:0)+'k':(+v).toFixed(v<10&&v%1?1:0))+'</text>';});
  const y0=Y(0);
  s+='<line x1="'+ml+'" y1="'+y0.toFixed(1)+'" x2="'+(ml+iw)+'" y2="'+y0.toFixed(1)+'" stroke="rgba(148,163,184,.5)" stroke-width="1.5" stroke-dasharray="4 4"/>';
  s+='<text x="'+(ml+iw-4)+'" y="'+(y0-7).toFixed(1)+'" text-anchor="end" fill="#94a3b8" font-size="10">'+esc(L.breakeven)+'</text>';
  a.forEach(p=>{const x=X(p.x),y=Y(p.y),up=p.y>=0;
    s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="6" fill-opacity=".45" fill="'+(up?INK:BAD)+
       '" stroke="'+(up?INK:BAD)+'" stroke-width="1.5"><title>'+esc(p.name)+' '+p.code+'  '+esc(f.label)+' '+
       fmt(p.x,2)+'  '+fmt(p.y)+'%</title></circle>';});
  s+='<line x1="'+ml+'" y1="'+(mt+ih)+'" x2="'+(ml+iw)+'" y2="'+(mt+ih)+'" stroke="rgba(255,255,255,.14)"/>';
  s+='<text x="'+(ml+iw/2)+'" y="'+(H-8)+'" text-anchor="middle" fill="#94a3b8" font-size="11">'+
     esc(f.label)+(logx?' ('+L.logaxis+')':'')+'</text></svg>';
  return s;
}

function bucketTable(bs){
  let h='<table class="ut" style="margin-top:4px"><thead><tr><th style="text-align:left">'+esc(L.bucket)+
        '</th><th style="text-align:right">'+esc(L.count)+'</th><th style="text-align:right">'+esc(L.winrate)+
        '</th><th style="text-align:right">'+esc(L.avg)+'</th><th style="text-align:right">'+esc(L.median)+'</th></tr></thead><tbody>';
  bs.forEach(b=>{
    const n=b.ys.length, up=b.ys.filter(v=>v>0).length;
    const avg=b.ys.reduce((s,v)=>s+v,0)/n;
    const sorted=b.ys.slice().sort((u,v)=>u-v);
    const med=n%2?sorted[n>>1]:(sorted[n/2-1]+sorted[n/2])/2;
    const wr=up/n*100;
    h+='<tr><td class="nm">'+esc(b.lab)+'</td><td class="num">'+n+'</td>'+
       '<td class="num" style="color:'+(wr>=50?INK:BAD)+'">'+wr.toFixed(0)+'%</td>'+
       '<td class="num" style="color:'+(avg>=0?INK:BAD)+';font-weight:700">'+(avg>=0?'+':'')+avg.toFixed(1)+'%</td>'+
       '<td class="num" style="color:'+(med>=0?INK:BAD)+'">'+(med>=0?'+':'')+med.toFixed(1)+'%</td></tr>';
  });
  return h+'</tbody></table>';
}

function render(){
  const f=FACTORS.find(x=>x.k===fx), a=rows();
  $('#fx-chart').innerHTML=scatter(a,f);
  $('#fx-buckets').innerHTML=bucketTable(buckets(a,f));
  const r=f.cat?null:pearson(a);
  $('#fx-note').innerHTML = L.nsample.replace('{n}',a.length) +
    (r!=null ? ' · '+L.corr.replace('{r}',r.toFixed(2))+
      ' <span style="color:#64748b">'+(Math.abs(r)<0.3?L.weak:Math.abs(r)<0.6?L.moderate:L.strong)+'</span>' : '');
  document.querySelectorAll('#fx-pick button').forEach(b=>b.classList.toggle('on',b.dataset.k===fx));
  document.querySelectorAll('#fx-out button').forEach(b=>b.classList.toggle('on',b.dataset.y===fy));
}

$('#fx-pick').innerHTML=FACTORS.map(f=>'<button data-k="'+f.k+'">'+esc(f.label)+'</button>').join('');
$('#fx-out').innerHTML=[['day1',L.day1],['cum',L.cum]].map(([k,v])=>'<button data-y="'+k+'">'+esc(v)+'</button>').join('');
$('#fx-pick').onclick=e=>{const b=e.target.closest('button');if(b){fx=b.dataset.k;render();}};
$('#fx-out').onclick=e=>{const b=e.target.closest('button');if(b){fy=b.dataset.y;render();}};
render();
})();
"""


def chart_oversub(d, lang):
    """Subscription multiple against first-day move.

    Log x: the book ranges from 1.4x to over 5,000x, which a linear axis would
    squash into the left margin. The zero line is what the eye needs — above it
    the IPO opened up, below it the subscriber lost money on day one.
    """
    zh = lang == "zh"
    pts = [r for r in d["listed"]
           if r.get("oversub") and r["oversub"] > 0 and r.get("day1") is not None]
    if len(pts) < 3:
        return ""
    W, H = 980, 340
    ml, mr, mt, mb = 56, 20, 20, 48
    iw, ih = W - ml - mr, H - mt - mb

    import math
    xs = sorted(p["oversub"] for p in pts)
    lo, hi = max(1.0, xs[0] * 0.7), xs[-1] * 1.5
    lx, hx = math.log10(lo), math.log10(hi)
    X = lambda v: ml + (math.log10(min(hi, max(lo, v))) - lx) / (hx - lx) * iw

    ys = [p["day1"] for p in pts]
    ylo, yhi = min(-20, min(ys) * 1.15), max(20, max(ys) * 1.15)
    Y = lambda v: mt + ih - (min(yhi, max(ylo, v)) - ylo) / (yhi - ylo) * ih

    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="'
         f'{"超购倍数与首日表现" if zh else "Subscription multiple vs first-day move"}">']

    xticks = [v for v in (1, 2, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000)
              if lo <= v <= hi]
    step = 20 if (yhi - ylo) <= 160 else 50
    yv = math.ceil(ylo / step) * step
    while yv <= yhi:
        y = Y(yv)
        s.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+iw}" y2="{y:.1f}" '
                 f'stroke="rgba(255,255,255,.05)"/>')
        s.append(f'<text x="{ml-9}" y="{y+3.5:.1f}" text-anchor="end" fill="#64748b" '
                 f'font-size="10" font-family="monospace">{yv:+.0f}%</text>')
        yv += step
    for v in xticks:
        x = X(v)
        s.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{mt+ih}" '
                 f'stroke="rgba(255,255,255,.04)"/>')
        s.append(f'<text x="{x:.1f}" y="{mt+ih+16:.1f}" text-anchor="middle" '
                 f'fill="#64748b" font-size="9.5" font-family="monospace">'
                 f'{v:,.0f}</text>')

    # break-even: the only line that matters on this chart
    y0 = Y(0)
    s.append(f'<line x1="{ml}" y1="{y0:.1f}" x2="{ml+iw}" y2="{y0:.1f}" '
             f'stroke="rgba(148,163,184,.5)" stroke-width="1.5" stroke-dasharray="4 4"/>')
    s.append(f'<text x="{ml+iw-4}" y="{y0-7:.1f}" text-anchor="end" fill="#94a3b8" '
             f'font-size="10">{"首日打平" if zh else "break-even"}</text>')

    placed = []
    for p in sorted(pts, key=lambda r: -abs(r["day1"])):
        x, y = X(p["oversub"]), Y(p["day1"])
        up = p["day1"] >= 0
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" '
                 f'fill="var(--{"up" if up else "dn"})" fill-opacity=".45" '
                 f'stroke="var(--{"up" if up else "dn"})" stroke-width="1.5">'
                 f'<title>{esc(p["name"])} {p["code"]}  '
                 f'{"超购" if zh else "sub"} {p["oversub"]:,.1f}x  '
                 f'{"首日" if zh else "day 1"} {p["day1"]:+.1f}%</title></circle>')
        if len(placed) < 7 and all(abs(x - a) > 70 or abs(y - b) > 16 for a, b in placed):
            placed.append((x, y))
            anchor = "start" if x < ml + iw - 90 else "end"
            dx = 10 if anchor == "start" else -10
            s.append(f'<text x="{x+dx:.1f}" y="{y+3.5:.1f}" text-anchor="{anchor}" '
                     f'fill="#cbd5e1" font-size="10">{esc(p["name"][:6])}</text>')

    s.append(f'<line x1="{ml}" y1="{mt+ih}" x2="{ml+iw}" y2="{mt+ih}" stroke="rgba(255,255,255,.14)"/>')
    s.append(f'<text x="{ml+iw/2}" y="{H-8}" text-anchor="middle" fill="#94a3b8" font-size="11">'
             f'{"超购倍数（对数轴）" if zh else "Subscription multiple (log scale)"}</text>')
    s.append('</svg>')
    return ''.join(s)


def fact_cells(r, zh):
    """The three prospectus fields, marked as model-read with their page refs.

    These are not scraped from a feed — a model read them out of the PDF, so a
    wrong one can look perfectly plausible. The title carries the pages it came
    from so any figure can be checked against the prospectus.
    """
    if not r.get("facts_conf"):
        return '<td class="num">—</td>' * 3
    pg = r.get("facts_pages") or []
    ref = (f'招股章程第 {", ".join(str(x) for x in pg[:6])} 頁（共 {r.get("facts_total")} 頁）· 由模型讀取'
           if zh else
           f'prospectus pp. {", ".join(str(x) for x in pg[:6])} of {r.get("facts_total")} · read by a model')
    dim = ';opacity:.65' if r.get("facts_conf") == "low" else ''
    cs, gs, pp = r.get("cornerstone_pct"), r.get("greenshoe"), r.get("public_pct")
    gstxt = ('—' if gs is None else (('有' if zh else 'yes') if gs else ('無' if zh else 'no')))
    return (f'<td class="num" title="{ref}" style="border-left:1px dotted rgba(0,220,130,.3){dim}">'
            f'{f"{cs:.1f}%" if cs is not None else "—"}</td>'
            f'<td class="num" title="{ref}" style="{dim[1:] if dim else ""}">{gstxt}</td>'
            f'<td class="num" title="{ref}" style="{dim[1:] if dim else ""}">'
            f'{f"{pp:.1f}%" if pp is not None else "—"}</td>')


def ipo_link(r, zh):
    """The name, linked to the IPO's own page (scripts/gen_ipo_pages.py) once there is one."""
    p = f'{"zh/" if zh else ""}hk/ipo/{r["code"]}.html'
    return f'<a href="/{p}">{esc(r["name"])}</a>' if os.path.exists(os.path.join(ROOT, p)) else esc(r["name"])


def no_offer(r):
    """Listed without a public offer (a GEM transfer or an introduction): no book, so no closing date and no grey market."""
    return not r.get("close_date") and "沒有暗盤" in (r.get("grey_date") or "")


def n_open(d):
    """Books still open today, Hong Kong time; the page's own script redoes this by the hour."""
    today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%Y/%m/%d")
    return sum((r.get("close_date") or "") >= today for r in d["upcoming"])


def label_cells(row, hdr):
    """Column names on the cells, which phones show as cards (HK_CSS, .cards)."""
    it = iter(hdr)
    return re.sub(r"<td\b", lambda m: f'<td data-l="{esc(next(it))}"', row)


def table_upcoming(d, lang):
    zh = lang == "zh"
    rows = sorted(d["upcoming"], key=lambda r: (no_offer(r), r.get("close_date") or "",
                                                -(r.get("margin") or -1)))
    hdr = (["代號", "公司", "行業", "方案", "孖展倍數", "招股價", "入場費", "公配手數",
            "市值(億)", "截止", "暗盤", "上市"] if zh else
           ["Code", "Company", "Sector", "Scheme", "Margin x", "Price", "Entry fee",
            "Public lots", "Mkt cap (HK$100m)", "Closes", "Grey", "Lists"])
    left = {0, 1, 2, 3}
    h = [heat_legend(zh) if rows else '',
         '<div class="tw"><table class="ut hkup cards"><thead><tr>']
    for i, x in enumerate(hdr):
        cls = ' class="dt"' if i >= 9 else (' class="mg"' if i == 4 else (' class="ind"' if i == 2 else ''))
        h.append(f'<th{cls} style="text-align:{"left" if i in left else ("center" if i == 4 else "right")}">{x}</th>')
    h.append('</tr></thead><tbody>')
    if not rows:
        h.append(f'<tr><td colspan="{len(hdr)}" style="text-align:center;color:var(--td);'
                 f'padding:26px">{"当前没有正在招股的新股" if zh else "Nothing in subscription right now"}</td></tr>')
    for r in rows:
        # the entry fee is one lot plus 1% brokerage and the levies; AAStocks
        # quotes it at the top of the range, so scale the bottom by the same ratio
        fee_hi = r.get("entry_fee")
        fee_lo = (fee_hi * r["lot_cost_lo"] / r["lot_cost_hi"]
                  if (fee_hi and r.get("lot_cost_lo") and r.get("lot_cost_hi")) else fee_hi)
        name = ipo_link(r, zh)
        if r.get("prospectus"):
            name += (f' <a class="pros" href="{esc(r["prospectus"])}" target="_blank" rel="noopener" '
                     f'title="{esc(r["name"])} {"招股章程" if zh else "prospectus"}"><small>{"章程" if zh else "PDF"}</small></a>')
        lots, pct, lots0, pct0 = public_tranche(r)
        if lots and pct != pct0:
            tip = (f"18C 回拨：初始 {pct0:g}%（{fmt(lots0)} 手），按当前孖展 {r['margin']:g} 倍"
                   f"估算已回拨至 {pct:g}%" if zh else
                   f"Chapter 18C clawback: {pct0:g}% ({fmt(lots0)} lots) at the start, "
                   f"{pct:g}% at the current margin multiple of {r['margin']:g}x")
            lots_txt = (f'<span title="{esc(tip)}">{fmt(lots)}'
                        f'<small class="pp up">↑{pct:g}%</small></span>')
        elif lots and pct:
            lots_txt = f'{fmt(lots)}<small class="pp">{pct:g}%</small>'
        else:
            lots_txt = fmt(lots) if lots else "—"
        none = no_offer(r)
        h.append(label_cells(f'<tr {'class="end no"' if none else f'data-close="{(r.get("close_date") or "").replace("/", "-")}"'}><td class="nm" style="color:var(--g)">{esc(r["code"])}</td>'
                 f'<td class="co">{name}</td>'
                 f'<td class="ind" style="color:var(--tm)">{esc(r.get("industry") or "—")}</td>'
                 + scheme_cell(r, zh) +
                 f'<td class="mg">{heat(r.get("margin"), zh)}</td>'
                 f'<td class="num">{esc(r.get("price") or "—").replace("-", "–")}</td>'
                 f'<td class="num" style="font-weight:700">{rng(fee_lo, fee_hi)}</td>'
                 f'<td class="num">{lots_txt}</td>'
                 f'<td class="num" style="color:var(--tm)">{rng(r.get("mcap_lo"), r.get("mcap_hi"), 1)}</td>'
                 f'<td class="num dt" style="color:var(--t)">{("不招股" if zh else "No offer") if none else md(r.get("close_date"))}</td>'
                 f'<td class="num dt">{("无" if zh else "None") if none else md(r.get("grey_date"))}</td>'
                 f'<td class="num dt">{md(r.get("list_date"))}</td></tr>', hdr))
    h.append('</tbody></table></div>')
    # brokers stop margin orders at about 10:00 on the closing day and the book closes at
    # noon; closed ones stay, greyed, below the open ones until they list
    h.append("<script>(function(){var n=new Date(Date.now()+288e5),d=n.toISOString().slice(0,10),h=n.getUTCHours(),o=0;"
             "[].forEach.call(document.querySelectorAll('.hkup tr[data-close]'),function(r){var c=r.dataset.close;"
             "var m=c===d&&h<12;if(c&&(c>d||m))o++;if(c&&(c<d||c===d&&h>=10)){r.className='end';r.cells[9].textContent=m?'"
             + ("孖展已截止" if zh else "Margin closed") + "':'" + ("已截止" if zh else "Closed") + "';r.parentNode.appendChild(r)}});"
             "[].forEach.call(document.querySelectorAll('.hkup .no'),function(r){r.parentNode.appendChild(r)});"
             "var k=document.querySelector('.statbar .v');if(k)k.textContent=o})()</script>")
    return ''.join(h)


def table_listed(d, lang):
    zh = lang == "zh"
    hdr = (["代號", "公司", "上市日", "招股價", "上市市值", "一手股價", "超購", "中籤率",
            "穩中一手", "首日", "累積"] if zh
           else ["Code", "Company", "Listed", "Offer", "Mkt cap", "1 lot", "Sub x",
                 "Allocation", "1 lot odds", "Day 1", "Since"])
    h = ['<div class="tw"><table class="ut hkls cards"><thead><tr>']
    for i, x in enumerate(hdr):
        h.append(f'<th style="text-align:{"left" if i < 3 else "right"}">{x}</th>')
    h.append('</tr></thead><tbody>')
    for r in d["listed"]:
        def pc(v):
            if v is None:
                return '<td class="num">—</td>'
            col = "var(--up)" if v > 0 else ("var(--dn)" if v < 0 else "var(--t)")
            return f'<td class="num" style="color:{col};font-weight:600">{v:+.1f}%</td>'
        h.append(label_cells(f'<tr><td class="nm" style="color:var(--g)">{esc(r["code"])}</td>'
                 f'<td>{ipo_link(r, zh)}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("list_date") or "—")}</td>'
                 f'<td class="num">{esc(r.get("offer_price") or "—")}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("mcap") or "—")}</td>'
                 f'<td class="num">{fmt(r["lot_cost"]) if r.get("lot_cost") else "—"}</td>'
                 f'<td class="num">{heat(r.get("oversub"), zh, small=True)}</td>'
                 f'<td class="num">{str(r["hit_rate"]) + "%" if r.get("hit_rate") is not None else "—"}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("safe_lots") or "—")}</td>'
                 + pc(r.get("day1")) + pc(r.get("cum")) + '</tr>', hdr))
    h.append('</tbody></table></div>')
    if len(d["listed"]) > 8:     # phones show eight cards first
        h.append('<button type="button" class="hkmo" onclick="this.previousElementSibling.classList.add(\'all\');this.remove()">'
                 + (f'展开全部 {len(d["listed"])} 只' if zh else f'Show all {len(d["listed"])}') + '</button>')
    return ''.join(h)


def table_sponsors(d, lang):
    zh = lang == "zh"
    hdr = (["保薦人", "參與", "首日勝率", "平均首日", "平均累積", "最佳", "最差"] if zh
           else ["Sponsor", "Deals", "Day-1 win rate", "Avg day 1", "Avg since",
                 "Best", "Worst"])
    h = ['<div class="tw"><table class="ut hksp cards"><thead><tr>']
    for i, x in enumerate(hdr):
        h.append(f'<th style="text-align:{"left" if i == 0 or i >= 5 else "right"}">{x}</th>')
    h.append('</tr></thead><tbody>')
    for r in d.get("sponsors", []):
        def pc(v):
            if v is None:
                return '<td class="num">—</td>'
            col = "var(--up)" if v > 0 else "var(--dn)"
            return f'<td class="num" style="color:{col};font-weight:600">{v:+.1f}%</td>'
        wr = r.get("win_rate")
        wrc = "var(--up)" if (wr or 0) >= 50 else "var(--dn)"
        h.append(label_cells(f'<tr><td class="nm">{esc(r["name"])}</td>'
                 f'<td class="num">{r["deals"]}</td>'
                 f'<td class="num" style="color:{wrc}">{wr:.0f}%</td>'
                 + pc(r.get("avg_day1")) + pc(r.get("avg_cum")) +
                 f'<td style="color:var(--tm);font-size:11.5px">{esc(r.get("best") or "—")}'
                 f'{f" {r['best_day1']:+.0f}%" if r.get("best_day1") is not None else ""}</td>'
                 f'<td style="color:var(--tm);font-size:11.5px">{esc(r.get("worst") or "—")}'
                 f'{f" {r['worst_day1']:+.0f}%" if r.get("worst_day1") is not None else ""}</td></tr>', hdr))
    h.append('</tbody></table></div>')
    return ''.join(h)


def chart_months(d, lang):
    """Twenty-four months: the year behind drawn hollow, the year ahead solid, a line at the turn."""
    zh, this_m = lang == "zh", d["window"]["this_month"]
    tot = d["month_total"]
    ahead = [m for m in d["months"] if m >= this_m]
    peak = max(ahead, key=lambda m: tot[m])
    yi = (lambda v: f"{fmt(v)} 亿元") if zh else (lambda v: f"¥{v / 10:,.0f}bn")
    rows = []
    for i, m in enumerate(d["months"]):
        past = m < this_m
        cls = " ".join(x for x, on in (("past", past), ("at", m == this_m), ("pk", m == peak), ("q", (i - d["months"].index(this_m)) % 4)) if on)
        rows.append(dict(parts=[("#a684e6", tot[m] if zh else tot[m] / 10)], ax=(("今天" if zh else "Today") if m == this_m else m[2:]),
                         top=yi(tot[m]).split(" ")[0] if m == peak or (not past and tot[m] > .3 * tot[peak]) else "", cls=cls,
                         tip=f"<b>{m}</b>{('（已过）' if zh else ' (past)') if past else ''}\n{yi(tot[m])}"))
    return zd.cols(rows, "每月解禁规模" if zh else "Lock-ups ending each month", unit=" 亿" if zh else "bn")


def chart_boards(d, lang, metric):
    """metric 'abs' = 12-month total; 'ratio' = that total over the board's float."""
    zh = lang == "zh"
    name = lambda b: b if zh else d["boards_en"][b]  # noqa: E731
    if metric == "ratio":
        have = sorted((b for b in d["boards"] if d["float_ratio"].get(b) is not None), key=lambda b: -d["float_ratio"][b])
        top = d["float_ratio"][have[0]] or 1
        fl = lambda b: (d["market_value"].get(b) or {}).get("float")  # noqa: E731
        out = [(name(b), d["float_ratio"][b] / top, f'{d["float_ratio"][b]:.2f}%', (f"流通市值 {fl(b) / 1e4:.1f} 万亿" if zh else f"of ¥{fl(b) / 1e4:.1f}tn float") if fl(b) else "") for b in have]
        return zd.rows(out + [(name(b), None, "—", "交易所未公布" if zh else "not published") for b in d["boards"] if b not in have])
    order = sorted(d["boards"], key=lambda b: -d["board_total"][b])
    top = d["board_total"][order[0]] or 1
    return zd.rows([(name(b), d["board_total"][b] / top, f'{fmt(d["board_total"][b])} 亿' if zh else f'¥{d["board_total"][b] / 10:,.0f}bn',
                     f'{"占" if zh else ""} {d["board_share"][b]:.1f}%{"" if zh else " of all"}') for b in order])


def summary_table(d, lang):
    zh = lang == "zh"
    order = sorted(d["boards"], key=lambda b: -d["board_total"][b])
    hdr = (["板块", "未来12个月", "占解禁总量", "流通市值", "占流通市值", "过去12个月"] if zh else
           ["Board", "Next 12m", "Share of total", "Free float", "% of float", "Past 12m"])
    this_m = d["window"]["this_month"]
    past = {b: sum(v for mo, v in d["matrix"][b].items() if mo < this_m) for b in d["boards"]}
    h = ['<div class="tw"><table class="ut"><thead><tr>']
    h.append(f'<th style="text-align:left">{hdr[0]}</th>')
    for x in hdr[1:]:
        h.append(f'<th style="text-align:right">{x}</th>')
    h.append('</tr></thead><tbody>')
    for b in order:
        name = b if zh else d["boards_en"][b]
        r = d["float_ratio"].get(b)
        mv = (d["market_value"].get(b) or {}).get("float")
        h.append(f'<tr><td class="nm">{esc(name)}</td>'
                 f'<td class="num">{fmt(d["board_total"][b])}</td>'
                 f'<td class="num" style="color:var(--g)">{d["board_share"][b]:.1f}%</td>'
                 f'<td class="num">{fmt(mv) if mv else "—"}</td>'
                 f'<td class="num" style="font-weight:700">{f"{r:.2f}%" if r is not None else "—"}</td>'
                 f'<td class="num past">{fmt(past[b])}</td></tr>')
    h.append(f'<tr class="tot"><td class="nm">{"合计" if zh else "Total"}</td>'
             f'<td class="num">{fmt(d["grand_total"])}</td><td class="num">100%</td>'
             f'<td class="num"></td><td class="num"></td>'
             f'<td class="num past">{fmt(d["past_total"])}</td></tr>')
    h.append('</tbody></table></div>')
    return ''.join(h)


def matrix_table(d, lang):
    zh = lang == "zh"
    order = sorted(d["boards"], key=lambda b: -d["board_total"][b])
    this_m = d["window"]["this_month"]
    h = ['<div class="tw"><table class="ut"><thead><tr>']
    h.append(f'<th style="text-align:left">{"板块" if zh else "Board"}</th>')
    for mo in d["months"]:
        cls = ' class="div"' if mo == this_m else ''
        col = '#64748b' if mo < this_m else '#94a3b8'
        h.append(f'<th{cls} style="text-align:right;color:{col}">{mo[2:]}</th>')
    h.append('</tr></thead><tbody>')
    for b in order:
        name = b if zh else d["boards_en"][b]
        h.append(f'<tr><td class="nm">{esc(name)}</td>')
        for mo in d["months"]:
            v = d["matrix"][b][mo]
            cls = "num" + (" past" if mo < this_m else "") + (" div" if mo == this_m else "")
            h.append(f'<td class="{cls}">{fmt(v) if v else "—"}</td>')
        h.append('</tr>')
    h.append(f'<tr class="tot"><td class="nm">{"合计" if zh else "Total"}</td>')
    for mo in d["months"]:
        cls = "num" + (" past" if mo < this_m else "") + (" div" if mo == this_m else "")
        h.append(f'<td class="{cls}">{fmt(d["month_total"][mo])}</td>')
    h.append('</tr></tbody></table></div>')
    return ''.join(h)


T = {
    "en": dict(
        u_title="A-Share Lockup Expiries: Monthly Totals and Every Company | ZX Capital",
        u_desc="Restricted A-share stock unlocking over the next twelve months set "
               "against the twelve behind it, by board, and measured against each "
               "board's free float.",
        u_h1a="Lockup", u_h1b="Expiries",
        u_lede="Restricted shares coming free, twelve months back and twelve forward. "
               "Size is the market value on the expiry date, so it moves with prices; "
               "read it as the scale of potential supply, not as shares that will be sold.",
        u_c1="The year behind and the year ahead",
        u_c1s="Monthly total across all boards, 100M CNY. Hollow bars are months already past.",
        u_lg_past="already past", u_lg_next="still to come",
        u_c2="Which board it comes from",
        u_c2s="Next twelve months, with each board's share of the total",
        u_c3="Measured against the board's own size",
        u_c3s="Next twelve months as a percentage of that board's free-float market value "
              "— the number that says where the pressure is actually heaviest",
        u_tbl1="Board summary", u_tbl1s="100M CNY",
        u_tbl2="Board by month", u_tbl2s="100M CNY; greyed columns are already past, — means nothing scheduled",
        kpi=["Next 12 months", "Past 12 months", "Heaviest month", "Companies"],
        kpi_sub=["", "", "", "in the next 12 months"],
        find_more="The coming year is <b>{pct}% heavier</b> than the one behind it "
                  "({fwd} vs {past}). The STAR Market alone carries <b>{top}%</b> of it, "
                  "equal to <b>{ratio}%</b> of its entire free float.",
        find_less="The coming year is <b>{pct}% lighter</b> than the one behind it "
                  "({fwd} vs {past}). The largest share sits with {topname}, at <b>{top}%</b>.",
        src="Expiry data: Eastmoney 限售股解禁. Board market value: Shanghai and Shenzhen "
            "stock exchange daily summaries. Rebuilt daily. The Beijing exchange publishes "
            "its own figures behind a certificate chain this build cannot verify, so its "
            "float ratio is left blank rather than guessed.",
        hub_a="A-Shares", hub_h="Hong Kong", hub_u="US Markets",
        hub_a_lede="Mainland China tools: lockup supply, LOF arbitrage, ETF options and convertible bonds.",
        hub_u_lede="US tools: a valuation screener across 138 large caps, options seller yields, "
                   "technical screens, plus ETF and single-stock pages.",
        hk_h1a="Hong Kong", hk_h1b="IPO Calendar",
        hk_i_title="Hong Kong IPO Subscriptions | ZX Capital",
        hk_i_desc="What is open for subscription on the Hong Kong exchange right now, "
                  "with entry cost and key dates, and how recent listings actually did "
                  "on day one.",
        hk_i_lede="What you can subscribe to now with live margin demand, and what "
                  "happened to the last twenty that listed. The allocation rate is the odds "
                  "of being filled on a one-lot application.",
        hk_c_open="Open for subscription", 
        hk_c_opens="Entry fee is one lot plus brokerage and levies, across the price range. "
                   "Public lots are the Hong Kong tranche (pools A and B together); for "
                   "Chapter 18C books the clawback is applied at the current margin multiple "
                   "(10% from 10x, 20% from 50x); market cap is shares in issue after the offer, per the prospectus, "
                   "times the offer price. Click a name for that IPO's own page.",
        hk_c_scat="Does a hot book pay off?",
        hk_c_scats="Subscription multiple against the first-day move, one dot per listing. "
                   "Above the dashed line the IPO opened up.",
        hk_c_hist="Listings of the last three months",
        hk_c_hists="Most recent first. 1 lot is the share cost at the top of the range; "
                   "the entry fee adds brokerage and levies on top.",
        hk_c_fx="Which factor actually predicted a gain?",
        hk_c_fxs="Pick a factor and an outcome. Every dot is one listing of the last "
                 "three months; the table under it buckets the same data.",
        hk_c_sp="Sponsor track record",
        hk_c_sps="Every deal the bank has sponsored, not only the last three months. "
                 "Per-IPO underwriter lists are not published in any free feed, so this "
                 "aggregate stands in for the sponsor factor.",
        fx=dict(few="Not enough listings with this factor to plot.",
                breakeven="break-even", logaxis="log scale",
                bucket="Bucket", count="n", winrate="Win rate", avg="Average",
                median="Median", day1="Day 1", cum="Since listing",
                nsample="{n} listings", corr="correlation {r}",
                weak="(weak)", moderate="(moderate)", strong="(strong)"),
        f_over="Subscription multiple", f_hit="Allocation rate", f_lot="1-lot cost",
        f_mcap="Market cap", f_lotsz="Shares per lot", f_price="Offer price",
        low="Low", mid="Mid", high="High",
        hk_kpi=["Open now", "Recent listings", "Up on day one", "Average day one"],
        hk_find="Of the last {n} listings with a published book, the {hot} that drew "
                "<b>100x or more</b> averaged <b>{hotd:+.0f}%</b> on day one; the {cold} "
                "below 100x averaged <b>{coldd:+.0f}%</b>. {wr:.0f}% rose on day one.",
        hk_src="Sources: AAStocks IPO pages, HKEX prospectuses, Vbkr's public IPO list "
               "for margin multiples (refreshed every 30 minutes while books are open; when it "
               "cannot be read, worked out from Zhitong Finance's evening tally of margin loans). "
               "Subscription multiples and "
               "allocation rates are as published after the book closes. Past listings "
               "say nothing about the next one — a crowded book raises the price you pay "
               "for an allocation as much as the odds of a pop.",
        hk_lede="Hong Kong tools. The IPO calendar is live; the rest are on the way.",
        hk_plan="Planned", hk_items=["IPO subscription analysis and allocation odds",
                                     "Southbound Stock Connect eligibility",
                                     "AH premium tracking"],
        back="Back to home", explore="Open",
    ),
    "zh": dict(
        u_title="A股解禁日历：每月解禁规模和具体公司明细 | 珍兴资本",
        u_desc="A股限售股解禁规模，未来 12 个月与过去 12 个月对照，按沪深主板、创业板、科创板、"
               "北交所分板块，并折算为占各板块流通市值的比例。",
        u_h1a="A股", u_h1b="解禁日历",
        u_lede="限售股解除限售的节奏，往前看十二个月，往后看十二个月。规模按解禁当日市值计算，"
               "会随股价变动；它衡量的是潜在供给的量级，不代表这些股份一定会被卖出。",
        u_c1="过去一年与未来一年",
        u_c1s="全市场每月合计，单位亿元。空心柱是已经过去的月份。",
        u_lg_past="已过去", u_lg_next="未发生",
        u_c2="来自哪个板块",
        u_c2s="未来 12 个月，并标出各板块占解禁总量的份额",
        u_c3="相对板块自身体量有多大",
        u_c3s="未来 12 个月解禁规模占该板块流通市值的比例——这个数才真正说明压力落在哪里",
        u_tbl1="分板块汇总", u_tbl1s="单位亿元",
        u_tbl2="板块 × 月份明细", u_tbl2s="单位亿元；灰色列为已过去的月份，— 表示该月无解禁安排",
        kpi=["未来12个月", "过去12个月", "最重的月份", "涉及公司"],
        kpi_sub=["", "", "", "未来12个月内"],
        find_more="未来一年比过去一年重 <b>{pct}%</b>（{fwd} 亿 对 {past} 亿）。"
                  "其中科创板独占 <b>{top}%</b>，相当于它整个流通市值的 <b>{ratio}%</b>。",
        find_less="未来一年比过去一年轻 <b>{pct}%</b>（{fwd} 亿 对 {past} 亿）。"
                  "占比最大的是{topname}，为 <b>{top}%</b>。",
        src="解禁数据：东方财富「限售股解禁」。板块市值：上交所、深交所每日市场总貌。每日重建。"
            "北交所官网的证书链本机无法验证，所以它的流通市值占比留空，而不是用估算数字填上。",
        hub_a="A股", hub_h="港股", hub_u="美股",
        hub_a_lede="A股工具：解禁供给、LOF 溢价套利、ETF 期权卖方收益率、可转债策略。",
        hub_u_lede="美股工具：138 只大盘股估值筛选、期权卖方收益率、技术面选股，以及 ETF 与个股资料页。",
        hk_h1a="港股", hk_h1b="打新日历",
        hk_i_title="港股打新日历 - 招股中与近期表现 | ZX Capital",
        hk_i_desc="港股当前正在招股的新股，含入场费与关键日期；以及近期上市新股的超购倍数、"
                  "中签率与首日表现。",
        hk_i_lede="现在能打的新股和实时孖展热度，以及最近二十只上市后的实际表现。"
                  "中签率是一手申购被配发的概率。",
        hk_c_open="正在招股",
        hk_c_opens="入场费是一手股价加 1% 佣金与征费，区间对应招股价上下限；公配手数是香港公开发售可认购的总手数"
                   "（甲组＋乙组），18C 新股按当前孖展倍数套用回拨（10 倍起 10%、50 倍起 20%）；市值按招股章程披露的发行后总股本乘以招股价。点公司名看这只新股的单独页面。",
        hk_c_scat="超购高就一定赚吗",
        hk_c_scats="超购倍数与首日涨跌的对照，一个点是一只新股。虚线以上为首日高开。",
        hk_c_hist="最近三个月上市",
        hk_c_hists="按上市日期倒序。一手股价是按招股价上限算的纯股票成本，入场费在此之上还要加佣金与征费。",
        hk_c_fx="哪个因子真的预测了上涨",
        hk_c_fxs="选一个因子和一个结果口径。每个点是最近三个月上市的一只新股，下面的表把同一批数据分组统计。",
        hk_c_sp="保荐人战绩",
        hk_c_sps="统计的是该保荐人经手的全部项目，不限于最近三个月。每只新股的承销团名单没有免费可解析的来源，"
                 "所以用这个汇总口径代表「承销券商」这个因子。",
        fx=dict(few="这个因子可用的样本太少，画不出来。",
                breakeven="首日打平", logaxis="对数轴",
                bucket="分组", count="样本", winrate="上涨比例", avg="平均",
                median="中位", day1="首日", cum="上市至今",
                nsample="{n} 只样本", corr="相关系数 {r}",
                weak="（弱）", moderate="（中等）", strong="（强）"),
        f_over="超购倍数", f_hit="中签率", f_lot="一手股价",
        f_mcap="上市市值", f_lotsz="每手股数", f_price="招股价",
        low="低", mid="中", high="高",
        hk_kpi=["正在招股", "近期上市", "首日上涨", "平均首日"],
        hk_find="最近 {n} 只有公开超购数据的新股里，超购 <b>100 倍以上</b>的 {hot} 只平均首日 "
                "<b>{hotd:+.0f}%</b>；不足 100 倍的 {cold} 只平均只有 <b>{coldd:+.0f}%</b>。"
                "整体首日上涨的占 {wr:.0f}%。",
        hk_src="数据来源：AAStocks 新股频道、港交所招股章程、华盛证券公开新股列表（孖展倍数，招股期间每 30 分钟刷新；读不到时改用智通财经每晚的券商孖展统计计算）。"
               "超购倍数与中签率为截飞后公布的口径。"
               "历史不代表下一只——超购越热，拿到货的成本也越高，不只是中签概率的问题。",
        hk_lede="港股工具。打新日历已经上线，其余还在路上。",
        hk_plan="规划中", hk_items=["新股申购分析与中签率测算", "港股通准入标的跟踪", "AH 股溢价监控"],
        back="返回首页", explore="打开",
    ),
}


# /hk/ipo/ only: Hong Kong Island across the harbour by day, sharp, behind
# the hero; frosted cards below. Photo: Diego Delso (delso.photo), Wikimedia
# Commons, CC BY-SA 3.0, cropped; the author asks for a legible credit next
# to the image, so one sits in the hero's corner.
HK_CSS = """
.hkmain{position:relative;z-index:1}
.hkhero{position:relative;isolation:isolate;overflow:hidden;border-bottom:1px solid rgba(148,163,184,.1)}
.hkhero::before{content:"";position:absolute;inset:0;z-index:-2;
 background:url(/assets/hk/skyline-day-2400.jpg) 62% 40%/cover}
.hkhero::after{content:"";position:absolute;inset:0;z-index:-1;
 background:linear-gradient(90deg,rgba(6,8,13,.86) 0%,rgba(6,8,13,.62) 38%,rgba(6,8,13,.08) 72%),
 linear-gradient(180deg,rgba(6,8,13,0) 45%,rgba(6,8,13,.7) 82%,#06080d 100%)}
@media(max-width:900px){.hkhero::before{background-image:url(/assets/hk/skyline-day-1200.jpg)}
 .hkhero::after{background:linear-gradient(180deg,rgba(6,8,13,.55),rgba(6,8,13,.72) 55%,#06080d)}}
.hkcredit{position:absolute;right:14px;bottom:8px;font-size:10.5px;color:rgba(226,232,240,.7);
 text-shadow:0 1px 4px rgba(0,0,0,.8)}
.hkcredit a{color:inherit;text-decoration:none}
.hkcredit a:hover{text-decoration:underline}
.hkhero .wrapx{padding-top:4px;padding-bottom:22px}
.hkhero .bc a,.hkhero .bc span{color:#cbd5e1}
.hkhero .uhero{padding:70px 0 6px}
.hkhero .uhero::after{display:none}
.hkhero .uhero h1{font-size:clamp(32px,5vw,54px);text-shadow:0 4px 30px rgba(0,0,0,.45)}
.hkhero .uhero h1 em{background:linear-gradient(135deg,#fff 30%,#cbd5e1)}
.hkhero .uhero h1 em,.hkhero .uhero h1 b{-webkit-background-clip:text;background-clip:text}
.hkhero .lede{color:#d5dde8;font-size:15px;text-shadow:0 1px 14px rgba(0,0,0,.7)}
.hkp .ucard,.hkp .statbar,.hkp .ufind{background:rgba(13,17,24,.72);
 -webkit-backdrop-filter:blur(16px) saturate(140%);backdrop-filter:blur(16px) saturate(140%);
 border-color:rgba(148,163,184,.13);box-shadow:0 18px 50px -20px rgba(0,0,0,.6)}
.hkp .ufind{background:linear-gradient(135deg,rgba(0,220,130,.12),rgba(13,17,24,.72))}
.hkp .statbar{margin-bottom:0}
.hkp .statbar .v{font-size:23px}
.hkp .ucard{border-radius:16px;padding:22px 24px}
.hkp .ucard h2{font-size:18px}
.hkp .ucard .sub{font-size:12.5px;color:var(--tm)}
.hkp table.ut{font-size:13.5px}
.hkp table.ut th{background:rgba(8,11,17,.9);color:#a8b3c4;font-size:12.5px;font-weight:600;
 text-transform:none;letter-spacing:.02em;padding:12px 8px}
.hkp table.ut td{padding:11px 8px;border-bottom:1px solid rgba(148,163,184,.08)}
.hkp table.ut .nm{background:rgba(13,17,24,.97)}
.hkp table.ut tbody tr:hover td{background:rgba(255,255,255,.035)}
.hkp table.ut .dt{font-size:12px;padding-left:4px;padding-right:4px;color:var(--tm)}
.hkp table.hkup th.dt{font-size:12px}
.hkp table.ut .mg{text-align:center}
.hkp table.hkup tr.end td,.hkp table.hkup tr.end td *{color:#7f879c!important}
.hkp tr.end .heat{filter:grayscale(1);opacity:.75}.hkp tr.end .sch{filter:grayscale(1)}
.hkp .co{font-weight:600;color:var(--tb)}
.hkp a.pros{color:inherit;text-decoration:none;border-bottom:1px dashed rgba(148,163,184,.35)}
.hkp a.pros:hover{color:var(--g);border-color:var(--g)}
.hkp .dash{color:var(--td);margin:0 1px}
.hkp small.pp{display:inline-block;margin-left:5px;color:var(--td);font-size:10.5px}
.hkp small.pp.up{color:#c4b5fd;font-weight:700}
.heat{display:inline-flex;align-items:baseline;justify-content:center;gap:1px;min-width:78px;
 padding:5px 10px;border-radius:9px;font:700 15.5px/1.15 'Space Mono',monospace;letter-spacing:-.03em}
.heat small{font:600 11px 'DM Sans','Noto Sans SC',sans-serif;margin-left:2px;opacity:.85}
.heat.sm{min-width:0;padding:3px 8px;font-size:12.5px;border-radius:7px}
.heat.h0{background:rgba(100,116,139,.16);color:#94a3b8;box-shadow:inset 0 0 0 1px rgba(148,163,184,.2)}
.heat.h1{background:rgba(56,189,248,.14);color:#8bd8fd;box-shadow:inset 0 0 0 1px rgba(56,189,248,.3)}
.heat.h2{background:rgba(250,204,21,.15);color:#fde68a;box-shadow:inset 0 0 0 1px rgba(250,204,21,.32)}
.heat.h3{background:rgba(249,115,22,.22);color:#fed7aa;box-shadow:inset 0 0 0 1px rgba(249,115,22,.45)}
.heat.h4{background:linear-gradient(135deg,rgba(244,63,94,.5),rgba(217,70,239,.42));color:#fff;
 box-shadow:inset 0 0 0 1px rgba(251,113,133,.6),0 0 18px -4px rgba(244,63,94,.55)}
.heatlg{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:0 0 12px}
.heatlg .hl{font-size:12px;color:var(--tm);margin-right:4px}
.sch{display:inline-block;font-size:11.5px;font-weight:700;padding:2px 7px;border-radius:6px;
 margin-right:4px;white-space:nowrap;cursor:help}
.sch.sb{background:rgba(45,212,191,.13);color:#5eead4}
.sch.sa{background:rgba(96,165,250,.15);color:#93c5fd}
.sch.s18c{background:rgba(167,139,250,.17);color:#c4b5fd}
.sch.s18a{background:rgba(244,114,182,.15);color:#f9a8d4}
.hkmo{display:none;margin:14px auto 0;padding:9px 24px;border:1px solid #2b2e58;border-radius:99px;background:none;color:#d3d5f0;font:500 14px 'Noto Sans SC',sans-serif;cursor:pointer}
@media(max-width:760px){.hkhero .uhero{padding-top:44px}.hkp .ucard{padding:16px 14px}
 .heat{min-width:64px;font-size:14px}
 .hkp .cards,.hkp .cards tbody{display:block}.hkp .cards thead{display:none}
 .hkp .cards tr{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:5px 10px;padding:12px 0;border-bottom:1px solid #2b2e58}
 .hkp .cards tr td[data-l]{display:block;grid-column:span 3;padding:0;border:0!important;background:none!important;text-align:left!important;white-space:normal;font-size:14px;line-height:1.5;min-width:0}
 .hkp .cards td[data-l]::before{content:attr(data-l);display:block;font:500 12px/1.5 'Noto Sans SC',sans-serif;color:#8487b3}
 .hkp .cards tr td:nth-child(-n+2)::before,.hkp .hkup td:nth-child(4)::before,.hkp .hkup td.mg::before,.hkp .hkls td:nth-child(3)::before{display:none}
 .hkp .hkup tr td:nth-child(2),.hkp .hkls tr td:nth-child(2){grid-area:1/1/2/9;font-size:17px;font-weight:700}
 .hkp .hkup tr td:nth-child(1),.hkp .hkls tr td:nth-child(1){grid-area:2/1/3/4;color:#8487b3!important}
 .hkp .hkup tr td:nth-child(4){grid-area:2/4/3/9}
 .hkp .hkup tr td.mg{grid-area:1/9/3/13;align-self:center;text-align:right!important}
 .hkp .hkup tr:not(.end) td:nth-child(n+6):nth-child(-n+8){grid-column:span 4}
 .hkp .hkup.cards tr td.ind{display:none}.hkp .hkup tr td:nth-child(n+9){align-self:end}
 .hkp .hkup tr.end td:nth-child(n+7):nth-child(-n+9),.hkp .hkup tr.no td:nth-child(n+4):nth-child(-n+9){display:none}
 .hkp .hkls tr td:nth-child(3){grid-area:2/4/3/9;color:#8487b3!important}
 .hkp .hkls tr td:nth-child(n+4):nth-child(-n+6){display:none}
 .hkp .hkls tr td:nth-child(10),.hkp .hksp tr td:nth-child(4){grid-area:1/9/3/13;text-align:right!important;font-size:19px;font-weight:700}
 .hkp .hksp tr td:nth-child(1){grid-area:1/1/2/9;font-size:15.5px}
 .hkp .hksp tr td:nth-child(2){grid-area:2/1/3/4}.hkp .hksp tr td:nth-child(2)::before{display:block}
 .hkp .hksp tr td:nth-child(3){grid-area:2/4/3/9}
 .hkp .hksp tr td:nth-child(n+5){font-size:13px!important}.hkp .hksp tr td:nth-child(6){grid-column:span 5}.hkp .hksp tr td:nth-child(7){grid-column:span 4}
 .hkp .tw:not(.all) .hkls tr:nth-child(n+9){display:none}.hkp .hkmo{display:block}
 .hkp .cards td[colspan]{grid-column:1/-1}}
"""


def shell(lang, title, desc, path, current, extra_css=""):
    h = g.head(title, desc, path, lang)
    h = h.replace("</head>", f"<style>{PAGE_CSS}{extra_css}</style></head>")
    h += g.nav(lang, current=current, path=path)
    return h


def unlock_firms(d, lang):
    """Which companies, largest first: every expiry of the next twelve months worth 1亿元 or more."""
    import unlock_table as ut
    zh = lang == "zh"
    f = json.load(open(os.path.join(ROOT, "data", "unlock_firms.json"), encoding="utf-8"))
    R = f["rows"]
    tot = d["grand_total"] or 1
    own = set(os.listdir(os.path.join(ROOT, "zh", "a-share", "stock")))
    KEN = {"原股东": "pre-IPO holders", "战略配售": "strategic placement", "网下配售": "institutional placement", "定增": "private placement", "股权激励": "staff awards", "追加承诺": "extended pledge", "股改": "share reform", "其他": "other"}
    BEN = {"沪市主板": "Shanghai Main", "深市主板": "Shenzhen Main", "创业板": "ChiNext", "科创板": "STAR", "北交所": "Beijing"}
    money = lambda v: (f"{v / 1e4:.2f} 万亿元" if v >= 1e4 else f"{v:,.0f} 亿元" if v >= 10 else f"{v:.1f} 亿元") if zh else (f"¥{v / 1e4:.2f}tn" if v >= 1e4 else f"¥{v / 10:,.1f}bn" if v >= 10 else f"¥{v * 100:,.0f}m")  # noqa: E731
    share = lambda v: (f"{v:,.2f} 亿股" if v >= 1 else f"{v * 1e4:,.0f} 万股") if zh else (f"{v / 10:.2f}bn" if v >= 10 else f"{v * 100:,.1f}m")  # noqa: E731
    rows = []
    for x in R:
        nm = f'<a href="/zh/a-share/stock/{x["c"]}.html">{esc(x["n"])}</a>' if zh and x["c"] + ".html" in own else f'<b>{esc(x["n"])}</b>'
        kd = x["k"] if zh else ", ".join(KEN[k] for k in x["k"].split("、"))
        rows.append(dict(f=[x["d"][:7], x["b"]], c=[(f'{nm}<small>{x["c"]}</small>', x["n"]), (x["d"], x["d"]), (money(x["v"]), x["v"]), (share(x["sh"]), x["sh"]),
                         (f'{x["fr"]:,.1f}%' if x["fr"] else "—", x["fr"] or ""), (kd, None), (x["b"] if zh else BEN[x["b"]], None)]))
    cols = (["公司", "解禁日", "解禁市值", "解禁股数", "占解禁前流通股", "类型", "板块"] if zh else ["Company", "Date", "Value", "Shares", "% of float before", "Held by", "Board"])
    ms = sorted({x["d"][:7] for x in R})
    a, b, c = R[:3]
    t10 = sum(x["v"] for x in R[:10]) / tot * 100
    if zh:
        sub = (f'截至 {f["asof"]}，未来 12 个月解禁最多的是{a["n"]}（{a["d"]}，{money(a["v"])}），其次是{b["n"]}（{money(b["v"])}）和{c["n"]}（{money(c["v"])}），前十批占全部的 {t10:.0f}%。'
               f'下表是 1 亿元以上的 {len(R)} 批，按解禁市值排序，按最近收盘价计算。')
    else:
        sub = (f'As of {f["asof"]}, the largest expiry of the next 12 months is {a["n"]} ({a["c"]}) on {a["d"]}, {money(a["v"])}, then {b["n"]} ({money(b["v"])}) and {c["n"]} ({money(c["v"])}); the ten largest make up {t10:.0f}% of the total. '
               f'The table lists the {len(R)} worth ¥100m or more, largest first, at the latest close.')
    flt = [("全部月份" if zh else "All months", [(m, f"{m[:4]} 年 {int(m[5:])} 月" if zh else m) for m in ms]), ("全部板块" if zh else "All boards", [(b, b if zh else BEN[b]) for b in d["boards"]])]
    return (f'<section class="ucard" id="firms"><h2>{"哪些公司解禁，解禁多少" if zh else "Which companies, and how much"}</h2><p class="sub">{esc(sub)}</p>'
            + ut.table(lang, "ufirms", list(zip(cols, ["n", "", "on", "s", "", "t s", "t s"])), rows, flt) + "</section>")


def gen_unlock(lang):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    path = f'{p}/a-share/unlock/'
    d = json.load(open(UNLOCK, encoding="utf-8"))
    zh = lang == 'zh'
    this_m = d["window"]["this_month"]

    fut = {mo: v for mo, v in d["month_total"].items() if mo >= this_m}
    heaviest = max(fut, key=lambda m: fut[m]) if fut else this_m
    biggest = max(d["board_total"], key=lambda b: d["board_total"][b])
    fwd, past = d["grand_total"], d["past_total"]
    delta = (fwd / past - 1) * 100 if past else 0

    kpis = [
        (fmt(fwd) + ("亿" if zh else "亿"), ""),
        ((fmt(past) + "亿") if zh else f"¥{past / 1e4:.2f}tn", ""),
        (f"{int(heaviest[:4])} 年 {int(heaviest[5:])} 月" if zh else heaviest, (f"{fmt(fut.get(heaviest, 0))} 亿元" if zh else f"¥{fut.get(heaviest, 0) / 10:,.0f}bn")),
        (fmt(d.get("companies_fwd", d.get("companies", 0))), L["kpi_sub"][3]),
    ]

    tmpl = L["find_more"] if delta >= 0 else L["find_less"]
    ratio = d["float_ratio"].get(biggest)
    finding = tmpl.format(pct=f"{abs(delta):.0f}", fwd=fmt(fwd) if zh else f"¥{fwd / 1e4:.2f}tn", past=fmt(past) if zh else f"¥{past / 1e4:.2f}tn",
                          top=f"{d['board_share'][biggest]:.0f}",
                          topname=(biggest if zh else d["boards_en"][biggest]),
                          ratio=(f"{ratio:.0f}" if ratio is not None else "—"))

    h = shell(lang, L["u_title"], L["u_desc"], path, '/a-share/unlock/')
    h += '<div class="wrapx">'
    big = (f'{fwd / 1e4:.2f}<span>万亿</span>' if zh else f'¥{fwd / 1e4:.2f}<span>tn</span>')
    h += zd.top([f'<a href="{p}/">{esc(L["back"])}</a>', f'<a href="{p}/a-share/">{esc(L["hub_a"])}</a>', f'<span>{esc(L["u_h1b"])}</span>'],
                esc(L["u_h1a"]) + ("" if zh else " ") + esc(L["u_h1b"]), esc(L["u_lede"]), big, esc(L["kpi"][0]) + ("，元" if zh else ""))
    h += (f'<div class="dlg"><span><i style="--c:#a684e6"></i>{esc(L["u_lg_next"])}</span><span><i style="background:rgba(74,77,134,.16);box-shadow:inset 0 0 0 1px #4a4d86"></i>'
          f'{esc(L["u_lg_past"])}</span></div>') + chart_months(d, lang)
    h += '<div class="statbar">'
    for lab, (val, sub) in list(zip(L["kpi"], kpis))[1:]:
        h += (f'<div><div class="k">{esc(lab)}</div><div class="v">{esc(val)}</div>'
              + (f'<div class="s">{esc(sub)}</div>' if sub else '') + '</div>')
    h += f'</div><p class="find">{finding}</p>'

    def block(t, s, body, cls="ucard"):
        return f'<section class="{cls}"><h2>{esc(L[t])}</h2><p class="sub">{esc(L[s])}</p>{body}</section>'

    h += unlock_firms(d, lang)
    h += block("u_c3", "u_c3s", chart_boards(d, lang, "ratio"), "dlt")
    h += block("u_c2", "u_c2s", chart_boards(d, lang, "abs")) + block("u_tbl1", "u_tbl1s", summary_table(d, lang)) + block("u_tbl2", "u_tbl2s", matrix_table(d, lang))

    mfile = os.path.join(ROOT, "data", "unlock_months.json")
    if zh and os.path.exists(mfile):
        ms = json.load(open(mfile, encoding="utf-8")).get("months") or []
        if ms:
            h += ('<section class="dlt"><h2>按月查看解禁明细</h2><p class="sub">每个月一页，列出全部解禁批次，'
                  '按解禁市值排序；有单独页面的公司可以点进去看估值和业绩。</p><div class="umonths">'
                  + "".join(f'<a href="/zh/a-share/unlock/{m}/">{int(m[:4])} 年 {int(m[5:])} 月'
                            + (f'<small>{fmt(d["month_total"][m])} 亿</small>' if m in d["month_total"] else "") + '</a>' for m in ms)
                  + '</div></section>')
    h += f'<p class="unote">{esc(L["src"])}</p>'
    h += (f'<p class="unote">{"数据截至" if zh else "Data as of"} {d["asof"]} · '
          f'{d["records"]:,} {"条解禁记录" if zh else "expiry records"} · '
          f'{d["window"]["start"][:7]} → {d["window"]["end"][:7]}</p>')
    h += '</div>'
    h += g.footer(lang)
    h += ('<script type="application/ld+json">' + json.dumps(seo.dataset_fix({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": L["u_title"].split(" | ")[0], "description": L["u_desc"],
        "url": f"https://zxcapitalgroup.com{path}",
        "creator": {"@type": "Organization", "name": "ZX Capital"},
        "isAccessibleForFree": True,
    }, lang), ensure_ascii=False) + '</script></body></html>')
    import unlock_table
    h = zui.reskin(h, lang, path, '/a-share/unlock/', **unlock_table.FILES)
    g.page(path.strip('/') + '/index.html', h)
    return path


def gen_hkipo(lang):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    path = f'{p}/hk/ipo/'
    d = merge_margin(merge_facts(json.load(open(HKIPO, encoding="utf-8"))))
    zh = lang == 'zh'
    st = d["stats"]
    has_facts = any(r.get("facts_conf") for r in d["upcoming"] + d["listed"])

    kpis = [str(n_open(d)), str(st["listed_n"]),
            (f'{st["win_rate"]:.0f}%' if st["win_rate"] is not None else "—"),
            (f'{st["avg_day1"]:+.1f}%' if st["avg_day1"] is not None else "—")]

    h = shell(lang, L["hk_i_title"], L["hk_i_desc"], path, '/hk/ipo/', HK_CSS)
    h = h.replace("<body", '<body class="hkp"', 1)
    h += '<div class="hkmain">'
    h += '<section class="hkhero"><div class="wrapx">'
    h += (f'<div class="bc" style="margin:22px 0 0"><a href="{p}/">{esc(L["back"])}</a> '
          f'<span>/</span> <a href="{p}/hk/">{esc(L["hub_h"])}</a> <span>/</span> '
          f'<span>{esc(L["hk_h1b"])}</span></div>')
    h += (f'<header class="uhero"><h1>{esc(L["hk_h1a"])}{"" if zh else " "}{esc(L["hk_h1b"])}</h1>'
          f'<p class="lede">{esc(L["hk_i_lede"])}</p></header>')

    if st["scored_n"] and st["hot_avg_day1"] is not None and st["cold_avg_day1"] is not None:
        h += ('<div class="ufind"><span class="ic">📌</span><p>'
              + L["hk_find"].format(n=st["scored_n"], hot=st["hot_n"],
                                    hotd=st["hot_avg_day1"], cold=st["cold_n"],
                                    coldd=st["cold_avg_day1"], wr=st["win_rate"]) + '</p></div>')

    h += '<div class="statbar">'
    for lab, val in zip(L["hk_kpi"], kpis):
        h += f'<div><div class="k">{esc(lab)}</div><div class="v">{esc(val)}</div></div>'
    h += ('</div></div><div class="hkcredit">' + ("照片：" if zh else "Photo: ")
          + '<a href="https://commons.wikimedia.org/wiki/File:Kowloon_Waterfront,_Hong_Kong,'
            '_2013-08-09,_DD_05.jpg" target="_blank" rel="noopener">Diego Delso, delso.photo, '
            'CC BY-SA 3.0</a></div></section><div class="wrapx" style="padding-top:24px">')

    blocks = [(L["hk_c_open"], L["hk_c_opens"], table_upcoming(d, lang))]
    sc = chart_oversub(d, lang)
    if sc:
        blocks.append((L["hk_c_scat"], L["hk_c_scats"], '<div class="svgwrap">' + sc + '</div>'))
    blocks.append((L["hk_c_hist"], L["hk_c_hists"], table_listed(d, lang)))
    tool = (f'<div class="fxbar"><span class="fxlab">{esc(L["f_over"][:0] or "")}</span>'
            f'<div class="seg2" id="fx-pick"></div>'
            f'<div class="seg2" id="fx-out" style="margin-left:auto"></div></div>'
            f'<p class="fxnote" id="fx-note"></p>'
            f'<div class="svgwrap" id="fx-chart"></div>'
            f'<div class="tw" id="fx-buckets"></div>')
    blocks.append((L["hk_c_fx"], L["hk_c_fxs"], tool))
    if d.get("sponsors"):
        blocks.append((L["hk_c_sp"], L["hk_c_sps"], table_sponsors(d, lang)))
    for title, sub, body in blocks:
        h += (f'<section class="ucard"><h2>{esc(title)}</h2>'
              f'<p class="sub">{esc(sub)}</p>{t2s(body) if zh else body}</section>')

    h += f'<p class="unote">{esc(L["hk_src"])}</p>'
    h += (f'<p class="unote">{"数据截至" if zh else "Data as of"} {d["asof"]}'
          + (f'{"，孖展倍数更新于" if zh else "; margin multiples as of"} {hkt(d["margin_changed"])}'
             f'{"（香港时间）" if zh else " HKT"}' if d.get("margin_changed") else '') + '</p>')
    h += ('<p class="unote">' + ("背景照片：" if zh else "Background photo: ")
          + '<a href="https://commons.wikimedia.org/wiki/File:Kowloon_Waterfront,_Hong_Kong,_2013-08-09,_DD_05.jpg" '
            'target="_blank" rel="noopener" style="color:inherit">Diego Delso, delso.photo / Wikimedia Commons</a>，'
          '<a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener" '
          'style="color:inherit">CC BY-SA 3.0</a>' + ("（已裁切缩放）" if zh else " (cropped, resized)")
          + '</p>')
    h += '</div></div>'
    h += g.footer(lang)

    factors = [
        dict(k="oversub", label=L["f_over"], log=True,
             cuts=[10, 100], labels=[f'<10x', '10-100x', '>100x']),
        dict(k="hit_rate", label=L["f_hit"],
             cuts=[10, 50], labels=['<10%', '10-50%', '>50%']),
        dict(k="lot_cost", label=L["f_lot"],
             cuts=[3000, 6000], labels=['<3k', '3-6k', '>6k']),
        dict(k="mcap_hi", label=L["f_mcap"], log=True,
             cuts=[50, 200], labels=[f'<50{"亿" if lang == "zh" else "e8"}',
                                     '50-200', '>200']),
        dict(k="lot", label=L["f_lotsz"],
             cuts=[100, 500], labels=['<100', '100-500', '>500']),
        # the listed table carries no sector column, so the sixth factor is
        # the offer price itself, which it does carry
        dict(k="offer_hi", label=L["f_price"],
             cuts=[10, 50], labels=['<10', '10-50', '>50']),
    ]
    tooljs = (FACTOR_JS.replace("__L__", json.dumps(L["fx"], ensure_ascii=False))
                       .replace("__D__", json.dumps({"listed": d["listed"]},
                                                    ensure_ascii=False))
                       .replace("__F__", json.dumps(factors, ensure_ascii=False)))
    h += f'<script>{tooljs}</script>'
    h += ('<script type="application/ld+json">' + json.dumps(seo.dataset_fix({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": L["hk_i_title"].split(" | ")[0], "description": L["hk_i_desc"],
        "url": f"https://zxcapitalgroup.com{path}",
        "creator": {"@type": "Organization", "name": "ZX Capital"},
        "isAccessibleForFree": True,
    }, lang), ensure_ascii=False) + '</script></body></html>')
    h = zui.reskin(h, lang, path, '/hk/ipo/', js=("pshare.js",))
    g.page(path.strip('/') + '/index.html', h)
    return path


def main():
    g.OUT = ROOT
    made = []
    hk_only = "--hk-only" in sys.argv[1:]
    for lang in ("en", "zh"):
        if not hk_only:
            made.append(gen_unlock(lang))
        made.append(gen_hkipo(lang))
    for m in made:
        print(f"  wrote {m}")
    print(f"\n{len(made)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
