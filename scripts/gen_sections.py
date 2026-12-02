#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the three market sections and the A-share lockup-expiry page.

    /a-share/          /a-share/unlock/          /hk/          /us/
    plus the /zh/ mirror of each.

The charts are server-rendered SVG: the data changes once a day, so there is
nothing for the browser to fetch, the numbers are in the HTML for search
engines, and the page works with scripting off.

    python scripts/gen_sections.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_argv, sys.argv = sys.argv, ["gen_sections"]
os.chdir(ROOT)
import generate_site as g  # noqa: E402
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
const INK='#00dc82', BAD='#f45c74';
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
    s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="6" fill="'+(up?'rgba(0,220,130,.45)':'rgba(244,92,116,.4)')+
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
                 f'fill="{"rgba(0,220,130,.45)" if up else "rgba(244,92,116,.4)"}" '
                 f'stroke="{INK if up else "#f45c74"}" stroke-width="1.5">'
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


def table_upcoming(d, lang):
    zh = lang == "zh"
    facts = any(r.get("facts_conf") for r in d["upcoming"])
    hdr = (["代號", "公司", "行業", "招股價", "每手", "一手股價", "入場費", "上市市值"] if zh
           else ["Code", "Company", "Sector", "Range", "Lot", "1 lot", "Entry fee", "Mkt cap"])
    hdr += (["基石%", "綠鞋", "公配%"] if zh else ["Cornerstone", "Greenshoe", "Public"]) if facts else []
    hdr += (["截止日", "暗盤", "上市日"] if zh else ["Closes", "Grey", "Lists"])
    h = ['<div class="tw"><table class="ut"><thead><tr>']
    for i, x in enumerate(hdr):
        h.append(f'<th style="text-align:{"left" if i < 3 else "right"}">{x}</th>')
    h.append('</tr></thead><tbody>')
    if not d["upcoming"]:
        h.append(f'<tr><td colspan="{len(hdr)}" style="text-align:center;color:var(--td);'
                 f'padding:26px">{"当前没有正在招股的新股" if zh else "Nothing in subscription right now"}</td></tr>')
    for r in d["upcoming"]:
        lot_cost = ("—" if not r.get("lot_cost_lo") else
                    (fmt(r["lot_cost_lo"]) if r["lot_cost_lo"] == r["lot_cost_hi"]
                     else f'{fmt(r["lot_cost_lo"])}–{fmt(r["lot_cost_hi"])}'))
        h.append(f'<tr><td class="nm" style="color:var(--g)">{esc(r["code"])}</td>'
                 f'<td>{esc(r["name"])}</td>'
                 f'<td style="color:var(--tm)">{esc(r.get("industry") or "—")}</td>'
                 f'<td class="num">{esc(r.get("price") or "—")}</td>'
                 f'<td class="num">{fmt(r["lot"]) if r.get("lot") else "—"}</td>'
                 f'<td class="num">{lot_cost}</td>'
                 f'<td class="num" style="font-weight:700">'
                 f'{fmt(r["entry_fee"]) if r.get("entry_fee") else "—"}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("mcap") or "—")}</td>'
                 + (fact_cells(r, zh) if facts else '') +
                 f'<td class="num">{esc(r.get("close_date") or "—")}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("grey_date") or "—")}</td>'
                 f'<td class="num">{esc(r.get("list_date") or "—")}</td></tr>')
    h.append('</tbody></table></div>')
    return ''.join(h)


