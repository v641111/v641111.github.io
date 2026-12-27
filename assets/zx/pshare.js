/* "Save / share" for pages that arrive as finished HTML: housing, valuation, lock-ups, new funds, the technical screener
   and the calculators. Each picture is read off the page when the button is pressed, so it always matches what is shown.
   Z.share (zx.js) makes the button and fetches share.js; the drawing helpers here return what a spec's plot() needs. */
(function(){
var T=Z.T,css=getComputedStyle(document.documentElement),v=function(n){return css.getPropertyValue(n).trim()},TX='#f0f1ff',MID='#b3b6da',DIM='#8f92bd',VIO='#a684e6',SKY='#7cd6f0',COL=T('：',': ');
function Q(k,e){return [].slice.call((e||document).querySelectorAll(k))}
function one(k,e){return (e||document).querySelector(k)}
function say(e){return e?e.textContent.replace(/\s+/g,' ').trim():''}
function name(s){return 'zx-'+String(s).replace(/[^\w\u4e00-\u9fff-]+/g,'-').replace(/^-+|-+$/g,'')}
function pct(e,k){return parseFloat(e.style.getPropertyValue(k)||e.style[k])||0}
function bg(e){return getComputedStyle(e).backgroundColor}
/* whole sentences, as many as fit */
function brief(t,max){max=max||T(80,170);var a=t.match(Z.zh?/[^。]+。?/g:/.+?[.!?](?=\s|$)|.+$/g)||[],s='';a.every(function(x){if(s&&(s+x).length>max)return false;s+=x;return true});return s.trim()}
/* the colour keys above a chart; a dashed one is a hollow swatch */
function keys(e){var a=Q(':scope>span',e).map(function(s){var i=one('i',s);if(!i)return null;var k=getComputedStyle(i),no=/, 0\)$|transparent/.test(k.backgroundColor);
  return [say(s),no?k.borderTopWidth!=='0px'?k.borderTopColor:MID:k.backgroundColor==='rgba(74, 77, 134, 0.16)'?'#4a4d86':k.backgroundColor,no&&k.borderTopStyle==='dashed']}).filter(Boolean);return a.length?a:null}
/* page and chart in one title, with a single colon */
function both(a,b){return a+(b.indexOf(COL.trim())>0?T('，',', '):COL)+b}
/* the button beside a heading, or at the end of an existing row of controls */
/* some pages stretch every svg of a section: keep them off the button's icon */
function button(label,spec){var b=Z.share(label,spec);one('svg',b).style.cssText='width:15px;height:15px;min-width:0';return b}
function beside(h,label,spec){if(h)Z.row(h,button(label,spec))}
function into(e,label,spec){if(e)e.appendChild(button(label,spec))}

/* a drawing with fixed measures, stretched to w by h: shapes move, letters keep their size z */
function stretch(svg,w,h,z){var V=svg.viewBox.baseVal,kx=w/V.width,ky=h/V.height,s=svg.cloneNode(true),n=function(e,k){return +e.getAttribute(k)||0};
 /* the picture is drawn without clip paths, so an area kept to one side of a level is cut here */
 Q('path[clip-path]',s).forEach(function(e){var r=one((e.getAttribute('clip-path').match(/#[\w-]+/)||['#none'])[0]+' rect',s);if(!r)return;var a=n(r,'y'),b=a+n(r,'height'),p=(e.getAttribute('d').match(/-?[\d.]+/g)||[]).map(Number),A=[],i;for(i=0;i<p.length;i+=2)A.push([p[i],p[i+1]]);
  [[a,1],[b,-1]].forEach(function(c){var o=[];A.forEach(function(q,i){var l=A[(i||A.length)-1],u=(l[1]-c[0])*c[1]>=0,v=(q[1]-c[0])*c[1]>=0;if(u!==v)o.push([l[0]+(q[0]-l[0])*(c[0]-l[1])/(q[1]-l[1]),c[0]]);if(v)o.push(q)});A=o});
  if(A.length)e.setAttribute('d','M'+A.map(function(q){return q[0].toFixed(2)+' '+q[1].toFixed(2)}).join('L')+'Z');else e.remove()});
 Q('title,.oc-hx,.oc-hd1,.oc-hd2,.oc-hit',s).forEach(function(e){e.remove()});
 Q('line,rect,circle,polyline,polygon,path,text',s).forEach(function(e){var t=e.tagName;
  if(t==='polyline'||t==='polygon'){e.setAttribute('points',(e.getAttribute('points').match(/-?[\d.]+/g)||[]).map(function(p,i){return (p*(i%2?ky:kx)).toFixed(1)}).join(' '));return}
  if(t==='path'){var i=0;e.setAttribute('d',e.getAttribute('d').replace(/-?\d+(\.\d+)?/g,function(p){return (p*(i++%2?ky:kx)).toFixed(1)}));return}
  if(t==='text'){var y=n(e,'y'),low=V.height-y;e.setAttribute('x',n(e,'x')*kx);e.setAttribute('y',low<44?h-low:y*ky);e.style.fontSize=z+'px';return}
  [['x',kx],['x1',kx],['x2',kx],['width',kx],['cx',kx],['y',ky],['y1',ky],['y2',ky],['height',ky],['cy',ky]].forEach(function(a){if(e.hasAttribute(a[0]))e.setAttribute(a[0],n(e,a[0])*a[1])})});
 return {h:h,html:s.innerHTML,cls:svg.getAttribute('class')||''}}
/* drawn again off the page, w wide and h high; fn fills the box */
function fresh(w,h,cls,fn){var d=document.createElement('div');d.className=cls;d.style.cssText='position:absolute;left:-9999px;top:0;width:'+w+'px;height:'+h+'px';(one('main')||document.body).appendChild(d);try{return fn(d)}finally{d.remove()}}
function drop(s,y){Q('line,rect,circle,polyline,polygon,text',s).forEach(function(e){['y','y1','y2','cy'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,+e.getAttribute(k)+y)});if(e.hasAttribute('points'))e.setAttribute('points',e.getAttribute('points').trim().split(/\s+/).map(function(p){p=p.split(',');return p[0]+','+(+p[1]+y).toFixed(1)}).join(' '))});return s}

/* ---------- columns and bar rows (zx_data.py) ---------- */
function columns(c,w,wide){var X=ZShare.text,B=ZShare.rect,h=wide?390:330,top=22,ph=h-top-24,L=wide?58:46,cr=one('.cr',c),R=cr?wide?46:36:0,bars=[].slice.call(one('.bs',c).children),s=(w-L-R)/bars.length,g=Math.min(s*.14,4),y=function(p){return top+ph*(1-p/100)},z=wide?12:11,o='',end=-99,last=-99;
 Q('.gy i',c).forEach(function(i){var a=y(pct(i,'bottom'));o+=B(0,a,w,1,'#1d1f42')+X(0,a-5,say(i),z,400,DIM)});
 bars.forEach(function(b,j){var x=L+j*s,p=0,past=b.classList.contains('past'),part=b.classList.contains('part');Q('i',b).reverse().forEach(function(i){var u=pct(i,'height'),k=i.style.getPropertyValue('--c').trim();
   if(part)o+='<rect x="'+(x+g)+'" y="'+y(p+u)+'" width="'+(s-2*g)+'" height="'+ph*u/100+'" style="fill:none;stroke:'+k+';stroke-dasharray:3 3"/>';else o+=past?'<rect x="'+(x+g+.5)+'" y="'+y(p+u)+'" width="'+(s-2*g-1)+'" height="'+ph*u/100+'" rx="2" style="fill:#171937;stroke:#4a4d86"/>':B(x+g,y(p+u),s-2*g,ph*u/100+.3,k,1.5);p+=u});
  var t=one('b',b),m=one('small',b),cx=x+s/2,pk=b.classList.contains('pk'),W,now=bars.findIndex(function(q){return q.classList.contains('at')}),nx=now<0?-99:L+now*s-1;
  if(b.classList.contains('at'))o+=B(x-1,top,2,ph,SKY);
  if(t&&(W=say(t).length*z*.62,pk||cx-W/2>last+4&&(cx-W/2>nx+3||cx+W/2<nx-1))){o+=X(cx,y(p)-6,say(t),pk?z+3:z,pk?700:600,pk?'#fff':MID,'middle');last=cx+W/2}
  if(m){W=say(m).length*z*(Z.zh&&/[\u4e00-\u9fff]/.test(say(m))?.75:.58);if(cx-W/2>end+5&&cx+W/2<w+4){o+=X(cx,h-6,say(m),z,400,b.classList.contains('at')?SKY:DIM,'middle');end=cx+W/2}}});
 o+=B(0,y(0),w,1,'#323560');
 var l=one('.cl polyline',c);if(l)o+='<polyline points="'+l.getAttribute('points').trim().split(/\s+/).map(function(p){p=p.split(',');return (L+p[0]/1000*(w-L-R)).toFixed(1)+','+y(100-p[1]).toFixed(1)}).join(' ')+'" style="fill:none;stroke:#f0f1ff;stroke-width:2;stroke-linejoin:round"/>';
 Q('.cr span',c).forEach(function(t){o+=X(w,y(pct(t,'bottom'))+4,say(t),z,400,MID,'end')});
 return {h:h,html:o}}
function rows(e,w,wide){return ZShare.rows(w,[].slice.call(e.children).map(function(r){var u=one('u',r),m=say(one('em',r));return {n:say(one('span',r))+(!wide&&m?T('，',', ')+m:''),s:wide?m:'',v:u?pct(u,'width')/100:0,t:say(one('b',r)),c:one('.m',r)?VIO:'#6a62c4'}}),wide,{lab:220,val:110})}
function figure(){var f=one('.dfig');return f?[say(one('b',f)),'',MID,say(one('small',f))]:null}
function data(){var h1=say(one('h1'));Q('.dch').forEach(function(c,i){var lg=c.previousElementSibling,h=lg,sib=[];while(h&&!/^H[1-4]$/.test(h.tagName)){sib.push(h);h=h.previousElementSibling}
  if(i&&!h)return;var hd=i?h:null,sub=i?sib.filter(function(x){return /tcap|sub/.test(x.className)})[0]:one('.dtop .lede'),t=i?both(h1,say(hd)):h1;
  var spec=function(){return {file:name(h1+(i?'-'+(i+1):'')),title:t,sub:brief(say(sub)),num:i?null:figure(),legend:lg&&/dlg/.test(lg.className)?keys(lg):null,plot:function(w,wide){return columns(c,w,wide)}}};
  if(i)beside(hd,say(hd),spec);else if(lg&&/dlg/.test(lg.className))beside(lg,h1,spec)});
 Q('.brw').forEach(function(e,i){var h=one('h2',e.parentNode);if(!h)return;beside(h,say(h),function(){return {file:name(h1+'-'+say(h)),title:both(h1,say(h)),sub:brief(say(one('.sub,.tcap',e.parentNode))),plot:function(w,wide){return rows(e,w,wide)}}})})}

/* ---------- technical screener ---------- */
function edge(){var hd=one('.edh');if(!hd)return;into(hd,say(one('h1')),function(){var on=one('.tabs .on',hd),e=Q('.ed').filter(function(x){return x.offsetParent})[0],days=on.dataset.h,z=pct(e,'--z');
 return {file:'zx-us-patterns-'+days+'d',title:T('13 种技术形态，持有 '+days+' 日的胜率','13 chart patterns: win rate after '+days+' days'),num:figure(),sub:T('过去一年，信号出现后第二天开盘买入。条形从“随便哪天买”的胜率算起，往右是更高。','Last year, bought at the open after each signal. Bars start from the win rate of buying on any day; right is better.'),legend:keys(one('.dlg',hd)),
  plot:function(w,wide){var X=ZShare.text,B=ZShare.rect,L=wide?210:T(116,132),V=wide?80:52,tw=w-L-V,h=wide?30:32,o='',R=Q(':scope>a',e),q=function(p){return L+p/100*tw},top=22;
   o+=X(Math.max(L+40,Math.min(w-60,q(z))),13,say(one('.h em',e)),12,600,TX,'middle')+B(q(z)-1,top,2,R.length*h,'#6a6ea8');
   R.forEach(function(r,i){var y=top+i*h,u=one('u',r),s=one('s',r),b=one('b',r),nm=say(one('span',r));o+=X(0,y+h/2+4.5,nm.length>T(9,20)&&!wide?nm.slice(0,T(9,19))+'…':nm,wide?14.5:T(12.5,11.5),700,TX);
    if(u)o+=B(q(pct(u,'--l')),y+h*.22,pct(u,'--w')/100*tw,h*.56,bg(u),2);if(s)o+='<circle cx="'+q(pct(s,'--d'))+'" cy="'+(y+h/2)+'" r="4.5" style="fill:#0c0d20;stroke:#f2b56b;stroke-width:2"/>';
    o+=X(w,y+h/2+4.5,b.firstChild.textContent,wide?15:13,700,TX,'end')});return {h:top+R.length*h,html:o}}}})}
function patterns(){if(!one('.us'))return;var h1=say(one('h1'));
 Q('svg.sv').forEach(function(s){var box=s.closest('.uch,.exf'),sec=s.closest('.usec'),ex=s.classList.contains('ex'),h=one('h4',box),lg=one('.lg',box),nm=function(){var a=sec&&one(':scope>h2',sec);return a?say(a):h1};if(!box)return;
  var at=s.getAttribute('aria-label'),t=ex?T('，',', ')+at:COL+say(h);
  beside(h||lg,h?say(h):at,function(){var a=one('.vs',s),b=one('.vb',s);return {file:name('zx-'+nm()+'-'+(ex?at:say(h))).replace(/^zx-zx-/,'zx-'),title:nm()+t,sub:ex?brief(say(one('.uscap',box))||T('信号出现当天和前后的走势，阴影部分是信号之后。','The days around the signal; the shaded part is what came after it.')):T('105 只美股大盘股，最近一年的全部信号','105 large US stocks, every signal of the last year'),
   num:a?[say(a),'',MID,T('平均累计收益，随便哪天买是 ','average cumulative return; any day gives ')+say(b)]:null,legend:keys(lg),
   plot:function(w,wide){return stretch(s,w,ex?wide?430:360:wide?380:290,wide?12:11)}}})})}

/* ---------- housing: LC charts (re-chart.js) keep what they were drawn from in el.z ---------- */
function lc(el,w,h){return fresh(w,h,'re-ch',function(d){LC(d,el.z[0],el.z[1]);var s=one('svg',d);return s?{h:s.viewBox.baseVal.height,svg:s}:null})}
var US={'c-us':T('Case-Shiller 全美房价指数','Case-Shiller US home price index'),'c-yoy':T('美国房价同比涨幅','US home prices, change from a year earlier'),'c-mort':T('美国房贷利率与购房负担','US mortgage rates and affordability'),'c-lp':T('美国在售房源','US homes for sale'),'c-zx':T('珍兴买房指数的历史','ZX Buy Index over time'),'c-bt':T('珍兴买房指数：回测说对了吗','ZX Buy Index: did the backtest hold up?')};
function homes(){var at=one('.re-ch');if(!window.RE||!at)return;var H=Q('.re-h2'),city=/\/metros\/./.test(location.pathname)?say(one('h1')).replace(/房价$| house prices$/,''):'',sets=new Map();
 Q('.re-ch').forEach(function(c){var h=H.filter(function(x){return x.compareDocumentPosition(c)&4}).pop();if(h){if(!sets.has(h))sets.set(h,[]);sets.get(h).push(c)}});
 sets.forEach(function(C,h){var p=h.nextElementSibling,cap=p&&/tcap/.test(p.className)?p:null;beside(h,say(h),function(){var L=C.filter(function(c){return c.z&&c.z[0].some(function(s){return s.p.length>1})});if(!L.length)return T('图还没有画好，请稍后再试。','The chart is not ready yet. Please try again in a moment.');
  var a=L[0],S=a.z[0].filter(function(s){return s.p.length>1}),o=a.z[1]||{},q=S[0].p[S[0].p.length-1],solo=L.length===1;
  return {file:name((city||'us-homes')+'-'+a.id.slice(2)),title:city?(say(h).indexOf(city)?city+COL:'')+say(h):window.RT&&RT.title?RT.title(a.id,say(h)):US[a.id]||say(h),sub:window.RT&&RT.sub?RT.sub(a.id):cap?brief(say(cap).replace(/(左|右)：|(Left|Right): /g,'').replace(/(^|\. )[a-z]/g,function(x){return x.toUpperCase()}).replace(/切换“扣除通胀”[^。]*。|Switch to[^.]*\./,'')):'',
   num:window.RT&&RT.num?RT.num(a.id):solo?[(o.fmt||function(x){return x.toFixed(1)})(q[1]),'',MID,(S[0].n?S[0].n+T('，',', '):'')+mlab(q[0],o.q)]:null,legend:solo&&S.length>1?S.map(function(s,i){return [s.n,s.c||C3[i]]}):null,
   plot:function(w,wide){if(solo){var r=lc(a,w,(wide?390:300)+(S.length>1?22:0));return {h:r.h,html:r.svg.innerHTML,box:'re-ch'}}
    var cols=wide?2:1,g=40,cw=(w-g*(cols-1))/cols,ph=wide?200:170,html='';L.forEach(function(c,i){var r=lc(c,cw,ph),x=(i%cols)*(cw+g),y=Math.floor(i/cols)*(ph+22),s=drop(r.svg,y);
     if(x)Q('line,rect,circle,polyline,text',s).forEach(function(e){['x','x1','x2','cx'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,+e.getAttribute(k)+x)});if(e.hasAttribute('points'))e.setAttribute('points',e.getAttribute('points').trim().split(/\s+/).map(function(p){p=p.split(',');return (+p[0]+x).toFixed(1)+','+p[1]}).join(' '))});html+=s.innerHTML});
    return {h:Math.ceil(L.length/cols)*(ph+22)-22,html:html,box:'re-ch'}}}})})}
