/* The A-share, the US and the Hong Kong stock list. Dots, search and filters all read the rows already in the table. */
(function(){
var T=Z.T,MK=D.us?['美股','us']:D.hk?['港股','hk']:['A股','a-share'],t=Z.$('ls'),b=t.tBodies[0],num=function(s){var v=parseFloat(s.replace(/[,$]/g,''));return isNaN(v)?null:v};
var S=[].map.call(b.rows,function(r){var c=r.cells,a=c[0].firstChild,v=[null,+c[1].dataset.v];
 for(var i=2;i<9;i++)v.push(num(c[i].textContent));
 var code=a.getAttribute('href').split('/').pop().slice(0,-5);return {r:r,n:a.firstChild.textContent,c:code,i:r.dataset.i,v:v,q:a.textContent.toLowerCase(),u:a.getAttribute('href')}});
var rows=S.slice();

/* every stock on its industry's line */
var box=Z.$('sw'),cv=box.querySelector('canvas'),x=cv.getContext('2d'),L=[].slice.call(box.querySelectorAll('button')),A=[],hot=null,W=0,H=0,P=9;
var by={};S.forEach(function(s){if(s.v[6]!==null)(by[s.i]=by[s.i]||[]).push(s)});
function place(w,h0){W=w||cv.clientWidth;H=h0||cv.clientHeight;A=[];var small=W<560,h=H/L.length;
 L.forEach(function(l,k){var mid=(k+.5)*h,done=[];
  /* biggest first on the line; the rest step aside, up and down in turn, as far as the line is high */
  (by[l.dataset.i]||[]).forEach(function(s){var r=D.us?Math.max(small?2.4:4.2,Math.min(small?9:17,Math.sqrt(s.v[1]/100)*(small?.055:.1))):Math.max(small?1.6:2.6,Math.min(small?6.5:11,Math.sqrt(s.v[1]/100)*(small?.045:.078))),px=P+s.v[6]/100*(W-2*P),room=h/2-r-1,y=0,j;
   for(j=0;j<=9;j++){y=(j%2?-1:1)*Math.ceil(j/2)/5*Math.max(room,0);if(!done.some(function(d){return Math.hypot(d.x-px,d.o-y)<(d.r+r)*.82}))break}
   if(j>9)y=((D.us?s.c.charCodeAt(0)+s.c.length:+s.c)%9-4)/4*Math.max(room,0);
   var d={s:s,x:px,o:y,y:mid+y,r:r};done.push(d);A.push(d)})})}
function dot(p){return p<=20?'124,214,240':p>=80?'242,181,107':'109,112,180'}
function draw(){var k=Math.min(2,devicePixelRatio||1),h=H/L.length;cv.width=W*k;cv.height=H*k;x.setTransform(k,0,0,k,0,0);
 x.fillStyle='rgba(43,46,88,.5)';[0,.25,.5,.75,1].forEach(function(f){x.fillRect(Math.round(P+f*(W-2*P)),0,1,H)});
 A.forEach(function(a){x.beginPath();x.arc(a.x,a.y,a.r,0,7);x.fillStyle='rgba('+dot(a.s.v[6])+','+(a.s.v[6]>20&&a.s.v[6]<80?.62:.8)+')';x.fill();if(a.r>4){x.strokeStyle='#0c0d20';x.lineWidth=1;x.stroke()}});
 L.forEach(function(l,i){var m=parseFloat(l.lastChild.textContent),px=P+m/100*(W-2*P);x.fillStyle='#0c0d20';x.fillRect(px-2.5,i*h+4,5,h-8);x.fillStyle='#fff';x.fillRect(px-1.5,i*h+5,3,h-10)});
 /* names of the biggest companies, where the line leaves room beside the dot */
 if(W>=560){x.font="500 12px 'Archivo','Noto Sans SC',sans-serif";x.textBaseline='middle';var used=[];
  A.slice().sort(function(p,q){return q.s.v[1]-p.s.v[1]}).slice(0,40).forEach(function(a){var w=x.measureText(a.s.n).width;
   [a.x+a.r+5,a.x-a.r-5-w].some(function(l){if(l<0||l+w>W||used.some(function(u){return Math.abs(u[2]-a.y)<h/2&&l<u[1]+10&&l+w>u[0]-10})||A.some(function(d){return d!==a&&Math.abs(d.y-a.y)<h/2&&d.x+d.r>l-3&&d.x-d.r<l+w+3}))return false;
    var k=Math.floor(a.y/h),m=P+parseFloat(L[k].lastChild.textContent)/100*(W-2*P);if(m>l-5&&m<l+w+5)return false;x.fillStyle='#d3d5f0';x.fillText(a.s.n,l,a.y+.5);used.push([l,l+w,a.y]);return true})})}
 if(hot){x.beginPath();x.arc(hot.x,hot.y,hot.r+3,0,7);x.strokeStyle='#fff';x.lineWidth=2;x.stroke()}}
function off(){if(hot){hot=null;draw()}box.classList.remove('h');Z.tip()}
function near(e){var q=cv.getBoundingClientRect(),mx=e.clientX-q.left,my=e.clientY-q.top,m=null,g=9;
 A.forEach(function(a){var d=Math.hypot(a.x-mx,a.y-my)-a.r;if(d<g){g=d;m=a}});
 if(m!==hot){hot=m;box.classList.toggle('h',!!m);draw()}
 Z.tip(e,m&&'<b>'+m.s.n+'</b> '+m.s.c+T('<br>市盈率 ','<br>P/E ')+m.s.v[5]+T(D.us||D.hk?'，历史分位 ':'，5 年分位 ',', above ')+m.s.v[6]+T('%<br>市值 ','% of its past<br>Market cap ')+m.s.r.cells[1].textContent)}
cv.addEventListener('pointermove',near);cv.addEventListener('pointerdown',near);cv.addEventListener('pointerleave',function(e){if(e.pointerType!=='touch')off()});addEventListener('scroll',off,{passive:true});
/* a finger has no hover: the first tap shows the figures, a second on the same stock opens it */
var last=null;cv.addEventListener('click',function(e){var a=hot;if(a&&(e.pointerType!=='touch'||a===last))location.href=a.s.u;last=a});
/* the same dots as a picture to save or share */
if(Z.share){var hh=box.parentNode.querySelector('.hd h2');Z.row(hh,Z.share(hh.textContent,function(){var lg=box.parentNode.querySelectorAll('.lgd span'),lab=function(e){return e.textContent.trim()};
 return {file:T(MK[0]+'估值分位',MK[1]+'-pe-ranks'),title:T(MK[0]+hh.textContent,hh.textContent),
  sub:hh.closest('.hd').querySelector('.sub').textContent.trim(),legend:[[lab(lg[0]),'#7cd6f0'],[lab(lg[1]),'#6d70b4'],[lab(lg[2]),'#f2b56b'],[lab(lg[3]),'#fff']],
  plot:function(w,wide){var x=ZShare.text,b=ZShare.rect,rh=wide?21:24,N=L.length,nw=wide?170:T(66,122),pw=w-nw-44,o='',top=20,k;
   place(pw,N*rh);[[0,T('最低','Lowest'),'start'],[.5,'50%','middle'],[1,T('最高','Highest'),'end']].forEach(function(f){k=nw+P+f[0]*(pw-2*P);o+=x(k,10,f[1],10.5,400,'#8f92bd',f[2])+b(k-.5,top,1,N*rh,'#23264e')});
   A.forEach(function(a){o+='<circle cx="'+(nw+a.x).toFixed(1)+'" cy="'+(top+a.y).toFixed(1)+'" r="'+a.r.toFixed(1)+'" style="fill:rgb('+dot(a.s.v[6])+');fill-opacity:.75;stroke:none"/>'});
   L.forEach(function(l,i){var y=top+i*rh,m=l.lastChild.textContent,q=nw+P+parseFloat(m)/100*(pw-2*P);o+=x(0,y+rh/2+4,l.firstChild.textContent,wide?13:12,500,'#f0f1ff')+b(q-2,y+3,4,rh-6,'#0c0d20')+b(q-1.2,y+3.5,2.4,rh-7,'#fff')+x(w,y+rh/2+4,m,12,700,'#f0f1ff','end')});
   hot=null;place();draw();return {h:top+N*rh,html:o}}}}))}
place();draw();if(document.fonts&&document.fonts.ready)document.fonts.ready.then(draw);
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;hot=null;place();draw()}});

