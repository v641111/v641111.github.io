/* DeFi pages: pools straight from DeFiLlama, in the visitor's browser. */
(function(){
var T=Z.T,$=Z.$,app=$('df-app'),lists=document.querySelectorAll('[data-k]');if(!app&&!lists.length)return;
var ALL=[],V=[],page=0,N=40,sort='apy',dir=-1,cmp=[],F={chain:'',project:'',tvl:1e7,type:'',q:'',st:false,ok:false},one=app&&(app.dataset.chain||app.dataset.protocol),
 ACT=/uniswap-v[34]|pancakeswap-amm|raydium|trader-joe|orca|maverick|ambient|concentrated|slipstream|velodrome|camelot-v3|quickswap-v3|baseswap-v3|swapbased-v3|kim-v4|woofi|izumi|thruster-v3|-v3$/,
 PAS=['aave-v3','compound-v3','spark','morpho','convex-finance','yearn-finance','moonwell','benqi-lending'];
function E(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function usd(n){return Z.zh?(n>=1e12?(n/1e12).toFixed(2)+' 万亿':n>=1e8?Z.fmt(n/1e8,n>=1e10?0:1)+' 亿':Z.fmt(n/1e4,0)+' 万'):n>=1e12?'$'+(n/1e12).toFixed(2)+'T':n>=1e9?'$'+(n/1e9).toFixed(1)+'B':n>=1e6?'$'+(n/1e6).toFixed(1)+'M':'$'+Z.fmt(n/1e3,0)+'K'}
function pc(v){return v==null?'–':(v>=1000?Z.fmt(v,0):v.toFixed(2))+'%'}
function active(p){return PAS.indexOf(p.project)<0&&ACT.test(p.project)}
function score(p){return (p.tvlUsd>1e6)+(p.tvlUsd>1e7)+(p.tvlUsd>1e8)+(p.apyBase>0)+!!p.stablecoin+(p.il7d==null||Math.abs(p.il7d)<.5)}
function dots(s){for(var o='<span class="st" title="'+s+'/6">',i=0;i<6;i++)o+='<i'+(i<s?' class="on"':'')+'></i>';return o+'</span>'}
function bar(p){var b=p.apy?Math.max(0,Math.min(100,(p.apyBase||0)/p.apy*100)):0;return '<span class="ab"><i style="width:'+b+'%"></i><u style="width:'+((p.apyReward||0)>0?100-b:0)+'%"></u></span>'}
function med(a){a=a.slice().sort(function(x,y){return x-y});return a.length?a[a.length>>1]:null}
fetch('https://yields.llama.fi/pools').then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(d){
 ALL=d.data.filter(function(p){return p.apy>0&&p.tvlUsd>0});ALL.forEach(function(p){p.score=score(p)});
 [].forEach.call(lists,function(a){var k=a.dataset.k.split(':'),v=ALL.filter(function(p){return p[k[0]]===k[1]}),s=a.querySelector('span');if(!v.length)return;
  s.innerHTML=usd(v.reduce(function(t,p){return t+p.tvlUsd},0))+(Z.zh?'美元':'')+'<em>'+v.length+T(' 个池',' pools')+'</em>'});
 if(app)start()}).catch(function(){if(app)$('ld').textContent=T('没有取到 DeFiLlama 的数据，请稍后刷新','DeFiLlama did not answer. Please refresh in a moment')});
if(!app)return;
function start(){$('ld').textContent='';F.chain=app.dataset.chain||'';F.project=app.dataset.protocol||'';
 [['df-chain','chain'],['df-proto','project']].forEach(function(x){var s=$(x[0]),c={};ALL.forEach(function(p){c[p[x[1]]]=(c[p[x[1]]]||0)+p.tvlUsd});
  Object.keys(c).sort(function(a,b){return c[b]-c[a]}).forEach(function(k){s.add(new Option(k,k))});s.value=F[x[1]]});
 if(one){var n=ALL.filter(function(p){return (!F.chain||p.chain===F.chain)&&(!F.project||p.project===F.project)&&p.tvlUsd>=1e7}).length;if(n<8){F.tvl=n<3?0:1e6;$('df-tvl').value=F.tvl}}go()}
function go(){var q=F.q.toLowerCase();V=ALL.filter(function(p){return (!F.chain||p.chain===F.chain)&&(!F.project||p.project===F.project)&&p.tvlUsd>=F.tvl&&(!F.type||(F.type==='active')===active(p))&&(!F.st||p.stablecoin)&&(!F.ok||p.score>=4)&&(!q||(p.symbol+' '+p.project+' '+p.chain).toLowerCase().indexOf(q)>=0)});
 page=0;var t=V.reduce(function(a,p){return a+p.tvlUsd},0),b=$('kp').querySelectorAll('b');$('fg').textContent=V.length?(Z.zh?'$':'')+usd(t):'–';
 b[0].textContent=Z.fmt(V.length,0);b[1].textContent=V.length?pc(V.reduce(function(a,p){return a+p.apy*p.tvlUsd},0)/t):'–';b[2].textContent=pc(med(V.map(function(p){return p.apy})));b[3].textContent=V.length?pc(V.reduce(function(a,p){return Math.max(a,p.apy)},0)):'–';table();draw()}
/* ---------- table ---------- */
function table(){V.sort(function(a,b){var x=a[sort],y=b[sort];return dir*(typeof x==='string'?x.localeCompare(y):x-y)});var n=Math.max(1,Math.ceil(V.length/N));
 $('tb').innerHTML=V.length?V.slice(page*N,page*N+N).map(function(p){return '<tr data-p="'+E(p.pool)+'"><td><b>'+E(p.symbol)+'</b><small>'+E(p.project)+T('，','. ')+(active(p)?T('主动管理','Active'):T('被动','Passive'))+(p.stablecoin?T('，稳定币',', stablecoin'):'')+(Math.abs(p.il7d)>2?T('，无常损失高',', high impermanent loss'):'')+'</small></td><td>'+E(p.chain)+'</td><td><span class="y">'+pc(p.apy)+'</span>'+bar(p)+'</td><td>'+usd(p.tvlUsd)+'</td><td>'+dots(p.score)+'</td><td><input type="checkbox" aria-label="'+T('加入对比','Compare')+'"'+(cmp.indexOf(p.pool)>=0?' checked':'')+'></td></tr>'}).join(''):'<tr><td colspan="6" class="em">'+T('没有符合条件的资金池，放宽一下筛选试试。','No pool matches. Try loosening the filters.')+'</td></tr>';
 $('pg').innerHTML='<button data-d="-1"'+(page?'':' disabled')+'>'+T('上一页','Previous')+'</button><span class="n">'+(page+1)+' / '+n+'</span><button data-d="1"'+(page<n-1?'':' disabled')+'>'+T('下一页','Next')+'</button>';
 [].forEach.call(document.querySelectorAll('th[data-sort]'),function(h){h.classList.toggle('on',h.dataset.sort===sort);h.textContent=h.textContent.replace(/ [↑↓]$/,'')+(h.dataset.sort===sort?(dir<0?' ↓':' ↑'):'')})}
function get(id){return ALL.filter(function(p){return p.pool===id})[0]}
$('tb').onclick=function(e){var r=e.target.closest('tr[data-p]');if(!r)return;var id=r.dataset.p;if(e.target.type==='checkbox'){var i=cmp.indexOf(id);if(i>=0)cmp.splice(i,1);else if(cmp.length<4)cmp.push(id);else e.target.checked=false;return tray()}open(get(id))};
$('pg').onclick=function(e){if(e.target.dataset.d){page+=+e.target.dataset.d;table();document.querySelector('.tw').scrollIntoView({behavior:'smooth'})}};
document.querySelector('thead').onclick=function(e){var k=e.target.dataset.sort;if(!k)return;dir=sort===k?-dir:k==='symbol'||k==='chain'?1:-1;sort=k;page=0;table()};
[['df-chain','chain'],['df-proto','project'],['df-ptype','type'],['df-tvl','tvl']].forEach(function(x){$(x[0]).onchange=function(){F[x[1]]=x[1]==='tvl'?+this.value:this.value;go()}});
$('df-search').oninput=function(){F.q=this.value.trim();go()};$('df-stable').onchange=function(){F.st=this.checked;go()};$('df-reliable').onchange=function(){F.ok=this.checked;go()};
/* ---------- drawing ---------- */
var cv=$('sc'),g=cv.getContext('2d'),pt=[],hot=null;
function scale(w,h,L,R,B,A){ var mx=V.reduce(function(a,p){return Math.max(a,p.tvlUsd)},0)*1.5,mn=Math.max(1e4,V.reduce(function(a,p){return Math.min(a,p.tvlUsd)},1e15)*.8),ys=V.map(function(p){return p.apy}).sort(function(a,b){return a-b}),y0=Math.max(.05,ys[Math.floor(ys.length*.02)]*.7),y1=Math.max(y0*20,Math.min(1000,ys[ys.length-1]*1.5));
 return {mx:mx,mn:mn,y0:y0,y1:y1,X:function(v){return L+Math.log(v/mn)/Math.log(mx/mn)*(w-L-R)},Y:function(v){return h-B-Math.log(Math.max(y0,Math.min(y1,v))/y0)/Math.log(y1/y0)*(h-B-A)}}}
function cash(v){return Z.zh?({1e4:'1 万',1e5:'10 万',1e6:'100 万',1e7:'1000 万',1e8:'1 亿',1e9:'10 亿',1e10:'100 亿'})[v]:usd(v).replace('.0','')}
function draw(){var w=cv.clientWidth,h=cv.clientHeight,k=Math.min(2,devicePixelRatio||1),sm=w<700,L=sm?46:Math.max(56,w*.044+34),R=sm?14:Math.max(18,w*.044),B=30;cv.width=w*k;cv.height=h*k;g.setTransform(k,0,0,k,0,0);g.clearRect(0,0,w,h);pt=[];if(!V.length)return;
 var q=scale(w,h,L,R,B,14),mx=q.mx,mn=q.mn,y0=q.y0,y1=q.y1,X=q.X,Y=q.Y;
 g.font='12px Archivo,sans-serif';g.lineWidth=1;
 [.1,1,10,100,1000].forEach(function(v){if(v<y0||v>y1)return;g.strokeStyle='rgba(179,182,218,.12)';g.beginPath();g.moveTo(0,Y(v));g.lineTo(w,Y(v));g.stroke();g.fillStyle='#8487b3';g.textAlign='left';g.fillText(v+'%',sm?10:w*.044>18?Math.min(72,w*.044):18,Y(v)-5)});
 [1e4,1e5,1e6,1e7,1e8,1e9,1e10].forEach(function(v){if(v<mn||v>mx)return;g.fillStyle='#8487b3';g.textAlign='center';g.fillText(cash(v),X(v),h-8)});
 V.slice().sort(function(a,b){return b.tvlUsd-a.tvlUsd}).slice(0,2500).forEach(function(p){var r=Math.max(2.5,Math.min(sm?20:34,Math.pow(p.tvlUsd/mx*1.5,.45)*(sm?20:34)));pt.push({p:p,x:X(p.tvlUsd),y:Y(p.apy),r:r})});
 pt.forEach(function(o){g.beginPath();g.arc(o.x,o.y,o.r,0,7);g.fillStyle=o.p.stablecoin?'rgba(124,214,240,.5)':'rgba(166,132,230,.48)';g.fill();if(o===hot||hot&&o.p===hot.p){g.strokeStyle='#fff';g.lineWidth=2;g.stroke()}});
 var used=[];g.textAlign='center';pt.slice(0,sm?6:26).forEach(function(o){var t=o.p.symbol.slice(0,14),tw=g.measureText(t).width/2+5,by=o.y-o.r-6,bx=Math.max(tw+L-20,Math.min(w-R-tw,o.x));if(used.some(function(u){return Math.abs(u[0]-bx)<u[2]+tw&&Math.abs(u[1]-by)<15}))return;used.push([bx,by,tw]);g.fillStyle='#d3d5f0';g.fillText(t,bx,by)})}
if(Z.share){var sb=Z.share(T('DeFi 资金池：规模和收益','DeFi pools: size against yield'),function(){if(!V.length)return T('现在没有符合筛选条件的资金池。','No pool matches the filters right now.');
 return {file:'zx-defi-pools',title:T('DeFi 资金池：规模和收益','DeFi pools: size against yield'),num:[Z.fmt(V.length,0),'','#b3b6da',T('个池，合计锁仓 ','pools holding ')+usd(V.reduce(function(a,p){return a+p.tvlUsd},0))+T('美元','')],sub:T('横轴是锁仓规模（美元），纵轴是年化收益。','Across: value locked in dollars. Up: yield a year.'),legend:[[T('稳定币池','Stablecoins'),'#7cd6f0'],[T('其他资金池','Other pools'),'#a684e6']],
  plot:function(w,wide){var h=wide?450:420,q=scale(w,h,wide?48:40,10,26,18),o='',S=ZShare.text,m=wide?30:18,U=[];
   [.1,1,10,100,1000].forEach(function(v){if(v<q.y0||v>q.y1)return;o+=ZShare.rect(0,q.Y(v),w,1,'#20234a')+S(0,q.Y(v)-5,v+'%',11.5,400,'#8f92bd')});
   [1e4,1e5,1e6,1e7,1e8,1e9,1e10].forEach(function(v){if(v>=q.mn&&v<=q.mx&&(wide||q.X(v)<w-24))o+=S(q.X(v),h-4,cash(v),11.5,400,'#8f92bd','middle')});
   var a=V.slice().sort(function(a,b){return b.tvlUsd-a.tvlUsd}).slice(0,1500).map(function(p){return {p:p,x:q.X(p.tvlUsd),y:q.Y(p.apy),r:Math.max(2,Math.min(m,Math.pow(p.tvlUsd/q.mx*1.5,.45)*m))}});
   a.forEach(function(d){o+='<circle cx="'+d.x.toFixed(1)+'" cy="'+d.y.toFixed(1)+'" r="'+d.r.toFixed(1)+'" style="stroke:none;fill-opacity:.5;fill:'+(d.p.stablecoin?'#7cd6f0':'#a684e6')+'"/>'});
   a.slice(0,wide?24:9).forEach(function(d){var t=d.p.symbol.slice(0,14),tw=t.length*3.9+4,y=d.y-d.r-5,x=Math.max(tw+30,Math.min(w-tw,d.x));if(U.some(function(u){return Math.abs(u[0]-x)<u[2]+tw&&Math.abs(u[1]-y)<14}))return;U.push([x,y,tw]);o+=S(x,y,t,11.5,600,'#f0f1ff','middle')});return {h:h,html:o}}}});
 document.querySelector('#df-app+.lgd').appendChild(sb)}
function near(e){var r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,b=null,bd=16;pt.forEach(function(o){var d=Math.hypot(o.x-x,o.y-y)-o.r*.6;if(d<bd){bd=d;b=o}});return b}
cv.onpointermove=function(e){var o=near(e);if((o&&o.p)!==(hot&&hot.p)){hot=o;draw()}Z.tip(e,o&&'<b>'+E(o.p.symbol)+'</b> '+E(o.p.project)+T('，',', ')+E(o.p.chain)+'<br>APY '+pc(o.p.apy)+T('，锁仓 ',', TVL ')+usd(o.p.tvlUsd)+(Z.zh?'美元':''))};
cv.onpointerleave=function(){if(hot){hot=null;draw()}Z.tip()};cv.onclick=function(e){var o=near(e);if(o){Z.tip();open(o.p)}};
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;draw()}});if(document.fonts)document.fonts.ready.then(function(){if(V.length)draw()});
/* ---------- one pool, and up to four side by side ---------- */
var dg=$('dg'),X='<button class="x">'+T('关闭','Close')+'</button>';
dg.onclick=function(e){if(e.target===dg||e.target.className==='x')dg.close()};
function open(p){function c(a,b){return '<div><small>'+a+'</small><b>'+b+'</b></div>'}
 dg.innerHTML=X+'<h2>'+E(p.symbol)+'</h2><p>'+E(p.project)+T('，',', ')+E(p.chain)+'</p><div class="g">'+c('APY',pc(p.apy))+c(T('基础收益','Base yield'),pc(p.apyBase||0))+c(T('代币奖励','Token rewards'),pc(p.apyReward||0))+c(T('锁仓（美元）','TVL'),usd(p.tvlUsd))+(p.volumeUsd1d?c(T('日交易量（美元）','Daily volume'),usd(p.volumeUsd1d)):'')+(p.il7d!=null?c(T('7 日无常损失','7-day IL'),pc(p.il7d)):'')+c(T('评分','Score'),p.score+' / 6')+'</div><h3>'+T('近 90 天年化','APY, last 90 days')+'</h3><div id="hs"></div>';dg.showModal();
 fetch('https://yields.llama.fi/chart/'+encodeURIComponent(p.pool)).then(function(r){return r.json()}).then(function(d){var a=d.data.slice(-90).filter(function(x){return x.apy!=null}),b=$('hs');if(!b||a.length<2)return;var w=b.clientWidth,h=190,m=a.reduce(function(t,x){return Math.max(t,x.apy)},.01)*1.1;
  function x(i){return i/(a.length-1)*w}function y(v){return h-22-v/m*(h-44)}var l=a.map(function(o,i){return x(i).toFixed(1)+','+y(o.apy).toFixed(1)}).join(' ');
  b.innerHTML='<svg viewBox="0 0 '+w+' '+h+'"><polygon points="0,'+y(0)+' '+l+' '+w+','+y(0)+'" fill="rgba(166,132,230,.25)"/><polyline points="'+l+'" fill="none" stroke="#a684e6" stroke-width="2"/><text x="0" y="14">'+pc(m/1.1)+'</text><text x="0" y="'+(h-4)+'">'+a[0].timestamp.slice(0,10)+'</text><text x="'+w+'" y="'+(h-4)+'" text-anchor="end">'+a[a.length-1].timestamp.slice(0,10)+'</text></svg>'}).catch(function(){})}
