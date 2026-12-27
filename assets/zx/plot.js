/* Charts a page describes as data (first used by the Tesla section). D.ch = {id: spec}; every <svg id> named there is drawn,
   its heading (data-s = the id) gets a save/share button, and <div class="sg" data-for="id"> switches it.
   Lines {t:'line', x:[dates], s:[{n,c,y,fill,dash,w}], f, log, lo, hi, marks, rg (days shown at first), flat (extend each value to the next date), yr (a value a year, dated 1 January), md (days of any year)}
   Bars  {t:'cols', l:[labels], s:[{n,c,y}], stack, f, neg (colour by sign), hot (labels drawn lighter from this index on), notes:[...]}
   Rows  {t:'rows', r:[{n,s,v,t,c}]}: drawn only in the picture, the page has its own markup
   f names a number format below; sub, num, disc go to the picture. Colours: a amber, v violet, s sky, p pink, g grey. */
Z.P=(function(){var $=Z.$,T=Z.T,DAY=864e5,DK={a:'#f2b56b',v:'#a684e6',s:'#7cd6f0',p:'#e08bc6',g:'#8487b3'},LT={a:'#b5660c',v:'#5a3fb0',s:'#1b7da3',p:'#ab3a86',g:'#8f92b8'};
function ts(d){return Date.parse(d+'T00:00Z')}
function day(t){var d=new Date(t);return Z.zh?d.getUTCFullYear()+' 年 '+(d.getUTCMonth()+1)+' 月 '+d.getUTCDate()+' 日':d.toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})}
function mn(v,s){return (v<0?'−':'')+s}
var F={n:function(v){return mn(v,Z.fmt(Math.abs(v),0))},
 k:function(v){var a=Math.abs(v);return mn(v,Z.zh?(a>=1e4?+(a/1e4).toFixed(a>=1e6?0:1)+' 万':Z.fmt(a,0)):a>=1e6?+(a/1e6).toFixed(2)+'M':a>=1e4?Math.round(a/1e3)+'k':Z.fmt(a,0))},
 /* millions of dollars */
 m:function(v){var a=Math.abs(v);return mn(v,Z.zh?Z.fmt(a/100,a<1000?1:0)+' 亿':'$'+(a>=1000?(a/1000).toFixed(1)+'B':Z.fmt(a,0)+'M'))},
 d:function(v){var a=Math.abs(v);return mn(v,'$'+Z.fmt(a,a<100?2:0))},d0:function(v){return '$'+(v<10?+v.toFixed(1):Z.fmt(v,0))},
 p:function(v){return mn(v,+Math.abs(v).toFixed(1)+'%')},pc:function(v){return Z.pc(v,1)},x:function(v){return Z.fmt(v,v<20?1:0)+T(' 倍','x')},g:function(v){return +v.toFixed(1)+' GWh'},w:function(v){return +(v/100).toFixed(2)+T(' 百万','M')},
 /* power: cents a kWh, TWh, GW, euros a MWh */
 c:function(v){return v.toFixed(1)+'¢'},tw:function(v){var a=Math.abs(v);if(!a)return '0';return mn(v,Z.zh?a>=1000?+(a/1000).toFixed(2)+' 万亿度':Z.fmt(a*10,0)+' 亿度':Z.fmt(a,0)+' TWh')},gw:function(v){return +v.toFixed(v<10?1:0)+' GW'},eu:function(v){return '€'+Z.fmt(v,0)},
 /* shares */
 sh:function(v){return v?Z.zh?+(v/1e8).toFixed(v<1e9?1:0)+' 亿':v>=1e9?+(v/1e9).toFixed(1)+'bn':Z.fmt(v/1e6,0)+'M':'0'}};
