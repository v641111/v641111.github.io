/* The three house-buying tools: what can I buy, rent or buy, cities side by side. Needs RE (page data) and LC (re-chart.js).
   The formulas are the same as in scripts/re_tools.py; change both together. */
(function(){
var T=Z.T,$=Z.$,A,CT=[],BY={},COL=['#a684e6','#7cd6f0','#f2b56b','#f08cc0'];
function Q(k,e){return [].slice.call((e||document).querySelectorAll(k))}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function usd(v){return v==null||!isFinite(v)?'—':'$'+Math.round(v).toLocaleString('en-US')}
function r2(v,k){return Math.round(v/k)*k}
function big(v){return Z.zh&&v>=1e4?(v/1e4).toFixed(v>=1e6?0:1).replace(/\.0$/,'')+' 万':usd(v)}
function pc(v){return v==null?'—':(v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(1)+'%'}
function nm(c){return Z.zh&&c.z?c.z:c.n}
function st(c){return c.t.split(',').pop().trim()}
function num(id){var v=parseFloat(($(id)||{}).value);return isFinite(v)&&v>=0?v:0}
function pay(L,r,n){var i=r/1200;n=n||360;return i?L*i/(1-Math.pow(1+i,-n)):L/n}
function page(c){return (Z.zh?'/zh':'')+'/realestate/metros/'+c.s+'/'}

/* ---------- a city box: type, choose from the list ---------- */
function picker(id,on){var b=$(id),q=b.querySelector('input'),u=b.querySelector('ul'),at=0,L=[];
 function show(){var s=q.value.trim().toLowerCase();L=CT.filter(function(c){return !s||c.t.toLowerCase().indexOf(s)>=0||(c.z&&c.z.indexOf(s)>=0)}).sort(function(a,b){return (a.rk||9999)-(b.rk||9999)}).slice(0,8);at=0;draw()}
 function draw(){u.innerHTML=L.map(function(c,i){return '<li role="option" data-i="'+i+'"'+(i===at?' class="on"':'')+'>'+esc(nm(c))+' <span>'+esc(c.t)+'</span></li>'}).join('')||'<li class="nil">'+T('没有找到这个城市','No such city')+'</li>';u.hidden=false;q.setAttribute('aria-expanded','true')}
 function hide(){u.hidden=true;q.setAttribute('aria-expanded','false')}
 function take(i){if(!L[i])return;hide();q.blur();on(L[i],q)}
 q.addEventListener('focus',function(){q.select();var s=q.value;q.value='';show();q.value=s;q.select()});q.addEventListener('input',show);
 q.addEventListener('keydown',function(e){if(e.key==='ArrowDown'||e.key==='ArrowUp'){at=(at+(e.key==='ArrowDown'?1:-1)+L.length)%(L.length||1);draw();e.preventDefault()}else if(e.key==='Enter'){take(at);e.preventDefault()}else if(e.key==='Escape')hide()});
 u.addEventListener('mousedown',function(e){var l=e.target.closest('li[data-i]');e.preventDefault();if(l)take(+l.dataset.i)});q.addEventListener('blur',hide);
 return q}

/* ---------- long tables: first rows, then all; a click on a heading sorts ---------- */
function more(){Q('.rt-more').forEach(function(b){b.addEventListener('click',function(){$(b.dataset.for).classList.add('all');b.hidden=true})})}
function kpi(a){$('kpi').innerHTML=a.map(function(x){return '<div><small>'+x[0]+'</small><b>'+x[1]+'</b>'+(x[2]?'<em>'+x[2]+'</em>':'')+'</div>'}).join('')}

/* ================= what can I buy ================= */
function cost(P,o,tax){var L=Math.max(0,P*(1+A.close/100)-o.cash);return pay(L,o.rate)+P*(tax+A.ins)/1200+(L>.8001*P?L*A.pmi/1200:0)}
function budget(o){return Math.max(0,Math.min(o.inc/12*o.f,o.inc/12*o.b-o.debt))}
/* the dearest home whose monthly cost fits, with at least 5% down plus closing costs in cash */
function reach(o,tax){var lo=0,hi=o.cash/(.05+A.close/100),b=budget(o);if(cost(hi,o,tax)<=b)return hi;for(var i=0;i<50;i++){var m=(lo+hi)/2;if(cost(m,o,tax)<=b)lo=m;else hi=m}return lo}
function need(P,o,tax){var c=cost(P,o,tax);return 12*Math.max(c/o.f,(c+o.debt)/o.b)}
function afford(){var tb=$('tbl'),S={size:100,only:0,k:3,dir:0,touched:0},KEY='zx-afford',R=[],pts=[];
 try{var s=JSON.parse(localStorage.getItem(KEY)||'null');if(s)['inc','cash','debt'].forEach(function(k){if(s[k]!=null)$(k).value=s[k]})}catch(e){}
 function read(){var m=+Q('#lim .on')[0].dataset.v;return {inc:num('inc'),cash:num('cash'),debt:num('debt'),rate:num('rate'),f:(m?A.front2:A.front)/100,b:(m?A.back2:A.back)/100}}
 function run(){var o=read();try{localStorage.setItem(KEY,JSON.stringify({inc:o.inc,cash:o.cash,debt:o.debt}))}catch(e){}
  var P=reach(o,RE.us.tax),L=Math.max(0,P*(1+A.close/100)-o.cash),B=budget(o);
  R=CT.filter(function(c){return c.tax}).map(function(c){var n=need(c.hv,o,c.tax),dn=o.cash/c.hv>=.05+A.close/100;return {c:c,need:n,mo:cost(c.hv,o,c.tax),st:dn&&o.inc>=n?2:dn&&o.inc*1.2>=n?1:0,cash:dn}});
  var top=R.filter(function(r){return (r.c.rk||9999)<=100}),ok=top.filter(function(r){return r.st===2}),all=R.filter(function(r){return r.st===2}).length;
  var short=o.cash/(.05+A.close/100)<=P*1.0001;
  kpi([[T('大约能买的房价','Price you can afford'),usd(r2(P,1000)),T('按全美平均房产税 '+RE.us.tax.toFixed(1)+'% 算','at the average US property tax of '+RE.us.tax.toFixed(1)+'%')],
   [T('每月开销','Monthly cost'),usd(cost(P,o,RE.us.tax)),T('上限 ','limit ')+usd(B)],[T('贷款','Loan'),usd(r2(L,1000)),T('首付 ','down payment ')+(P?Math.round((P-L)/P*100):0)+'%'],
   [T('前 100 大城市买得起','Of the 100 largest metros'),ok.length,T('全部 '+R.length+' 个里有 '+all+' 个','and '+all+' of all '+R.length)]]);
  var d=ok.slice().sort(function(a,b){return b.c.hv-a.c.hv})[0],x=top.filter(function(r){return r.st<2&&r.cash}).sort(function(a,b){return a.need-b.need})[0],h;
  if(!B)h=T('其他还款已经占满了可用的额度，先降低每月还款再来看。','Your other debt payments already use the whole limit. Bring those down first.');
  else if(!ok.length)h=T('前 100 大都市区的典型房都还买不起。','The typical home is out of reach in all of the 100 largest metros.');
  else h=T('前 100 大都市区里，你买得起 <b>'+ok.length+' 个</b>城市的典型房，其中最贵的是 <b>'+esc(nm(d.c))+'</b>。','You can afford the typical home in <b>'+ok.length+'</b> of the 100 largest metros; the dearest of them is <b>'+esc(nm(d.c))+'</b>.');
  if(B&&short)h+=T('现在卡住你的是现金：首付至少要 5%，再加 3% 过户费。',' Cash is your limit here: you need at least 5% down plus 3% closing costs.');
  else if(B&&x)h+=T('离得最近的是 '+esc(nm(x.c))+'，年收入再多 '+usd(r2(x.need-o.inc,100))+' 就够。',' Next in line is '+esc(nm(x.c))+', with '+usd(r2(x.need-o.inc,100))+' more income a year.');
  $('verdict').innerHTML=h;map();if(S.touched)rows()}
 function shown(){var q=$('q').value.trim().toLowerCase();return R.filter(function(r){return (!S.size||(r.c.rk||9999)<=S.size)&&(!S.only||r.st===2)&&(!q||r.c.t.toLowerCase().indexOf(q)>=0||(r.c.z&&r.c.z.indexOf(q)>=0))})}
 function val(r,k){var c=r.c;return [nm(c),c.hv,r.mo,r.need,c.inc,c.inc?c.inc/r.need:null][k]}
 function rows(){var L=shown().sort(function(a,b){var u=val(a,S.k),v=val(b,S.k);if(u==null||v==null)return (u==null)-(v==null);var c=typeof u==='string'?u.localeCompare(v,Z.zh?'zh':'en'):u-v;return S.dir?-c:c});
  tb.querySelector('tbody').innerHTML=L.map(function(r,i){var c=r.c;return '<tr class="'+(i>24?'hid ':'')+'s'+r.st+'"><td class="re-nm"><a href="'+page(c)+'">'+esc(nm(c))+'</a> <span class="mut">'+esc(Z.zh&&c.z?c.t:st(c))+'</span></td><td>'+usd(c.hv)+'</td><td>'+usd(r.mo)+'</td><td><b>'+(r.cash?usd(r.need):T('首付不够','More cash first'))+'</b></td><td>'+usd(c.inc)+'</td><td>'+(c.inc?Math.round(c.inc/r.need*100)+'%':'—')+'</td></tr>'}).join('')||'<tr><td colspan="6">'+T('没有符合条件的城市','No metro fits')+'</td></tr>';
  Q('th',tb).forEach(function(t,i){t.className=i===S.k?'s'+S.dir:''});var b=Q('.rt-more')[0];tb.classList.remove('all');b.hidden=L.length<=25;b.textContent=T('展开全部 '+L.length+' 个','Show all '+L.length)}
 function touch(){S.touched=1;rows()}
 /* the country in dots, metros on top */
 function map(hot){var el=$('map'),w=el.clientWidth;if(!w||typeof HS==='undefined')return;var G=draw(w,Math.round(w*.6),hot);pts=G.pts;el.innerHTML='<svg viewBox="0 0 '+w+' '+G.h+'" width="'+w+'" height="'+G.h+'">'+G.html+'</svg>'}
 function draw(w,h,hot){var rad=Math.PI/180,n=.6029,C=1.3488,r0=Math.sqrt(C-2*n*Math.sin(37.5*rad))/n,sc=Math.min(w/.84,h/.53),ox=w/2;h=Math.round(sc*.53);
  function at(la,lo){var r=Math.sqrt(C-2*n*Math.sin(la*rad))/n,t=n*(lo+96)*rad;return [ox+r*Math.sin(t)*sc,h/2-(r0-r*Math.cos(t))*sc+5]}
  var d=HS.home.map(function(p){var q=at(p[0]*.3,p[1]*.3);return 'M'+q[0].toFixed(1)+' '+q[1].toFixed(1)+'h.01'}).join(''),o='<path d="'+d+'" style="fill:none;stroke:#23264f;stroke-width:'+(sc*.0036).toFixed(1)+';stroke-linecap:round"/>',P=[],F=['#565a94','#f2b56b','#7cd6f0'];
  R.slice().sort(function(a,b){return a.st-b.st||(b.c.rk?0:1)-(a.c.rk?0:1)||(a.c.rk||9999)-(b.c.rk||9999)}).forEach(function(r){var c=r.c;if(c.la==null||c.la<24||c.la>50||c.lo<-125)return;var q=at(c.la,c.lo),z=c.rk<=25?6.4:c.rk<=100?4.6:c.rk<=300?3:2;z*=Math.max(.62,Math.min(1.15,w/820));P.push([q[0],q[1],r]);
   o+='<circle cx="'+q[0].toFixed(1)+'" cy="'+q[1].toFixed(1)+'" r="'+z.toFixed(1)+'" style="fill:'+F[r.st]+';stroke:#0c0d20;stroke-width:'+(hot===r?0:1)+'"/>'});
  if(hot){var q=at(hot.c.la,hot.c.lo);o+='<circle cx="'+q[0]+'" cy="'+q[1]+'" r="9" style="fill:none;stroke:#fff;stroke-width:2"/>'}return {h:h,html:o,pts:P}}
 var el=$('map'),last=null;
 function near(e){var b=el.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,m=null,d=170;pts.forEach(function(p){var q=(p[0]-x)*(p[0]-x)+(p[1]-y)*(p[1]-y)-(p[2].c.rk<=100?30:0);if(q<d){d=q;m=p[2]}});return m}
 el.addEventListener('pointermove',function(e){var m=near(e);if(m!==last){last=m;map(m)}el.style.cursor=m?'pointer':'';Z.tip(e,m&&'<b>'+esc(nm(m.c))+'</b> '+usd(m.c.hv)+'<br>'+(m.cash?T('需要年收入 ','Income needed ')+usd(r2(m.need,100)):T('首付还不够 5%','Cash covers less than 5% down')))});
 el.addEventListener('pointerleave',function(){Z.tip();if(last){last=null;map()}});el.addEventListener('click',function(e){var m=near(e);if(m)location.href=page(m.c)});
 $('rt-afford').addEventListener('input',function(){S.touched=1;run()});
 $('lim').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;Q('button',$('lim')).forEach(function(x){x.classList.toggle('on',x===b)});S.touched=1;run()});
 [['size','size'],['only','only']].forEach(function(a){$(a[0]).addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;Q('button',$(a[0])).forEach(function(x){x.classList.toggle('on',x===b)});S[a[1]]=+b.dataset.v;touch()})});
 $('q').addEventListener('input',touch);Q('th',tb).forEach(function(t,i){t.addEventListener('click',function(){S.dir=S.k===i?1-S.dir:i&&i!==3?1:0;S.k=i;touch()})});
 S.touched=1;run();resized(function(){map()});
 var mh=$('map-h');Z.row(mh,Z.share(mh.textContent,function(){var o=read(),P=reach(o,RE.us.tax),top=R.filter(function(r){return (r.c.rk||9999)<=100}),ok=top.filter(function(r){return r.st===2});if(!P)return T('先填收入和现金。','Enter your income and cash first.');
  return {file:'zx-where-can-i-buy',title:T('年收入 '+usd(o.inc)+'，能在美国哪里买房','Where '+usd(o.inc)+' a year buys a home in the US'),sub:T('现金 '+usd(o.cash)+'，30 年房贷利率 '+o.rate+'%，每月开销不超过税前收入的 '+Math.round(o.f*100)+'%。每个圆点是一个城市，按当地典型房价算。','With '+usd(o.cash)+' in cash, a '+o.rate+'% 30-year mortgage and housing costs within '+Math.round(o.f*100)+'% of pre-tax income. Each dot is a metro, judged on its typical home.'),
   num:[usd(r2(P,1000)),T(ok.length+' 个城市',ok.length+' metros'),'#7cd6f0',T('大约能买的房价，以及前 100 大城市里买得起几个','price you can afford, and how many of the 100 largest metros fit')],legend:[[T('买得起','Affordable'),'#7cd6f0'],[T('差一点','Close'),'#f2b56b'],[T('买不起','Out of reach'),'#565a94']],
   plot:function(w,wide){var G=draw(w,Math.round(w*.63),null),g=G.html,L=ok.slice().sort(function(a,b){return b.c.hv-a.c.hv}).slice(0,wide?10:8),n=2,cw=(w-24)/n,y=G.h+34;if(!L.length)return {h:G.h,html:g};
    g+=ZShare.text(0,y,T('买得起的大城市里，房价最高的','The dearest big metros within reach'),14,700,'#f0f1ff');L.forEach(function(r,i){var x=(i%n)*(cw+24),yy=y+28+Math.floor(i/n)*25;g+=ZShare.text(x,yy,nm(r.c),13,600,'#b3b6da')+ZShare.text(x+cw,yy,usd(r2(r.c.hv,1000)),13,700,'#f0f1ff','end')});return {h:y+14+Math.ceil(L.length/n)*25,html:g}}}}))}