def table_listed(d, lang):
    zh = lang == "zh"
    hdr = (["代號", "公司", "上市日", "招股價", "上市市值", "一手股價", "超購", "中籤率",
            "穩中一手", "首日", "累積"] if zh
           else ["Code", "Company", "Listed", "Offer", "Mkt cap", "1 lot", "Sub x",
                 "Allocation", "1 lot odds", "Day 1", "Since"])
    h = ['<div class="tw"><table class="ut"><thead><tr>']
    for i, x in enumerate(hdr):
        h.append(f'<th style="text-align:{"left" if i < 3 else "right"}">{x}</th>')
    h.append('</tr></thead><tbody>')
    for r in d["listed"]:
        def pc(v):
            if v is None:
                return '<td class="num">—</td>'
            col = "#5ff0b4" if v > 0 else ("#f45c74" if v < 0 else "var(--t)")
            return f'<td class="num" style="color:{col};font-weight:600">{v:+.1f}%</td>'
        h.append(f'<tr><td class="nm" style="color:var(--g)">{esc(r["code"])}</td>'
                 f'<td>{esc(r["name"])}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("list_date") or "—")}</td>'
                 f'<td class="num">{esc(r.get("offer_price") or "—")}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("mcap") or "—")}</td>'
                 f'<td class="num">{fmt(r["lot_cost"]) if r.get("lot_cost") else "—"}</td>'
                 f'<td class="num" style="font-weight:700">'
                 f'{fmt(r["oversub"], 1) + "x" if r.get("oversub") else "—"}</td>'
                 f'<td class="num">{str(r["hit_rate"]) + "%" if r.get("hit_rate") is not None else "—"}</td>'
                 f'<td class="num" style="color:var(--tm)">{esc(r.get("safe_lots") or "—")}</td>'
                 + pc(r.get("day1")) + pc(r.get("cum")) + '</tr>')
    h.append('</tbody></table></div>')
    return ''.join(h)


def table_sponsors(d, lang):
    zh = lang == "zh"
    hdr = (["保薦人", "參與", "首日勝率", "平均首日", "平均累積", "最佳", "最差"] if zh
           else ["Sponsor", "Deals", "Day-1 win rate", "Avg day 1", "Avg since",
                 "Best", "Worst"])
    h = ['<div class="tw"><table class="ut"><thead><tr>']
    for i, x in enumerate(hdr):
        h.append(f'<th style="text-align:{"left" if i == 0 or i >= 5 else "right"}">{x}</th>')
    h.append('</tr></thead><tbody>')
    for r in d.get("sponsors", []):
        def pc(v):
            if v is None:
                return '<td class="num">—</td>'
            col = "#5ff0b4" if v > 0 else "#f45c74"
            return f'<td class="num" style="color:{col};font-weight:600">{v:+.1f}%</td>'
        wr = r.get("win_rate")
        wrc = "#5ff0b4" if (wr or 0) >= 50 else "#f45c74"
        h.append(f'<tr><td class="nm">{esc(r["name"])}</td>'
                 f'<td class="num">{r["deals"]}</td>'
                 f'<td class="num" style="color:{wrc}">{wr:.0f}%</td>'
                 + pc(r.get("avg_day1")) + pc(r.get("avg_cum")) +
                 f'<td style="color:var(--tm);font-size:11.5px">{esc(r.get("best") or "—")}'
                 f'{f" {r['best_day1']:+.0f}%" if r.get("best_day1") is not None else ""}</td>'
                 f'<td style="color:var(--tm);font-size:11.5px">{esc(r.get("worst") or "—")}'
                 f'{f" {r['worst_day1']:+.0f}%" if r.get("worst_day1") is not None else ""}</td></tr>')
    h.append('</tbody></table></div>')
    return ''.join(h)


