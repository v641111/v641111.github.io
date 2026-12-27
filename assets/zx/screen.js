/* Stock screens: the map of the whole pool, then sorting, industry filter and unfolding of the list. */
(function(){
var box=Z.$('mp'),cv=box.querySelector('canvas'),x=cv.getContext('2d'),P=D.p,A=[],hot=null,W,H,phone;
var F=",'Archivo','Noto Sans SC',sans-serif",LOGT=[.5,1,2,5,10,20,50,100,200];
function axis(d,log,a,b){var f=log?Math.log:function(v){return v},lo=f(d[0]),hi=f(d[1]);
 return function(v,edge){if(v===null)v=d[1];v=Math.max(d[0],Math.min(d[1],v));return a+(f(v)-lo)/(hi-lo)*(b-a)}}
function ticks(d,log,n){if(log)return LOGT.filter(function(v){return v>=d[0]&&v<=d[1]});
 var r=(d[1]-d[0])/n,s=[1,2,5,10,20,50].filter(function(v){return v>=r})[0],o=[];for(var v=Math.ceil(d[0]/s)*s;v<=d[1];v+=s)o.push(v);return o}
function num(v){return v<0?'−'+-v:''+v}
/* what the map is drawn with: the canvas of the page, or shapes for a picture (ZShare) */
function ink(w){x.font='500 '+w+'px'+F}
var PEN={poly:function(q,f){x.beginPath();q.forEach(function(a,i){x[i?'lineTo':'moveTo'](a[0],a[1])});x.closePath();x.fillStyle=f;x.fill()},
 line:function(a,b,c,d,col,w,dash){x.setLineDash(dash?[4,4]:[]);x.lineWidth=w;x.strokeStyle=col;x.beginPath();x.moveTo(a,b);x.lineTo(c,d);x.stroke();x.setLineDash([])},
 dot:function(a,b,r,f,s){x.beginPath();x.arc(a,b,r,0,7);x.fillStyle=f;x.fill();if(s){x.strokeStyle=s;x.lineWidth=1.2;x.stroke()}},
 text:function(s,a,b,al,col,w,z,halo){x.font=w+' '+z+'px'+F;x.textAlign=al;if(halo){x.lineWidth=4;x.lineJoin='round';x.strokeStyle='#0c0d20';x.strokeText(s,a,b)}x.fillStyle=col;x.fillText(s,a,b)}};
function paint(pen,W,H,phone,pad){
 var L=pad+38,R=W-pad,T=42,B=H-46,X=axis(D.xd,D.xlog,L,R),Y=axis(D.yd,D.ylog,B,T);
 if(D.zone)pen.poly(D.zone.map(function(q){return [X(q[0]),Y(q[1])]}),'rgba(166,132,230,.13)');
 ticks(D.yd,D.ylog,6).forEach(function(v){var y=Math.round(Y(v))+.5;pen.line(L,y,R,y,'rgba(179,182,218,.1)',1);pen.text(num(v)+D.yu,L-10,y,'right','#8487b3',500,12)});
 ticks(D.xd,D.xlog,phone?5:10).forEach(function(v){pen.text(num(v)+D.xu,X(v),B+17,'center','#8487b3',500,12)});
 pen.text(D.yl,pad,9,'left','#b3b6da',500,12);pen.text(D.xl,R,H-8,'right','#b3b6da',500,12);
 var A=P.map(function(p){return {p:p,x:X(p[2]),y:Y(p[3]),r:Math.max(phone?1.6:2,Math.min(phone?15:26,Math.sqrt(p[4])*(phone?.12:.2)))+(p[5]?1.2:0)}});
 A.forEach(function(a){if(a.p[5])pen.dot(a.x,a.y,a.r,'rgba(178,146,240,.88)','#0c0d20');else pen.dot(a.x,a.y,a.r,'rgba(92,97,160,.42)')});
 /* threshold lines, over the dots so they stay readable */
 D.th.forEach(function(t){var a;if(t[0]==='x')a=[X(t[1]),T,X(t[1]),B];else if(t[0]==='y')a=[L,Y(t[1]),R,Y(t[1])];else{var m=Math.min(D.xd[1],D.yd[1]);a=[X(0),Y(0),X(m),Y(m)]}pen.line(a[0],a[1],a[2],a[3],'rgba(124,214,240,.75)',1.2,1)});
 var used=[];
 function free(b){return b[0]>=L-34&&b[2]<=W-4&&b[1]>=T-22&&b[3]<=B&&!used.some(function(u){return b[0]<u[2]&&b[2]>u[0]&&b[1]<u[3]&&b[3]>u[1]})}
 D.th.forEach(function(t){ink(12);var w=x.measureText(t[2]).width,px,py,al='left';
  if(t[0]==='x'){px=X(t[1])+6;py=T-10;if(px+w>R){px=X(t[1])-6;al='right'}}else if(t[0]==='y'){px=R;py=Y(t[1])-11;al='right'}else{var m=Math.min(D.xd[1],D.yd[1])*.93;px=X(m)-8;py=Y(m);al='right'}
  pen.text(t[2],px,py,al,'#7cd6f0',500,12,1);used.push(al==='left'?[px,py-9,px+w,py+9]:[px-w,py-9,px,py+9])});
 /* names: the leaders first, then the biggest picks, wherever there is room */
 var on=A.filter(function(a){return a.p[5]}).reverse(),big=on.slice().sort(function(a,b){return b.p[4]-a.p[4]}),q=on.slice(0,6).concat(big.slice(0,10)),n=0,mx=phone?6:14,z=phone?12:13;
 q.filter(function(a,i){return q.indexOf(a)===i}).forEach(function(a){if(n>=mx)return;x.font='700 '+z+'px'+F;var w=x.measureText(a.p[1]).width,g=a.r+5;
  [[a.x+g,a.y,'left'],[a.x-g,a.y,'right'],[a.x,a.y-a.r-10,'center'],[a.x,a.y+a.r+10,'center']].some(function(o){var l=o[2]==='left'?o[0]:o[2]==='right'?o[0]-w:o[0]-w/2,b=[l-3,o[1]-9,l+w+3,o[1]+9];
   if(!free(b))return false;used.push(b);pen.text(a.p[1],o[0],o[1],o[2],'#f0f1ff',700,z,1);n++;return true})});
 return A}
function draw(){
 var k=Math.min(2,devicePixelRatio||1);W=box.clientWidth;H=box.clientHeight;phone=W<700;cv.width=W*k;cv.height=H*k;x.setTransform(k,0,0,k,0,0);x.clearRect(0,0,W,H);x.textBaseline='middle';
 A=paint(PEN,W,H,phone,parseFloat(getComputedStyle(document.querySelector('.lgd')).paddingLeft));
 if(hot){x.beginPath();x.arc(hot.x,hot.y,hot.r+3,0,7);x.strokeStyle='#fff';x.lineWidth=2;x.stroke()}}
/* the map as a picture to save or share */
if(Z.share){var sb=Z.share(document.querySelector('h1').textContent.trim(),function(){var n=P.filter(function(p){return p[5]}).length;
 return {file:location.pathname.split('/').pop().replace('.html','')+'-map',title:document.querySelector('h1').textContent.trim()+'：'+n+' 只入选',sub:'横轴：'+D.xl+'；纵轴：'+D.yl+'。圆越大，市值越大。',legend:[['入选','#b292f0'],['没入选','#5c61a0']],
  plot:function(w,wide){var o='',h=wide?470:420,AN={left:'start',center:'middle',right:'end'},f=function(v){return v.toFixed(1)};
   paint({poly:function(q,c){o+='<polygon points="'+q.map(function(a){return f(a[0])+','+f(a[1])}).join(' ')+'" style="stroke:none;fill:'+c+'"/>'},
    line:function(a,b,c,d,col,lw,dash){o+='<line x1="'+f(a)+'" y1="'+f(b)+'" x2="'+f(c)+'" y2="'+f(d)+'" style="stroke:'+col+';stroke-width:'+lw+(dash?';stroke-dasharray:4 4':'')+'"/>'},
    dot:function(a,b,r,c,s){o+='<circle cx="'+f(a)+'" cy="'+f(b)+'" r="'+f(r)+'" style="fill:'+c+';stroke:'+(s||'none')+'"/>'},
    text:function(s,a,b,al,col,wt,z,halo){o+=ZShare.text(f(a),f(b+z*.36),s,z,wt,col,AN[al]).replace('style="','style="'+(halo?'paint-order:stroke;stroke:#0c0d20;stroke-width:4px;':''))}},w,h,!wide,0);
   return {h:h,html:o}}}});document.querySelector('.mp .lgd').appendChild(sb);
 var ib=document.querySelector('.cmp .ib'),ih=ib&&ib.parentNode.querySelector('h2'),h1=document.querySelector('h1').textContent.trim();
 if(ih)Z.row(ih,Z.share(ih.textContent,function(){return {file:location.pathname.split('/').pop().replace('.html','')+'-industries',title:h1+'：'+ih.textContent,sub:ib.parentNode.querySelector('.sub').textContent,
  plot:function(w,wide){return ZShare.rows(w,[].map.call(ib.children,function(r){return {n:r.querySelector('span').textContent,v:parseFloat(r.querySelector('i').style.width)/100,t:r.querySelector('b').textContent+' 只'}}),wide,{lab:200,val:80})}}}))}
function val(v,u){return num(Math.round(v*10)/10)+u}
function near(e){var q=cv.getBoundingClientRect(),mx=e.clientX-q.left,my=e.clientY-q.top,m=null,g=14;
 A.forEach(function(a){var d=Math.hypot(a.x-mx,a.y-my)-a.r-(a.p[5]?4:0);if(d<=g){g=d;m=a}});
 if((m&&m.p[0])!==(hot&&hot.p[0])){hot=m;box.classList.toggle('h',!!m);draw()}
 var s=function(t){return t.replace(/（.*?）/g,'')};
 Z.tip(e,m&&'<b>'+m.p[1]+'</b> '+m.p[0]+(m.p[5]?'，入选':'')+'<br>'+s(D.xl)+' '+val(m.p[2],D.xu)+'<br>'+s(D.yl)+' '+val(m.p[3],D.yu)+'<br>市值 '+Z.fmt(m.p[4],0)+' 亿')}
cv.addEventListener('pointermove',near);cv.addEventListener('pointerdown',near);
function off(){if(hot){hot=null;draw()}Z.tip()}
cv.addEventListener('pointerleave',function(e){if(e.pointerType!=='touch')off()});addEventListener('scroll',off,{passive:true});
/* a finger has no hover: the first tap shows the figures, a second on the same stock opens it */
var last='';cv.addEventListener('click',function(e){var c=hot?hot.p[0]:'';if(c&&(e.pointerType!=='touch'||c===last))location.href='/zh/a-share/stock/'+c+'.html';last=c});
draw();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(draw);
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;hot=null;draw()}});
var on=document.querySelector('.st .on');if(on)on.parentNode.scrollLeft=on.offsetLeft-on.parentNode.offsetLeft-20;

