/* Assets ranked by how they did, as a row of bars and as a picture. Items: {k,n name,c kind,v change %,u link}.
   Bars grow with the logarithm of the multiple: a double and a halving are equally long, and a
   fifty-fold rise still leaves the others visible. */
var ZRank=(function(Z){var T=Z.T,CO={ix:'#7cd6f0',cm:'#f2b56b',cr:'#a684e6',co:'#e08bc6',bd:'#9aa0d4'},
KN={ix:T('股指','Stock indexes'),cm:T('商品','Commodities'),cr:T('加密货币','Crypto'),co:T('公司','Companies'),bd:T('债券、现金和地产股','Bonds, cash, REITs')},ORD=['ix','cm','cr','co','bd'];
function g(v){return Math.log(Math.max(.01,1+v/100))}
function big(v){return Z.pc(v,Math.abs(v)>=100?0:1)}
function sorted(a){return a.slice().sort(function(x,y){return y.v-x.v})}
/* where the zero line and the scale go for L in W by H, room = what a name needs beside its bar */
function plan(L,W,H,room){var n=L.length,w=Math.min(64,W/n),
  hi=Math.max.apply(0,L.map(function(t){return g(t.v)}).concat(0)),lo=-Math.min.apply(0,L.map(function(t){return g(t.v)}).concat(0)),
  /* names stand across the zero line from their bar, so both sides keep room for them */
  up=L.some(function(t){return t.v>=0}),dn=L.some(function(t){return t.v<0}),k=(H-40)/(hi+lo||1),top=Math.max(hi*k+20,dn?room:20),bot=Math.max(lo*k+20,up?room:20);
 if(top+bot>H){if(lo*k+20<bot){k=hi?(H-bot-20)/hi:k;top=H-bot}else{k=lo?(H-top-20)/lo:k;bot=H-top}if(hi*k+20>top)k=(top-20)/hi}
 return {w:w,x:(W-w*n)/2,z:top,k:k}}
function lab(t,w){var av=Math.abs(t.v);return w<30&&t.v>=100?(av<1000?t.v.toFixed(0):(t.v/1000).toFixed(1)+'k'):w<44?Z.pc(t.v,av>=100||w<30?0:1).replace('%',''):big(t.v)}
function sky(el,items){var W=el.clientWidth,L=sorted(items),n=L.length,w=Math.min(64,W/n),f=w<24?10:w<34?11:13,room=Z.zh?w<24?84:100:w<24?92:112,p=plan(L,W,el.clientHeight,room),x0=p.x,k=p.k,z=p.z,on={},old=el._k||(el._k={});el.style.setProperty('--z',z+'px');
 L.forEach(function(t,i){var a=old[t.k],h=Math.max(2,Math.abs(g(t.v))*k),neg=t.v<0,fresh=!a;on[t.k]=1;
  if(fresh){a=old[t.k]=document.createElement('a');a.innerHTML='<i></i><b></b><span></span>';a.style.setProperty('--c',CO[t.c]);el.appendChild(a);a.onpointerleave=function(){Z.tip()}}
  if(t.u)a.href=t.u;a.className=neg?'neg':'';a.style.width=w+'px';a.style.opacity=1;a.style.pointerEvents='';a.style.setProperty('--f',f+'px');a.style.transform='translateX('+(x0+i*w)+'px)';
  a.onpointermove=function(e){Z.tip(e,'<b>'+t.n+'</b> '+Z.pc(t.v,1)+'<br>'+T('第 '+(i+1)+' 名，共 '+n+' 种','No. '+(i+1)+' of '+n))};
  var c=a.children;c[0].style.top=(neg?z:z-h)+'px';c[0].style.height=h+'px';
  c[1].textContent=lab(t,w);c[1].className=Z.cl(t.v);c[1].style.top=(neg?z+h+2:z-h-18)+'px';
  c[2].textContent=t.n;c[2].style.top=(neg?z-room+4:z+7)+'px';c[2].style.height=(room-11)+'px'});
 Object.keys(old).forEach(function(q){if(!on[q]){old[q].style.opacity=0;old[q].style.pointerEvents='none'}});return w<44}
/* the same bars for a sideways picture. Names stand on end: Chinese characters upright, the rest turned */
function still(items,W){var L=sorted(items),n=L.length,H=430,w=Math.min(64,W/n),f=w<24?11.5:w<34?12:13,vf=w<24?10:w<34?11:12.5,cx=document.createElement('canvas').getContext('2d'),x=ZShare.text,o='';cx.font='500 '+f+'px '+getComputedStyle(document.documentElement).getPropertyValue('--num');
 var N=L.map(function(t){var y=0,a=(t.n.match(/[\u2e80-\uffff]|[^\u2e80-\uffff]+/g)||[]).map(function(s){var c=s>'\u2e80',r=[s,y,c];y+=c?f*1.06:cx.measureText(s).width+1;return r});return {a:a,h:y}}),p=plan(L,W,H,Math.max.apply(0,N.map(function(q){return q.h}))+16);
 L.forEach(function(t,i){var neg=t.v<0,h=Math.max(1.5,Math.abs(g(t.v))*p.k),X=p.x+i*w,c=X+w/2,y0=neg?p.z-6-N[i].h:p.z+7;
  o+='<g'+(neg?' opacity=".72"':'')+'>'+ZShare.rect(X+w*.12,neg?p.z:p.z-h,w*.76,h,CO[t.c],2)+'</g>'+x(c,neg?p.z+h+13:p.z-h-6,lab(t,w),vf,700,'var(--'+Z.cl(t.v)+')','middle');
  N[i].a.forEach(function(s){o+=s[2]?x(c,y0+s[1]+f*.88,s[0],f,500,'#f0f1ff','middle'):x(c-f*.34,y0+s[1],s[0],f,500,'#f0f1ff').replace('<text','<text data-turn="1"')})});
 return {h:H,html:ZShare.rect(0,p.z-.5,W,1,'#8f92bd',0)+o}}
/* the ranking drawn for a picture, w wide */
function draw(items,w,wide){var L=sorted(items),x=ZShare.text,r=ZShare.rect,cols=wide&&L.length>14?2:1,gap=48,cw=(w-gap*(cols-1))/cols,N=Math.ceil(L.length/cols),rh=L.length>30?21:wide?24:26,nw=Z.zh?112:128,o='',
  hi=Math.max.apply(0,L.map(function(t){return g(t.v)}).concat(0)),lo=-Math.min.apply(0,L.map(function(t){return g(t.v)}).concat(0)),bw=cw-nw-62,k=bw/(hi+lo||1);
 for(var c=0;c<cols;c++)o+=r(c*(cw+gap)+nw+lo*k-.5,0,1,Math.min(N,L.length-c*N)*rh,'#4a4e88');
 L.forEach(function(t,i){var X=Math.floor(i/N)*(cw+gap),y=(i%N)*rh,m=X+nw+lo*k,h=Math.max(1.5,Math.abs(g(t.v))*k);
  o+=x(X+17,y+rh/2+4.5,i+1,11,400,'#8f92bd','end')+x(X+24,y+rh/2+4.5,t.n,12.5,700,'#f0f1ff')+r(t.v<0?m-h:m,y+rh/2-5.5,h,11,CO[t.c],2)+x(X+cw,y+rh/2+4.5,big(t.v),12.5,700,'var(--'+Z.cl(t.v)+')','end')});
 return {h:N*rh,html:o}}
function legend(items){return ORD.filter(function(c){return items.some(function(t){return t.c===c})}).map(function(c){return [KN[c],CO[c]]})}
function say(items,per){var L=sorted(items),a=L[0],b=L[L.length-1],u=L.filter(function(t){return t.v>0}).length,s=function(t){return '<b class="n '+Z.cl(t.v)+'">'+big(t.v)+'</b>'};
 return b.v<0?T(per+'，'+a.n+'涨得最多，'+s(a)+'；'+b.n+'跌得最多，'+s(b)+'。'+L.length+' 种资产里 '+u+' 种上涨。',per+', '+a.n+' leads at '+s(a)+' and '+b.n+' trails at '+s(b)+'. '+u+' of '+L.length+' are up.'):
  T(per+'，'+a.n+'涨得最多，'+s(a)+'；'+b.n+'涨得最少，'+s(b)+'。',per+', '+a.n+' leads at '+s(a)+'; '+b.n+' gained least, '+s(b)+'.')}
return {sky:sky,still:still,draw:draw,legend:legend,say:say,big:big,g:g,CO:CO,KN:KN,ORD:ORD,sorted:sorted}})(Z);
