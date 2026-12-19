"""Industry research section: /industry/ hub and /industry/memory/ (+ /zh/).

    python scripts/gen_industry.py

Prices come from content/memory_prices.json (monthly contracts kept by hand,
spot filled daily by update_memory_spot.py); memory stocks and earnings from
data/memory_stocks.json (update_memory_stocks.py). "Latest developments" mixes
the hand-written news in memory_prices.json with items written from that data. Photos and their credits
are in assets/industry/.
"""
import json
import datetime
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_industry"]
import gen_home as gh  # noqa: E402
import seo  # noqa: E402
import tools_ui as ui  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc


def T(zh, a, b):
    return a if zh else b


CSS = """
.mm-cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:6px 0 10px}
.mm-card{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.mm-card figure{margin:0;background:#fff;aspect-ratio:16/10;overflow:hidden}
.mm-card figure img{width:100%;height:100%;object-fit:cover;display:block;max-width:none}
.mm-card .bd{padding:16px 18px 18px;display:flex;flex-direction:column;gap:9px;flex:1}
.mm-card h3{margin:0;font-size:18px;color:#f1f5f9}
.mm-card h3 small{font-size:12px;color:#64748b;font-weight:500;margin-left:8px}
.mm-card p{margin:0;font-size:13.5px;line-height:1.75;color:#94a3b8}
.mm-card dl{margin:4px 0 0;display:grid;grid-template-columns:auto 1fr;gap:6px 12px;font-size:12.5px}
.mm-card dt{color:#64748b;white-space:nowrap}
.mm-card dd{margin:0;color:#cbd5e1;line-height:1.6}
.mm-card .px{margin-top:auto;padding-top:10px;border-top:1px solid #161d2a;font-size:12.5px;color:#94a3b8}
.mm-card .px b{font-family:'Space Mono',monospace;color:#00dc82;font-size:15px}
.mm-note{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px;margin:6px 0 16px;font-size:13.5px;line-height:1.8;color:#94a3b8}
.mm-note b{color:#e2e8f0}
.mm-news{list-style:none;margin:6px 0 18px;padding:0;display:flex;flex-direction:column;gap:10px}
.mm-news li{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:12px 16px;font-size:13.5px;line-height:1.8;color:#94a3b8}
.mm-news time{display:inline-block;min-width:92px;color:#00dc82;font-weight:600;font-size:12.5px}
.mm-news li.soon time{color:#f59e0b}
.mm-auto{display:inline-block;font-size:11px;color:#a78bfa;border:1px solid rgba(167,139,250,.4);border-radius:6px;padding:0 6px;margin-right:8px;line-height:18px}
.mm-lead{color:#cbd5e1;font-size:14.5px;line-height:1.85;margin:4px 2px 12px}
.mm-biz{display:block;font-size:11.5px;color:#64748b;margin-top:2px}
.ut td.l,.ut th.l{text-align:left}
.mm-news a{color:#64748b;font-size:12px;margin-left:6px;white-space:nowrap}
.mm-src{font-size:12px;line-height:1.9;color:#64748b;margin:8px 2px 0;padding-left:18px}
.mm-src a{color:#94a3b8}.mm-src a:hover{color:#00dc82}
.mm-tag{display:inline-block;font-size:11px;padding:1px 7px;border-radius:6px;border:1px solid #334155;color:#94a3b8;font-family:inherit}
.mm-tag.f{border-color:#f0a050;color:#f0a050}.mm-tag.a{border-color:#a78bfa;color:#a78bfa}
.ind-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:8px 0 40px}
.ind-card{display:block;background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;transition:border-color .2s}
.ind-card:hover{border-color:#00dc82}
.ind-grid{align-items:start}.ind-card img{width:100%;height:200px;object-fit:cover;display:block;background:#fff}
.ind-card div{padding:14px 16px 16px}
.ind-card b{display:block;color:#f1f5f9;font-size:17px;margin-bottom:6px}
.ind-card span{display:block;color:#94a3b8;font-size:13px;line-height:1.7}
.ind-grid.g2{grid-template-columns:repeat(2,minmax(0,1fr))}.ind-fig{position:relative;height:200px;background:radial-gradient(120% 90% at 100% 0,rgba(167,139,250,.10),transparent 60%),#070a10;border-bottom:1px solid #161d2a;padding:0!important}.ind-fig svg{position:absolute;left:0;right:0;bottom:0;width:100%;height:120px}.ind-fig p{position:relative;margin:0;padding:18px 18px 0}.ind-fig strong{display:block;font-family:'Space Mono',monospace;font-size:34px;line-height:1.1}.ind-fig small{display:block;color:#94a3b8;font-size:12.5px;margin-top:4px}.ind-card.soon{opacity:.55;pointer-events:none;border-style:dashed}
.ind-card.soon div{padding:22px 16px}
#mm-nand .s3,#mm-idx .s3,#mm-daily .s3{stroke-dasharray:none;stroke-width:2.2}#mm-nand .s4{stroke-width:1.9}
.zx-hero{position:relative;border:1px solid #1d2a3a;border-radius:20px;padding:22px 22px 12px;margin:4px 0 18px;overflow:hidden;
 background:radial-gradient(120% 90% at 100% 0%,rgba(0,220,130,.10),transparent 55%),radial-gradient(90% 80% at 0% 100%,rgba(96,165,250,.08),transparent 60%),linear-gradient(180deg,#0d131c,#0a0e14)}
.zx-top{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px 24px;margin-bottom:6px}
.zx-name{font-size:13px;letter-spacing:.08em;color:#00dc82;font-weight:600;text-transform:uppercase}
.zx-name span{color:#64748b;font-weight:500;letter-spacing:0;text-transform:none;margin-left:8px}
.zx-val{display:flex;align-items:baseline;gap:14px;margin-top:6px;flex-wrap:wrap}
.zx-val b{font-family:'Space Mono',monospace;font-size:clamp(38px,6vw,56px);line-height:1;color:#f8fafc;letter-spacing:-.03em}
.zx-val em{font-style:normal;font-family:'Space Mono',monospace;font-size:17px;font-weight:700}
.zx-val small{font-size:12px;color:#64748b}
.zx-chips{display:flex;flex-wrap:wrap;gap:8px}
.zx-chips div{background:rgba(6,8,13,.6);border:1px solid #1c2433;border-radius:12px;padding:8px 12px;min-width:92px}
.zx-chips small{display:block;font-size:11px;color:#64748b;margin-bottom:3px}
.zx-chips b{font-family:'Space Mono',monospace;font-size:14.5px}
.zx-ctl{display:flex;flex-wrap:wrap;align-items:center;gap:4px 0;margin:10px 0 2px}
.zx-ctl .lg{margin:0 0 10px auto}
#zx-ix .zxa{fill:url(#zxg);stroke:none}#zx-ix .s1{stroke-width:2.8;filter:drop-shadow(0 0 6px rgba(0,220,130,.45))}
#zx-ix .s2,#zx-ix .s3{stroke-width:1.5;stroke-dasharray:none;opacity:.9}
#mm-dram .zxa{fill:url(#zxg);stroke:none}#mm-nand .zxo{fill:url(#zxo);stroke:none}#mm-dram .s1{stroke-width:2.4}
#zx-ix .rf{stroke:#475569}#zx-ix .rft{fill:#64748b}
.zx-meth{font-size:12px;color:#64748b;line-height:1.75;margin:4px 2px 6px}
.zx-tb td.nm{font-family:inherit;text-align:left;color:#e2e8f0;white-space:nowrap}
.zx-tb td.nm small{display:block;color:#64748b;font-size:11px}
.zx-tb td.sp{padding:4px 10px;width:110px}
.zx-tb .spk{fill:none;stroke-width:1.6;stroke-linejoin:round}
html[lang=zh] .zx-tb .spk.up{stroke:#f04a5a}html[lang=zh] .zx-tb .spk.dn{stroke:#16c784}
html[lang=en] .zx-tb .spk.up{stroke:#16c784}html[lang=en] .zx-tb .spk.dn{stroke:#f04a5a}
.zx-tb .spk.fl{stroke:#94a3b8}
.zx-tb tr.gp td{background:#0d1219;color:#94a3b8;font-family:inherit;text-align:left;font-size:12px;letter-spacing:.04em}
@media(max-width:860px){.mm-cards,.ind-grid,.ind-grid.g2{grid-template-columns:1fr}}
@media(max-width:640px){.zx-hero{padding:16px 12px 8px;border-radius:16px}.zx-chips div{min-width:0;flex:1 1 40%}.zx-ctl .lg{margin:0 0 8px}}
"""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.MD,m=D.months;
function lab(i){var s=m[i];return Z?s.slice(2,4)+'年'+(+s.slice(5))+'月':s.slice(2)}
function tl(i){var s=m[i];return Z?s.slice(0,4)+'年'+(+s.slice(5))+'月':s}
function nn(a){return a.map(function(v){return v===null?NaN:v})}
function money(v){return '$'+(v>=10?v.toFixed(0):v>=1?v.toFixed(1):v.toFixed(2))}
function tabs(id,fn){var el=$(id);if(!el)return;el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});fn(b.dataset.v)})}
var st={d:'log',n:'lin'},R=[];
function lb(a){var lo=Math.min.apply(null,a.filter(isFinite));return a.map(function(){return lo})}
function dram(){var c=nn(D.dram_contract),s=nn(D.dram_spot);ZT.line($('mm-dram'),{n:m.length,h:260,log:st.d==='log',zero:false,xfmt:lab,yfmt:money,
 series:[{ys:c,base:lb(c),cls:'zxa',area:true,nodot:true},{ys:s,cls:'s2'},{ys:c,cls:'s1'}],
 tip:function(i){return tl(i)+'<br><i class="c1"></i>'+(Z?'合约价 ':'Contract ')+'<b>$'+c[i].toFixed(2)+'</b>'+(isFinite(s[i])?'<br><i class="c2"></i>'+(Z?'现货价 ':'Spot ')+'<b>$'+s[i].toFixed(2)+'</b>':'')}})}
