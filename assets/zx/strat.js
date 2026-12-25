/* /calculator/options/. D.s: strategies with their parts l ([C, P or S, quantity, strike, days]), and at the example settings
   the chance of profit p and the most made per $100 at risk r. Same sums as analyse() in scripts/gen_options_edu.py. */
(function(Z,K){var $=Z.$,T=Z.T,tx=K.tx,ln=K.ln,bx=K.bx,TX=K.TX,MID=K.MID,DIM=K.DIM,SKY=K.SKY,AMB=K.AMB,VIO='#b79af5',NEAR=30,S0=100,C=null,BY={};
D.s.forEach(function(s){BY[s.i]=s});
function pdf(x){return Math.exp(-x*x/2)/2.5066282746}
function cdf(x){var t=1/(1+.2316419*Math.abs(x)),p=pdf(x)*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));return x>0?1-p:p}
/* price, delta, theta a day, vega a point */
function bs(k,s,x,t,v){if(k==='S')return [s,1,0,0];if(t<1e-9)return [Math.max(0,k==='C'?s-x:x-s),0,0,0];var q=v*Math.sqrt(t),a=(Math.log(s/x)+(D.r+v*v/2)*t)/q,b=a-q,d=x*Math.exp(-D.r*t),g=s*pdf(a)*Math.sqrt(t)/100,h=-s*pdf(a)*v/(2*Math.sqrt(t));
 return k==='C'?[s*cdf(a)-d*cdf(b),cdf(a),(h-D.r*d*cdf(b))/365,g]:[d*cdf(-b)-s*cdf(-a),cdf(a)-1,(h+D.r*d*cdf(-b))/365,g]}
function val(L,s,el,v){var t=0;for(var i=0;i<L.length;i++)t+=L[i][1]*bs(L[i][0],s,L[i][2],Math.max(0,L[i][3]-el)/365,v)[0];return t}
function m(v){return v===Infinity||v===-Infinity?T('没有上限','No limit'):K.F(Math.abs(v)*100,'$')}
function px(v){return '$'+v.toFixed(2).replace(/\.00$/,'')}
function solve(s,v,v2,el){var L=s.l,cost=val(L,S0,0,v),stock=L.some(function(l){return l[0]==='S'}),g=[0,0,0],i;L.forEach(function(l){var b=bs(l[0],S0,l[2],l[3]/365,v);for(var j=0;j<3;j++)g[j]+=l[1]*b[j+1]});
 function end(x){return val(L,x,NEAR,v2)-cost}function now(x){return val(L,x,el,v2)-cost}
 var hi=-1e9,lo=end(1e-6),be=[],a=null;for(i=0;i<1200;i++){var x=.5+i*.25,p=end(x);hi=Math.max(hi,p);lo=Math.min(lo,p);if(a!==null&&(a<0&&p>=0||a>=0&&p<0)&&Math.abs(p-a)>1e-9)be.push(x-.25+.25*-a/(p-a));a=p}
 var sl=(end(600)-end(500))/100;if(sl>.3)hi=Infinity;if(sl<-.3)lo=-Infinity;
 var sd=v*Math.sqrt(NEAR/365),mu=Math.log(S0)+(D.r-v*v/2)*NEAR/365,pop=0,n=4000;for(i=0;i<n;i++){var z=-5+10*(i+.5)/n;if(end(Math.exp(mu+sd*z))>1e-9)pop+=pdf(z)*10/n}
 return {s:s,cost:cost,opt:stock?cost-S0:cost,stock:stock,g:g,end:end,now:now,hi:hi,lo:lo,be:be,up0:end(1e-6)>0,mu:mu,sd:sd,pop:pop,el:el,R:Math.max(30,Math.round(2.6*sd*100))}}
/* where it ends in profit, in words */
function zone(r){var b=r.be.map(px);function B(x){return '<b>'+x+'</b>'}if(!b.length)return r.up0?T('到期时怎么都赚','It ends in profit at any price'):T('到期时怎么都不赚','It ends in loss at any price');
 if(b.length===1)return r.up0?T('到期时跌破 '+B(b[0])+' 才赚','It pays below '+B(b[0])+' at expiry'):T('到期时高过 '+B(b[0])+' 就赚','It pays above '+B(b[0])+' at expiry');
 return r.up0?T('到期时跌破 '+B(b[0])+' 或涨过 '+B(b[1])+' 才赚','It pays below '+B(b[0])+' or above '+B(b[1])+' at expiry'):T('到期时在 '+B(b[0])+' 到 '+B(b[1])+' 之间就赚','It pays between '+B(b[0])+' and '+B(b[1])+' at expiry')}