/* the first screen: the country in dots */
function country(){var k=one('.rfst .rlg');if(!k||!window.HS)return;var b=Z.share(say(one('h1')),function(){var n=one('.fpr b'),c=one('.fpr span');
 return {file:'zx-us-home-prices',title:T('美国各地房子卖多少钱','What homes cost across the United States'),num:[say(n),say(c),getComputedStyle(c).color,T('全美挂牌中位价，涨跌和一年前比','median asking price, change from a year earlier')],legend:[['$200k','#3a3a78'],['$450k','#a77ce0'],['$1M+','#ffffff']],
  plot:function(w,wide){var rad=Math.PI/180,A=.6029,C=1.3488,r0=Math.sqrt(C-2*A*Math.sin(37.5*rad))/A,hs=[[58,58,120],[138,111,220],[124,214,240],[255,255,255]],sc=wide?Math.min(w/.84,470/.53):w/.84,h=sc*.53,ox=w/2,B={};
   HS.home.forEach(function(p){var lo=p[1]*.3,la=p[0]*.3,r=Math.sqrt(C-2*A*Math.sin(la*rad))/A,t=A*(lo+96)*rad,u=Math.round(Math.max(0,Math.min(1,Math.log(p[2]/200)/Math.log(5)))*24),d=sc*.0019*(1+u/24*.5);
    (B[u]=B[u]||[]).push('M'+(ox+r*Math.sin(t)*sc-d).toFixed(1)+' '+(h/2-(r0-r*Math.cos(t))*sc+5).toFixed(1)+'a'+d.toFixed(2)+' '+d.toFixed(2)+' 0 1 0 '+(2*d).toFixed(2)+' 0a'+d.toFixed(2)+' '+d.toFixed(2)+' 0 1 0 '+(-2*d).toFixed(2)+' 0')});
   return {h:h,html:Object.keys(B).sort(function(a,b){return a-b}).map(function(u){var t=u/24*3,i=Math.min(2,Math.floor(t)),f=t-i;return '<path d="'+B[u].join('')+'" style="stroke:none;fill:rgb('+[0,1,2].map(function(j){return Math.round(Z.mix(hs[i][j],hs[i+1][j],f))}).join(',')+')"/>'}).join('')}}}});b.style.marginTop='18px';k.parentNode.appendChild(b)}
