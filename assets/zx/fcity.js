/* /calculator/fire-cities/. D.c: cities with nine scores f (0 to 1, in the order of D.d), two-bedroom rent, monthly budget b
   for two (US dollars), monthly highs, comfortable (cd), hot (h) and frost (z) days; D.p: preset weights; D.g: land dots. */
(function(Z,K){var $=Z.$,T=Z.T,tx=K.tx,ln=K.ln,bx=K.bx,C=null,sel=null,pc=null,IDS=D.d.map(function(d){return d[0]}),NOW=['#f0f1ff','#b3b6da','#2b2e58',K.VIO,K.BLU,K.SKY],LT=['#15162f','#4b4d78','#c6c1e6','#7a4fd0','#1f86a8','#15162f'];
function rate(){return K.sym()==='¥'&&Z.zh?D.fx:1}
function M(usd){return K.M(usd*rate())}
function need(c){return c.b*12/C.wr}
function ev(n,o){if(window.gtag)gtag('event',n,o)}
function by(i){return D.c.filter(function(c){return c.i===i})[0]}

function render(){var W=IDS.map(K.num),t=W.reduce(function(a,b){return a+b},0),cu=K.sym(),m=K.num('m');
 if(pc&&pc!==cu){m=m*(cu==='¥'?D.fx:1/D.fx);var q=Math.pow(10,Math.max(0,Math.floor(Math.log(m||1)/Math.LN10)-1));m=Math.round(m/q)*q;S.set('m',m)}pc=cu;
 D.c.forEach(function(c){c.p=c.f.map(function(f,i){return t?f*W[i]/t*100:0});c.s=c.p.reduce(function(a,b){return a+b},0)});
 var O=D.c.slice().sort(function(a,b){return b.s-a.s});O.forEach(function(c,i){c.k=i+1});C={O:O,W:W,t:t,m:m/rate(),wr:Math.max(.5,K.num('wr'))/100};if(!sel)sel=by(location.hash.replace('#c-',''))||O[0];
 [].forEach.call($('pre').children,function(b){b.classList.toggle('on',D.p[+b.dataset.p].join()===W.join())});
 $('h_rk').textContent=t?T('照你看重的，'+O[0].n+'排第一',O[0].n+' comes first on your weights'):T('先选你看重什么','Say what matters to you');$('t_rk').textContent=T('拖动每一项的轻重，榜单马上重排。满分 100。','Drag what matters more or less and the order changes. Out of 100.');
 O.forEach(function(c,i){var b=$('r_'+c.i+'_');b.style.transform='translateY('+i*100+'%)';b.children[0].textContent=i+1;[].forEach.call(b.children[2].children,function(e,j){e.style.width=c.p[j]+'%';e.style.display=c.p[j]<.05?'none':''});b.children[3].textContent=c.s.toFixed(1)});
 $('strip').innerHTML=O.map(function(c){return '<button type="button" data-i="'+c.i+'"><img src="/assets/fire-cities/'+c.i+'-s.jpg" alt="" width="360" height="240"><span>'+c.k+' '+c.n+'<b>'+c.s.toFixed(0)+'</b></span></button>'}).join('');
 $('h_wx').textContent=T('一年里舒服的日子，'+hot()[0].n+'最多',hot()[0].n+' has the most comfortable days');$('t_wx').textContent=T('格子里是每月平均最高气温（°C），右边是一年里体感舒适的天数。','Each cell is the average high of the month in °C; on the right, comfortable days a year.');
 city();size()}
function city(){var c=sel,im=$('ph'),u='/assets/fire-cities/'+c.i+'.jpg';
 if(im.getAttribute('src')!==u){var n=new Image();n.onload=function(){if(sel!==c)return;im.classList.add('off');setTimeout(function(){im.src=u;im.alt=c.n;im.classList.remove('off')},Z.still?0:220)};n.src=u}
 $('c_r').innerHTML=T('第 <b>'+c.k+'</b> 名，<b>'+c.s.toFixed(1)+'</b> 分','No. <b>'+c.k+'</b> with <b>'+c.s.toFixed(1)+'</b> points')+'　'+c.r;$('c_n').textContent=c.n;$('c_k').textContent=c.t;
 $('c_f').innerHTML=[[T('两个人每月花','Two people, a month'),M(c.b)],[T('退休要攒','Savings to retire'),M(need(c))],[T('舒服的日子','Comfortable days'),c.cd+T(' 天','')]].map(function(f){return '<div><small>'+f[0]+'</small><b>'+f[1]+'</b></div>'}).join('');
 $('c_c').innerHTML='<a href="'+c.cr[1]+'" target="_blank" rel="noopener">'+T('照片 ','Photo ')+c.cr[0].replace(/</g,'&lt;')+'</a> · <a href="'+c.cr[3]+'" target="_blank" rel="noopener">'+c.cr[2]+'</a>';
 D.c.forEach(function(q){$('d_'+q.i).hidden=q!==c;$('r_'+q.i+'_').classList.toggle('on',q===c)});[].forEach.call($('strip').children,function(b){b.classList.toggle('on',b.dataset.i===c.i)});
 var r=c.f.map(function(f,i){return [f,D.d[i][1]]}).sort(function(a,b){return b[0]-a[0]}),lo=r[8][1],hi=r[0][1];if(!Z.zh){lo=lo.toLowerCase();hi=hi.toLowerCase()}
 $('h_dt').textContent=T(c.n+'：'+hi+'最好，'+lo+'最差',c.n+': best on '+hi+', worst on '+lo);$('t_dt').textContent=T('每项满分 10。点上面榜单里的城市可以换。','Each out of 10. Pick another city in the ranking above.')}
function pick(i,via){var c=by(i);if(!c||c===sel)return;sel=c;city();turn();ev('fire_city_open',{city:i,via:via})}

/* what each city needs, rent and the rest, against the money at hand */
function bill(w,L){var R=D.c.slice().sort(function(a,b){return a.b-b.b}),sm=w<560,l=sm?62:T(86,100),r=sm?66:92,rh=sm?34:38,mx=Math.max(need(R[9]),Math.min(C.m,need(R[9])*1.15)),x=function(v){return l+Math.min(1.02,v/mx)*(w-l-r)},o='',y0=30;
 R.forEach(function(c,i){var y=y0+i*rh,n=need(c),k=c.rent/c.b,ok=C.m>=n*.9999,st=ok?'':';opacity:.38',a=x(0),b=x(n*k),e=x(n);o+=tx(0,y+rh*.62,c.n,sm?13:14,ok?800:500,ok?L[0]:L[1])+bx(a,y+6,b-a-1,rh-12,L[3],2,st)+bx(b+1,y+6,e-b-1,rh-12,L[4],2,st)+tx(w,y+rh*.62,M(n),sm?13:14,ok?800:500,ok?L[0]:L[1],'end')});
 var X=x(C.m),s=T('你有 ','You have ')+M(C.m),W=K.wide(s,13);o+=ln(X,20,X,y0+10*rh,L[5],2,'4 4')+tx(Math.min(Math.max(X,W/2),w-W/2),13,s,13,800,L[0],'middle');var z=y0+10*rh+24;o+=bx(l,z-10,11,11,L[3],2)+tx(l+17,z,T('房租','Rent'),13,500,L[1])+bx(l+T(66,70),z-10,11,11,L[4],2)+tx(l+T(83,87),z,T('日常开销','Everyday spending'),13,500,L[1]);return {h:z+6,html:o}}
function hot(){return D.c.slice().sort(function(a,b){return b.cd-a.cd})}
/* cold is blue, hot is amber, mild fades into the page */
function tone(t){var k=Math.max(-1,Math.min(1,t<22?(t-22)/18:(t-22)/12)),z=k<0?[43,159,196]:[242,181,107],n=[44,47,90];k=Math.pow(Math.abs(k),1.3);return ['rgb('+n.map(function(v,i){return Math.round(v+(z[i]-v)*k)}).join(',')+')',k>.62?'#0c0d20':'#f0f1ff']}
function year(w){var sm=w<560,l=sm?52:T(80,98),r=sm?42:150,cw=(w-l-r)/12,rh=sm?30:42,o='',R=hot();for(var m=0;m<12;m++)o+=tx(l+cw*(m+.5),12,Z.zh?(sm?m+1:(m+1)+' 月'):sm?'JFMAMJJASOND'[m]:['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m],12,500,K.DIM,'middle');
 R.forEach(function(c,i){var y=20+i*rh;o+=tx(0,y+rh*.62,sm&&!Z.zh?c.n.split(' ').pop():c.n,sm?12:14,c===sel?800:500,c===sel?K.SKY:K.TX);c.hi.forEach(function(t,m){var q=tone(t);o+=bx(l+m*cw+1,y+1,cw-2,rh-2,q[0],3)+tx(l+(m+.5)*cw,y+rh*.5+(sm?4:5),Math.round(t),sm?11:14,700,q[1],'middle')});
  if(sm)o+=tx(w,y+rh*.64,c.cd,14,800,K.TX,'end');else o+=bx(l+12*cw+16,y+rh/2-5,(r-72)*c.cd/R[0].cd,10,K.SKY,2)+tx(w,y+rh*.63,c.cd+T(' 天',' d'),15,800,K.TX,'end')});return {h:20+10*rh,html:o}}
function size(){if(!C)return;var n=D.c.filter(function(c){return C.m>=need(c)*.9999}).length,lo=D.c.slice().sort(function(a,b){return a.b-b.b})[0],w=K.wd('my');
 $('h_my').textContent=n===10?T(M(C.m)+'，这 10 个城市都够','With '+M(C.m)+' all ten cities are open to you'):n?T(M(C.m)+'，够在 '+n+' 个城市退休',M(C.m)+' is enough to retire in '+n+(n>1?' cities':' city')):T(M(C.m)+' 还不够，'+lo.n+'还差 '+M(need(lo)-C.m),M(C.m)+' falls short: '+lo.n+' needs '+M(need(lo)-C.m)+' more');
 $('t_my').textContent=T('两个人每年的房租和日常开销，除以每年取出的比例。美国退休前的医疗保险要另算。','A year of rent and everyday spending for two, divided by the share you take out. US health insurance before Medicare is extra.');
 K.put('my',bill(w,LT),w);w=K.wd('wx');K.put('wx',year(w),w)}K.onwidth(function(){size();fitGlobe()});

/* rows are made once, then moved */
$('rk').innerHTML=D.c.map(function(c){return '<button type="button" id="r_'+c.i+'_" data-i="'+c.i+'"><em></em><span>'+c.n+'</span><u>'+D.d.map(function(d,j){return '<i data-j="'+j+'" style="background:'+d[2]+'"></i>'}).join('')+'</u><b></b></button>'}).join('');
['rk','strip'].forEach(function(i){$(i).onclick=function(e){var b=e.target.closest('button');if(b)pick(b.dataset.i,i)}});
$('rk').addEventListener('pointermove',function(e){if(e.pointerType==='touch')return;var i=e.target.dataset.j,b=e.target.closest('button');if(i==null||!b)return Z.tip(null);var c=by(b.dataset.i);Z.tip(e,'<b>'+D.d[i][1]+'</b> '+(c.f[i]*10).toFixed(1)+' / 10<br>'+T('占 ','adds ')+c.p[i].toFixed(1)+T(' 分',' points'))});$('rk').addEventListener('pointerleave',function(){Z.tip(null)});
$('pre').onclick=function(e){var b=e.target.closest('button');if(!b)return;D.p[+b.dataset.p].forEach(function(v,i){S.set(IDS[i],v)});S.go();ev('fire_weights',{profile:b.dataset.p})};

/* the globe: turns to the chosen city; drag it, or pick a city on it */
var cv=$('gl'),g=cv.getContext('2d'),A=Math.PI/180,lo0=-100,la0=20,tg=null,dn=null,on=true,w=0,h=0,R,X,Y,raf=0;
function fitGlobe(){var q=Math.min(2,devicePixelRatio||1);w=cv.clientWidth;h=cv.clientHeight;if(!w)return;cv.width=w*q;cv.height=h*q;g.setTransform(q,0,0,q,0,0);R=Math.min(w*.44,h*.42);X=w/2;Y=h/2;kick()}
function at(o,a){var l=(o-lo0)*A,p=a*A,q=la0*A,c=Math.cos(p),k=Math.cos(l);return [X+R*c*Math.sin(l),Y-R*(Math.cos(q)*Math.sin(p)-Math.sin(q)*c*k),Math.sin(q)*Math.sin(p)+Math.cos(q)*c*k]}
function turn(){tg=[sel.o,Math.max(-30,Math.min(45,sel.a-6))];if(Z.still){lo0=tg[0];la0=tg[1];tg=null}kick()}
function kick(){if(!raf&&w)raf=requestAnimationFrame(draw)}
function draw(t){raf=0;if(tg){var a=((tg[0]-lo0+540)%360)-180,b=tg[1]-la0;lo0+=a*.07;la0+=b*.07;if(Math.abs(a)<.1&&Math.abs(b)<.1)tg=null}g.clearRect(0,0,w,h);
 var q=g.createRadialGradient(X,Y,R*.98,X,Y,R*1.14);q.addColorStop(0,'rgba(155,114,232,.34)');q.addColorStop(1,'rgba(155,114,232,0)');g.fillStyle=q;g.beginPath();g.arc(X,Y,R*1.14,0,7);g.fill();
 q=g.createRadialGradient(X-R*.4,Y-R*.4,R*.05,X,Y,R);q.addColorStop(0,'#2a2d63');q.addColorStop(.6,'#171938');q.addColorStop(1,'#0e1026');g.fillStyle=q;g.beginPath();g.arc(X,Y,R,0,7);g.fill();
 var s=Math.max(1.2,R/170);for(var i=0;i<D.g.length;i+=2){var p=at(D.g[i],D.g[i+1]);if(p[2]<=0)continue;g.fillStyle='rgba(176,160,240,'+(.12+.6*p[2]).toFixed(2)+')';g.fillRect(p[0]-s/2,p[1]-s/2,s,s)}
 var L=D.c.filter(function(c){c.xy=at(c.o,c.a);return c.xy[2]>.05}).sort(function(a,b){return (b===sel)-(a===sel)||a.k-b.k}),room=K.room(w,h);L.forEach(function(c){room.put([c.xy[0]-6,c.xy[1]-6,c.xy[0]+6,c.xy[1]+6])});
 L.slice().reverse().forEach(function(c){var p=c.xy,me=c===sel;g.globalAlpha=Math.min(1,p[2]*2);if(me){g.fillStyle='rgba(124,214,240,'+(Z.still?.25:.16+.14*Math.sin((t||0)/420))+')';g.beginPath();g.arc(p[0],p[1],15,0,7);g.fill()}g.fillStyle=me?K.SKY:'#fff';g.beginPath();g.arc(p[0],p[1],me?7:4.5,0,7);g.fill()});
 L.forEach(function(c){var p=c.xy,me=c===sel,z=me?17:13,n=c.k+' '+c.n;g.font=(me?800:500)+' '+z+'px "Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif';var W=g.measureText(n).width;[[p[0]+12,p[1]+z*.35],[p[0]-12-W,p[1]+z*.35],[p[0]-W/2,p[1]-14],[p[0]-W/2,p[1]+z+10]].some(function(b){if(!room.free([b[0]-2,b[1]-z,b[0]+W+2,b[1]+3]))return false;g.globalAlpha=Math.min(1,p[2]*2);g.lineWidth=4;g.strokeStyle='rgba(12,13,32,.8)';g.lineJoin='round';g.strokeText(n,b[0],b[1]);g.fillStyle=me?'#fff':'#d0d2ee';g.fillText(n,b[0],b[1]);return true})});g.globalAlpha=1;
 if(on&&!Z.still)kick()}
cv.addEventListener('pointerdown',function(e){dn={x:e.clientX,y:e.clientY,o:lo0,a:la0};tg=null;cv.setPointerCapture(e.pointerId)});
cv.addEventListener('pointermove',function(e){if(!dn)return;var x=e.clientX-dn.x,y=e.clientY-dn.y;if(Math.abs(x)+Math.abs(y)>4)dn.m=1;lo0=dn.o-x*.3;if(e.pointerType!=='touch')la0=Math.max(-60,Math.min(70,dn.a+y*.3));kick()});
cv.addEventListener('pointerup',function(e){var d=dn;dn=null;if(!d||d.m)return;var b=cv.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,m=900,q=null;D.c.forEach(function(c){var p=c.xy,s=p&&p[2]>.05?(p[0]-x)*(p[0]-x)+(p[1]-y)*(p[1]-y):1e9;if(s<m){m=s;q=c}});if(q)pick(q.i,'globe')});cv.addEventListener('pointercancel',function(){dn=null});
if(window.IntersectionObserver)new IntersectionObserver(function(e){on=e[0].isIntersecting;if(on)kick()}).observe(cv);

var S;S=K.state(IDS.concat($('cur')?['cur']:[],['m','wr']),render);fitGlobe();turn();
addEventListener('hashchange',function(){pick(location.hash.replace('#c-',''),'link')});

var F='zx-fire-cities';
function prefs(){return T('权重：','Weights: ')+D.d.map(function(d,i){return [d[1],C.W[i]]}).filter(function(a){return a[1]}).sort(function(a,b){return b[1]-a[1]}).slice(0,4).map(function(a){return a[0]+' '+Math.round(a[1]/C.t*100)+'%'}).join(T('、',', '))+T('…','…')}
K.pic('rk',T('城市排名','the ranking'),F,function(){if(!C.t)return T('先选你看重什么。','Set some weights first.');return {title:T('退休住哪儿：10 个城市打分','Where to retire: 10 cities scored'),sub:prefs(),legend:[[T('花钱','Money'),D.d[1][2]],[T('环境','Surroundings'),D.d[6][2]],[T('医疗治安','Care, safety'),D.d[8][2]]],plot:function(w,wide){var o='',rh=wide?38:44,l=T(94,116),r=56;C.O.forEach(function(c,i){var y=i*rh,x=l;o+=tx(0,y+rh*.62,i+1,15,800,K.DIM)+tx(24,y+rh*.62,c.n,14.5,700,K.TX)+tx(w,y+rh*.64,c.s.toFixed(1),19,800,K.TX,'end');c.p.forEach(function(p,j){var a=p/100*(w-l-r);if(a>.3)o+=bx(x,y+8,a-1,rh-18,D.d[j][2],1);x+=a})});return {h:10*rh,html:o,cls:'pc'}}}});
K.pic('dt',T('这个城市的九项分数','this city’s nine scores'),F,function(){return {title:T(sel.n+'：九项分数',sel.n+': nine scores'),num:[sel.s.toFixed(1),T('第 '+sel.k+' 名','No. '+sel.k),K.SKY,T('两个人每月花 '+M(sel.b),M(sel.b)+' a month for two')],sub:sel.t,plot:function(w,wide){return ZShare.rows(w,D.d.map(function(d,i){return {n:d[1],v:sel.f[i],t:(sel.f[i]*10).toFixed(1),c:d[2]}}),wide,{val:60,lab:120})}}});
K.pic('my',T('退休要多少钱','what retiring costs'),F,function(){return {title:$('h_my').textContent,sub:T('两个人，每年取 '+K.num('wr')+'%'+' 花','For two, taking out '+K.num('wr')+'%'+' a year'),plot:function(w){var q=bill(w,NOW);return {h:q.h,html:q.html,cls:'pc'}}}});
K.pic('wx',T('各城市的天气','the weather'),F,function(){return {title:$('h_wx').textContent,sub:T('每月平均最高气温（°C），右边是舒适天数','Average monthly high in °C; comfortable days on the right'),plot:function(w){var q=year(w);return {h:q.h,html:q.html,cls:'pc'}}}});
})(Z,K);