function render(fresh){var s=BY[$('s').value],v=Math.max(5,K.num('iv'))/100,v2=Math.max(3,v*100+K.num('dv'))/100,el=Math.max(0,Math.min(NEAR,K.num('d')));C=solve(s,v,v2,el);
 $('nm').textContent=s.n;$('how').innerHTML=s.h.replace(/</g,'&lt;')+'<br>'+T('适合','')+s.g+T('。','.');$('be').innerHTML=zone(C)+T('。','.');
 var o=C.opt,q=(o>0?T('付 ','Pay '):T('收 ','Get '))+m(o);if(Math.abs(o)<.005)q='$0';
 $('st').innerHTML=[[C.stock?T('持股之外','Besides the shares'):T('开仓','To open'),q,''],[T('最多赚','Most it makes'),m(C.hi),'u'],[T('最多亏','Most it loses'),m(C.lo),'v'],[T('盈利概率','Chance of profit'),K.P(C.pop,0),'']].map(function(a){return '<div><small>'+a[0]+'</small><b class="'+a[2]+'">'+a[1]+'</b></div>'}).join('');
 function g(x){return '<b>'+(x<0?'−':'+')+'$'+Math.abs(x*100).toFixed(Math.abs(x*100)<10?1:0)+'</b>'}$('gr').innerHTML=T('刚开仓时：股价涨 $1 '+g(C.g[0])+'（Delta），过一天 '+g(C.g[1])+'（Theta），波动率升 1 点 '+g(C.g[2])+'（Vega）','At opening: price up $1 '+g(C.g[0])+' (delta), a day passing '+g(C.g[1])+' (theta), volatility up a point '+g(C.g[2])+' (vega)');
 if(fresh){D.s.forEach(function(q){$('x_'+q.i).hidden=q!==s});[].forEach.call(document.querySelectorAll('#pick button,.st-t tr[data-i]'),function(b){b.classList.toggle('on',b.dataset.i===s.i)});odds()}size()}

/* profit and loss over the price, and under it how likely each price is */
function chart(w,h,r,at){var sm=w<560,l=sm?44:58,x0=S0-r.R,x1=S0+r.R,dh=sm?44:58,b=h-dh-26,N=200,E=[],W=[],i,lo=0,hi=0,o='';
 for(i=0;i<=N;i++){var x=x0+(x1-x0)*i/N,a=r.end(x),c=r.now(x);E.push([x,a]);W.push([x,c]);lo=Math.min(lo,a,c);hi=Math.max(hi,a,c)}
 var pd=(hi-lo)*.09;lo-=pd;hi+=pd;function X(x){return l+(x-x0)/(x1-x0)*(w-l)}function Y(v){return 20+(hi-v)/(hi-lo)*(b-20)}
 var st=K.nice(hi-lo,5);for(i=Math.ceil(lo/st);i*st<=hi;i++){var g=i*st;o+=ln(l,Y(g),w,Y(g),i?K.RULE:'#8487b3',i?1:1.5)+tx(l-8,Y(g)+4,(g<0?'−':g>0?'+':'')+'$'+Z.fmt(Math.abs(g*100),0),sm?10.5:12,500,i?DIM:MID,'end')}
 function fill(fn,col){var p=E.map(function(e){return [X(e[0]),Y(fn(e[1],0))]});return K.area(p,[[X(x0),Y(0)],[X(x1),Y(0)]],col,';fill-opacity:.24')}
 o+=fill(Math.max,SKY)+fill(Math.min,AMB)+ln(X(S0),20,X(S0),b,'#8487b3',1,'3 4')+tx(X(S0),12,T('现价 $100','Price now $100'),12,500,MID,'middle');
 o+=K.path(W.map(function(e){return [X(e[0]),Y(e[1])]}),VIO,2.5)+K.path(E.map(function(e){return [X(e[0]),Y(e[1])]}),TX,3);
 r.be.forEach(function(e){if(e<x0||e>x1)return;var s=px(e),q=K.wide(s,13)/2+4,t=Math.min(w-q,Math.max(l+q,X(e)));o+='<circle cx="'+X(e).toFixed(1)+'" cy="'+Y(0).toFixed(1)+'" r="6" style="fill:'+TX+';stroke:#0c0d20;stroke-width:3"/><text x="'+t.toFixed(1)+'" y="'+(Y(0)-13).toFixed(1)+'" text-anchor="middle" style="font:800 13px var(--num);fill:'+TX+';stroke:#0c0d20;stroke-width:4;paint-order:stroke">'+s+'</text>'});
 var sp=K.nice(r.R*2,sm?5:8);for(i=Math.ceil(x0/sp);i*sp<=x1;i++)o+=tx(Math.min(w-14,Math.max(l+12,X(i*sp))),b+17,'$'+i*sp,sm?11:12,500,DIM,'middle');
 /* the hump: one bar per step, coloured by whether that price ends in profit */
 var y1=h,mx=0,H=[];for(i=0;i<=N;i+=2){var x2=E[i][0],z=x2>0?(Math.log(x2)-r.mu)/r.sd:-9,p=x2>0?pdf(z)/x2:0;mx=Math.max(mx,p);H.push([x2,p,E[i][1]>0])}var bw=(w-l)/(N/2);
 H.forEach(function(e){var k=e[1]/mx*(dh-6);if(k>.4)o+=bx(Math.max(l,X(e[0])-bw/2+.4),y1-k,Math.min(bw-.8,w-X(e[0])+bw/2-.4),k,e[2]?SKY:AMB,0)});o+=tx(l,y1-dh+16,T('到期价格落在哪','Where it may end'),12,500,MID)+tx(w,y1-dh+16,T('赚钱 ','Profit ')+K.P(r.pop,0),sm?12:13,700,SKY,'end');
 if(at!=null){var e=r.end(at),n=r.now(at);o+=ln(X(at),20,X(at),h,TX,1)+'<circle cx="'+X(at).toFixed(1)+'" cy="'+Y(n).toFixed(1)+'" r="5" style="fill:'+VIO+';stroke:#0c0d20;stroke-width:2"/><circle cx="'+X(at).toFixed(1)+'" cy="'+Y(e).toFixed(1)+'" r="5" style="fill:'+TX+';stroke:#0c0d20;stroke-width:2"/>'}
 return {html:o,h:h,l:l,x0:x0,x1:x1}}