/* named rows of a table: the first `max` that are showing */
function top(tb,max,f){var a=Q('tbody tr',tb).filter(function(r){return r.offsetParent&&r.cells.length>2}).slice(0,max).map(f),m=Math.max.apply(0,a.map(function(r){return r.v}));a.forEach(function(r){r.v=Math.max(.004,r.v/m)});return a}
function num(c){return parseFloat(c.dataset.v)||0}
function tone(c){return getComputedStyle(c).color}
function place(td){var a=one('a',td),m=one('.mut',td);return [say(a?a.firstChild:td)||say(td),m?say(m):'']}
function tables(){var h=Z.$('cities'),t;if(h&&(t=one('.re-sort table')))beside(h,say(h),function(){return {file:'zx-us-20-cities',title:T('美国 20 大城市房价','House prices in 20 US cities'),sub:T('条形是最近 5 年的涨幅，右边一列是和一年前比。Case-Shiller 指数。','Bars show the rise over five years, the right-hand column the change from a year earlier. Case-Shiller indices.'),
  plot:function(w,wide){var R=top(t,20,function(r){return {n:say(one('a',r)),v:Math.max(0,num(r.cells[4])),t:say(r.cells[4]),u:say(r.cells[3]),uc:tone(r.cells[3])}});return ZShare.rows(w,R,wide,{lab:150,val:170})}}});
 var u=/\/unlock\/\d/.test(location.pathname)&&Z.$('all');if(u)beside(one('.cbsec h2'),say(one('.cbsec h2')),function(){return {file:name(say(one('h1'))),title:say(one('h1')).replace(/解禁$/,'解禁市值最大的公司'),sub:'中间一列是解禁市值，按最近收盘价估算；右边是占解禁前流通股的比例。',
  plot:function(w,wide){var R=Q('tbody tr',u).sort(function(a,b){return num(b.cells[5])-num(a.cells[5])}).slice(0,15);return ZShare.rows(w,R.map(function(r){return {n:say(one('.bn',r)),v:Math.max(.004,num(r.cells[5])/num(R[0].cells[5])),t:say(r.cells[5]),u:say(r.cells[6]),uc:MID}}),wide,{lab:150,val:210})}}});
 var m=Z.$('m-tbl');if(m){var bar=one('.re-mctl');into(bar,say(one('h1')),function(){var q=Z.$('m-q').value.trim(),g=say(one('#m-n .on')),by=one('th.s0,th.s1',m);return {file:'zx-us-metros',title:T('美国城市房价排行','US metros by house price'),sub:T('挂牌中位价，右边一列是和一年前比。'+(q?'':g+'都市区，')+(by?'按'+say(by)+'排序，':'按人口规模排序，')+'取前 20 个。','Median asking price, with the change from a year earlier. '+(q?'':g+', ')+(by?'sorted by '+say(by).toLowerCase():'largest metros first')+', first 20.'),
  plot:function(w,wide){return ZShare.rows(w,top(m,20,function(r){var p=place(r.cells[1]);return {n:Z.zh?p[0]:say(r.cells[1]).split(',')[0].split('-')[0]+(say(r.cells[1]).match(/, \w\w/)||[''])[0],v:num(r.cells[2]),t:say(r.cells[2]),u:say(r.cells[3]),uc:tone(r.cells[3])}}),wide,{lab:190,val:190})}}})}
 var z=one('.zx-mt table'),zh=z&&Q('.re-h2').filter(function(x){return x.compareDocumentPosition(z)&4}).pop();if(zh)beside(zh,say(zh),function(){return {file:'zx-buy-index-cities',title:T('哪些城市的独立屋更值得买','Where a single-family home scores best'),sub:T('珍兴买房指数，0 到 100，越高越值得买。按表里现在的顺序取前 20 个，右边一列是租售比。','ZX Buy Index, 0 to 100, higher is better. The first 20 as the table is sorted now; the right-hand column is price to rent.'),
  plot:function(w,wide){return ZShare.rows(w,Q('tbody tr',z).slice(0,20).map(function(r){var p=place(r.cells[0]);return {n:p[0]+(p[1]?', '+p[1]:''),v:Math.max(.004,num(r.cells[1])/100),t:say(r.cells[1]),u:say(r.cells[4]),uc:MID,c:one('b',r.cells[1]).style.getPropertyValue('--zc')}}),wide,{lab:220,val:140})}}});
 var l=one('.re-lists'),lh=l&&Q('.re-h2').filter(function(x){return x.compareDocumentPosition(l)&4}).pop();var ls=lh?say(lh.nextElementSibling):'';if(lh)beside(lh,say(lh),function(){return {file:'zx-us-counties',title:T('美国各县房价排行','US counties by asking price'),sub:ls,
  plot:function(w,wide){var X=ZShare.text,C=Q('.re-card',l),cols=wide?4:2,g=wide?28:20,cw=(w-g*(cols-1))/cols,z=wide?12:11,H=wide?28:25,o='',ph=34+10*H+14;C.forEach(function(c,i){var x=(i%cols)*(cw+g),y=Math.floor(i/cols)*(ph+10);o+=X(x,y+14,say(one('h3',c)),wide?15:14,700,TX);
    Q('li',c).forEach(function(r,j){var q=y+34+j*H+H*.62,n=say(one('span',r)),b=say(one('b',r)),mx=Math.floor((cw-b.length*z*.62-8)/(z*.56));o+=ZShare.rect(x,y+34+j*H,cw,1,'#1d1f42')+X(x,q,n.length>mx?n.slice(0,mx-1)+'…':n,z,500,MID)+X(x+cw,q,b,z,700,TX,'end')})});return {h:Math.ceil(C.length/cols)*(ph+10)-24,html:o}}}})}
