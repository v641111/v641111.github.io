"""Page scripts: compound interest and portfolio backtest."""

COMPOUND = r"""
(function(){var Z=ZT.Z,$=ZT.$,num=ZT.num,M=ZT.money,S=ZT.short,P=ZT.pct;
function rm(r,f){return Math.pow(1+r/f,f/12)-1}
function sim(p,m,g,r,f,n,inf){var b=p,inv=p,rows=[],mr=rm(r,f),mi=Math.pow(1+inf,1/12)-1,c=m,defl=1;
 rows.push({y:0,bal:p,inv:p,add:0,gain:0,real:p});
 for(var y=1;y<=n;y++){var start=b,add=0;for(var k=0;k<12;k++){b=b*(1+mr)+c;add+=c;defl*=1+mi}inv+=add;
  rows.push({y:y,bal:b,inv:inv,add:add,gain:b-start-add,real:b/defl});c*=1+g}return rows}
function fv(p,m,g,r,f,n){var R=sim(p,m,g,r,f,n,0);return R[R.length-1].bal}
function solve(lo,hi,fn,T){for(var i=0;i<80;i++){var mid=(lo+hi)/2;if(fn(mid)<T)lo=mid;else hi=mid}return (lo+hi)/2}
var showSeg=ZT.seg('mode_s');
function render(){showSeg();var mode=$('mode').value,p=num('p'),m=num('m'),g=num('g')/100,r=num('r')/100,f=+$('f').value,n=Math.round(num('n')),inf=num('inf')/100,T=num('t');
 n=Math.max(1,Math.min(n,80));
 document.querySelectorAll('.only-t').forEach(function(e){e.style.display=mode==='fv'?'none':''});
 ['n','m','r'].forEach(function(k){$(k).disabled=(mode==='years'&&k==='n')||(mode==='pmt'&&k==='m')||(mode==='rate'&&k==='r')});
 var v=$('verdict'),note='';v.className='verdict';
 if(mode==='years'){var R=sim(p,m,g,r,f,100,0),hit=-1;for(var i=0;i<R.length;i++)if(R[i].bal>=T){hit=i;break}
  if(hit<0){v.className='verdict warn';v.innerHTML=Z?'按这个收益率和投入，100 年内到不了 <b>'+M(T)+'</b>。提高每月投入或收益率试试。':'At this rate and saving, <b>'+M(T)+'</b> is out of reach within 100 years. Try saving more or a higher return.';clear();return}
  n=Math.max(1,hit);$('n').value=n}
 if(mode==='pmt'){if(fv(p,0,g,r,f,n)>=T){m=0}else{m=solve(0,T,function(x){return fv(p,x,g,r,f,n)},T)}$('m').value=Math.ceil(m)}
 if(mode==='rate'){if(fv(p,m,g,-.5,f,n)>=T)r=-.5;else if(fv(p,m,g,1,f,n)<T){v.className='verdict warn';v.innerHTML=Z?'就算年化 100%，'+n+' 年也到不了目标。':'Even 100% a year would not get there in '+n+' years.';clear();return}
  else r=solve(-.5,1,function(x){return fv(p,m,g,x,f,n)},T);$('r').value=(r*100).toFixed(2)}
 var R=sim(p,m,g,r,f,n,inf),L=R[R.length-1],gain=L.bal-L.inv,eff=Math.pow(1+r/f,f)-1,dbl=eff>0?Math.log(2)/Math.log(1+eff):NaN;
 if(Z){v.innerHTML=(mode==='years'?'需要 <b>'+n+' 年</b>。':mode==='pmt'?'每月需要投入 <b>'+M(Math.ceil(m))+'</b>。':mode==='rate'?'需要年化 <b>'+P(r*100,2)+'</b> 的收益率。':'')+
  n+' 年后账户约 <b>'+M(L.bal)+'</b>，其中你自己投入 '+M(L.inv)+'，复利赚到 <b>'+M(gain)+'</b>，占 '+P(L.bal>0?gain/L.bal*100:0,0)+'。'+
  (inf>0?'按每年 '+P(inf*100,1)+' 的通胀折回今天，相当于 '+M(L.real)+' 的购买力。':'')}
 else{v.innerHTML=(mode==='years'?'It takes <b>'+n+' years</b>. ':mode==='pmt'?'You need to put in <b>'+M(Math.ceil(m))+'</b> a month. ':mode==='rate'?'You need <b>'+P(r*100,2)+'</b> a year. ':'')+
  'After '+n+' years the account is about <b>'+M(L.bal)+'</b>: '+M(L.inv)+' of your own money and <b>'+M(gain)+'</b> of growth ('+P(L.bal>0?gain/L.bal*100:0,0)+' of the total).'+
  (inf>0?' At '+P(inf*100,1)+' inflation that buys what '+M(L.real)+' buys today.':'')}
 $('kpi').innerHTML=[[Z?'期末金额':'Final balance',S(L.bal),Z?n+' 年后':'after '+n+' yrs','g'],[Z?'累计投入':'You put in',S(L.inv),Z?'本金 + 追加':'principal + additions',''],
  [Z?'复利收益':'Growth',S(gain),P(L.inv>0?gain/L.inv*100:0,0)+(Z?' 于投入':' on money in'),''],
  [Z?'扣通胀后':'In today\'s money',S(L.real),Z?'今天的购买力':'purchasing power',''],
  [Z?'有效年利率':'Effective rate',P(eff*100,2),f===1?(Z?'年复利':'annual'):f===4?(Z?'季复利':'quarterly'):f===12?(Z?'月复利':'monthly'):(Z?'日复利':'daily'),''],
  [Z?'翻倍所需':'Doubles in',isFinite(dbl)?dbl.toFixed(1)+(Z?' 年':' yrs'):'—',isFinite(dbl)?(Z?'72 法则估 ':'rule of 72: ')+(72/(eff*100)).toFixed(1):'',''],
  [Z?'最后一年收益':'Growth in final year',S(L.gain),Z?'当年复利':'that year alone',''],[Z?'收益超过投入':'Growth passes money in',(function(){for(var i=1;i<R.length;i++)if(R[i].bal-R[i].inv>R[i].inv)return Z?'第 '+i+' 年':'year '+i;return '—'})(),Z?'复利开始唱主角':'compounding takes over','']]
  .map(function(a){return '<div><small>'+a[0]+'</small><b class="'+a[3]+'">'+a[1]+'</b><em>'+a[2]+'</em></div>'}).join('');
 ZT.line($('ch'),{n:R.length,xfmt:function(i){return Z?i+'年':'Y'+i},yfmt:function(x){return S(x)},
  series:[{ys:R.map(function(o){return o.bal}),base:R.map(function(o){return o.inv}),cls:'a2',area:true},{ys:R.map(function(o){return o.inv}),cls:'a1',area:true},
   {ys:R.map(function(o){return o.bal}),cls:'s1'},{ys:R.map(function(o){return o.real}),cls:'s3'}],
  refs:mode==='fv'?[]:[{y:T,t:(Z?'目标 ':'Target ')+S(T)}],
  tip:function(i){var o=R[i];return (Z?'第 '+i+' 年':'Year '+i)+'<br><i class="c1"></i>'+(Z?'余额 ':'Balance ')+'<b>'+M(o.bal)+'</b><br><i class="ca1"></i>'+(Z?'投入 ':'Put in ')+'<b>'+M(o.inv)+'</b><br><i class="ca2"></i>'+(Z?'收益 ':'Growth ')+'<b>'+M(o.bal-o.inv)+'</b><br><i class="c3"></i>'+(Z?'扣通胀 ':'Real ')+'<b>'+M(o.real)+'</b>'}});
 var rs=[-2,-1,0,1,2].map(function(d){return r*100+d}).filter(function(x){return x>-50}),ys=[];
 [.5,1,1.5,2].forEach(function(k){var y=Math.max(1,Math.round(n*k));if(ys.indexOf(y)<0)ys.push(y)});
 $('grid').innerHTML='<table><thead><tr><th>'+(Z?'年化收益 \\ 年限':'Return \\ years')+'</th>'+ys.map(function(y){return '<th>'+y+(Z?' 年':' yrs')+'</th>'}).join('')+'</tr></thead><tbody>'+
  rs.map(function(x){return '<tr'+(Math.abs(x-r*100)<1e-9?' class="me"':'')+'><td>'+P(x,1)+'</td>'+ys.map(function(y){return '<td'+(Math.abs(x-r*100)<1e-9&&y===n?' class="hl"':'')+'>'+S(fv(p,m,g,x/100,f,y))+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table>';
 $('yt').innerHTML='<table><thead><tr><th>'+(Z?'年':'Year')+'</th><th>'+(Z?'当年投入':'Added')+'</th><th>'+(Z?'当年收益':'Growth')+'</th><th>'+(Z?'累计投入':'Total in')+'</th><th>'+(Z?'年末余额':'Balance')+'</th><th>'+(Z?'扣通胀':'Real')+'</th></tr></thead><tbody>'+
  R.slice(1).map(function(o){return '<tr><td>'+o.y+'</td><td>'+M(o.add)+'</td><td>'+M(o.gain)+'</td><td>'+M(o.inv)+'</td><td>'+M(o.bal)+'</td><td class="mut">'+M(o.real)+'</td></tr>'}).join('')+'</tbody></table>';
}
function clear(){$('kpi').innerHTML='';$('ch').innerHTML='';$('grid').innerHTML='';$('yt').innerHTML=''}
ZT.state(render);
})();
"""