function nand(){var c=nn(D.nand_contract),s=nn(D.nand_spot||[]);ZT.line($('mm-nand'),{n:m.length,h:260,log:st.n==='log',zero:false,xfmt:lab,yfmt:money,
 series:[{ys:c,base:lb(c.concat(s)).slice(0,c.length),cls:'zxo',area:true,nodot:true},{ys:s,cls:'s4'},{ys:c,cls:'s3'}],
 tip:function(i){return tl(i)+'<br><i class="c3"></i>'+(Z?'合约价 128Gb MLC ':'Contract 128Gb MLC ')+(isFinite(c[i])?'<b>$'+c[i].toFixed(2)+'</b>'+(D.nand_derived.indexOf(m[i])>=0?(Z?'（由涨幅推算）':' (worked back)'):''):(Z?'未找到':'not found'))
  +(isFinite(s[i])?'<br><i class="c4"></i>'+(Z?'现货价 512Gb TLC 晶圆 ':'Spot 512Gb TLC wafer ')+'<b>$'+s[i].toFixed(2)+'</b>':'')}})}
var X=D.ix,xs={r:'all',s:'log'};
function ix(){var L=m.slice(),A=X.all.slice(),Dr=X.dram.slice(),Na=X.nand.slice();if(X.now_date){L.push('now');A.push(X.all_now);Dr.push(X.dram_now);Na.push(X.nand_now)}
 var o=xs.r==='1y'?Math.max(0,L.length-13):0;L=L.slice(o);A=A.slice(o);Dr=Dr.slice(o);Na=Na.slice(o);
 var lo=Math.min.apply(null,A.concat(Dr,Na)),base=A.map(function(){return lo});
 function xl(i){return L[i]==='now'?(Z?(+X.now_date.slice(5,7))+'/'+(+X.now_date.slice(8)):X.now_date.slice(5)):lab(m.indexOf(L[i]))}
 function xt(i){return L[i]==='now'?(Z?X.now_date+'（月内最新）':X.now_date+' (month to date)'):tl(m.indexOf(L[i]))}
 function f(v){return v>=1000?v.toFixed(0):v.toFixed(1)}
 ZT.line($('zx-ix'),{n:L.length,h:window.innerWidth<560?250:330,log:xs.s==='log',zero:false,xfmt:xl,yfmt:function(v){return v>=1000?(v/1000).toFixed(v%1000?1:0)+'k':v.toFixed(0)},
  series:[{ys:A,base:base,cls:'zxa',area:true,nodot:true},{ys:Na,cls:'s3'},{ys:Dr,cls:'s2'},{ys:A,cls:'s1'}],refs:o?[]:[{y:100,t:Z?'基期 100':'Base 100'}],
  tip:function(i){return '<b>'+xt(i)+'</b><br><i class="c1"></i>'+(Z?'总指数 ':'Index ')+'<b>'+f(A[i])+'</b><br><i class="c2"></i>DRAM <b>'+f(Dr[i])+'</b><br><i class="c3"></i>NAND <b>'+f(Na[i])+'</b>'}})}
if($('mm-dram')){R.push(dram);tabs('mm-dram-s',function(v){st.d=v;dram()})}
if($('mm-nand')){R.push(nand);tabs('mm-nand-s',function(v){st.n=v;nand()})}
if($('zx-ix')){R.push(ix);tabs('zx-r',function(v){xs.r=v;ix()});tabs('zx-s',function(v){xs.s=v;ix()})}
if($('mm-daily')&&D.daily){var Y=D.daily,dd=Y[0],nm=['DDR4 8Gb','DDR5 16Gb','DDR4 16Gb'],cl=['s1','s2','s3'];R.push(function(){
 ZT.line($('mm-daily'),{n:dd.length,h:230,zero:false,xfmt:function(i){return dd[i].slice(5)},yfmt:money,
  series:[1,2,3].map(function(k,j){return {ys:nn(Y[k]),cls:cl[j]}}),
  tip:function(i){return dd[i]+[1,2,3].map(function(k,j){var v=Y[k][i];return v===null?'':'<br><i class="c'+(j+1)+'"></i>'+nm[j]+' <b>$'+v.toFixed(2)+'</b>'}).join('')}})})}
