/* The safety net for "save / share". zx.js loads this on every page. It looks for figures that no page script gave a
   button: panels of numbers, tables, named bars, lists with small curves, the dial of the ZX Buy Index, a month's columns
   and the asking-price map. Each heading that has some, and no button, gets one. A new page needs nothing: write the
   heading and the table, the button comes by itself. Keep a block out with data-noshare on it or on a parent.
   The picture is read off the page when the button is pressed; share.js draws it. */
(function(){
if(!window.Z||!Z.share||window.ZX_X)return;window.ZX_X=1;
var T=Z.T,main=document.querySelector('main')||document.body;
/* pages of plain text, forms, and the two hubs whose small drawings only lead somewhere */
if(/^\/(zh\/)?($|about|privacy|contact|license|404|wechat-cover|fortune|calculator\/$|industry\/$|blog)/.test(location.pathname))return;
var TX='#f0f1ff',MID='#b3b6da',DIM='#8f92bd',CARD='#181a38',LINE='#262950',VIO='#a684e6',SKY='#7cd6f0';
function Q(k,e){return [].slice.call((e||main).querySelectorAll(k))}
function one(k,e){return (e||main).querySelector(k)}
function say(e){return e?(e.textContent||'').replace(/\s+/g,' ').trim():''}
function shown(e){var r=e.getBoundingClientRect();return r.width>2&&r.height>2&&getComputedStyle(e).visibility!=='hidden'}
function away(e){return e.closest('header.top,nav,footer,.zf,.al,dialog,[data-noshare],.rel,.relg,.faq,.shr,form')}
function size(e){return parseFloat(getComputedStyle(e).fontSize)||0}
function rgb(c){return (String(c).match(/[\d.]+/g)||[0,0,0]).map(Number)}
/* a colour that means something is kept, and lightened when it was made for a light section; plain ink is not */
function ink(e,plain){var c=rgb(getComputedStyle(e).color),a=Math.max(c[0],c[1],c[2]),b=Math.min(c[0],c[1],c[2]);if(a-b<70)return plain||TX;
 var l=(.3*c[0]+.59*c[1]+.11*c[2])/255,k=l<.45?.45:0;return 'rgb('+c.slice(0,3).map(function(v){return Math.round(v+(255-v)*k)}).join(',')+')'}
var pen=document.createElement('canvas').getContext('2d'),NUM=getComputedStyle(document.documentElement).getPropertyValue('--num').trim()||'sans-serif';
function wide(t,z,b){pen.font=(b||400)+' '+z+'px '+NUM;return pen.measureText(t).width}
/* t in lines no wider than max, at most n of them; words stay whole, Chinese breaks anywhere */
function fold(t,z,b,max,n){var k=String(t).match(/[（「《“(]*(?:[\x21-\x7e\u00c0-\u024f]+|[\s\S])[，。；、：）」》”]*\s?/g)||[],L=[],l='';
 k.forEach(function(m){if(l&&wide((l+m).trim(),z,b)>max){L.push(l.trim());l=''}l+=m});if(l.trim())L.push(l.trim());
 if(L.length>n){L=L.slice(0,n);l=L[n-1];while(l&&wide(l+'…',z,b)>max)l=l.slice(0,-1);L[n-1]=l+'…'}
 return L.map(function(s){if(wide(s,z,b)<=max)return s;while(s.length>1&&wide(s+'…',z,b)>max)s=s.slice(0,-1);return s+'…'})}
function X(){return ZShare.text.apply(null,arguments)}
function B(){return ZShare.rect.apply(null,arguments)}
function brief(t,max){var a=t.match(Z.zh?/[^。]+。?/g:/.+?[.!?](?=\s|$)|.+$/g)||[],s='';a.every(function(x){if(s&&(s+x).length>max)return false;s+=x;return true});return s.length>max*1.6?s.slice(0,max*1.5)+'…':s.trim()}

/* ---------- finding ---------- */
var NUMB=/^[-+−–$¥€£≈~<>≤≥]*\s*(HK\$|US\$)?[-+−]?\d[\d,.:\/]*/;
/* cells of a panel: siblings that each hold one figure set larger than the rest */
function panels(){var seen=[],out=[];Q('b,strong,span,em,p,dd,div').forEach(function(e){if(e.children.length>1||away(e)||e.closest('svg,table,button,a.apply,h1,h2,h3,h4,.tip'))return;var t=say(e);if(!t||t.length>26||!NUMB.test(t)||size(e)<19||!shown(e))return;
  var c=e;while(c.parentElement&&c.parentElement!==main&&c.parentElement.children.length<2)c=c.parentElement;
  /* up to the element whose siblings are built the same way */
  for(var i=0;i<4&&c.parentElement&&c.parentElement!==main;i++){var p=c.parentElement,k=[].filter.call(p.children,function(s){return s.tagName===c.tagName&&s.className.split(' ')[0]===c.className.split(' ')[0]&&s.children.length&&big(s)&&shown(s)});
   if(k.length>=3&&k.length>=p.children.length*.6){if(seen.indexOf(p)<0){seen.push(p);out.push({el:p,k:'panel',cells:k})}return}c=p}});
 return out.filter(function(o){return !out.some(function(q){return q!==o&&q.el.contains(o.el)})&&o.cells.length<=16&&!one('input,select,textarea',o.el)&&o.cells.every(function(c){return say(c).length<190})})}
function big(c){var b=null,z=18;[c].concat(Q('*',c)).forEach(function(e){if(e.children.length>1||e.closest('svg'))return;var t=say(e);if(!t||t.length>30||!/\d/.test(t))return;var s=size(e);if(s>z+.5){z=s;b=e}});return b}
function cell(c){var b=big(c),v=say(b),n=b.nextElementSibling,top=[],low=[],past=false;
 if(n&&/^(em|small|i|span)$/i.test(n.tagName)&&/^([%a-zA-Z]{1,3}|[%\u4e00-\u9fff]{1,2})$/.test(say(n)))v+=(/^[%\u4e00-\u9fff]/.test(say(n))?'':' ')+say(n);else n=null;
 (function walk(e){[].forEach.call(e.childNodes,function(x){if(x===b||x===n){past=true;return}if(x.nodeType===3){var t=x.textContent.replace(/\s+/g,' ').trim();if(t)(past?low:top).push(t);return}
  if(x.nodeType!==1||/^(svg|canvas|img|button)$/i.test(x.tagName)||getComputedStyle(x).display==='none')return;if(x.contains(b)){walk(x);return}var s=say(x);if(s)(past?low:top).push(s)})})(c);
 var hd=one('h2,h3,h4',c);if(hd&&!hd.contains(b)&&low.length)top=[say(hd)];if(!top.length&&low.length)top=[low.shift()];
 if(low[0]&&low[0].charAt(0)==='%'){v+='%';low[0]=low[0].slice(1).trim()}
 return {l:top.join(' '),v:v,s:low.join(' '),c:ink(b)}}

/* a column or list as one model: {head:[..],rows:[[{t,s,c,p}]],n:rows in all}; p is a small curve */
function lines(e){return (e.innerText||'').split('\n').map(function(s){return s.replace(/\s+/g,' ').trim()}).filter(Boolean)}
function deep(e){for(var i=0;i<4;i++){var k=[].filter.call(e.children,function(x){return say(x)});if(!k.length||e.firstChild.nodeType===3&&e.firstChild.textContent.trim())break;e=k[0]}return e}
function grid(tb,max){var R=[].filter.call(tb.rows,function(r){return r.offsetParent}),h=R.filter(function(r){return r.parentNode.tagName==='THEAD'}).pop(),body=R.filter(function(r){return r.parentNode.tagName!=='THEAD'&&r!==h});
 if(!h&&body.length&&[].every.call(body[0].cells,function(c){return c.tagName==='TH'}))h=body.shift();
 var n=0,rows=[];body.forEach(function(r){if(r.cells.length===1&&r.cells[0].colSpan>1){if(rows.length<max&&say(r))rows.push({g:say(r)});return}n++;if(n>max)return;
  rows.push([].reduce.call(r.cells,function(a,c){var L=lines(c),d=deep(c),m=c.querySelector('small');if(m&&say(m)&&L.length===1&&L[0]!==say(m)){var q=c.cloneNode(true);q.querySelector('small').remove();if(say(q))L=[say(q),say(m)]}a.push({t:L[0]||'',s:L.slice(1).join(' '),c:ink(d),b:c.tagName==='TH'||a.length===0});for(var i=1;i<c.colSpan;i++)a.push({t:'',s:''});return a},[]))});
 while(rows.length&&rows[rows.length-1].g)rows.pop();
 return {head:h?[].reduce.call(h.cells,function(a,c){a.push(lines(c).join(' ').replace(/[▲▼↕↑↓⇅]/g,'').trim());for(var i=1;i<c.colSpan;i++)a.push('');return a},[]):[],rows:rows,n:n,sorted:h?[].findIndex.call(h.cells,function(c){return /(^| )s[01]( |$)/.test(c.className)||/ending/.test(c.getAttribute('aria-sort')||'')}):-1}}
/* cards or rows with a name, a small curve and a few facts */
function lists(){return Q('.tls,.ers,.cds,.now .ft').filter(function(e){return !away(e)&&e.children.length>1&&shown(e)}).map(function(e){return {el:e,k:'list'}})}
function curve(e){var l=one('.ln polyline',e),q;if(!l&&(q=one('svg path',e)))return {p:(q.getAttribute('d')||'').match(/-?[\d.]+/g)?q.getAttribute('d').match(/-?[\d.]+/g).map(Number):[],v:q.ownerSVGElement.viewBox.baseVal,c:getComputedStyle(q).stroke};return l?{p:(l.getAttribute('points').match(/-?[\d.]+/g)||[]).map(Number),v:l.ownerSVGElement.viewBox.baseVal,up:/\bup\b/.test(l.closest('.ln').className)}:null}
function stars(e){var c=[].slice.call(e.children),k=Q('.f>span',c[0]).map(function(f){return (f.firstChild.textContent||'').trim()});return {head:[T('公司','Company'),T('走势','Price path'),T('股价','Price'),T('今日','Today')].concat(k),n:c.length,sorted:-1,rows:c.map(function(b){var d=one('.c',b);
 return [{t:say(one('b',b)),s:say(one('small',b)),b:1},{t:'',p:curve(b)},{t:say(one('.p',b))},{t:say(d),c:d?ink(d):TX}].concat(Q('.f>span',b).map(function(f){var v=one('span',f);return {t:say(v),c:v?ink(v):TX}}))})}}
function offers(e){var c=Q('article.cd',e),k=c[0]?Q('.ts>div>span',c[0]).map(say):[];return {head:[T('新股','IPO'),T('孖展认购','Margin cover')].concat(k),n:c.length,sorted:-1,rows:c.map(function(a){return [{t:say(one('h3',a)),s:say(one('.nm p .n',a)),b:1},{t:say(one('.mg b',a))}].concat(Q('.ts>div',a).map(function(d){return {t:say(one('b',d)),s:say(one('small',d)),c:(one('i',d)||d).style.background||TX}}))})}}
function listed(e){if(e.matches('.cds'))return stars(e);if(e.matches('.ft'))return offers(e);var head=['',T('近 1 年走势','One year')],pr=one('.pr',e);if(pr)head.push(T('股价','Price'));Q('dl',e.children[0]).forEach(function(d){Q('dt',d).forEach(function(t){head.push(say(t))})});
 return {head:head,n:e.children.length,sorted:-1,rows:[].map.call(e.children,function(c){var h=one('h3',c),s=one('.nm .n,h3+small',c),a=[{t:say(h),s:say(s),b:1,c:TX},{t:'',p:curve(c)}];if(pr)a.push({t:say(one('.pr b',c)),s:say(one('.pr em',c)),c:TX,sc:one('.pr em',c)?ink(one('.pr em',c)):MID});Q('dd',c).forEach(function(d){a.push({t:say(d),c:ink(d)})});return a})}}
/* ranked credit cards */
function ranks(){return Q('ol.rk').filter(function(e){return !away(e)&&e.children.length>1&&shown(e)}).map(function(e){return {el:e,k:'rank'}})}
function ranked(e,max){var L=[].filter.call(e.children,function(c){return c.offsetParent});return {head:[T('信用卡','Card'),T('第一年','Year one'),T('以后每年','Later years')],n:L.length,sorted:-1,rows:L.slice(0,max).map(function(c,i){return [{t:(i+1)+'  '+say(one('span>b',c)),s:say(one('.ofr',c)),b:1,c:TX},{t:say(one('.v b',c)),c:TX},{t:say(one('.v small',c)).replace(/^次年起\s*|^then\s*/i,'').replace(/^\D{0,14}?(?=[-−$\d])/,''),c:MID}]})}}

/* named bars: rows that each hold one filled strip, or several end to end */
function fills(r){return Q('[style*="width:"],[style*="--w"]',r).filter(function(i){if(i.closest('svg,table'))return false;var k=getComputedStyle(i);return /%/.test(i.getAttribute('style'))&&(k.backgroundImage!=='none'||rgb(k.backgroundColor)[3]!==0&&k.backgroundColor!=='rgba(0, 0, 0, 0)'||/--w/.test(i.getAttribute('style')))})}
function portion(i){return parseFloat(i.style.getPropertyValue('--w')||i.style.width)||0}
function strips(){var seen=[];Q('[style*="width:"],[style*="--w"]').forEach(function(i){if(away(i)||i.closest('svg,table,.hbar,.vb,.dch,ol.rk,.fc-row'))return;var c=i;for(var d=0;d<4;d++){c=c.parentElement;if(!c||c===main)return;var p=c.parentElement,k=[].filter.call(p.children,function(s){var n=fills(s).length;return n&&n<9&&s.tagName===c.tagName&&say(s).length<130&&say(s)&&s.offsetHeight<130});if(p!==main&&k.length>=2&&k.length>=p.children.length*.5&&k.indexOf(c)>=0){if(seen.indexOf(p)<0&&shown(p))seen.push(p);return}}});
 /* bars that float between two values have no plain length: those rows are given as figures */
 return seen.map(function(e){return {el:e,k:[].some.call(e.children,function(c){return fills(c).filter(function(i){return parseFloat(i.style.left)>0}).length>1})?'rows':'bars'}})}
function rowed(e,max){var h=e.querySelector(':scope>.h'),R=[].filter.call(e.children,function(r){return r!==h&&fills(r).length&&say(r)}),A=function(r){return [].slice.call(r.children)};
 return {head:h?A(h).map(say):[],n:R.length,sorted:-1,rows:R.slice(0,max).map(function(r){return A(r).map(function(c,i){return {t:say(c),c:ink(c),b:!i}})})}}
function strip(e){return [].filter.call(e.children,function(r){return fills(r).length&&say(r)}).map(function(r){var F=fills(r),in_=F.map(say).filter(Boolean).join(' '),t=[];(function walk(x){[].forEach.call(x.childNodes,function(y){if(y.nodeType===3){var s=y.textContent.replace(/\s+/g,' ').trim();if(s)t.push([s,x])}else if(y.nodeType===1&&F.indexOf(y)<0){if(F.some(function(f){return y.contains(f)})||y.children.length>1)walk(y);else if(say(y))t.push([say(y),y])}})})(r);
  var v=t.filter(function(q){return NUMB.test(q[0])&&q[0].length<18||/^\D{0,6}\d[\d.,]*\s*[x%倍]$/.test(q[0])}),n=t.filter(function(q){return v.indexOf(q)<0});if(!n.length&&v.length>1)n=[v.shift()];
  return {n:n.length?n[0][0]:'',s:n.slice(1).map(function(q){return q[0]}).join(' ')||in_,v:v.length?v[0][0].replace(/^([a-z]+|合计)(?=\d)/i,'$1 '):'',u:v.length>1?v[1][0]:'',uc:v.length>1?ink(v[1][1],MID):MID,f:F.map(function(i){var c=getComputedStyle(i).backgroundColor,q=rgb(c);var l=i.style.left,g=i.style.right,o=g?1-parseFloat(g)/100-portion(i)/100:parseFloat(l)>0?parseFloat(l)/100:null;return [portion(i)/100,q[3]===0||!c||Math.max(q[0],q[1],q[2])<60?VIO:c,o]})}})}

/* ---------- drawing ---------- */
function cards(C,w,big_){var n=C.length,cols=big_?(n<5?n:n<7||n===9?3:4):2,g=10,cw=(w-g*(cols-1))/cols,z=big_?26:23,o='',y=0;
 for(var i=0;i<n;i+=cols){var row=C.slice(i,i+cols),L=row.map(function(c){return fold(c.l,12.5,500,cw-28,2)}),S=row.map(function(c){return c.s?fold(c.s,11.5,400,cw-28,3):[]}),a=Math.max.apply(0,L.map(function(l){return l.length})),b=Math.max.apply(0,S.map(function(l){return l.length})),h=22+a*17+34+b*16+(b?6:0);
  row.forEach(function(c,j){var x=j*(cw+g),q=z;while(q>13&&wide(c.v,q,800)>cw-26)q--;o+=B(x,y,cw,h,CARD,9);L[j].forEach(function(t,k){o+=X(x+14,y+24+k*17,t,12.5,500,MID)});o+=X(x+14,y+20+a*17+25,c.v,q,800,c.c);S[j].forEach(function(t,k){o+=X(x+14,y+20+a*17+46+k*16,t,11.5,400,DIM)})});y+=h+g}
 return {h:y-g,html:o}}
/* the widest set of columns that fits; the first and the sorted one always stay */
function table(M,w,big_){var z=big_?13.5:12.5,zs=big_?11.5:10.5,gap=big_?20:12,n=Math.max.apply(0,M.rows.map(function(r){return r.g?0:r.length})),K=[],o='',y=0;
 for(var i=0;i<n;i++){var C=M.rows.filter(function(r){return !r.g&&r[i]}).map(function(r){return r[i]}),f=C.filter(function(c){return c.t||c.p}),hd=M.head[i]||'';if(!f.length)continue;
  var num=i>0&&f.filter(function(c){return c.p||NUMB.test(c.t)&&c.t.length<18||/^[-–—]$/.test(c.t)}).length>=f.length*.7,cur=f.some(function(c){return c.p});
  var need=cur?(big_?130:70):Math.max.apply(0,C.map(function(c){return Math.max(wide(c.t,z,c.b?700:500),c.s?Math.min(wide(c.s,zs),num?1e3:big_?190:120):0)})),hw=wide(hd,11,500);
  K.push({i:i,num:num&&!cur,cur:cur,hd:hd,w:Math.ceil(Math.max(need,Math.min(hw,num?70:120),24)),min:cur?need:num?Math.ceil(Math.max(need,28)):Math.ceil(Math.min(need,i===0?(big_?150:104):(big_?120:86)))})}
 function sum(k){return K.reduce(function(s,c){return s+c[k]},0)+gap*(K.length-1)}
 while(K.length>2&&sum('min')>w){var d=K.length-1;if(K[d].i===M.sorted)d--;K.splice(d,1)}
 var cut=n-K.length,over=sum('w')-w;
 if(over>0){var flex=K.filter(function(c){return c.w>c.min}),room=flex.reduce(function(s,c){return s+c.w-c.min},0);flex.forEach(function(c){c.w-=over*(c.w-c.min)/Math.max(room,over)})}
 else{var add=-over/K.length;K.forEach(function(c){c.w+=add})}
 var x=0;K.forEach(function(c){c.x=x;x+=c.w+gap});
 if(M.head.some(Boolean)){var H=K.map(function(c){return fold(c.hd,11,500,c.w+(c.num?gap*.6:0),2)}),m=Math.max.apply(0,H.map(function(l){return l.length}));K.forEach(function(c,j){H[j].forEach(function(t,k){o+=X(c.num?c.x+c.w:c.x,12+(m-H[j].length+k)*14,t,11,500,DIM,c.num?'end':'')})});y=m*14+7;o+=B(0,y,w,1,'#3a3e78')}
 M.rows.forEach(function(r){if(y>(big_?600:920))return;if(r.g){o+=X(0,y+24,r.g,z,700,SKY);y+=34;o+=B(0,y,w,1,LINE);return}
  var L=K.map(function(c){var q=r[c.i]||{t:'',s:''};return [fold(q.t,z,q.b?700:500,c.w,c.num?1:3),q.s?fold(q.s,zs,400,c.w,2):[],q]}),h=Math.max.apply(0,L.map(function(l){return l[2].p?30:l[0].length*(z+4)+l[1].length*(zs+4)}))+15;
  L.forEach(function(l,j){var c=K[j],q=l[2],a=c.num?c.x+c.w:c.x,e=c.num?'end':'',hh=l[0].length*(z+4)+l[1].length*(zs+4),t=y+(h-hh)/2+z;
   if(q.p){var P=q.p,s='',k;for(k=0;k<P.p.length;k+=2)s+=(c.x+P.p[k]/P.v.width*c.w).toFixed(1)+','+(y+7+P.p[k+1]/P.v.height*(h-14)).toFixed(1)+' ';o+='<polyline points="'+s.trim()+'" style="fill:none;stroke:'+(P.c||trend(P.up))+';stroke-width:1.6;stroke-linejoin:round"/>';return}
   l[0].forEach(function(s,k){o+=X(a,t+k*(z+4),s,z,q.b?700:500,q.c||TX,e)});l[1].forEach(function(s,k){o+=X(a,t+l[0].length*(z+4)+k*(zs+4)-2,s,zs,400,q.sc||DIM,e)})});
  y+=h;o+=B(0,y,w,1,LINE)});
 return {h:y+1,html:o,cut:cut}}
/* the page's own colours for up and down */
function trend(up){var e=document.createElement('i');e.className=up?'up':'dn';main.appendChild(e);var c=ink(e,VIO);e.remove();return c}
function bands(R,w,big_){var y=0,o='',lab=big_?Math.min(260,Math.max.apply(0,R.map(function(r){return Math.max(wide(r.n,14.5,700),wide(r.s,11.5))}))+18):0,vw=Math.max.apply(0,R.map(function(r){return wide(r.v,big_?15:13.5,700)})),uw=Math.max.apply(0,R.map(function(r){return r.u?wide(r.u,13,600)+12:0})),W=big_?w-lab-vw-uw-16:w;
 R.forEach(function(r){var x=lab;if(big_){var N=fold(r.n,14.5,700,lab-14,r.s?1:2);N.forEach(function(t,k){o+=X(0,y+(r.s?15:N.length>1?13:20)+k*17,t,14.5,700,TX)});if(r.s)o+=X(0,y+31,fold(r.s,11.5,400,lab-14,1)[0],11.5,400,DIM);o+=B(lab,y+6,W,18,'#2f3264',3);r.f.forEach(function(f){if(f[2]!=null)x=lab+W*f[2];o+=B(x,y+6,Math.max(1.5,W*f[0]-(r.f.length>1?1.5:0)),18,f[1],2);if(f[2]!=null)o+=B(lab+W/2-.5,y+2,1,26,DIM);x+=W*f[0]});o+=X(w-uw,y+20,r.v,15,700,TX,'end');if(r.u)o+=X(w,y+20,r.u,13,600,r.uc,'end');y+=r.s||N.length>1?46:36}
  else{o+=X(0,y+13,fold(r.n,13.5,700,w-vw-uw-14,1)[0]||'',13.5,700,TX)+X(w-uw,y+13,r.v,13.5,700,TX,'end');if(r.u)o+=X(w,y+13,r.u,13,600,r.uc,'end');o+=B(0,y+22,w,10,'#2f3264',3);r.f.forEach(function(f){if(f[2]!=null)x=w*f[2];o+=B(x,y+22,Math.max(1.5,w*f[0]-(r.f.length>1?1:0)),10,f[1],2);if(f[2]!=null)o+=B(w/2-.5,y+19,1,16,DIM);x+=w*f[0]});if(r.s){o+=X(0,y+47,fold(r.s,11,400,w,1)[0],11,400,DIM);y+=14}y+=46}});
 return {h:y-(big_?8:10),html:o}}
function dial(e,w,big_){var s=parseFloat(say(one('.zx-dial>b',e)))||0,g=one('svg.zx-g',e),K=Q('path',g).map(function(p){return p.getAttribute('stroke')}),r=big_?112:118,cx=w/2,cy=r+16,o='',b=one('.zx-dial>b',e).nextElementSibling;
 function pt(a,q){a=a*Math.PI/180;return (cx+q*Math.cos(a)).toFixed(1)+' '+(cy-q*Math.sin(a)).toFixed(1)}
 K.forEach(function(k,i){o+='<path d="M'+pt(180-36*i-(i?1:0),r)+'A'+r+' '+r+' 0 0 1 '+pt(144-36*i+(i<4?1:0),r)+'" style="fill:none;stroke:'+k+';stroke-width:21"/>'});
 var n=pt(180-1.8*s,r-34).split(' ');o+='<line x1="'+cx+'" y1="'+cy+'" x2="'+n[0]+'" y2="'+n[1]+'" style="stroke:#f0f1ff;stroke-width:4;stroke-linecap:round"/><circle cx="'+cx+'" cy="'+cy+'" r="8" style="fill:#f0f1ff"/>';
 o+=X(cx,cy+58,Math.round(s),54,800,TX,'middle');if(b)o+=X(cx,cy+84,say(b),17,700,ink(b),'middle');return {h:cy+96,html:o}}
/* a month of columns (zx_data.py) */
function months(c,w,big_){var h=big_?350:290,L=big_?52:42,top=20,ph=h-top-22,b=[].slice.call(one('.bs',c).children),s=(w-L)/b.length,o='',m=0,at=0,z=big_?12:10.5;function st(e,k){return parseFloat(e.style.getPropertyValue(k)||e.style[k])||0}
 Q('.gy i',c).forEach(function(i){var y=top+ph*(1-st(i,'bottom')/100);o+=B(0,y,w,1,LINE)+X(0,y-5,say(i),z,400,DIM)});b.forEach(function(e,j){var u=Q('i',e).reduce(function(a,i){return a+st(i,'height')},0);if(u>m){m=u;at=j}});
 var end=-99;b.forEach(function(e,j){var p=0,x=L+j*s,g=Math.min(4,s*.14),l=one('small',e);Q('i',e).reverse().forEach(function(i){var u=st(i,'height');o+=B(x+g,top+ph*(1-(p+u)/100),s-2*g,ph*u/100,i.style.getPropertyValue('--c').trim()||VIO,2);p+=u});
  var tip=String(e.dataset.tip||'').replace(/<b>.*?<\/b>/,'').replace(/<[^>]+>/g,'').trim();if(j===at&&tip)o+=X(Math.max(L+30,Math.min(w-34,x+s/2)),top+ph*(1-p/100)-6,tip,z+1.5,700,TX,'middle');
  if(l&&x+s/2-wide(say(l),z)/2>end+4){o+=X(x+s/2,h-5,say(l),z,400,DIM,'middle');end=x+s/2+wide(say(l),z)/2}});return {h:h,html:o+B(0,top+ph,w,1,'#3a3e78')}}
/* the map as it is on screen, in squares because share.js places square pictures */
function atlas(e,w,big_){var m=window.MAP||window.map,src=one('canvas',e),n=big_?2:1,z=w/n,W=src.width,H=src.height,k=Math.min(W/n,H),x0=(W-k*n)/2,y0=(H-k)/2,o='';if(m&&m.redraw)m.redraw();
 for(var i=0;i<n;i++){var id='zxsnap'+i,c=document.getElementById(id);if(!c){c=document.createElement('canvas');c.id=id;c.hidden=true;document.body.appendChild(c)}c.width=c.height=Math.round(Math.min(k,1200));c.getContext('2d').drawImage(src,x0+k*i,y0,k,k,0,0,c.width,c.height);c.complete=true;c.naturalWidth=c.width;o+='<image data-from="#'+id+'" x="'+z*i+'" y="0" width="'+z+'" height="'+z+'" rx="0"/>'}
 var g=one('#mp-lg'),b=g?Q('.bar i',g):[],y=z;if(b.length){b.forEach(function(i,j){o+=B(w/b.length*j,z+14,w/b.length-1,12,getComputedStyle(i).backgroundColor,0)});Q('.lab span',g).forEach(function(l){o+=X(w*parseFloat(l.style.left)/100,z+44,say(l),big_?13:11,500,MID,'middle')});y=z+50}
 return {h:y,html:o}}

/* ---------- one button for each heading ---------- */
var ALSO=/^(要注意|注意|Caveats?|Watch out|Note)$/i,SKIP=/常见问题|FAQ|^来源|^Sources?$|相关(页面|阅读)|Related/i;
function find(){var F=[];
 Q('.zx-hero').forEach(function(e){if(one('svg.zx-g',e)&&shown(e)&&!away(e))F.push({el:e,k:'dial'})});
 Q('.dch').forEach(function(e){if(shown(e)&&!away(e))F.push({el:e,k:'months'})});
 Q('#re-map').forEach(function(e){if(one('canvas',e))F.push({el:e,k:'atlas'})});
 F=F.concat(lists(),ranks(),strips().filter(function(f){return f.k!=='bars'||strip(f.el).some(function(x){return x.n||x.v})}),panels());
 Q('table').forEach(function(e){if(!away(e)&&shown(e)&&e.rows.length>2&&!one('input,select,textarea',e))F.push({el:e,k:'table'})});
 /* a panel inside something already taken as a whole is not a figure of its own */
 return F.filter(function(f){return !F.some(function(g){return g!==f&&g.el!==f.el&&g.el.contains(f.el)&&!(g.k==='dial'&&f.k==='panel')||g!==f&&g.el===f.el&&F.indexOf(g)<F.indexOf(f)})})}
function heads(){return Q('h1,h2,h3,h4').filter(function(e){return shown(e)&&!away(e)&&!ALSO.test(say(e))&&!e.closest('.tls,.ers,ol.rk,.warn,.now .ft')})}
function over(H,e){var l=null,w=Q('h2,h3,h4').filter(function(h){return h.compareDocumentPosition(e)&4&&shown(h)&&!h.closest('.tls,.ers,ol.rk,.now .ft')}).pop();if(w&&ALSO.test(say(w)))return Q('h1,h2').filter(function(h){return h.compareDocumentPosition(e)&4&&shown(h)}).pop()||null;H.some(function(h){if(h.compareDocumentPosition(e)&4||h.contains(e)){l=h;return false}return true});return l}
function boss(H,h){if(!h||/H[12]/.test(h.tagName))return h;for(var i=H.indexOf(h);i>=0;i--)if(/H[12]/.test(H[i].tagName))return H[i];return h}
function sweep(){var H=heads(),G=new Map(),own=Q('.shr').filter(function(b){return !b.dataset.x}).map(function(b){return b.closest('table,.tls')?null:over(H,b)});
 /* a page script that arrived later wins */
 Q('.shr[data-x]').forEach(function(b){if(own.indexOf(b.zxh)>=0)b.remove()});
 find().forEach(function(f){var h=over(H,f.el);if(!G.has(h))G.set(h,[]);G.get(h).push(f)});
 G.forEach(function(L,h){if(own.indexOf(h)>=0||own.indexOf(boss(H,h))>=0&&h&&!/H[12]/.test(h.tagName)||h&&SKIP.test(say(h))||Q('.shr[data-x]').some(function(b){return b.zxh===h||h&&!document.contains(b.zxh)&&b.zxt===say(h)&&(b.zxh=h)}))return;
  L.sort(function(a,b){return a.el.compareDocumentPosition(b.el)&4?-1:1});place(h,L)})}
function flows(e){return /^(block|flow-root|list-item)$/.test(getComputedStyle(e).display)}
function place(h,L){var h1=one('h1'),name=h&&h!==h1?say(h):'',b=Z.share(name||(h1?(h1.firstChild.textContent||'').trim()||say(h1):document.title),function(){h=b.zxh;var H=heads(),N=find().filter(function(f){return over(H,f.el)===h}).sort(function(a,c){return a.el.compareDocumentPosition(c.el)&4?-1:1});return spec(h,N.length?N:L)});b.dataset.x=1;b.zxh=h;b.zxt=h?say(h):'';Q('svg',b).forEach(function(s){s.style.cssText='width:15px;height:15px;min-width:0;min-height:0;margin:0'});
 if(name&&flows(h.parentElement)&&!h.closest('a,label')&&!h.closest('.shrow')){Z.row(h,b);return}
 if(name&&!h.closest('a,label')){var p=h.closest('.hd');if(p&&getComputedStyle(p).display==='flex'){b.style.marginLeft='auto';p.appendChild(b);return}}
 var e=L[0].el,after=!name&&!/^(table|rank)$/.test(L[0].k);e=e.closest('.ut,.tw,.cbt,.tbw,.tblw,.panel,.re-mapw')||e;while(e.parentElement&&e.parentElement!==main&&!flows(e.parentElement))e=e.parentElement;
 var d=document.createElement('div'),q,x;d.className='xsh';d.appendChild(b);e.parentNode.insertBefore(d,after?e.nextSibling:e);
 /* beside a band that runs from edge to edge */
 q=document.documentElement.clientWidth-d.getBoundingClientRect().right;x=h1?h1.getBoundingClientRect().left:16;if(q<10&&x>10)d.style.marginRight=Math.round(Math.min(x,innerWidth*.2))+'px'}
function under(h,e){var s=[],x=h?(h.closest('.shrow')||h):null;for(var i=0;x&&i<4;i++){x=x.nextElementSibling;if(!x||x.contains(e)||x===e)break;if(/^(P|DIV)$/.test(x.tagName)&&/sub|tcap|nt|lede|cap/.test(x.className||'')||x.tagName==='P')s.push(say(x))}return s.join(' ')}
function spec(h,L){L=L.filter(function(f){return document.contains(f.el)&&shown(f.el)});if(!L.length)return T('这里还没有数字，请稍后再试。','Nothing to share here yet. Please try again in a moment.');
 var h1e=one('h1'),h1c=h1e?h1e.cloneNode(true):null;if(h1c)Q('small,.shr',h1c).forEach(function(x){x.remove()});if(h1c)Q('*',h1c).forEach(function(x){if(x.previousSibling&&/[^\s（(]$/.test(x.previousSibling.textContent)&&/^[A-Z0-9]/.test(say(x)))x.before(' ')});
 var up=h&&/H[34]/.test(h.tagName)?boss(heads(),h):null,h1=up&&up!==h&&up!==h1e?say(up):say(h1c),nm=h&&h!==h1e?say(h):'',COL=T('：',': '),t=!nm?h1:nm.indexOf(h1.slice(0,4))===0||nm.length>T(18,46)?nm:h1.length>T(16,40)?nm:h1+(/[？?！!]$/.test(h1)?' ':nm.indexOf(COL.trim())>0?T('，',', '):COL)+nm;
 var cap=(nm?under(h,L[0].el):say(one('.lede,.re-lede,.re-sub,header p,.tg')))||'';cap=cap.replace(/[^。.]*→/g,'').trim();
 var tb=null,note='';
 function parts(w,big_){var y=0,o='',lim=big_?640:1150,done=0;L.forEach(function(f){if(y>lim)return;var r=null,left=big_?14:20;
   if(f.k==='dial'){var c=panels().filter(function(p){return f.el.contains(p.el)})[0],C=c?c.cells.map(cell):[];if(big_&&C.length){var a=dial(f.el,330,1),q=cards(C.slice(0,4),w-380,0);r={h:Math.max(a.h,q.h),html:a.html+slide(q.html,380,(Math.max(a.h,q.h)-q.h)/2)}}else{r=dial(f.el,w,big_);if(C.length){var k=cards(C,w,big_);r={h:r.h+12+k.h,html:r.html+slide(k.html,0,r.h+12)}}}}
   else if(f.k==='panel'){if(L.some(function(g){return g.k==='dial'&&g.el.contains(f.el)}))return;r=cards((f.cells.every(function(c){return document.contains(c)})?f.cells:[].filter.call(f.el.children,big)).map(cell),w,big_)}
   else if(f.k==='bars'){var S=strip(f.el).filter(function(x){return x.n||x.v}).slice(0,24);if(!S.length)return;r=bands(S,w,big_)}
   else if(f.k==='months')r=months(f.el,w,big_);
   else if(f.k==='atlas')r=atlas(f.el,w,big_);
   else{if(tb&&tb!==f&&done>0&&y>420)return;if(f.k==='rank'&&!big_)left=15;var M=f.k==='list'?listed(f.el):f.k==='rank'?ranked(f.el,left):f.k==='rows'?rowed(f.el,left):grid(f.el,left);if(!M.rows.length)return;r=table(M,w,big_);tb=f}
   var hd='',p=f.el.previousElementSibling;if(L.length>1&&p&&/^(P|H4|FIGCAPTION|H3)$/.test(p.tagName)&&say(p).length<34&&f.k!=='panel'){hd=X(0,14,say(p),13.5,700,SKY);r={h:r.h+26,html:hd+slide(r.html,0,26)}}
   if(!isFinite(r.h))return;if(y)y+=22;o+=y?slide(r.html,0,y):r.html;y+=r.h;done++});
  return {h:Math.ceil(y),html:o}}
 L.forEach(function(f){if(note||!/table|rank/.test(f.k))return;var n=f.k==='table'?grid(f.el,1).n:f.el.children.length;if(n>20)note=T('按现在的顺序取前面几行，共 '+n+' 行。','The first rows as sorted now, of '+n+'.')});
 var lg=null,Le=L[0].el;var HH=heads();if(!/panel|table|list|rank|rows/.test(L[0].k))Q('.lg,.rt-lg,.re-lg',Le.parentElement).concat(Q('.lg,.rt-lg',Le)).some(function(g){if(over(HH,g)!==h)return false;var a=Q('span',g).map(function(s){var i=one('i',s),k=i&&getComputedStyle(i).backgroundColor;return i&&say(s)&&rgb(k)[3]!==0?[say(s),k]:null}).filter(Boolean);if(a.length>1)lg=a;return lg});
 if(L[0].k==='atlas'){var ky=say(one('#mp-lg b'))||say(one('.re-mapbar .on'));if(ky)t+=COL+ky;note=T('底图 © OpenStreetMap，OpenFreeMap。房价：Realtor.com。','Base map © OpenStreetMap, OpenFreeMap. Prices: Realtor.com.')}
 return {file:('zx-'+t).replace(/[^\w\u4e00-\u9fff-]+/g,'-').replace(/-+/g,'-').replace(/-$/,'').slice(0,60),title:t,sub:(brief(cap,T(76,160))+(note?T('',' ')+note:'')).trim(),legend:lg,plot:parts}}
/* moves drawn shapes; the picture is traced without transforms */
function slide(html,dx,dy){if(!dx&&!dy)return html;var s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.innerHTML=html;[].forEach.call(s.querySelectorAll('*'),function(e){
  ['x','x1','x2','cx'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,+e.getAttribute(k)+dx)});['y','y1','y2','cy'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,+e.getAttribute(k)+dy)});
  if(e.hasAttribute('points'))e.setAttribute('points',e.getAttribute('points').trim().split(/\s+/).map(function(p){p=p.split(',');return (+p[0]+dx).toFixed(1)+','+(+p[1]+dy).toFixed(1)}).join(' '));
  if(e.hasAttribute('d'))e.setAttribute('d',e.getAttribute('d').replace(/M([\d.-]+) ([\d.-]+)A(\S+) (\S+) 0 0 1 ([\d.-]+) ([\d.-]+)/,function(_,a,b,r,q,c,d){return 'M'+(+a+dx)+' '+(+b+dy)+'A'+r+' '+q+' 0 0 1 '+(+c+dx)+' '+(+d+dy)}))});return s.innerHTML}

var st=document.createElement('style');st.textContent='.xsh{display:flex;justify-content:flex-end;margin:14px 0 12px}.xsh .shr{position:static}.shrow:has(>.shr[data-x]){align-items:baseline}.old .shrow{align-items:flex-end}.old .shrow>:first-child{flex:1 1 170px}.old .shrow .shr{margin:0 0 8px}.old .shrow+.tcap{clear:both}';document.head.appendChild(st);
function go(){try{sweep()}catch(e){if(window.console)console.warn('xshare',e)}}
function start(){setTimeout(go,300);setTimeout(go,2200);setTimeout(go,6000);addEventListener('load',function(){setTimeout(go,900)});
 /* blocks that are drawn when scrolled to, or after a choice */
 var t=0;addEventListener('scroll',function(){clearTimeout(t);t=setTimeout(go,500)},{passive:true})}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
