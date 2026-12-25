"""Shared CSS and JS for the /calculator/ pages (see gen_tools.py)."""

CSS = r"""
.zt .hub-h{padding:40px 0 20px}
.zt .meta{font-size:12.5px;color:#64748b;margin-top:10px;line-height:1.7}
.zt .meta b{color:#94a3b8;font-weight:500}
.tnav{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 24px;padding-bottom:18px;border-bottom:1px solid #161d2a}
.tnav a{font-size:13px;color:#94a3b8;padding:7px 14px;border-radius:999px;border:1px solid #1c2433;background:#0b0f16;transition:all .15s}
.tnav a:hover{color:#e2e8f0;border-color:#2a3446}
.tnav a.on{color:#06080d;background:#e2e8f0;border-color:#e2e8f0;font-weight:600}
.tlx{display:grid;grid-template-columns:340px minmax(0,1fr);gap:22px;align-items:start}
.tlin{position:sticky;top:78px;background:#0b0f16;border:1px solid #161d2a;border-radius:16px;padding:18px 18px 8px}
.tlin h3{font-size:12px;letter-spacing:.08em;color:#64748b;font-weight:600;margin:4px 0 12px;text-transform:uppercase}
.tlin hr{border:0;border-top:1px solid #161d2a;margin:6px 0 16px}
.fld{margin-bottom:14px}
.fld>label{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;color:#94a3b8;margin-bottom:6px}
.fld>label em{font-style:normal;color:#64748b;font-size:11.5px}
.inp{display:flex;align-items:center;background:#06080d;border:1px solid #1c2433;border-radius:10px;padding:0 12px;transition:border-color .15s}
.inp:focus-within{border-color:#00dc82}
.inp span{color:#64748b;font-size:13px;font-family:'Space Mono',monospace;white-space:nowrap}
.inp input,.inp select{flex:1;min-width:0;width:auto;height:auto;background:none;border:0;outline:0;color:#f1f5f9;font:500 15px 'Space Mono',monospace;padding:11px 6px}
.inp select{font-family:'DM Sans','Noto Sans SC',sans-serif;cursor:pointer;padding-left:0}
.inp select option{background:#0b0f16}
.inp input:disabled{color:#00dc82}
.zt input[type=range]{width:100%;height:4px;accent-color:#00dc82;margin:9px 0 2px;cursor:pointer}
.seg{display:flex;background:#06080d;border:1px solid #1c2433;border-radius:10px;padding:3px;gap:3px;flex-wrap:wrap}
.seg button{flex:1;font:inherit;font-size:12.5px;color:#94a3b8;background:none;border:0;border-radius:7px;padding:7px 8px;cursor:pointer;white-space:nowrap}
.seg button:hover{color:#e2e8f0}
.seg button.on{background:#1c2433;color:#f1f5f9;font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}
.chips button{font:inherit;font-size:12px;color:#cbd5e1;background:#0e131b;border:1px solid #1c2433;border-radius:999px;padding:5px 11px;cursor:pointer}
.chips button:hover,.chips button.on{border-color:#00dc82;color:#00dc82}
.wrow{display:grid;grid-template-columns:88px 1fr 58px;gap:8px;align-items:center;margin-bottom:8px;font-size:12.5px;color:#cbd5e1}
.wrow input[type=range]{margin:0}
.wrow .inp{padding:0 6px}.wrow .inp input{padding:6px 2px;font-size:13px;text-align:right}
.wsum{font-size:12px;color:#64748b;margin:4px 0 14px}.wsum b{color:#e2e8f0}.wsum.bad b{color:#f0a050}
.tlout{min-width:0}
.verdict{font-size:15.5px;color:#e2e8f0;line-height:1.85;background:#0b0f16;border:1px solid #161d2a;border-left:3px solid #00dc82;border-radius:12px;padding:15px 18px;margin:0 0 16px}
.verdict b{color:#fff;font-family:'Space Mono',monospace;font-weight:700}
.verdict.warn{border-left-color:#f0a050}
.ukp{display:grid;grid-template-columns:repeat(4,1fr);background:#0b0f16;border:1px solid #161d2a;border-radius:14px;overflow:hidden;margin-bottom:16px}
.ukp div{padding:15px 16px;box-shadow:inset -1px -1px 0 #161d2a;min-width:0}
.ukp small{display:block;font-size:12px;color:#64748b;margin-bottom:6px}
.ukp b{display:block;font-family:'Space Mono',monospace;font-size:20px;color:#f1f5f9;font-weight:700;letter-spacing:-.02em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ukp em{display:block;font-style:normal;font-size:11.5px;color:#64748b;margin-top:4px}
.ukp b.g{color:#00dc82}
.uch{border:1px solid #161d2a;border-radius:14px;background:#0b0f16;padding:14px 14px 8px;margin-bottom:16px}
.uch h4{font-size:13.5px;color:#cbd5e1;font-weight:600;margin:2px 2px 4px}
.zt .tcap{font-size:12.5px;color:#64748b;margin:0 2px 8px;line-height:1.7}
.ct{position:relative;min-height:120px}
.ct svg{display:block;width:100%;overflow:visible}
.sv .gl{stroke:#161d2a}.sv .ax{stroke:#334155}
.sv text{fill:#64748b;font-size:11px;font-family:'Space Mono',monospace}
.sv .s1{fill:none;stroke:#00dc82;stroke-width:2.2}.sv .s2{fill:none;stroke:#60a5fa;stroke-width:1.8}
.sv .s3{fill:none;stroke:#f0a050;stroke-width:1.6;stroke-dasharray:5 4}.sv .s4{fill:none;stroke:#a78bfa;stroke-width:1.5}
.sv .s5{fill:none;stroke:#94a3b8;stroke-width:1.4;stroke-dasharray:3 3}.sv .spx{fill:none;stroke:#cbd5e1;stroke-width:1.6}
.sv .a1{fill:rgba(96,165,250,.28)}.sv .a2{fill:rgba(0,220,130,.30)}.sv .a3{fill:rgba(240,74,90,.30)}
.sv .bd{fill:rgba(0,220,130,.12)}
.sv .rf{stroke:#f0a050;stroke-dasharray:4 4}.sv .rft{fill:#f0a050;font-size:11px}
.sv .vl{stroke:#475569;stroke-dasharray:3 3}.sv .dot{stroke:#06080d;stroke-width:2}
.sv .b1{fill:#60a5fa}
html[lang=zh] .sv .up{fill:#f04a5a}html[lang=zh] .sv .dn{fill:#16c784}
html[lang=en] .sv .up{fill:#16c784}html[lang=en] .sv .dn{fill:#f04a5a}
.sv .mk-u,.sv .mk-d{stroke:#e2e8f0;stroke-width:1.3;stroke-linejoin:round;filter:drop-shadow(0 0 3px rgba(0,0,0,.9))}.sv .mk-l{stroke:#fff;stroke-width:2.2}.sv .mk-b{stroke-width:1.8}
.sv .mk-r{fill:rgba(148,163,184,.14);stroke:#94a3b8;stroke-width:1.5;stroke-linejoin:round}.sv .mk-r.mk-l{stroke:#e2e8f0;stroke-width:2}
.sv .ev{fill:#111827;stroke:#64748b;stroke-width:1;opacity:.92}.sv .ev.eE{stroke:#a78bfa}.sv .ev.eH,.sv .ev.eG{stroke:#f0a050}.sv .ev.eL,.sv .ev.eD{stroke:#60a5fa}
.sv .evt{font:600 9.5px system-ui,sans-serif;fill:#cbd5e1;pointer-events:none}
html[lang=zh] .sv .mk-u{fill:#f04a5a}html[lang=zh] .sv .mk-d{fill:#16c784}html[lang=en] .sv .mk-u{fill:#16c784}html[lang=en] .sv .mk-d{fill:#f04a5a}
html[lang=zh] .up{color:#f04a5a}html[lang=zh] .dn{color:#16c784}
html[lang=en] .up{color:#16c784}html[lang=en] .dn{color:#f04a5a}
.tip{position:absolute;top:6px;pointer-events:none;background:rgba(11,15,22,.96);border:1px solid #2a3446;border-radius:10px;padding:8px 11px;font-size:12px;color:#cbd5e1;line-height:1.7;white-space:nowrap;z-index:5;display:none;box-shadow:0 10px 28px rgba(0,0,0,.5)}
.tip b{color:#f1f5f9;font-family:'Space Mono',monospace}
.tip i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px}
.lg{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:#94a3b8;margin:0 2px 6px}
.lg i{display:inline-block;width:14px;height:9px;border-radius:2px;margin-right:6px;vertical-align:0}
.c1{background:#00dc82}.c2{background:#60a5fa}.c3{background:#f0a050}.c4{background:#a78bfa}.c5{background:#94a3b8}.cpx{background:#cbd5e1}
.ca1{background:rgba(96,165,250,.55)}.ca2{background:rgba(0,220,130,.55)}.cbd{background:rgba(0,220,130,.25)}
.ut{border:1px solid #161d2a;border-radius:14px;overflow:auto;background:#0b0f16;margin-bottom:16px}
.ut table{width:100%;border-collapse:collapse;font-size:13px}
.ut th{position:sticky;top:0;background:#0e131b;text-align:right;font-size:12px;font-weight:500;color:#64748b;padding:10px 12px;border-bottom:1px solid #1c2433;white-space:nowrap;text-transform:none;letter-spacing:0}
.ut th:first-child,.ut td:first-child{text-align:left}
.ut td{text-align:right;padding:9px 12px;border-bottom:1px solid rgba(22,29,42,.8);color:#cbd5e1;font-family:'Space Mono',monospace;font-size:12.5px;white-space:nowrap}
.ut td:first-child{font-family:inherit;color:#e2e8f0}
.ut tr:hover td{background:#0f141d}
.ut tr.me td{background:rgba(0,220,130,.07);color:#f1f5f9}
.ut td.hl{background:rgba(0,220,130,.14);color:#fff;font-weight:700}
.ut .mut{color:#64748b}
details.yt{margin-bottom:16px}
details.yt summary{cursor:pointer;font-size:13px;color:#94a3b8;padding:10px 2px;list-style:none}
details.yt summary::before{content:"▸ ";color:#00dc82}details.yt[open] summary::before{content:"▾ "}
details.yt .ut{max-height:420px}
.notes{display:grid;grid-template-columns:1fr 1fr;gap:12px 28px;font-size:13.5px;color:#94a3b8;line-height:1.85;margin:28px 0 8px}
.notes h2{grid-column:1/-1;font-size:18px;color:#f1f5f9;margin:0 0 2px}
.notes b{color:#e2e8f0;font-weight:600;display:block;margin-bottom:2px}
.tdisc{font-size:12.5px;color:#64748b;line-height:1.8;border-top:1px solid #161d2a;padding-top:18px;margin:26px 0 50px}
.cbar{display:grid;grid-template-columns:108px 1fr 54px;gap:8px;align-items:center;font-size:12.5px;color:#94a3b8;padding:3px 4px;border-radius:6px;cursor:pointer}
.cbar:hover{background:#0f141d}
.cbar span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cbar .bar{height:9px;border-radius:3px;background:#334155}
.cbar b{font-family:'Space Mono',monospace;font-weight:400;text-align:right;color:#cbd5e1}
.cbar.a .bar{background:#00dc82}.cbar.b .bar{background:#60a5fa}.cbar.a span,.cbar.b span{color:#f1f5f9;font-weight:600}
.cbar.us .bar{background:#64748b}
.clist{columns:2;column-gap:26px}
.clist .cbar{break-inside:avoid}
.swap{display:block;margin:-4px auto 10px;font:inherit;font-size:12px;color:#94a3b8;background:#0e131b;border:1px solid #1c2433;border-radius:999px;padding:4px 14px;cursor:pointer}
.swap:hover{color:#00dc82;border-color:#00dc82}
.hubg{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:6px 0 30px}
.hc{display:flex;flex-direction:column;border:1px solid #161d2a;border-radius:18px;background:linear-gradient(180deg,#0d1219,#0a0d13);padding:22px 22px 18px;transition:border-color .2s,transform .2s;text-decoration:none}
.hc:hover{border-color:#2a3a4c;transform:translateY(-2px)}
.hc .ic{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;background:rgba(0,220,130,.1);color:#00dc82;margin-bottom:14px}
.hc h3{font-size:19px;color:#f1f5f9;margin:0 0 6px;letter-spacing:-.01em}
.hc p{font-size:13.5px;color:#94a3b8;line-height:1.75;margin:0 0 12px}
.hc ul{list-style:none;padding:0;margin:0 0 14px;font-size:13px;color:#cbd5e1;line-height:1.9}
.hc li::before{content:"→ ";color:#00dc82}
.hc .spark{height:64px;margin:auto 0 12px}
.hc .spark svg{width:100%;height:64px;display:block}
.hc .hsrc{font-size:11.5px;color:#64748b;border-top:1px solid #161d2a;padding-top:10px;display:flex;justify-content:space-between;gap:10px}
.hc .hsrc b{color:#00dc82;font-weight:500;white-space:nowrap}
@media(max-width:980px){.tlx{grid-template-columns:1fr}.tlin{position:static}.hubg{grid-template-columns:1fr}}
@media(max-width:640px){.ukp{grid-template-columns:repeat(2,1fr)}.ukp b{font-size:17px}.notes{grid-template-columns:1fr}
.clist{columns:1}.uch{padding:12px 8px 6px}.verdict{font-size:14.5px}}
"""