/* price against rate, with the path since 1987 */
function buymap(){var m=Z.$('zx-map'),h=m&&Q('.re-h2').filter(function(x){return x.compareDocumentPosition(m)&4}).pop();if(!h)return;beside(h,say(h),function(){return {file:'zx-buy-index-map',title:T('现在买房划算吗：房价和利率的位置','Is it a good time to buy? Price against rate'),num:one('.zx-hero b')?[say(one('.zx-hero b')),'',MID,T('珍兴买房指数，满分 100，按最新房贷利率','ZX Buy Index, out of 100, at the latest mortgage rate')]:null,
  sub:T('横轴是 30 年房贷利率，纵轴是租售比。底色越蓝越值得买，越红越不值得；白线是 1987 年以来走过的路。','Across: the 30-year mortgage rate. Up: price to rent. Bluer is better to buy, redder is worse; the white line is the path since 1987.'),
  plot:function(w,wide){var h=wide?460:380;return fresh(w,h,'zx-map',function(d){m.id='';d.id='zx-map';try{drawMap()}finally{d.id='';m.id='zx-map'}var s=one('svg',d);Q('[transform]',s).forEach(function(e){e.remove()});return {h:h,html:s.innerHTML,box:'zx-map'}})}}})}

/* ---------- calculators ---------- */
function kpi(i){var d=Q('#kpi>div')[i];return d?[say(one('b',d)),'',MID,say(one('small',d))+(say(one('em',d))?T('，',', ')+say(one('em',d)):'')]:null}
function tools(){var h1=say(one('h1')),V=one('#verdict'),K={dd:3,yr:5};
 if(V)Q('.uch .ct').forEach(function(c){var e=c.closest('.uch'),h=one('h4',e);beside(h,say(h),function(){if(!c.z||!one('svg',c))return T('先填好上面的数字，有了结果再来分享。','Fill in the numbers first, then share the result.');
  return {file:name(h1+'-'+c.id),title:both(h1,say(h)),sub:c.id==='ch'?brief(say(V),T(120,230)):brief(say(one('.tcap',e))),num:kpi(K[c.id]||0),legend:one('.lg',e)?keys(one('.lg',e)):null,
   plot:function(w,wide){return fresh(w,300,'',function(d){c.z[0](d,Object.assign({},c.z[1],{h:wide?370:280}));var s=one('svg',d);return {h:+s.getAttribute('height'),html:s.innerHTML,cls:'sv'}})}}})});
 var q=Z.$('quick'),qh=q&&q.previousElementSibling&&q.previousElementSibling.previousElementSibling;if(qh)beside(qh,say(qh),function(){var a=Z.$('ca'),R=Q('tbody tr',q),L=R.map(function(r){return parseFloat(say(r.cells[3]))}),m=Math.max.apply(0,L);return {file:name(h1),title:T('在'+a.options[a.selectedIndex].text.replace(/（.*/,'')+'这样生活，换个地方要花多少','The same life, priced elsewhere'),num:kpi(0),sub:brief(say(V),T(110,220)),
  plot:function(w,wide){return ZShare.rows(w,R.map(function(r,i){return {n:say(r.cells[0]),v:L[i]/m,t:say(r.cells[1]),u:say(r.cells[3]),uc:MID,c:r.classList.contains('me')?SKY:VIO}}),wide,{lab:150,val:230})}}});
 var F=Z.$('fc-list');if(F)beside(one('.fc-prof'),h1,function(){return {file:name(h1),title:T('提前退休，住哪个城市最合适','The best cities to retire early in'),sub:T('九个维度打分，满分 100。现在按“'+say(one('.fc-prof .on'))+'”排序。','Nine measures scored out of 100, ranked for: '+say(one('.fc-prof .on'))+'.'),legend:keys(one('.fc-legend')),
  plot:function(w,wide){var X=ZShare.text,B=ZShare.rect,L=wide?210:0,h=wide?42:54,o='';Q('.fc-row',F).forEach(function(r,i){var y=i*h,n=say(one('.fc-rk',r))+'  '+say(one('.fc-nm b',r)),s=say(one('.fc-sc b',r)),x=L,W=w-L-(wide?70:0),by=wide?y+10:y+24;o+=X(0,wide?y+24:y+15,n,wide?16:14.5,700,TX)+X(w,wide?y+25:y+15,s,wide?18:15.5,700,TX,'end')+B(L,by,W,16,'#1d1f42',3);
    Q('.fc-bar i',r).forEach(function(k){var u=parseFloat(k.style.width)/100*W;o+=B(x,by,Math.max(0,u-1),16,bg(k),1);x+=u})});return {h:Q('.fc-row',F).length*h-10,html:o}}}});
 Q('.os').forEach(function(e){var s=one('.oc-svg',e),lg=one('.oc-leg',e);if(s&&lg)beside(lg,say(one('h3',e)),function(){return {file:name(T('期权-','option-')+say(one('h3',e))),title:say(one('h3',e)),sub:brief(say(one('.os-how',e)))+' '+Q('.os-st>div',e).slice(1,4).map(function(d){return say(d.firstChild)+' '+say(d.lastChild)}).join(T('，',', '))+T('。','.'),
  legend:keys(lg),plot:function(w,wide){var r=stretch(s,w,wide?430:300,wide?12.5:11);r.box='oc-chart';return r}}})})}