/* ================= rent or buy ================= */
function race(o,years){var L=o.price*(1-o.down/100),pm=pay(L,o.rate),bal=L,b=0,r=o.price*(o.down+A.close)/100,mg=Math.pow(1+o.g/100,1/12),mi=Math.pow(1+o.inv/100,1/12),v=o.price,out=[];
 for(var m=1;m<=years*12;m++){var k=Math.pow(1+o.gr/100,Math.floor((m-1)/12)),own=pm+v*(o.tax+o.ins+o.up)/1200+o.hoa*k+(bal>.8001*o.price?bal*A.pmi/1200:0),d=own-o.rent*k;b*=mi;r*=mi;if(d>0)r+=d;else b-=d;bal=Math.max(0,bal*(1+o.rate/1200)-pm);v*=mg;if(m%12===0)out.push([v*(1-A.sell/100)-bal+b,r])}return out}
function turn(p){for(var i=0;i<p.length;i++)if(p[i][0]>=p[i][1])return i+1;return null}
function even(o,y){var lo=0,hi=o.price/20;for(var i=0;i<36;i++){var m=(lo+hi)/2,e=race(Object.assign({},o,{rent:m}),y)[y-1];if(e[0]>=e[1])hi=m;else lo=m}return hi}
function rent(){var F=['price','rent','down','rate','g','gr','inv','tax','ins','up','hoa'],city=null,kind='s',q=picker('city',function(c){load(c);history.replaceState(null,'','?city='+c.s);run()});
 function load(c){city=c;q.value=nm(c)+(Z.zh?'':', '+st(c));fill();if(c.tax)$('tax').value=c.tax;$('g-h').textContent=c.g0==null?'':T('当地 2000 年以来平均 '+c.g0+'%','local average since 2000: '+c.g0+'%')}
 /* like against like: a house with house rents, a condo with apartment rents; all homes together only when neither is known */
 function fill(){var c=city||RE.us,h=c.hs&&c.rs,k=c.hc&&c.rc;if(kind==='s'&&!h&&k)kind='c';if(kind==='c'&&!k)kind='s';Q('#kind button').forEach(function(b){b.classList.toggle('on',b.dataset.v===kind);b.disabled=!(b.dataset.v==='s'?h:k)});var a=kind==='c'?[c.hc,c.rc]:h?[c.hs,c.rs]:[c.hv,c.r];$('price').value=a[0]||'';$('rent').value=a[1]||''}
 function run(){var o={};F.forEach(function(k){o[k]=num(k)});var y=+$('stay').value,who=city?nm(city):T('全美平均','the US average');$('stay-v').textContent=y+T(' 年',y>1?' years':' year');
  if(!o.price||!o.rent){$('kpi').innerHTML='';$('c-race').innerHTML='';$('parts').innerHTML='';$('race-n').textContent='';$('verdict').innerHTML=T('这个城市没有 Zillow 租金数据。填上同样房子的月租就能算。','Zillow has no rent for this city. Enter the rent for a similar home to see the result.');return}
  var P=race(o,30),t=turn(P),e=P[y-1],df=e[0]-e[1],L=o.price*(1-o.down/100),pm=pay(L,o.rate),it=L*o.rate/1200,X=[[T('还本金','Principal'),pm-it,'#7cd6f0'],[T('贷款利息','Interest'),it,'#a684e6'],[T('房产税','Property tax'),o.price*o.tax/1200,'#f2b56b'],[T('保险','Insurance'),o.price*o.ins/1200,'#f08cc0'],[T('维修','Upkeep'),o.price*o.up/1200,'#6f74b8']];
  if(L>.8001*o.price)X.push([T('贷款保险','Mortgage insurance'),L*A.pmi/1200,'#d3d5f0']);if(o.hoa)X.push([T('物业费','HOA'),o.hoa,'#2ecf90']);
  var own=X.reduce(function(a,x){return a+x[1]},0),be=even(o,y);
  kpi([[T('买房开始划算','Buying pulls ahead'),t?T('第 '+t+' 年','Year '+t):T('30 年内都不划算','Not within 30 years'),who==='the US average'||!city?T('全美典型的房价和月租','typical US price and rent'):esc(city.t)],
   [T('住 '+y+' 年，'+(df>=0?'买':'租')+'多剩','After '+y+(y>1?' years, ':' year, ')+(df>=0?'buying':'renting')+' is ahead by'),usd(r2(Math.abs(df),100)),T('已扣卖房费用、还清贷款','after selling costs and the loan')],
   [T('买，每月开销','Monthly cost to own'),usd(own),T('是月租的 '+(own/o.rent).toFixed(1)+' 倍',(own/o.rent).toFixed(1)+'× the rent')],
   [T('住 '+y+' 年的打平月租','Break-even rent, '+y+(y>1?' years':' year')),usd(be),T('月租低于它就租','rent if you pay less than this')]]);
  $('verdict').innerHTML=t&&t<=y?T('打算住 '+y+' 年，<b>买更划算</b>。住不满 '+t+' 年就不如租。','If you stay '+y+' years, <b>buying wins</b>. Leave before year '+t+' and renting would have been better.')
   :T('打算住 '+y+' 年，<b>租更划算</b>。'+(t?'至少住满 '+t+' 年，买才追得上。':'按这些假设，30 年内买都追不上。'),'If you stay '+y+(y>1?' years':' year')+', <b>renting wins</b>. '+(t?'Buying catches up in year '+t+'.':'On these assumptions buying does not catch up within 30 years.'));
  var y0=new Date().getUTCFullYear(),ser=function(i){return [[Date.UTC(y0,0,1),i?o.price*(o.down+A.close)/100:o.price*(1-A.sell/100)-L]].concat(P.map(function(p,j){return [Date.UTC(y0+j+1,0,1),p[i]]}))};
  $('race-n').textContent=T('每一年如果把房子卖掉、还清贷款，两种选择手里各剩多少钱。','What each choice leaves you with if the home were sold and the loan repaid that year.');
  LC($('c-race'),[{n:T('买','Buy'),p:ser(0),c:'#7cd6f0'},{n:T('租，差额拿去投资','Rent and invest the difference'),p:ser(1),c:'#a684e6'}],{ml:58,fmt:usd,yfmt:function(v){return Math.abs(v)>=1e6?'$'+(v/1e6).toFixed(1)+'M':(v<0?'-$':'$')+Math.round(Math.abs(v)/1e3)+'k'}});
  var mx=Math.max(own,o.rent);$('parts').innerHTML='<div class="rt-pb"><span>'+T('买','Own')+'</span><i>'+X.map(function(x){return '<u style="width:'+(x[1]/mx*100).toFixed(2)+'%;background:'+x[2]+'"></u>'}).join('')+'</i><b>'+usd(own)+'</b></div><div class="rt-pb"><span>'+T('租','Rent')+'</span><i><u style="width:'+(o.rent/mx*100).toFixed(2)+'%;background:#d3d5f0"></u></i><b>'+usd(o.rent)+'</b></div><div class="rt-lg">'+X.map(function(x){return '<span><i style="background:'+x[2]+'"></i>'+x[0]+' '+usd(x[1])+'</span>'}).join('')+'</div>';
  var kd=kind==='c'?T('公寓','condo'):T('独立屋','house');
  window.RT={title:function(){return T(who+'：买房还是租房',who.charAt(0).toUpperCase()+who.slice(1)+': rent or buy?')},sub:function(){return T('房价 '+usd(o.price)+'，月租 '+usd(o.rent)+'（'+kd+'），首付 '+o.down+'%，利率 '+o.rate+'%。房价每年涨 '+o.g+'%，投资年化 '+o.inv+'%。曲线是每年把房子卖掉后各剩多少钱。','A '+usd(o.price)+' '+kd+' against '+usd(o.rent)+' rent, '+o.down+'% down at '+o.rate+'%. Prices rise '+o.g+'% a year, savings earn '+o.inv+'%. Lines show what is left if the home were sold that year.')},
   num:function(){return t?[T('第 '+t+' 年','Year '+t),'','#7cd6f0',T('起，买房比租房划算','when buying pulls ahead of renting')]:[T('租更划算','Renting wins'),'','#a684e6',T('30 年内买房都追不上','buying does not catch up within 30 years')]}}}
 $('rt-rent').addEventListener('input',function(e){if(e.target.id!=='city-q')run()});
 $('kind').addEventListener('click',function(e){var b=e.target.closest('button');if(!b||b.disabled)return;kind=b.dataset.v;fill();run()});
 var tb=$('tbl');sortable(tb);tb.addEventListener('click',function(e){var a=e.target.closest('a[data-c]');if(!a||e.ctrlKey||e.metaKey)return;e.preventDefault();load(BY[a.dataset.c]);history.replaceState(null,'','?city='+a.dataset.c);run();$('rt-rent').scrollIntoView()});
 var c=BY[new URLSearchParams(location.search).get('city')];if(c)load(c);else {q.value=T('全美平均','US average');fill()}run();resized(run)}