def chart_months(d, lang):
    """Twenty-four months: the year behind, then the year ahead.

    The past half is drawn hollow and the future solid, with a marker at the
    turn, so the comparison the user actually makes — is the coming year heavy
    or light — is the first thing the shape says.
    """
    months, totals = d["months"], d["month_total"]
    this_m = d["window"]["this_month"]
    W, H = 980, 320
    ml, mr, mt, mb = 58, 14, 26, 50
    iw, ih = W - ml - mr, H - mt - mb
    top = max(totals.values()) or 1
    step = iw / len(months)
    bw = min(28, step * 0.64)

    import math
    raw = top / 5
    mag = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1
    tstep = next((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), 10 * mag)
    ticks, t = [], 0.0
    while t <= top * 1.001:
        ticks.append(t)
        t += tstep

    zh = lang == "zh"
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="'
         f'{"每月解禁规模" if zh else "Monthly lockup expiries"}">']
    for v in ticks:
        y = mt + ih - v / top * ih
        s.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+iw}" y2="{y:.1f}" '
                 f'stroke="rgba(255,255,255,.05)"/>')
        s.append(f'<text x="{ml-9}" y="{y+3.5:.1f}" text-anchor="end" fill="#64748b" '
                 f'font-size="10" font-family="monospace">{fmt(v)}</text>')

    # the turn between past and future
    idx = months.index(this_m) if this_m in months else len(months) // 2
    dx = ml + idx * step
    s.append(f'<line x1="{dx:.1f}" y1="{mt-6}" x2="{dx:.1f}" y2="{mt+ih}" '
             f'stroke="rgba(0,220,130,.45)" stroke-width="1.5" stroke-dasharray="4 4"/>')
    s.append(f'<text x="{dx+6:.1f}" y="{mt-11:.1f}" fill="{INK}" font-size="10.5" '
             f'font-weight="700">{"今天" if zh else "today"}</text>')

    for i, mo in enumerate(months):
        v = totals[mo]
        h = v / top * ih
        x = ml + i * step + (step - bw) / 2
        y = mt + ih - h
        past = mo < this_m
        if past:
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(h,1):.1f}" '
                     f'rx="3" fill="rgba(0,220,130,.13)" stroke="rgba(0,220,130,.45)" '
                     f'stroke-width="1"><title>{mo}  {fmt(v)}{"亿元" if zh else "亿 CNY"}'
                     f'{"（已过）" if zh else " (past)"}</title></rect>')
        else:
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(h,1):.1f}" '
                     f'rx="3" fill="{INK}" opacity=".85">'
                     f'<title>{mo}  {fmt(v)}{"亿元" if zh else "亿 CNY"}</title></rect>')
        if v > top * 0.55:
            s.append(f'<text x="{x+bw/2:.1f}" y="{y-7:.1f}" text-anchor="middle" '
                     f'fill="#e2e8f0" font-size="10" font-weight="700" '
                     f'font-family="monospace">{fmt(v)}</text>')
        if i % 2 == 0 or len(months) <= 14:
            s.append(f'<text x="{x+bw/2:.1f}" y="{mt+ih+16:.1f}" text-anchor="middle" '
                     f'fill="#64748b" font-size="9" font-family="monospace">{mo[2:]}</text>')
    s.append(f'<line x1="{ml}" y1="{mt+ih}" x2="{ml+iw}" y2="{mt+ih}" stroke="rgba(255,255,255,.14)"/>')
    s.append(f'<text x="{ml+iw/2}" y="{H-8}" text-anchor="middle" fill="#94a3b8" font-size="11">'
             f'{"解禁市值（亿元）" if zh else "Unlock value (100M CNY)"}</text>')
    s.append('</svg>')
    return ''.join(s)