PORTFOLIO = r"""
(function(){var Z=ZT.Z,$=ZT.$,num=ZT.num,M=ZT.money,S=ZT.short,P=ZT.pct,D=window.TD,A=D.assets;
function idx(ym){var p=ym.split('-');return (+p[0])*12+(+p[1])-1}
function ym(i){return Math.floor(i/12)+'-'+('0'+(i%12+1)).slice(-2)}
function lab(i){return Z?Math.floor(i/12)+'年'+(i%12+1)+'月':['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][i%12]+' '+Math.floor(i/12)}
function ret(k,i){var a=D.r[k],j=i-idx(a[0]);return j>=0&&j<a[1].length?a[1][j]/100:NaN}
function cpi(i){return ret('cpi',i)}
var PRE=D.presets,pend=new URLSearchParams(location.search).get('start')||'';
$('presets').innerHTML=PRE.map(function(p,i){return '<button type="button" data-i="'+i+'">'+(Z?p.zh:p.en)+'</button>'}).join('');
$('presets').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var p=PRE[+b.dataset.i];
 A.forEach(function(a){$('w_'+a.k).value=p.w[a.k]||0;$('r_'+a.k).value=p.w[a.k]||0});$('start').value='';$('w_spx').dispatchEvent(new Event('input',{bubbles:true}))});
A.forEach(function(a){var r=$('r_'+a.k),w=$('w_'+a.k);r.value=w.value;r.addEventListener('input',function(){w.value=r.value});w.addEventListener('input',function(){r.value=w.value})});
var showRb=ZT.seg('rb_s'),showReal=ZT.seg('real_s');
function render(){showRb();showReal();var W={},tot=0;A.forEach(function(a){var v=Math.max(0,num('w_'+a.k));$('r_'+a.k).value=v;if(v>0){W[a.k]=v;tot+=v}});
 var ws=$('wsum');if(!tot){ws.className='wsum bad';ws.innerHTML=Z?'<b>至少给一个资产分配比例</b>':'<b>Give at least one asset a weight</b>';return}
 ws.className='wsum'+(Math.abs(tot-100)>.01?' bad':'');ws.innerHTML=(Z?'合计 <b>':'Total <b>')+tot.toFixed(0)+'%</b>'+(Math.abs(tot-100)>.01?(Z?'，计算时按比例换算成 100%':'; scaled to 100% when computing'):'');
 var ks=Object.keys(W);ks.forEach(function(k){W[k]/=tot});
 var real=$('real').value==='1',lo=-1e9,hi=1e9,limit='';
 ks.forEach(function(k){var a=D.r[k],s=idx(a[0]),e=s+a[1].length-1;if(s>lo){lo=s;limit=k}hi=Math.min(hi,e)});
 if(real){var c=D.r.cpi;hi=Math.min(hi,idx(c[0])+c[1].length-1)}
 var sel=$('start'),cur=sel.value||pend,opts='';for(var y=Math.floor(lo/12);y<=Math.floor(hi/12)-1;y++)opts+='<option value="'+y+'">'+y+(Z?' 年':'')+'</option>';
 sel.innerHTML='<option value="">'+(Z?'最早（'+lab(lo)+'）':'Earliest ('+lab(lo)+')')+'</option>'+opts;pend='';sel.value=cur;if(sel.value!==cur)sel.value='';
 var s0=sel.value?Math.max(lo,(+sel.value)*12):lo,n=hi-s0+1;if(n<13){$('verdict').innerHTML=Z?'区间太短。':'Window too short.';return}
 var p0=num('p'),m=num('m'),rb=$('rb').value,h={},bal=[],inv=[],idxv=[1],I=1,dd=[],peak=1,flows=[-p0],invested=p0,mon=[];
 ks.forEach(function(k){h[k]=p0*W[k]});
 for(var t=0;t<n;t++){var i=s0+t,inf=real?cpi(i):0,mr=0;
  ks.forEach(function(k){var r=(1+ret(k,i))/(1+inf)-1;h[k]*=1+r;mr+=W[k]*r});
  var b=0;ks.forEach(function(k){b+=h[k]});
  /* index return uses target weights only when rebalanced monthly; otherwise drift: take it from holdings */
  var prev=t?bal[t-1]:p0;var pr=prev>0?(b-prev)/prev:mr;mon.push(pr);I*=1+pr;idxv.push(I);peak=Math.max(peak,I);dd.push(I/peak-1);
  var mm=(i%12===11)&&(rb==='y')||(i%3===2)&&(rb==='q');
  if(m>0){ks.forEach(function(k){h[k]+=m*W[k]});b+=m;invested+=m;flows.push(-m)}else flows.push(0);
  if(mm){ks.forEach(function(k){h[k]=b*W[k]})}
  bal.push(b);inv.push(invested)}
 flows[flows.length-1]+=bal[n-1];
 var yrs=n/12,cagr=Math.pow(I,1/yrs)-1,mean=mon.reduce(function(a,b){return a+b},0)/n,
  vol=Math.sqrt(mon.reduce(function(a,b){return a+(b-mean)*(b-mean)},0)/(n-1))*Math.sqrt(12),mdd=0,mddi=0;
 dd.forEach(function(v,i){if(v<mdd){mdd=v;mddi=i}});
 var irr=(function(){function npv(r){var s=0,d=1;for(var j=0;j<flows.length;j++){s+=flows[j]/d;d*=1+r}return s}
  var a=-.99/12,b=1/12;if(npv(a)*npv(b)>0)return NaN;for(var q=0;q<100;q++){var c=(a+b)/2;if(npv(a)*npv(c)<=0)b=c;else a=c}return Math.pow(1+(a+b)/2,12)-1})();
 var cy={},cyo=[];mon.forEach(function(r,t){var y=Math.floor((s0+t)/12);if(!(y in cy)){cy[y]=1;cyo.push(y)}cy[y]*=1+r});
 var full=cyo.filter(function(y){return y*12>=s0&&y*12+11<=hi}),best=null,worst=null;
 full.forEach(function(y){var v=cy[y]-1;if(best===null||v>cy[best]-1)best=y;if(worst===null||v<cy[worst]-1)worst=y});
 var last=bal[n-1],RL=real?(Z?'（扣通胀）':' (after inflation)'):'';
 $('verdict').innerHTML=Z?'从 <b>'+lab(s0)+'</b> 起'+(p0>0?'投入 '+M(p0):'')+(m>0?'、每月再投 '+M(m):'')+'，到 '+lab(hi)+' 账户是 <b>'+M(last)+'</b>'+RL+'，累计投入 '+M(invested)+'。组合年化 <b>'+P(cagr*100,1)+'</b>，期间最大回撤 <b>'+P(mdd*100,1)+'</b>（'+lab(s0+mddi)+'）'+(worst!==null?'，最差的自然年是 '+worst+' 年 '+P((cy[worst]-1)*100,1,1):'')+'。'
  :'Starting <b>'+lab(s0)+'</b>'+(p0>0?' with '+M(p0):'')+(m>0?(p0>0?' plus ':' with ')+M(m)+' a month':'')+', the account reached <b>'+M(last)+'</b>'+RL+' by '+lab(hi)+' on '+M(invested)+' put in. The mix returned <b>'+P(cagr*100,1)+'</b> a year; the worst fall was <b>'+P(mdd*100,1)+'</b> ('+lab(s0+mddi)+')'+(worst!==null?' and the worst calendar year '+worst+' at '+P((cy[worst]-1)*100,1,1):'')+'.';
 $('kpi').innerHTML=[[Z?'期末资产':'Final balance',S(last),Z?'累计投入 '+S(invested):S(invested)+' put in','g'],[Z?'年化收益':'Annual return',P(cagr*100,1),Z?'时间加权，一次性投入口径':'time-weighted',''],
  [Z?'定投年化':'Your return (IRR)',P(irr*100,1),Z?'按你的现金流算':'on your cash flows',''],[Z?'最大回撤':'Max drawdown',P(mdd*100,1),lab(s0+mddi),''],
  [Z?'年化波动':'Volatility',P(vol*100,1),Z?'月度收益标准差年化':'annualised monthly',''],[Z?'最好年份':'Best year',best!==null?P((cy[best]-1)*100,1,1):'—',best!==null?best+'':'',''],
  [Z?'最差年份':'Worst year',worst!==null?P((cy[worst]-1)*100,1,1):'—',worst!==null?worst+'':'',''],[Z?'回测长度':'Length',yrs.toFixed(1)+(Z?' 年':' yrs'),lab(s0)+' – '+lab(hi),'']]
  .map(function(a){return '<div><small>'+a[0]+'</small><b class="'+a[3]+'">'+a[1]+'</b><em>'+a[2]+'</em></div>'}).join('');
 var lim=$('limit');lim.innerHTML=lo===s0&&ks.length>1?(Z?'起点受 <b>'+A.filter(function(a){return a.k===limit})[0].zh+'</b> 的数据起始月限制（'+lab(lo)+'）。':'The start is set by when <b>'+A.filter(function(a){return a.k===limit})[0].en+'</b> data begins ('+lab(lo)+').'):'';
 ZT.line($('ch'),{n:n,xfmt:function(t){return ''+Math.floor((s0+t)/12)},yfmt:function(x){return S(x)},
  series:[{ys:bal,cls:'s1'},{ys:inv,cls:'s5'}],tip:function(t){return lab(s0+t)+'<br><i class="c1"></i>'+(Z?'资产 ':'Balance ')+'<b>'+M(bal[t])+'</b><br><i class="c5"></i>'+(Z?'投入 ':'Put in ')+'<b>'+M(inv[t])+'</b>'}});
 ZT.line($('dd'),{n:n,h:170,xfmt:function(t){return ''+Math.floor((s0+t)/12)},yfmt:function(x){return P(x*100,0)},series:[{ys:dd,cls:'a3',area:true,nodot:true},{ys:dd,cls:'s4'}],
  tip:function(t){return lab(s0+t)+'<br>'+(Z?'距前高 ':'From peak ')+'<b>'+P(dd[t]*100,1)+'</b>'}});
 var yl=cyo.map(function(y){return (cy[y]-1)*100});
 ZT.bars($('yr'),{n:cyo.length,h:200,ys:yl,xfmt:function(i){return ''+cyo[i]},yfmt:function(x){return P(x,0)},cls:function(i){return yl[i]>=0?'up':'dn'},
  tip:function(i){var y=cyo[i],part=!(y*12>=s0&&y*12+11<=hi);return y+(part?(Z?'（不满一年）':' (part year)'):'')+'<br><b>'+P(yl[i],1,1)+'</b>'}});
 /* each asset over the same window */
 var rows=A.map(function(a){var ok=true,II=1,pk=1,md=0,ms=[];for(var t=0;t<n;t++){var i=s0+t,r=ret(a.k,i);if(!isFinite(r)){ok=false;break}r=(1+r)/(1+(real?cpi(i):0))-1;ms.push(r);II*=1+r;pk=Math.max(pk,II);md=Math.min(md,II/pk-1)}
  if(!ok)return '<tr><td>'+(Z?a.zh:a.en)+'</td><td colspan="4" class="mut">'+(Z?'该区间无完整数据':'no data for this window')+'</td></tr>';
  var mu=ms.reduce(function(x,y){return x+y},0)/n,v=Math.sqrt(ms.reduce(function(x,y){return x+(y-mu)*(y-mu)},0)/(n-1))*Math.sqrt(12);
  return '<tr'+(W[a.k]?' class="me"':'')+'><td>'+(Z?a.zh:a.en)+(W[a.k]?' · '+P(W[a.k]*100,0):'')+'</td><td>'+P((Math.pow(II,1/yrs)-1)*100,1)+'</td><td>'+P(v*100,1)+'</td><td>'+P(md*100,1)+'</td><td>'+II.toFixed(2)+'×</td></tr>'});
 $('assets').innerHTML='<table><thead><tr><th>'+(Z?'资产':'Asset')+'</th><th>'+(Z?'年化收益':'Annual')+'</th><th>'+(Z?'年化波动':'Volatility')+'</th><th>'+(Z?'最大回撤':'Max drawdown')+'</th><th>'+(Z?'1 元变成':'$1 became')+'</th></tr></thead><tbody>'+
  '<tr class="me"><td><b>'+(Z?'你的组合':'Your mix')+'</b></td><td>'+P(cagr*100,1)+'</td><td>'+P(vol*100,1)+'</td><td>'+P(mdd*100,1)+'</td><td>'+I.toFixed(2)+'×</td></tr>'+rows.join('')+'</tbody></table>';
 /* rolling windows of the mix, lump sum */
 var rw=[1,3,5,10,15].filter(function(y){return y*12<=n}).map(function(y){var L=y*12,a=[];for(var s=0;s+L<=n;s++){a.push(Math.pow(idxv[s+L]/idxv[s],1/y)-1)}a.sort(function(x,z){return x-z});
  var pos=a.filter(function(x){return x>0}).length/a.length;return '<tr><td>'+y+(Z?' 年':' yr')+'</td><td>'+a.length+'</td><td>'+P(pos*100,0)+'</td><td class="'+ZT.cls(a[0])+'">'+P(a[0]*100,1,1)+'</td><td>'+P(a[Math.floor(a.length/2)]*100,1,1)+'</td><td class="'+ZT.cls(a[a.length-1])+'">'+P(a[a.length-1]*100,1,1)+'</td></tr>'});
 $('roll').innerHTML='<table><thead><tr><th>'+(Z?'持有':'Hold')+'</th><th>'+(Z?'起点数':'Starts')+'</th><th>'+(Z?'赚钱的比例':'Made money')+'</th><th>'+(Z?'最差年化':'Worst/yr')+'</th><th>'+(Z?'中位年化':'Median/yr')+'</th><th>'+(Z?'最好年化':'Best/yr')+'</th></tr></thead><tbody>'+rw.join('')+'</tbody></table>';
}
ZT.state(render);
})();
"""