function tray(){var c=$('cmp');c.classList.toggle('on',cmp.length>0);c.innerHTML='<span>'+T('已选 '+cmp.length+' 个，最多 4 个',cmp.length+' of 4 picked')+'</span><button>'+T('对比','Compare')+'</button><button>'+T('清除','Clear')+'</button>';var b=c.querySelectorAll('button');b[1].onclick=function(){cmp=[];tray();table()};
 b[0].onclick=function(){var v=cmp.map(get),m=Math.max.apply(0,v.map(function(p){return p.apy}));dg.innerHTML=X+'<h2>'+T('对比','Compare')+'</h2><div class="cp" style="--n:'+v.length+'">'+v.map(function(p){return '<div class="'+(p.apy===m?'t':'')+'"><h3>'+E(p.symbol)+'</h3>'+E(p.project)+'<br>'+E(p.chain)+'<b>'+pc(p.apy)+'</b>'+T('锁仓 ','TVL ')+usd(p.tvlUsd)+'<br>'+dots(p.score)+'</div>'}).join('')+'</div>';dg.showModal()}}
})();
/* ---------- all of DeFi since 2020, and pictures of the page ---------- */
(function(){var T=Z.T,$=Z.$,el=$('tlv');if(!el)return;function day(t){return new Date(t*1000).toLocaleDateString(Z.zh?'zh-CN':'en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})}
function big(v){return Z.zh?Z.fmt(v/1e8,0)+' 亿':'$'+Z.fmt(v/1e9,0)+'B'}
fetch('https://api.llama.fi/v2/historicalChainTvl').then(function(r){return r.json()}).then(function(a){a=a.filter(function(r){return r.date>=1577836800});a=a.filter(function(r,i){return (a.length-1-i)%4===0});var n=a.length-1,mx=Math.max.apply(0,a.map(function(r){return r.tvl})),pk=a.filter(function(r){return r.tvl===mx})[0];if(n<50)return;
 function draw(w,h){var R=w>700?74:56,X=function(i){return i/n*(w-R)},Y=function(v){return 10+(1-v/mx/1.05)*(h-36)},o='',st=5e10;for(var v=st;v<mx;v+=st)if(Math.abs(Y(v)-Y(a[n].tvl))>15)o+='<line x1="0" x2="'+(w-R)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#20234a"/><text x="'+(w-R+8)+'" y="'+(Y(v)+4)+'">'+big(v)+'</text>';
  for(var i=1;i<=n;i++){var y=new Date(a[i].date*1000).getUTCFullYear();if(y!==new Date(a[i-1].date*1000).getUTCFullYear()&&X(i)>14)o+='<text x="'+X(i)+'" y="'+(h-4)+'" text-anchor="middle">'+y+'</text>'}
  var d=a.map(function(r,i){return X(i).toFixed(1)+' '+Y(r.tvl).toFixed(1)}).join('L');return {x:X,y:Y,w:w-R,html:o+'<path d="M'+d+'L'+X(n)+' '+(h-26)+'L0 '+(h-26)+'Z" fill="#7cd6f0" opacity=".2"/><path d="M'+d+'" fill="none" stroke="#7cd6f0" stroke-width="2.2" stroke-linejoin="round"/><circle cx="'+X(n)+'" cy="'+Y(a[n].tvl)+'" r="4" fill="#7cd6f0"/><text x="'+(w-R+8)+'" y="'+(Y(a[n].tvl)+4)+'" style="fill:#fff;font-weight:700">'+big(a[n].tvl)+'</text>'}}
 function live(){var w=el.clientWidth,h=el.clientHeight,p=draw(w,h);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html+'<g></g>';el.onpointermove=function(e){var i=Math.max(0,Math.min(n,Math.round((e.clientX-el.getBoundingClientRect().left)/p.w*n)));el.lastChild.innerHTML='<line x1="'+p.x(i)+'" x2="'+p.x(i)+'" y1="0" y2="'+(h-26)+'" stroke="#8487b3"/><circle cx="'+p.x(i)+'" cy="'+p.y(a[i].tvl)+'" r="4.5" fill="#fff"/>';Z.tip(e,day(a[i].date)+'<br><b>'+big(a[i].tvl)+(Z.zh?'美元':'')+'</b>')};el.onpointerleave=function(){el.lastChild.innerHTML='';Z.tip()}}
 live();var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;live()}});
 $('tls').textContent=T('现在 '+big(a[n].tvl)+'美元，比 '+day(pk.date)+'的最高点 '+big(mx)+'美元低 '+(100-a[n].tvl/mx*100).toFixed(0)+'%。全部链和协议合计，不含流动性质押和重复计算的部分。',big(a[n].tvl)+' now, '+(100-a[n].tvl/mx*100).toFixed(0)+'% below the peak of '+big(mx)+' on '+day(pk.date)+'. All chains and protocols, leaving out liquid staking and double counting.');
 Z.row($('tlh'),Z.share($('tlh').textContent,function(){return {file:'zx-defi-tvl',title:$('tlh').textContent,num:[big(a[n].tvl)+(Z.zh?'美元':''),'','#b3b6da',day(a[n].date)],plot:function(w,wide){var h=wide?380:290;return {h:h,html:draw(w,h).html,cls:'sp'}}}}))
}).catch(function(){el.closest('section').hidden=true})})();
