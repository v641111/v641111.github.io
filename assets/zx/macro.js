/* The macro section (scripts/gen_industry_macro.py): the map of growth and inflation, the ranking of economies, charts
   counted in months, countries as dots, two calculators, and grey bands for recessions. Plain charts are drawn by plot.js. */
(function(P){var $=Z.$,T=Z.T,N='http://www.w3.org/2000/svg',mono=matchMedia('(prefers-reduced-motion:reduce)').matches;
function sg(v,d){return (v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(d==null?1:d)+'%'}
/* number formats: billions as trillions, rates with two decimals */
P.F.tb=function(v){return v?Z.zh?+(v/1e3).toFixed(v<1e4?2:1)+' 万亿':'$'+ +(v/1e3).toFixed(v<1e4?2:1)+'T':'0'};
P.F.r=function(v){return (v<0?'−':'')+ +Math.abs(v).toFixed(2)+'%'};P.F.v2=function(v){return +v.toFixed(2)};

/* recessions behind the long charts */
var BD={m2:1,m2y:1,v:1,ff:1,yc:1,long:1,us:1,dg:1,ir:1,un:1,cl:1,bf:1};
function bands(c,w,h,dy,fill){var x=c.x.map(P.ts),a=0,n=x.length;if(c.rg)while(a<n-2&&x[a]<x[n-1]-c.rg*864e5)a++;var x0=x[a],x1=x[n-1],R=w-(w>700?74:56),X=function(t){return 2+(t-x0)/(x1-x0)*(R-2)};
 return (D.rec||[]).map(function(r){var p=Math.max(P.ts(r[0]),x0),q=Math.min(P.ts(r[1]),x1);return q<=p?'':'<rect x="'+X(p).toFixed(1)+'" y="'+(dy+4)+'" width="'+Math.max(2,X(q)-X(p)).toFixed(1)+'" height="'+(h-28)+'" fill="'+fill+'"/>'}).join('')}
Object.keys(D.ch||{}).forEach(function(id){var c=D.ch[id],el=$(id);if(c.t!=='line'||!el)return;var b=BD[id]&&!c.yr;
 function add(){if(!b)return;var g=document.createElementNS(N,'g');g.innerHTML=bands(c,el.clientWidth,el.clientHeight,0,el.closest('.light')?'#cfcaea':'#1f2247');el.insertBefore(g,el.firstChild)}
 var f=P.DR[id];P.DR[id]=function(){f();add()};P.DR[id]();P.redraw.push(add);
 if(b){var s=P.SH[id];P.SH[id]=function(){var o=s(),q=o.plot;o.plot=function(w,wide){var r=q(w,wide);r.html=bands(c,w,r.h,0,'#22254c')+r.html;return r};return o}}});

/* lines over the months after a first move */
if(D.ml)Object.keys(D.ml).forEach(function(id){var c=D.ml[id],el=$(id),lt=!!el.closest('.light');
 function fm(v){return id==='cyc'?v.toFixed(2):sg(v,0)}
 function draw(w,h,dark){var hi=0,lo=0,R=w-(w>700?92:74),st,k,H='';c.s.forEach(function(s){s.y.forEach(function(v){hi=Math.max(hi,v);lo=Math.min(lo,v)})});var pd=(hi-lo)*.05;hi+=pd;if(lo<0)lo-=pd;
  var X=function(i){return 2+i/c.n*(R-2)},Y=function(v){return 10+(hi-v)/(hi-lo)*(h-38)};st=Math.pow(10,Math.floor(Math.log((hi-lo)/4)/Math.LN10));st=[1,2,2.5,5,10].map(function(m){return m*st}).filter(function(q){return (hi-lo)/q<=6})[0];
  var gr=dark?'#20234a':'#cbc6e8',tx=dark?'#fff':'#15162f';
  var E=c.s.map(function(s){var i=s.y.length-1;return {y:Y(s.y[i]),x:X(i),s:s,v:s.y[i],end:i===c.n}});
  for(k=Math.ceil(lo/st)*st;k<=hi;k+=st)H+='<line x1="0" x2="'+R+'" y1="'+Y(k).toFixed(1)+'" y2="'+Y(k).toFixed(1)+'" stroke="'+(Math.abs(k)<1e-9?(dark?'#6b6fa3':'#8f92b8'):gr)+'"/><text x="4" y="'+(Y(k)-5).toFixed(1)+'">'+(id==='cyc'?+k.toFixed(2):sg(k,0))+'</text>';
  for(k=0;k<=c.n;k+=w<560&&c.n>24?12:6)H+='<text x="'+X(k).toFixed(1)+'" y="'+(h-4)+'" text-anchor="'+(k?k===c.n?'end':'middle':'start')+'">'+(k?T(k+' 个月',k+(w>700?' months':' mo')):T('开始','Start'))+'</text>';
  c.s.forEach(function(s){H+='<path d="'+s.y.map(function(v,i){return (i?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)}).join('')+'" fill="none" stroke="'+col(s,dark)+'" stroke-width="'+s.w+'" stroke-linejoin="round"/>'});
  E.sort(function(a,b){return a.y-b.y});var pr=-99;E.forEach(function(e){H+='<circle cx="'+e.x.toFixed(1)+'" cy="'+e.y.toFixed(1)+'" r="'+(e.s.w>3?5:3.5)+'" fill="'+col(e.s,dark)+'"/>';if(!e.end&&e.s.w>3){H+='<text x="'+(e.x+9).toFixed(1)+'" y="'+(e.y+4).toFixed(1)+'" style="fill:'+tx+';font-weight:700">'+e.s.n+' '+fm(e.v)+'</text>';return}
   if(!e.end){H+='<text x="'+(e.x+8).toFixed(1)+'" y="'+(e.y-6).toFixed(1)+'">'+e.s.n+'</text>';return}var y=Math.max(e.y,pr+14);pr=y;H+='<text x="'+(R+8)+'" y="'+(y+4).toFixed(1)+'" style="fill:'+tx+'">'+e.s.n+' '+fm(e.v)+'</text>'});
  return {H:H,X:X,Y:Y,R:R}}
 function col(s,dark){var c=s.c;return dark?({'#53578a':'#53578a','#1b7da3':'#7cd6f0','#5a3fb0':'#a684e6','#ab3a86':'#e08bc6','#b5660c':'#f2b56b'}[c]||c):({'#fff':'#15162f','#7cd6f0':'#1b7da3','#8fb7e6':'#4a6fb8','#5fb3a8':'#1f7d72','#ff8f6b':'#c2502c','#e0697a':'#b3263c','#c9a84e':'#8a6b12','#f2b56b':'#b5660c'}[c]||c)}
 function go(){var w=el.clientWidth,h=el.clientHeight,p=draw(w,h,!lt);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.H+'<g></g>';var g=el.lastChild;
  el.onpointermove=function(e){var i=Math.max(0,Math.min(c.n,Math.round((e.clientX-el.getBoundingClientRect().left-2)/(p.R-2)*c.n))),L=c.s.filter(function(s){return s.y[i]!=null}).sort(function(a,b){return b.y[i]-a.y[i]});
   g.innerHTML='<line x1="'+p.X(i)+'" x2="'+p.X(i)+'" y1="0" y2="'+(h-24)+'" stroke="#8487b3"/>'+L.map(function(s){return '<circle cx="'+p.X(i)+'" cy="'+p.Y(s.y[i])+'" r="4" fill="'+col(s,!lt)+'"/>'}).join('');Z.tip(e,(i?T('第 '+i+' 个月','Month '+i):T('开始','Start'))+L.map(function(s){return '<br><b>'+fm(s.y[i])+'</b> '+s.n}).join(''))};
  el.onpointerleave=function(){g.innerHTML='';Z.tip()}}
 go();P.redraw.push(go);
 P.SH[id]=function(){var z=c.s.filter(function(s){return s.w>3})[0],L=c.s.map(function(s){return [s.n,col(s,1)]});return {sub:id==='cyc'?T('首次加息之后，利率累计提高多少个百分点','Points added since the first rise'):id==='hike'?T('首次加息之后，标普 500 的涨跌','S&P 500 after the first rise'):T('首次降息之后，标普 500 的涨跌','S&P 500 after the first cut'),num:z?[fm(z.y[z.y.length-1]),z.n+T(' 年这一轮',' cycle'),'#b3b6da',T('第 '+(z.y.length-1)+' 个月','month '+(z.y.length-1))]:null,legend:L,plot:function(w,wide){var h=wide?390:320;return {h:h,html:draw(w,h,true).H,cls:'sp'}}}}});

/* a slider that plays */
function player(n,sec,show,box,from){var b=$('rp'),r=$('rr'),run=0,t=n,last,seen=0;
 function set(x){t=x;show(x);r.value=x;r.style.setProperty('--v',x/n*100+'%')}
 function icon(){b.className=run?'on':'';b.setAttribute('aria-label',run?T('暂停','Pause'):T('播放','Play'))}
 function step(m){if(!run)return;var d=Math.min(200,m-(last||m));last=m;var x=t+d*n/(sec*1000);if(x>=n){set(n);run=0;icon();return}set(x);requestAnimationFrame(step)}
 function play(a){if(t>=n)set(a||0);run=1;last=0;icon();requestAnimationFrame(step)}
 b.onclick=function(){if(run){run=0;icon()}else play()};r.oninput=function(){run=0;icon();set(+r.value)};set(n);icon();
 if(!mono&&window.IntersectionObserver)new IntersectionObserver(function(e,o){if(e[0].isIntersecting&&!seen){seen=1;o.disconnect();setTimeout(function(){if(!run&&t>=n)play(from)},500)}},{threshold:.5}).observe(box);
 return {at:function(){return run?n:Math.round(t)}}}

/* the economy on a map of growth and inflation */
if($('clock'))(function(){var C=D.clock,el=$('clock'),n=C.p.length-1,X0=-8,X1=13,Y0=-2,Y1=15,G=C.g,I=C.c,CO={gl:'#a684e6',gh:'#f2b56b',sl:'#7cd6f0',sh:'#e08bc6'},cur=n;
 function k(i){var p=C.p[i];return (p[1]>=G?'g':'s')+(p[2]>=I?'h':'l')}
 function draw(w,h,x,big){var L=big?34:30,B=26,X=function(v){return L+(v-X0)/(X1-X0)*(w-L-6)},Y=function(v){return 6+(Y1-v)/(Y1-Y0)*(h-B-6)},H='',i,a=Math.floor(x),f=x-a,q=k(Math.min(n,Math.round(x)));
  [['sh',X0,G,I,Y1],['gh',G,X1,I,Y1],['sl',X0,G,Y0,I],['gl',G,X1,Y0,I]].forEach(function(z){var x0=X(z[1]),y0=Y(z[4]),ww=X(z[2])-x0,hh=Y(z[3])-y0,on=z[0]===q;H+='<rect x="'+x0.toFixed(1)+'" y="'+y0.toFixed(1)+'" width="'+ww.toFixed(1)+'" height="'+hh.toFixed(1)+'" fill="'+CO[z[0]]+'" opacity="'+(on?.26:.09)+'"/>';
   var up=z[3]===I,r=z[1]===G;H+='<text x="'+(r?x0+ww-8:x0+8).toFixed(1)+'" y="'+(up?y0+19:y0+hh-9).toFixed(1)+'" text-anchor="'+(r?'end':'start')+'" style="fill:'+(on?'#fff':'#b3b6da')+';font-weight:'+(on?700:500)+';font-family:inherit;font-size:'+(big?14:12)+'px">'+C.q[z[0]][0]+'</text>'});
  for(i=-5;i<=(w<520?5:10);i+=5)H+='<text x="'+X(i).toFixed(1)+'" y="'+(h-6)+'" text-anchor="middle">'+(i<0?'−'+-i:i)+'%</text>';for(i=0;i<=15;i+=5)if(i<15)H+='<text x="'+(L-6)+'" y="'+(Y(i)+4).toFixed(1)+'" text-anchor="end">'+i+'%</text>';
  H+='<text x="'+(w-8)+'" y="'+(h-6)+'" text-anchor="end">'+T('增长 →','growth →')+'</text><text x="'+(L-6)+'" y="'+(Y(15)+12).toFixed(1)+'" text-anchor="end">'+T('物价','prices').slice(0,Z.zh?2:6)+'</text>';
  for(i=0;i<=a;i++){var p=C.p[i];H+='<circle cx="'+X(p[1]).toFixed(1)+'" cy="'+Y(p[2]).toFixed(1)+'" r="2.4" fill="#8487b3" opacity=".45"/>'}
  var s=Math.max(0,a-7),d='',N1=C.p[Math.min(n,a+1)],hx=C.p[a][1]+(N1[1]-C.p[a][1])*f,hy=C.p[a][2]+(N1[2]-C.p[a][2])*f;for(i=s;i<=a;i++)d+=(i>s?'L':'M')+X(C.p[i][1]).toFixed(1)+' '+Y(C.p[i][2]).toFixed(1);d+='L'+X(hx).toFixed(1)+' '+Y(hy).toFixed(1);
  H+='<path d="'+d+'" fill="none" stroke="#fff" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" opacity=".85"/><circle cx="'+X(hx).toFixed(1)+'" cy="'+Y(hy).toFixed(1)+'" r="8" fill="'+CO[q]+'" stroke="#fff" stroke-width="2.5"/>';
  return {H:H,X:X,Y:Y,q:q}}
 function show(x){cur=x;var w=el.clientWidth,h=el.clientHeight,p=draw(w,h,x,w>620);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.H;var i=Math.min(n,Math.round(x)),c=C.p[i];$('rq').textContent=c[0];$('rt').textContent=T('增长 '+sg(c[1])+'，物价 '+sg(c[2]),'growth '+sg(c[1])+', prices '+sg(c[2]));
  [].forEach.call(document.querySelectorAll('.qd>div'),function(e){e.classList.toggle('on',e.dataset.q===p.q)})}
 var pl=player(n,26,show,el,Math.max(0,n-30));P.redraw.push(function(){show(cur)});
 el.onpointermove=function(e){var b=el.getBoundingClientRect(),w=b.width,h=b.height,p=draw(w,h,cur,w>620),m=300,z=-1;C.p.forEach(function(c,i){if(i>cur+.5)return;var a=p.X(c[1])-(e.clientX-b.left),d=p.Y(c[2])-(e.clientY-b.top);a=a*a+d*d;if(a<m){m=a;z=i}});if(z<0)Z.tip();else Z.tip(e,C.p[z][0]+'<br><b>'+sg(C.p[z][1])+'</b> '+T('增长','growth')+'<br><b>'+sg(C.p[z][2])+'</b> '+T('物价','prices'))};el.onpointerleave=function(){Z.tip()};
 P.SH.clock=function(){var i=pl.at(),c=C.p[i],q=k(i);return {num:[sg(c[1])+' / '+sg(c[2]),T('增长 / 物价','growth / prices'),CO[q],c[0]+T('，','. ')+C.q[q][0]],sub:T('横轴是实际 GDP 同比，纵轴是 CPI 同比。白线是最近两年','Real GDP growth across, inflation up. The white line is the last two years'),plot:function(w,wide){var h=wide?390:430;return {h:h,html:draw(w,h,i,w>620).H,cls:'sp'}}}}})();

/* the largest economies, year by year */
if($('race'))(function(){var O=D.race,n=O.y.length-1,box=$('race'),R={};[].forEach.call(box.children,function(e){R[e.dataset.k]=e});
 function at(i,x){var a=Math.floor(x),c=Math.min(a+1,n),p=O.v[i][a],q=O.v[i][c];return p==null?0:q==null?p:p+(q-p)*(x-a)}
 function show(x){var L=O.k.map(function(k,i){return [k,at(i,x)]}).sort(function(a,b){return b[1]-a[1]}),m=L[0][1];L.forEach(function(q,i){var e=R[q[0]];e.style.setProperty('--i',Math.min(i,10));e.classList.toggle('off',i>9);e.children[1].style.width=q[1]/m*100+'%';e.lastChild.textContent=P.F.tb(q[1])});
  var i=Math.round(x);$('rq').textContent=O.y[i];$('rt').textContent=T('全球 ','World ')+P.F.tb(O.w[i])}
 var pl=player(n,22,show,box,0);
 P.SH.race=function(){var x=pl.at(),L=O.k.map(function(k,i){return {n:O.n[i],y:O.v[i][x]||0,c:O.c[i]}}).sort(function(a,b){return b.y-a.y}).slice(0,10);L.forEach(function(q){q.v=q.y/L[0].y;q.t=P.F.tb(q.y);q.s=Z.fmt(q.y/O.w[x]*100,0)+'%'});
  return {num:[String(O.y[x]),T('全球 ','world ')+P.F.tb(O.w[x]),'#b3b6da',T('GDP，按当年美元','GDP in dollars of that year')],sub:T('小字是占全球的比例','Small figures are shares of the world'),plot:function(w,wide){return ZShare.rows(w,L,wide,{val:110,lab:170})}}}})();

/* countries: money created beyond output against inflation, both on a log scale */
if($('sc'))(function(){var el=$('sc'),L=D.sc,A=1,A2=.4,B=60,lg=Math.log;
 function draw(w,h,dark){var l=34,X=function(v){return l+(lg(Math.max(A,Math.min(B,v)))-lg(A))/(lg(B)-lg(A))*(w-l-10)},Y=function(v){return 8+(lg(B)-lg(Math.max(A2,Math.min(B,v))))/(lg(B)-lg(A2))*(h-40)},gr=dark?'#20234a':'#cbc6e8',tx=dark?'#fff':'#15162f',H='',t=[];
  [.5,1,2,5,10,20,50].forEach(function(v){H+='<line x1="'+l+'" x2="'+(w-10)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="'+gr+'"/><text x="'+(l-6)+'" y="'+(Y(v)+4)+'" text-anchor="end">'+v+'%</text>'+(v<A?'':'<text x="'+X(v)+'" y="'+(h-16)+'" text-anchor="middle">'+v+'%</text>')});
  H+='<line x1="'+X(A)+'" y1="'+Y(A)+'" x2="'+X(B)+'" y2="'+Y(B)+'" stroke="'+(dark?'#8487b3':'#6b6d98')+'" stroke-dasharray="5 4"/><text x="'+(w-10)+'" y="'+(h-2)+'" text-anchor="end">'+T('每年多印的钱（货币增长减实际增长）→','Excess money a year (money growth minus real growth) →')+'</text><text x="'+(l+4)+'" y="18">'+T('↑ 每年物价涨幅','↑ Inflation a year')+'</text>';
  L.forEach(function(c){var r=Math.max(3,Math.min(22,Math.sqrt(c[3])*.62)*Math.min(1,.35+w/1400));H+='<circle cx="'+X(c[1]).toFixed(1)+'" cy="'+Y(c[2]).toFixed(1)+'" r="'+r.toFixed(1)+'" fill="'+(c[6]?(dark?'#e08bc6':'#ab3a86'):(dark?'#a684e6':'#5a3fb0'))+'" opacity="'+(c[6]?.75:.32)+'"/>'});
  L.forEach(function(c){if(!c[6])return;var x=X(c[1]),y=Y(c[2]),r=Math.max(3,Math.min(22,Math.sqrt(c[3])*.62)*Math.min(1,.35+w/1400)),s=[[r+5,4,'start'],[-r-5,4,'end'],[0,-r-6,'middle'],[0,r+14,'middle']],i,j,ok,W=c[0].replace(/[^\x00-\x7f]/g,'aa').length*6.6;for(i=0;i<4;i++){var p=s[i],a=x+p[0]-(p[2]==='end'?W:p[2]==='middle'?W/2:0),b=y+p[1];ok=a>l&&a+W<w;for(j=0;j<t.length;j++)if(Math.abs(t[j][1]-b)<14&&a<t[j][0]+t[j][2]&&a+W>t[j][0])ok=0;if(ok)break}if(!ok)return;t.push([a,b,W]);H+='<text x="'+(x+p[0]).toFixed(1)+'" y="'+b.toFixed(1)+'" text-anchor="'+p[2]+'" style="fill:'+tx+';font-weight:600">'+c[0]+'</text>'});return {H:H,X:X,Y:Y}}
 function go(){var w=el.clientWidth,h=el.clientHeight,p=draw(w,h,false);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.H;
  el.onpointermove=function(e){var b=el.getBoundingClientRect(),m=500,z;L.forEach(function(c){var x=p.X(c[1])-e.clientX+b.left,y=p.Y(c[2])-e.clientY+b.top;x=x*x+y*y;if(x<m){m=x;z=c}});if(!z)Z.tip();else Z.tip(e,z[0]+'<br><b>'+z[4].toFixed(1)+'%</b> '+T('货币每年增长','money growth a year')+'<br><b>'+z[5].toFixed(1)+'%</b> '+T('实际 GDP 每年增长','real GDP growth a year')+'<br><b>'+z[2].toFixed(1)+'%</b> '+T('物价每年涨','inflation a year'))};el.onpointerleave=function(){Z.tip()}}
 go();P.redraw.push(go);P.SH.sc=function(){return {sub:T('2000 年以来的年平均。越靠近斜线，多印的钱越是变成了物价','Yearly averages since 2000. Near the line, extra money became inflation'),num:[String(L.length),T('个国家','countries'),'#b3b6da',''],plot:function(w,wide){var h=wide?390:430;return {h:h,html:draw(w,h,true).H,cls:'sp'}}}}})();

/* old money in today's dollars */
if($('ia'))(function(){var a=$('ia'),y=$('iy'),C=D.cpi,n=C.v.length-1,S;
 function m(v){return '$'+Z.fmt(v,v<100?2:0)}
 function go(){var q=Math.round(+y.value),v=+a.value;if(!(q>=C.y&&q<C.y+n&&v>0))return;var i=q-C.y,r=C.v[n]/C.v[i],yr=n-i;S={q:q,v:v,r:r,yr:yr};
  $('il').textContent=T(q+' 年的 '+m(v)+'，相当于现在的',m(v)+' in '+q+' is worth today');$('iv').textContent=m(v*r);$('ip').innerHTML=T('物价是当时的 <b>'+r.toFixed(r<10?1:0)+' 倍</b>，平均每年涨 <b>'+((Math.pow(r,1/yr)-1)*100).toFixed(1)+'%</b>。反过来，现在的 '+m(v)+' 只能买到当时 <b>'+m(v/r)+'</b> 的东西。','Prices are <b>'+r.toFixed(r<10?1:0)+' times</b> what they were, up <b>'+((Math.pow(r,1/yr)-1)*100).toFixed(1)+'%</b> a year. '+m(v)+' today buys what <b>'+m(v/r)+'</b> bought then.');
  var P0=[],k;for(k=0;k<8;k++)P0.push(Math.round(i+(n-i)*k/7));P0=P0.filter(function(x,j){return !j||x!==P0[j-1]});$('ib').style.gridTemplateColumns='repeat('+P0.length+',minmax(0,1fr))';$('ib').innerHTML=P0.map(function(x){return '<div class="ok"><b class="n">'+m(v*C.v[x]/C.v[i])+'</b><i style="height:'+Math.max(2,C.v[x]/C.v[n]*100).toFixed(1)+'px"></i><small>'+(C.y+x)+'</small></div>'}).join('');S.p=P0.map(function(x){return {n:String(C.y+x),s:'',v:C.v[x]/C.v[n],t:m(v*C.v[x]/C.v[i]),c:'#f2b56b'}})}
 a.oninput=y.oninput=go;go();
 P.SH.buy=function(){return {title:T(S.q+' 年的 '+m(S.v)+'，现在值多少',m(S.v)+' in '+S.q+', in today’s money'),num:[m(S.v*S.r),T('现在的钱','today'),'#f2b56b',''],sub:T('同样的东西，每一年要花多少钱','What the same goods cost each year'),plot:function(w,wide){return ZShare.rows(w,S.p,wide,{val:120,lab:90})}}}})();

/* where the debt ratio goes */
if($('d1'))(function(){var I=['d1','d2','d3','d4'],E={},S;I.forEach(function(i){E[i]=$(i)});
 function go(){var o={};I.forEach(function(i){var e=E[i];o[i]=+e.value;$(i+'v').textContent=i==='d1'?e.value+'%':(+e.value).toFixed(1).replace('-','−')+'%';e.style.setProperty('--v',(e.value-e.min)/(e.max-e.min)*100+'%')});
  var b=o.d1,L=[b],k,g=(1+o.d2/100)/(1+o.d3/100);for(k=1;k<=20;k++){b=Math.max(0,b*g+o.d4);L.push(b)}var st=o.d1*(1-g),mx=0,h='',J=[0,3,6,9,12,15,18,20];S={o:o,L:L,J:J};
  $('dv').textContent=Z.fmt(L[20],0)+'%';$('dp').innerHTML=(L[20]>o.d1*1.03?T('比例会一直上升。','The ratio keeps rising.'):L[20]<o.d1*.97?T('比例会下降。','The ratio falls.'):T('比例大致稳定。','The ratio holds.'))+T(' 要让它停在 '+o.d1+'%，不算利息的赤字要控制在 GDP 的 <b>'+st.toFixed(1).replace('-','−')+'%</b>'+(st<0?'，也就是要有盈余。':' 以内。'),' To hold it at '+o.d1+'%, the balance before interest must be '+(st<0?'a surplus of at least <b>'+(-st).toFixed(1)+'%</b> of GDP.':'a deficit of no more than <b>'+st.toFixed(1)+'%</b> of GDP.'));
  J.forEach(function(j){mx=Math.max(mx,L[j])});J.forEach(function(j){h+='<div class="ok"><b class="n">'+Z.fmt(L[j],0)+'%</b><i style="height:'+Math.max(2,L[j]/mx*100).toFixed(1)+'px"></i><small>'+(j?T('第 '+j+' 年','Year '+j):T('现在','Now'))+'</small></div>'});$('db').innerHTML=h}
 I.forEach(function(i){E[i].oninput=go});go();
 P.SH.sim=function(){var o=S.o,m=Math.max.apply(0,S.J.map(function(j){return S.L[j]}));return {num:[Z.fmt(S.L[20],0)+'%',T('二十年后债务占 GDP','debt against GDP in twenty years'),'#f2b56b',''],sub:T('利率 '+o.d2+'%，增长 '+o.d3+'%，不算利息的赤字 '+o.d4+'%','Interest '+o.d2+'%, growth '+o.d3+'%, deficit before interest '+o.d4+'%'),disc:T('假设由使用者设定，不是预测','Assumptions set by the user, not a forecast'),plot:function(w,wide){return ZShare.rows(w,S.J.map(function(j){return {n:j?T('第 '+j+' 年','Year '+j):T('现在','Now'),s:'',v:S.L[j]/m,t:Z.fmt(S.L[j],0)+'%',c:'#f2b56b'}}),wide,{val:80,lab:110})}}}})();
/* share pictures: when the figure is long, its label goes to the line below instead of being cut */
function wd(t,l,c){return String(t).split('').reduce(function(a,x){return a+(x===' '?l/2:x>'\u2fff'?c:l)},0)}
Object.keys(P.SH).forEach(function(k){var f=P.SH[k];P.SH[k]=function(){var r=f(),n=r&&r.num;if(n&&n[1]&&wd(n[0],26,45)+wd(n[1],9.8,18)>345)r.num=[n[0],'',n[2],n[1]+(n[3]?T('，',', ')+n[3]:'')];return r}});
P.wire()})(Z.P);
