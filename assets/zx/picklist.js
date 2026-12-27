/* Picks against the S&P 500. D.d: dates; D.s: ticker -> weekly total-return prices; D.b: ticker -> {years: price at the start}; D.m: the ticker to beat. */
(function(){
var T=Z.T,$=Z.$,yr=1,pin='',M=D.m,tick=M!=='SPY',e=$('cx'),tb=$('tb'),NS=Object.keys(D.s),nm={},end=D.d.length-1,C={w:'#7cd6f0',l:'#f2b56b',m:'#ffffff'};
[].forEach.call(tb.querySelectorAll('.nmb'),function(b){nm[b.dataset.t]=b.querySelector('b').textContent});
function start(){var a=D.d[end],y=(+a.slice(0,4)-yr)+a.slice(4),i=0;while(D.d[i+1]<=y)i++;return i}
function usd(v){return '$'+Z.fmt(Math.round(v),0)}
function day(s){return Z.zh?s.slice(0,4)+' 年 '+(+s.slice(5,7))+' 月 '+(+s.slice(8))+' 日':s}
function draw(pic){
 var W=pic?pic[0]:e.clientWidth,H=pic?pic[1]:e.clientHeight,ph=W<700,R=ph?64:176,B=H-26,i0=start(),n=end-i0,spy=D.s[M][end]/D.b[M][yr],L=[],miss=[];
 NS.forEach(function(t){var b=D.b[t][yr];if(!b){miss.push(nm[t]);return}
  var v=[1];for(var i=i0+1;i<=end;i++)v.push(D.s[t][i]/b);L.push({t:t,v:v,x:v[n],c:t===M?'m':v[n]>spy?'w':'l'})});
 var hi=1,lo=1;L.forEach(function(q){q.v.forEach(function(x){if(x>hi)hi=x;if(x<lo)lo=x})});
 var a=Math.log(lo),z=Math.log(hi),Y=function(x){return 10+(z-Math.log(x))/(z-a)*(B-14)},X=function(k){return k/n*(W-R)},h='',ax='',lg=[.1,.2,.3,.5,.7,1,1.5,2,3,5,7,10,20,30,50,100,200],last=1e9;
 lg.filter(function(x){return x>=lo&&x<=hi}).reverse().forEach(function(x){var y=Y(x);if(x!==1&&(Math.abs(y-last)<34||Math.abs(y-Y(1))<34&&x<1))return;last=y;h+='<path d="M0 '+y+'H'+(W-R)+'" stroke="'+(x===1?'#4a4d86':'#20234a')+'"/>';ax+='<text x="0" y="'+(y-6)+'">'+usd(x*1e4)+'</text>'});
 var step=yr===1?(ph?4:2):yr===3?(ph?12:6):yr===5?12:ph?24:12,seen='';
 for(var i=i0+1;i<=end;i++){var m=D.d[i].slice(0,7);if(m!==seen){seen=m;var k=+m.slice(0,4)*12+ +m.slice(5)-1;if(k%step===0&&X(i-i0)<W-R-24)h+='<text x="'+X(i-i0)+'" y="'+(H-4)+'">'+(step>=12?m.slice(0,4):Z.zh?(+m.slice(5))+' 月':'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[+m.slice(5)-1])+'</text>'}}
 /* names at the right end, pushed apart so none overlap */
 L.sort(function(p,q){return q.x-p.x});var g=ph?17:20;L.forEach(function(q){q.y=Y(q.x)});
 for(var r=0;r<60;r++)for(var j=1;j<L.length;j++){var o=g-(L[j].y-L[j-1].y);if(o>0){L[j-1].y-=o/2;L[j].y+=o/2}}
 var top=L[0].y-10,bot=L[L.length-1].y-(B-2);if(top<0)L.forEach(function(q){q.y-=top});else if(bot>0)L.forEach(function(q){q.y-=bot});
 L.slice().sort(function(p,q){return (p.c==='m')-(q.c==='m')}).forEach(function(q){var p='M'+q.v.map(function(x,k){return X(k).toFixed(1)+' '+Y(x).toFixed(1)}).join('L');
  h+='<g class="g" data-t="'+q.t+'"><path class="hit" d="'+p+'"/><path d="'+p+'" stroke="'+C[q.c]+'"'+(q.c==='m'?' style="stroke-width:3"':' opacity=".85"')+'/><path d="M'+(W-R)+' '+Y(q.x)+'L'+(W-R+12)+' '+q.y+'" stroke="'+C[q.c]+'" opacity=".5" style="stroke-width:1"/><text x="'+(W-R+16)+'" y="'+(q.y+4)+'" style="fill:'+C[q.c]+'">'+(ph||tick?q.t:(Z.zh?nm[q.t].replace(/（.*/,'').replace('·哈撒韦 B 股',''):q.t)+'  '+Z.pc((q.x-1)*100,0))+'</text></g>'});
 if(pic)return '<g id="cx">'+h+ax+'</g>';
 e.setAttribute('viewBox','0 0 '+W+' '+H);e.innerHTML=h+ax+'<path id="vl" stroke="#8487b3" d=""/>';e.L=L;e.i0=i0;e.k=(W-R)/n;e.B=B;e.n=n;
 var win=L.filter(function(q){return q.c==='w'}).length,all=L.length-1;
 $('ct').textContent=T('近 '+yr+' 年，'+all+' 只里有 '+win+' 只跑赢标普 500',win+' of '+all+' beat the S&P 500 over '+(yr>1?yr+' years':'a year'));
 $('ms').textContent=miss.length?T(miss.join('、')+'上市不到 '+yr+' 年，没有画出',miss.join(' and ')+': listed less than '+yr+' years, not shown'):'';
 var by={};L.forEach(function(q){by[q.t]=q.c});[].forEach.call(tb.tBodies[0].rows,function(r){r.classList.toggle('w',by[r.dataset.t]==='w');r.classList.toggle('l',by[r.dataset.t]==='l')});mark(pin)}
function mark(t){e.classList.toggle('sel',!!t);[].forEach.call(e.querySelectorAll('.g'),function(g){g.classList.toggle('on',g.dataset.t===t||!!t&&g.dataset.t===M)});[].forEach.call(tb.tBodies[0].rows,function(r){r.classList.toggle('on',!!pin&&r.dataset.t===pin)})}
e.onpointermove=function(ev){var g=ev.target.closest('.g'),t=g?g.dataset.t:'',b=e.getBoundingClientRect(),k=Math.round((ev.clientX-b.left)/e.k);
 if(!pin)mark(t);t=t||pin;if(k<0||k>e.n||!t){$('vl').setAttribute('d','');Z.tip();if(!t)return}
 k=Math.max(0,Math.min(e.n,k));var f=function(x){return e.L.filter(function(q){return q.t===x})[0]},q=f(t),s=f(M);if(!q)return;
 $('vl').setAttribute('d','M'+k*e.k+' 0V'+e.B);
 Z.tip(ev,'<b>'+day(k?D.d[e.i0+k]:D.d[e.i0])+'</b><br>'+(tick?t:nm[t])+' '+usd(q.v[k]*1e4)+T('（','  (')+Z.pc((q.v[k]-1)*100,1)+T('）',')')+(t===M?'':'<br>'+(tick?M:nm[M])+' '+usd(s.v[k]*1e4)+T('（','  (')+Z.pc((s.v[k]-1)*100,1)+T('）',')')))};
e.onpointerleave=function(){$('vl').setAttribute('d','');Z.tip();mark(pin)};
e.onclick=function(ev){var g=ev.target.closest('.g');pin=g&&g.dataset.t!==pin?g.dataset.t:'';mark(pin)};
tb.onpointerover=function(ev){var r=ev.target.closest('tbody tr');if(!pin&&ev.pointerType==='mouse')mark(r?r.dataset.t:'')};tb.onpointerleave=function(){mark(pin)};
tb.onclick=function(ev){var b=ev.target.closest('.nmb'),h=ev.target.closest('th button');
 if(b){pin=pin===b.dataset.t?'':b.dataset.t;mark(pin);var y=e.getBoundingClientRect();if(pin&&(y.top<0||y.bottom>innerHeight))$('ct').scrollIntoView({behavior:Z.still?'auto':'smooth'})}
 if(h){var th=h.parentNode,c=th.cellIndex,dn=th.getAttribute('aria-sort')!=='descending',bd=tb.tBodies[0];[].forEach.call(tb.tHead.rows[0].cells,function(x){x.removeAttribute('aria-sort')});th.setAttribute('aria-sort',dn?'descending':'ascending');
  var val=function(r){var x=r.cells[c];return x.dataset.v!==undefined?+x.dataset.v:parseFloat(x.textContent.replace(/[$,]/g,''))};
  [].slice.call(bd.rows).sort(function(p,q){var a=val(p),b=val(q);return isNaN(a)?1:isNaN(b)?-1:dn?b-a:a-b}).forEach(function(r){bd.appendChild(r)})}};
var fq=$('fq');if(fq)fq.oninput=function(){var q=fq.value.trim().toLowerCase();[].forEach.call($('ft').tBodies[0].rows,function(r){r.hidden=!!q&&r.textContent.toLowerCase().indexOf(q)<0})};
Z.seg($('yr'),function(v){yr=+v;draw()});draw();
if(Z.share){var ct=$('ct'),su=ct.parentNode.querySelector('.sub');Z.row(ct,Z.share(T('和标普 500 比','Against the S&P 500'),function(){return {file:(tick?'etf':'stocks')+'-vs-sp500-'+yr+'y',title:ct.textContent,sub:su?su.textContent.trim():'',legend:[[T('跑赢标普 500','Beat the S&P 500'),C.w],[T('跑输','Behind it'),C.l],[T('标普 500','S&P 500'),C.m]],
 plot:function(w,wide){var h=wide?460:440;return {h:h,html:draw([w,h])}}}}))}
var w=innerWidth;addEventListener('resize',function(){if(innerWidth!==w){w=innerWidth;draw()}});if(document.fonts)document.fonts.ready.then(function(){draw()})})();