function draw(){R.forEach(function(f){f()})}draw();
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
})();
"""


def seg(id_, opts, on):
    return (f'<div class="seg" id="{id_}" style="display:inline-flex;margin:0 8px 10px 0">' +
            "".join(f'<button type="button" data-v="{v}" class="{"on" if v == on else ""}">{t}</button>' for v, t in opts) + "</div>")


def chart(title, id_, cap="", extra=""):
    c = f'<p class="tcap">{cap}</p>' if cap else ""
    return f'<div class="uch"><h4>{title}</h4>{c}{extra}<div class="ct" id="{id_}"></div></div>'


def lg(items):
    return '<div class="lg">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in items) + "</div>"


def h2(t, sub=""):
    s = f'<p class="tcap" style="margin:0 2px 10px">{sub}</p>' if sub else ""
    return f'<h2 style="font-size:21px;color:#f1f5f9;margin:38px 2px 6px">{t}</h2>{s}'


def kpis(items):
    return '<div class="ukp">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><em>{e}</em></div>' for a, b, e, c in items) + "</div>"


def mom(a, i):
    if i == 0 or a[i] is None or a[i - 1] is None:
        return None
    return (a[i] / a[i - 1] - 1) * 100


def pc(v):
    if v is None:
        return '<td class="mut">—</td>'
    c = "up" if v > 0 else "dn" if v < 0 else ""
    return f'<td class="{c}">{"+" if v > 0 else ""}{v:.1f}%</td>'


def first(a):
    return next(i for i, v in enumerate(a) if v is not None)


def money2(v):
    return "—" if v is None else f"${v:.2f}"


def nand_story(zh, ms, nc):
    """Latest NAND move in words, worked out from the data so it never goes stale."""
    last = len(ms) - 1
    m = mom(nc, last)
    if m is None:
        return ""
    prev = [i for i in range(1, last) if (mom(nc, i) or 0) < 0]
    if m < 0 and (mom(nc, last - 1) or 0) >= 0:
        gap = last - (prev[-1] if prev else 0)
        s = T(zh, f"{ym(ms[last], zh)}环比下跌 {abs(m):.1f}%，为 {gap} 个月来首次下跌。", f"It fell {abs(m):.1f}% in {ms[last]}, the first fall in {gap} months.")
    else:
        run = 0
        while last - run >= 1 and mom(nc, last - run) is not None and (mom(nc, last - run) > 0) == (m > 0) and mom(nc, last - run) != 0:
            run += 1
        s = T(zh, f"{ym(ms[last], zh)}环比 {m:+.1f}%", f"{m:+.1f}% month on month in {ms[last]}")
        if run >= 2:
            s += T(zh, f"，已连续 {run} 个月{'上涨' if m > 0 else '下跌'}", f", {run} {'rises' if m > 0 else 'falls'} in a row")
        s += T(zh, "。", ".")
    pk = max((i for i in range(len(nc)) if nc[i] is not None), key=lambda i: nc[i])
    if pk < last:
        s += T(zh, f"高点是 {ym(ms[pk], zh)}的 ${nc[pk]:.2f}。", f" The high was ${nc[pk]:.2f} in {ms[pk]}.")
    if ms[last] < "2027-03":
        s += T(zh, "TrendForce 预计 2027 年一季度 NAND 合约价持平到下跌 5%。", " TrendForce expects NAND contract prices flat to 5% lower in Q1 2027.")
    gaps = [ms[i] for i in range(len(nc)) if nc[i] is None]
    if gaps:
        s += T(zh, "、".join(ym(g, zh) for g in gaps) + "数值未找到。", " Not found: " + ", ".join(gaps) + ".")
    return s


# The index's twelve products: id -> (group, kind, zh, en, where the monthly values live)
BASE = [("ddr4_8g_contract", "DRAM", "contract", "DDR4 8Gb 合约", "DDR4 8Gb contract", "dram_contract", "美元/颗", "$ per chip"),
        ("ddr4_8g_spot", "DRAM", "spot", "DDR4 8Gb 现货", "DDR4 8Gb spot", "dram_spot", "美元/颗", "$ per chip"),
        ("nand_128_contract", "NAND", "contract", "NAND 128Gb MLC 合约", "NAND 128Gb MLC contract", "nand_contract", "美元/颗", "$ per chip"),
        ("wafer_512_spot", "NAND", "spot", "512Gb TLC 晶圆现货", "512Gb TLC wafer spot", "nand_spot", "美元/片当量", "$ per 512Gb unit")]
ORDER = ["ddr4_8g_contract", "ddr4_16g_contract", "ddr5_8gb_sodimm_contract", "ddr4_8g_spot", "ddr4_16g_spot", "ddr5_16g_spot", "gddr6_8g_spot",
         "nand_128_contract", "nand_64_contract", "wafer_512_spot", "wafer_256_spot", "mlc_64g_spot"]


def products(M, H, S):
    """Each index product with its monthly values and its newest print (date, value)."""
    out = {}
    for k, grp, kind, zh, en, key, uz, ue in BASE:
        out[k] = {"group": grp, "kind": kind, "zh": zh, "en": en, "unit_zh": uz, "unit_en": ue, "values": M[key]}
    for k, it in M.get("items", {}).items():
        out[k] = dict(it)
    ms = M["months"]
    hi = H.get("items", {})
    for k, p in out.items():
        v = p["values"]
        li = max(i for i in range(len(v)) if v[i] is not None)
        p["last"] = (ms[li], v[li])
        newer = None
        if k == "ddr4_8g_spot":
            newer = (S["date"], next(r[1] for r in S["rows"] if r[0].startswith("DDR4 8Gb (1Gx8) 3200")))
        elif k == "wafer_512_spot" and S.get("wafer_date"):
            newer = (S["wafer_date"], next(r[1] for r in S["wafer"] if r[0] == "512Gb TLC"))
        elif p["kind"] == "spot":
            ds = sorted(d for d in hi if k in hi[d])
            newer = (ds[-1], hi[ds[-1]][k]) if ds else None
        p["now"] = newer if newer and newer[0][:7] > ms[li] else None
        p["asof"] = newer[0] if newer and newer[0][:7] >= ms[li] else ms[li]
    return {k: out[k] for k in ORDER if k in out}


def filled(v):
    """Interior gaps filled geometrically, for the index only; leading and trailing gaps stay empty."""
    v = list(v)
    idx = [i for i, x in enumerate(v) if x is not None]
    for a, b in zip(idx, idx[1:]):
        for j in range(a + 1, b):
            v[j] = v[a] * (v[b] / v[a]) ** ((j - a) / (b - a))
    return v


def chain(P, ids, n):
    """Equal-weight geometric mean of month-on-month changes, chained; first month = 100.
    A product joins from its first month and sits out any month it has no print for."""
    F = {k: filled(P[k]["values"]) for k in ids}
    out = [100.0]
    for t in range(1, n):
        r = [math.log(F[k][t] / F[k][t - 1]) for k in ids if F[k][t] is not None and F[k][t - 1] is not None]
        out.append(out[-1] * math.exp(sum(r) / len(r)) if r else out[-1])
    return out


def chain_now(P, ids, last):
    """The month-to-date point: products with a newer print move, the rest are carried flat."""
    r = []
    for k in ids:
        p, base = P[k], P[k]["values"][-1]
        r.append(math.log(p["now"][1] / base) if p["now"] and base else 0.0)
    return last * math.exp(sum(r) / len(r))


def zx_index(M, H):
    P = products(M, H, M["spot_now"])
    n = len(M["months"])
    groups = {"all": list(P), "dram": [k for k in P if P[k]["group"] == "DRAM"], "nand": [k for k in P if P[k]["group"] == "NAND"]}
    X = {g: chain(P, ids, n) for g, ids in groups.items()}
    nows = [p["now"][0] for p in P.values() if p["now"]]
    if nows:
        X["now_date"] = max(nows)
        for g, ids in groups.items():
            X[g + "_now"] = chain_now(P, ids, X[g][-1])
    return P, X


def ym(s, zh):
    return f"{s[:4]}年{int(s[5:])}月" if zh else s


def spark(v, m=None):
    pts = [(i, x) for i, x in enumerate(v) if x is not None]
    if len(pts) < 2:
        return ""
    lo, hi = min(math.log(x) for _, x in pts), max(math.log(x) for _, x in pts)
    n = len(v) - 1
    d = " ".join(f"{i / n * 96 + 2:.1f},{24 - (math.log(x) - lo) / ((hi - lo) or 1) * 20:.1f}" for i, x in pts)
    m = (pts[-1][1] / pts[-2][1] - 1) if m is None else m / 100
    c = "up" if m > 0.0005 else "dn" if m < -0.0005 else "fl"
    return f'<svg width="100" height="28" viewBox="0 0 100 28" aria-hidden="true"><polyline class="spk {c}" points="{d}"/></svg>'


def chg(a, b):
    return None if a is None or b is None else (a / b - 1) * 100


def chip(label, v):
    if v is None:
        return ""
    c = "up" if v > 0 else "dn" if v < 0 else ""
    return f'<div><small>{label}</small><b class="{c}">{"+" if v > 0 else ""}{v:.1f}%</b></div>'


def hero(zh, M, P, X):
    ms = M["months"]
    last = len(ms) - 1
    A = X["all"]
    now = X.get("all_now")
    cur = now if now else A[last]
    ref = A[last] if now else A[last - 1]
    d1 = (cur / ref - 1) * 100
    when = (T(zh, f"{X['now_date']} · 月内最新，较 {ym(ms[last], zh)}", f"{X['now_date']} · month to date vs {ms[last]}") if now
            else T(zh, f"{ym(ms[last], zh)} · 较上月", f"{ms[last]} · vs the month before"))
    c = "up" if d1 > 0 else "dn" if d1 < 0 else ""
    h = '<section class="zx-hero"><svg width="0" height="0" style="position:absolute"><defs><linearGradient id="zxg" x1="0" y1="0" x2="0" y2="1">' \
        '<stop offset="0" stop-color="#00dc82" stop-opacity=".34"/><stop offset=".7" stop-color="#00dc82" stop-opacity=".06"/><stop offset="1" stop-color="#00dc82" stop-opacity="0"/></linearGradient>' \
        '<linearGradient id="zxo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f0a050" stop-opacity=".26"/><stop offset="1" stop-color="#f0a050" stop-opacity="0"/></linearGradient></defs></svg>'
    h += ('<div class="zx-top"><div><div class="zx-name">' + T(zh, "珍兴资本存储价格指数<span>ZX Memory Price Index</span>", "ZX Capital Memory Price Index<span>珍兴资本存储价格指数</span>")
          + f'</div><div class="zx-val"><b>{cur:,.1f}</b><em class="{c}">{"+" if d1 > 0 else ""}{d1:.1f}%</em><small>{when}</small></div></div>')
    h += ('<div class="zx-chips">' + chip(T(zh, "3 个月", "3 months"), chg(A[last], A[last - 3]))
          + chip(T(zh, "1 年", "1 year"), chg(A[last], A[last - 12])) + f'<div><small>{T(zh, "自基期", "Since base")}</small><b class="up">{A[last] / A[0]:.1f}×</b></div>'
          + f'<div><small>{T(zh, "高点", "High")}</small><b>{max(A):,.0f}</b></div></div></div>')
    h += ('<div class="zx-ctl">' + seg("zx-r", [("all", T(zh, "两年", "2 years")), ("1y", T(zh, "一年", "1 year"))], "all")
          + seg("zx-s", [("log", T(zh, "对数", "Log")), ("lin", T(zh, "线性", "Linear"))], "log")
          + lg([("c1", T(zh, "总指数", "Index")), ("c2", T(zh, "DRAM 分项", "DRAM")), ("c3", T(zh, "NAND 分项", "NAND"))]) + "</div>")
    h += '<div class="ct" id="zx-ix"></div>'
    nd = sum(1 for p in P.values() if p["group"] == "DRAM")
    h += ('<p class="zx-meth">' + T(zh,
          f"{ym(ms[0], zh)} = 100。{len(P)} 个真实报价品项（DRAM {nd} 个、NAND {len(P) - nd} 个）等权：每月取各品项环比涨跌的几何平均，再逐月连乘。现货取当月最后一个盘后均价，合约取 TrendForce 当月下半月公开价；当月没有公开价的品项不参与当月计算，中间缺一两个月的按前后两月几何插值。不加权、不平滑、不预测。",
          f"{ms[0]} = 100. {len(P)} quoted products ({nd} DRAM, {len(P) - nd} NAND), equally weighted: each month takes the geometric mean of every product's month-on-month change and chains it on. Spot is the month's last session average; contract is TrendForce's public second-half figure. A product with no public price that month sits it out, and a one- or two-month gap is filled geometrically. No weights, no smoothing, no forecasts.") + "</p>")
    return h + "</section>"


def members(zh, M, P):
    ms = M["months"]
    h = ('<div class="ut zx-tb"><table><thead><tr><th style="text-align:left">' + T(zh, "品项", "Product") + "</th><th>" + T(zh, "类型", "Type") + "</th><th>"
         + T(zh, "最新价（美元）", "Latest ($)") + "</th><th>" + T(zh, "截至", "As of") + "</th><th>" + T(zh, "1 个月", "1 month") + "</th><th>" + T(zh, "1 年", "1 year")
         + "</th><th>" + T(zh, "两年倍数", "2-yr ×") + "</th><th>" + T(zh, "两年走势", "2-yr path") + "</th></tr></thead><tbody>")
    for grp in ("DRAM", "NAND"):
        h += f'<tr class="gp"><td colspan="8">{grp}</td></tr>'
        for k, p in P.items():
            if p["group"] != grp:
                continue
            v = p["values"]
            lv = p["now"][1] if p["now"] else p["last"][1]
            li = ms.index(p["last"][0])
            prev = next((v[j] for j in range(li - 1, -1, -1) if v[j] is not None), None)
            m1 = chg(p["now"][1], p["last"][1]) if p["now"] else chg(p["last"][1], prev)
            y1 = chg(p["last"][1], filled(v)[li - 12]) if li >= 12 else None
            f0 = next(x for x in v if x is not None)
            kind = T(zh, "合约", "Contract") if p["kind"] == "contract" else T(zh, "现货", "Spot")
            asof = p["asof"] if len(p["asof"]) > 7 else ym(p["asof"], zh)
            h += (f'<tr><td class="nm">{esc(p["zh"] if zh else p["en"])}<small>{esc(p["unit_zh"] if zh else p["unit_en"])}</small></td><td>{kind}</td>'
                  f'<td>{lv:,.2f}</td><td class="mut">{asof}</td>{pc(m1)}{pc(y1)}<td>{p["last"][1] / f0:.1f}×</td><td class="sp">{spark(v, m1)}</td></tr>')
    h += "</tbody></table></div>"
    h += '<p class="tcap">' + T(zh, "“1 个月”：现货品项是月内最新价较上月末，合约品项是最近一个月的环比。合约品项按 TrendForce 公开页更新，比韩国媒体转引晚约一个月。走势线为对数刻度。",
                                 "“1 month”: for spot, the latest print against last month end; for contract, the latest month-on-month change. Contract products follow TrendForce's public page, about a month behind the press. Path lines are on a log scale.") + "</p>"
    return h


def shell(lang, title, desc, path):
    h = gh.shell(lang, f"{title} | ZX Capital", desc[:155], path, "industry")
    return h.replace("</head>", f"<style>{ui.CSS}{CSS}</style></head>") + '<div class="hx zt">'


def crumbs(zh, p, items):
    out = [f'<a href="{p}/">{T(zh, "首页", "Home")}</a>']
    for href, name in items:
        out.append(f'<a href="{p}{href}">{esc(name)}</a>' if href else f'<span style="color:var(--t)">{esc(name)}</span>')
    return '<div class="bc" style="margin:0">' + " <span>/</span> ".join(out) + "</div>"


def credit_line(zh, C):
    parts = []
    for k, label in (("dram", "DRAM"), ("ssd", "NAND"), ("hbm", "HBM")):
        c = C[k]
        parts.append(f'{label}: <a href="{c["page"]}" target="_blank" rel="noopener">{esc(c["artist"])}</a>, {esc(c["license"])}')
    return '<p class="tcap" style="margin-top:6px">' + T(zh, "图片来自 Wikimedia Commons · ", "Photos via Wikimedia Commons · ") + " · ".join(parts) + "</p>"



# ---------------------------------------------------------------- latest developments + memory stocks
CUR = {"USD": "$", "KRW": "₩", "JPY": "JP¥", "CNY": "CN¥"}


def dkey(d):
    return d if len(d) >= 10 and d[4] == "-" and d[7] == "-" else d[:7] + "-01"


def md(d, zh):
    y, m, dd = d[:10].split("-")
    return f"{int(m)}月{int(dd)}日" if zh else datetime.date(int(y), int(m), int(dd)).strftime("%b %-d" if os.name != "nt" else "%b %#d")


def big(v, cur, zh):
    """Revenue-sized amounts in the company's own currency."""
    if v is None:
        return "—"
    a = abs(v)
    if cur == "USD":
        return f"${v / 1e8:,.0f} 亿" if zh else (f"${v / 1e9:,.1f}B" if a < 1e12 else f"${v / 1e12:,.2f}T")
    unit = {"KRW": ("韩元", "KRW"), "JPY": ("日元", "JPY"), "CNY": ("元", "CNY")}.get(cur, (cur, cur))
    if zh:
        return f"{v / 1e12:,.1f} 万亿{unit[0]}" if a >= 1e12 else f"{v / 1e8:,.0f} 亿{unit[0]}"
    return f"{unit[1]} {v / 1e12:,.1f}tn" if a >= 1e12 else f"{unit[1]} {v / 1e9:,.1f}bn"