def chart_boards(d, lang, metric):
    """metric 'abs' = 12-month total; 'ratio' = that total over the board's float."""
    zh = lang == "zh"
    if metric == "ratio":
        vals = {b: d["float_ratio"].get(b) for b in d["boards"]}
        have = [b for b in d["boards"] if vals[b] is not None]
        order = sorted(have, key=lambda b: -vals[b]) + [b for b in d["boards"] if vals[b] is None]
    else:
        vals = d["board_total"]
        order = sorted(d["boards"], key=lambda b: -vals[b])
    top = max([v for v in vals.values() if v] or [1])

    W, row, gap = 980, 40, 11
    ml, mr, mt = 112, 186, 8
    H = mt + len(order) * (row + gap)
    iw = W - ml - mr
    s = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="'
         f'{"分板块解禁" if zh else "Lockup expiries by board"}">']
    for i, b in enumerate(order):
        v = vals[b]
        y = mt + i * (row + gap)
        name = b if zh else d["boards_en"][b]
        s.append(f'<text x="{ml-12}" y="{y+row/2+4.5:.1f}" text-anchor="end" fill="#e2e8f0" '
                 f'font-size="12.5">{esc(name)}</text>')
        s.append(f'<rect x="{ml}" y="{y}" width="{iw}" height="{row}" rx="5" '
                 f'fill="rgba(255,255,255,.032)"/>')
        if v is None:
            s.append(f'<text x="{ml+14}" y="{y+row/2+4.5:.1f}" fill="#5a6678" font-size="11.5">'
                     f'{"交易所数据不可得" if zh else "exchange data unavailable"}</text>')
            continue
        w = max(v / top * iw, 3)
        s.append(f'<rect x="{ml}" y="{y}" width="{w:.1f}" height="{row}" rx="5" '
                 f'fill="{INK}" opacity=".82"/>')
        if metric == "ratio":
            s.append(f'<text x="{ml+iw+12}" y="{y+row/2+5:.1f}" fill="#f1f5f9" font-size="14" '
                     f'font-weight="700" font-family="monospace">{v:.2f}%</text>')
            mvv = (d["market_value"].get(b) or {}).get("float")
            if mvv:
                s.append(f'<text x="{ml+iw+76}" y="{y+row/2+5:.1f}" fill="#64748b" '
                         f'font-size="10.5" font-family="monospace">'
                         f'/ {fmt(mvv)}{"亿" if zh else "亿"}</text>')
        else:
            s.append(f'<text x="{ml+iw+12}" y="{y+row/2+5:.1f}" fill="#f1f5f9" font-size="13.5" '
                     f'font-weight="700" font-family="monospace">{fmt(v)}</text>')
            s.append(f'<text x="{ml+iw+104}" y="{y+row/2+5:.1f}" fill="{INK}" font-size="12" '
                     f'font-family="monospace">{d["board_share"][b]:.1f}%</text>')
    s.append('</svg>')
    return ''.join(s)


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
        u_title="A-Share Lockup Expiries - 12 Months Back and Forward | ZX Capital",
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
        u_c2s="Next twelve months, 100M CNY, with each board's share of the total",
        u_c3="Measured against the board's own size",
        u_c3s="Next twelve months as a percentage of that board's free-float market value "
              "— the number that says where the pressure is actually heaviest",
        u_tbl1="Board summary", u_tbl1s="100M CNY",
        u_tbl2="Board by month", u_tbl2s="100M CNY; greyed columns are already past, — means nothing scheduled",
        kpi=["Next 12 months", "Past 12 months", "Heaviest month", "Companies"],
        kpi_sub=["", "", "", "in the next 12 months"],
        find_more="The coming year is <b>{pct}% heavier</b> than the one behind it "
                  "({fwd} vs {past} 亿). The STAR Market alone carries <b>{top}%</b> of it, "
                  "equal to <b>{ratio}%</b> of its entire free float.",
        find_less="The coming year is <b>{pct}% lighter</b> than the one behind it "
                  "({fwd} vs {past} 亿). The largest share sits with {topname}, at <b>{top}%</b>.",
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
        hk_i_lede="What you can subscribe to now, and what happened to the last twenty "
                  "that listed. Entry cost is for one lot at the top of the range; the "
                  "allocation rate is the odds of being filled on a one-lot application.",
        hk_c_open="Open for subscription", 
        hk_c_opens="Entry cost is one lot at the top of the price range",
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
                "below 100x averaged <b>{coldd:+.0f}%</b>. Half opened above the offer price.",
        hk_src="Source: AAStocks IPO pages, rebuilt daily. Subscription multiples and "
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
        u_title="A股限售解禁日历 - 前后各12个月 | ZX Capital",
        u_desc="A股限售股解禁规模，未来 12 个月与过去 12 个月对照，按沪深主板、创业板、科创板、"
               "北交所分板块，并折算为占各板块流通市值的比例。",
        u_h1a="A股", u_h1b="解禁日历",
        u_lede="限售股解除限售的节奏，往前看十二个月，往后看十二个月。规模按解禁当日市值计算，"
               "会随股价变动；它衡量的是潜在供给的量级，不代表这些股份一定会被卖出。",
        u_c1="过去一年与未来一年",
        u_c1s="全市场每月合计，单位亿元。空心柱是已经过去的月份。",
        u_lg_past="已过去", u_lg_next="未发生",
        u_c2="来自哪个板块",
        u_c2s="未来 12 个月，单位亿元，并标出各板块占解禁总量的份额",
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
        hk_i_lede="现在能打的，和最近二十只上市后的实际表现。入场费按招股价上限一手计算；"
                  "中签率是一手申购被配发的概率。",
        hk_c_open="正在招股",
        hk_c_opens="入场费按招股价上限一手计算",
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
                "整体首日上涨的刚好一半。",
        hk_src="数据来源：AAStocks 新股频道，每日重建。超购倍数与中签率为截飞后公布的口径。"
               "历史不代表下一只——超购越热，拿到货的成本也越高，不只是中签概率的问题。",
        hk_lede="港股工具。打新日历已经上线，其余还在路上。",
        hk_plan="规划中", hk_items=["新股申购分析与中签率测算", "港股通准入标的跟踪", "AH 股溢价监控"],
        back="返回首页", explore="打开",
    ),
}