function key(w,y){var a=T('到期那天','At expiry'),b=T('第 '+C.el+' 天','Day '+C.el),x=w<560?44:58;return ln(x,y-4,x+18,y-4,TX,3)+tx(x+24,y,a,13,500,TX)+ln(x+T(94,98),y-4,x+T(112,116),y-4,VIO,2.5)+tx(x+T(118,122),y,b,13,500,TX)}
var last=null,at=null;
function main(){var w=K.wd('ch'),h=w<560?360:430,q=chart(w,h,C,at);last=q;q={h:h+26,html:key(w,12)+'<g transform="translate(0 26)">'+q.html+'</g>'};K.put('ch',q,w)}
function size(){if(!C)return;main()}

/* chance of profit against the most made for each $100 at risk */
function scat(w){var sm=w<560,h=sm?470:460,l=sm?40:56,o='',t=46,b=h-66,L=D.s,x0=.28,x1=.9,room=K.room(w,h-24),lg=Math.log,r0=.6,r1=6000;
 function X(p){return l+(p-x0)/(x1-x0)*(w-l-10)}function Y(s){return s.e==='hi'?22:s.e==='lo'?b+22:t+(lg(r1)-lg(s.r))/(lg(r1)-lg(r0))*(b-t)}
 o+=bx(l,6,w-l,32,'#15172f',4)+bx(l,b+6,w-l,32,'#2a1f1c',4)+tx(w-10,27,T('赚没有上限','Gain has no limit'),12,500,SKY,'end')+tx(l+10,b+27,T('亏没有上限','Loss has no limit'),12,500,AMB);room.put([w-T(80,120),8,w,36]);room.put([l,b+8,l+T(84,126),b+36]);
 [1,10,100,1000].forEach(function(v){var y=Y({r:v});o+=ln(l,y,w,y,K.RULE)+tx(l-8,y+4,'$'+Z.fmt(v,0),sm?11:12,500,DIM,'end')});for(var p=.3;p<.91;p+=.1)o+=tx(X(p),h-4,Math.round(p*100)+'%',12,500,DIM,'middle');
 L.forEach(function(s){room.put([X(s.p)-6,Y(s)-6,X(s.p)+6,Y(s)+6])});var cur=C?C.s:null,O=L.slice().sort(function(a,b){return (b===cur)-(a===cur)});
 return {h:h,html:o+O.map(function(s){var x=X(s.p),y=Y(s),me=s===cur,z=me?14:sm?11:12.5,n=s.n.replace(/（.*|\s\(.*/,'').replace(/^Diagonal$/,'Diagonal'),W=K.wide(n,z)*(Z.zh?.94:1.04),k=null;[[x+11,y+z*.36,''],[x-11,y+z*.36,'end'],[x,y-11,'middle'],[x,y+z+8,'middle'],[x+8,y-9,''],[x+8,y+z+6,''],[x-8,y-9,'end'],[x-8,y+z+6,'end']].some(function(p){var a=p[2]==='end'?p[0]-W:p[2]?p[0]-W/2:p[0];if(a>=l-4&&room.free([a,p[1]-z*.85,a+W,p[1]+z*.2])){k=p;return true}});
  return '<g class="pt" data-i="'+s.i+'"><circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+(me?9:6.5)+'" style="fill:'+(s.c?K.VIO:SKY)+(me?';stroke:#fff;stroke-width:3':'')+'"/>'+(k?tx(k[0],k[1],n,z,me?800:500,me?TX:MID,k[2]):'')+'</g>'}).reverse().join('')}}
function odds(){$('h_od').textContent=T('越容易赢的，赢的时候赚得越少','The more often it wins, the less it wins');$('t_od').innerHTML=T('横轴是盈利概率，纵轴是冒 $100 的风险最多赚多少。<span class="kv">紫色</span>是付钱开仓，<span class="ks">蓝色</span>是收钱开仓。','Across: chance of profit. Up: the most made for each $100 at risk. <span class="kv">Violet</span> pays to open, <span class="ks">blue</span> gets paid.');var w=K.wd('od');K.put('od',scat(w),w)}
K.onwidth(function(){size();odds()});

var S;S=K.state(['s','d','iv','dv'],render);
function pick(i,up){if(!BY[i])return;S.set('s',i);S.go();if(up)scrollTo({top:0,behavior:Z.still?'auto':'smooth'});if(window.gtag)gtag('event','tool_use',{tool:'options_edu',filter:'s:'+i})}
$('pick').onclick=function(e){var b=e.target.closest('button');if(b)pick(b.dataset.i)};
document.querySelector('.st-t').onclick=function(e){var b=e.target.closest('tr[data-i]');if(b)pick(b.dataset.i,true)};
$('od').addEventListener('click',function(e){var g=e.target.closest('.pt');if(g){Z.tip(null);pick(g.dataset.i,true)}});
$('od').addEventListener('pointermove',function(e){if(e.pointerType==='touch')return;var g=e.target.closest('.pt'),s=g&&BY[g.dataset.i];Z.tip(e,s?'<b>'+s.n+'</b><br>'+T('盈利概率 ','Chance of profit ')+K.P(s.p,0)+(s.r?'<br>'+T('冒 $100 最多赚 $','Makes at most $')+s.r.toFixed(s.r<10?1:0)+T('',' per $100 at risk'):''):null)});$('od').addEventListener('pointerleave',function(){Z.tip(null)});
/* reading the chart: follow the pointer, or a finger sliding sideways */
function read(e){var b=$('ch').getBoundingClientRect(),p=(e.clientX-b.left-last.l)/(b.width-last.l);if(p<0||p>1)return gone();at=Math.round((last.x0+(last.x1-last.x0)*p)*2)/2;main();function f(v){return '<b>'+(v<0?'−':'+')+m(v)+'</b>'}Z.tip(e,T('股价 ','Price ')+'<b>'+px(at)+'</b><br>'+T('到期 ','At expiry ')+f(C.end(at))+'<br>'+T('第 '+C.el+' 天 ','Day '+C.el+' ')+f(C.now(at)))}
function gone(){if(at===null)return;at=null;main();Z.tip(null)}
$('ch').addEventListener('pointermove',read);$('ch').addEventListener('pointerdown',read);$('ch').addEventListener('pointerleave',gone);$('ch').addEventListener('pointercancel',gone);
function link(){var i=location.hash.slice(1);if(BY[i])pick(i)}link();addEventListener('hashchange',link);
(function(){var e=$('pick'),b=e.querySelector('.on');if(b&&e.scrollWidth>e.clientWidth)e.scrollLeft=b.offsetLeft-e.offsetLeft-(e.clientWidth-b.offsetWidth)/2})();

var F='zx-options';
K.pic('main',T('盈亏图','the payoff chart'),F,function(){return {title:C.s.n,num:[K.P(C.pop,0),T('盈利概率','chance of profit'),SKY,T('最多赚 ','makes at most ')+m(C.hi)+T('，最多亏 ',', loses at most ')+m(C.lo)],sub:C.s.h,legend:[[T('到期那天','At expiry'),TX],[T('第 '+C.el+' 天','Day '+C.el),VIO]],plot:function(w,wide){var q=chart(w,wide?400:360,C);return {h:q.h,html:q.html,cls:'pc'}}}});
K.pic('od',T('胜率和收益','odds and gains'),F,function(){return {title:$('h_od').textContent,sub:T('横轴盈利概率，纵轴冒 $100 的风险最多赚多少','Across: chance of profit. Up: most made per $100 at risk'),legend:[[T('付钱开仓','Pays to open'),K.VIO],[T('收钱开仓','Gets paid'),SKY]],plot:function(w){var q=scat(w);return {h:q.h,html:q.html,cls:'pc'}}}});
})(Z,K);
