"""Curated ETF and stock pages: /etf/, /etf/<T>.html, /stock/, /stock/<T>.html (+ /zh/).

    python scripts/gen_picks.py            # PICKS_CACHE=x.pkl to reuse a download

The curated ETFs and the stock picks get hand-written pages with backtests; every
other ticker keeps its template page from refresh_market.py, listed in a
collapsed, searchable table at the bottom of the index.
"""
import json
import os
import re
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_picks"]
import gen_home as gh  # noqa: E402
import tools_ui as ui  # noqa: E402
import picks_data as pdx  # noqa: E402
import picks_content as C  # noqa: E402
import picks_ta as ta  # noqa: E402
import picks_ta_html as tah  # noqa: E402
sys.argv = _argv
g = gh.g
esc = gh.esc
DOMAIN = "https://zxcapitalgroup.com"
TA = {}  # ticker -> picks_ta.analyse(), filled in main()


def T(zh, a, b):
    return a if zh else b


# ------------------------------------------------------------------ numbers
def at(s, when):
    """Last value on or before `when`."""
    s2 = s[s.index <= when]
    return s2.iloc[-1] if len(s2) else None


def stats(s, pr=None, div=None):
    s = s.dropna()
    end, last = s.index[-1], s.iloc[-1]
    o = dict(start=s.index[0], end=end)

    def back(**kw):
        v = at(s, end - pd.DateOffset(**kw))
        return None if v is None or s.index[0] > end - pd.DateOffset(**kw) else v
    for k, kw in (("1m", dict(months=1)), ("3m", dict(months=3)), ("1y", dict(years=1))):
        v = back(**kw)
        o[k] = None if v is None else (last / v - 1) * 100
    ye = at(s, pd.Timestamp(end.year - 1, 12, 31))
    o["ytd"] = None if ye is None else (last / ye - 1) * 100
    for y in (3, 5, 10, 20):
        v = back(years=y)
        o[f"{y}y"] = None if v is None else ((last / v) ** (1 / y) - 1) * 100
    yrs = (end - s.index[0]).days / 365.25
    o["yrs"] = yrs
    o["cagr"] = ((last / s.iloc[0]) ** (1 / yrs) - 1) * 100 if yrs > 0.5 else None
    o["tot"] = (last / s.iloc[0] - 1) * 100
    dd = s / s.cummax() - 1
    o["mdd"] = dd.min() * 100
    o["mdd_d"] = dd.idxmin()
    o["now_dd"] = dd.iloc[-1] * 100
    lr = (s / s.shift(1)).dropna()
    lr = lr[lr.index > end - pd.DateOffset(years=1)]
    o["vol"] = float((lr.apply(lambda x: __import__("math").log(x))).std() * (252 ** 0.5) * 100) if len(lr) > 20 else None
    yend = s.groupby(s.index.year).last()
    cal = {}
    prev = s.iloc[0]
    for y, v in yend.items():
        cal[int(y)] = (v / prev - 1) * 100
        prev = v
    o["cal"] = cal
    o["cal_first_partial"] = s.index[0].month > 1 or s.index[0].day > 7
    if pr is not None:
        p = pr.dropna()
        o["price"], o["prev"] = float(p.iloc[-1]), float(p.iloc[-2])
        o["chg"] = (o["price"] / o["prev"] - 1) * 100
        o["hi52"] = float(p[p.index > end - pd.DateOffset(years=1)].max())
        o["lo52"] = float(p[p.index > end - pd.DateOffset(years=1)].min())
    if div is not None and pr is not None:
        d = div[div.index > end - pd.DateOffset(days=365)]
        # count the payouts of one year, not 13 when two Decembers fall inside the window
        n = 12 if len(d) >= 10 else 4 if len(d) >= 3 else len(d)
        d = d.iloc[-n:] if n else d
        o["ttm"] = float(d.sum())
        o["yld"] = o["ttm"] / o["price"] * 100 if o["ttm"] else 0.0
        o["freq"] = len(d)
    return o


def backtest(s, start, monthly=500.0, lump=10000.0):
    w = s[s.index >= start].dropna()
    if len(w) < 15:
        return None
    lump_end = lump * w.iloc[-1] / w.iloc[0]
    yrs = (w.index[-1] - w.index[0]).days / 365.25
    firsts = w.groupby(w.index.to_period("M")).head(1)
    sh = (monthly / firsts).sum()
    inv = monthly * len(firsts)
    dd = (w / w.cummax() - 1).min() * 100
    return dict(lump=lump_end, cagr=((w.iloc[-1] / w.iloc[0]) ** (1 / yrs) - 1) * 100 if yrs >= 1 else (w.iloc[-1] / w.iloc[0] - 1) * 100,
                inv=inv, dca=sh * w.iloc[-1], dd=dd, months=len(firsts), yrs=yrs)


def windows(s, end):
    out = [("all", s.dropna().index[0])]
    for y in (10, 5, 3, 1):
        st = end - pd.DateOffset(years=y)
        if s.dropna().index[0] <= st:
            out.append((f"{y}y", st))
    return out


def weekly(s):
    return s.dropna().resample("W-FRI").last().dropna()


def r4(v):
    return None if v is None or v != v else float(f"{v:.5g}")


# ------------------------------------------------------------------ html bits
def pv(v, d=1, sign=True, cls=True):
    if v is None or v != v:
        return '<span class="mut">—</span>'
    c = (" class=\"up\"" if v > 0 else " class=\"dn\"" if v < 0 else "") if cls else ""
    return f'<span{c}>{"+" if sign and v > 0 else ""}{v:.{d}f}%</span>'


def pt(v, d=1, sign=True):
    return "—" if v is None or v != v else f'{"+" if sign and v > 0 else ""}{v:.{d}f}%'


def money(v, zh, d=0):
    if v is None or v != v:
        return "—"
    a = abs(v)
    if zh:
        if a >= 1e12:
            t = f"{a / 1e12:.2f}万亿"
        elif a >= 1e8:
            t = f"{a / 1e8:,.0f}亿"
        else:
            t = f"{a:,.{d}f}"
    else:
        t = f"{a / 1e12:.2f}T" if a >= 1e12 else f"{a / 1e9:.1f}B" if a >= 1e9 else f"{a / 1e6:.0f}M" if a >= 1e6 else f"{a:,.{d}f}"
    return ("−" if v < 0 else "") + "$" + t


def linkify(text, p):
    def rep(m):
        stock, t = m.group(1), m.group(2)
        url = f'{p}/stock/{t}.html' if stock else f'{p}/etf/{t}.html'
        return f'<a class="tk" href="{url}">{t}</a>'
    return re.sub(r"\[\[(s:)?([A-Z.]+)\]\]", rep, text)


def logo(t, size=56, dark=False):
    f = t.replace(".", "-")
    bg = "#0f172a" if dark else "#fff"
    return (f'<span class="lt" style="width:{size}px;height:{size}px;background:{bg}">'
            f'<img src="/assets/picks/logo/{f}.png" alt="{t} logo" width="{int(size * .72)}" height="{int(size * .72)}" loading="lazy"></span>')


DARK_LOGO = {"QQQ", "SMH"}  # white artwork


def spark(s, w=220, h=48):
    s = s.dropna()
    s = s[s.index > s.index[-1] - pd.DateOffset(years=1)]
    s = s.resample("W-FRI").last().dropna()
    if len(s) < 3:
        return ""
    lo, hi = s.min(), s.max()
    pts = " ".join(f"{i / (len(s) - 1) * w:.1f},{h - 3 - (v - lo) / (hi - lo or 1) * (h - 6):.1f}" for i, v in enumerate(s))
    up = s.iloc[-1] >= s.iloc[0]
    return f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none"><polyline points="{pts}" class="{"sp-u" if up else "sp-d"}"/></svg>'


def h2(t, sub="", id_=""):
    s = f'<p class="tcap" style="margin:0 2px 12px">{sub}</p>' if sub else ""
    i = f' id="{id_}"' if id_ else ""
    return f'<h2 class="ph2"{i}>{t}</h2>{s}'


def chart(title, id_, cap="", tabs="", legend=""):
    c = f'<p class="tcap">{cap}</p>' if cap else ""
    return f'<div class="uch"><h4>{title}</h4>{c}{tabs}{legend}<div class="ct" id="{id_}"></div></div>'


def seg(id_, opts, on):
    return (f'<div class="seg" id="{id_}" style="display:inline-flex;margin:0 8px 10px 0">' +
            "".join(f'<button type="button" data-v="{v}" class="{"on" if v == on else ""}">{t}</button>' for v, t in opts) + "</div>")


def lg(items):
    return '<div class="lg">' + "".join(f'<span><i class="{c}"></i>{t}</span>' for c, t in items) + "</div>"


def kpis(items):
    return '<div class="ukp">' + "".join(f'<div><small>{a}</small><b class="{c}">{b}</b><em>{e}</em></div>' for a, b, e, c in items) + "</div>"


