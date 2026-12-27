/* The power section (scripts/gen_industry_power.py): the US maps, the world map, the scatter and the calculator.
   Plain charts are data drawn by plot.js. Map shapes are on a 960 by 600 sheet (scripts/build_power_map.py). */
(function(P){var $=Z.$,T=Z.T,W0=960,H0=600,PINK='#ff7fc8',BASE='#191b38',EDGE='#383b6b',geo,LATE={},OFF={FL:24,LA:-14,MI:12,ID:-4,CA:-6};
/* the maps' headings get their share button at once, the figures when the shapes are here */
['map','ps','ms','ds','wm'].forEach(function(k){P.SH[k]=function(){return LATE[k]?LATE[k]():{sub:T('地图还在加载，请过几秒再点。','The map is still loading. Please try again in a few seconds.'),plot:function(){return {h:10,html:''}}}}});
function get(u){return fetch(u).then(function(r){if(!r.ok)throw 0;return r.json()})}
function sorry(el){return function(){if(el)el.innerHTML='<p class="sub">'+T('地图没有加载出来，请刷新页面。','The map did not load. Please refresh the page.')+'</p>'}}
function rgb(h){return [1,3,5].map(function(i){return parseInt(h.substr(i,2),16)})}
function mix(a,b,t){a=rgb(a);b=rgb(b);t=Math.max(0,Math.min(1,t));return 'rgb('+a.map(function(v,i){return Math.round(v+(b[i]-v)*t)}).join(',')+')'}
/* dark to bright through one middle colour */
var LO='#23265a',MI='#a34a8c',HI='#f9c56d';
function ramp3(t){t=Math.max(0,Math.min(1,t));return [t<.5?mix(LO,MI,t*2):mix(MI,HI,t*2-1),t>.72]}
function gw(m){return m>=1000?(m/1000).toFixed(1)+' GW':Z.fmt(m,0)+' MW'}
function scale(d,k,dx,dy){var i=0;return d.replace(/-?[\d.]+/g,function(n){return (i++%2?+n*k+(dy||0):+n*k+(dx||0)).toFixed(1)})}
function box(d){var n=d.match(/-?[\d.]+/g).map(Number),x=[],y=[];n.forEach(function(v,i){(i%2?y:x).push(v)});return [Math.max.apply(0,x)-Math.min.apply(0,x),Math.max.apply(0,y)-Math.min.apply(0,y)]}
function shift(h,dx,dy){return h.replace(/ x="([-\d.]+)"/g,function(_,v){return ' x="'+(+v+dx)+'"'}).replace(/ y="([-\d.]+)"/g,function(_,v){return ' y="'+(+v+dy)+'"'})}
function dot(x,y,r,c,o,s){return '<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+r.toFixed(1)+'" fill="'+c+'" fill-opacity="'+o+'"'+(s?' stroke="'+s+'" stroke-width="1"':'')+'/>'}
/* states filled by a number: v(state) or null; ramp(value) gives [colour, dark text?]; lab(value) what is written inside */
function states(k,v,ramp,lab){var a='',b='';Object.keys(geo.states).forEach(function(s){var g=geo.states[s],x=v(s),r=x==null?[BASE]:ramp(x),z=g.b||(g.b=box(g[0]));
  a+='<path d="'+(k===1?g[0]:scale(g[0],k))+'" data-k="'+s+'" fill="'+r[0]+'" stroke="#0c0d20" stroke-width="'+(k<.6?.6:1)+'"/>';
  var t=x==null||!lab||/MD|DE|DC|RI|NJ/.test(s)?'':lab(x,s);if(!t)return;var f=k>.75?12:10,w=t.length*f*.6;if(z[0]*k<w+8||z[1]*k<f+8)return;
  b+='<text x="'+((g[1][0]+(OFF[s]||0))*k).toFixed(1)+'" y="'+(g[1][1]*k+f*.36).toFixed(1)+'" text-anchor="middle" style="font:600 '+f+'px var(--num);fill:'+(r[1]?'#15162f':'#f0f1ff')+'">'+t+'</text>'});return a+b}
/* a map in the page, redrawn at the width it has */
function draw(el,html,tip){function go(){var w=el.clientWidth,k=w/W0;el.innerHTML='<svg viewBox="0 0 '+w+' '+(H0*k).toFixed(0)+'" height="'+(H0*k).toFixed(0)+'" role="img">'+html(k)+'</svg>'}
 el.onpointermove=function(e){var t=e.target.closest('[data-k],[data-d]');Z.tip(e,t?tip(t.dataset):'')};el.onpointerleave=function(){Z.tip()};if(!el.dataset.on){el.dataset.on=1;P.redraw.push(function(){el.go()})}el.go=go;go()}
/* the picture: the map with a ranking under it, or beside it when sideways */
function pic(html,rows,o){return function(w,wide){var mw=wide?590:w,k=mw/W0,m=html(k),h=H0*k,r;if(!rows)return {h:h,html:m,cls:'sp'};r=ZShare.rows(wide?w-mw-34:w,rows.slice(0,wide?7:6),false,o);
  return wide?{h:Math.max(h,r.h),html:m+shift(r.html,mw+34,0),cls:'sp'}:{h:h+18+r.h,html:m+shift(r.html,0,h+18),cls:'sp'}}}
function key(el,lo,hi,c0,c1,mid){el.innerHTML='<span>'+lo+'</span><i style="background:linear-gradient(90deg,'+c0+','+(mid?mid+',':'')+c1+')"></i><span>'+hi+'</span>'}
function nm(s){return D.nm[s]||s}

/* ---------- overview: plants and data centres, played through time */
if($('mv'))(function(){var cv=$('mv'),c=cv.getContext('2d'),back=document.createElement('canvas'),PL=[],on=[1,1,1,1,1,1,1],dc=1,v=D.i,k=1,q=1,run=0,seen=0,shape={},US=D.dc.filter(function(d){return d[0]!==false}),auto=0;
 function mw(d,t){if(t===D.i)return d[8];var a=Math.floor(t),b=Math.min(a+1,d[7].length-1),x=a===D.i?d[8]:d[7][a],y=b===D.i?d[8]:d[7][b];return x+(y-x)*(t-a)}
 function R(m){return Math.sqrt(m)*.5*Math.max(k,.5)}
 function size(){var w=cv.clientWidth;k=w/W0;q=Math.min(2,devicePixelRatio||1);cv.style.height=w*H0/W0+'px';[cv,back].forEach(function(x){x.width=Math.round(w*q);x.height=Math.round(w*H0/W0*q)});base()}
 function base(){var b=back.getContext('2d');b.setTransform(1,0,0,1,0,0);b.clearRect(0,0,back.width,back.height);b.setTransform(q*k,0,0,q*k,0,0);
  Object.keys(shape).forEach(function(s){b.fillStyle=BASE;b.fill(shape[s]);b.strokeStyle=EDGE;b.lineWidth=.8/Math.max(k,.5);b.stroke(shape[s])});
  b.setTransform(q,0,0,q,0,0);PL.forEach(function(p){if(!on[p[3]])return;b.globalAlpha=.78;b.fillStyle=D.fuel[p[3]][1];b.beginPath();b.arc(p[0]*k,p[1]*k,Math.max(.8,Math.sqrt(p[2])*.085*Math.max(k,.45)),0,7);b.fill()});b.globalAlpha=1;paint(performance.now())}
 function paint(t){c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,cv.width,cv.height);c.drawImage(back,0,0);c.setTransform(q,0,0,q,0,0);if(!dc)return;
  US.forEach(function(d,i){var m=mw(d,v),r,p;if(m<1)return;r=Math.max(2,R(m));p=Z.still?.35:((t/2600+i*.137)%1);c.beginPath();c.arc(d[0]*k,d[1]*k,r,0,7);c.fillStyle='rgba(255,127,200,.4)';c.fill();c.strokeStyle='#ffd3ec';c.lineWidth=1;c.stroke();
   c.beginPath();c.arc(d[0]*k,d[1]*k,r+p*12*Math.max(k,.5),0,7);c.strokeStyle='rgba(255,127,200,'+(.6*(1-p)).toFixed(2)+')';c.lineWidth=1.4;c.stroke()})}
 function say(){var i=Math.round(v),t=US.reduce(function(a,d){return a+mw(d,v)},0),y=D.q[i].slice(0,4),n=Math.ceil(+D.q[i].slice(5,7)/3);$('hg').textContent=(t/1000).toFixed(1)+' GW';
  $('hq').innerHTML=(i===D.i?T('现在','Now'):T(y+' 年第 '+n+' 季度','Q'+n+' '+y))+(i>D.i?'<em>'+T('计划','planned')+'</em>':'');$('yr').value=i;$('yr').style.setProperty('--v',v/(D.q.length-1)*100+'%')}
 var last=0;function tick(t){if(!seen){last=0;return}if(run){v+=Math.min(60,last?t-last:16)/1000*3.1;if(auto&&v>=D.i){v=D.i;stop()}else if(v>=D.q.length-1){v=D.q.length-1;stop()}say()}last=t;paint(t);if(!Z.still||run)requestAnimationFrame(tick);else last=0}
 function stop(){run=auto=0;$('pl').classList.remove('on');$('pl').setAttribute('aria-label',T('播放','Play'))}
 function play(){run=1;$('pl').classList.add('on');$('pl').setAttribute('aria-label',T('暂停','Pause'));if(Z.still){last=0;requestAnimationFrame(tick)}}
 $('pl').onclick=function(){if(run)return stop();if(v>=D.q.length-1)v=0;play()};
 $('yr').oninput=function(){stop();v=+this.value;say();paint(performance.now())};
 $('fc').onclick=function(e){var b=e.target.closest('button'),f,n;if(!b)return;f=b.dataset.f;if(f==='d')dc=dc?0:1;else if(f==='a'){n=on.some(function(x){return x})?0:1;on=on.map(function(){return n})}else on[+f]=on[+f]?0:1;
  [].forEach.call(this.children,function(x){var k=x.dataset.f;if(k==='a')x.textContent=on.some(function(v){return v})?T('全部关闭','Hide all'):T('全部打开','Show all');else{k=!!(k==='d'?dc:on[+k]);x.classList.toggle('on',k);x.setAttribute('aria-pressed',k)}});base()};
 cv.onpointermove=function(e){var b=cv.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,h=null,z=1e9;
  if(dc)US.forEach(function(d){var m=mw(d,v),g=Math.hypot(d[0]*k-x,d[1]*k-y);if(m>=1&&g<Math.max(7,R(m))&&g<z){z=g;h='<b>'+d[4]+'</b><br>'+d[5]+(d[6]?T('，使用方 ',', used by ')+d[6]:'')+'<br><b>'+gw(m)+'</b>'+(v>D.i?T(' 计划',' planned'):'')}});
  if(!h){z=9;PL.forEach(function(p){if(!on[p[3]])return;var g=Math.hypot(p[0]*k-x,p[1]*k-y);if(g<z){z=g;h='<b>'+p[4]+'</b><br>'+nm(p[5])+T('，',', ')+D.fuel[p[3]][0]+'<br><b>'+gw(p[2])+'</b>'}})}
  if(!h){c.setTransform(1,0,0,1,0,0);Object.keys(shape).some(function(s){if(!c.isPointInPath(shape[s],x/k,y/k))return false;var m=geo.mix[s],o=m.slice(1).map(function(a,i){return [a,i]}).sort(function(a,b){return b[0]-a[0]}).slice(0,3);h='<b>'+nm(s)+'</b><br>'+T('一年发电 ','Generates ')+P.F.tw(m[0])+T('',' a year')+o.map(function(a){return '<br>'+D.fuel[a[1]][0]+' <b>'+a[0].toFixed(0)+'%</b>'}).join('');return true})}
  Z.tip(e,h||'')};cv.onpointerleave=function(){Z.tip()};
 Promise.all([get(D.st),get(D.pl)]).then(function(a){geo=a[0];PL=a[1];Object.keys(geo.states).forEach(function(s){shape[s]=new Path2D(geo.states[s][0])});size();P.redraw.push(size);LATE.map=shot;if(!Z.still){v=0;auto=1;play()}say();
  new IntersectionObserver(function(es){var s=es[0].isIntersecting;if(s&&!seen){seen=1;requestAnimationFrame(tick)}else if(!s)seen=0}).observe(cv)},sorry($('mv').parentNode));
 function shot(){var i=Math.round(v),t=US.reduce(function(a,d){return a+mw(d,i)},0),L=D.fuel.filter(function(_,j){return on[j]}).map(function(f){return [f[0],f[1]]});if(dc)L.unshift([T('AI 数据中心','AI data centres'),PINK]);
  return {num:[(t/1000).toFixed(1)+' GW',i>D.i?T('计划','planned'):'','#b3b6da',T('大型 AI 数据中心，','Large AI data centres, ')+(i===D.i?T('现在','now'):D.q[i].slice(0,7))],sub:T('点的大小代表功率，电厂只画 100 MW 以上的','Dots are sized by power; plants above 100 MW'),legend:L,plot:function(w){var s=w/W0,h=states(s,function(){return null});
   PL.forEach(function(p){if(on[p[3]])h+=dot(p[0]*s,p[1]*s,Math.max(.7,Math.sqrt(p[2])*.085*Math.max(s,.45)),D.fuel[p[3]][1],.8)});if(dc)US.forEach(function(d){var m=mw(d,i);if(m>=1)h+=dot(d[0]*s,d[1]*s,Math.max(2,Math.sqrt(m)*.5*Math.max(s,.5)),PINK,.4,'#ffd3ec')});return {h:H0*s,html:h,cls:'sp'}}}}})();

/* ---------- prices by state */
if($('pm'))get(D.st).then(function(g){geo=g;var m='0',N={0:T('居民电价','Household price'),2:T('商业电价','Commercial price'),4:T('工业电价','Industrial price'),yoy:T('居民电价一年涨跌','Household price, change in a year')},K=Object.keys(D.pr).filter(function(s){return s!=='US'});
 function val(s){return D.pr[s]&&D.pr[s][m==='yoy'?8:+m]}
 function lim(){var a=K.map(val).sort(function(x,y){return x-y});return [a[2],a[a.length-4]]}
 function ramp(x){var l=lim(),t;if(m==='yoy'){t=Math.max(-1,Math.min(1,x/Math.max(l[1],-l[0])));return t<0?[mix('#2c2f5c','#7cd6f0',-t),-t>.6]:[t<.5?mix('#2c2f5c','#a4555f',t*2):mix('#a4555f','#f9c56d',t*2-1),t>.75]}t=(x-l[0])/(l[1]-l[0]);return ramp3(t)}
 function lab(x){return m==='yoy'?(Math.abs(x)<.5?'':x>0?'+':'−')+Math.abs(x).toFixed(0)+'%':x.toFixed(m==='4'?1:0)}
 function html(k){return states(k,val,ramp,lab)}
 function show(){var l=lim();draw($('pm'),html,function(d){var p=D.pr[d.k];return p?'<b>'+nm(d.k)+'</b><br>'+T('居民 ','Homes ')+'<b>'+p[0].toFixed(1)+'¢</b> '+Z.pc(p[8],1)+T(' 一年',' in a year')+'<br>'+T('商业 ','Commercial ')+'<b>'+p[2].toFixed(1)+'¢</b><br>'+T('工业 ','Industrial ')+'<b>'+p[4].toFixed(1)+'¢</b>':''});
  if(m==='yoy'){var z=Math.max(l[1],-l[0]);key($('pk'),'−'+z.toFixed(0)+'%','+'+z.toFixed(0)+'%','#7cd6f0','#f9c56d','#2c2f5c,#a4555f')}else key($('pk'),l[0].toFixed(0)+'¢',l[1].toFixed(0)+'¢'+T(' 以上',' or more'),LO,HI,MI)}
 Z.seg($('ps'),function(v){m=v;show()});show();
 LATE.ps=function(){var u=val('US'),o=K.slice().sort(function(a,b){return val(b)-val(a)}),mx=Math.abs(val(o[0])),f=function(x){return m==='yoy'?Z.pc(x,1):x.toFixed(1)+'¢'};
  return {title:T('美国各州','US states: ')+N[m].replace(/^H/,T('H','h')).replace(/^C/,'c').replace(/^I/,'i'),num:[f(u),T('全国','US average'),'#b3b6da',D.pm],sub:m==='yoy'?T('和去年同月比','Against the same month last year'):T('美分一度','Cents a kWh'),plot:pic(html,[{head:m==='yoy'?T('涨得最快','Fastest risers'):T('最贵的州','Dearest')}].concat(o.slice(0,6).map(function(s){return {n:nm(s),v:Math.max(0,val(s)/mx),t:f(val(s)),c:P.col.a}})))}}},sorry($('pm')));

/* ---------- what each state runs on */
if($('mm'))get(D.st).then(function(g){geo=g;var f=0;
 /* the fuel's own colour, nearly black */
 function dk(i){return '#'+rgb(D.fuel[i][1]).map(function(v){return ('0'+Math.round(v*.17+10).toString(16)).slice(-2)}).join('')}
 function val(s){return geo.mix[s]&&geo.mix[s][f+1]}
 function top(){return Math.max(30,Math.min(100,Object.keys(geo.mix).map(val).sort(function(a,b){return b-a})[2]))}
 function ramp(x){var t=Math.pow(x/top(),.8);return [mix(dk(f),D.fuel[f][1],t),t>.6]}
 function html(k){return states(k,val,ramp,function(x){return x<1?'':x.toFixed(0)+'%'})}
 function show(){draw($('mm'),html,function(d){var m=geo.mix[d.k];return '<b>'+nm(d.k)+'</b> '+P.F.tw(m[0])+m.slice(1).map(function(a,i){return [a,i]}).filter(function(a){return a[0]>=1}).sort(function(a,b){return b[0]-a[0]}).map(function(a){return '<br>'+D.fuel[a[1]][0]+' <b>'+a[0].toFixed(0)+'%</b>'}).join('')});key($('mk'),'0%',top().toFixed(0)+'%',dk(f),D.fuel[f][1])}
 Z.seg($('ms'),function(v){f=+v;show()});show();
 LATE.ms=function(){var o=Object.keys(geo.mix).sort(function(a,b){return val(b)-val(a)});return {title:T('美国各州'+D.fuel[f][0]+'发电占比',D.fuel[f][0]+' in each state’s power'),sub:T('占当地发电量的比例，'+geo.year+' 年','Share of the state’s generation, '+geo.year),plot:pic(html,[{head:T('占比最高','Highest share')}].concat(o.slice(0,6).map(function(s){return {n:nm(s),v:val(s)/100,t:val(s).toFixed(0)+'%',c:D.fuel[f][1]}})))}}},sorry($('mm')));

/* ---------- where the data centres are */
if($('dm'))get(D.st).then(function(g){geo=g;var y=0,US=D.dc.map(function(d,i){return [d,i]}).filter(function(a){return a[0][0]!==false});
 function cap(s){return D.cap[s]&&D.cap[s][y]}
 function mw(d){return y?d[7][D.i28]:d[8]}
 function ramp(x){return [mix('#1d1f40','#8a6bd8',Math.sqrt(x/14000))]}
 function html(k){var h=states(k,cap,ramp);US.slice().sort(function(a,b){return mw(b[0])-mw(a[0])}).forEach(function(a){var d=a[0],m=mw(d);if(m>=1)h+=dot(d[0]*k,d[1]*k,Math.max(2.5,Math.sqrt(m)*.5*Math.max(k,.5)),PINK,.45,'#ffd3ec').replace('<circle','<circle data-d="'+a[1]+'"')});return h}
 function show(){draw($('dm'),html,function(t){if(t.d){var d=D.dc[+t.d];return '<b>'+d[4]+'</b><br>'+d[5]+(d[6]?T('，使用方 ',', used by ')+d[6]:'')+'<br>'+T('现在 ','Now ')+'<b>'+(d[8]?gw(d[8]):T('在建','building'))+'</b><br>'+T('2028 年底 ','End of 2028 ')+'<b>'+gw(d[7][D.i28])+'</b>'}
   var c=D.cap[t.k];return '<b>'+nm(t.k)+'</b>'+(c?'<br>'+T('全部数据中心','All data centres')+'<br>'+T('2024 年 ','2024 ')+'<b>'+gw(c[0])+'</b><br>'+T('2030 年预计 ','2030 forecast ')+'<b>'+gw(c[1])+'</b>':'')});
  key($('dk'),'0',T('14 GW 以上','14 GW or more'),'#1d1f40','#8a6bd8');$('dk').insertAdjacentHTML('beforeend','<em><i></i>'+T('AI 数据中心','AI data centre')+'</em>')}
 Z.seg($('ds'),function(v){y=+v;show()});show();
 LATE.ds=function(){var o=US.map(function(a){return a[0]}).sort(function(a,b){return mw(b)-mw(a)}),t=o.reduce(function(s,d){return s+mw(d)},0);return {title:T('美国 AI 数据中心都建在哪','Where America’s AI data centres are'),num:[gw(t),y?T('计划','planned'):'','#b3b6da',y?T('2028 年底','end of 2028'):D.day],sub:T('圆圈面积代表功率，底色是全州所有数据中心的容量','Circles by power; shading is all data-centre capacity in the state'),plot:pic(html,[{head:T('最大的几座','The largest')}].concat(o.slice(0,6).map(function(d){return {n:d[4],v:mw(d)/mw(o[0]),t:gw(mw(d)),c:PINK}})))}}},sorry($('dm')));
if($('wm'))get('/data/globe_dots.json').then(function(L){var el=$('wm'),A=D.dc.map(function(d,i){return [d,i]});L=L.filter(function(p){return p[1]>-56&&p[1]<76});
 function X(l,w){return ((l+170+360)%360)/360*w}function Y(a,w){return (77-a)/360*w}
 function html(w){var s=Math.max(1.1,w/520),h='<path fill="#4f5390" d="'+L.map(function(p){return 'M'+X(p[0],w).toFixed(1)+' '+Y(p[1],w).toFixed(1)+'h'+s.toFixed(1)+'v'+s.toFixed(1)+'h-'+s.toFixed(1)+'z'}).join('')+'"/>';
  A.slice().sort(function(a,b){return b[0][8]-a[0][8]}).forEach(function(a){var d=a[0];if(!d[8]&&!d[7][D.i28])return;var us=d[0]!==false;h+=dot(X(d[3],w),Y(d[2],w),Math.max(2.5,Math.sqrt(d[8])*.32*Math.max(.55,w/1100)),us?'#8487b3':PINK,us?.3:.6,us?'#53578a':'#ffd3ec').replace('<circle','<circle data-d="'+a[1]+'"')});return h}
 function go(){var w=el.clientWidth,h=w*133/360;el.innerHTML='<svg viewBox="0 0 '+w+' '+h.toFixed(0)+'" height="'+h.toFixed(0)+'" role="img">'+html(w)+'</svg>'}
 el.onpointermove=function(e){var t=e.target.closest('[data-d]'),d=t&&D.dc[+t.dataset.d];Z.tip(e,d?'<b>'+d[4]+'</b><br>'+d[5]+(d[6]?T('，使用方 ',', used by ')+d[6]:'')+'<br><b>'+(d[8]?gw(d[8]):T('在建','building'))+'</b>':'')};el.onpointerleave=function(){Z.tip()};go();P.redraw.push(go);
 LATE.wm=function(){var o=D.dc.filter(function(d){return d[0]===false&&d[8]}).sort(function(a,b){return b[8]-a[8]});return {title:T('美国以外的 AI 数据中心','AI data centres outside the US'),sub:T('粉色是美国以外，灰色是美国，圆圈面积代表功率','Pink outside the US, grey in the US; circles by power'),plot:function(w,wide){var r=ZShare.rows(w,o.slice(0,6).map(function(d){return {n:d[4],s:d[5],v:d[8]/o[0][8],t:gw(d[8]),c:PINK}}),wide,{val:100,lab:260}),h=w*133/360;return {h:h+20+r.h,html:html(w)+shift(r.html,0,h+20),cls:'sp'}}}}},sorry($('wm')));

/* ---------- data-centre share against price rises */
if($('sc'))(function(){var el=$('sc'),S=D.sc;
 function fig(w,h){var L=44,B=44,ys=S.map(function(d){return d[3]}),lo=Math.floor(Math.min.apply(0,ys)/5)*5,hi=Math.ceil(Math.max.apply(0,ys)/5)*5,X=function(v){return L+10+Math.sqrt(v/27)*(w-L-30)},Y=function(v){return 8+(hi-v)/(hi-lo)*(h-B-8)},H='',v,used=[];
  for(v=lo;v<=hi;v+=5)H+='<line x1="'+L+'" x2="'+w+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="'+(v?'#20234a':'#53578a')+'"/><text x="'+(L-8)+'" y="'+(Y(v)+4)+'" text-anchor="end">'+(v>0?'+':v<0?'−':'')+Math.abs(v)+'%</text>';
  [0,1,5,10,20].forEach(function(v){H+='<text x="'+X(v)+'" y="'+(h-24)+'" text-anchor="middle">'+v+'%</text>'});H+='<text x="'+w+'" y="'+(h-5)+'" text-anchor="end">'+T('数据中心占全州用电','Data centres’ share of state electricity')+' →</text>';
  S.slice().sort(function(a,b){return b[2]-a[2]}).forEach(function(d){var x=X(d[2]),y=Y(d[3]),b=d[2]>=5;H+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+(b?6.5:5)+'" fill="'+(b?PINK:'#8487b3')+'" fill-opacity=".8"/>';
   if((b||d[3]>10||d[3]<-1)&&!used.some(function(u){return Math.abs(u[0]-x)<(w>600?70:44)&&Math.abs(u[1]-y)<14})){used.push([x,y]);var e=x>w-70;H+='<text x="'+(e?x-10:x+10).toFixed(1)+'" y="'+(y+4).toFixed(1)+'"'+(e?' text-anchor="end"':'')+' style="fill:#f0f1ff">'+(w>600?d[1]:d[0])+'</text>'}});return {html:H,X:X,Y:Y}}
 function go(){var w=el.clientWidth,h=el.clientHeight,p=fig(w,h);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html;el.onpointermove=function(e){var b=el.getBoundingClientRect(),z=22,t='';S.forEach(function(d){var g=Math.hypot(p.X(d[2])-e.clientX+b.left,p.Y(d[3])-e.clientY+b.top);if(g<z){z=g;t='<b>'+d[1]+'</b><br>'+T('数据中心占用电约 ','Data centres take about ')+'<b>'+d[2]+'%</b><br>'+T('居民电价今年 ','Household price this year ')+'<b>'+Z.pc(d[3],1)+'</b>'}});Z.tip(e,t)};el.onpointerleave=function(){Z.tip()}}
 go();P.redraw.push(go);P.SH.sc=function(){return {sub:T('每个点是一个州。竖轴是今年居民电价涨幅，粉色是数据中心占 5% 以上','Each dot is a state. Vertical: household price rise this year. Pink: data centres take 5% or more'),plot:function(w,wide){var h=wide?380:330;return {h:h,html:fig(w,h).html,cls:'sp'}}}}})();

/* ---------- what one data centre takes */
if($('cr'))(function(){var a=$('cm'),b=$('cu'),s=$('cs'),O;
 function run(){var m=10*Math.pow(500,a.value/100),st=Math.pow(10,Math.floor(Math.log(m)/Math.LN10))/(m<200?1:2);m=Math.round(m/st)*st;var u=+b.value,t=m*u/100*8.76/1000,z=s.value,c=t*D.ind[z]*10;
  a.style.setProperty('--v',a.value+'%');b.style.setProperty('--v',(u-30)/70*100+'%');$('cmv').textContent=gw(m);$('cuv').textContent=u+'%';
  var tw=Z.zh?(t*10).toFixed(t<1?1:0)+' 亿度':t.toFixed(t<10?1:0)+' TWh',hm=t*1e9/10500,sh=t/D.use[z]*100;
  O=[[T('一年用电','Electricity a year'),tw,''],[T('相当于','The same as'),Z.zh?Z.fmt(hm/1e4,0)+' 万户':hm>=1e6?(hm/1e6).toFixed(1)+'M homes':Z.fmt(Math.round(hm/1e3)*1e3,0)+' homes',T('美国家庭一年的用电','average US household use')],
   [T('占'+nm(z)+'全州用电','Share of '+nm(z)+'’s use'),(sh<1?sh.toFixed(2):sh.toFixed(1))+'%',T('按 2024 年用电量算','of what the state used in 2024')],[T('一年电费','Power bill a year'),Z.zh?(c/100).toFixed(c<1000?2:1)+' 亿美元':c>=1000?'$'+(c/1000).toFixed(1)+'B':'$'+Z.fmt(c,0)+'M',T('按当地工业电价 '+D.ind[z].toFixed(1)+' 美分','at the state’s industrial price of '+D.ind[z].toFixed(1)+'¢')],
   [T('全用光伏要装','All solar would need'),gw(m*u/D.cf[5]),T('还要配电池才能过夜','plus batteries for the night')],[T('全用核电要装','All nuclear would need'),gw(m*u/D.cf[2]),T('一台大机组约 1.1 GW','a large reactor is about 1.1 GW')]];
  O.t=gw(m)+T('，负荷 ',', load ')+u+T('%，',' %, ').replace(' %','%')+nm(z);$('cr').innerHTML=O.map(function(o){return '<div><small>'+o[0]+'</small><b>'+o[1]+'</b><p>'+o[2]+'</p></div>'}).join('')}
 a.oninput=b.oninput=s.onchange=run;run();
 P.SH.cal=function(){return {title:T('一座数据中心要多少电','What one data centre takes'),sub:O.t,plot:function(w,wide){var n=wide?3:2,g=w/n,h='';O.forEach(function(o,i){var x=i%n*g,y=Math.floor(i/n)*(wide?116:98);h+=ZShare.rect(x,y,g-18,1,'#383b6b')+ZShare.text(x,y+24,o[0],12,400,'#8487b3')+ZShare.text(x,y+(wide?58:52),o[1],wide?28:22,700,'#f0f1ff')+ZShare.text(x,y+(wide?80:71),o[2],wide?12:10.5,400,'#b3b6da')});return {h:Math.ceil(6/n)*(wide?116:98)-22,html:h}}}}})();

/* bars split by fuel: names on hover, and their pictures */
[].forEach.call(document.querySelectorAll('.fs'),function(e){e.onpointermove=function(v){var u=v.target.closest('u');Z.tip(v,u?'<b>'+u.closest('div').firstChild.firstChild.textContent+'</b><br>'+u.dataset.t:'')};e.onpointerleave=function(){Z.tip()}});
Object.keys(D.stk||{}).forEach(function(id){P.SH[id]=function(){return {sub:D.stt[id],legend:D.fuel.map(function(f){return [f[0],f[1]]}),plot:function(w,wide){var y=0,h='',L=wide?120:0,V=wide?120:0,st=wide?36:44,b=wide?18:12;D.stk[id].forEach(function(r){var x=L,W=w-L-V;h+=ZShare.text(0,y+(wide?15:12),r[0],wide?15:13,700,'#f0f1ff')+ZShare.text(w,y+(wide?15:12),r[2],wide?14:12.5,600,'#b3b6da','end');r[1].forEach(function(v,i){var z=W*v/100;if(z<.6)return;h+=ZShare.rect(x,y+(wide?2:19),z-(z>3?1:0),b,D.fuel[i][1]);if(z>28)h+=ZShare.text(x+z/2,y+(wide?15.5:28.5),v.toFixed(0),wide?11:9,700,'#15162f','middle');x+=z});y+=st});return {h:y-10,html:h}}}}});
P.wire()})(Z.P);