def shell(lang, title, desc, path, current):
    h = g.head(title, desc, path, lang)
    h = h.replace("</head>", f"<style>{PAGE_CSS}</style></head>")
    h += g.nav(lang, current=current, path=path)
    return h


def card(href, title, sub, lang):
    return (f'<a href="{href}" class="card" style="text-decoration:none;display:block">'
            f'<h3 style="font-size:16px;font-weight:700;margin-bottom:6px">{esc(title)}</h3>'
            f'<p style="color:var(--td);font-size:13px;line-height:1.6">{esc(sub)}</p></a>')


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
        (fmt(past) + ("亿" if zh else "亿"), ""),
        (heaviest[2:] + " · " + fmt(fut.get(heaviest, 0)), ""),
        (fmt(d.get("companies_fwd", d.get("companies", 0))), L["kpi_sub"][3]),
    ]

    tmpl = L["find_more"] if delta >= 0 else L["find_less"]
    ratio = d["float_ratio"].get(biggest)
    finding = tmpl.format(pct=f"{abs(delta):.0f}", fwd=fmt(fwd), past=fmt(past),
                          top=f"{d['board_share'][biggest]:.0f}",
                          topname=(biggest if zh else d["boards_en"][biggest]),
                          ratio=(f"{ratio:.0f}" if ratio is not None else "—"))

    h = shell(lang, L["u_title"], L["u_desc"], path, '/a-share/unlock/')
    h += '<div class="wrapx">'
    h += (f'<div class="bc" style="margin:22px 0 0"><a href="{p}/">{esc(L["back"])}</a> '
          f'<span>/</span> <a href="{p}/a-share/">{esc(L["hub_a"])}</a> <span>/</span> '
          f'<span>{esc(L["u_h1b"])}</span></div>')
    h += (f'<header class="uhero"><h1><em>{esc(L["u_h1a"])}</em> <b>{esc(L["u_h1b"])}</b></h1>'
          f'<p class="lede">{esc(L["u_lede"])}</p></header>')
    h += f'<div class="ufind"><span class="ic">📌</span><p>{finding}</p></div>'

    h += '<div class="statbar">'
    for lab, (val, sub) in zip(L["kpi"], kpis):
        h += (f'<div><div class="k">{esc(lab)}</div><div class="v">{esc(val)}</div>'
              + (f'<div class="s">{esc(sub)}</div>' if sub else '') + '</div>')
    h += '</div>'

    legend = (f'<div class="lgd"><span><i style="background:{INK};opacity:.85"></i>'
              f'{esc(L["u_lg_next"])}</span><span>'
              f'<i style="background:rgba(0,220,130,.13);border:1px solid rgba(0,220,130,.45)"></i>'
              f'{esc(L["u_lg_past"])}</span></div>')

    blocks = [
        (L["u_c1"], L["u_c1s"], legend + chart_months(d, lang)),
        (L["u_c3"], L["u_c3s"], chart_boards(d, lang, "ratio")),
        (L["u_c2"], L["u_c2s"], chart_boards(d, lang, "abs")),
        (L["u_tbl1"], L["u_tbl1s"], summary_table(d, lang)),
        (L["u_tbl2"], L["u_tbl2s"], matrix_table(d, lang)),
    ]
    for title, sub, body in blocks:
        inner = body if body.startswith("<div class=\"tw\"") or body.startswith("<div class=\"lgd\"") \
            else body
        wrap = ('<div class="svgwrap">' + inner + '</div>') if '<svg' in inner and '<table' not in inner else inner
        h += (f'<section class="ucard"><h2>{esc(title)}</h2>'
              f'<p class="sub">{esc(sub)}</p>{wrap}</section>')

    h += f'<p class="unote">{esc(L["src"])}</p>'
    h += (f'<p class="unote">{"数据截至" if zh else "Data as of"} {d["asof"]} · '
          f'{d["records"]:,} {"条解禁记录" if zh else "expiry records"} · '
          f'{d["window"]["start"][:7]} → {d["window"]["end"][:7]}</p>')
    h += '</div>'
    h += g.footer(lang)
    h += ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": L["u_title"].split(" | ")[0], "description": L["u_desc"],
        "url": f"https://zxcapitalgroup.com{path}",
        "creator": {"@type": "Organization", "name": "ZX Capital"},
        "isAccessibleForFree": True,
    }, ensure_ascii=False) + '</script></body></html>')
    g.page(path.strip('/') + '/index.html', h)
    return path


