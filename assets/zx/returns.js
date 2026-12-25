/* /returns/: D.rows = {k,n,c,u,r:{own|cny|usd:{ytd|y1|y3|y5|y10:[change %, worst fall %]}},y:{year:change},s first month}. */
(function(Z,K){var $=Z.$,T=Z.T,pc=Z.pc,cl=Z.cl,per='ytd',cur='own',kind='',
PN={ytd:T('今年以来','This year'),y1:T('近一年','Over one year'),y3:T('近三年','Over three years'),y5:T('近五年','Over five years'),y10:T('近十年','Over ten years')},YR={y1:1,y3:3,y5:5,y10:10},
CN={own:T('各按自己的货币计价','each in its own currency'),cny:T('都折成人民币','all in yuan'),usd:T('都折成美元','all in dollars')},
day=T(D.asof.replace(/-/g,'/'),new Date(D.asof+'T12:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'}));
function items(all){return D.rows.filter(function(r){return r.r[cur][per]&&(all||!kind||r.c===kind)}).map(function(r){var a=r.r[cur][per];return {k:r.k,n:r.n,c:r.c,u:r.u,v:a[0],d:a[1]}})}
function yearly(v){return YR[per]>1?pc((Math.pow(1+v/100,1/YR[per])-1)*100,1):''}
function money(v){var m=1e4*(1+v/100);return Z.zh?m>=1e5?(m/1e4).toFixed(1)+' 万':Z.fmt(m,0):Z.fmt(m,0)}
function list(){var L=K.sorted(items()),g=L.map(function(t){return K.g(t.v)}),hi=Math.max.apply(0,g.concat(0)),lo=Math.min.apply(0,g.concat(0)),k=100/(hi-lo||1),z=-lo*k,yr=YR[per]>1;
 $('tb').innerHTML='<div class="rw h"><span></span><span>'+T('资产','Asset')+'</span><span></span><span>'+T('涨跌','Change')+'</span><span>'+(yr?T('平均每年','A year'):'')+'</span><span>'+T('中途最多跌过','Worst fall')+'</span><span>'+T('1 万变成','10,000 became')+'</span></div>'+
 L.map(function(t,i){var h=Math.abs(K.g(t.v))*k,tag=t.u?'a':'div';return '<'+tag+' class="rw"'+(t.u?' href="'+t.u+'"':'')+' style="--c:'+K.CO[t.c]+'"><span class="n">'+(i+1)+'</span><span><i class="kd"></i>'+t.n+'</span><span class="br" style="--z:'+z.toFixed(2)+'%"><i style="left:'+(t.v<0?z-h:z).toFixed(2)+'%;width:'+h.toFixed(2)+'%"></i></span><b class="n '+cl(t.v)+'">'+K.big(t.v)+'</b><span class="n">'+(yr?'<span class="m">'+T('平均每年 ','A year ')+'</span>'+yearly(t.v):'')+'<span class="m">'+(yr?T('，',', '):'')+T('中途最多跌过 ','worst fall ')+pc(t.d,1)+'</span></span><span class="n">'+pc(t.d,1)+'</span><span class="n">'+money(t.v)+'</span></'+tag+'>'}).join('')}
function draw(){var I=items(),sp=K.sky($('sky'),I),no=D.rows.filter(function(r){return !r.r[cur][per]&&(!kind||r.c===kind)});
 $('st').innerHTML=K.say(I,PN[per]);$('lh').textContent=PN[per]+T('，一项项看',', line by line');
 $('un').textContent=(sp&&innerWidth>900?T('柱顶数字是涨跌百分比。','Figures on the bars are percent. '):'')+T((innerWidth>900?'柱子':'横条')+'按倍数画：翻一倍和跌一半一样长。','Bars follow the multiple: a double and a halving are equally long. ')+(no.length?T('没列的上市或发布不够久：','Too young to list: ')+no.map(function(r){return r.n+T('（'+r.s.replace('-',' 年 ').replace(' 0',' ')+' 月起）',' (from '+r.s+')')}).join(T('、',', '))+T('。','.'):'');list()}
Z.seg($('pr'),function(v){per=v;draw()});Z.seg($('cr'),function(v){cur=v;draw()});
$('kf').innerHTML=K.ORD.map(function(c){return '<button data-c="'+c+'" style="--c:'+K.CO[c]+'" aria-pressed="false"><i class="kd"></i>'+K.KN[c]+'</button>'}).join('');
$('kf').onclick=function(e){var b=e.target.closest('button');if(!b)return;kind=kind===b.dataset.c?'':b.dataset.c;[].forEach.call(this.children,function(x){var o=x.dataset.c===kind;x.classList.toggle('on',o);x.setAttribute('aria-pressed',o)});draw()};
/* ---- year by year ---- */
var CORE=Object.keys(D.core),YS=D.years,sel='btc',q=$('qt'),by={},GAP=18,CH=42;D.rows.forEach(function(r){by[r.k]=r});
var COL=YS.map(function(y){return CORE.filter(function(k){return by[k]&&by[k].y[y]!==undefined}).map(function(k){return {k:k,n:by[k].n.replace(' QQQ',''),v:by[k].y[y]}}).sort(function(a,b){return b.v-a.v})});
function head(i){return YS[i]+(i===YS.length-1?T(' 至今',' so far'):'')}
function where(k){return COL.map(function(c){for(var i=0;i<c.length;i++)if(c[i].k===k)return i;return -1})}
function quilt(){var W=q.clientWidth,n=YS.length,w=(W-GAP*(n-1)-4)/n,o='',P=where(sel),pts=[];q.style.height=30+CORE.length*CH+'px';
 COL.forEach(function(c,i){var x=2+i*(w+GAP);o+='<p class="n" style="left:'+(x-8)+'px;width:'+(w+16)+'px">'+head(i)+'</p>';c.forEach(function(t,j){o+='<button data-k="'+t.k+'" class="'+(t.k===sel?'on':'')+'" style="left:'+x+'px;top:'+(30+j*CH)+'px;width:'+w+'px;height:'+(CH-4)+'px;background:'+Z.tone(t.v,60)+'">'+(w<92?D.core[t.k]:t.n)+'<small>'+K.big(t.v)+'</small></button>'});
  if(P[i]>=0&&i<n-1&&P[i+1]>=0)pts.push('<line x1="'+(x+w+2)+'" y1="'+(30+P[i]*CH+CH/2-2)+'" x2="'+(x+w+GAP-2)+'" y2="'+(30+P[i+1]*CH+CH/2-2)+'" stroke="#fff" stroke-width="2"/>')});
 q.innerHTML=o+'<svg>'+pts.join('')+'</svg>';q.classList.add('sel');
 $('qs').innerHTML=tell(sel)}
function tell(k){var P=where(k),f=0,l=0,b=0;P.forEach(function(p,i){if(p<0)return;b++;if(p===0)f++;if(p===COL[i].length-1)l++});var p=P[P.length-1]+1;
 return T('白框是<b>'+by[k].n+'</b>：'+b+' 年里 '+f+' 次第一，'+l+' 次垫底，今年排第 '+p+'。点别的格子换一种看。','Outlined: <b>'+by[k].n+'</b>, first in '+f+' and last in '+l+' of '+b+' years, now no. '+p+'. Pick any tile to follow another.')}
q.onclick=function(e){var b=e.target.closest('button');if(b){sel=b.dataset.k;var s=q.parentNode.scrollLeft;quilt();q.parentNode.scrollLeft=s}};
/* ---- pictures ---- */
var TT=T('大类资产排行','Asset returns, ranked');
function pic(side){return Z.share(TT,function(){var I=items();return {file:T('资产排行-','asset-returns-')+PN[per].replace(/\s/g,'-').toLowerCase()+'-'+D.asof,title:kind?K.KN[kind]+T('排行：',', ranked: ')+PN[per].toLowerCase():TT+T('：',': ')+PN[per].toLowerCase(),
 sub:T('截至 ','To ')+day+T('，',', ')+CN[cur]+T((side?'。数字是涨跌百分比，长短按倍数画。':'。横条按倍数画。'),(side?'. Figures in percent; bars follow the multiple.':'. Bars follow the multiple.')),legend:kind?null:K.legend(I),side:side,plot:function(w,wide){return wide&&side?K.still(I,w):K.draw(I,w,wide)}}})}
$('kr').appendChild(pic(true));Z.row($('lh'),pic(false));
Z.row($('qh'),Z.share($('qh').textContent,function(){return {file:T('每年资产排行-','returns-by-year-')+YS[0]+'-'+YS[YS.length-1],title:T('每年谁领先：',"Each year's ranking, ")+YS[0]+T(' 到 ',' to ')+YS[YS.length-1],sub:T('从上到下按当年涨跌排，今年截至 '+day.slice(5)+'。','Best at the top; this year to '+day.replace(/, \d+$/,'')+'. ')+$('qs').textContent.replace(T(/点别的.*$/,/Pick any.*$/),''),
 plot:function(w,wide){var x=ZShare.text,r=ZShare.rect,n=YS.length,g=wide?12:3,cw=(w-g*(n-1))/n,ch=wide?30:34,P=where(sel),o='';
  COL.forEach(function(c,i){var X=i*(cw+g);o+=x(X+cw/2,12,wide?head(i):YS[i],wide?12:10.5,700,'#f0f1ff','middle');c.forEach(function(t,j){var y=20+j*ch,on=t.k===sel,s=wide?t.n:D.core[t.k],f=Math.min(wide?12:10.5,(cw-3)/(s.replace(/[\x00-\x7f]/g,'').length+s.replace(/[^\x00-\x7f]/g,'').length*.62));
    if(on)o+=r(X-1.5,y-1.5,cw+3,ch,'#fff',3);o+=r(X,y,cw,ch-3,Z.tone(t.v,60),2)+x(X+cw/2,y+ch/2-3,s,f,on?700:500,'#fff','middle')+x(X+cw/2,y+ch/2+(wide?8:8.5),K.big(t.v),wide?10.5:8.5,on?700:400,'#fff','middle')});
   if(wide&&i<n-1&&P[i]>=0&&P[i+1]>=0)o+='<line x1="'+(X+cw+1)+'" y1="'+(20+P[i]*ch+ch/2-2)+'" x2="'+(X+cw+g-1)+'" y2="'+(20+P[i+1]*ch+ch/2-2)+'" stroke="#fff" stroke-width="1.6"/>'});
  return {h:20+CORE.length*ch,html:o}}}}));
draw();quilt();q.parentNode.scrollLeft=9999;
var rz,rw=innerWidth;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){draw();quilt()},150)});
})(Z,ZRank);