/* One time or number axis, any number of lines. o: {x:[numbers], num (x is not a date), xt(v), s:[{n,c,y,fill,w,dash}], bars, log, f(v), lo, hi, marks:[[y,label]], tip(i), end, dy (moves the whole plot down)} */
function plot(o,w,h,lt){var big=w>700,ML=o.end===false?big?48:36:0,MR=o.end===false?8:big?74:56,P=[];o.s.forEach(function(s){s.y.forEach(function(v){if(v!=null)P.push(v)})});
 var lo=o.lo!=null?o.lo:Math.min.apply(0,P),hi=o.hi!=null?o.hi:Math.max.apply(0,P),L=o.log?Math.log:function(v){return v},pad=o.lo!=null?0:(L(hi)-L(lo))*.05,l=L(lo)-pad,u=L(hi)+(o.hi!=null?0:(L(hi)-L(lo))*.06),
  x0=o.x[0],x1=o.x[o.x.length-1],X=function(v){return ML+2+(v-x0)/(x1-x0||1)*(w-MR-ML-2)},dy=o.dy||0,Y=function(v){return dy+10+(u-L(v))/(u-l)*(h-36)},grid=lt?'#cbc6e8':'#20234a',H='',tk=[],k,st;
 if(o.log){for(k=-1;k<7;k++)[1,2,5].forEach(function(m){tk.push(m*Math.pow(10,k))});tk=tk.filter(function(v){return L(v)>l&&L(v)<u});if(tk.length>7)tk=tk.filter(function(v){return /^1/.test(String(v))||/^0\.0*1/.test(String(v))})}
 else{st=Math.pow(10,Math.floor(Math.log((hi-lo)/4)/Math.LN10));st=[1,2,2.5,5,10].map(function(m){return m*st}).filter(function(q){return (hi-lo)/q<=5})[0];for(k=Math.ceil(l/st)*st;k<=u;k+=st)tk.push(+k.toFixed(6))}
 var ends=o.end===false?[]:o.s.filter(function(s){return s.last!==false}).map(function(s){var i=s.y.length-1;while(i>0&&s.y[i]==null)i--;return {y:Y(s.y[i]),x:X(o.x[i]),v:s.y[i],c:s.c}});
 tk.forEach(function(v){var y=Y(v);H+='<line x1="'+ML+'" x2="'+(w-MR)+'" y1="'+y.toFixed(1)+'" y2="'+y.toFixed(1)+'" stroke="'+grid+'"/>';if(o.end===false)H+='<text x="'+(ML-8)+'" y="'+(y+4).toFixed(1)+'" text-anchor="end">'+o.f(v)+'</text>';else if(!ends.some(function(e){return Math.abs(e.y-y)<15}))H+='<text x="'+(w-MR+8)+'" y="'+(y+4).toFixed(1)+'">'+o.f(v)+'</text>'});
 if(o.num)o.num.forEach(function(v){if(v<=x1)H+='<text x="'+X(v)+'" y="'+(h-4+dy)+'" text-anchor="'+(v===x0?'start':'middle')+'">'+o.xt(v)+'</text>'});
 else{var a=new Date(x0),span=(x1-x0)/DAY,px=-99,m=new Date(Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1));for(;+m<x1;m=new Date(Date.UTC(m.getUTCFullYear(),m.getUTCMonth()+1,1))){if(span>900&&m.getUTCMonth())continue;var x=X(+m);if(x-px<(big?66:50)||x>w-MR-16||x<14)continue;px=x;H+='<text x="'+x.toFixed(1)+'" y="'+(h-4+dy)+'" text-anchor="middle">'+(span>900?m.getUTCFullYear():(m.getUTCMonth()?'':m.getUTCFullYear()+T(' 年 ',' '))+T((m.getUTCMonth()+1)+' 月',m.toLocaleDateString('en-US',{month:'short',timeZone:'UTC'})))+'</text>'}}
 (o.marks||[]).forEach(function(q){H+='<line x1="0" x2="'+(w-MR)+'" y1="'+Y(q[0])+'" y2="'+Y(q[0])+'" stroke="'+(lt?'#6b6d98':'#8487b3')+'" stroke-dasharray="4 4"/><text x="'+(w-MR-4)+'" y="'+(Y(q[0])-6)+'" text-anchor="end">'+q[1]+'</text>'});
 o.s.forEach(function(s,j){var d='',z=0,a=null,b;if(s.bars){var bw=Math.max(1,(w-MR-ML)/s.y.length-(w/s.y.length>5?1.5:.4));s.y.forEach(function(v,i){if(v!=null)H+='<rect x="'+(X(o.x[i])-bw/2).toFixed(1)+'" y="'+Y(v).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+Math.max(.5,Y(Math.max(lo,0))-Y(v)).toFixed(1)+'" fill="'+(s.cf?s.cf(v):s.c)+'"/>'});return}
  s.y.forEach(function(v,i){if(v==null){z=0;return}if(a==null)a=i;b=i;d+=(z?'L':'M')+X(o.x[i]).toFixed(1)+' '+Y(v).toFixed(1);z=1});
  if(s.fill)H+='<path d="'+d+'L'+X(o.x[b]).toFixed(1)+' '+Y(s.base!=null?s.base:o.log?Math.exp(l):l).toFixed(1)+'L'+X(o.x[a]).toFixed(1)+' '+Y(s.base!=null?s.base:o.log?Math.exp(l):l).toFixed(1)+'Z" fill="'+s.c+'" opacity="'+(lt?.22:.2)+'"/>';
  H+='<path d="'+d+'" fill="none" stroke="'+s.c+'" stroke-width="'+(s.w||2.2)+'" stroke-linejoin="round"'+(s.dash?' stroke-dasharray="5 4"':'')+'/>'});
 ends.sort(function(p,q){return p.y-q.y}).forEach(function(e,i){if(i&&e.y-ends[i-1].ty<15)e.ty=ends[i-1].ty+15;else e.ty=e.y;H+='<circle cx="'+e.x.toFixed(1)+'" cy="'+e.y.toFixed(1)+'" r="4" fill="'+e.c+'"/><text x="'+(w-MR+8)+'" y="'+(e.ty+4).toFixed(1)+'" style="fill:'+(lt?'#15162f':'#fff')+';font-weight:700">'+o.f(e.v)+'</text>'});
 return {html:H,X:X,Y:Y,l:ML,w:w-MR-ML}}