def gen_hub(lang, key):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    zh = lang == 'zh'
    sect = next(s for s in SECT_BY_KEY if s[0] == key)
    _, en, zhn, items = sect
    name = zhn if zh else en
    path = f'{p}/a-share/' if key == 'ashare' else f'{p}/us/'
    lede = L["hub_a_lede"] if key == 'ashare' else L["hub_u_lede"]
    title = f'{name} - ZX Capital'
    h = shell(lang, title, lede, path, key)
    h += '<section class="sec" style="max-width:1100px;margin:0 auto;padding:40px 24px 70px">'
    h += (f'<div class="bc"><a href="{p}/">{esc(L["back"])}</a> <span>/</span> '
          f'<span>{esc(name)}</span></div>')
    h += (f'<h1 style="font-size:clamp(28px,4vw,40px);font-weight:700;'
          f'letter-spacing:-.03em;margin:14px 0 12px">{esc(name)}</h1>'
          f'<p style="color:var(--tm);font-size:14.5px;line-height:1.75;'
          f'max-width:720px;margin-bottom:30px">{esc(lede)}</p>')
    h += '<div class="g2">'
    for href, len_, lzh in items:
        hh = f'{p}{href}' if href.startswith('/') else href
        h += card(hh, lzh if zh else len_, DESCS[lang].get(href, ''), lang)
    h += '</div></section>'
    h += g.footer(lang)
    h += '</body></html>'
    g.page(path.strip('/') + '/index.html', h)
    return path


def gen_hkipo(lang):
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    path = f'{p}/hk/ipo/'
    d = merge_facts(json.load(open(HKIPO, encoding="utf-8")))
    zh = lang == 'zh'
    st = d["stats"]
    has_facts = any(r.get("facts_conf") for r in d["upcoming"] + d["listed"])

    kpis = [str(len(d["upcoming"])), str(st["listed_n"]),
            (f'{st["win_rate"]:.0f}%' if st["win_rate"] is not None else "—"),
            (f'{st["avg_day1"]:+.1f}%' if st["avg_day1"] is not None else "—")]

    h = shell(lang, L["hk_i_title"], L["hk_i_desc"], path, '/hk/ipo/')
    h += '<div class="wrapx">'
    h += (f'<div class="bc" style="margin:22px 0 0"><a href="{p}/">{esc(L["back"])}</a> '
          f'<span>/</span> <a href="{p}/hk/">{esc(L["hub_h"])}</a> <span>/</span> '
          f'<span>{esc(L["hk_h1b"])}</span></div>')
    h += (f'<header class="uhero"><h1><em>{esc(L["hk_h1a"])}</em> <b>{esc(L["hk_h1b"])}</b></h1>'
          f'<p class="lede">{esc(L["hk_i_lede"])}</p></header>')

    if st["scored_n"] and st["hot_avg_day1"] is not None and st["cold_avg_day1"] is not None:
        h += ('<div class="ufind"><span class="ic">📌</span><p>'
              + L["hk_find"].format(n=st["scored_n"], hot=st["hot_n"],
                                    hotd=st["hot_avg_day1"], cold=st["cold_n"],
                                    coldd=st["cold_avg_day1"]) + '</p></div>')

    h += '<div class="statbar">'
    for lab, val in zip(L["hk_kpi"], kpis):
        h += f'<div><div class="k">{esc(lab)}</div><div class="v">{esc(val)}</div></div>'
    h += '</div>'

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
              f'<p class="sub">{esc(sub)}</p>{body}</section>')

    h += f'<p class="unote">{esc(L["hk_src"])}</p>'
    h += (f'<p class="unote">{"数据截至" if zh else "Data as of"} {d["asof"]}</p>')
    h += '</div>'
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
    h += ('<script type="application/ld+json">' + json.dumps({
        "@context": "https://schema.org", "@type": "Dataset",
        "name": L["hk_i_title"].split(" | ")[0], "description": L["hk_i_desc"],
        "url": f"https://zxcapitalgroup.com{path}",
        "creator": {"@type": "Organization", "name": "ZX Capital"},
        "isAccessibleForFree": True,
    }, ensure_ascii=False) + '</script></body></html>')
    g.page(path.strip('/') + '/index.html', h)
    return path