def sgn(v, d=1):
    return f"{'+' if v > 0 else ''}{v:.{d}f}%"


def streak(a, i):
    m = mom(a, i)
    if not m:
        return 0
    n = 0
    while i - n >= 1 and mom(a, i - n) is not None and (mom(a, i - n) > 0) == (m > 0) and mom(a, i - n) != 0:
        n += 1
    return n


def auto_news(zh, M, HJ, S, today):
    """Items written from the data each day: earnings ahead and results, the
    month's contract print, and big weekly spot moves. Hand items of the same
    kind close by in time win, so nothing is said twice."""
    hand = [n for n in (M.get("news") or [])]
    out = []

    def hand_near(kind, d, days=4):
        for n in hand:
            if n.get("kind") == kind:
                try:
                    if abs((datetime.date.fromisoformat(dkey(n["date"])) - datetime.date.fromisoformat(d)).days) <= days:
                        return True
                except ValueError:
                    pass
        return False

    # earnings ahead and results
    st = (S or {}).get("stocks", {})
    t0 = datetime.date.fromisoformat(today)
    for t, e in ((S or {}).get("earn") or {}).items():
        x = st.get(t)
        nd = e.get("next")
        if not x or not nd:
            continue
        dd = (datetime.date.fromisoformat(nd) - t0).days
        if 0 <= dd <= 21 and not any(n.get("upcoming") and n.get("tk") == t for n in hand):
            out.append(dict(date=nd, upcoming=True, auto=True,
                            text=T(zh, f"待看：{x['zh']}预计 {md(nd, True)}公布季度业绩。", f"Ahead: {x['en']} is due to report quarterly results on {md(nd, False)}."),
                            src="Yahoo Finance", url=f"https://finance.yahoo.com/quote/{t}/"))
    for ev in (S or {}).get("events", []):
        x = st.get(ev["tk"])
        if not x or (t0 - datetime.date.fromisoformat(ev["date"])).days > 120:
            continue
        cur = x["cur"]
        q = ev["qend"]
        zh_t = f"{x['zh']}公布截至 {int(q[:4])} 年 {int(q[5:7])} 月的季度业绩：营收 {big(ev['rev'], cur, True)}"
        en_t = f"{x['en']} reported the quarter to {datetime.date.fromisoformat(q):%b %Y}: revenue {big(ev['rev'], cur, False)}"
        if ev.get("yoy") is not None:
            zh_t += f"，同比 {sgn(ev['yoy'], 0)}"
            en_t += f", {sgn(ev['yoy'], 0)} year on year"
        if ev.get("gm") is not None:
            zh_t += f"；毛利率 {ev['gm']:.0f}%"
            en_t += f"; gross margin {ev['gm']:.0f}%"
        if ev.get("ni") is not None:
            zh_t += f"；净利润 {big(ev['ni'], cur, True)}"
            en_t += f"; net income {big(ev['ni'], cur, False)}"
        out.append(dict(date=ev["date"], auto=True, text=T(zh, zh_t + "。", en_t + "."), src="Yahoo Finance",
                        url=f"https://finance.yahoo.com/quote/{ev['tk']}/financials/"))

    # the month's contract print
    ms, dc, nc = M["months"], M["dram_contract"], M["nand_contract"]
    last = len(ms) - 1
    if dc[last] is not None and nc[last] is not None and not any(n.get("contract") == ms[last] for n in hand):
        y, m = int(ms[last][:4]), int(ms[last][5:])
        d = f"{y + m // 12}-{m % 12 + 1:02d}-01"
        parts_zh, parts_en = [], []
        for name, a in (("DDR4 8Gb", dc), ("NAND 128Gb MLC", nc)):
            mm, k = mom(a, last), streak(a, last)
            if mm is None:
                continue
            run_zh = f"，连续 {k} 个月{'上涨' if mm > 0 else '下跌'}" if k >= 2 else ""
            run_en = f", {k} {'rises' if mm > 0 else 'falls'} in a row" if k >= 2 else ""
            parts_zh.append(f"{name} {sgn(mm)} 至 ${a[last]:.2f}{run_zh}")
            parts_en.append(f"{name} {sgn(mm)} to ${a[last]:.2f}{run_en}")
        if parts_zh:
            out.append(dict(date=d, auto=True, text=T(zh, f"{ym(ms[last], True)}合约价：" + "；".join(parts_zh) + "。",
                                                       f"{datetime.date(y, m, 1):%B} contracts: " + "; ".join(parts_en) + "."),
                            src="TrendForce", url="https://www.trendforce.com/price/dram/dram_contract"))

    # big weekly spot moves
    days = (HJ or {}).get("days", {})
    if days:
        dl = max(days)
        base = [d for d in days if d <= (datetime.date.fromisoformat(dl) - datetime.timedelta(days=7)).isoformat()]
        if base and not hand_near("spot", dl):
            b = max(base)
            pz, pe = [], []
            for key, nm in (("DDR4 8Gb (1Gx8) 3200", "DDR4 8Gb"), ("DDR5 16Gb (2Gx8) 4800/5600", "DDR5 16Gb")):
                v, v0 = days[dl].get(key), days[b].get(key)
                if v and v0 and abs(v / v0 - 1) >= 0.05:
                    pz.append(f"{nm} {sgn((v / v0 - 1) * 100)} 至 ${v:.2f}")
                    pe.append(f"{nm} {sgn((v / v0 - 1) * 100)} to ${v:.2f}")
            if pz:
                out.append(dict(date=dl, auto=True, text=T(zh, f"DRAM 现货较 {md(b, True)}：" + "，".join(pz) + "。", f"DRAM spot since {md(b, False)}: " + ", ".join(pe) + "."),
                                src="DRAMeXchange", url="https://www.dramexchange.com/"))
    wf = (HJ or {}).get("wafer", {})
    if len(wf) >= 2:
        w1, w0 = sorted(wf)[-1], sorted(wf)[-2]
        v, v0 = wf[w1].get("512Gb TLC"), wf[w0].get("512Gb TLC")
        if v and v0 and abs(v / v0 - 1) >= 0.05 and not hand_near("spot", w1, 5):
            out.append(dict(date=w1, auto=True, text=T(zh, f"512Gb TLC 晶圆现货一周 {sgn((v / v0 - 1) * 100)}，至 ${v:.3f}。", f"512Gb TLC wafer spot {sgn((v / v0 - 1) * 100)} on the week, to ${v:.3f}."),
                            src="DRAMeXchange", url="https://www.dramexchange.com/"))
    return out


