/* The latest session minute by minute, for stock.js and the feature pages of gen_picks.py. ZDay(code, fn) reads Tencent's
   minute prices (one request holds the quote too), calls fn(q) and again every 30 seconds while that market trades; fn(null) when
   there is nothing to draw. code as Tencent writes it: usAAPL, hk00700, sh600519.
   q {d: date, at: 'HH:MM' of the last trade, end: the session is over, v, chg, pc: close before, hi, lo, t: [minute], a: [price], n: [shares in it]} */
(function(Z){
var T=Z.T,css=getComputedStyle(document.documentElement),UP=css.getPropertyValue('--up').trim(),DN=css.getPropertyValue('--dn').trim();
var MK={us:{u:'UsMinute',tz:'America/New_York',s:[[570,960]],x:[600,660,720,780,840,900,960]},hk:{u:'hkMinute',tz:'Asia/Hong_Kong',s:[[570,720],[780,960]],x:[570,630,720,840,900,960]},cn:{u:'minute',tz:'Asia/Shanghai',s:[[570,690],[780,900]],x:[570,630,690,840,900]}};
function mk(code){return MK[code.slice(0,2)]||MK.cn}
function hm(m){return (m/60|0)+':'+('0'+m%60).slice(-2)}
function min(s){return +s.slice(0,2)*60+ +s.slice(-2)}
function wall(tz){var p={};new Intl.DateTimeFormat('en-US',{timeZone:tz,hourCycle:'h23',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',weekday:'short'}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value});return{d:p.year+'-'+p.month+'-'+p.day,m:+p.hour*60+ +p.minute,we:/^S/.test(p.weekday)}}
function read(code){var M=mk(code);return fetch('https://web.ifzq.gtimg.cn/appstock/app/'+M.u+'/query?code='+code,{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
 var x=j.data[code],Q=x.qt[code],w=Q[30].replace(/\D/g,''),d=x.data.date,D=d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6),last=M.s[M.s.length-1][1];
 if(w.slice(0,8)!==d)return null;/* before the open the quote and the prices can be of different days */
 var at=min(w.slice(8,12)),stop=Math.min(last,at+1),q={d:D,at:hm(at),v:+Q[3],chg:+Q[32],pc:+Q[4],t:[],a:[],n:[]},was=0;
 x.data.data.forEach(function(s){var f=s.split(' '),m=min(f[0]);if(m>stop||!+f[1])return;q.t.push(m);q.a.push(+f[1]);q.n.push(Math.max(0,f[2]-was));was=+f[2]});
 if(q.t.length<2||!q.pc||!q.v)return null;
 q.a[q.a.length-1]=q.v;q.hi=Math.max(+Q[33]||0,Math.max.apply(0,q.a));q.lo=Math.min(+Q[34]||1/0,Math.min.apply(0,q.a));
 var n=wall(M.tz);q.end=at>=last-1||n.d!==D||n.m>=last+2;return q})}
window.ZDay=function(code,fn){var M=mk(code),any=0,had=0,bad=0;
 function none(){if(had)return;if(++bad<4)setTimeout(go,bad*2500);else fn(null)}/* one server of theirs now and then answers with half a day */
 function go(){any=Date.now();read(code).then(function(q){if(!q)return none();had=1;fn(q)},none)}
 go();setInterval(function(){if(document.hidden||Date.now()-any<25e3)return;var n=wall(M.tz),s=M.s;if(!n.we&&n.m>=s[0][0]&&n.m<=s[s.length-1][1]+12)go()},5e3)};
/* what to call the price: the close, or the time of the last trade */
ZDay.when=function(q){var M=q.d.split('-'),d=T(+M[1]+' 月 '+ +M[2]+' 日',new Date(q.d+'T12:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'}));return{d:d,s:q.end?T(d+'收盘价','Close of '+d+', '+M[0]):T(d+' '+q.at+' 的最新价','Latest, '+d+' at '+q.at)}};
/* c {e: svg, w, h}; P writes a price, sy its currency sign */
ZDay.draw=function(c,q,code,P,sy,nm){var M=mk(code),w=c.w,h=c.h,MR=w<700?60:Math.max(96,w*.044+58),tot=M.s.reduce(function(a,s){return a+s[1]-s[0]},0),col=q.v>=q.pc?UP:DN,H=h-24,n=q.a.length-1,o,i;
 function X(m){var k=0;for(var i=0;i<M.s.length;i++){var s=M.s[i];if(m<=s[1]||i===M.s.length-1){k+=Math.max(0,Math.min(s[1],m)-s[0]);break}k+=s[1]-s[0]}return k/tot*(w-MR)}
 var lo=Math.min(q.pc,q.lo,Math.min.apply(0,q.a)),hi=Math.max(q.pc,q.hi,Math.max.apply(0,q.a)),g=Math.max((hi-lo)*.07,q.pc*.001);lo-=g;hi+=g;
 var VH=h*.15;function Y(v){return 8+(hi-v)/(hi-lo)*(H-VH-16)}
 o='<defs><linearGradient id="gd" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="'+col+'" stop-opacity=".34"/><stop offset="1" stop-color="'+col+'" stop-opacity="0"/></linearGradient></defs>';
 var r=(hi-lo)/4,p=Math.pow(10,Math.floor(Math.log(r)/Math.LN10)),st=[1,2,5,10].map(function(m){return m*p}).filter(function(x){return (hi-lo)/x<=5})[0],dp=Math.max(0,Math.min(4,-Math.floor(Math.log(st)/Math.LN10+1e-9))),yn=Y(q.v),yp=Y(q.pc);
 for(var v=Math.ceil(lo/st)*st;v<=hi;v+=st){var y=Y(v);if(y>12&&Math.abs(y-yn)>13)o+='<line x1="0" x2="'+(w-MR)+'" y1="'+y+'" y2="'+y+'" stroke="#20234a"/><text x="'+(w-MR+10)+'" y="'+(y+4)+'">'+Z.fmt(v,dp)+'</text>'}
 /* opening and closing auctions would flatten the rest, so columns stop at a cap */
 var s=q.n.slice().sort(function(a,b){return a-b}),cap=Math.max(1,s[Math.floor(s.length*.96)]*1.25),bw=Math.max(1,(w-MR)/tot*.7);
 for(i=0;i<=n;i++){var b=Math.min(1,q.n[i]/cap)*VH;if(b>.3)o+='<rect x="'+(X(q.t[i])-bw/2).toFixed(1)+'" y="'+(H-b).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+b.toFixed(1)+'" fill="'+(i&&q.a[i]<q.a[i-1]?DN:UP)+'" opacity=".42"/>'}
 var d=q.a.map(function(v,i){return (i?'L':'M')+X(q.t[i]).toFixed(1)+' '+Y(v).toFixed(1)}).join('');
 o+='<path d="'+d+'L'+X(q.t[n]).toFixed(1)+' '+H+'L0 '+H+'Z" fill="url(#gd)"/><line x1="0" x2="'+(w-MR)+'" y1="'+yp+'" y2="'+yp+'" stroke="#8487b3" stroke-dasharray="4 4"/><path d="'+d+'" fill="none" stroke="'+col+'" stroke-width="2.2" stroke-linejoin="round"/>';
 /* the label of the previous close: above or below its line, left or right, wherever the price stays furthest away */
 var LW=T(118,132),best=null;[[8,0],[8,1],[w-MR-4-LW,0],[w-MR-4-LW,1]].forEach(function(z){var y=z[1]?yp+16:yp-7,m=1e9;if(y<14||y>H-VH)return;q.t.forEach(function(t,i){var x=X(t);if(x>z[0]-8&&x<z[0]+LW+8)m=Math.min(m,Math.abs(Y(q.a[i])-(y-4)))});m=Math.min(m,24);if(!best||m>best[2]+2)best=[z[0],y,m]});
 best=best||[8,yp-7];o+='<text x="'+best[0]+'" y="'+best[1]+'" style="fill:#c9cbe8;paint-order:stroke;stroke:#0c0d20;stroke-width:4px">'+T('前一天收盘 ','Previous close ')+P(q.pc)+'</text>';
 M.x.forEach(function(m){var x=X(m);o+='<text x="'+x+'" y="'+(h-5)+'" text-anchor="'+(x<20?'start':x>w-MR-4&&w<700?'end':'middle')+'">'+(M.s[1]&&m===M.s[0][1]?hm(m)+'/'+hm(M.s[1][0]):hm(m))+'</text>'});
 o+='<circle cx="'+X(q.t[n])+'" cy="'+yn+'" r="5" fill="'+col+'"/><text x="'+(w-MR+10)+'" y="'+(yn+4)+'" style="fill:#fff;font-weight:700">'+P(q.v)+'</text>';c.e.innerHTML=o;
 var e=c.e,G=document.createElementNS('http://www.w3.org/2000/svg','g'),xs=q.t.map(X);e.appendChild(G);
 e.onpointermove=function(ev){var x=ev.clientX-e.getBoundingClientRect().left,i=0;while(i<n&&(xs[i]+xs[i+1])/2<x)i++;
  G.innerHTML='<line x1="'+xs[i]+'" x2="'+xs[i]+'" y1="0" y2="'+H+'" stroke="#8487b3"/><circle cx="'+xs[i]+'" cy="'+Y(q.a[i])+'" r="4.5" fill="#fff"/>';
  Z.tip(ev,nm+T('，',', ')+T(M===MK.us?'美东 ':'','')+hm(q.t[i])+T('',M===MK.us?' New York':' local')+'<br><b>'+sy+P(q.a[i])+'</b> '+Z.pc((q.a[i]/q.pc-1)*100))};
 e.onpointerleave=function(){G.innerHTML='';Z.tip()}};
})(Z);