# ZT: tiny helpers shared by every tool page: number parsing, money format,
# URL state, and two SVG charts (line/area with hover, bars with hover).
JS = r"""
var ZT=(function(){
var Z=document.documentElement.lang==='zh';
function $(id){return document.getElementById(id)}
function num(id){var e=$(id);if(!e)return 0;var v=parseFloat(String(e.value).replace(/[, ]/g,''));return isFinite(v)?v:0}
function sym(){var c=$('cur');return c?c.value:'$'}
function grp(v,d){return Math.abs(v)>=1e15?v.toExponential(2):v.toLocaleString(Z?'zh-CN':'en-US',{maximumFractionDigits:d||0,minimumFractionDigits:d||0})}
function money(v,d){return (v<0?'−':'')+sym()+grp(Math.abs(v),d)}
function short(v,s){s=s===undefined?sym():s;var a=Math.abs(v),n=v<0?'−':'',t;
 if(Z){if(a>=1e8)t=(a/1e8).toFixed(a>=1e9?1:2)+' 亿';else if(a>=1e4)t=(a/1e4).toFixed(a>=1e6?0:1)+' 万';else t=grp(a)}
 else{if(a>=1e9)t=(a/1e9).toFixed(2)+'B';else if(a>=1e6)t=(a/1e6).toFixed(a>=1e8?0:2)+'M';else if(a>=1e4)t=(a/1e3).toFixed(0)+'K';else t=grp(a)}
 return n+s+t}
function pct(v,d,sg){if(!isFinite(v))return '—';d=d===undefined?1:d;return (sg&&v>0?'+':'')+(v<0?'−':'')+Math.abs(v).toFixed(d)+'%'}
function cls(v){return v>0?'up':v<0?'dn':''}
/* URL state: every [data-k] control is saved in the query string when it differs from its default */
function state(fn){
 var q=new URLSearchParams(location.search),els=document.querySelectorAll('[data-k]');
 Array.prototype.forEach.call(els,function(e){e.dataset.def=e.value;var v=q.get(e.dataset.k);if(v!==null)e.value=v;});
 var t=null;
 function save(){var p=new URLSearchParams(location.search);
  Array.prototype.forEach.call(els,function(e){if(e.value!==e.dataset.def)p.set(e.dataset.k,e.value);else p.delete(e.dataset.k)});
  var s=p.toString();history.replaceState(null,'',location.pathname+(s?'?'+s:''))}
 function run(){clearTimeout(t);t=setTimeout(function(){fn();save();syncSym()},60)}
 document.addEventListener('input',function(e){if(e.target.closest('.tlin'))run()});
 document.addEventListener('change',function(e){if(e.target.closest('.tlin'))run()});
 var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;fn()}});
 syncSym();fn();
 return run}
function syncSym(){var s=sym();Array.prototype.forEach.call(document.querySelectorAll('.cs'),function(e){e.textContent=s})}
function seg(id,fn){var el=$(id),inp=$(el.dataset.for);
 function show(){Array.prototype.forEach.call(el.querySelectorAll('button'),function(b){b.classList.toggle('on',b.dataset.v===inp.value)})}
 el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;inp.value=b.dataset.v;show();inp.dispatchEvent(new Event('change',{bubbles:true}))});
 show();return show}
function ticks(lo,hi,n){var r=hi-lo||Math.abs(hi)||1,s=Math.pow(10,Math.floor(Math.log10(r/n))),e=r/n/s;
 s*=e>5?10:e>2?5:e>1?2:1;var a=[],v=Math.ceil(lo/s-1e-9)*s;for(;v<=hi+s*1e-9;v+=s)a.push(+v.toFixed(10));return a}
function mk(tag,at,txt){var e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(var k in at)e.setAttribute(k,at[k]);if(txt!==undefined)e.textContent=txt;return e}
function frame(el,o){el.innerHTML='';var W=el.clientWidth||700,sm=W<560,H=el.closest('.rch')?(sm?250:Math.max(320,Math.min(460,innerHeight*.45))):o.h||(sm?230:300),
 m={l:sm?50:62,r:sm?8:16,t:12,b:26},svg=mk('svg',{'class':'sv',width:W,height:H,viewBox:'0 0 '+W+' '+H});
 el.appendChild(svg);var tip=document.createElement('div');tip.className='tip';el.appendChild(tip);
 return {W:W,H:H,m:m,svg:svg,tip:tip,sm:sm}}
function logticks(lo,hi){var a=[];for(var e=Math.floor(lo)-1;e<=Math.ceil(hi);e++)[1,2,5].forEach(function(m){var v=e+Math.log10(m);if(v>=lo-1e-9&&v<=hi+1e-9)a.push(v)});
 if(a.length>7)a=a.filter(function(v){return Math.abs(v-Math.round(v))<1e-9});if(a.length<2)a=ticks(lo,hi,4);return a}
function yaxis(f,lo,hi,fmt,lg){var T=lg?logticks(lo,hi):ticks(lo,hi,f.sm?4:5);if(lg){fmt=(function(g){return function(v){return g(Math.pow(10,v))}})(fmt)}lo=Math.min(lo,T[0]);hi=Math.max(hi,T[T.length-1]);
 var y=function(v){v=Math.min(Math.max(v,lo),hi);return f.m.t+(hi-v)/(hi-lo||1)*(f.H-f.m.t-f.m.b)};
 T.forEach(function(v){f.svg.appendChild(mk('line',{'class':'gl',x1:f.m.l,x2:f.W-f.m.r,y1:y(v),y2:y(v)}));
  f.svg.appendChild(mk('text',{x:f.m.l-7,y:y(v)+4,'text-anchor':'end'},fmt(v)))});return y}
function xlabels(f,n,x,fmt,every){var k=Math.max(1,Math.ceil(n/Math.max(2,Math.floor((f.W-f.m.l)/(f.sm?64:84))))),last=-1e9;
 for(var i=0;i<n;i+=k){var px=x(i);if(px-last<40)continue;last=px;f.svg.appendChild(mk('text',{x:px,y:f.H-7,'text-anchor':'middle'},fmt(i)))}}
function hover(f,n,x,fn,marks){var vl=mk('line',{'class':'vl',y1:f.m.t,y2:f.H-f.m.b,style:'display:none'});f.svg.appendChild(vl);
 var g=mk('g');f.svg.appendChild(g);
 var r=mk('rect',{x:f.m.l,y:0,width:f.W-f.m.l-f.m.r,height:f.H,fill:'transparent'});f.svg.appendChild(r);
 function mv(ev){var b=f.svg.getBoundingClientRect(),px=(ev.touches?ev.touches[0].clientX:ev.clientX)-b.left;
  var i=Math.round((px-f.m.l)/((f.W-f.m.l-f.m.r)/Math.max(1,n-1)));i=Math.max(0,Math.min(n-1,i));
  var X=x(i);vl.setAttribute('x1',X);vl.setAttribute('x2',X);vl.style.display='';g.innerHTML='';
  (marks?marks(i):[]).forEach(function(p){g.appendChild(mk('circle',{'class':'dot',cx:X,cy:p[0],r:4,fill:p[1]}))});
  f.tip.innerHTML=fn(i);f.tip.style.display='block';var tw=f.tip.offsetWidth;
  f.tip.style.left=Math.max(0,Math.min(f.W-tw,X+(X>f.W/2?-tw-14:14)))+'px'}
 function out(){vl.style.display='none';g.innerHTML='';f.tip.style.display='none'}
 r.addEventListener('mousemove',mv);r.addEventListener('touchstart',mv,{passive:true});r.addEventListener('touchmove',mv,{passive:true});
 r.addEventListener('mouseleave',out)}
var COL={spx:'#cbd5e1',s1:'#00dc82',s2:'#60a5fa',s3:'#f0a050',s4:'#a78bfa',s5:'#94a3b8',a1:'#60a5fa',a2:'#00dc82',a3:'#f04a5a'};
/* line chart. o={n, xfmt(i), yfmt(v), series:[{ys,cls,area:true,base:[...]}], band:{lo,hi}, refs:[{y,t}], tip(i), zero, h} */
function line(el,o){el.z=[line,o];if(o.log){var L=function(a){return a.map(function(v){return v>0?Math.log10(v):NaN})};
 o=Object.assign({},o,{zero:false,series:o.series.map(function(s){return Object.assign({},s,{ys:L(s.ys),base:s.base?L(s.base):s.base})}),
 band:o.band?{lo:L(o.band.lo),hi:L(o.band.hi)}:null,refs:(o.refs||[]).map(function(r){return {y:Math.log10(r.y),t:r.t}}),ymax:undefined})}
 var f=frame(el,o),n=o.n,lo=Infinity,hi=-Infinity;
 function sc(a){a.forEach(function(v){if(isFinite(v)){lo=Math.min(lo,v);hi=Math.max(hi,v)}})}
 o.series.forEach(function(s){sc(s.ys);if(s.base)sc(s.base)});if(o.band){sc(o.band.lo);sc(o.band.hi)}
 (o.refs||[]).forEach(function(r){sc([r.y])});if(o.zero!==false){lo=Math.min(lo,0)}if(!isFinite(lo)){lo=0;hi=1}
 if(o.ymax!==undefined)hi=Math.min(hi,o.ymax);if(o.events&&o.events.length)lo-=(hi-lo)*.1;hi+=(hi-lo)*.04;
 var y=yaxis(f,lo,hi,o.yfmt,o.log),x=function(i){return f.m.l+i/Math.max(1,n-1)*(f.W-f.m.l-f.m.r)};
 function pts(a){var s=[];a.forEach(function(v,i){if(isFinite(v))s.push(x(i).toFixed(1)+','+y(v).toFixed(1))});return s}
 if(o.band){var p=pts(o.band.hi).concat(pts(o.band.lo).reverse());f.svg.appendChild(mk('polygon',{'class':'bd',points:p.join(' ')}))}
 o.series.forEach(function(s){if(s.area){var b=s.base||s.ys.map(function(){return 0});
  f.svg.appendChild(mk('polygon',{'class':s.cls,points:pts(s.ys).concat(pts(b).reverse()).join(' ')}))}});
 o.series.forEach(function(s){if(!s.area)f.svg.appendChild(mk('polyline',{'class':s.cls,points:pts(s.ys).join(' ')}))});
 (o.refs||[]).forEach(function(r){var Y=y(r.y);f.svg.appendChild(mk('line',{'class':'rf',x1:f.m.l,x2:f.W-f.m.r,y1:Y,y2:Y}));
  f.svg.appendChild(mk('text',{'class':'rft',x:f.W-f.m.r-4,y:Y-6,'text-anchor':'end'},r.t))});
 (o.marks||[]).forEach(function(m){var v=o.series[0].ys[m.i];if(!isFinite(v))return;var X=x(m.i),Y=y(v),k=m.up?1:-1,z=(m.risk?.62:m.st?1.3:.78)*(m.last?1.12:1),a=Y+k*6,b=Y+k*(6+15*z),w=7.5*z;
  f.svg.appendChild(mk('polygon',{'class':(m.risk?'mk-r':m.up?'mk-u':'mk-d')+(m.st?' mk-b':'')+(m.last?' mk-l':''),points:X+','+a+' '+(X-w)+','+b+' '+(X+w)+','+b}))});
 var evx=[];(o.events||[]).forEach(function(e){var X=x(e.i),r=0;while(evx.some(function(p){return p[1]===r&&Math.abs(p[0]-X)<16}))r++;evx.push([X,r]);var Y=f.H-f.m.b-10-r*17;
  f.svg.appendChild(mk('circle',{'class':'ev '+e.cls,cx:X,cy:Y,r:7.5}));f.svg.appendChild(mk('text',{'class':'evt',x:X,y:Y+3.5,'text-anchor':'middle'},e.t))});
 xlabels(f,n,x,o.xfmt);
 hover(f,n,x,o.tip,function(i){return o.series.filter(function(s){return !s.nodot&&isFinite(s.ys[i])}).map(function(s){return [y(s.ys[i]),COL[s.cls]||'#fff']})})}
/* bar chart. o={n, ys, xfmt(i), yfmt, cls(i), tip(i), h} */
function bars(el,o){el.z=[bars,o];var f=frame(el,o),n=o.n,lo=0,hi=0;o.ys.forEach(function(v){lo=Math.min(lo,v);hi=Math.max(hi,v)});
 var y=yaxis(f,lo,hi,o.yfmt),bw=(f.W-f.m.l-f.m.r)/n,x=function(i){return f.m.l+bw*(i+.5)};
 f.svg.appendChild(mk('line',{'class':'ax',x1:f.m.l,x2:f.W-f.m.r,y1:y(0),y2:y(0)}));
 o.ys.forEach(function(v,i){var a=y(Math.max(v,0)),b=y(Math.min(v,0));
  f.svg.appendChild(mk('rect',{'class':o.cls(i),x:x(i)-bw*.38,width:Math.max(1,bw*.76),y:a,height:Math.max(1,b-a),rx:1.5}))});
 xlabels(f,n,x,o.xfmt);hover(f,n,x,o.tip)}
function rng(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;var t=Math.imul(seed^seed>>>15,1|seed);
 t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
return {Z:Z,$:$,num:num,sym:sym,money:money,short:short,pct:pct,cls:cls,grp:grp,state:state,seg:seg,line:line,bars:bars,rng:rng}
})();
"""