def news_block(zh, M, HJ, S, today):
    t0 = datetime.date.fromisoformat(today)
    hand = []
    for n in M.get("news") or []:
        if n.get("upcoming"):
            try:
                if (t0 - datetime.date.fromisoformat(dkey(n["date"]))).days > 1:
                    continue  # it has happened; the result item takes over
            except ValueError:
                pass
        hand.append(dict(date=n["date"], upcoming=n.get("upcoming"), text=n["zh"] if zh else n["en"], src=n["src"], url=n["url"]))
    items = sorted(hand + auto_news(zh, M, HJ, S, today), key=lambda n: dkey(n["date"]), reverse=True)[:10]
    if not items:
        return ""
    hd = max((dkey(n["date"]) for n in hand if not n.get("upcoming") and len(n["date"]) == 10), default=None)
    sub = T(zh, f"价格与行业要闻。人工整理的条目截至 {hd}；标“自动”的条目每天由价格和财报数据生成。" if hd else "价格与行业要闻；标“自动”的条目每天由价格和财报数据生成。",
            f"Price moves and industry news. Hand-written items run to {hd}; items marked 'auto' are written each day from price and earnings data." if hd else "Price moves and industry news; items marked 'auto' are written each day from price and earnings data.")
    h = h2(T(zh, "近期动态", "Latest developments"), sub) + '<ul class="mm-news">'
    for n in items:
        tag = f'<span class="mm-auto">{T(zh, "自动", "auto")}</span>' if n.get("auto") else ""
        h += (f'<li{" class=\"soon\"" if n.get("upcoming") else ""}><time>{esc(n["date"])}</time>{tag}{esc(n["text"])}'
              f'<a href="{n["url"]}" target="_blank" rel="noopener">{esc(n["src"])} ↗</a></li>')
    return h + "</ul>"


def stocks_block(zh, p, S, X, ms):
    st = (S or {}).get("stocks") or {}
    if not st:
        return ""
    rows = list(st.items())
    hi = {}
    for t, x in rows:
        hi.setdefault(x["hi_date"][:7], []).append(t)
    mm, who = max(hi.items(), key=lambda kv: len(kv[1]))
    avg = sum(x["dd"] for _, x in rows) / len(rows)
    ix = X["all"]
    pk = max(range(len(ix)), key=lambda i: ix[i])
    if pk == len(ix) - 1:
        ixs = T(zh, f"珍兴存储价格指数仍在月度高点（{ym(ms[pk], True)}）。", f"The ZX Memory Price Index is still at its monthly high ({ms[pk]}).")
    else:
        ixs = T(zh, f"珍兴存储价格指数的月度高点在 {ym(ms[pk], True)}，{ym(ms[-1], True)}比高点低 {abs(ix[-1] / ix[pk] * 100 - 100):.0f}%。",
                f"The ZX Memory Price Index peaked in {ms[pk]} and was {abs(ix[-1] / ix[pk] * 100 - 100):.0f}% below that in {ms[-1]}.")
    n = len(rows)
    some_zh = f"{n} 只存储股的一年高点都出现在 {ym(mm, True)}" if len(who) == n else f"{n} 只存储股里有 {len(who)} 只的一年高点出现在 {ym(mm, True)}"
    some_en = f"All {n} memory stocks set their one-year high in {mm}" if len(who) == n else f"{len(who)} of these {n} memory stocks set their one-year high in {mm}"
    lead = T(zh, some_zh + f"，目前平均比各自高点低 {abs(avg):.0f}%。" + ixs + "股价通常先于合约价见顶。",
             some_en + f"; on average they now sit {abs(avg):.0f}% below it. " + ixs + " Share prices usually turn before contract prices.")
    asof = sorted({x["asof"] for _, x in rows})
    h = h2(T(zh, "存储股", "Memory stocks"),
           T(zh, f"美、韩、日、A 股的主要存储公司，收盘价截至 {asof[-1]}（美股为 {st.get('MU', {}).get('asof', asof[0])}），Yahoo Finance，每天自动更新。",
             f"The main listed memory makers in the US, Korea, Japan and China. Closes to {asof[-1]} (US: {st.get('MU', {}).get('asof', asof[0])}), Yahoo Finance, refreshed daily."))
    h += f'<p class="mm-lead">{lead}</p>'
    h += ('<div class="ut zx-tb"><table><thead><tr><th>' + T(zh, "公司", "Company") + "</th><th>" + T(zh, "股价", "Price") + "</th><th>" + T(zh, "今日", "Day")
          + "</th><th>" + T(zh, "近1月", "1M") + "</th><th>" + T(zh, "今年", "YTD") + "</th><th>" + T(zh, "近1年", "1Y") + "</th><th>"
          + T(zh, "距一年高点", "From 1Y high") + "</th><th>" + T(zh, "市盈率", "P/E") + "</th><th>" + T(zh, "市值（美元）", "Mkt cap ($)") + "</th><th>"
          + T(zh, "下次财报", "Next report") + '</th><th class="l">' + T(zh, "近一年走势", "Past year") + "</th></tr></thead><tbody>")
    earn = (S or {}).get("earn") or {}
    for t, x in rows:
        nm = esc(x["zh"] if zh else x["en"])
        nm = f'<a class="tk" href="{p}{x["page"]}">{nm}</a>' if x.get("page") else nm
        px = x["px"]
        pxs = f'{CUR.get(x["cur"], "")}{px:,.0f}' if px >= 1000 else f'{CUR.get(x["cur"], "")}{px:,.2f}'
        cap = x.get("mcap_usd")
        caps = "—" if not cap else (f"${cap / 1e8:,.0f} 亿" if zh else (f"${cap / 1e12:.2f}T" if cap >= 1e12 else f"${cap / 1e9:,.0f}B"))
        nd = (earn.get(t) or {}).get("next") or "—"
        h += (f'<tr><td>{nm} <span class="mut" style="font-family:\'Space Mono\',monospace;font-size:11px">{t}</span>'
              f'<small class="mm-biz">{esc(x["biz_zh"] if zh else x["biz_en"])}</small></td><td>{pxs}</td>{pc(x["d1"])}{pc(x["m1"])}{pc(x["ytd"])}{pc(x["y1"])}{pc(x["dd"])}'
              f'<td>{f"{x["pe"]:.1f}" if x.get("pe") else "—"}</td><td>{caps}</td><td>{nd}</td><td class="sp">{spark(x["spark"], x["y1"] if x.get("y1") is not None else None)}</td></tr>')
    h += "</tbody></table></div>"
    h += '<p class="tcap">' + T(zh, "市值按当日汇率折算成美元。市盈率为过去 12 个月，亏损或缺数据时留空。财报日期来自 Yahoo 日历，以公司公告为准。",
                                "Market caps converted to dollars at the day's exchange rate. P/E is trailing twelve months, blank when negative or missing. Report dates are Yahoo's calendar; the companies' own announcements prevail.") + "</p>"
    return h