/* what changed, one panel per trading day */
if(Z.$('dy')){var pn=document.querySelectorAll('#chg .pn');Z.seg(Z.$('dy'),function(v){[].forEach.call(pn,function(p,i){p.hidden=i!=v})})}

/* the list */
var t=Z.$('ls');if(!t)return;
var b=t.tBodies[0],rows=[].slice.call(b.rows),more=Z.$('more'),ind='',all=false,CUT=30;
function show(){var n=0;rows.forEach(function(r){var m=!ind||r.dataset.i===ind;if(m)n++;r.hidden=!m||!all&&n>CUT});more.hidden=all||n<=CUT;more.textContent='展开其余 '+(n-CUT)+' 只'}
more.onclick=function(){all=true;show()};
t.tHead.addEventListener('click',function(e){var k=e.target.closest('button');if(!k)return;var h=k.parentNode,c=h.cellIndex,was=h.getAttribute('aria-sort'),up=was==='descending';
 [].forEach.call(h.parentNode.cells,function(z){z.removeAttribute('aria-sort')});h.setAttribute('aria-sort',up?'ascending':'descending');
 rows.sort(function(p,q){var u=p.cells[c].dataset.v,v=q.cells[c].dataset.v;if(u===''||v==='')return u===v?0:u===''?1:-1;return (up?1:-1)*(u-v)});
 rows.forEach(function(r){b.appendChild(r)});show()});
if(Z.$('ig'))Z.seg(Z.$('ig'),function(v){ind=v;show()});
show();
})();