CSS = r"""
.zt .ph2{font-size:20px;color:#f1f5f9;margin:40px 2px 8px;letter-spacing:-.01em;scroll-margin-top:80px}
.lt{display:inline-grid;place-items:center;border-radius:16px;flex:none;box-shadow:0 0 0 1px rgba(255,255,255,.08)}
.lt img{object-fit:contain;display:block}
.phero{position:relative;border:1px solid #1c2433;border-radius:22px;overflow:hidden;margin:18px 0 22px;background:radial-gradient(120% 140% at 0% 0%,#0f2a22 0%,#0b1119 45%,#090c12 100%)}
.phero.ph{background:#090c12}
.phero .bgp{position:absolute;inset:0;background-size:cover;background-position:center;opacity:.8}
.phero .bgp:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(6,8,13,.96) 0%,rgba(6,8,13,.82) 40%,rgba(6,8,13,.15) 100%)}
.phero.ph .in{min-height:250px;align-items:center}
.phero .in{position:relative;display:flex;gap:22px;align-items:flex-start;padding:30px 30px 26px;flex-wrap:wrap}
.phero .tx{flex:1;min-width:260px}
.phero h1{font-size:30px;margin:0;color:#fff;letter-spacing:-.02em;line-height:1.2}
.phero h1 small{display:block;font-size:14px;color:#94a3b8;font-weight:500;letter-spacing:0;margin-top:4px}
.phero .tg{font-size:16px;color:#e2e8f0;margin:12px 0 14px;line-height:1.6}
.phero .chips2{display:flex;flex-wrap:wrap;gap:6px}
.phero .chips2 span{font-size:12px;color:#cbd5e1;background:rgba(15,20,29,.8);border:1px solid #1f2937;border-radius:999px;padding:4px 11px}
.phero .px{text-align:right;min-width:170px}
.phero .px b{display:block;font:700 32px 'Space Mono',monospace;color:#fff;letter-spacing:-.03em}
.phero .px em{font-style:normal;font-size:14px;font-family:'Space Mono',monospace}
.phero .px small{display:block;font-size:11.5px;color:#64748b;margin-top:6px}
.phero .cr{position:absolute;right:12px;bottom:8px;font-size:10.5px;color:rgba(203,213,225,.55)}
.phero .cr a{color:inherit}
.toc{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 6px}
.toc a{font-size:12.5px;color:#94a3b8;border:1px solid #1c2433;border-radius:999px;padding:5px 12px;background:#0b0f16}
.toc a:hover{color:#00dc82;border-color:#00dc82}
.pz p{font-size:15.5px;color:#cbd5e1;line-height:1.95;margin:0 0 14px}
.pz a.tk,.ut a.tk,.fitb a.tk{color:#00dc82;font-family:'Space Mono',monospace;font-weight:700;border-bottom:1px dashed rgba(0,220,130,.45)}
.feat{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:6px 0 16px}
.feat div{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:13px 15px;font-size:14px;color:#e2e8f0;line-height:1.7}
.feat div:before{content:"";display:inline-block;width:7px;height:7px;border-radius:2px;background:#00dc82;margin-right:9px;vertical-align:2px}
.feat.neg div:before{background:#f0a050}
.fitb{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:4px 0 10px}
.fitb div{border-radius:14px;padding:15px 17px;font-size:14.5px;line-height:1.85;color:#cbd5e1;background:#0b0f16;border:1px solid #161d2a}
.fitb b{display:block;font-size:13px;margin-bottom:4px}
.fitb .y{border-left:3px solid #00dc82}.fitb .y b{color:#00dc82}
.fitb .n{border-left:3px solid #f0a050}.fitb .n b{color:#f0a050}
.taxb{background:#0b0f16;border:1px solid #161d2a;border-radius:16px;padding:20px 22px 8px;margin-bottom:12px}
.taxb h3{font-size:14px;color:#00dc82;margin:0 0 10px;font-weight:600}
.taxb.cn h3{color:#60a5fa}
.taxb p{font-size:14.5px;color:#cbd5e1;line-height:1.9;margin:0 0 12px}
.pcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin:8px 0 20px}
.pcard{display:flex;flex-direction:column;gap:10px;background:linear-gradient(180deg,#0d1219,#0a0d13);border:1px solid #161d2a;border-radius:18px;padding:16px;transition:border-color .2s,transform .2s;color:inherit;text-decoration:none;position:relative;overflow:hidden}
.pcard:hover{border-color:#2a3a4c;transform:translateY(-2px)}
.pcard .top{display:flex;gap:12px;align-items:center}
.pcard .top b{font:700 17px 'Space Mono',monospace;color:#fff;display:block}
.pcard .top small{font-size:12px;color:#94a3b8;display:block;line-height:1.4}
.pcard p{font-size:13px;color:#cbd5e1;line-height:1.65;margin:0;min-height:42px}
.pcard .sp{height:44px}.pcard .sp svg{width:100%;height:44px;display:block}
.sp-u{fill:none;stroke:#00dc82;stroke-width:1.8}.sp-d{fill:none;stroke:#f04a5a;stroke-width:1.8}
html[lang=zh] .sp-u{stroke:#f04a5a}html[lang=zh] .sp-d{stroke:#16c784}
.pcard .mt{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;border-top:1px solid #161d2a;padding-top:10px}
.pcard .mt span{font-size:11px;color:#64748b;display:block}
.pcard .mt i{font:normal 600 13px 'Space Mono',monospace;color:#e2e8f0}
.pcard.ph .bgp{position:absolute;inset:0 0 auto 0;height:86px;background-size:cover;background-position:center;opacity:.35}
.pcard.ph .bgp:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,13,19,.2),#0b1018)}
.pcard.ph>*:not(.bgp){position:relative}
.ssn{background:#0b0f16;border:1px solid #2a2340;border-left:3px solid #a78bfa;border-radius:14px;padding:14px 18px;margin:18px 0 4px;font-size:14.5px;line-height:1.85;color:#cbd5e1}
.ssn b{color:#a78bfa;font-size:13px;display:block;margin-bottom:2px}.ssn a{color:#a78bfa;border-bottom:1px dashed rgba(167,139,250,.5)}
.pcard .sb{font-size:11px;color:#a78bfa;letter-spacing:.02em}
.pcard.soon{border-style:dashed;justify-content:center;text-align:center;color:#64748b;min-height:180px}
.grp{margin:30px 0 4px}
.grp h2{font-size:19px;color:#f1f5f9;margin:0 2px 4px}
.grp p{font-size:13px;color:#64748b;margin:0 2px 12px}
.srch{display:flex;align-items:center;gap:8px;margin:8px 0 10px}
.srch input{flex:1;max-width:320px;background:#06080d;border:1px solid #1c2433;border-radius:10px;color:#f1f5f9;padding:9px 12px;font:inherit;font-size:13.5px;outline:0}
.srch input:focus{border-color:#00dc82}
.mgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:#161d2a;border:1px solid #161d2a;border-radius:14px;overflow:hidden;margin-bottom:16px}
.mgrid div{background:#0b0f16;padding:12px 14px}
.mgrid small{display:block;font-size:11.5px;color:#64748b;margin-bottom:4px}
.mgrid b{font:600 14.5px 'Space Mono',monospace;color:#e2e8f0}
@media(max-width:760px){.feat,.fitb{grid-template-columns:1fr}.phero .in{padding:22px 18px}.phero h1{font-size:24px}.phero .px{text-align:left}.mgrid{grid-template-columns:repeat(2,1fr)}}
"""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.PD,P=ZT.pct;
function fd(s){return Z?s.slice(0,4)+'年'+(+s.slice(5,7))+'月'+(+s.slice(8,10))+'日':s}
function yr(ds){return function(i){return ds[i].slice(0,4)}}
function mo(ds){return function(i){return ds[i].slice(2,7)}}
function ax(ds){return ds.length<330?mo(ds):yr(ds)}
function tabs(id,fn){var el=$(id);if(!el)return;el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});fn(b.dataset.v)});}
function cutIdx(ds,r){if(r==='all')return 0;var last=ds[ds.length-1],lim=(+last.slice(0,4)-(+r))+last.slice(4),i=0;while(i<ds.length&&ds[i]<lim)i++;return i}
var R=[],draw=function(){R.forEach(function(f){f()})};
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
/* growth of $10,000 vs benchmark */
if($('gc')){var G=D.gc,gr=(document.querySelector('#gc_r button.on')||{dataset:{v:'all'}}).dataset.v;
 function gc(){var i0=cutIdx(G.d,gr),ds=G.d.slice(i0),
  nz=function(a){var b=null;for(var k=i0;k<a.length;k++){if(a[k]!==null){b=a[k];break}}return a.slice(i0).map(function(v){return v===null||b===null?NaN:v/b*10000})},
  A=nz(G.a),B=G.b?nz(G.b):null,ser=[{ys:A,cls:'s1'}];if(B)ser.push({ys:B,cls:'s2'});
  ZT.line($('gc'),{n:ds.length,log:gr==='all'||gr==='10',zero:false,xfmt:ax(ds),yfmt:function(v){return ZT.short(v,'$')},series:ser,refs:[{y:10000,t:''}],
   tip:function(i){return fd(ds[i])+'<br><i class="c1"></i>'+G.na+' <b>$'+ZT.grp(A[i])+'</b>'+(B&&isFinite(B[i])?'<br><i class="c2"></i>'+G.nb+' <b>$'+ZT.grp(B[i])+'</b>':'')}})}
 tabs('gc_r',function(v){gr=v;gc()});R.push(gc)}