/* ---------- valuation: its own script hands over the drawing ---------- */
function valuation(){var b=one('#chart .chh');if(!b)return;into(b,say(one('h1')),function(){var p=window.VAL&&VAL();if(!p)return T('数据还没有读到，请稍后再试。','The figures have not loaded yet. Please try again in a moment.');
 return {file:'zx-valuation-'+p.key.toLowerCase(),title:T('美股估值：','US stock valuations: ')+p.tab,sub:T('越靠左，预期市盈率越低；越靠上，净资产收益率越高。左上角又便宜又赚钱。气泡越大，市值越大；虚线是中位数。','Further left means a lower forward P/E, higher up a better return on equity, so the top left is cheap and profitable. Bigger bubbles are bigger companies; dashed lines are medians.'),
  plot:function(w,wide){var h=wide?470:430;return {h:h,html:'<g id="chart">'+p.draw(w,h)+'</g>',box:'chbody'}}}})}

/* ---------- Hong Kong IPOs: the charts written into the page ---------- */
function hkipo(){Q('.hkp .svgwrap svg').forEach(function(s,i){var c=s.closest('section'),h=one('h2',c);if(!h)return;beside(h,say(h),function(){
 return {file:name('hk-ipo-'+(i+1)),title:say(h),sub:brief(say(one('.sub',c))),plot:function(w,wide){var r=stretch(s,w,wide?380:320,wide?12:10.5);r.html=r.html.replace(/ font-family="[^"]*"/g,'');return r}}})})}

/* headings here carry large margins, so the button sits on their last line */
function go(){var st=document.createElement('style');st.textContent='.old .shrow{align-items:flex-end}.old .shrow>:first-child{flex:1 1 170px}.old .shrow .shr{margin:0 0 8px}.old .shrow+.tcap{clear:both}.light .shrow,.dlt .shrow{color:inherit}.old .dlt .shr{background:#d3ceee;color:#15162f}.old .dlt .shr svg{stroke:#4a35a0}@media(max-width:560px){.old .shr.in{height:32px;padding:0 12px}}';document.head.appendChild(st);
 [data,edge,patterns,homes,country,tables,buymap,tools,valuation,hkipo].forEach(function(f){try{f()}catch(e){if(window.console)console.warn('share: '+f.name,e)}})}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