function live(el,get){var lt=!!el.closest('.light');function draw(){var o=get(),w=el.clientWidth,h=el.clientHeight,p=plot(o,w,h,lt);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html+'<g></g>';var g=el.lastChild,n=o.x.length;
  el.onpointermove=function(e){var q=(e.clientX-el.getBoundingClientRect().left),v=o.x[0]+(q-p.l-2)/(p.w-2)*(o.x[n-1]-o.x[0]),i=0,a=0,b=n-1;while(a<b){var m=a+b>>1;if(o.x[m]<v)a=m+1;else b=m}i=a&&v-o.x[a-1]<o.x[a]-v?a-1:a;var t=o.tip(i);if(!t){g.innerHTML='';Z.tip();return}
   g.innerHTML='<line x1="'+p.X(o.x[i])+'" x2="'+p.X(o.x[i])+'" y1="0" y2="'+(h-24)+'" stroke="'+(lt?'#6b6d98':'#8487b3')+'"/>'+o.s.map(function(s){return s.y[i]==null||s.bars?'':'<circle cx="'+p.X(o.x[i])+'" cy="'+p.Y(s.y[i])+'" r="4.5" fill="'+s.c+'" stroke="'+(lt?'#fff':'#0c0d20')+'"/>'}).join('');Z.tip(e,t)};
  el.onpointerleave=function(){g.innerHTML='';Z.tip()}}
 draw();redraw.push(draw);return draw}
