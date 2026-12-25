/* Monthly revenue columns. D.c: ticker -> [name, NT$ million by month from 2015-01]; D.g: [key, name, tickers]; D.sum: tickers in the total. */
(function(){
var T=Z.T,$=Z.$,css=getComputedStyle(document.documentElement),v=function(n){return css.getPropertyValue(n).trim()},UP=v('--up'),DN=v('--dn'),C3=[v('--violet'),v('--sky'),v('--amber')],mode='v',pick='',MON='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
function at(ts,i){var s=0;for(var k=0;k<ts.length;k++){var x=D.c[ts[k]][1][i];if(x==null)return null;s+=x}return s}
function mon(i){var y=2015+(i/12|0),m=i%12;return T(y+' 年 '+(m+1)+' 月',MON[m]+' '+y)}
function amt(x){if(Z.zh){x/=100;return x>=1e4?(x/1e4).toFixed(2)+' 万亿':Z.fmt(x,x<100?1:0)+' 亿'}x/=1000;return x>=1000?'NT$'+(x/1000).toFixed(2)+'tn':'NT$'+Z.fmt(x,x<10?1:0)+'bn'}
function gr(a,b){return a==null||!b?null:(a/b-1)*100}
function step(r,n){var p=Math.pow(10,Math.floor(Math.log(r/n)/Math.LN10));return [1,2,5,10].map(function(m){return m*p}).filter(function(x){return r/x<=n})[0]}
/* the columns for a box W by H; also draws the shared picture */
function cols(W,H){
 var R=W<700?54:74,g=D.g.filter(function(x){return x[0]===pick})[0],ts=!pick?D.sum:g?g[2]:[pick],end=pick&&!g?D.c[pick][1].length-1:D.n,from=D.f;
 while(at(ts,from)==null)from++;
 var stack=!pick&&mode==='v',parts=stack?[D.g[0][2],D.g[1][2],D.sum.filter(function(t){return D.g[0][2].concat(D.g[1][2]).indexOf(t)<0})]:[ts],
  P=[];for(var i=from;i<=end;i++){var y=gr(at(ts,i),at(ts,i-12));if(mode==='v'||y!=null)P.push({i:i,v:at(ts,i),y:y,m:gr(at(ts,i),at(ts,i-1)),p:parts.map(function(q){return at(q,i)})})}
 var S=P.map(function(q){return mode==='v'?q.v:q.y}),hi=Math.max.apply(0,S.concat(0)),lo=Math.min.apply(0,S.concat(0)),s=step(hi-lo||1,4),B=H-26,Y=function(x){return 8+(hi-x)/(hi-lo||1)*(B-8)},bw=(W-R)/P.length,gap=bw>8?2:1,h='';
 for(var t=Math.ceil(lo/s)*s;t<=hi;t+=s)h+='<path d="M0 '+Y(t)+'H'+(W-R)+'" stroke="'+(Math.abs(t)<s/9?'#4a4d86':'#20234a')+'"/><text x="'+(W-R+8)+'" y="'+(Y(t)+4)+'">'+(Math.abs(t)<s/9?'0':mode==='v'?amt(t).replace('NT$',''):Z.fmt(t,0)+'%')+'</text>';
 P.forEach(function(q,k){var x=k*bw,o=k===P.length-1?1:.82;
  if(mode==='y'){h+='<rect x="'+x+'" y="'+Math.min(Y(q.y),Y(0))+'" width="'+(bw-gap)+'" height="'+Math.max(1,Math.abs(Y(q.y)-Y(0)))+'" fill="'+(q.y>=0?UP:DN)+'" opacity="'+o+'"/>'}
  else{var a=0;q.p.forEach(function(z,j){h+='<rect x="'+x+'" y="'+Y(a+z)+'" width="'+(bw-gap)+'" height="'+Math.max(0,Y(a)-Y(a+z)-(stack&&j?1:0))+'" fill="'+C3[j]+'" opacity="'+o+'"/>';a+=z})}
  if(q.i%12===0){var w=bw*12;if(w>34||(q.i/12)%2===0)h+='<text x="'+x+'" y="'+(H-6)+'">'+(2015+q.i/12)+'</text>'}});
 return {h:h,P:P,bw:bw,gap:gap,B:B,g:g,stack:stack}}
function draw(){
 var e=$('hx'),W=e.clientWidth,H=e.clientHeight,c=cols(W,H),P=c.P,bw=c.bw,gap=c.gap,B=c.B,g=c.g,stack=c.stack;
 e.setAttribute('viewBox','0 0 '+W+' '+H);e.innerHTML=c.h+'<g></g>';var o=e.lastChild;
 e.onpointermove=e.onpointerdown=function(ev){var k=Math.max(0,Math.min(P.length-1,Math.floor((ev.clientX-e.getBoundingClientRect().left)/bw))),q=P[k];
  o.innerHTML='<rect x="'+k*bw+'" y="0" width="'+(bw-gap)+'" height="'+B+'" fill="#f0f1ff" opacity=".14"/>';
  Z.tip(ev,'<b>'+mon(q.i)+'</b><br>'+amt(q.v)+(Z.zh?'新台币':'')+(q.y==null?'':T('<br>同比 ','<br>Year ')+Z.pc(q.y,1))+(q.m==null?'':T('，环比 ',', month ')+Z.pc(q.m,1))+(stack?'<br>'+names().map(function(n,j){return n+' '+amt(q.p[j])}).join('<br>'):''))};
 e.onpointerleave=function(){o.innerHTML='';Z.tip()};
 var L=P[P.length-1];$('hn').textContent=!pick?T(D.sum.length+' 家合计','All '+D.sum.length+' companies'):g?g[1]+T('，'+g[2].length+' 家合计',', '+g[2].length+' companies'):D.c[pick][0]+' '+pick;
 $('hv').textContent=amt(L.v);$('hy').textContent=Z.pc(L.y,1);$('hy').className=Z.cl(L.y);$('hc').textContent=T('新台币，'+mon(L.i)+'，同比',mon(L.i)+', against a year earlier');
 $('lg').innerHTML=stack?names().map(function(n,j){return '<span><i style="background:'+C3[j]+'"></i>'+n+'</span>'}).join(''):mode==='y'?'<span>'+T('每根柱子是当月营收和去年同月比','Each column is that month against the same month a year earlier')+'</span>':'';
 [].forEach.call(document.querySelectorAll('.hm tr[data-t]'),function(r){r.classList.toggle('on',r.dataset.t===pick)})}
function names(){return [D.g[0][1],D.g[1][1],T('其他五组','Other five groups')]}
Z.seg($('md'),function(x){mode=x;draw()});
$('pk').onchange=function(){pick=this.value;draw()};
document.querySelector('.hm').addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;pick=b.closest('tr').dataset.t;$('pk').value=pick;draw();document.querySelector('.hr').scrollIntoView({behavior:Z.still?'auto':'smooth'})});
/* on a phone the table opens at the newest months */
var tw=document.querySelector('.tw'),q=tw.querySelector('tr[data-t]').querySelectorAll('.q,.e'),z=q[q.length-1];if(tw.scrollWidth>tw.clientWidth)tw.scrollLeft=z.offsetLeft+z.offsetWidth-tw.clientWidth+6;
/* pictures to save or share */
var one=function(k,e){return (e||document).querySelector(k)},Q=function(k,e){return [].slice.call((e||document).querySelectorAll(k))},say=function(e){return e.textContent.trim()},ink=function(e){return getComputedStyle(e).color},MID='#b3b6da',TX='#f0f1ff';
var P={
 total:function(){var c=cols(406,200);return {title:pick||Z.zh?(pick?'':'台湾 AI 供应链 ')+$('hn').textContent.replace(/ \d{4}$/,'')+T('月营收',': monthly revenue'):'Taiwan AI supply chain, monthly revenue',num:[$('hv').textContent,$('hy').textContent,ink($('hy')),$('hc').textContent],
  legend:c.stack?names().map(function(n,j){return [n,C3[j]]}):null,sub:mode==='y'?T('每根柱子是当月营收和去年同月比','Each column is that month against the same month a year earlier'):null,file:pick||'all',
  plot:function(w,wide){var h=wide?380:290;return {h:h,html:cols(w,h).h}}}},
 growth:function(){return {title:say(one('.gp h2')),sub:T('台湾 AI 供应链 '+mon(D.n)+'营收。','Taiwan AI supply chain, '+mon(D.n)+'. ')+say(one('.gp .sub')),file:'growth',plot:function(w,wide){return ZShare.rows(w,Q('.gr>div:not(.h)').map(function(r){return {n:say(one('span b',r)),s:say(one('small',r)),v:parseFloat(one('u',r).style.width)/100,t:say(one('.n',r)),u:say(one('em',r)),uc:one('em',r).classList.contains('dn')?DN:UP}}),wide,{lab:T(230,300)})}}},
 /* the newest months of the table: one block upright, two side by side */
 map:function(){return {title:say(one('.ht h2')),sub:T('台湾 AI 供应链公司的月营收同比，单位 %','Taiwan AI supply chain: monthly revenue growth on the year, in %'),file:'companies',plot:function(w,wide){
  var X=ZShare.text,B=ZShare.rect,H=22,g=44,cw=wide?(w-g)/2:w,k=wide&&Z.zh?7:6,L=cw-k*42-T(76,66),hd=Q('.hm thead th').slice(1,-4).slice(-k),G=[],h='';
  Q('.hm tbody tr').forEach(function(r){if(r.className==='g')G.push([r]);else G[G.length-1].push(r)});
  var all=G.reduce(function(s,a){return s+a.length},0),y=[24,24],x=0,c=0;
  G.forEach(function(a){if(wide&&!c&&(y[0]-24)/H>=all/2-1)c=1;x=c*(cw+g);h+=X(x,y[c]+16,say(a[0]),12,500,MID);y[c]+=H;
   a.slice(1).forEach(function(r){var n=say(one('button',r)).replace(/ \(.*/,''),Y=y[c],m=Q('.q,.e',r).slice(-k),mx=Math.floor((L-6)/(Z.zh?13:6.9));h+=X(x,Y+15,n.length>mx?n.slice(0,mx-1)+'…':n,13,700,TX);
    m.forEach(function(d,j){if(d.className==='q')h+=B(x+L+j*42,Y,40,H-2,getComputedStyle(d).backgroundColor,2)+X(x+L+j*42+20,Y+14.5,say(d),12,500,'#fff','middle')});
    h+=X(x+cw,Y+15,say(one('.v',r)),12.5,700,TX,'end');y[c]+=H})});
  for(var i=0;i<=c;i++){hd.forEach(function(t,j){h+=X(i*(cw+g)+L+j*42+20,13,t.firstChild.textContent,11,500,MID,'middle')});h+=X(i*(cw+g)+cw,13,T('最新营收','Latest, NT$'),11,500,MID,'end')}
  return {h:Math.max(y[0],y[1])-2,html:h}}}}};
Q('.shr').forEach(function(b){ZShare(b,function(){var s=P[b.dataset.s]();s.file='zx-taiwan-revenue-'+s.file;s.url='zxcapitalgroup.com'+(Z.zh?'/zh':'')+'/industry/taiwan-revenue';return s})});
draw();var w=innerWidth;addEventListener('resize',function(){if(innerWidth!==w){w=innerWidth;draw()}});if(document.fonts)document.fonts.ready.then(draw)})();