/* price chart */
if($('pc')){var Q=D.pc,qr=(document.querySelector('#pc_r button.on')||{dataset:{v:'5'}}).dataset.v;
 function pc(){var i0=cutIdx(Q.d,qr),ds=Q.d.slice(i0),ys=Q.p.slice(i0);
  ZT.line($('pc'),{n:ds.length,log:qr==='all',zero:false,xfmt:ax(ds),yfmt:function(v){return '$'+ZT.grp(v,v<10?2:0)},series:[{ys:ys,cls:'s1'}],
   tip:function(i){return fd(ds[i])+'<br><b>$'+ZT.grp(ys[i],2)+'</b>'}})}
 tabs('pc_r',function(v){qr=v;pc()});R.push(pc)}
/* price-only vs total return */
if($('pt')){var U=D.pt;R.push(function(){ZT.line($('pt'),{n:U.d.length,h:230,zero:false,xfmt:mo(U.d),yfmt:function(v){return v.toFixed(0)},
 series:[{ys:U.t,cls:'s1'},{ys:U.p,cls:'s3'}],refs:[{y:100,t:''}],
 tip:function(i){return fd(U.d[i])+'<br><i class="c1"></i>'+(Z?'总回报 ':'Total return ')+'<b>'+P(U.t[i]-100,1,1)+'</b><br><i class="c3"></i>'+(Z?'只看价格 ':'Price only ')+'<b>'+P(U.p[i]-100,1,1)+'</b>'}})})}
if($('dd')){var S=D.dd;R.push(function(){ZT.line($('dd'),{n:S.d.length,h:190,xfmt:ax(S.d),yfmt:function(v){return P(v,0)},
 series:[{ys:S.v,cls:'a3',area:true,nodot:true},{ys:S.v,cls:'s4'}],tip:function(i){return fd(S.d[i])+'<br>'+(Z?'距前高 ':'From peak ')+'<b>'+P(S.v[i],1)+'</b>'}})})}
if($('yr')){var Y=D.yr;R.push(function(){ZT.bars($('yr'),{n:Y.y.length,h:210,ys:Y.v,xfmt:function(i){return ''+Y.y[i]},
 yfmt:function(x){return P(x,0)},cls:function(i){return Y.v[i]>=0?'up':'dn'},
 tip:function(i){return Y.y[i]+(Y.part[i]?(Z?'（不完整年度）':' (partial)'):'')+'<br>'+Y.n+' <b>'+P(Y.v[i],1,1)+'</b>'+(Y.b&&Y.b[i]!==null?'<br>'+Y.nb+' <b>'+P(Y.b[i],1,1)+'</b>':'')}})})}
if($('dv')){var V=D.dv;R.push(function(){ZT.bars($('dv'),{n:V.x.length,h:190,ys:V.v,xfmt:function(i){return V.x[i]},
 yfmt:function(x){return '$'+x.toFixed(x<1?2:1)},cls:function(){return 'b1'},tip:function(i){return V.x[i]+'<br><b>$'+V.v[i].toFixed(4)+'</b>'+(Z?' / 股':' / share')}})})}
if($('fin')){var F=D.fin;R.push(function(){ZT.bars($('fin'),{n:F.y.length,h:200,ys:F.r,xfmt:function(i){return ''+F.y[i]},
 yfmt:function(x){return ZT.short(x,'$')},cls:function(){return 'b1'},
 tip:function(i){return F.y[i]+'<br>'+(Z?'营收 ':'Revenue ')+'<b>'+ZT.short(F.r[i],'$')+'</b>'+(F.n[i]!==null?'<br>'+(Z?'净利润 ':'Net income ')+'<b>'+ZT.short(F.n[i],'$')+'</b>':'')}})})}
var q=$('fq');if(q){q.addEventListener('input',function(){var v=q.value.trim().toLowerCase();
 Array.prototype.forEach.call(document.querySelectorAll('#ft tbody tr'),function(r){r.style.display=!v||r.textContent.toLowerCase().indexOf(v)>=0?'':'none'})})}