var redraw=[],rw=innerWidth,rz;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){redraw.forEach(function(f){f()})},150)});
/* bars over named positions */
function cols(o,w,h,lt){var n=o.l.length,dy=o.dy||0,hi=0,lo=0,H='',i;for(i=0;i<n;i++){var a=0,b=0;o.s.forEach(function(s){var v=s.y[i];if(v==null)return;if(o.stack){if(v>0)a+=v;else b+=v}else{a=Math.max(a,v);b=Math.min(b,v)}});hi=Math.max(hi,a);lo=Math.min(lo,b)}
 var st=Math.pow(10,Math.floor(Math.log((hi-lo)/4||1)/Math.LN10));st=[1,2,2.5,5,10].map(function(m){return m*st}).filter(function(q){return (hi-lo)/q<=5})[0]||st*10;
 var L=o.f===F.n&&hi<1000?38:w>700?58:50,top=dy+22,bot=dy+h-(o.lab&&lo<0?42:24),Y=function(v){return bot-(v-lo)/((hi-lo)||1)*(bot-top)},cw=(w-L)/n,grid=lt?'#cbc6e8':'#20234a',v;
 for(v=Math.ceil(lo/st-1e-9)*st;v<=hi+1e-9;v+=st)H+='<line x1="'+L+'" x2="'+w+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'" stroke="'+(Math.abs(v)<1e-9?(lt?'#8f92b8':'#53578a'):grid)+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+(Math.abs(v)<1e-9?'0':o.f(v))+'</text>';
 var gp=Math.min(6,cw*.22),bw=cw-gp,ns=o.stack?1:o.s.length,lw=Math.max.apply(0,o.l.map(function(t){return String(t).replace(/[^\x00-\x7f]/g,'aa').length}))*6.6+12,ev=Math.ceil(lw/cw);
 for(i=0;i<n;i++){var x=L+i*cw+gp/2,up=0,dn=0;o.s.forEach(function(s,j){var v=s.y[i];if(v==null)return;var y0=o.stack?(v>0?up:dn):0,y1=y0+v,X=o.stack?x:x+j*bw/ns,W=bw/ns-(ns>1?1:0),t=Y(Math.max(y0,y1)),q=Math.abs(Y(y0)-Y(y1));if(o.stack){if(v>0)up=y1;else dn=y1}
   H+='<rect x="'+X.toFixed(1)+'" y="'+t.toFixed(1)+'" width="'+Math.max(1,W).toFixed(1)+'" height="'+Math.max(.6,q-(o.stack&&q>3?1.2:0)).toFixed(1)+'" rx="'+(W>8&&!o.stack?2:0)+'" fill="'+(o.neg?(v<0)===Z.zh?(lt?'#067a50':'#2ecf90'):(lt?'#c4213a':'#ff5f6e'):s.c)+'"'+(o.hot!=null&&i>=o.hot?' opacity=".5"':'')+'/>'});
  if((n-1-i)%ev===0&&(x+bw/2-lw/2>L-24))H+='<text x="'+(x+bw/2).toFixed(1)+'" y="'+(dy+h-6)+'" text-anchor="middle">'+o.l[i]+'</text>';
  if(o.lab&&o.s.length===1&&o.s[0].y[i]!=null&&cw>o.lab)H+='<text x="'+(x+bw/2).toFixed(1)+'" y="'+(o.s[0].y[i]<0?Y(o.s[0].y[i])+14:Y(o.s[0].y[i])-6).toFixed(1)+'" text-anchor="middle" style="fill:'+(lt?'#15162f':'#f0f1ff')+';font-weight:600">'+(o.lf||o.f)(o.s[0].y[i])+'</text>'}
 return {html:H,at:function(q){return Math.max(0,Math.min(n-1,Math.floor((q-L)/cw)))},x:function(i){return L+i*cw},cw:cw}}
function liveC(el,get){var lt=!!el.closest('.light');function draw(){var o=get(),w=el.clientWidth,h=el.clientHeight,p=cols(o,w,h,lt);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML='<g></g>'+p.html;var g=el.firstChild;
  el.onpointermove=function(e){var i=p.at(e.clientX-el.getBoundingClientRect().left);g.innerHTML='<rect x="'+p.x(i)+'" y="0" width="'+p.cw+'" height="'+(h-22)+'" fill="'+(lt?'#d3ceee':'#20234a')+'"/>';Z.tip(e,o.tip(i))};
  el.onpointerleave=function(){g.innerHTML='';Z.tip()}}
 draw();redraw.push(draw);return draw}