def gen_hk(lang):
    """The Hong Kong hub. One tool so far, with the rest named honestly."""
    L = T[lang]
    p = '/zh' if lang == 'zh' else ''
    zh = lang == 'zh'
    path = f'{p}/hk/'
    lede = L["hk_lede"]
    h = shell(lang, f'{L["hub_h"]} - ZX Capital', lede, path, 'hk')
    h += '<section class="sec" style="max-width:1100px;margin:0 auto;padding:40px 24px 70px">'
    h += (f'<div class="bc"><a href="{p}/">{esc(L["back"])}</a> <span>/</span> '
          f'<span>{esc(L["hub_h"])}</span></div>')
    h += (f'<h1 style="font-size:clamp(28px,4vw,40px);font-weight:700;letter-spacing:-.03em;'
          f'margin:14px 0 12px">{esc(L["hub_h"])}</h1>'
          f'<p style="color:var(--tm);font-size:14.5px;line-height:1.75;max-width:720px;'
          f'margin-bottom:30px">{esc(lede)}</p>')
    h += '<div class="g2">'
    h += card(f'{p}/hk/ipo/', L["hk_h1b"],
              ("港股正在招股的新股、入场费与关键日期，以及近期上市的超购倍数与首日表现。" if zh
               else "What is open for subscription now, with entry cost and dates, plus "
                    "how recent listings did on day one."), lang)
    h += '</div>'
    h += ('<div class="card" style="padding:24px 26px;margin-top:22px">'
          f'<h2 style="font-size:14px;font-weight:700;margin-bottom:14px;color:var(--amb)">'
          f'{esc(L["hk_plan"])}</h2><ul style="margin:0;padding-left:18px;color:var(--tm);'
          f'font-size:13.5px;line-height:2">')
    for it in L["hk_items"][1:]:
        h += f'<li>{esc(it)}</li>'
    h += '</ul></div></section>'
    h += g.footer(lang)
    h += '</body></html>'
    g.page(path.strip('/') + '/index.html', h)
    return path


DESCS = {
    "en": {
        "/a-share/unlock/": "How much restricted stock comes free each month, by board.",
        "https://lof.zxcapitalgroup.com/": "Live premium and discount across 350 LOF funds.",
        "https://options.zxcapitalgroup.com/": "Seller yields on A-share ETF options.",
        "/cb/": "Seven convertible-bond strategies on live Eastmoney data.",
        "/valuation/": "PE, PEG, ROE and leverage for 138 US large caps.",
        "https://usoption.zxcapitalgroup.com/": "Seller yields across 60 US names, every expiry.",
        "/us-stock/": "Seven classic technical screens over 50 US stocks.",
        "/etf/": "81 ETFs: expense, yield, flows and returns.",
        "/stock/": "63 US companies: multiples, margins and growth.",
    },
    "zh": {
        "/a-share/unlock/": "未来 12 个月各板块每月解禁规模与占比。",
        "https://lof.zxcapitalgroup.com/": "350 只 LOF 基金的实时溢价与套利空间。",
        "https://options.zxcapitalgroup.com/": "A股 ETF 期权卖方收益率。",
        "/cb/": "七套可转债策略，东方财富实时数据。",
        "/valuation/": "138 只美股大盘股的 PE、PEG、ROE 与负债率。",
        "https://usoption.zxcapitalgroup.com/": "60 只美股、全部到期日的期权卖方收益率。",
        "/us-stock/": "50 只美股上的七套经典技术面筛选。",
        "/etf/": "81 只 ETF 的费率、收益率、规模与历史回报。",
        "/stock/": "63 家美国公司的估值倍数、利润率与增速。",
    },
}

SECT_BY_KEY = g.SECTIONS


def main():
    g.OUT = ROOT
    made = []
    for lang in ("en", "zh"):
        made.append(gen_unlock(lang))
        made.append(gen_hub(lang, "ashare"))
        made.append(gen_hub(lang, "us"))
        made.append(gen_hk(lang))
        made.append(gen_hkipo(lang))
    for m in made:
        print(f"  wrote {m}")
    print(f"\n{len(made)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
