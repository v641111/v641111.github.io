/* /wechat-cover/: article covers for three columns of the WeChat account. Drawn in the browser, nothing is uploaded. */
(function(Z){var $=Z.$,PETALS='',LOGO=null;
var INK='#0c0d20',TX='#f0f1ff',MID='#b3b6da',CJK='"Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif';
/* a: accent; glow: three lights (x, y, radius as shares of the picture, colour, strength) */
var K={
 hk:{n:'港股打新',sq:'港股\n打新',t:'港股打新',s:'新股分析、认购计划、中签率',a:'#7cd6f0',base:['#2f4fa8','#1c2a66'],glow:[[.86,.1,.62,'48,122,214',.6],[.3,-.2,.5,'63,190,214',.24],[0,1.1,.5,'92,88,214',.34]]},
 us:{n:'美股',sq:'美股',t:'美股',s:'收盘复盘、热门个股、美股打新',a:'#b79bf2',base:['#6a49c4','#2c2468'],glow:[[.86,.1,.62,'122,88,214',.66],[.3,-.2,.5,'63,120,214',.24],[0,1.1,.5,'122,88,214',.32]]},
 cn:{n:'A股',sq:'A股',t:'A股',s:'大盘、个股、策略',a:'#ff8a7a',base:['#8e2f6c','#3c1f58'],glow:[[.86,.1,.62,'206,66,120',.52],[.3,-.2,.5,'140,88,214',.26],[0,1.1,.5,'122,70,200',.34]]}};
function rnd(s){return function(){s=(s*1103515245+12345)%2147483648;return s/2147483648}}
function pic(s){return new Promise(function(ok){var i=new Image();i.onload=function(){ok(i)};i.src=s})}
/* ---- what fills the pinwheel: a draw of lots, a market map, candles ---- */
var FILL={
 hk:function(c,x,y,S){var r=rnd(11),p=S/25;for(var i=0;i<26;i++)for(var j=0;j<26;j++){var X=x+(j+.5)*p,Y=y+(i+.5)*p,on=r()<.17;c.globalAlpha=1;
  if(on){c.fillStyle='rgba(124,214,240,.28)';c.beginPath();c.arc(X,Y,p*.56,0,7);c.fill();c.fillStyle='#a9ecff'}else c.fillStyle='rgba(150,176,255,.3)';c.beginPath();c.arc(X,Y,p*(on?.36:.27),0,7);c.fill()}},
 us:function(c,x,y,S){var r=rnd(5),g=S/170,P=['#8f6fe0','#a98af0','#6f8df0','#6fc7ee','#5a45b4','#c3a8ff','#4b57c0'];(function cut(X,Y,W,H,n){if(n<1||W*H<S*S/700||(n<3&&r()<.2)){c.fillStyle=P[Math.floor(r()*P.length)];c.globalAlpha=.5+r()*.5;c.fillRect(X+g,Y+g,W-2*g,H-2*g);return}
  var k=.38+r()*.24;if(W>H){cut(X,Y,W*k,H,n-1);cut(X+W*k,Y,W*(1-k),H,n-1)}else{cut(X,Y,W,H*k,n-1);cut(X,Y+H*k,W,H*(1-k),n-1)}})(x,y,S,S,7);c.globalAlpha=1},
 cn:function(c,x,y,S){var r=rnd(37),n=21,p=S/n;for(var k=-2;k<9;k++){var v=0;for(var i=0;i<n;i++){var a=v,b=Math.max(-.05,Math.min(.05,a*.5+(r()-.5)*.17)),up=r()<.66;v=b;var h=.022+Math.abs(a-b)*.75,t=.42+k*.185-.42*i/n+b*.7-h/2,X=x+(i+.5)*p;
  c.fillStyle=up?'#ff6a76':'#45d6a0';c.fillRect(X-p*.05,y+(t-.008-r()*.022)*S,p*.1,(h+.02+r()*.022)*S);c.fillRect(X-p*.33,y+t*S,p*.66,h*S)}}}};
function wheel(c,k,cx,cy,S,turn){var p=new Path2D(PETALS),m=c.getTransform(),z=S/116.6;c.save();c.translate(cx,cy);c.rotate(turn);c.scale(z,z);c.translate(-582.6,-235.4);
 c.shadowColor='rgba(6,7,24,.55)';c.shadowBlur=S*.09*m.a;c.fillStyle=K[k].base[1];c.fill(p);c.shadowBlur=0;c.shadowColor='transparent';c.clip(p);c.setTransform(m);
 var g=c.createLinearGradient(cx-S/2,cy-S/2,cx+S/2,cy+S/2);g.addColorStop(0,K[k].base[0]);g.addColorStop(1,K[k].base[1]);c.fillStyle=g;c.fillRect(cx-S/2,cy-S/2,S,S);FILL[k](c,cx-S/2,cy-S/2,S);
 g=c.createLinearGradient(cx,cy-S/2,cx,cy+S/2);g.addColorStop(0,'rgba(255,255,255,.1)');g.addColorStop(.5,'rgba(255,255,255,0)');g.addColorStop(1,'rgba(12,13,32,.45)');c.fillStyle=g;c.fillRect(cx-S/2,cy-S/2,S,S);c.restore()}
function ground(c,k,W,H){c.fillStyle=INK;c.fillRect(0,0,W,H);K[k].glow.forEach(function(q){var x=q[0]*W,y=q[1]*H,r=q[2]*Math.max(W,H*1.5),g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,'rgba('+q[3]+','+q[4]+')');g.addColorStop(1,'rgba('+q[3]+',0)');c.fillStyle=g;c.fillRect(0,0,W,H)})}
function font(c,w,z){c.font=w+' '+z+'px Archivo,'+CJK}
/* breaks between Chinese characters, never inside a number or a Latin word, nor before a closing mark */
function lines(c,t,w,z,max){font(c,w,z);var o=[];t.split('\n').forEach(function(s){var l='';(s.match(/[（「《“]*(?:[\x21-\x7e]+|[\s\S])[，。；、：！？）」》”%]*\s?/g)||[]).forEach(function(m){if(l&&c.measureText((l+m).trim()).width>max){o.push(l.trim());l=''}l+=m});if(l.trim())o.push(l.trim())});return o}
/* the largest size that fits the width, the rows and the height, then the lines evened out so none is left with two characters */
function fit(c,t,w,big,small,max,rows,tall){var z=big,L;for(;z>small;z-=2){L=lines(c,t,w,z,max);if(L.length<=rows&&L.length*z*1.2<=tall&&L.every(function(l){return c.measureText(l).width<=max}))break}L=lines(c,t,w,z,max);
 for(var m=max-6;m>max*.45;m-=6){var N=lines(c,t,w,z,m);if(N.length>L.length||N.some(function(l){return c.measureText(l).width>max}))break;L=N}return [z,L.slice(0,rows)]}
function head(c,k,f,a){var W=900,H=383,x=44;ground(c,k,W,H);wheel(c,k,722,192,452,.35);
 var plain=f.t.trim()===K[k].n,q=fit(c,f.t,900,plain?118:78,34,plain?520:500,plain?1:3,f.s?186:226),z=q[0],lh=z*1.2,n=q[1].length,s=lines(c,f.s,500,22,480)[0]||'';
 c.drawImage(a,x,32,99.4,40);
 var tag=plain?0:36,h=tag+n*lh+(s?40:0),y=Math.max(95,(H+58-h)/2-6);
 if(!plain){font(c,700,23);c.fillStyle=K[k].a;c.fillText(K[k].n,x,y+20);y+=tag}
 c.shadowColor='rgba(12,13,32,.6)';c.shadowBlur=18*c.getTransform().a;font(c,900,z);c.fillStyle=TX;q[1].forEach(function(l,i){c.fillText(l,x-z*.03,y+lh*i+z*.95)});y+=n*lh;
 if(s){font(c,500,22);c.fillStyle=plain?K[k].a:MID;c.fillText(s,x,y+30)}c.shadowBlur=0}
/* shown thumb-sized when an article is forwarded: only the section's name */
function square(c,k,f,a){var W=383,H=383;ground(c,k,W,H);wheel(c,k,303,314,312,-.42);var L=K[k].sq.split('\n'),z=L.length>1?108:126;c.shadowColor='rgba(12,13,32,.75)';c.shadowBlur=26*c.getTransform().a;font(c,900,z);c.fillStyle=TX;L.forEach(function(l,i){c.fillText(l,26-z*.03,z*1.06+(L.length>1?18:14)+i*z*1.12)});c.shadowBlur=0}
var SIZE={head:[900,383,'首图'],square:[383,383,'方图'],both:[1283,383,'二合一']};
function draw(kind,k,f,a){var v=document.createElement('canvas'),c=v.getContext('2d'),q=2,s=SIZE[kind];v.width=s[0]*q;v.height=s[1]*q;c.scale(q,q);c.imageSmoothingQuality='high';if(kind==='square')square(c,k,f,a);else if(kind==='head')head(c,k,f,a);else{c.drawImage(draw('head',k,f,a),0,0,900,383);c.drawImage(draw('square',k,f,a),900,0,383,383)}return v}
/* ---- the page ---- */
var KEY='zx-cover',S={k:'hk',f:{}};try{var o=JSON.parse(localStorage.getItem(KEY));if(o&&K[o.k]&&o.f)S=o}catch(e){}
function now(){var d=K[S.k],f=S.f[S.k]||{};return {t:(f.t||'').trim()||d.n,s:f.s==null?d.s:f.s.trim()}}
function show(){if(!LOGO)return;['head','square'].forEach(function(n){var v=$('c-'+n);v.getContext('2d').drawImage(draw(n,S.k,now(),LOGO),0,0)})}
/* the Chinese font comes in pieces: ask for the pieces these characters need, then draw again */
function paint(){var f=now(),t=f.t+f.s+K[S.k].n;show();Promise.all(['900','700','500'].map(function(w){return document.fonts.load(w+' 40px "Noto Sans SC"',t)}).concat(document.fonts.load('800 40px Archivo',t))).then(show,show)}
function fill(){var d=K[S.k],f=S.f[S.k]||{};$('t').value=f.t||d.n;$('s').value=f.s==null?d.s:f.s;[].forEach.call($('col').children,function(b){b.classList.toggle('on',b.dataset.v===S.k)});paint()}
function keep(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
Z.seg($('col'),function(v){S.k=v;keep();fill()});
var w;$('t').oninput=$('s').oninput=function(){S.f[S.k]={t:$('t').value,s:$('s').value};keep();clearTimeout(w);w=setTimeout(paint,100)};
$('rst').onclick=function(){delete S.f[S.k];keep();fill()};
function png(n){return new Promise(function(ok,no){draw(n,S.k,now(),LOGO).toBlob(function(b){b?ok(b):no()},'image/png')})}
/* the picture goes to the clipboard, ready to paste; the promise is handed over unresolved because Safari wants the write inside the click */
$('cp').onclick=function(e){var b=e.target,n=b.dataset.v;if(!n||!LOGO)return;var t=b.dataset.t||(b.dataset.t=b.textContent);
 function say(x,bad){b.textContent=x;$('ce').hidden=!bad;clearTimeout(b.w);b.w=setTimeout(function(){b.textContent=t},1800)}
 try{navigator.clipboard.write([new ClipboardItem({'image/png':png(n)})]).then(function(){say('已复制')},function(){say('没复制成',1)})}catch(x){say('没复制成',1)}};
/* on a phone the share sheet is the way into the photo album; elsewhere the file is saved */
$('sv').onclick=function(e){var n=e.target.dataset.v;if(!n||!LOGO)return;draw(n,S.k,now(),LOGO).toBlob(function(b){var name=K[S.k].n+'_'+SIZE[n][2]+'.png',file=new File([b],name,{type:'image/png'});
 if(matchMedia('(pointer:coarse)').matches&&navigator.canShare&&navigator.canShare({files:[file]})){navigator.share({files:[file]}).catch(function(x){if(x.name!=='AbortError')down(b,name)});return}down(b,name)},'image/png')};
function down(b,name){var a=document.createElement('a'),u=URL.createObjectURL(b);a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(u)},4e3)}
fill();
function get(u){return fetch(u).then(function(r){if(!r.ok)throw 0;return r.text()})}
Promise.all([get('/assets/zx/wheel.svg'),get('/assets/logo.svg')]).then(function(r){PETALS=(r[0].match(/ d="[^"]+"/g)||[]).map(function(d){return d.slice(4,-1)}).join('');var i=new Image();i.onload=function(){LOGO=i;paint()};i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(r[1].replace('<svg ','<svg width="1250" height="503" '))}).catch(function(){$('er').hidden=false});
})(Z);