function tips(c,s,t,i){var tot=0,H=t;s.slice().forEach(function(q){var v=q.y[i];if(v==null)return;tot+=v;H+='<br><b>'+c.F(v)+'</b> '+(q.n||'')});if(c.stack&&s.length>1)H+='<br>'+T('合计 ','Total ')+'<b>'+c.F(tot)+'</b>';if(c.notes&&c.notes[i])H+='<br>'+c.notes[i];return H}
/* a spec with its colours named, cut to the days asked for */
function make(c,lt){var P=lt?LT:DK,s,x;c.F=F[c.f]||F.n;
 if(c.t==='cols'){var k=c.last?Math.max(0,c.l.length-c.last):0;s=c.s.map(function(q){return {n:q.n,c:P[q.c]||q.c,y:q.y.slice(k)}});var C=Object.assign({},c,{f:c.F,lf:F[c.lf],l:c.l.slice(k),s:s,notes:c.notes&&c.notes.slice(k),hot:c.hot!=null?c.hot-k:null});C.tip=function(i){return tips({F:c.F,stack:c.stack,notes:C.notes},s,C.l[i],i)};return C}
 x=c.x.map(ts);var a=0;if(c.rg)while(a<x.length-2&&x[a]<x[x.length-1]-c.rg*DAY)a++;
 s=c.s.map(function(q){return Object.assign({},q,{c:P[q.c]||q.c,y:q.y.slice(a)})});x=x.slice(a);
 if(c.log)s.forEach(function(q){q.y=q.y.map(function(v){return v>0?v:null})});
 return {x:x,s:s,f:c.F,log:c.log,lo:c.log?null:c.lo,hi:c.hi,marks:c.marks,tip:function(i){return tips(c,s,c.yr?new Date(x[i]).getUTCFullYear()+T(' 年',''):c.md?day(x[i]).replace(/^\d+ 年 |, \d+$/,''):day(x[i]),i)}}}
var SH={},DR={};
Object.keys(D.ch||{}).forEach(function(id){var c=D.ch[id],el=$(id),bar=c.t==='cols';
 if(el&&c.t!=='rows'){var lt=!!el.closest('.light');DR[id]=(bar?liveC:live)(el,function(){return make(c,lt)});
  var lg=$(id+'-l');if(lg)lg.innerHTML=c.s.map(function(s){return '<span><i style="background:'+((lt?LT:DK)[s.c]||s.c)+'"></i>'+s.n+'</span>'}).join('')}
 SH[id]=function(){var o={sub:c.sub||'',num:c.num&&[c.num[0],c.num[1]||'',c.num[3]||'#b3b6da',c.num[2]||'']};if(c.disc)o.disc=c.disc;
  if(c.t==='rows'){o.plot=function(w,wide){return ZShare.rows(w,c.r.map(function(r){return Object.assign({},r,{c:DK[r.c]||r.c})}),wide,c.o||{val:110,lab:220})};return o}
  var m=make(c);if(m.s.length>1)o.legend=m.s.map(function(s){return [s.n,s.c]});
  o.plot=function(w,wide){var h=wide?390:300;return {h:h,html:(bar?cols:plot)(m,w,h).html,cls:'sp'}};return o}});
[].forEach.call(document.querySelectorAll('.sg[data-for]'),function(e){Z.seg(e,function(v){var id=e.dataset.for,c=D.ch[id];if(v==='log'||v==='lin')c.log=v==='log';else if(/^r/.test(v))c.rg=+v.slice(1);else if(/^n/.test(v))c.last=+v.slice(1);else Object.assign(c,D.alt[id][v]);
  DR[id]();var s=$(id+'-t');if(s&&c.sub)s.textContent=c.sub})});
function wire(){[].forEach.call(document.querySelectorAll('[data-s]'),function(h){var f=SH[h.dataset.s];if(!f)return;Z.row(h,Z.share(h.textContent.trim(),function(){return Object.assign({file:(D.file||'zx')+'-'+h.dataset.s,title:h.textContent.trim()},f())}))})}
return {SH:SH,F:F,DR:DR,wire:wire,ts:ts,day:day,redraw:redraw,col:DK}})();