/* the table */
var more=Z.$('more'),sel=Z.$('ind'),kind='',lim=50;
var F={low:function(s){return s.v[6]!==null&&s.v[6]<=20},dy:function(s){return s.v[8]>=4},up:function(s){return s.v[4]>0}};
function show(){var n=0;rows.forEach(function(s){var ok=(!sel.value||s.i===sel.value)&&(!kind||F[kind](s));if(ok)n++;s.r.className=ok&&n<=lim?'':'x'});
 Z.$('cnt').textContent=Z.fmt(n,0);Z.$('none').hidden=n>0;more.hidden=n<=lim;more.textContent=T('再看 '+Math.min(100,n-lim)+' 只','Show '+Math.min(100,n-lim)+' more')}
function reset(){lim=50;show()}
more.onclick=function(){lim+=100;show()};
sel.onchange=reset;Z.seg(Z.$('fs'),function(v){kind=v;reset()});
t.tHead.addEventListener('click',function(e){var k=e.target.closest('button');if(!k)return;var h=k.parentNode,c=h.cellIndex,up=h.getAttribute('aria-sort')==='descending';
 [].forEach.call(h.parentNode.cells,function(z){z.removeAttribute('aria-sort')});h.setAttribute('aria-sort',up?'ascending':'descending');
 rows.sort(function(p,q){var u=p.v[c],v=q.v[c];if(u===null||v===null)return u===v?0:u===null?1:-1;return (up?1:-1)*(u-v)});
 rows.forEach(function(s){b.appendChild(s.r)});reset()});