def memory_page(lang, M, C, H, HI, HJ=None, S=None):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/memory/"
    ms = M["months"]
    dc, ds, nc = M["dram_contract"], M["dram_spot"], M["nand_contract"]
    last = len(ms) - 1
    title = T(zh, "存储芯片", "Memory chips")
    lede = T(zh, "珍兴资本存储价格指数，以及 DRAM、NAND 闪存和 HBM 三类存储芯片是什么、用在哪里、谁在生产，和近两年逐月合约价与现货价。",
             "The ZX Capital Memory Price Index, plus what DRAM, NAND flash and HBM are, where they go and who makes them, with two years of monthly contract and spot prices.")
    meta = T(zh, f"<b>合约价截至 {ym(ms[last], zh)}</b> · 现货价截至 {M['spot_now']['date']} · TrendForce / DRAMeXchange（经韩国媒体转引）· 合约价每月更新，现货价每个交易日更新",
             f"<b>Contract prices to {ms[last]}</b> · spot to {M['spot_now']['date']} · TrendForce / DRAMeXchange, as reported by the Korean press · contract prices monthly, spot every trading day")
    d0, n0 = first(dc), first(nc)
    d_mult, n_mult = dc[last] / dc[d0], nc[last] / nc[n0]
    pk = max((i for i in range(len(ds)) if ds[i] is not None), key=lambda i: ds[i])
    spot_s = (T(zh, f"现货价在 {ym(ms[pk], zh)}见顶（${ds[pk]:.2f}），之后回落。", f"Spot peaked at ${ds[pk]:.2f} in {ms[pk]} and has eased since.")
              if pk < last else T(zh, "现货价仍在高位。", "Spot is still at its high."))
    auto = set(M.get("auto", []))
    d_m, n_m = mom(dc, last), mom(nc, last)
    spot8 = next(r for r in M["spot_now"]["rows"] if r[0].startswith("DDR4 8Gb (1Gx8) 3200"))

    h = shell(lang, title, lede, path)
    h += (f'<header class="hub-h">{crumbs(zh, p, [("/industry/", T(zh, "行业研究", "Industry research")), (None, title)])}'
          f'<h1>{esc(title)}</h1><p>{esc(lede)}</p><div class="meta">{meta}</div></header>')
    P, X = zx_index(M, {"items": HI})
    h += hero(zh, M, P, X)
    h += h2(T(zh, "指数成分", "What is in the index"),
            T(zh, f"{len(P)} 个品项全部来自 DRAMeXchange / TrendForce 公开报价，按产品线分组。", f"All {len(P)} products are public DRAMeXchange / TrendForce quotes, grouped by product line."))
    h += members(zh, M, P)
    h += kpis([
        (T(zh, "DDR4 8Gb 合约价", "DDR4 8Gb contract"), f"${dc[last]:.2f}",
         T(zh, f"环比 {d_m:+.1f}% · 两年 {d_mult:.1f} 倍", f"{d_m:+.1f}% m/m · {d_mult:.1f}× in two years"), ""),
        (T(zh, "NAND 128Gb MLC 合约价", "NAND 128Gb MLC contract"), f"${nc[last]:.2f}",
         T(zh, f"环比 {n_m:+.1f}% · 两年 {n_mult:.1f} 倍", f"{n_m:+.1f}% m/m · {n_mult:.1f}× in two years"), ""),
        (T(zh, "DDR4 8Gb 现货价", "DDR4 8Gb spot"), f"${spot8[1]:.2f}",
         T(zh, f"{M['spot_now']['date']} · 比月合约价高 {spot8[1] / dc[last] * 100 - 100:.0f}%", f"{M['spot_now']['date']} · {spot8[1] / dc[last] * 100 - 100:.0f}% above contract"), ""),
        (T(zh, "HBM4 2026 年价格", "HBM4, 2026"), "≈$16/GB",
         T(zh, "年度长约 · 无公开月价", "annual contracts · no public monthly price"), ""),
    ])

    h += news_block(zh, M, HJ, S, datetime.date.today().isoformat())
    h += stocks_block(zh, p, S, X, ms)

    # ---- the three products
    h += h2(T(zh, "三类主要产品", "The three main products"),
            T(zh, "按位计算，DRAM 和 NAND 占存储芯片市场的绝大部分；HBM 是把 DRAM 芯片垂直堆叠后的高端形态，专供 AI 加速卡。",
              "DRAM and NAND make up nearly all memory sold by the bit. HBM is DRAM stacked vertically, built for AI accelerators."))
    cards = [
        ("dram", "DRAM", T(zh, "动态随机存储器", "dynamic RAM"),
         T(zh, "电脑和手机的“工作台”：CPU 正在处理的数据放在这里，读写极快，但断电即失，需要不停刷新。",
           "The working memory of computers and phones: fast to read and write, but it forgets everything when the power goes and must be refreshed constantly."),
         [(T(zh, "主要规格", "Types"), "DDR4 · DDR5 · LPDDR5X · GDDR7"),
          (T(zh, "用途", "Used in"), T(zh, "服务器、PC、手机、显卡", "servers, PCs, phones, graphics cards")),
          (T(zh, "主要厂商", "Makers"), T(zh, "三星、SK 海力士、美光、长鑫存储", "Samsung, SK hynix, Micron, CXMT"))],
         T(zh, f"DDR4 8Gb 合约价 <b>${dc[last]:.2f}</b>（{ym(ms[last], zh)}）", f"DDR4 8Gb contract <b>${dc[last]:.2f}</b> ({ms[last]})")),
        ("ssd", "NAND Flash", T(zh, "闪存", "flash"),
         T(zh, "断电后数据不丢的“仓库”：固态硬盘、手机存储、U 盘和存储卡都用它。容量大、单位成本低，但比 DRAM 慢得多。",
           "Storage that keeps data with the power off: SSDs, phone storage, USB drives and memory cards. Dense and cheap per bit, but far slower than DRAM."),
         [(T(zh, "主要规格", "Types"), T(zh, "SLC · MLC · TLC · QLC，3D 堆叠 200–300 层以上", "SLC · MLC · TLC · QLC, 3D stacks of 200–300+ layers")),
          (T(zh, "用途", "Used in"), T(zh, "数据中心 SSD、PC、手机、存储卡", "data-centre SSDs, PCs, phones, memory cards")),
          (T(zh, "主要厂商", "Makers"), T(zh, "三星、SK 海力士（含 Solidigm）、铠侠、闪迪、美光、长江存储", "Samsung, SK hynix (incl. Solidigm), Kioxia, SanDisk, Micron, YMTC"))],
         T(zh, f"128Gb MLC 合约价 <b>${nc[last]:.2f}</b>（{ym(ms[last], zh)}）", f"128Gb MLC contract <b>${nc[last]:.2f}</b> ({ms[last]})")),
        ("hbm", "HBM", T(zh, "高带宽存储器", "high-bandwidth memory"),
         T(zh, "把 8–16 片 DRAM 用硅通孔叠在一起，紧贴 GPU 封装，带宽是普通内存的十几倍。英伟达、AMD 的 AI 加速卡离不开它。图中 GPU 四周的四个方块就是 HBM。",
           "Eight to sixteen DRAM dies stacked with through-silicon vias and packaged right next to the GPU, for many times the bandwidth of ordinary memory. AI accelerators from Nvidia and AMD depend on it. The four squares around the GPU in the photo are HBM stacks."),
         [(T(zh, "主要规格", "Types"), "HBM3 · HBM3E · HBM4（8/12/16-Hi）"),
          (T(zh, "用途", "Used in"), T(zh, "AI 训练和推理加速卡", "AI training and inference accelerators")),
          (T(zh, "主要厂商", "Makers"), T(zh, "SK 海力士、三星、美光", "SK hynix, Samsung, Micron"))],
         T(zh, "HBM4 2026 年约 <b>$16/GB</b>，按年签约", "HBM4 about <b>$16/GB</b> in 2026, priced yearly")),
    ]
    h += '<div class="mm-cards">'
    for img, name, sub, desc, dl, px in cards:
        h += (f'<article class="mm-card"><figure><img src="/assets/industry/{img}.jpg" alt="{esc(name)}" width="720" height="450" loading="lazy"></figure>'
              f'<div class="bd"><h3>{name}<small>{sub}</small></h3><p>{desc}</p><dl>'
              + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in dl) + f'</dl><div class="px">{px}</div></div></article>')
    h += "</div>" + credit_line(zh, C)

    # ---- DRAM
    h += h2(T(zh, "DRAM 逐月价格", "DRAM, month by month"),
            T(zh, "PC 用 DDR4 8Gb（1Gx8）颗粒，美元/颗。合约价是原厂与大客户每月议定的平均成交价，现货价是贸易商之间的即时报价，通常领先合约价。",
              "PC DDR4 8Gb (1Gx8) chips, dollars per chip. The contract price is the monthly average agreed between makers and large buyers; spot is what traders pay each other on the day and usually moves first."))
    h += chart(T(zh, "DDR4 8Gb 合约价与现货价", "DDR4 8Gb contract and spot"), "mm-dram",
               T(zh, f"两年里合约价从 ${dc[d0]:.2f} 涨到 ${dc[last]:.2f}，约 {d_mult:.0f} 倍。2025 年中原厂陆续停产 DDR4、产能转向 HBM 和 DDR5，现货价先涨，合约价随后追上。" + spot_s,
                 f"The contract price went from ${dc[d0]:.2f} to ${dc[last]:.2f} in two years, about {d_mult:.0f}×. Makers began ending DDR4 in mid-2025 and moved capacity to HBM and DDR5; spot jumped first and contracts followed. " + spot_s),
               seg("mm-dram-s", [("log", T(zh, "对数坐标", "Log scale")), ("lin", T(zh, "线性坐标", "Linear"))], "log")
               + lg([("c1", T(zh, "合约价", "Contract")), ("c2", T(zh, "现货价（月末附近）", "Spot (near month end)"))]))

    # ---- NAND
    h += h2(T(zh, "NAND 闪存逐月价格", "NAND flash, month by month"),
            T(zh, "合约价是存储卡和 U 盘用的通用型 128Gb（16Gx8）MLC 颗粒（美元/颗），这是 DRAMeXchange 唯一按月公开的 NAND 合约价。NAND 没有同一品项的现货价，现货价用 SSD 主力的 512Gb TLC 晶圆，两者是不同产品，看走势比看价差更有意义。",
              "The contract price is the general-purpose 128Gb (16Gx8) MLC chip for memory cards and USB drives (dollars per chip), the one NAND contract price DRAMeXchange publishes monthly. There is no spot price for that same part, so spot is the 512Gb TLC wafer used in SSDs. They are different products: compare the paths, not the levels."))
    nsp = M.get("nand_spot") or []
    sp_s = ""
    if any(v is not None for v in nsp):
        spk = max((i for i in range(len(nsp)) if nsp[i] is not None), key=lambda i: nsp[i])
        sl = max(i for i in range(len(nsp)) if nsp[i] is not None)
        sp_s = T(zh, f"现货价用 SSD 主力的 512Gb TLC 晶圆（美元/片当量），{ym(ms[spk], zh)}见顶 ${nsp[spk]:.2f}，{ym(ms[sl], zh)}为 ${nsp[sl]:.2f}；现货先于合约价见顶回落。",
                 f" Spot is the 512Gb TLC wafer that goes into SSDs ($ per 512Gb unit): it peaked at ${nsp[spk]:.2f} in {ms[spk]} and was ${nsp[sl]:.2f} in {ms[sl]}, turning down before the contract price.")
    h += chart(T(zh, "NAND 合约价与现货价", "NAND contract and spot"), "mm-nand",
               nand_story(zh, ms, nc) + sp_s,
               seg("mm-nand-s", [("lin", T(zh, "线性坐标", "Linear")), ("log", T(zh, "对数坐标", "Log scale"))], "lin")
               + lg([("c3", T(zh, "合约价（128Gb MLC 颗粒）", "Contract (128Gb MLC chip)")), ("c4", T(zh, "现货价（512Gb TLC 晶圆，每周报价取月末）", "Spot (512Gb TLC wafer, last weekly print of the month)"))]))

    # ---- table
    h += h2(T(zh, "逐月数据", "Monthly data"))
    h += ('<div class="ut" style="max-height:460px"><table><thead><tr><th>' + T(zh, "月份", "Month") + "</th><th>" + T(zh, "珍兴指数", "ZX index") + "</th><th>" + T(zh, "DDR4 8Gb 合约", "DDR4 8Gb contract")
          + "</th><th>" + T(zh, "环比", "m/m") + "</th><th>" + T(zh, "DDR4 8Gb 现货", "DDR4 8Gb spot") + "</th><th>" + T(zh, "NAND 128Gb 合约", "NAND 128Gb contract")
          + "</th><th>" + T(zh, "环比", "m/m") + "</th><th>" + T(zh, "NAND 512Gb 晶圆现货", "NAND 512Gb wafer spot") + "</th></tr></thead><tbody>")
    for i in range(last, -1, -1):
        nv = nc[i]
        nd = "—" if nv is None else f"${nv:.2f}" + ("*" if ms[i] in M["nand_derived"] else "") + ("†" if f"{ms[i]}:nand_contract" in auto else "")
        dd = money2(dc[i]) + ("†" if f"{ms[i]}:dram_contract" in auto else "")
        h += (f"<tr><td>{ym(ms[i], zh)}</td><td>{X['all'][i]:,.1f}</td><td>{dd}</td>{pc(mom(dc, i))}<td>{'—' if ds[i] is None else f'${ds[i]:.2f}'}</td>"
              f"<td{' class=\"mut\"' if nv is None else ''}>{nd}</td>{pc(mom(nc, i))}<td>{money2(nsp[i] if i < len(nsp) else None)}</td></tr>")
    h += "</tbody></table></div>"
    note = T(zh, "* 由当月公布的环比涨幅倒推。现货价为当月最后一个交易日附近的报价", "* Worked back from the reported month-on-month change. Spot is the last print of the month")
    for mo, day in sorted(M.get("midmonth", {}).items()):
        if mo in ms:
            note += T(zh, f"；{ym(mo, zh)} DDR5/DDR4 16Gb 现货为 {int(day)} 日报价（存档缺月末页面）", f"; {mo} DDR5/DDR4 16Gb spot is the {int(day)}th's print (no archived month-end page)")
    note += T(zh, "。NAND 晶圆现货取当月最后一期周报价。", ". NAND wafer spot is the last weekly print of each month.")
    if auto:
        note += T(zh, " † 由 TrendForce 公开价格页自动补入（比韩国媒体转引晚约一个月）。", " † Filled in automatically from TrendForce's public price page, which runs about a month behind the press.")
    h += '<p class="tcap">' + note + "</p>"

    # ---- spot snapshot
    S = M["spot_now"]
    h += h2(T(zh, "最新现货报价", "Latest spot quotes"),
            T(zh, f"DRAMeXchange 盘后均价，DRAM 截至 {S['date']}，NAND 晶圆截至 {S['wafer_date']}，每个交易日自动更新。eTT 是未经原厂完整测试的颗粒，价格低得多。",
              f"DRAMeXchange session averages: DRAM to {S['date']}, NAND wafers to {S['wafer_date']}, refreshed every trading day. eTT parts are not fully tested by the maker and sell far cheaper."))
    h += ('<div class="ut"><table><thead><tr><th>' + T(zh, "品项", "Item") + "</th><th>" + T(zh, "均价（美元）", "Average ($)") + "</th><th>"
          + T(zh, "较前一日/周", "Change") + "</th></tr></thead><tbody>")
    for name, v, c in S["rows"]:
        h += f"<tr><td>DRAM {esc(name)}</td><td>{v:.3f}</td>{pc(c)}</tr>"
    for name, v, c in S["wafer"]:
        h += f"<tr><td>NAND {T(zh, '晶圆', 'wafer')} {esc(name)}</td><td>{v:.3f}</td>{pc(c)}</tr>"
    h += "</tbody></table></div>"
    days = sorted(H)[-260:]
    if len(days) >= 5:
        h += chart(T(zh, f"DRAM 日度现货价（自 {days[0]} 起逐日记录）", f"Daily DRAM spot (recorded daily since {days[0]})"), "mm-daily", "",
                   lg([("c1", "DDR4 8Gb 3200"), ("c2", "DDR5 16Gb 4800/5600"), ("c3", "DDR4 16Gb 3200")]))

    # ---- HBM
    h += h2(T(zh, "HBM 价格", "HBM prices"),
            T(zh, "HBM 没有公开的月度报价：它由 SK 海力士、三星、美光与英伟达等少数客户逐年谈判、提前一年锁价，市场上看到的只有媒体报道和研究机构估算。下表统一折算成美元/GB。",
              "HBM has no public monthly price. SK hynix, Samsung and Micron negotiate it a year ahead with a handful of buyers such as Nvidia, so all that is visible are press reports and analyst estimates. All figures below are in dollars per GB."))
    kind = {"est": ("", T(zh, "估算", "estimate")), "report": ("", T(zh, "报道", "reported")),
            "fcst": ("f", T(zh, "预测", "forecast")), "ask": ("a", T(zh, "报价", "asking"))}
    h += ('<div class="ut"><table><thead><tr><th>' + T(zh, "代际", "Generation") + "</th><th>" + T(zh, "年份", "Year") + "</th><th>"
          + T(zh, "美元/GB", "$/GB") + "</th><th>" + T(zh, "性质", "Basis") + "</th><th>" + T(zh, "来源", "Source") + "</th></tr></thead><tbody>")
    for r in M["hbm"]:
        k, kl = kind[r["kind"]]
        h += (f'<tr><td><b>{r["gen"]}</b></td><td>{r["period"]}</td><td>{esc(r["usd_gb_zh"] if zh else r["usd_gb"])}</td><td><span class="mm-tag {k}">{kl}</span></td>'
              f'<td style="font-family:inherit;text-align:right"><a href="{r["url"]}" target="_blank" rel="noopener" style="color:#94a3b8">{esc(r["src_zh"] if zh else r["src"])}</a></td></tr>')
    h += "</tbody></table></div>"
    h += ('<div class="mm-note">' + T(zh,
          f"<b>一个反常现象：</b>8Gb 正好是 1GB，所以 DDR4 8Gb 合约价 ${dc[last]:.0f} 就是 ${dc[last]:.0f}/GB，已经高于 2026 年 HBM4 约 $16/GB 的报道价。"
          "HBM 价格一年一签，跟不上 2026 年普通 DRAM 的暴涨；这也是 2027 年 HBM 合约预计大幅上调的原因。不同来源的 HBM 口径差异很大，以上只作量级参考。",
          f"<b>An oddity:</b> 8Gb is exactly 1GB, so DDR4 8Gb at ${dc[last]:.0f} a chip is ${dc[last]:.0f}/GB, above the roughly $16/GB reported for HBM4 in 2026. "
          "HBM is priced once a year and missed 2026's surge in ordinary DRAM, which is why 2027 HBM contracts are expected to reprice sharply. Sources disagree widely on HBM, so treat these as orders of magnitude.") + "</div>")

    # ---- sources
    h += h2(T(zh, "数据来源", "Sources"))
    h += ('<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in M["sources"]) + "</ul>")
    h += '<p class="tdisc">' + T(zh, "TrendForce / DRAMeXchange 的完整价格库需要付费，这里的月度数据来自其每月月底公开发布、并被韩国主流媒体转引的数字。仅供研究参考，不构成投资建议。",
                                  "TrendForce / DRAMeXchange's full price database is paid. The monthly figures here are the ones it releases publicly at each month end and the Korean press reports. For research only, not investment advice.") + "</p></div>"
    h += seo.related(h, lang)
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": title, "description": lede, "url": "https://zxcapitalgroup.com" + path,
          "temporalCoverage": f"{ms[0]}/{ms[last]}", "creator": {"@type": "Organization", "name": "ZX Capital"}}
    h = gh.close(h, lang, ld)
    data = {k: M[k] for k in ("months", "dram_contract", "dram_spot", "nand_contract", "nand_derived", "nand_spot") if k in M}
    data["ix"] = {k: ([round(x, 2) for x in v] if isinstance(v, list) else round(v, 2) if isinstance(v, float) else v) for k, v in X.items()}
    if len(days) >= 5:
        data["daily"] = [days] + [[H[d].get(k) for d in days] for k in ("DDR4 8Gb (1Gx8) 3200", "DDR5 16Gb (2Gx8) 4800/5600", "DDR4 16Gb (2Gx8) 3200")]
    js = "<script>window.MD=" + json.dumps(data, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{JS}</script>"
    g.page(path.lstrip("/") + "index.html", h.replace("</body>", js + "</body>"))
    return path


def fig(vals, color, big, small, bars=False, log=False):
    """Card header panel: a big number over a small chart drawn from real series values."""
    vs = [(math.log(v) if log else v) for v in vals if v is not None]
    lo, hi = min(vs + [0 if not log else min(vs)]), max(vs)
    W, H, n = 320, 120, len(vs)
    y = lambda v: H - 6 - (v - lo) / ((hi - lo) or 1) * (H - 18)
    if bars:
        bw = W / n
        body = "".join(f'<rect x="{i * bw + bw * .18:.1f}" y="{y(v):.1f}" width="{bw * .64:.1f}" height="{H - y(v):.1f}" rx="3" fill="{color}" opacity="{.45 + .55 * i / max(n - 1, 1):.2f}"/>' for i, v in enumerate(vs))
    else:
        pts = " ".join(f"{i / (n - 1) * W:.1f},{y(v):.1f}" for i, v in enumerate(vs))
        gid = "fg" + color.strip("#")
        body = (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity=".35"/>'
                f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
                f'<polygon points="0,{H} {pts} {W},{H}" fill="url(#{gid})"/><polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>')
    return (f'<div class="ind-fig"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">{body}</svg>'
            f'<p><strong style="color:{color}">{big}</strong><small>{small}</small></p></div>')


def hub_page(lang, M, HI):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/industry/"
    title = T(zh, "行业研究", "Industry research")
    lede = T(zh, "沿着 AI 的产业链往上游走：算力集群要芯片和存储，芯片之间要光模块连接，整座数据中心最后要电。每个环节都用真实价格、财报和建设数据跟踪。“大模型开发”页讲模型本身怎样训练出来、花多少钱。另设特斯拉专页，跟踪 Robotaxi 和 FSD 的落地进度；“癌症疫苗”页跟踪主要癌症的致死率趋势和疫苗、新药的临床试验。",
             "Following AI up its supply chain: compute clusters need chips and memory, the chips need optical links, and the whole data centre needs power. Each link is tracked with real prices, filings and build-out data. A page on building LLMs covers how the models themselves are trained and what that costs. A Tesla page follows robotaxi and FSD as they roll out, and a cancer page tracks how deadly the major cancers are and how vaccines and new drugs fare in trials.")
    h = shell(lang, title, lede, path)
    h += f'<header class="hub-h">{crumbs(zh, p, [(None, title)])}<h1>{esc(title)}</h1><p>{esc(lede)}</p></header>'
    P, X = zx_index(M, {"items": HI})
    xv = X.get("all_now") or X["all"][-1]
    ap = os.path.join(ROOT, "data", "industry_ai.json")
    D = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else None
    cards = []
    if D:
        today = datetime.date.today().isoformat()
        E = D["epoch"]
        lg_ = [r for r in E["largest"] if r[0] <= today and r[2] > 0]
        top = E["sites"][0]
        cards.append((f"{p}/industry/ai/", fig([r[2] for r in lg_][::3] + [lg_[-1][2]], "#a78bfa", f"{top['now_mw'] / 1000:.2f} GW",
                      T(zh, f"最大单体 · {top['name']}", f"Largest site · {top['name']}"), log=True),
                      T(zh, "AI 算力集群", "AI compute"),
                      T(zh, "以 Leopold Aschenbrenner《Situational Awareness》的预测为尺，对照真实数据中心规模和五大云厂商资本开支。",
                        "Leopold Aschenbrenner's Situational Awareness forecasts set against real data-centre sizes and the big five's capital spending.")))
    lp = os.path.join(ROOT, "data", "llm_dev.json")
    if os.path.exists(lp):
        LM = json.load(open(lp, encoding="utf-8"))["models"]
        ym_ = {}
        for m in LM:
            if m["date"] >= "2018":
                ym_[m["date"][:4]] = max(ym_.get(m["date"][:4], 0), m["flop"])
        tm = max(LM, key=lambda m: m["flop"])
        e = int(math.floor(math.log10(tm["flop"])))
        cards.append((f"{p}/industry/llm/", fig([ym_[k] for k in sorted(ym_)], "#22d3ee", f"{tm['flop'] / 10 ** e:.1f}e{e} FLOP",
                      T(zh, f"已知最大训练算力 · {tm['name']}", f"Largest known training run · {tm['name']}"), bars=True, log=True),
                      T(zh, "大模型开发", "Building LLMs"),
                      T(zh, "算力、数据和代码，预训练、后训练和对齐各步骤，评估方法，训练成本与推理价格。",
                        "Compute, data and code; pre-training, post-training and alignment; evaluation; training cost and serving prices.")))
    cards.append((f"{p}/industry/memory/", fig(X["all"], "#00dc82", f"{xv:,.0f}", T(zh, f"珍兴资本存储价格指数 · {ym(M['months'][0], zh)} = 100", f"ZX Memory Price Index · {M['months'][0]} = 100"), log=True),
                  T(zh, "存储芯片", "Memory chips"),
                  T(zh, f"DRAM、NAND、HBM 三类产品，{len(P)} 个品项近两年逐月价格。", f"DRAM, NAND and HBM, with two years of monthly prices for {len(P)} products.")))
    if D:
        cn = D["cn_optical"]["300308"]["q"]
        qs = sorted(k for k in cn if k >= "2022Q1")
        cards.append((f"{p}/industry/optical/", fig([cn[k][0] for k in qs], "#60a5fa", T(zh, f"{cn[qs[-1]][0]:.0f} 亿元", f"¥{cn[qs[-1]][0] / 10:.1f}bn"),
                      T(zh, f"中际旭创 {qs[-1]} 单季营收", f"Innolight revenue, {qs[-1]}")),
                      T(zh, "光模块", "Optical modules"),
                      T(zh, "800G 到 1.6T 的换代、A 股与美股龙头逐季收入、产业链与股价。", "The 800G-to-1.6T upgrade, leaders' quarterly revenue in China and the US, the supply chain and share prices.")))
        F = json.load(open(os.path.join(ROOT, "content", "industry_ai.json"), encoding="utf-8"))
        pj = F["power"]["pjm"]["rows"]
        cards.append((f"{p}/industry/power/", fig([r[1] for r in pj], "#f0a050", f"${pj[-1][1]:.0f}",
                      T(zh, f"PJM 容量电价 {pj[-1][0]}（美元/兆瓦·天）", f"PJM capacity price {pj[-1][0]} ($/MW-day)"), bars=True),
                      T(zh, "电力", "Power"),
                      T(zh, "数据中心用电、电网容量电价、电价和燃气轮机订单：Leopold 说的终极瓶颈走到了哪一步。", "Data-centre demand, grid capacity prices, power prices and turbine orders: how far Leopold's ultimate bottleneck has come.")))
    tp = os.path.join(ROOT, "data", "tesla.json")
    TR = (json.load(open(tp, encoding="utf-8")).get("robotaxi") or {}) if os.path.exists(tp) else {}
    ta = [v for v in (TR.get("series") or {}).get("active", []) if v]
    if ta:
        cards.append((f"{p}/industry/tesla/", fig(ta[::max(1, len(ta) // 40)] + [ta[-1]], "#f472b6", f"{TR['active']:,}",
                      T(zh, f"Robotaxi 在运营车队 · {TR['day']}", f"Robotaxis in service · {TR['day']}"), log=True),
                      T(zh, "特斯拉", "Tesla"),
                      T(zh, "Robotaxi 车队逐日规模、FSD 付费客户和各市场开通情况、全球与中欧美销量。", "The robotaxi fleet day by day, paying FSD customers by market, and sales worldwide, in China, Europe and the US.")))
    h += '<div class="ind-grid g2">'
    for href, f, t, d in cards:
        h += f'<a class="ind-card" href="{href}">{f}<div><b>{t}</b><span>{d}</span></div></a>'
    h += "</div>"
    cp = os.path.join(ROOT, "content", "oncology.json")
    if os.path.exists(cp):
        OC = json.load(open(cp, encoding="utf-8"))
        sp = os.path.join(ROOT, "data", "cancer_stats.json")
        if os.path.exists(sp):
            import gen_industry_onco
            gen_industry_onco.merge(OC, json.load(open(sp, encoding="utf-8")))
        sv = sorted(c["surv"][2] for c in OC["cancers"] if c["surv"][2] is not None)
        nc = len(OC["cancers"])
        us = OC["overall"]["us_surv"]
        h += h2(T(zh, "肿瘤", "Oncology"), T(zh, "主要癌症的致死率与趋势，以及各癌种疫苗和新药的最新试验结果。不是医疗建议。",
                                              "How deadly the major cancers are and how that is changing, with the latest vaccine and drug trial results. Not medical advice."))
        h += '<div class="ind-grid g2">'
        h += (f'<a class="ind-card" href="{p}/industry/cancer-vaccine/">'
              + fig(sv, "#22d3ee", f"{us[0]}% → {us[2]}%", T(zh, f"美国癌症五年生存率，1975–77 → {OC['overall'].get('s_per', '2016–22')} · 下方为 {len(sv)} 个癌种", f"US five-year cancer survival, 1975–77 → {OC['overall'].get('s_per', '2016–22')} · bars: {len(sv)} cancers"), bars=True)
              + "<div><b>" + T(zh, "癌症疫苗", "Cancer vaccines") + "</b><span>"
              + T(zh, f"{nc} 个主要癌种按致死程度排序，死亡人数、五年生存率和几十年来的变化；各癌种疫苗和新药（含胰腺癌 RAS 抑制剂）的最新结果。",
                  f"{nc} major cancers ranked by how deadly they are, with deaths, five-year survival and decades of change; the latest results for vaccines and new drugs in each, including a RAS inhibitor for pancreatic cancer.")
              + "</span></div></a></div>")
    h += "</div>"
    h = gh.close(h, lang, {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": lede,
                           "url": "https://zxcapitalgroup.com" + path})
    g.page(path.lstrip("/") + "index.html", h)
    return path


def main():
    g.OUT = ROOT
    M = json.load(open(os.path.join(ROOT, "content", "memory_prices.json"), encoding="utf-8"))
    C = json.load(open(os.path.join(ROOT, "assets", "industry", "credits.json"), encoding="utf-8"))
    hp = os.path.join(ROOT, "data", "memory_spot.json")
    HJ = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
    H, HI = HJ.get("days", {}), HJ.get("items", {})
    sp = os.path.join(ROOT, "data", "memory_stocks.json")
    S = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else None
    out = []
    for lang in ("en", "zh"):
        out += [hub_page(lang, M, HI), memory_page(lang, M, C, H, HI, HJ, S)]
    print("wrote", *out)


if __name__ == "__main__":
    main()