/* ================= side by side ================= */
function compare(){var on=[],H={},OW={};
 var q=picker('add',function(c,i){i.value='';if(on.indexOf(c)<0){if(on.length>3)on.pop();on.push(c)}go()});
 function quarter(k){return Date.UTC(Math.floor(k/4),(k%4)*3+2,1)}
 function ser(c,rent,from){var h=H[c.s];if(!h)return [];var a=rent?h[2]:h[0],v=rent?h[3]:h[1],k=rent?1:100;return a==null?[]:v.map(function(x,i){return [quarter(a+i),x*k]}).filter(function(p){return !from||p[0]>=from})}
 function extra(c){if(c.x)return c;var P=c.hv;c.x=1;c.own=c.tax?pay(P*.8,RE.rate)+P*(c.tax+A.ins)/1200:null;c.need=c.own?c.own*12/(A.front/100):null;c.pr=c.hs&&c.rs?c.hs/c.rs/12:null;c.pi=c.inc?P/c.inc:null;return c}
 function hot(v){return v>=70?T('强卖方市场',"strong seller's"):v>=55?T('卖方市场',"seller's"):v>44?T('均衡','balanced'):v>=28?T('买方市场',"buyer's"):T('强买方市场',"strong buyer's")}
 var one=function(v){return v.toFixed(1)},pct=function(v){return v.toFixed(1)+'%'};
 var ROW=[[T('房价','Prices')],[T('典型房价','Typical home'),'hv',usd],[T('近一年','Past year'),'y1',pc,1],[T('近五年','Past five years'),'y5',pc,1],[T('2000 年以来每年平均','Average a year since 2000'),'g0',pc,1],[T('比 2022 年以来最高点','Against its high since 2022'),'pk',pc,1],[T('未来一年预测','One-year forecast'),'fc',pc,1],
  [T('租金','Rents')],[T('典型月租，全部出租房','Typical rent, all homes'),'r',usd],[T('独立屋月租','House rent'),'rs',usd],[T('独立屋房价是几年租金','House price in years of rent'),'pr',one],
  [T('市场','Market')],[T('冷热指数','Heat index'),'ht',function(v){return v+' <small>'+hot(v)+'</small>'}],[T('在售天数','Days on market'),'dom',function(v){return v+T(' 天','')}],[T('在售房源比一年前','Homes for sale, 1 yr'),'acty',pc,1],[T('降过价的房源','Listings with a price cut'),'cut',pct],[T('成交价 ÷ 挂牌价','Sale price ÷ list price'),'stl',pct],
  [T('门槛','Getting in')],[T('家庭收入中位数','Median household income'),'inc',usd],[T('房价是几年收入','Price to income, in years'),'pi',one],[T('房产税（每年占房价）','Property tax, of value a year'),'tax',function(v){return v.toFixed(2)+'%'}],[T('首付两成，每月开销','Monthly cost, 20% down'),'own',usd],[T('需要年收入','Income needed'),'need',usd]];
 function go(){history.replaceState(null,'','?c='+on.map(function(c){return c.s}).join(','));on.forEach(extra);
  $('chips').innerHTML=on.map(function(c,i){return '<span style="--c:'+COL[i]+'"><i></i>'+esc(nm(c))+'<button type="button" data-i="'+i+'" aria-label="'+T('去掉 ','Remove ')+esc(nm(c))+'"'+(on.length<2?' hidden':'')+'>×</button></span>'}).join('');$('add').hidden=on.length>3;
  charts();var h='<div class="rt-row hd"><span></span>'+on.map(function(c,i){return '<a href="'+page(c)+'" style="--c:'+COL[i]+'">'+esc(nm(c))+'</a>'}).join('')+'</div>';
  ROW.forEach(function(r){if(!r[1]){h+='<h3>'+r[0]+'</h3>';return}var V=on.map(function(c){return c[r[1]]}),m=Math.max.apply(0,V.map(function(v){return Math.abs(v||0)}))||1;
   h+='<div class="rt-row"><span>'+r[0]+'</span>'+V.map(function(v,i){return '<div><b'+(r[3]&&v?' class="'+(v>0?'up':'dn')+'"':'')+'>'+(v==null?'—':r[2](v))+'</b><i><u style="width:'+(Math.abs(v||0)/m*100).toFixed(1)+'%;background:'+COL[i]+'"></u></i></div>'}).join('')+'</div>'});
  $('cmp').style.setProperty('--n',on.length);$('cmp').innerHTML=h;var W=on.map(nm).join(T('、',', '));window.RT={title:function(id,s){return W+T('：',': ')+(id==='c-hv'&&OW.mode==='i'?T('房价涨幅','home value growth'):s.charAt(0).toLowerCase()+s.slice(1))},sub:function(id){return id==='c-rt'?T('Zillow 典型月租，按季度。','Zillow typical monthly rent, by quarter.'):OW.mode==='i'?T('从同一个起点看典型房价涨了多少。','Growth in the typical home value from the same starting point.'):T('Zillow 典型房价，按季度。','Zillow typical home value, by quarter.')},num:function(){return null}}}
 /* the table as a picture: a dozen lines that matter most */
 var lh=$('lines');Z.row(lh,Z.share(lh.textContent,function(){var K=['hv','y1','y5','fc','rs','pr','ht','dom','inc','tax','own','need'],L=ROW.filter(function(r){return K.indexOf(r[1])>=0});return {file:'zx-compare-cities',title:on.map(nm).join(T('、',', ')),sub:T('房价、租金和买房门槛对比。每月开销按首付两成、利率 '+RE.rate.toFixed(2)+'% 算。','Prices, rents and what it takes to buy. Monthly cost assumes 20% down at '+RE.rate.toFixed(2)+'%.'),
  plot:function(w,wide){var lab=wide?w*.3:0,cw=(w-lab)/on.length,g='',y=0,z=on.length>3&&!wide?12.5:wide?16:15;on.forEach(function(c,i){g+=ZShare.rect(lab+i*cw,0,cw-14,3,COL[i])+ZShare.text(lab+i*cw,24,nm(c),wide?16:on.length>3?12.5:14,900,'#f0f1ff')});y=40;
   L.forEach(function(r){g+=ZShare.rect(0,y,w,1,'#23264f');var ty=wide?y+24:y+38;g+=ZShare.text(0,wide?ty:y+18,r[0],wide?14:12,400,'#b3b6da');on.forEach(function(c,i){var v=c[r[1]],t=v==null?'—':String(r[2](v)).replace(/<[^>]+>/g,'');if(r[1]==='ht'&&v!=null)t=String(v)+(on.length<4||wide?' '+hot(v):'');g+=ZShare.text(lab+i*cw,ty,t,r[1]==='ht'?z-2:z,700,r[3]&&v?((v>0)===Z.zh?'#ff5f6e':'#2ecf90'):'#f0f1ff')});y+=wide?36:50});return {h:y,html:g}}}}));
 function lg(a,b,o){LC(a,b,o)}
 function charts(){var y=+OW.range,from=y?Date.UTC(new Date().getUTCFullYear()-y,new Date().getUTCMonth(),1):0,ix=OW.mode==='i';
  if(!Object.keys(H).length)return;
  var S=on.map(function(c,i){return {c:COL[i],n:nm(c),p:ser(c,0,from)}});
  if(ix){var t0=Math.max.apply(0,S.map(function(s){return s.p.length?s.p[0][0]:0}));S.forEach(function(s){s.p=s.p.filter(function(p){return p[0]>=t0});var b=s.p.length&&s.p[0][1];s.p=s.p.map(function(p){return [p[0],(p[1]/b-1)*100]})})}
  lg($('c-hv'),S,ix?{zero:1,fmt:pc,yfmt:function(v){return v+'%'}}:{ml:54,fmt:usd,yfmt:function(v){return v>=1e6?'$'+(v/1e6).toFixed(1)+'M':'$'+Math.round(v/1e3)+'k'}});
  lg($('c-rt'),on.map(function(c,i){return {c:COL[i],n:nm(c),p:ser(c,1)}}),{ml:54,fmt:usd})}
 $('chips').addEventListener('click',function(e){var b=e.target.closest('button');if(b&&on.length>1){on.splice(+b.dataset.i,1);go()}});
 Q('.rt-sets button').forEach(function(b){b.addEventListener('click',function(){on=b.dataset.c.split(',').map(function(s){return BY[s]}).filter(Boolean);go()})});
 on=(new URLSearchParams(location.search).get('c')||'').split(',').map(function(s){return BY[s]}).filter(Boolean).slice(0,4);
 if(on.length===1){var add=['los-angeles-ca','seattle-wa','houston-tx'].map(function(s){return BY[s]}).filter(function(c){return c&&c!==on[0]});on=on.concat(add.slice(0,2))}
 if(!on.length)on=['los-angeles-ca','seattle-wa','houston-tx'].map(function(s){return BY[s]}).filter(Boolean);
 segs('c-hv',function(s){OW=s;charts()});go();
 fetch('/data/re-hist.json?v='+RE.v).then(function(r){return r.json()}).then(function(d){H=d;charts()})}

function resized(f){var w=innerWidth,t;addEventListener('resize',function(){if(innerWidth===w)return;w=innerWidth;clearTimeout(t);t=setTimeout(f,150)})}
function go(){if(!window.RE||!RE.page)return;A=RE.A;more();fetch('/data/re-cities.json?v='+RE.v).then(function(r){return r.json()}).then(function(d){CT=d.r.map(function(r){var o={};d.k.forEach(function(k,i){o[k]=r[i]});BY[o.s]=o;return o});({afford:afford,rent:rent,compare:compare})[RE.page]()})}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