L.forEach(function(l){l.onclick=function(){sel.value=l.dataset.i;reset();Z.$('list').scrollIntoView()}});
show();
/* stock pages link to their sector */
var at0=/^#s-/.test(location.hash)&&Z.$(location.hash.slice(1));if(at0)addEventListener('load',function(){setTimeout(function(){at0.click()},60)});

/* search: opens the stock page */
var q=Z.$('q'),g=Z.$('sug'),at=0;
function hits(){var s=q.value.trim().toLowerCase();if(!s)return [];
 return S.filter(function(o){return o.q.indexOf(s)>=0}).sort(function(m,n){var f=function(o){return o.c.indexOf(s)===0||o.n.toLowerCase().indexOf(s)===0?0:1};return f(m)-f(n)}).slice(0,8)}
function list(){var h=hits(),v=q.value.trim();g.hidden=!v;q.setAttribute('aria-expanded',!!v);
 g.innerHTML=h.length?h.map(function(o,i){return '<a href="'+o.u+'"'+(i===at?' class="on"':'')+'><b>'+o.n+'</b><span>'+o.c+'　'+o.i+'</span></a>'}).join(''):'<p>'+(D.us?T('没有找到。这里只有标普 500 和纳斯达克 100 的成分股。','Not found. Only S&P 500 and Nasdaq-100 stocks are listed.'):D.hk?T('没有找到。这里是港股通持有的股票和热门公司，小公司可能不在。','Not found. Only the most followed companies are listed.'):'没有找到。这里只收了市值较大的公司，小公司可能不在。')+'</p>'}
q.addEventListener('input',function(){at=0;list()});q.addEventListener('focus',list);
q.addEventListener('keydown',function(e){var h=hits();if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();at=Math.max(0,Math.min(h.length-1,at+(e.key==='ArrowDown'?1:-1)));list()}
 else if(e.key==='Enter'&&h[at])location.href=h[at].u;else if(e.key==='Escape')g.hidden=true});
document.addEventListener('click',function(e){if(!e.target.closest('.fd'))g.hidden=true});
})();
