/* Homepage. Quotes come live from Tencent, Coinbase and gold-api.com; D holds the values at build time, HS the
   land dots and home-price grid (assets/zx/home-data.js). Chinese pages run on Beijing time, English ones on New York time. */
(function(){
var $=Z.$,T=Z.T,fmt=Z.fmt,pc=Z.pc,cl=Z.cl,tip=Z.tip,mix=Z.mix,sq=Z.squares,tone=Z.tone,still=Z.still,P=Z.zh?'/zh':'',ATZ=T('Asia/Shanghai','America/New_York');
var UPC=T('255,95,110','46,207,144'),DNC=T('46,207,144','255,95,110');

/* ---------- market clock ---------- */
var X5=['20261225','20270101'];
/* c city, r region, s sessions in local minutes, k quote key, n index, ll lon/lat, off holidays */
var MK={syd:{c:T('悉尼','Sydney'),r:0,tz:'Australia/Sydney',s:[[600,960]],n:T('澳洲标普 200','ASX 200'),ll:[151.2,-33.9],off:X5.concat('20261228','20270126')},
 tyo:{c:T('东京','Tokyo'),r:0,tz:'Asia/Tokyo',s:[[540,690],[750,930]],n:T('日经 225','Nikkei 225'),ll:[139.7,35.7],off:['20261231','20270101','20270111']},
 sel:{c:T('首尔','Seoul'),r:0,tz:'Asia/Seoul',s:[[540,930]],n:T('韩国综合指数','KOSPI'),ll:[127,37.6],off:X5.concat('20261231')},
 tpe:{c:T('台北','Taipei'),r:0,tz:'Asia/Taipei',s:[[540,810]],n:T('台湾加权指数','TAIEX'),ll:[121.5,25],off:X5},
 cn:{c:T('上海','Shanghai'),r:0,tz:'Asia/Shanghai',s:[[570,690],[780,900]],k:'sh',n:T('上证指数','SSE Composite'),ll:[121.5,31.2],off:['20270101']},
 hk:{c:T('香港','Hong Kong'),r:0,tz:'Asia/Hong_Kong',s:[[570,720],[780,960]],k:'hsi',n:T('恒生指数','Hang Seng'),ll:[114.2,22.3],off:X5},
 sin:{c:T('新加坡','Singapore'),r:0,tz:'Asia/Singapore',s:[[540,720],[780,1020]],n:T('海峡时报指数','Straits Times'),ll:[103.8,1.3],off:X5},
 bom:{c:T('孟买','Mumbai'),r:0,tz:'Asia/Kolkata',s:[[555,930]],n:T('印度 SENSEX','SENSEX'),ll:[72.8,19],off:['20261225','20270126']},
 lon:{c:T('伦敦','London'),r:1,tz:'Europe/London',s:[[480,990]],n:T('富时 100','FTSE 100'),ll:[-.1,51.5],off:X5.concat('20261228')},
 fra:{c:T('法兰克福','Frankfurt'),r:1,tz:'Europe/Berlin',s:[[540,1050]],n:T('德国 DAX','DAX'),ll:[8.7,50.1],off:X5.concat('20261224','20261231')},
 par:{c:T('巴黎','Paris'),r:1,tz:'Europe/Paris',s:[[540,1050]],n:T('法国 CAC 40','CAC 40'),ll:[2.35,48.9],off:X5},
 us:{c:T('纽约','New York'),r:2,tz:'America/New_York',s:[[570,960]],k:'spx',n:T('标普 500','S&P 500'),ll:[-74,40.7],off:D.hol},
 sao:{c:T('圣保罗','São Paulo'),r:2,tz:'America/Sao_Paulo',s:[[600,1075]],n:T('巴西 BOVESPA','Bovespa'),ll:[-46.6,-23.5],off:X5.concat('20261224','20261231')}};
var ORD=Object.keys(MK),RG=T(['亚太','欧洲','美洲'],['Asia-Pacific','Europe','Americas']);ORD.forEach(function(k){MK[k].k=MK[k].k||k});
function wall(tz,t){var p={};new Intl.DateTimeFormat('en-US',{timeZone:tz,hourCycle:'h23',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',weekday:'short'}).formatToParts(new Date(t)).forEach(function(x){p[x.type]=x.value});
 return {d:p.year+p.month+p.day,m:(+p.hour)*60+(+p.minute),we:p.weekday==='Sat'||p.weekday==='Sun'}}
function state(k){var M=MK[k],t=Date.now(),w=wall(M.tz,t),s=M.s,day=!w.we&&M.off.indexOf(w.d)<0;
 var qa=D.q[M.k].at;if(day&&qa&&w.m>s[0][0]+50&&w.m<s[s.length-1][1]&&t-qa>(s[1]?1.7:.9)*36e5)day=false;
 if(day)for(var i=0;i<s.length;i++){if(w.m>=s[i][0]&&w.m<s[i][1])return {open:1,left:s[s.length-1][1]-w.m};
  if(i&&w.m>=s[i-1][1]&&w.m<s[i][0])return {lunch:1,left:s[i][0]-w.m}}
 if(day&&w.m<s[0][0])return {left:s[0][0]-w.m};
 for(var n=1;n<12;n++){var x=wall(M.tz,t+n*864e5);if(!x.we&&M.off.indexOf(x.d)<0)return {left:n*1440+s[0][0]-w.m}}
 return {left:0}}
function dur(m){var h=Math.floor(m/60),r=m%60;if(h>=48)return Math.floor(h/24)+T(' 天',' days');return (h?h+T(' 小时','h'):'')+(h&&r?' ':'')+(r||!h?r+T(' 分','m'):'')}
function say(k){var s=ST[k];return MK[k].c+T('，',', ')+MK[k].n+T('，',': ')+(s.open?T('交易中，'+dur(s.left)+'后收盘','open, closes in '+dur(s.left)):s.lunch?T('午休，'+dur(s.left)+'后继续','lunch break, resumes in '+dur(s.left)):T('已收盘，'+dur(s.left)+'后开盘','closed, opens in '+dur(s.left)))}
function head(){ST={};var op=[],nx=null;ORD.forEach(function(k){ST[k]=state(k);if(ST[k].open)op.push(MK[k].c);if(!nx||ST[k].left<ST[nx].left)nx=k});
 $('h1').innerHTML=op.length>2?'<span><span class="n">'+op.length+'</span>'+T(' 个市场',' markets')+'</span><br><span>'+T('正在交易','open right now')+'</span>':op.length?'<span>'+op.join(T('、',' and '))+'</span><br><span>'+T('正在交易',op.length>1?'are open now':'is open now')+'</span>':'<span>'+MK[nx].c+T('还有',' opens')+'</span><br><span class="n">'+T('','in ')+dur(ST[nx].left)+T('开盘','')+'</span>';
 function rg(r){return '<div><h4 data-r="'+r+'">'+RG[r]+'</h4><div>'+ORD.filter(function(k){return MK[k].r===r}).map(function(k){var q=D.q[MK[k].k];
  return '<button data-c="'+k+'" class="'+(ST[k].open?'open':'')+'"><b>'+MK[k].c+'</b><span class="p n">'+fmt(q.p,0)+'</span><span class="c n '+cl(q.pct)+'">'+pc(q.pct)+'</span></button>'}).join('')+'</div></div>'}
 $('mk').innerHTML=rg(0)+'<div>'+rg(1)+'<div style="height:12px"></div>'+rg(2)+'</div>';mark()}
function mark(){[].forEach.call($('mk').querySelectorAll('button'),function(b){b.classList.toggle('on',b.dataset.c===foc)});[].forEach.call($('mk').querySelectorAll('h4'),function(h){h.classList.toggle('on',+h.dataset.r===reg)});
 $('ms').textContent=foc?say(foc):T('实心圆点表示正在交易。点城市，地球会转过去。','A filled dot means trading now. Pick a city to turn the globe to it.')}
$('mk').onclick=function(e){var b=e.target.closest('button');if(b)focus(b.dataset.c)};
$('mk').onpointerover=function(e){var b=e.target.closest('button');if(b)$('ms').textContent=say(b.dataset.c)};$('mk').onpointerleave=function(){mark()};

/* ---------- globe: real sunlight, one beam per market ---------- */
var cv=$('globe'),cx=cv.getContext('2d'),W,H,R,X,Y,dp,rad=Math.PI/180,foc=null,reg=0,ST={},lon=60,lat=20,tg=null,hold=0,drag=null,vis=true,t0=performance.now();
var VIEW=[[116,16],[14,36],[-66,12]],SN=170,sb=document.createElement('canvas');sb.width=sb.height=SN;var sx=sb.getContext('2d'),im=sx.createImageData(SN,SN);
function size(){dp=Math.min(2,devicePixelRatio||1);W=cv.clientWidth;H=cv.clientHeight;cv.width=W*dp;cv.height=H*dp;cx.setTransform(dp,0,0,dp,0,0);
 if(innerWidth<=900){R=W*.46;X=W*.5;Y=H*.52}else{var m=$('mk'),l=m.getBoundingClientRect().left-cv.getBoundingClientRect().left+Math.max(m.clientWidth,m.scrollWidth)+22;R=Math.min(W*.33,H*.5,(W-l)*.53);X=Math.max(W*.715,l+R);Y=H*.545}}
size();addEventListener('resize',size);
function focus(k){foc=k;reg=MK[k].r;tg=[MK[k].ll[0]-6,Math.max(-25,Math.min(42,MK[k].ll[1]*.75))];hold=performance.now()+15e3;mark()}
function region(r){foc=null;reg=r;tg=VIEW[r];hold=performance.now()+9e3;mark()}
function sun(){var d=Date.now()/864e5-10957.5,g=(357.529+.98560028*d)*rad,L=280.459+.98564736*d,l=(L+1.915*Math.sin(g)+.02*Math.sin(2*g))*rad,e=23.439*rad;
 var de=Math.asin(Math.sin(e)*Math.sin(l)),ra=Math.atan2(Math.cos(e)*Math.sin(l),Math.cos(l))/rad,gm=(280.46062+360.98564737*d)%360;return [((ra-gm+540)%360+360)%360-180,de/rad]}
function vec(lo,la){var a=(lo-lon)*rad,p=la*rad,q=lat*rad,cp=Math.cos(p),ca=Math.cos(a);
 return [cp*Math.sin(a),Math.cos(q)*Math.sin(p)-Math.sin(q)*cp*ca,Math.sin(q)*Math.sin(p)+Math.cos(q)*cp*ca]}
function mix(a,b,t){return a+(b-a)*t}
var ramp=[[-1,14,15,42],[-.22,20,20,58],[-.06,62,44,120],[.05,120,92,190],[.2,70,118,196],[1,66,150,212]],lut=[];
for(var i=0;i<=200;i++){var v=i/100-1,r=0;while(r<ramp.length-2&&v>ramp[r+1][0])r++;var a=ramp[r],b=ramp[r+1],u=Math.max(0,Math.min(1,(v-a[0])/(b[0]-a[0])));lut.push([mix(a[1],b[1],u),mix(a[2],b[2],u),mix(a[3],b[3],u)])}
function shade(s){var o=im.data,h=SN/2,i=0;for(var y=0;y<SN;y++)for(var x=0;x<SN;x++,i+=4){var nx=(x+.5-h)/h,ny=-(y+.5-h)/h,r2=nx*nx+ny*ny;if(r2>1.06){o[i+3]=0;continue}
  var nz=Math.sqrt(Math.max(0,1-r2)),l=nx*s[0]+ny*s[1]+nz*s[2],c=lut[Math.max(0,Math.min(200,Math.round(l*100+100)))],f=Math.pow(1-nz,3)*(.25+.6*Math.max(0,l+.3));
  o[i]=mix(c[0],190,f);o[i+1]=mix(c[1],228,f);o[i+2]=mix(c[2],255,f);o[i+3]=255}sx.putImageData(im,0,0)}
var DV=new Float32Array(HS.dots.length/2*3);for(i=0;i<HS.dots.length;i+=2){var lo=HS.dots[i]*rad,la=HS.dots[i+1]*rad,j3=i/2*3;DV[j3]=Math.cos(la)*Math.sin(lo);DV[j3+1]=Math.sin(la);DV[j3+2]=Math.cos(la)*Math.cos(lo)}
var BK=[];for(i=0;i<20;i++){var dy=Math.floor(i/4)/4,z4=(i%4+.5)/4;BK.push({c:'rgba('+Math.round(mix(166,238,dy))+','+Math.round(mix(156,248,dy))+','+Math.round(mix(244,255,dy))+','+((.3+.6*z4)*mix(.75,1,dy)).toFixed(2)+')',z:.55+.45*z4,p:[]})}
var pt=0;function frame(t){requestAnimationFrame(frame);var el=Math.min(200,t-pt);if(el<30||!vis||document.hidden)return;pt=t;
 if(!drag){if(tg){var k=still?1:1-Math.exp(-el/420),dl=((tg[0]-lon+540)%360+360)%360-180;lon+=dl*k;lat+=(tg[1]-lat)*k;if(Math.abs(dl)<.3)tg=null}else if(!still)lon+=el*.0011;
  if(!still&&t>hold)region((reg+1)%3)}
 var S=sun(),s=vec(S[0],S[1]);cx.clearRect(0,0,W,H);
 var g=cx.createRadialGradient(X,Y,R*.97,X,Y,R*1.17);g.addColorStop(0,'rgba(146,160,240,.42)');g.addColorStop(.3,'rgba(140,130,230,.13)');g.addColorStop(1,'rgba(124,130,240,0)');
 cx.save();cx.translate(s[0]*R*.05,-s[1]*R*.05);cx.fillStyle=g;cx.beginPath();cx.arc(X,Y,R*1.17,0,7);cx.fill();cx.restore();
 shade(s);cx.save();cx.beginPath();cx.arc(X,Y,R,0,7);cx.clip();cx.imageSmoothingEnabled=true;cx.imageSmoothingQuality='high';cx.drawImage(sb,X-R,Y-R,R*2,R*2);cx.restore();
 var sz=Math.max(1.5,R/135),sl=Math.sin(lon*rad),c1=Math.cos(lon*rad),sa=Math.sin(lat*rad),ca=Math.cos(lat*rad);BK.forEach(function(k){k.p.length=0});
 for(var i=0;i<DV.length;i+=3){var vx=DV[i]*c1-DV[i+2]*sl,vz=DV[i]*sl+DV[i+2]*c1,vy=ca*DV[i+1]-sa*vz;vz=sa*DV[i+1]+ca*vz;if(vz<=.02)continue;
  var l=vx*s[0]+vy*s[1]+vz*s[2],day=Math.max(0,Math.min(1,(l+.12)/.3));BK[Math.round(day*4)*4+Math.min(3,Math.floor(vz*4))].p.push(X+vx*R,Y-vy*R)}
 BK.forEach(function(k){var p=k.p,z=sz*k.z;cx.fillStyle=k.c;cx.beginPath();for(var i=0;i<p.length;i+=2){cx.moveTo(p[i]+z,p[i+1]);cx.arc(p[i],p[i+1],z,0,6.284)}cx.fill()});
 var gr=Math.min(1,(t-t0)/1400);gr=1-Math.pow(1-gr,3);
 var L=[];ORD.forEach(function(k){var M=MK[k],q=D.q[M.k],v=vec(M.ll[0],M.ll[1]),al=Math.max(0,Math.min(1,(v[2]-.12)*5));if(!al)return;
  var hh=1+(.05+.13*Math.min(1,Math.abs(q.pct)/2.5))*gr,x=X+v[0]*R,y=Y-v[1]*R,x2=X+v[0]*R*hh,y2=Y-v[1]*R*hh-R*.03*gr,c=q.pct>0?UPC:q.pct<0?DNC:'179,182,218';
  cx.globalAlpha=al;if(ST[k]&&ST[k].open){var p=(t/1600+M.ll[0]/90)%1;if(p<0)p+=1;cx.strokeStyle='rgba(255,255,255,'+(.8*(1-p)).toFixed(2)+')';cx.lineWidth=1.5;cx.beginPath();cx.arc(x,y,4+p*20,0,7);cx.stroke()}
  var lg=cx.createLinearGradient(x,y,x2,y2);lg.addColorStop(0,'rgba('+c+',.35)');lg.addColorStop(1,'rgba('+c+',1)');cx.strokeStyle=lg;cx.lineWidth=4.5;cx.lineCap='round';cx.beginPath();cx.moveTo(x,y);cx.lineTo(x2,y2);cx.stroke();
  cx.fillStyle='#fff';cx.beginPath();cx.arc(x,y,3,0,7);cx.fill();L.push({k:k,x:x,y:y,x2:x2,y2:y2,c:c,al:al,z:v[2]+(k===foc?9:0)+Math.min(1,Math.abs(q.pct)/3)*.2})});
 /* labels: most central first, each takes the first free spot around its beam */
 var bx=L.map(function(o){return [Math.min(o.x,o.x2)-4,Math.min(o.y,o.y2)-4,Math.abs(o.x2-o.x)+8,Math.abs(o.y2-o.y)+8]});cx.lineJoin='round';cx.textAlign='left';
 L.sort(function(a,b){return b.z-a.z}).forEach(function(o){var M=MK[o.k],big=o.k===foc,f=big?17:14,f1='700 '+f+'px '+T('"Noto Sans SC"','Archivo')+',sans-serif',f2='700 '+f+'px Archivo,sans-serif',b=pc(D.q[M.k].pct),w1,w2,w;
  cx.font=f1;w1=cx.measureText(M.c).width+6;cx.font=f2;w2=cx.measureText(b).width;w=w1+w2;
  var op=[[o.x2+9,o.y2+4],[o.x+10,o.y+7],[o.x2-9-w,o.y2+4],[o.x-10-w,o.y+7],[o.x-w/2,o.y+22],[o.x2-w/2,o.y2-10],[o.x+4,o.y+24],[o.x-4-w,o.y+24],[o.x-w/2,o.y+38],[o.x2+4,o.y2-14],[o.x2-4-w,o.y2-14]],P=null;
  for(var i=0;i<op.length&&!P;i++){var r=[op[i][0]-3,op[i][1]-f,w+6,f+6];if(r[0]+r[2]<W-4&&!bx.some(function(q){return r[0]<q[0]+q[2]&&q[0]<r[0]+r[2]&&r[1]<q[1]+q[3]&&q[1]<r[1]+r[3]})){P=op[i];bx.push(r)}}
  if(!P)return;cx.globalAlpha=o.al;cx.strokeStyle='rgba(12,13,32,.85)';cx.lineWidth=4.5;
  cx.font=f1;cx.strokeText(M.c,P[0],P[1]);cx.fillStyle='#fff';cx.fillText(M.c,P[0],P[1]);cx.font=f2;cx.strokeText(b,P[0]+w1,P[1]);cx.fillStyle='rgb('+o.c+')';cx.fillText(b,P[0]+w1,P[1])});cx.globalAlpha=1}
cv.addEventListener('pointerdown',function(e){drag=[e.clientX,e.clientY,lon,lat];cv.setPointerCapture(e.pointerId)});
cv.addEventListener('pointermove',function(e){if(!drag)return;tg=null;lon=drag[2]-(e.clientX-drag[0])*57/R;if(e.pointerType!=='touch')lat=Math.max(-50,Math.min(65,drag[3]+(e.clientY-drag[1])*57/R))});
['pointerup','pointercancel'].forEach(function(n){cv.addEventListener(n,function(){drag=null;hold=performance.now()+9e3})});
new IntersectionObserver(function(e){vis=e[0].isIntersecting}).observe(cv);

/* ---------- 24 hour relay ---------- */
var A0=T(360,1020),LN=[{m:'syd',n:T('澳股','Australia')},{m:'tyo',n:T('日股','Japan')},{m:'sel',n:T('韩股','Korea')},{m:'tpe',n:T('台股','Taiwan')},{m:'cn',n:T('A股','China'),k:['hs300','sh','sz','cy'],l:T(['沪深 300','上证','深成','创业板'],['CSI 300','SSE','SZSE','ChiNext']),h:'/zh/a-share/'},{m:'hk',n:T('港股','Hong Kong'),h:P+'/hk/'},{m:'sin',n:T('新加坡','Singapore')},{m:'bom',n:T('印度','India')},
 {m:'fra',n:T('欧股','Europe'),k:['fra','lon','par'],l:T(['德国','英国','法国'],['DAX','FTSE','CAC'])},{m:'sao',n:T('巴西','Brazil')},{m:'us',n:T('美股','US'),k:['ndx','spx','dji'],l:T(['纳指','标普','道指'],['Nasdaq','S&P','Dow']),h:P+'/us/'},
 {n:T('比特币','Bitcoin'),k:['btc'],l:[T('美元','US$')],h:P+'/btc/',d:0},{n:T('黄金','Gold'),k:['gold'],l:[T('美元/盎司','US$/oz')],h:P+'/gold/'}];
LN.forEach(function(L){if(!L.k){L.k=[MK[L.m].k];L.l=[MK[L.m].n]}});
function ax(m){return ((m-A0)%1440+1440)%1440}
function shift(m,z){var a=wall(MK[m].tz,Date.now()),b=wall(z||ATZ,Date.now());return ((b.m-a.m)%1440+1440)%1440}
var rl=$('rl');
rl.innerHTML=LN.map(function(L,i){L.a=0;return '<div class="ln" data-i="'+i+'"><div><h3>'+(L.h?'<a href="'+L.h+'">':'')+L.n+(L.h?'</a>':'')+'</h3><div class="tb">'+L.l.map(function(x,n){return L.l.length>1?'<button data-n="'+n+'"'+(n?'':' class="on"')+'>'+x+'</button>':'<span>'+x+'</span>'}).join('')+'</div></div><svg preserveAspectRatio="none"></svg><div class="v n"><span class="p"></span><span class="c"></span></div></div>'}).join('')+
 '<div class="ov"><div class="now"><b class="n"></b></div><div class="cx"><b class="n"></b></div></div>';
var ov=rl.querySelector('.ov'),now=rl.querySelector('.now'),xh=rl.querySelector('.cx');
function hm(m){m=((m%1440)+1440)%1440;return ('0'+Math.floor(m/60)).slice(-2)+':'+('0'+m%60).slice(-2)}
for(var i=0;i<=24;i+=innerWidth<700?6:3){var s=document.createElement('span');s.className='t n';s.style.left=i/24*100+'%';if(!i)s.style.transform='none';if(i===24)s.style.transform='translateX(-100%)';s.textContent=hm(A0+i*60);ov.appendChild(s)}
function pts(L){var k=L.k[L.a],a=D.line[k]||[];
 if(a.length&&a[0][0]<1e6){var sh=shift(L.m);return a.map(function(p){return [ax(p[0]+sh),p[1]]})}
 var cut=Date.now()/1e3-85800,off=wall(ATZ,Date.now()).m-wall('UTC',Date.now()).m;return a.filter(function(p){return L.m||p[0]>cut}).map(function(p){return [ax(Math.round(p[0]/60)%1440+off),p[1]]}).sort(function(x,y){return x[0]-y[0]})}
function lane(i){var L=LN[i],el=rl.children[i],q=D.q[L.k[L.a]],sv=el.querySelector('svg'),w=sv.clientWidth,h=sv.clientHeight,P=L.P=pts(L),d=L.d===undefined?2:L.d;
 var pe=el.querySelector('.p'),tx=fmt(q.p,d);if(pe.textContent&&pe.textContent!==tx){pe.classList.remove('fl');void pe.offsetWidth;pe.classList.add('fl')}pe.textContent=tx;
 var ce=el.querySelector('.c');ce.textContent=pc(q.pct);ce.className='c '+cl(q.pct);if(!P.length)return;
 sv.setAttribute('viewBox','0 0 '+w+' '+h);sv.innerHTML=curve(L,w,h,0,0)}
/* one market's day, w by h with its corner at X0, Y0 */
function curve(L,w,h,X0,Y0){var q=D.q[L.k[L.a]],P=pts(L),nw=ax(wall(ATZ,Date.now()).m);if(!P.length)return '';
 var ys=P.map(function(p){return p[1]}).concat(q.prev),lo=Math.min.apply(0,ys),hi=Math.max.apply(0,ys),c=q.pct>=0?'var(--up)':'var(--dn)';
 function x(m){return X0+m/1440*w}function y(v){return Y0+h-10-(v-lo)/((hi-lo)||1)*(h-20)}
 var o='';if(L.m){var sh=shift(L.m);MK[L.m].s.forEach(function(r){o+='<rect x="'+x(ax(r[0]+sh))+'" y="'+Y0+'" width="'+(r[1]-r[0])/1440*w+'" height="'+h+'" fill="#20234a" opacity=".55"/>'})}
 var b=y(q.prev),x0=x(P[0][0]),x1=x(P[P.length-1][0]);o+='<line x1="'+x0+'" x2="'+x1+'" y1="'+b+'" y2="'+b+'" stroke="#8487b3" stroke-dasharray="2 4"/>';
 [[P.filter(function(p){return p[0]<=nw}),1],[P.filter(function(p){return p[0]>nw}),.42]].forEach(function(s){var a=s[0];if(a.length<2)return;var g='',last=-99;
  a.forEach(function(p){g+=(p[0]-last>40?'M':'L')+x(p[0]).toFixed(1)+' '+y(p[1]).toFixed(1);last=p[0]});
  if(g.indexOf('M',1)<0)o+='<path d="'+g+'L'+x(a[a.length-1][0])+' '+b+'L'+x(a[0][0])+' '+b+'Z" fill="'+c+'" opacity="'+.16*s[1]+'"/>';
  o+='<path d="'+g+'" fill="none" stroke="'+c+'" stroke-width="2" stroke-linejoin="round" opacity="'+s[1]+'"/>'});
 return o}
function relay(){LN.forEach(function(_,i){lane(i)});var m=wall(ATZ,Date.now()).m;now.style.left=ax(m)/1440*100+'%';now.firstChild.textContent=T('现在 ','Now ')+hm(m)}
rl.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var i=+b.closest('.ln').dataset.i;LN[i].a=+b.dataset.n;[].forEach.call(b.parentNode.children,function(x){x.classList.toggle('on',x===b)});rl.children[i].querySelector('.p').textContent='';lane(i)});
rl.addEventListener('pointermove',function(e){var r=ov.getBoundingClientRect(),f=(e.clientX-r.left)/r.width;if(f<0||f>1){xh.style.display='none';return}
 var m=Math.round(f*1440),h='<b class="n">'+hm(m+A0)+'</b>',base=rl.getBoundingClientRect().top;
 LN.forEach(function(L,i){var n=null;(L.P||[]).forEach(function(p){if(Math.abs(p[0]-m)<12&&(!n||Math.abs(p[0]-m)<Math.abs(n[0]-m)))n=p});if(!n)return;var q=D.q[L.k[L.a]],c=(n[1]/q.prev-1)*100,s=rl.children[i].querySelector('svg').getBoundingClientRect();
  h+='<i class="n" style="top:'+(s.top-base+6)+'px">'+fmt(n[1],L.d===undefined?2:L.d)+' <span class="'+cl(c)+'">'+pc(c)+'</span></i>'});
 xh.innerHTML=h;xh.style.display='block';xh.style.left=f*100+'%';xh.classList.toggle('l',f>.75)});
rl.addEventListener('pointerleave',function(){xh.style.display='none'});

/* ---------- treemap ---------- */
var mode=0,tm=$('tm'),TL={};
D.heat.forEach(function(r){var a=document.createElement('a');a.href=P+r[5];a.className='n';a.onpointermove=function(e){var c=r[3+mode];tip(e,'<b>'+r[1]+'</b> '+r[0]+'<br>'+pc(c)+T('，市值 ',', market cap ')+Z.usd(r[2]))};a.onpointerleave=function(){tip()};tm.appendChild(a);TL[r[0]]=a});
function heat(){var small=innerWidth<700,it=D.heat.filter(function(r){return r[3+mode]!==null&&r[3+mode]!==undefined}).map(function(r){return {r:r,v:r[2]}}).sort(function(a,b){return b.v-a.v}).slice(0,small?40:96),on={};
 sq(it,0,0,tm.clientWidth,tm.clientHeight).forEach(function(b){var r=b[0].r,a=TL[r[0]],f=Math.min(34,Math.sqrt(b[3]*b[4])/5.2,b[3]/(r[0].length*.78));on[r[0]]=1;
  a.style.cssText='left:'+b[1]+'px;top:'+b[2]+'px;width:'+b[3]+'px;height:'+b[4]+'px;opacity:1;background-color:'+tone(r[3+mode]);
  a.innerHTML=f<8?'':'<b style="font-size:'+f+'px">'+r[0]+'</b>'+(b[4]>f*2.6&&f>=10?'<span style="font-size:'+Math.max(10,f*.62)+'px">'+pc(r[3+mode])+'</span>':'');a.setAttribute('aria-label',r[1]+' '+pc(r[3+mode]))});
 D.heat.forEach(function(r){if(!on[r[0]]){TL[r[0]].style.opacity=0;TL[r[0]].style.pointerEvents='none'}});
 var u=D.updn,md=D.usd.slice(5).split('-'),dt=T(+md[0]+' 月 '+ +md[1]+' 日',new Date(D.usd+'T12:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric'})),U='<b class="up n">'+u[0]+'</b>',N='<b class="dn n">'+u[1]+'</b>';
 $('hs').innerHTML=mode?T('收盘以后，Hyperliquid 上的美股合约还在交易。颜色是相对上一个收盘的涨跌。','After the close, stock contracts on Hyperliquid keep trading. Colour shows the move since the last close.'):T('面积是市值，颜色是涨跌。'+dt+'收盘，'+u[2]+' 只成分股里 '+U+' 只上涨，'+N+' 只下跌。','Area is market value, colour is the day\u2019s move. At the '+dt+' close, '+U+' of '+u[2]+' index members rose and '+N+' fell.');
 $('hn').innerHTML=(mode?T('只列有暗盘合约且有市值数据的 '+it.length+' 只，更新于 ','The '+it.length+' names with an after-hours contract and a market value, updated ')+new Date(D.ahu).toLocaleString(T('zh-CN','en-US'),{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'}):T('显示市值最大的 '+it.length+' 只，谷歌只取 A 类','The '+it.length+' largest by market value; Alphabet class A only'))+T('。','.')+'<a class="go" style="margin-left:14px;font-size:inherit" href="'+P+(mode?'/us/after-hours/">'+T('美股暗盘','After hours'):'/stock/list/">'+T('全部个股','All stocks'))+'</a>'}
if(Z.share){(function(){var g=$('sg'),d=document.createElement('div');d.className='ctl';g.parentNode.insertBefore(d,g);d.appendChild(g);d.appendChild(Z.share(T('美股热力图','US stock map'),function(){
 var it=D.heat.filter(function(r){return r[3+mode]!==null&&r[3+mode]!==undefined}).sort(function(a,b){return b[2]-a[2]});
 return {file:T('美股热力图-','us-stock-map-')+(mode?T('暗盘','after-hours'):D.usd),title:mode?T('美股热力图：暗盘','US stock map, after hours'):T('美股热力图','US stock map'),url:'zxcapitalgroup.com'+(mode?P+'/us/after-hours':P),sub:$('hs').textContent.trim(),
  plot:function(w,wide){var h=wide?430:560;return {h:h,html:ZShare.map(w,h,[{k:it.slice(0,wide?96:60).map(function(r){return {n:r[0],v:r[2],c:r[3+mode]}})}],3)}}}}))})()}
$('sg').onclick=function(e){var b=e.target.closest('button');if(!b)return;mode=+b.dataset.m;[].forEach.call(this.children,function(x){x.classList.toggle('on',x===b)});heat()};

/* ---------- asset ranking ---------- */
var rp=0,RN=[T('今年以来','This year'),T('近三年','Over three years'),T('近十年','Over ten years')];
function assets(){return D.ret.rows.filter(function(r){return r[4+rp]!==null}).map(function(r){return {k:r[0],n:r[1],c:r[2],u:r[3],v:r[4+rp]}})}
function ranking(){var I=assets(),sp=ZRank.sky($('sky'),I);$('rs').innerHTML=ZRank.say(I,RN[rp]);
 $('rn').innerHTML=ZRank.legend(I).map(function(l){return '<span style="display:inline-block;margin-right:14px"><i class="kd" style="--c:'+l[1]+'"></i>'+l[0]+'</span>'}).join('')+'<span style="margin-right:18px">'+T((sp?'单位 %，':'')+'截至 '+D.ret.asof+'，按倍数画柱子',(sp?'In percent, ':'')+'to '+D.ret.asof+', bars follow the multiple')+'</span>'}
Z.seg($('rg'),function(v){rp=+v;ranking()});
if(Z.share)$('rc').appendChild(Z.share(T('大类资产排行','Asset returns, ranked'),function(){var I=assets();return {file:T('资产排行-','asset-returns-')+RN[rp].replace(/\s/g,'-').toLowerCase()+'-'+D.ret.asof,title:T('大类资产排行：','Asset returns, ranked: ')+RN[rp].toLowerCase(),url:'zxcapitalgroup.com'+P+'/returns',
 sub:T('截至 '+D.ret.asof+'，各按自己的货币计价。长短按倍数画。','To '+D.ret.asof+', each in its own currency. Bars follow the multiple.'),legend:ZRank.legend(I),side:innerWidth>700,plot:function(w,wide){return wide?ZRank.still(I,w):ZRank.draw(I,w)}}}));

/* ---------- memory ---------- */
function chips(w,h){var M=D.mem,v=M.v.concat(M.now),mx=Math.max.apply(0,v)*1.08,pk=v.indexOf(Math.max.apply(0,M.v)),lb=M.m.concat(M.d.slice(0,7));
 function x(i){return i/(v.length-1)*(w-26)}function y(a){return h-24-a/mx*(h-40)}
 var p=v.map(function(a,i){return (i?'L':'M')+x(i).toFixed(1)+' '+y(a).toFixed(1)}).join(''),o='<path d="'+p+'L'+x(v.length-1)+' '+h+'L0 '+h+'Z" fill="#a684e6" opacity=".22"/><path d="'+p+'" fill="none" stroke="#c3aef2" stroke-width="3" stroke-linejoin="round"/>';
 [0,12,v.length-1].forEach(function(i){o+='<text class="n" x="'+(x(i)+(i?0:14))+'" y="'+(h-8)+'" font-size="12" fill="#b3b6da" text-anchor="'+(i===0?'start':i===12?'middle':'end')+'">'+lb[i]+'</text>'});
 return {v:v,lb:lb,pk:pk,x:x,html:o+'<circle cx="'+x(v.length-1)+'" cy="'+y(M.now)+'" r="6" fill="#7cd6f0" stroke="#20234a" stroke-width="2"/>'}}
function memory(){var M=D.mem,s=$('mm'),w=s.clientWidth,h=s.clientHeight,c=chips(w,h),v=c.v,lb=c.lb,pk=c.pk,x=c.x,o=c.html;
 $('mb').innerHTML=fmt(M.now,0)+'<small class="'+cl(M.now-v[pk])+'">'+T('比 '+(+lb[pk].slice(5))+' 月高点 '+pc((M.now/v[pk]-1)*100,1),pc((M.now/v[pk]-1)*100,1)+' from the '+lb[pk]+' high')+'</small>';
 o+='<line id="mx" y1="0" y2="'+h+'" stroke="#b3b6da" visibility="hidden"/>';
 s.setAttribute('viewBox','0 0 '+w+' '+h);s.innerHTML=o;
 s.onpointermove=function(e){var r=s.getBoundingClientRect(),i=Math.max(0,Math.min(v.length-1,Math.round((e.clientX-r.left)/(w-26)*(v.length-1)))),l=$('mx');l.setAttribute('x1',x(i));l.setAttribute('x2',x(i));l.setAttribute('visibility','visible');tip(e,(i===v.length-1?M.d:lb[i])+'<br><b>'+fmt(v[i],0)+'</b>')};
 s.onpointerleave=function(){tip();$('mx').setAttribute('visibility','hidden')}}

/* ---------- HK IPO ---------- */
function ipo(){var hn=new Date(Date.now()+288e5).toISOString().slice(0,16).replace('T',' '),end=function(r){return r[4]&&r[4]!=='open'||r[3]<=hn},a=D.ipo.slice().sort(function(x,y){return end(x)-end(y)||y[2]-x[2]}).slice(0,6),m=a.reduce(function(t,r){return Math.max(t,r[2])},1);
 $('ipo').innerHTML=a.map(function(r){return '<li'+(end(r)?' class="end"':'')+' style="--w:'+r[2]/m*100+'%"><a href="'+P+'/hk/ipo/">'+T('',r[0]+' ')+r[1]+(end(r)?'<small>'+T('已截止','closed')+'</small>':'')+'</a><b class="n">'+fmt(r[2],r[2]<100?1:0)+T(' 倍','x')+'</b></li>'}).join('')||'<li>'+T('目前没有正在招股的新股','No offers are open right now')+'</li>'}

/* ---------- convertible bonds ---------- */
function scatter(w,h,live){var x0=80,x1=260,y1=160,o='',L=44,B=30;
 function x(v){return L+(Math.max(x0,Math.min(x1,v))-x0)/(x1-x0)*(w-L-18)}function y(v){return h-B-Math.max(0,Math.min(y1,v))/y1*(h-B-14)}
 [100,150,200,250].forEach(function(v){o+='<line x1="'+x(v)+'" x2="'+x(v)+'" y1="8" y2="'+(h-B)+'" stroke="#2b2e58"/><text class="n" x="'+x(v)+'" y="'+(h-11)+'" font-size="12" fill="#8487b3" text-anchor="middle">'+v+T(' 元','')+'</text>'});
 [0,50,100,150].forEach(function(v){o+='<text class="n" x="'+(L-8)+'" y="'+(y(v)+4)+'" font-size="12" fill="#8487b3" text-anchor="end">'+v+'%</text>'});
 var lowest=D.cb.slice().sort(function(a,b){return a[1]+a[2]-b[1]-b[2]}).slice(0,30);
 D.cb.slice().sort(function(a,b){return lowest.indexOf(a)-lowest.indexOf(b)}).forEach(function(b){var hot=lowest.indexOf(b)>=0,X=x(b[1]),Y=y(b[2]);if(live){b.x=X;b.y=Y}o+='<circle cx="'+X.toFixed(1)+'" cy="'+Y.toFixed(1)+'" r="'+(hot?5:4)+'" fill="'+(hot?'#7cd6f0':'#a684e6')+'" opacity="'+(hot?1:.5)+'"/>'});return o}
function bonds(){var s=$('cb'),w=s.clientWidth,h=s.clientHeight;
 $('cbp').textContent=T(D.cb.length+' 只在市转债。越靠左下，价格越低、跟正股越紧，亮点是双低值最小的 30 只，超出坐标的画在边上。',D.cb.length+' bonds trading. Across: price in yuan. Up: premium over the shares. Bright dots are the 30 cheapest on both; anything off the chart sits on its edge.');
 s.setAttribute('viewBox','0 0 '+w+' '+h);s.innerHTML=scatter(w,h,1);
 s.onpointermove=function(e){var r=s.getBoundingClientRect(),px=e.clientX-r.left,py=e.clientY-r.top,n=null,d=400;D.cb.forEach(function(b){var q=(b.x-px)*(b.x-px)+(b.y-py)*(b.y-py);if(q<d){d=q;n=b}});s.n=n;s.style.cursor=n?'pointer':'';tip(e,n&&'<b>'+n[0]+'</b><br>'+T(n[1]+' 元，溢价率 '+n[2]+'%',n[1]+' yuan, premium '+n[2]+'%'))};
 s.onpointerleave=function(){tip()};s.onclick=function(){if(s.n)location.href='/zh/cb/'+s.n[3]+'/'}}

/* ---------- home prices ---------- */
var hs=[[58,58,120],[138,111,220],[124,214,240],[255,255,255]];
function homes(){var c=$('ho'),k=Math.min(2,devicePixelRatio||1),w=c.clientWidth,h=c.clientHeight,g=c.getContext('2d');c.width=w*k;c.height=h*k;g.scale(k,k);
 $('hop').textContent=T('每个点是一小片地区的挂牌价中位数，汇总自 '+fmt(HS.nzip,0)+' 个邮编，'+(+HS.red.slice(5))+' 月数据。','Each dot is the median asking price in a small area, from '+fmt(HS.nzip,0)+' zip codes, '+new Date(HS.red+'-15').toLocaleDateString('en-US',{month:'long',year:'numeric'})+'.');
 function al(lo,la){var n=.6029,C=1.3488,r=Math.sqrt(C-2*n*Math.sin(la*rad))/n,r0=Math.sqrt(C-2*n*Math.sin(37.5*rad))/n,t=n*(lo+96)*rad;return [r*Math.sin(t),r0-r*Math.cos(t)]}
 var sc=Math.min(w/.86,h/.53);HS.home.slice().sort(function(a,b){return a[2]-b[2]}).forEach(function(p){var q=al(p[1]*.3,p[0]*.3),t=Math.max(0,Math.min(1,Math.log(p[2]/200)/Math.log(5)))*3,i=Math.min(2,Math.floor(t)),f=t-i,a=hs[i],b=hs[i+1];
  g.fillStyle='rgb('+[0,1,2].map(function(z){return Math.round(mix(a[z],b[z],f))}).join(',')+')';g.beginPath();g.arc(w/2+q[0]*sc,h/2-q[1]*sc+6,sc*.0019*(1+t*.16),0,7);g.fill()})}

/* ---------- strategies ---------- */
(function(){var S=D.st,lo=-25,hi=25,z=[[-25,-10,T('投 3 倍','3x'),'#8f74de'],[-10,-5,T('2 倍','2x'),'#a994e6'],[-5,0,T('1.5 倍','1.5x'),'#c0b0ee'],[0,10,T('照常投 1 倍','1x as usual'),'#d2c8f3'],[10,25,T('投一半','half'),'#f4f2fc']];
 function p(v){return (Math.max(lo,Math.min(hi,v))-lo)/(hi-lo)*100}function dv(v){return T((v<0?'低于':'高于')+'年线 '+Math.abs(v)+'%',Math.abs(v)+'% '+(v<0?'below':'above')+' average')}
 $('sc').innerHTML=z.map(function(a){return '<div class="zn n" style="left:'+p(a[0])+'%;width:'+(p(a[1])-p(a[0]))+'%;background:'+a[3]+'">'+a[2]+'</div>'}).join('')+
  [-10,-5,0,10].map(function(v){return '<span class="ax n'+(v?'':' z')+'" style="left:'+p(v)+'%">'+(v?pc(v,0):T('年线','average'))+'</span>'}).join('')+
  [[T('黄金','Gold'),S.gold],[T('标普 500','S&P 500'),S.spx]].map(function(a){var x=p(a[1].dev);return '<div class="pt'+(x>70?' r':'')+'" style="left:'+x+'%"><div><b>'+a[0]+'</b><span class="n">'+dv(a[1].dev)+'</span></div></div>'}).join('');
 /* two labels that would touch: the second goes under the bar */
 function part(){var c=$('sc'),e=c.querySelectorAll('.pt'),a,b;e[1].classList.remove('b');c.classList.remove('two');a=e[0].firstChild.getBoundingClientRect();b=e[1].firstChild.getBoundingClientRect();
  if(a.left<b.right+10&&b.left<a.right+10){e[1].classList.add('b');c.classList.add('two')}}
 part();addEventListener('resize',part);if(document.fonts)document.fonts.ready.then(part);
 function mon(s){return new Date(s.this_month+'T12:00Z').toLocaleDateString('en-US',{month:'long'})}
 function card(n,s){return '<div><h3>'+n+T('：本月投 '+s.this_mult+' 倍',': '+s.this_mult+'x this month')+'</h3><div class="vs n"><div><b>'+s.irr+'%</b>'+T('按规则定投，年化','a year, by the rule')+'</div><div><b>'+s.irr_plain+'%</b>'+T('普通定投，年化','a year, plain monthly')+'</div></div><p>'+T((+s.this_month.slice(5,7))+' 月定投日'+dv(s.this_dev)+'。回测 '+s.start+' 年至今，总投入比普通定投多 '+s.extra+'%。','On the '+mon(s)+' buying day it was '+Math.abs(s.this_dev)+'% '+(s.this_dev<0?'below':'above')+' its 250-day average. Backtested since '+s.start+'; the rule puts in '+s.extra+'% more money than plain monthly buying.')+'</p></div>'}
 var N={cbl:T('Coinbase USDC 借出','Coinbase USDC lending'),rh:'Robinhood USDG',ena:'Ethena sUSDe',kr:'Kraken',cb:T('Coinbase 持有','Coinbase holding')},st=S.stable,mx=st[st.best].apy;
 $('s3').innerHTML=card(T('黄金','Gold'),S.gold)+card(T('标普 500','S&P 500'),S.spx)+'<div><h3>'+T('稳定币：放在利率最高的一家','Stablecoins: wherever pays most')+'</h3><div class="rt n">'+st.order.map(function(k){return '<span>'+N[k]+'</span><i'+(k===st.best?' class="t"':'')+' style="width:'+st[k].apy/mx*100+'%"></i><b>'+st[k].apy.toFixed(2)+'%</b>'}).join('')+'</div></div>';
 $('sn').textContent=T('年化是历史回测里按月定投的内部收益率，含分红，未计税费，过去不代表未来。稳定币利率随时变动，借贷有合约风险，也没有存款保险。数据截至 '+S.asof+'。','Yearly figures are the backtested money-weighted return of monthly buying, dividends included, before tax and fees; the past does not predict the future. Stablecoin rates change at any time, lending carries contract risk and there is no deposit insurance. Data as of '+S.asof+'.')})();

/* ---------- pictures to save or share ---------- */
if(Z.share)(function(){var TX='#f0f1ff',MID='#b3b6da',DIM='#8f92bd',UPV='var(--up)',DNV='var(--dn)',U='zxcapitalgroup.com'+P;
 function tint(v){return v>0?UPV:v<0?DNV:MID}
 function stamp(){return new Date().toLocaleString(T('zh-CN','en-US'),{timeZone:ATZ,month:T('numeric','short'),day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})}
 function when(){return T('北京时间 '+stamp(),stamp()+', New York time')}
 function put(e,label,spec){var b=Z.share(label,spec);b.classList.add('ps');e.appendChild(b)}
 /* the world laid flat: land in dots, a disc on each market, and every index listed below */
 put(document.querySelector('.hc'),T('全球主要股指','World stock indexes'),function(){return {file:T('全球股指','world-indexes'),title:T('全球主要股指','World stock indexes'),url:U,sub:when()+T('。圆越大，涨跌越大。','. The bigger the disc, the bigger the move.'),legend:[[T('涨','Up'),UPV],[T('跌','Down'),DNV]].map(function(k){return [k[0],getComputedStyle(document.documentElement).getPropertyValue(k[1].slice(4,-1)).trim()]}),
  plot:function(w,wide){var X=ZShare.text,k=w/360,h=128*k,d='',r=Math.max(.8,k*.62),o='',used=[];function x(v){return (v+180)*k}function y(v){return (74-v)*k}
   for(var i=0;i<HS.dots.length;i+=2)if(HS.dots[i+1]>-54&&HS.dots[i+1]<74)d+='M'+(x(HS.dots[i])-r).toFixed(1)+' '+y(HS.dots[i+1]).toFixed(1)+'a'+r.toFixed(1)+' '+r.toFixed(1)+' 0 1 0 '+(2*r).toFixed(1)+' 0a'+r.toFixed(1)+' '+r.toFixed(1)+' 0 1 0 '+(-2*r).toFixed(1)+' 0';
   o='<path d="'+d+'" style="fill:#5b56a8;stroke:none"/>';
   var M=ORD.map(function(c){return {m:MK[c],q:D.q[MK[c].k]}});M.forEach(function(a){a.x=x(a.m.ll[0]);a.y=y(a.m.ll[1]);a.r=(wide?5:3)+Math.min(3,Math.abs(a.q.pct))*(wide?3:1.6);used.push([a.x-a.r,a.y-a.r,a.x+a.r,a.y+a.r])});
   M.forEach(function(a){o+='<circle cx="'+a.x.toFixed(1)+'" cy="'+a.y.toFixed(1)+'" r="'+a.r.toFixed(1)+'" style="fill:'+tint(a.q.pct)+';stroke:#0c0d20;stroke-width:1.5"/>'});
   if(wide)M.forEach(function(a){var t=a.m.c+' '+pc(a.q.pct),W=a.m.c.length*(Z.zh?13:7.4)+48,p=[[a.x+a.r+5,a.y+5],[a.x-a.r-5-W,a.y+5],[a.x-W/2,a.y-a.r-6],[a.x-W/2,a.y+a.r+16],[a.x+a.r+4,a.y+18],[a.x+a.r+4,a.y-9]].filter(function(p){var b=[p[0],p[1]-12,p[0]+W,p[1]+3];return b[0]>0&&b[2]<w&&!used.some(function(u){return b[0]<u[2]&&u[0]<b[2]&&b[1]<u[3]&&u[1]<b[3]})})[0];if(p){used.push([p[0],p[1]-12,p[0]+W,p[1]+3]);o+=X(p[0],p[1],t,13,700,TX)}});
   var n=wide?4:2,g=wide?26:20,cw=(w-g*(n-1))/n,rh=wide?46:43,rows=Math.ceil(M.length/n);
   M.forEach(function(a,i){var X0=(i%n)*(cw+g),Y0=h+18+Math.floor(i/n)*rh;o+=ZShare.rect(X0,Y0,cw,1,'#2b2e58')+X(X0,Y0+19,a.m.n,wide?14:12.5,700,TX)+X(X0,Y0+35,a.m.c,11,400,DIM)+X(X0+cw,Y0+19,pc(a.q.pct),wide?15:13.5,700,tint(a.q.pct),'end')+X(X0+cw,Y0+35,fmt(a.q.p,0),11,500,MID,'end')});
   return {h:h+18+rows*rh,html:o}}}});
 /* the relay, all lanes one under the other */
 var rh=document.querySelector('#relay h2');Z.row(rh,Z.share(rh.textContent,function(){return {file:T('24小时市场接力','market-relay'),title:rh.textContent,url:U,sub:T('从悉尼开盘到纽约收盘，横轴是北京时间，蓝线是现在。','From the open in Sydney to the close in New York, on New York time. The blue line is now.'),
  plot:function(w,wide){var X=ZShare.text,R=ZShare.rect,l=wide?112:0,v=wide?170:0,H=wide?46:66,o='',gw=w-l-v,x=l+ax(wall(ATZ,Date.now()).m)/1440*gw;
   LN.forEach(function(L,i){var y=i*H,q=D.q[L.k[L.a]],n=L.n+(L.l.length>1?T('·',', ')+L.l[L.a]:''),b=wide?y+28:y+16;o+=R(0,y,w,1,'#2b2e58')+curve(L,gw,wide?H:42,l,wide?y:y+22)+X(0,b,wide?L.n:n,wide?15:13.5,700,TX)+X(w,b,pc(q.pct),wide?15:13.5,700,tint(q.pct),'end')+X(w-(wide?72:66),b,fmt(q.p,L.d===undefined?2:L.d),wide?14:12.5,600,TX,'end')});
   var h=LN.length*H;o+=R(x-1,0,2,h,'#7cd6f0');for(var i=0;i<=24;i+=wide?3:6)o+=X(l+i/24*gw,h+18,hm(A0+i*60),11,400,DIM,i===0?'start':i===24?'end':'middle');return {h:h+24,html:o}}}}));
 var pn=function(id){return $(id).closest('.pn').querySelector('.tx')};
 put(pn('mm'),T('存储芯片价格','Memory chip prices'),function(){var c=chips(400,200),M=D.mem,g=(M.now/c.v[c.pk]-1)*100;return {file:T('存储芯片价格','memory-prices'),title:T('存储芯片价格指数','Memory chip price index'),url:U+'/industry/memory',num:[fmt(M.now,0),pc(g,1),tint(g),T('比 '+(+c.lb[c.pk].slice(5))+' 月高点，'+M.d,'from the '+c.lb[c.pk]+' high, '+M.d)],sub:T('2024 年 12 月为 100','December 2024 = 100'),plot:function(w,wide){var h=wide?330:250;return {h:h,html:chips(w,h).html}}}});
 put($('ipo').closest('.pn').querySelector('.tx'),T('港股打新','Hong Kong IPOs'),function(){var a=D.ipo.filter(function(r){return r[2]}).sort(function(x,y){return y[2]-x[2]}).slice(0,12);if(!a.length)return T('目前没有正在招股的新股，有了再来分享。','No offers are open right now.');
  return {file:T('港股孖展倍数','hk-ipo-margin'),title:T('港股新股孖展认购倍数','Hong Kong IPOs, margin cover'),url:U+'/hk/ipo',sub:when(),plot:function(w,wide){return ZShare.rows(w,a.map(function(r){return {n:T(r[1],r[0]+' '+r[1]),v:Math.max(.004,r[2]/a[0][2]),t:fmt(r[2],r[2]<100?1:0)+T(' 倍','x')}}),wide)}}});
 put(pn('cb'),T('可转债','Convertible bonds'),function(){return {file:T('可转债双低','convertible-bonds'),title:T('可转债：价格和转股溢价率','Chinese convertible bonds: price and premium'),url:'zxcapitalgroup.com/zh/cb',sub:$('cbp').textContent,plot:function(w,wide){var h=wide?430:400;return {h:h,html:scatter(w,h)}}}});
 put(pn('ho'),T('美国房价','US home prices'),function(){return {file:T('美国房价','us-home-prices'),title:T('美国各地房子卖多少钱','What homes cost across the United States'),url:U+'/realestate/map',sub:$('hop').textContent,legend:[['$200k','#3a3a78'],['$450k','#a77ce0'],['$1M+','#ffffff']],
  plot:function(w,wide){var A=.6029,C=1.3488,r0=Math.sqrt(C-2*A*Math.sin(37.5*rad))/A,sc=wide?Math.min(w/.84,470/.53):w/.84,h=sc*.53,B={};
   HS.home.forEach(function(p){var r=Math.sqrt(C-2*A*Math.sin(p[0]*.3*rad))/A,t=A*(p[1]*.3+96)*rad,u=Math.round(Math.max(0,Math.min(1,Math.log(p[2]/200)/Math.log(5)))*24),d=sc*.0019*(1+u/48);
    (B[u]=B[u]||[]).push('M'+(w/2+r*Math.sin(t)*sc-d).toFixed(1)+' '+(h/2-(r0-r*Math.cos(t))*sc+5).toFixed(1)+'a'+d.toFixed(2)+' '+d.toFixed(2)+' 0 1 0 '+(2*d).toFixed(2)+' 0a'+d.toFixed(2)+' '+d.toFixed(2)+' 0 1 0 '+(-2*d).toFixed(2)+' 0')});
   return {h:h,html:Object.keys(B).sort(function(a,b){return a-b}).map(function(u){var t=u/8,i=Math.min(2,Math.floor(t)),f=t-i;return '<path d="'+B[u].join('')+'" style="stroke:none;fill:rgb('+[0,1,2].map(function(j){return Math.round(mix(hs[i][j],hs[i+1][j],f))}).join(',')+')"/>'}).join('')}}}});
 var sh=document.querySelector('#st h2');Z.row(sh,Z.share(sh.textContent,function(){var S=D.st;return {file:T('加码定投','buy-more-when-cheap'),title:sh.textContent,url:U,sub:T('价格低于 250 日均线就多投，高出太多就减半。数据截至 '+S.asof+'，回测不代表未来。','Buy more the further the price is below its 250-day average, half when far above. As of '+S.asof+'; a backtest, not a promise.'),
  plot:function(w,wide){var X=ZShare.text,R=ZShare.rect,lo=-25,hi=25,o='',Y=wide?64:60,z=[[-25,-10,T('3 倍','3x'),'#8f74de'],[-10,-5,T('2 倍','2x'),'#a994e6'],[-5,0,T('1.5 倍','1.5x'),'#c0b0ee'],[0,10,T('1 倍','1x'),'#d2c8f3'],[10,25,T('一半','half'),'#f4f2fc']],x=function(v){return (Math.max(lo,Math.min(hi,v))-lo)/(hi-lo)*w},A=[[T('黄金','Gold'),S.gold],[T('标普 500','S&P 500'),S.spx]];
   z.forEach(function(a){o+=R(x(a[0]),Y,x(a[1])-x(a[0])-1,44,a[3],2)+X((x(a[0])+x(a[1]))/2,Y+27,a[2],wide?14:11.5,700,'#15162f','middle')});
   [-10,-5,0,10].forEach(function(v){o+=X(x(v),Y+61,v?pc(v,0):T('年线','average'),11,500,MID,'middle')});
   A.forEach(function(a,i){var p=x(a[1].dev),e=p>w*.6,t=a[0]+' '+pc(a[1].dev,1),y=i?16:38;o+=R(p-1,y-10,2,Y-y+18,i?'#7cd6f0':'#f2b56b')+X(e?p-8:p+8,y,t,wide?15:13,700,i?'#7cd6f0':'#f2b56b',e?'end':'start')});
   var y0=Y+92,n=wide?2:1,cw=(w-(n-1)*36)/n;A.forEach(function(a,i){var x0=(i%n)*(cw+36),y=y0+Math.floor(i/n)*96;o+=R(x0,y,cw,1,'#2b2e58')+X(x0,y+24,a[0]+T('：本月投 '+a[1].this_mult+' 倍',': '+a[1].this_mult+'x this month'),wide?16:14.5,700,TX)+X(x0,y+58,a[1].irr+'%',26,800,TX)+X(x0,y+76,T('按规则定投，年化','a year, by the rule'),11.5,400,MID)+X(x0+cw/2,y+58,a[1].irr_plain+'%',26,800,MID)+X(x0+cw/2,y+76,T('普通定投，年化','a year, plain monthly'),11.5,400,MID)});
   return {h:y0+(wide?88:184),html:o}}}}))})();

/* ---------- live refresh ---------- */
var IX=[['spx','usINX','us.INX','us'],['ndx','usIXIC','us.IXIC','us'],['dji','usDJI','us.DJI','us'],['sh','sh000001','sh000001','cn'],['sz','sz399001','sz399001','cn'],['cy','sz399006','sz399006','cn'],['hs300','sh000300','sh000300','cn'],['hsi','hkHSI','hkHSI','hk']],MN={us:'UsMinute',cn:'minute',hk:'hkMinute'},GZ=[['syd','gzS51'],['tyo','gzN225'],['sel','gzKS11'],['tpe','gzTWII'],['sin','gzFTSTI'],['bom','gzENSEX'],['lon','gzFTSE'],['fra','gzGDAXI'],['par','gzFCHI'],['sao','gzIBOV']];head();
function at(s,m){var d=(s||'').replace(/\D/g,'');if(d.length<12)return 0;return Date.UTC(+d.slice(0,4),d.slice(4,6)-1,+d.slice(6,8),+d.slice(8,10),+d.slice(10,12))-288e5+shift(m,'Asia/Shanghai')*6e4}
function js(u){return fetch(u,{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json()})}
function quotes(){return fetch('https://qt.gtimg.cn/q='+IX.concat(GZ).map(function(x){return x[1]}).join(','),{cache:'no-store'}).then(function(r){return r.arrayBuffer()}).then(function(b){var s=new TextDecoder('gbk').decode(b);
 IX.forEach(function(x){var m=s.match(new RegExp('v_'+x[1]+'="([^"]*)"'));if(!m)return;var f=m[1].split('~');if(+f[3])D.q[x[0]]={p:+f[3],prev:+f[4],pct:+f[32],at:at(f[30],x[3])}});
 GZ.forEach(function(x){var m=s.match(new RegExp('v_'+x[1]+'="([^"]*)"'));if(!m)return;var f=m[1].split('~'),a=at(f[2],'cn'),l=D.line[x[0]]||[];if(!+f[3])return;D.q[x[0]]={p:+f[3],prev:+f[3]-f[4],pct:+f[5],at:a};if(l.length&&a/1e3>l[l.length-1][0]+60&&a/1e3-l[l.length-1][0]<3e4)l.push([a/1e3,+f[3]])})}).catch(function(){})}
function minutes(){return Promise.all(IX.map(function(x){return js('https://web.ifzq.gtimg.cn/appstock/app/'+MN[x[3]]+'/query?code='+x[2]).then(function(r){var a=r.data[x[2]].data.data;if(a.length>1)D.line[x[0]]=a.map(function(s){var f=s.split(' ');return [(+f[0].slice(0,2))*60+(+f[0].slice(2)),+f[1]]})}).catch(function(){})}))}
function coin(k,p){var u='https://api.exchange.coinbase.com/products/'+p;return Promise.all([js(u+'/stats'),js(u+'/candles?granularity=900'),k==='gold'?js('https://api.gold-api.com/price/XAU'):null]).then(function(r){var l=+r[0].last,o=+r[0].open,v=r[2]?+r[2].price:l;
 D.q[k]={p:v,prev:o*v/l,pct:(l/o-1)*100};D.line[k]=r[1].slice(0,96).reverse().map(function(c){return [c[0],c[4]*v/l]})}).catch(function(){})}
var n=0;function tick(){if(document.hidden)return;Promise.all([quotes(),n++%2?0:minutes(),coin('btc','BTC-USD'),coin('gold','PAXG-USD')]).then(function(){head();relay()})}
function slow(){js('/data/hkipo_margin.json').then(function(r){D.ipo=Object.keys(r.rows).map(function(k){var v=r.rows[k];return [k,v.name,v.rate,v.close,v.phase]}).filter(function(v){return v[4]!=='done'&&v[2]});ipo()}).catch(function(){});
 js('/data/afterhours.json').then(function(r){var m={};r.rows.forEach(function(x){m[x.t]=x.chg});D.heat.forEach(function(h){if(m[h[0]]!==undefined)h[4]=m[h[0]]});D.ahu=r.updated;if(mode)heat()}).catch(function(){});
 /* Tencent has no intraday bars for these ten indexes; a scheduled job saves them from Yahoo */
 js('/data/home_lines.json').then(function(r){GZ.forEach(function(x){var a=r.line[x[0]],b=D.line[x[0]]||[];if(a&&a.length&&(!b.length||a[a.length-1][0]>=b[b.length-1][0]))D.line[x[0]]=a});relay()}).catch(function(){})}
function all(){relay();heat();ranking();memory();bonds();homes()}
ipo();all();region(Math.max(0,[0,1,2].filter(function(r){return ORD.some(function(k){return MK[k].r===r&&ST[k].open})})[0]||0));requestAnimationFrame(frame);tick();slow();setInterval(tick,3e4);setInterval(slow,6e5);
var rz;addEventListener('resize',function(){clearTimeout(rz);rz=setTimeout(all,150)});
})();