draw();
})();
"""

SECTOR_ZH = {"technology": "科技", "financial_services": "金融", "healthcare": "医疗", "consumer_cyclical": "可选消费",
             "communication_services": "通信服务", "industrials": "工业", "consumer_defensive": "必需消费", "energy": "能源",
             "utilities": "公用事业", "realestate": "房地产", "basic_materials": "原材料"}
SECTOR_EN = {"technology": "Technology", "financial_services": "Financials", "healthcare": "Health care", "consumer_cyclical": "Consumer discretionary",
             "communication_services": "Communication", "industrials": "Industrials", "consumer_defensive": "Consumer staples", "energy": "Energy",
             "utilities": "Utilities", "realestate": "Real estate", "basic_materials": "Materials"}
BENCH_NAME = {"SPY": ("标普 500（SPY）", "S&P 500 (SPY)"), "QQQ": ("纳斯达克 100（QQQ）", "Nasdaq-100 (QQQ)")}


def wrap(lang, path, title, desc, body, data, current, ld, crumbs):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    h = gh.shell(lang, title, desc[:155], path, current).replace("</head>", f"<style>{ui.CSS}{CSS}{tah.CSS}</style></head>") + '<div class="hx zt">'
    bc = f'<a href="{p}/">{T(zh, "首页", "Home")}</a>' + "".join(
        f' <span>/</span> <a href="{p}{u}">{n}</a>' if u else f' <span>/</span> <span style="color:var(--t)">{n}</span>' for n, u in crumbs)
    h += f'<div class="bc" style="margin:26px 0 0">{bc}</div>' + body
    h += '<p class="tdisc">' + T(zh, "价格、分红和财务数据来自 Yahoo Finance，每个交易日收盘后自动更新；回测按分红再投资计算，不含交易费用和税。基金介绍和税务说明是一般性信息，具体以基金公司公告、券商处理和你自己的税务顾问意见为准。本页仅供研究参考，不构成投资建议。",
                                 "Prices, distributions and financials from Yahoo Finance, refreshed after each close. Backtests reinvest distributions and ignore costs and taxes. Fund and tax notes are general information; check the fund's documents, your broker and a tax adviser. For research only, not investment advice.") + "</p></div>"
    h = gh.close(h, lang, ld)
    js = "<script>window.PD=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + f";</script><script>{ui.JS}</script><script>{JS}{tah.JS}</script>"
    g.page(path.lstrip("/") + ("index.html" if path.endswith("/") else ""), h.replace("</body>", js + "</body>"))
    return path


def bt_table(zh, s, b, nb, end, name):
    rows = []
    for k, st in windows(s, end):
        a = backtest(s, st)
        if not a:
            continue
        bb = backtest(b, max(st, b.dropna().index[0])) if b is not None else None
        lab = {"all": T(zh, f"成立以来（{st:%Y-%m}）", f"Since launch ({st:%Y-%m})"), "10y": T(zh, "近 10 年", "10 years"), "5y": T(zh, "近 5 年", "5 years"),
               "3y": T(zh, "近 3 年", "3 years"), "1y": T(zh, "近 1 年", "1 year")}[k]
        rows.append(f'<tr><td>{lab}</td><td>${a["lump"]:,.0f}</td><td>{pv(a["cagr"])}</td><td>{pv(a["dd"], sign=False)}</td>'
                    f'<td>${a["inv"]:,.0f}</td><td>${a["dca"]:,.0f}</td><td>{pv((a["dca"] / a["inv"] - 1) * 100)}</td>'
                    + (f'<td>{pv(bb["cagr"]) if bb else "—"}</td>' if b is not None else "") + "</tr>")
    hd = ('<div class="ut"><table><thead><tr><th>' + T(zh, "区间", "Period") + "</th><th>" + T(zh, "一次投入 $1 万 → 期末", "$10k lump sum →")
          + "</th><th>" + T(zh, "年化", "Per year") + "</th><th>" + T(zh, "期间最大回撤", "Worst fall") + "</th><th>" + T(zh, "每月定投 $500：投入", "$500/mo: paid in")
          + "</th><th>" + T(zh, "定投期末", "DCA value") + "</th><th>" + T(zh, "定投收益", "DCA gain") + "</th>"
          + (f"<th>{T(zh, '同期', 'Same period: ')}{nb}{T(zh, '年化', '')}</th>" if b is not None else "") + "</tr></thead><tbody>")
    return hd + "".join(rows) + "</tbody></table></div>"


def yr_data(st, sb, name, nb, zh, since=None):
    ys = sorted(st["cal"])
    if since:
        ys = [y for y in ys if y >= since]
    first = min(st["cal"])
    return dict(y=ys, v=[round(st["cal"][y], 2) for y in ys], part=[(y == first and st["cal_first_partial"]) or y == max(ys) for y in ys],
                n=name, nb=nb, b=[round(sb["cal"][y], 2) if sb and y in sb["cal"] else None for y in ys] if sb else None)


def series_payload(d, t, bench):
    s = d["px"][t].dropna()
    ws = weekly(s)
    out = {}
    if bench:
        wb = weekly(d["px"][bench].dropna()).reindex(ws.index, method="ffill")
        out["b"] = [r4(v) for v in wb]
    out["d"] = [x.strftime("%Y-%m-%d") for x in ws.index]
    out["a"] = [r4(v) for v in ws]
    dd = ws / ws.cummax() - 1
    return out, dict(d=out["d"], v=[round(v * 100, 2) for v in dd])


def dist_payload(div, zh):
    if div is None or not len(div):
        return None
    if len(div[div.index > div.index[-1] - pd.DateOffset(years=1)]) >= 10:  # monthly payer: last 24 payouts
        x = div.iloc[-24:]
        return dict(x=[i.strftime("%y-%m") for i in x.index], v=[round(float(v), 4) for v in x])
    by = div.groupby(div.index.year).sum()
    by = by[by.index < pd.Timestamp.today().year].iloc[-12:]
    return dict(x=[str(i) for i in by.index], v=[round(float(v), 4) for v in by])


# ------------------------------------------------------------------ ETF page
def etf_page(lang, t, d, ST):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    E = C.ETF[t]
    X = E[lang]
    st = ST[t]
    info = d["info"][t]
    path = f"{p}/etf/{t}.html"
    bench = E["bench"]
    nb = BENCH_NAME.get(bench, (bench, bench))[0 if zh else 1] if bench else None
    if bench == "QQQ" and t != "QQQ":
        nb = T(zh, "QQQ（纳斯达克 100）", "QQQ (Nasdaq-100)")
    if t == "VOO":
        nb = T(zh, "QQQ（纳斯达克 100）", "QQQ (Nasdaq-100)")
    fee = info.get("netExpenseRatio")
    inc = pd.to_datetime(info.get("fundInceptionDate"), unit="s") if info.get("fundInceptionDate") else st["start"]
    aum = info.get("totalAssets")
    freq = st.get("freq") or 0
    fq = T(zh, "每月派息", "Monthly") if freq >= 10 else T(zh, "每季度派息", "Quarterly") if freq >= 3 else T(zh, "每年派息", "Annual") if freq else T(zh, "基本不派息", "Rarely pays")
    gname = C.GROUPS[E["grp"]][0 if zh else 1]

    chips = [gname, T(zh, f"发行商 {E['issuer']}", f"Issuer {E['issuer']}"), T(zh, f"成立于 {inc:%Y-%m-%d}", f"Launched {inc:%Y-%m-%d}"),
             T(zh, f"费率 {fee:.2f}%", f"Fee {fee:.2f}%") if fee is not None else None, fq]
    hero = (f'<div class="phero"><div class="in">{logo(t, 76, t in DARK_LOGO)}<div class="tx"><h1>{t} · {esc(X["name"])}<small>{esc(info.get("longName") or "")}</small></h1>'
            f'<p class="tg">{esc(X["tag"])}</p><div class="chips2">' + "".join(f"<span>{esc(c)}</span>" for c in chips if c) + "</div></div>"
            f'<div class="px"><b>${st["price"]:,.2f}</b><em>{pv(st["chg"], 2)}</em><small>{T(zh, "收盘价 · ", "Close · ")}{st["end"]:%Y-%m-%d}</small></div></div></div>')
    toc = [("ov", T(zh, "特点", "Overview")), ("bt", T(zh, "历史回测", "Backtest")), ("hd", T(zh, "持仓", "Holdings")), ("tx", T(zh, "税务", "Tax")), ("cmp", T(zh, "同类对比", "Compare"))]
    if not d["hold"][t]["top"]:
        toc = [x for x in toc if x[0] != "hd"]
    if t in TA:
        toc.insert(1, ("ta", T(zh, "技术分析", "Technicals")))
    body = hero + '<nav class="toc">' + "".join(f'<a href="#{a}">{b}</a>' for a, b in toc) + "</nav>"
    yl = st.get("yld")
    body += kpis([(T(zh, "近 1 年总回报", "1-year total return"), pt(st["1y"]), T(zh, "含分红再投资", "dividends reinvested"), "g" if (st["1y"] or 0) > 0 else ""),
                  (T(zh, "5 年年化", "5-year annual") if st["5y"] is not None else T(zh, "成立以来年化", "Annual since launch"),
                   pt(st["5y"] if st["5y"] is not None else st["cagr"]), T(zh, f"成立以来年化 {pt(st['cagr'])}", f"since launch {pt(st['cagr'])}") if st["5y"] is not None else T(zh, f"成立 {st['yrs']:.1f} 年", f"{st['yrs']:.1f} years of history"), ""),
                  (T(zh, "近 12 个月分配率", "Trailing 12-month yield"), f"{yl:.2f}%" if yl else "—", T(zh, f"过去一年每股 ${st['ttm']:.2f}", f"${st['ttm']:.2f} a share over the year") if yl else "", ""),
                  (T(zh, "历史最大回撤", "Worst drawdown"), pt(st["mdd"]), T(zh, f"{st['mdd_d']:%Y-%m}，当前距高点 {pt(st['now_dd'])}", f"{st['mdd_d']:%Y-%m}; now {pt(st['now_dd'])} from peak"), ""),
                  (T(zh, "费率", "Expense ratio"), f"{fee:.2f}%" if fee is not None else "—", T(zh, f"每 $1 万每年约 ${fee * 100:.0f}", f"about ${fee * 100:.0f} a year per $10k") if fee is not None else "", ""),
                  (T(zh, "基金规模", "Fund assets"), money(aum, zh), T(zh, "来自 Yahoo Finance", "per Yahoo Finance"), ""),
                  (T(zh, "近 1 年波动率", "1-year volatility"), f"{st['vol']:.0f}%" if st["vol"] else "—", T(zh, "年化标准差", "annualised"), ""),
                  (T(zh, "52 周区间", "52-week range"), f"${st['lo52']:,.0f}–{st['hi52']:,.0f}", T(zh, "收盘价", "closing prices"), "")])
    body += h2(T(zh, "这只 ETF 是什么", "What it is"), id_="ov") + '<div class="pz">' + "".join(f"<p>{linkify(esc(x), p)}</p>" for x in X["intro"]) + "</div>"
    body += '<div class="feat">' + "".join(f"<div>{linkify(esc(x), p)}</div>" for x in X["feat"]) + "</div>"
    body += (f'<div class="fitb"><div class="y"><b>{T(zh, "适合", "Good fit")}</b>{linkify(esc(X["fit"]), p)}</div>'
             f'<div class="n"><b>{T(zh, "不太适合", "Less suited")}</b>{linkify(esc(X["unfit"]), p)}</div></div>')
    tah_data = None
    if t in TA:
        tah_html, tah_data = tah.section(sys.modules[__name__], lang, t, d, TA[t], t)
        body += tah_html

    # backtest
    s = d["px"][t].dropna()
    b = d["px"][bench].dropna() if bench else None
    gcd, ddd = series_payload(d, t, bench)
    rng = [("all", T(zh, "成立以来", "All")), ("10", T(zh, "10 年", "10Y")), ("5", T(zh, "5 年", "5Y")), ("3", T(zh, "3 年", "3Y")), ("1", T(zh, "1 年", "1Y"))]
    rng = [r for r in rng if r[0] == "all" or st["yrs"] > int(r[0]) + 0.3]
    body += h2(T(zh, "历史回测", "Backtest"), T(zh, f"按分红再投资计算。{'历史只有 ' + format(st['yrs'], '.1f') + ' 年，还没有经历完整的牛熊周期，结果只能作为参考。' if st['yrs'] < 5 else ''}",
                                                 f"Distributions reinvested. {'Only ' + format(st['yrs'], '.1f') + ' years of history, not a full cycle; treat as indicative.' if st['yrs'] < 5 else ''}"), "bt")
    data = dict(gc=dict(gcd, na=t, nb=nb))
    if tah_data:
        data["ta"] = tah_data
    if not bench:
        data["gc"].pop("b", None)
    body += chart(T(zh, "投入 $10,000 的增长", "Growth of $10,000"), "gc", "", seg("gc_r", rng, "all"),
                  lg([("c1", t)] + ([("c2", nb)] if bench else [])))
    body += bt_table(zh, s, b, nb, st["end"], t)
    if E["grp"] == "income" or t == "SGOV":
        pr = d["pr"][t].dropna()
        wt, wp = weekly(s), weekly(pr).reindex(weekly(s).index, method="ffill")
        data["pt"] = dict(d=[x.strftime("%Y-%m-%d") for x in wt.index], t=[round(v / wt.iloc[0] * 100, 2) for v in wt], p=[round(v / wp.iloc[0] * 100, 2) for v in wp])
        body += chart(T(zh, "总回报和价格回报（起点 = 100）", "Total return vs price only (start = 100)"), "pt",
                      T(zh, "两条线的差距就是累计派发的现金。高分配产品的价格可能长期不涨甚至下跌，只看价格会严重低估它的回报，只看分配率也会高估它。",
                        "The gap is the cash paid out. A high-payout fund's price can drift sideways or down, so price alone understates its return and the payout rate alone overstates it."),
                      legend=lg([("c1", T(zh, "总回报（分红再投资）", "Total return")), ("c3", T(zh, "只看价格", "Price only"))]))
    sb = ST.get(bench) if bench else None
    data["yr"] = yr_data(st, sb, t, nb, zh)
    body += chart(T(zh, "每年回报", "Calendar-year returns"), "yr", T(zh, "第一年和今年是不完整年度。", "First and current years are partial."))
    data["dd"] = ddd
    body += chart(T(zh, "距历史高点的回撤", "Drawdown from peak"), "dd")
    dv = dist_payload(d["div"].get(t), zh)
    if dv:
        data["dv"] = dv
        body += chart(T(zh, "每股分配" + ("（最近 24 次）" if (st.get("freq") or 0) >= 10 else "（按年）"), "Distributions per share" + (" (last 24)" if (st.get("freq") or 0) >= 10 else " (by year)")), "dv")

    # holdings
    H = d["hold"][t]
    if H["top"]:
        body += h2(T(zh, "前十大持仓与行业", "Top holdings and sectors"), T(zh, "来自基金最近一次披露，经 Yahoo Finance。", "From the fund's latest disclosure via Yahoo Finance."), "hd")
        top_sum = sum(x[2] for x in H["top"])
        def tkc(s_):
            k = s_.replace("-", ".")
            return f'<a class="tk" href="{p}/stock/{k}.html">{k}</a>' if k in C.STOCK else f'<span style="font-family:Space Mono,monospace;font-weight:700;color:#e2e8f0">{esc(s_)}</span>'
        rows = "".join(f'<tr><td>{tkc(s_)} <span class="mut">{esc(n_)}</span></td><td>{w_:.2f}%</td></tr>' for s_, n_, w_ in H["top"])
        secs = "".join(f'<div class="cbar"><span>{(SECTOR_ZH if zh else SECTOR_EN).get(k, k)}</span><div><div class="bar" style="width:{v / max(x[1] for x in H["sec"]) * 100:.1f}%;background:#00dc82"></div></div><b>{v:.1f}%</b></div>' for k, v in H["sec"][:8])
        body += (f'<div class="fitb" style="grid-template-columns:1.2fr 1fr"><div style="padding:0;overflow:hidden"><div class="ut" style="margin:0;border:0"><table><thead><tr><th>'
                 + T(zh, f"持仓（前十合计 {top_sum:.1f}%）", f"Holding (top 10 = {top_sum:.1f}%)") + "</th><th>" + T(zh, "权重", "Weight") + f"</th></tr></thead><tbody>{rows}</tbody></table></div></div>"
                 f'<div><b style="color:#94a3b8">{T(zh, "行业分布", "Sectors")}</b>{secs}</div></div>')

    # tax
    body += h2(T(zh, "税务：美国投资者怎么交税", "Tax: how US investors are taxed"), T(zh, "一般性说明，以基金公司年底发布的税务文件和你的实际情况为准。", "General information; the fund's year-end tax documents and your own situation govern."), "tx")
    body += '<div class="taxb"><h3>' + T(zh, "美国税务视角", "US tax view") + "</h3>" + "".join(f"<p>{linkify(esc(x), p)}</p>" for x in X["tax"]) + "</div>"
    body += '<div class="taxb cn"><h3>' + T(zh, "如果你是中国投资者", "If you invest from China") + f'</h3><p>{linkify(esc(X["cn"]), p)}</p></div>'

    # compare
    peers = [t] + [x for x in E["peers"] if x != t]
    body += h2(T(zh, "同类对比", "Compare"), T(zh, "点击代码可以跳到对应 ETF 的介绍页。", "Click a ticker to open its page."), "cmp")
    rows = ""
    for x in peers:
        sx = ST[x]
        ix = d["info"][x]
        fx = ix.get("netExpenseRatio")
        rows += (f'<tr{" class=\"me\"" if x == t else ""}><td><a class="tk" href="{p}/etf/{x}.html">{x}</a> <span class="mut">{esc(C.ETF[x][lang]["name"])}</span></td>'
                 f'<td>{f"{fx:.2f}%" if fx is not None else "—"}</td><td>{f"{sx["yld"]:.2f}%" if sx.get("yld") else "—"}</td><td>{pv(sx["1y"])}</td><td>{pv(sx["3y"])}</td><td>{pv(sx["5y"])}</td><td>{pv(sx["mdd"], sign=False)}</td><td>{sx["start"]:%Y}</td></tr>')
    body += ('<div class="ut"><table><thead><tr><th>ETF</th><th>' + T(zh, "费率", "Fee") + "</th><th>" + T(zh, "分配率", "Yield") + "</th><th>" + T(zh, "近1年", "1Y")
             + "</th><th>" + T(zh, "3年年化", "3Y /yr") + "</th><th>" + T(zh, "5年年化", "5Y /yr") + "</th><th>" + T(zh, "最大回撤", "Max fall") + "</th><th>" + T(zh, "成立", "Since")
             + f"</th></tr></thead><tbody>{rows}</tbody></table></div>")
    body += '<div class="pcards">' + "".join(etf_card(x, lang, d, ST) for x in peers[1:]) + "</div>"

    title = T(zh, f"{t} {X['name']}：特点、历史回测与税务", f"{t} {X['name']}: features, backtest and tax")
    desc = T(zh, f"{t}（{X['name']}）{X['tag']}。费率、分配率、成立以来回测、定投收益、最大回撤、持仓，以及美国税务和中国投资者的处理方式。",
             f"{t} ({X['name']}): {X['tag']}. Fees, yield, backtest since launch, dollar-cost averaging, drawdowns, holdings and US tax treatment.")
    ld = {"@context": "https://schema.org", "@type": "FinancialProduct", "name": f"{t} {X['name']}", "description": desc, "url": DOMAIN + path,
          "provider": {"@type": "Organization", "name": E["issuer"]}}
    return wrap(lang, path, title + " | ZX Capital", desc, body, data, "/etf/", ld, [(T(zh, "精选 ETF", "ETF picks"), "/etf/"), (t, None)])


def etf_card(x, lang, d, ST):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    X = C.ETF[x][lang]
    sx = ST[x]
    fx = d["info"][x].get("netExpenseRatio")
    return (f'<a class="pcard" href="{p}/etf/{x}.html"><div class="top">{logo(x, 46, x in DARK_LOGO)}<div><b>{x}</b><small>{esc(X["name"])}</small></div></div>'
            f'<p>{esc(X["tag"])}</p><div class="sp">{spark(d["px"][x])}</div><div class="mt">'
            f'<div><span>{T(zh, "近1年", "1Y")}</span><i>{pv(sx["1y"])}</i></div>'
            f'<div><span>{T(zh, "分配率", "Yield")}</span><i>{f"{sx["yld"]:.2f}%" if sx.get("yld") else "—"}</i></div>'
            f'<div><span>{T(zh, "费率", "Fee")}</span><i>{f"{fx:.2f}%" if fx is not None else "—"}</i></div></div></a>')


# ------------------------------------------------------------------ stock page
def stock_page(lang, t, d, ST, cred):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    S = C.STOCK[t]
    X = S[lang]
    st = ST[t]
    info = d["info"][t]
    path = f"{p}/stock/{t}.html"
    f = t.replace(".", "-")
    cr = cred.get(t)
    credit = (f'<span class="cr">{T(zh, "图片：", "Photo: ")}<a href="{cr["page"]}" rel="nofollow noopener" target="_blank">{esc(cr["artist"])}</a> · {esc(cr["license"])} · Wikimedia Commons</span>' if cr else "")
    chips = [X["hq"], info.get("sector"), info.get("industry"),
             T(zh, f"员工约 {info['fullTimeEmployees']:,} 人", f"{info['fullTimeEmployees']:,} employees") if info.get("fullTimeEmployees") else None]
    hero = (f'<div class="phero ph"><div class="bgp" style="background-image:url(/assets/picks/photo/{f}.jpg)"></div><div class="in">{logo(t, 76)}'
            f'<div class="tx"><h1>{esc(X["name"])} · {t}<small>{esc(X["full"])}</small></h1><p class="tg">{esc(X["tag"])}</p><div class="chips2">'
            + "".join(f"<span>{esc(c)}</span>" for c in chips if c) + "</div></div>"
            f'<div class="px"><b>${st["price"]:,.2f}</b><em>{pv(st["chg"], 2)}</em><small>{T(zh, "收盘价 · ", "Close · ")}{st["end"]:%Y-%m-%d}</small></div></div>{credit}</div>')
    toc = [("ov", T(zh, "公司", "Company")), ("pp", T(zh, "看点与风险", "Bull & bear")), ("ta", T(zh, "技术分析", "Technicals")), ("bt", T(zh, "走势与回测", "Price & backtest")), ("fn", T(zh, "财务", "Financials")), ("rel", T(zh, "相关", "Related"))]
    body = hero + '<nav class="toc">' + "".join(f'<a href="#{a}">{b}</a>' for a, b in toc) + "</nav>"
    if S.get("since"):
        body += (f'<div class="ssn"><b>{T(zh, f"季节限定 · {S['since']} 入选", f"Seasonal pick · added {S['since']}")}</b>{esc(X["season"])}'
                 + (f' <a href="{p}{S["link"]}">{T(zh, "看行业数据 →", "Industry data →")}</a>' if S.get("link") else "") + "</div>")
    yl = st.get("yld") or 0
    pe, fpe = info.get("trailingPE"), info.get("forwardPE")
    body += kpis([(T(zh, "市值", "Market cap"), money(info.get("marketCap"), zh), T(zh, f"52 周 ${st['lo52']:,.0f}–{st['hi52']:,.0f}", f"52w ${st['lo52']:,.0f}–{st['hi52']:,.0f}"), ""),
                  (T(zh, "市盈率（TTM）", "P/E (TTM)"), f"{pe:.1f}" if pe else "—", T(zh, f"预期市盈率 {fpe:.1f}", f"forward {fpe:.1f}") if fpe else "", ""),
                  (T(zh, "股息率", "Dividend yield"), f"{yl:.2f}%" if yl else T(zh, "不派息", "None"), T(zh, f"过去一年每股 ${st['ttm']:.2f}", f"${st['ttm']:.2f} a share") if yl else "", ""),
                  (T(zh, "近 1 年", "1 year"), pt(st["1y"]), T(zh, f"今年以来 {pt(st['ytd'])}", f"YTD {pt(st['ytd'])}"), "g" if (st["1y"] or 0) > 0 else ""),
                  (T(zh, "10 年年化", "10-year annual"), pt(st["10y"]), T(zh, "含分红再投资", "dividends reinvested"), ""),
                  (T(zh, "历史最大回撤", "Worst drawdown"), pt(st["mdd"]), T(zh, f"{st['mdd_d']:%Y-%m}，当前距高点 {pt(st['now_dd'])}", f"{st['mdd_d']:%Y-%m}; now {pt(st['now_dd'])} from peak"), ""),
                  (T(zh, "营收增长", "Revenue growth"), pt((info.get("revenueGrowth") or 0) * 100) if info.get("revenueGrowth") is not None else "—", T(zh, "最近一季同比", "latest quarter, year on year"), ""),
                  (T(zh, "近 1 年波动率", "1-year volatility"), f"{st['vol']:.0f}%" if st["vol"] else "—", T(zh, f"Beta {info['beta']:.2f}", f"beta {info['beta']:.2f}") if info.get("beta") else "", "")])
    body += h2(T(zh, "公司做什么", "What the company does"), id_="ov") + '<div class="pz">' + "".join(f"<p>{linkify(esc(x), p)}</p>" for x in X["intro"]) + "</div>"
    body += h2(T(zh, "看点与风险", "Bull and bear points"), id_="pp")
    body += ('<div class="fitb"><div class="y"><b>' + T(zh, "看点", "Why watch it") + "</b>" + "<br>".join("· " + esc(x) for x in X["pros"])
             + '</div><div class="n"><b>' + T(zh, "风险", "Risks") + "</b>" + "<br>".join("· " + esc(x) for x in X["cons"]) + "</div></div>")
    tah_html, tah_data = tah.section(sys.modules[__name__], lang, t, d, TA[t], X["name"])
    body += tah_html

    s = d["px"][t].dropna()
    b = d["px"]["SPY"].dropna()
    gcd, ddd = series_payload(d, t, "SPY")
    nb = BENCH_NAME["SPY"][0 if zh else 1]
    rng = [("all", T(zh, "全部", "All")), ("10", T(zh, "10 年", "10Y")), ("5", T(zh, "5 年", "5Y")), ("3", T(zh, "3 年", "3Y")), ("1", T(zh, "1 年", "1Y"))]
    pr = weekly(d["pr"][t].dropna())
    data = dict(pc=dict(d=[x.strftime("%Y-%m-%d") for x in pr.index], p=[r4(v) for v in pr]), gc=dict(gcd, na=t, nb=nb), ta=tah_data)
    body += h2(T(zh, "股价走势与回测", "Price and backtest"), T(zh, "回测按分红再投资计算，与标普 500 同期对比。", "Backtests reinvest dividends and compare with the S&P 500."), "bt")
    body += chart(T(zh, "股价（周收盘，已按拆股调整）", "Share price (weekly close, split-adjusted)"), "pc", "", seg("pc_r", rng, "10"))
    body += chart(T(zh, "投入 $10,000 的增长", "Growth of $10,000"), "gc", "", seg("gc_r", rng, "10"), lg([("c1", t), ("c2", nb)]))
    body += bt_table(zh, s, b, nb, st["end"], t)
    data["yr"] = yr_data(st, ST["SPY"], t, nb, zh, since=st["end"].year - 19)
    body += chart(T(zh, "每年回报（近 20 年）", "Calendar-year returns (last 20 years)"), "yr")
    data["dd"] = ddd
    body += chart(T(zh, "距历史高点的回撤", "Drawdown from peak"), "dd")

    F = d["fin"].get(t)
    body += h2(T(zh, "财务", "Financials"), T(zh, "年度数据，来自公司年报经 Yahoo Finance。", "Annual figures from company filings via Yahoo Finance."), "fn")
    if F and any(F["rev"]):
        data["fin"] = dict(y=F["years"], r=F["rev"], n=F["ni"])
        body += chart(T(zh, "年度营收", "Annual revenue"), "fin")
        rows = "".join(f'<tr><td>{y}</td><td>{money(r_, zh)}</td><td>{money(n_, zh)}</td><td>{pt(n_ / r_ * 100, 1, False) if r_ and n_ is not None else "—"}</td><td>{money(c_, zh) if t != "JPM" else "—"}</td></tr>'
                       for y, r_, n_, c_ in zip(F["years"], F["rev"], F["ni"], F["fcf"]))
        body += ('<div class="ut"><table><thead><tr><th>' + T(zh, "财年", "Fiscal year") + "</th><th>" + T(zh, "营收", "Revenue") + "</th><th>" + T(zh, "净利润", "Net income")
                 + "</th><th>" + T(zh, "净利率", "Net margin") + "</th><th>" + T(zh, "自由现金流", "Free cash flow") + f"</th></tr></thead><tbody>{rows}</tbody></table></div>")
    m = [(T(zh, "毛利以外：营业利润率", "Operating margin"), pt((info.get("operatingMargins") or 0) * 100, 1, False) if info.get("operatingMargins") is not None else "—"),
         (T(zh, "净利率（TTM）", "Net margin (TTM)"), pt((info.get("profitMargins") or 0) * 100, 1, False) if info.get("profitMargins") is not None else "—"),
         (T(zh, "净资产收益率", "Return on equity"), pt((info.get("returnOnEquity") or 0) * 100, 1, False) if info.get("returnOnEquity") is not None else "—"),
         (T(zh, "营收（TTM）", "Revenue (TTM)"), money(info.get("totalRevenue"), zh)),
         (T(zh, "市净率", "Price/book"), f"{info['priceToBook']:.1f}" if info.get("priceToBook") and info["priceToBook"] > 0 else "—"),
         (T(zh, "派息率", "Payout ratio"), pt((info.get("payoutRatio") or 0) * 100, 0, False) if info.get("payoutRatio") else "—"),
         (T(zh, "Beta", "Beta"), f"{info['beta']:.2f}" if info.get("beta") else "—"),
         (T(zh, "上市以来年化", "Annual since listing"), pt(st["cagr"]) + T(zh, f"（{st['start']:%Y} 起）", f" (from {st['start']:%Y})"))]
    m[0] = (T(zh, "营业利润率", "Operating margin"), m[0][1])
    body += '<div class="mgrid">' + "".join(f"<div><small>{a}</small><b>{b_}</b></div>" for a, b_ in m) + "</div>"
    dv = dist_payload(d["div"].get(t), zh)
    if dv and yl:
        data["dv"] = dv
        body += chart(T(zh, "每股股息（按年）", "Dividends per share (by year)"), "dv")
    body += ('<div class="taxb cn"><h3>' + T(zh, "税务小贴士", "Tax note") + "</h3><p>" + (
        T(zh, "这家公司不派息，持有期间没有股息税，美国投资者只在卖出时按资本利得计税；对中国投资者来说也没有股息预扣税的损耗。",
          "No dividend, so no tax while you hold: US investors pay capital-gains tax only when they sell, and investors abroad lose nothing to withholding.") if not yl else
        T(zh, "美国投资者收到的股息一般是合格股息，满足持有期要求后按 0%、15% 或 20% 计税。中国投资者填写 W-8BEN 后，股息按中美税收协定预扣 10%（否则 30%），卖出差价美国不征税，境内原则上按 20% 申报境外所得。",
          "US holders generally receive qualified dividends, taxed at 0%, 15% or 20% after the holding period. Investors in China have 10% withheld under the treaty after a W-8BEN (else 30%); the US does not tax the gain, China taxes foreign income at 20% in principle.")) + "</p></div>")

    # related
    held = []
    for e in C.ETF_ORDER:
        for s_, n_, w_ in d["hold"][e]["top"]:
            if s_.replace("-", ".") == t or (t == "GOOGL" and s_ in ("GOOGL", "GOOG")):
                held.append((e, w_))
                break
    body += h2(T(zh, "相关", "Related"), T(zh, "持有它的精选 ETF，以及其他精选个股。", "ETF picks that hold it, and other stock picks."), "rel")
    if held:
        body += '<div class="pz"><p>' + T(zh, "在这些精选 ETF 的前十大持仓里：", "In the top ten of these ETF picks: ") + "，".join(
            f'<a class="tk" href="{p}/etf/{e}.html">{e}</a> {w:.1f}%' for e, w in held) + T(zh, "。", ".") + "</p></div>"
    else:
        body += '<div class="pz"><p>' + T(zh, f'它是标普 500 成分股，持有 <a class="tk" href="{p}/etf/VOO.html">VOO</a> 就间接持有了它。',
                                          f'It is in the S&P 500, so <a class="tk" href="{p}/etf/VOO.html">VOO</a> holds it.') + "</p></div>"
    peers = (C.SEASON_ORDER + C.STOCK_ORDER) if S.get("since") else C.STOCK_ORDER
    body += '<div class="pcards">' + "".join(stock_card(x, lang, d, ST) for x in peers if x != t) + "</div>"

    title = T(zh, f"{X['name']}（{t}）：公司介绍、看点风险与历史回测", f"{X['name']} ({t}): business, bull and bear case, backtest")
    desc = T(zh, f"{X['name']}（{t}）{X['tag']}。市值、市盈率、股息、近 10 年回测与定投收益、最大回撤、年度营收和利润。",
             f"{X['name']} ({t}): {X['tag']}. Market cap, P/E, dividend, 10-year backtest and DCA, drawdowns, revenue and profit.")
    ld = {"@context": "https://schema.org", "@type": "Corporation", "name": X["full"], "tickerSymbol": t, "url": DOMAIN + path,
          "description": desc, "logo": f"{DOMAIN}/assets/picks/logo/{f}.png"}
    return wrap(lang, path, title + " | ZX Capital", desc, body, data, "/stock/", ld, [(T(zh, "精选个股", "Stock picks"), "/stock/"), (t, None)])


def stock_card(x, lang, d, ST):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    X = C.STOCK[x][lang]
    sx = ST[x]
    pe = d["info"][x].get("trailingPE")
    f = x.replace(".", "-")
    return (f'<a class="pcard ph" href="{p}/stock/{x}.html"><div class="bgp" style="background-image:url(/assets/picks/photo/{f}.jpg)"></div>'
            f'<div class="top">{logo(x, 46)}<div><b>{x}</b><small>{esc(X["name"])}</small></div></div>{tah.chip(TA[x], zh, True) if x in TA else ""}'
            + (f'<span class="sb">{T(zh, f"季节限定 · {C.STOCK[x]['since'][:7]} 入选", f"Seasonal · added {C.STOCK[x]['since'][:7]}")}</span>' if C.STOCK[x].get("since") else "")
            + f'<p>{esc(X["tag"])}</p><div class="sp">{spark(d["pr"][x])}</div><div class="mt">'
            f'<div><span>{T(zh, "近1年", "1Y")}</span><i>{pv(sx["1y"])}</i></div>'
            f'<div><span>{T(zh, "市值", "Mkt cap")}</span><i>{money(d["info"][x].get("marketCap"), zh)}</i></div>'
            f'<div><span>{T(zh, "市盈率", "P/E")}</span><i>{f"{pe:.0f}" if pe else "—"}</i></div></div></a>')


# ------------------------------------------------------------------ index pages
def full_table(kind, lang):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    if kind == "etf":
        cols = [T(zh, "代码", "Ticker"), T(zh, "名称", "Name"), T(zh, "费率", "Fee"), T(zh, "收益率", "Yield"), T(zh, "今年", "YTD"), T(zh, "规模", "AUM")]
        rows = "".join(f'<tr><td><a class="tk" href="{p}/etf/{x["t"]}.html">{x["t"]}</a></td><td>{esc(x["n_zh"] if zh else x["n"])}</td><td>{x["exp"]}</td><td>{x["yld"]}</td><td>{x["ytd"]}</td><td>{x["aum"]}</td></tr>' for x in g.ETFS)
        n = len(g.ETFS)
    else:
        cols = [T(zh, "代码", "Ticker"), T(zh, "名称", "Name"), T(zh, "价格", "Price"), T(zh, "涨跌", "Change"), T(zh, "市值", "Mkt cap"), T(zh, "市盈率", "P/E"), T(zh, "行业", "Sector")]
        rows = "".join(f'<tr><td><a class="tk" href="{p}/stock/{x["t"]}.html">{x["t"]}</a></td><td>{esc(x["n_zh"] if zh else x["n"])}</td><td>{x["p"]}</td><td>{x["ch"]}</td><td>{x["mcap"]}</td><td>{x["pe"]}</td><td>{esc(x["sec"])}</td></tr>' for x in g.STOCKS)
        n = len(g.STOCKS)
    return (f'<details class="yt" style="margin-top:40px"><summary>{T(zh, f"全部 {n} 只{"ETF" if kind == "etf" else "股票"}的数据表", f"Data table: all {n} {"ETFs" if kind == "etf" else "stocks"}")}</summary>'
            f'<div class="srch"><input id="fq" type="search" placeholder="{T(zh, "搜索代码或名称", "Search ticker or name")}" aria-label="search"></div>'
            '<div class="ut" id="ft" style="max-height:520px"><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) + f"</tr></thead><tbody>{rows}</tbody></table></div></details>")


def etf_index(lang, d, ST):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/etf/"
    body = ('<header class="hub-h"><h1>' + T(zh, "精选 ETF", "ETF picks") + "</h1><p>" + T(zh,
            "我们挑了 11 只普通投资者最常用的美股 ETF：宽基指数、高股息和期权收入、半导体主题和现金管理。每一只都有单独的介绍页，包括特点、适合谁、成立以来的回测、定投收益和税务处理。",
            "Eleven US ETFs that ordinary investors use most: broad index funds, dividend and option-income funds, semiconductors and cash. Each has its own page with features, who it suits, a backtest since launch, dollar-cost averaging and tax treatment.")
            + f'</p><div class="meta"><b>{T(zh, "数据截至", "Data to")} {ST["VOO"]["end"]:%Y-%m-%d}</b> · Yahoo Finance · {T(zh, "回测按分红再投资计算", "returns include reinvested distributions")}</div></header>')
    for k in C.GROUPS:
        ts = [x for x in C.ETF_ORDER if C.ETF[x]["grp"] == k]
        gz, ge, cz, ce = C.GROUPS[k]
        body += f'<section class="grp"><h2>{T(zh, gz, ge)}</h2><p>{T(zh, cz, ce)}</p><div class="pcards">' + "".join(etf_card(x, lang, d, ST) for x in ts) + "</div></section>"
    rows = ""
    for x in C.ETF_ORDER:
        sx, fx = ST[x], d["info"][x].get("netExpenseRatio")
        rows += (f'<tr><td><a class="tk" href="{p}/etf/{x}.html">{x}</a> <span class="mut">{esc(C.ETF[x][lang]["name"])}</span></td><td>{f"{fx:.2f}%" if fx is not None else "—"}</td>'
                 f'<td>{f"{sx["yld"]:.2f}%" if sx.get("yld") else "—"}</td><td>{pv(sx["ytd"])}</td><td>{pv(sx["1y"])}</td><td>{pv(sx["3y"])}</td><td>{pv(sx["5y"])}</td><td>{pv(sx["10y"])}</td><td>{pv(sx["mdd"], sign=False)}</td><td>{sx["start"]:%Y}</td></tr>')
    body += (f'<section class="grp"><h2>{T(zh, "11 只放在一起比", "All eleven side by side")}</h2><p>{T(zh, "总回报含分红再投资，年化数字在成立时间不够时留空。", "Total returns with distributions reinvested; blank where the fund is too young.")}</p>'
             '<div class="ut"><table><thead><tr><th>ETF</th><th>' + T(zh, "费率", "Fee") + "</th><th>" + T(zh, "分配率", "Yield") + "</th><th>" + T(zh, "今年", "YTD") + "</th><th>"
             + T(zh, "近1年", "1Y") + "</th><th>" + T(zh, "3年年化", "3Y /yr") + "</th><th>" + T(zh, "5年年化", "5Y /yr") + "</th><th>" + T(zh, "10年年化", "10Y /yr") + "</th><th>"
             + T(zh, "最大回撤", "Max fall") + "</th><th>" + T(zh, "成立", "Since") + f"</th></tr></thead><tbody>{rows}</tbody></table></div></section>")
    body += ('<div class="pz"><p>' + T(zh, f'黄金和比特币 ETF 在各自的板块：<a class="tk" href="{p}/gold/etf.html">黄金 ETF</a>、<a class="tk" href="{p}/btc/etf.html">比特币 ETF</a>。',
                                       f'Gold and bitcoin ETFs live in their own sections: <a class="tk" href="{p}/gold/etf.html">gold ETFs</a>, <a class="tk" href="{p}/btc/etf.html">bitcoin ETFs</a>.') + "</p></div>")
    body += full_table("etf", lang)
    title = T(zh, "精选 ETF：VOO、QQQ、SCHD、SPYI、QQQI、JEPI、JEPQ 等 11 只的回测与税务", "ETF picks: VOO, QQQ, SCHD, SPYI, QQQI, JEPQ and more, with backtests and tax")
    desc = T(zh, "11 只常用美股 ETF 的特点、适合人群、成立以来回测、定投收益、分配率和美国税务处理，以及中国投资者需要注意的地方。",
             "Eleven widely used US ETFs: features, who they suit, backtests since launch, dollar-cost averaging, yields and US tax treatment.")
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": DOMAIN + path}
    return wrap(lang, path, title + " | ZX Capital", desc, body, {}, "/etf/", ld, [(T(zh, "精选 ETF", "ETF picks"), None)])


def stock_index(lang, d, ST):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/stock/"
    body = ('<header class="hub-h"><h1>' + T(zh, "精选个股", "Stock picks") + "</h1><p>" + T(zh,
            "我们长期关注的美股公司。每一家都有单独的介绍页：公司做什么、看点和风险、近 10 年的回测和定投收益、年度营收和利润。名单会持续补充，另有按周期挑选的“季节限定”。",
            "US companies we follow for the long run. Each has its own page: what the company does, bull and bear points, a 10-year backtest with dollar-cost averaging, and annual revenue and profit. The list will grow, alongside seasonal picks for the current cycle.")
            + f'</p><div class="meta"><b>{T(zh, "数据截至", "Data to")} {ST["AAPL"]["end"]:%Y-%m-%d}</b> · Yahoo Finance · {T(zh, "仅为个人观察，不构成投资建议", "personal watchlist, not investment advice")}</div></header>')
    body += (f'<section class="grp"><h2>{T(zh, "长期精选", "Long-term picks")}</h2><p>{T(zh, "按我们关注的顺序排列。", "In no particular order of conviction.")}</p><div class="pcards">'
             + "".join(stock_card(x, lang, d, ST) for x in C.STOCK_ORDER) + "</div></section>")
    body += (f'<section class="grp"><h2>{T(zh, "季节限定", "Seasonal picks")}</h2><p>{T(zh, "某些公司只在特定的周期或季节值得关注，我们会写明入选的理由和时间，过季后保留记录。", "Some stocks matter only in a particular cycle or season. Each will note why and when it was added, and stay on record after its season ends.")}</p>'
             '<div class="pcards">' + "".join(stock_card(x, lang, d, ST) for x in C.SEASON_ORDER) + "</div>"
             + "".join(f'<div class="ssn"><b>{esc(C.STOCK[x][lang]["name"])} · {x} · {T(zh, f"{C.STOCK[x]['since']} 入选", f"added {C.STOCK[x]['since']}")}</b>{esc(C.STOCK[x][lang]["season"])}</div>' for x in C.SEASON_ORDER)
             + "</section>")
    rows = ""
    for x in C.STOCK_ORDER + C.SEASON_ORDER:
        sx, ix = ST[x], d["info"][x]
        rows += (f'<tr><td><a class="tk" href="{p}/stock/{x}.html">{x}</a> <span class="mut">{esc(C.STOCK[x][lang]["name"])}</span></td><td>${sx["price"]:,.2f}</td><td>{money(ix.get("marketCap"), zh)}</td>'
                 f'<td>{tah.chip(TA[x], zh)}</td><td>{f"{ix["trailingPE"]:.1f}" if ix.get("trailingPE") else "—"}</td><td>{f"{sx["yld"]:.2f}%" if sx.get("yld") else "—"}</td><td>{pv(sx["ytd"])}</td><td>{pv(sx["1y"])}</td><td>{pv(sx["5y"])}</td><td>{pv(sx["10y"])}</td><td>{pv(sx["mdd"], sign=False)}</td></tr>')
    body += ('<section class="grp"><h2>' + T(zh, "放在一起比", "Side by side") + "</h2><p>" + T(zh, "收益含分红再投资。", "Returns include reinvested dividends.") + '</p><div class="ut"><table><thead><tr><th>'
             + T(zh, "公司", "Company") + "</th><th>" + T(zh, "价格", "Price") + "</th><th>" + T(zh, "市值", "Mkt cap") + "</th><th>" + T(zh, "技术面", "Technicals") + "</th><th>" + T(zh, "市盈率", "P/E") + "</th><th>" + T(zh, "股息率", "Yield")
             + "</th><th>" + T(zh, "今年", "YTD") + "</th><th>" + T(zh, "近1年", "1Y") + "</th><th>" + T(zh, "5年年化", "5Y /yr") + "</th><th>" + T(zh, "10年年化", "10Y /yr") + "</th><th>"
             + T(zh, "最大回撤", "Max fall") + f"</th></tr></thead><tbody>{rows}</tbody></table></div></section>")
    body += (f'<a class="pcard" href="{p}/stock/list/" style="display:block;margin-top:34px;padding:20px 22px">'
             f'<b style="font-size:16px;color:#f1f5f9">{T(zh, "全部标普 500 与纳斯达克 100 个股 →", "All S&P 500 and Nasdaq-100 stocks →")}</b>'
             f'<p style="margin-top:6px">{T(zh, "500 多只成分股各有单独页面：股价、市值、市盈率、股息、5 年走势、分析师目标价和同板块对比。", "500-plus constituents, each with its own page: price, market cap, P/E, yield, five-year chart, analyst targets and sector peers.")}</p></a>')
    body += full_table("stock", lang)
    title = T(zh, "精选个股：苹果、谷歌、Meta、特斯拉、摩根大通、伯克希尔、强生、万豪", "Stock picks: Apple, Alphabet, Meta, Tesla, JPMorgan, Berkshire, J&J, Marriott")
    desc = T(zh, "我们长期关注的美股公司，以及季节限定的美光、闪迪和 Bloom Energy：公司介绍、看点与风险、近 10 年回测和定投收益、财务数据。",
             "US companies we follow, plus seasonal picks Micron, Sandisk and Bloom Energy: business overview, bull and bear points, 10-year backtests with dollar-cost averaging, and financials.")
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": DOMAIN + path}
    return wrap(lang, path, title + " | ZX Capital", desc, body, {}, "/stock/", ld, [(T(zh, "精选个股", "Stock picks"), None)])


# ------------------------------------------------------------------ main
def overlay_full_lists():
    """Give the collapsed all-tickers tables today's numbers (refresh_market's overlay)."""
    try:
        import refresh_market as rm
        rm.overlay()
    except Exception as e:
        print("  full-list overlay skipped:", e)


def main():
    g.OUT = ROOT
    cred = pdx.fetch_assets()
    d = pdx.load()
    ST = {}
    for t in pdx.ETF_T + pdx.STOCK_T + pdx.BENCH:
        ST[t] = stats(d["px"][t], d["pr"][t], d["div"].get(t))
    for t in pdx.STOCK_T:
        TA[t] = ta.analyse(d["ohlc"][t], d["px"][t], d.get("mkt"), d["street"].get(t, {}).get("earn"))
    for t in pdx.TA_ETF:
        if t in d["ohlc"]:
            TA[t] = ta.analyse(d["ohlc"][t], d["px"][t], d.get("mkt"), None)
    overlay_full_lists()
    g.OUT = ROOT
    out = []
    for lang in ("en", "zh"):
        out.append(etf_index(lang, d, ST))
        out.append(stock_index(lang, d, ST))
        for t in C.ETF_ORDER:
            out.append(etf_page(lang, t, d, ST))
        for t in C.STOCK_ORDER + C.SEASON_ORDER:
            out.append(stock_page(lang, t, d, ST, cred))
    summ = {t: dict(price=ST[t].get("price"), y1=r4(ST[t]["1y"]), yld=r4(ST[t].get("yld"))) for t in C.ETF_ORDER + C.STOCK_ORDER + C.SEASON_ORDER}
    for t, r in TA.items():
        summ[t]["score"] = round(r["score"], 2)
    with open(os.path.join(ROOT, "data", "picks.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(fetched_utc=d["fetched"], asof=ST["VOO"]["end"].strftime("%Y-%m-%d"), picks=summ), fh, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {len(out)} pages")


if __name__ == "__main__":
    main()
