"""Page scripts: FIRE and cost of living."""

FIRE = r"""
(function(){var Z=ZT.Z,$=ZT.$,num=ZT.num,M=ZT.money,S=ZT.short,P=ZT.pct,D=window.TD;
function idx(ym){var p=ym.split('-');return (+p[0])*12+(+p[1])-1}
function series(k){var a=D.r[k];return {s:idx(a[0]),v:a[1]}}
var sp=series('spx'),bd=series('bond'),cp=series('cpi'),s0=Math.max(sp.s,bd.s,cp.s),s1=Math.min(sp.s+sp.v.length,bd.s+bd.v.length,cp.s+cp.v.length)-1;
function mixed(st){var o=[];for(var i=s0;i<=s1;i++){var r=st*sp.v[i-sp.s]/100+(1-st)*bd.v[i-bd.s]/100;o.push((1+r)/(1+cp.v[i-cp.s]/100)-1)}return o}
function lab(i){return Z?Math.floor(i/12)+'年'+(i%12+1)+'月':['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][i%12]+' '+Math.floor(i/12)}
/* 12-month blocks drawn at random from real history, same seed every time so the numbers do not jump */
function paths(mr,years,N){var R=ZT.rng(20261206),out=[];for(var p=0;p<N;p++){var a=[];for(var y=0;y<years;y++){var s=Math.floor(R()*(mr.length-12)),g=1;for(var k=0;k<12;k++)g*=1+mr[s+k];a.push(g)}out.push(a)}return out}
function retire(P0,spend,years,PS){var ok=0,bals=[];for(var y=0;y<=years;y++)bals.push([]);
 PS.forEach(function(a){var b=P0,dead=false;bals[0].push(b);for(var y=0;y<years;y++){b-=spend;if(b<=0){b=0;dead=true}else b*=a[y];bals[y+1].push(b)}if(!dead)ok++});
 return {rate:ok/PS.length,bals:bals}}
function q(a,p){var s=a.slice().sort(function(x,y){return x-y});return s[Math.min(s.length-1,Math.floor(p*s.length))]}
function accum(a0,inc,exp,ig,r,target,cap){var A=a0,t=0,path=[A];while(A<target&&t<cap){A=A*(1+r)+(inc*Math.pow(1+ig,t)-exp);t++;path.push(A)}return {t:A>=target?t:-1,path:path}}
function render(){var age=Math.round(num('age')),a0=num('a'),inc=num('inc'),exp=num('exp'),ig=num('ig')/100,rexp=num('rexp')||exp,wr=num('wr')/100,r=num('r')/100,st=Math.min(100,Math.max(0,num('st')))/100,end=Math.round(num('end'));
 if(wr<=0){return}end=Math.max(end,age+1);var target=rexp/wr,cap=Math.max(1,100-age),AC=accum(a0,inc,exp,ig,r,target,cap),v=$('verdict');v.className='verdict';
 var sr=inc>0?(inc-exp)/inc:0,coast=age<65?target/Math.pow(1+r,65-age):target,mr=mixed(st),N=1000;
 if(AC.t<0){v.className='verdict warn';v.innerHTML=Z?'按现在的收支和 '+P(r*100,1)+' 的实际收益，到 100 岁也攒不到 FIRE 目标 <b>'+M(target)+'</b>。'+(inc<=exp?'你目前的支出不低于收入，先要让每年有结余。':'提高储蓄率，或降低退休后的开支试试。'):
  'At this saving rate and a '+P(r*100,1)+' real return you would not reach the FIRE number of <b>'+M(target)+'</b> by 100.'+(inc<=exp?' Spending is at or above income, so nothing is being saved yet.':' Try saving more or planning to spend less.')}
 var fa=AC.t<0?null:age+AC.t,L=fa===null?0:Math.max(1,end-fa),PS=fa===null?[]:paths(mr,L,N),RT=fa===null?null:retire(AC.path[AC.t],rexp,L,PS);
 if(fa!==null){v.innerHTML=Z?(AC.t===0?'你的资产已经达到 FIRE 目标 <b>'+M(target)+'</b>。':'按每年结余 '+M(inc-exp)+'、扣通胀后年化 '+P(r*100,1)+'，你将在 <b>'+fa+' 岁</b>（'+AC.t+' 年后）攒够 <b>'+M(target)+'</b>，也就是退休后每年花费 '+M(rexp)+' 的 '+(1/wr).toFixed(1)+' 倍。')+
  '用 '+s0Lab+' 至 '+s1Lab+' 美股和美债的真实月度收益重抽样 '+N+' 次，股票占 '+P(st*100,0)+' 的组合每年取 '+M(rexp)+'、一直到 '+end+' 岁，有 <b>'+P(RT.rate*100,0)+'</b> 的情形钱没有花光。'
  :(AC.t===0?'You already have the FIRE number of <b>'+M(target)+'</b>. ':'Saving '+M(inc-exp)+' a year at a '+P(r*100,1)+' real return, you reach <b>'+M(target)+'</b> at <b>'+fa+'</b> ('+AC.t+' years from now), '+(1/wr).toFixed(1)+' times the '+M(rexp)+' you plan to spend a year. ')+
  'Resampling real monthly US stock and bond returns from '+s0Lab+' to '+s1Lab+' '+N+' times, a '+P(st*100,0)+' stock mix paying out '+M(rexp)+' a year until age '+end+' lasted in <b>'+P(RT.rate*100,0)+'</b> of cases.'}
 $('kpi').innerHTML=[[Z?'FIRE 目标':'FIRE number',S(target),Z?'年开支 ÷ 提取率':'spending ÷ withdrawal rate','g'],[Z?'达成年龄':'Age at FIRE',fa===null?'—':fa+(Z?' 岁':''),fa===null?'':(Z?AC.t+' 年后':'in '+AC.t+' yrs'),''],
  [Z?'储蓄率':'Savings rate',P(sr*100,0),Z?'每年结余 '+S(inc-exp):S(inc-exp)+' a year',''],[Z?'历史成功率':'Success rate',RT?P(RT.rate*100,0):'—',RT?(Z?'到 '+end+' 岁没花光':'money lasts to '+end):'',''],
  [Z?'Coast FIRE':'Coast FIRE',S(coast),Z?'现在有这么多，不再存钱 65 岁也能达标':'enough now to stop saving and still get there by 65',''],[Z?'当前进度':'Progress',P(Math.min(a0/target,9.99)*100,0),S(a0)+' / '+S(target),''],
  [Z?'每月需结余':'Saved a month',S((inc-exp)/12),Z?'按当前收支':'at current figures',''],[Z?'退休期':'Retirement',L?L+(Z?' 年':' yrs'):'—',fa===null?'':fa+' – '+end,'']]
  .map(function(x){return '<div><small>'+x[0]+'</small><b class="'+x[3]+'">'+x[1]+'</b><em>'+x[2]+'</em></div>'}).join('');
 /* chart: deterministic saving years, then the resampled band */
 var n=(fa===null?AC.path.length:AC.t+L+1),med=[],lo=[],hi=[];
 for(var i=0;i<n;i++){if(i<=AC.t||fa===null){var x=AC.path[i];med.push(x);lo.push(x);hi.push(x)}else{var b=RT.bals[i-AC.t];med.push(q(b,.5));lo.push(q(b,.25));hi.push(q(b,.75))}}
 ZT.line($('ch'),{n:n,xfmt:function(i){return (age+i)+(Z?'岁':'')},yfmt:function(x){return S(x)},band:{lo:lo,hi:hi},series:[{ys:med,cls:'s1'}],refs:[{y:target,t:(Z?'目标 ':'Target ')+S(target)}],
  ymax:Math.max(target*2.5,Math.max.apply(null,med)*1.15),
  tip:function(i){var ret=fa!==null&&i>AC.t;return (age+i)+(Z?' 岁':' years old')+(ret?(Z?' · 退休第 '+(i-AC.t)+' 年':' · retired year '+(i-AC.t)):'')+'<br><i class="c1"></i>'+(ret?(Z?'中位 ':'Median '):(Z?'资产 ':'Assets '))+'<b>'+M(med[i])+'</b>'+(ret?'<br><i class="cbd"></i>'+(Z?'25%–75% ':'25th–75th ')+'<b>'+S(lo[i])+' – '+S(hi[i])+'</b>':'')}});
 /* withdrawal-rate table */
 var rows=[3,3.5,4,4.5,5].map(function(w){var T=rexp/(w/100),ac=accum(a0,inc,exp,ig,r,T,cap),f=ac.t<0?null:age+ac.t,l=f===null?0:Math.max(1,end-f),rt=f===null?null:retire(ac.path[ac.t],rexp,l,paths(mr,l,N));
  return '<tr'+(Math.abs(w-wr*100)<1e-6?' class="me"':'')+'><td>'+w.toFixed(1)+'%</td><td>'+M(T)+'</td><td>'+(f===null?'—':f+(Z?' 岁':''))+'</td><td>'+(rt?P(rt.rate*100,0):'—')+'</td></tr>'});
 $('wrt').innerHTML='<table><thead><tr><th>'+(Z?'提取率':'Withdrawal')+'</th><th>'+(Z?'FIRE 目标':'FIRE number')+'</th><th>'+(Z?'达成年龄':'Age at FIRE')+'</th><th>'+(Z?'历史成功率':'Success rate')+'</th></tr></thead><tbody>'+rows.join('')+'</tbody></table>';
 /* savings-rate table, from today's assets, no raises */
 var srs=[10,20,30,40,50,60,70],mine=Math.round(sr*10)*10;
 $('srt').innerHTML='<table><thead><tr><th>'+(Z?'储蓄率':'Savings rate')+'</th><th>'+(Z?'年开支':'Spending')+'</th><th>'+(Z?'FIRE 目标':'FIRE number')+'</th><th>'+(Z?'还要工作':'Years to go')+'</th></tr></thead><tbody>'+
  srs.map(function(s){var e=inc*(1-s/100),T=e/wr,ac=accum(a0,inc,e,0,r,T,cap);return '<tr'+(s===mine?' class="me"':'')+'><td>'+s+'%</td><td>'+M(e)+'</td><td>'+M(T)+'</td><td>'+(ac.t<0?'100+':ac.t+(Z?' 年':' yrs'))+'</td></tr>'}).join('')+'</tbody></table>';
}
var s0Lab=lab(s0),s1Lab=lab(s1);
document.querySelectorAll('.hist-span').forEach(function(e){e.textContent=s0Lab+' – '+s1Lab});
ZT.state(render);
})();
"""

COL = r"""
(function(){var Z=ZT.Z,$=ZT.$,num=ZT.num,P=ZT.pct,C=window.TD.c;
var by={};C.forEach(function(c){by[c.iso]=c});
var sorted=C.slice().sort(function(a,b){return (Z?a.zh.localeCompare(b.zh,'zh'):a.en.localeCompare(b.en))});
['ca','cb'].forEach(function(id){$(id).innerHTML=sorted.map(function(c){return '<option value="'+c.iso+'">'+(Z?c.zh:c.en)+'（'+c.cur+'）</option>'}).join('').replace(/（/g,Z?'（':' (').replace(/）/g,Z?'）':')')});
['ca','cb'].forEach(function(id){$(id).value=$(id).dataset.d});
function nm(c){return Z?c.zh:c.en}
function mon(c,v){return c.sym+ZT.grp(Math.round(v))}
$('swap').addEventListener('click',function(){var a=$('ca').value;$('ca').value=$('cb').value;$('cb').value=a;$('ca').dispatchEvent(new Event('change',{bubbles:true}))});
function render(){var A=by[$('ca').value],B=by[$('cb').value],amt=num('amt');if(!A||!B)return;
 $('amt_c').textContent=A.sym.trim();
 var need=amt/A.ppp*B.ppp,fx=amt/A.fx*B.fx,ratio=B.level/A.level,more=(ratio-1)*100;
 $('verdict').innerHTML=Z?'在'+nm(A)+'每月花 <b>'+mon(A,amt)+'</b> 的生活水平，到'+nm(B)+'大约要花 <b>'+mon(B,need)+'</b>。按汇率，'+mon(A,amt)+' 能换到 '+mon(B,fx)+'，所以同样一篮子日常消费，'+nm(B)+'的价格是'+nm(A)+'的 <b>'+ratio.toFixed(2)+' 倍</b>'+(Math.abs(more)>=1?'（'+(more>0?'贵 ':'便宜 ')+Math.abs(more).toFixed(0)+'%）':'')+'。'
  :'Living in '+nm(B)+' the way <b>'+mon(A,amt)+'</b> a month buys in '+nm(A)+' costs about <b>'+mon(B,need)+'</b>. At the exchange rate '+mon(A,amt)+' converts to '+mon(B,fx)+', so everyday prices in '+nm(B)+' are <b>'+ratio.toFixed(2)+'×</b> those in '+nm(A)+(Math.abs(more)>=1?' ('+Math.abs(more).toFixed(0)+'% '+(more>0?'higher':'lower')+')':'')+'.';
 $('kpi').innerHTML=[[Z?'同等生活在'+nm(B):'Same life in '+nm(B),mon(B,need),Z?'按购买力平价':'at purchasing-power parity','g'],[Z?'按汇率换算':'At the exchange rate',mon(B,fx),'1 '+B.cur+' = '+(A.fx/B.fx).toFixed(A.fx/B.fx<.1?4:2)+' '+A.cur,''],
  [Z?'物价比':'Price ratio',ratio.toFixed(2)+'×',nm(B)+' / '+nm(A),''],[Z?'换算成'+A.cur:'In '+A.cur,mon(A,need/B.fx*A.fx),Z?'同等生活按汇率折回':'that life, converted back',''],
  [nm(A)+(Z?' 物价水平':' price level'),A.level.toFixed(0),Z?'美国 = 100':'US = 100',''],[nm(B)+(Z?' 物价水平':' price level'),B.level.toFixed(0),Z?'美国 = 100':'US = 100',''],
  [nm(A)+(Z?' 人均 GDP':' GDP per head'),A.gdp?'$'+ZT.grp(A.gdp):'—',Z?'购买力平价，国际元':'PPP, international $',''],[nm(B)+(Z?' 人均 GDP':' GDP per head'),B.gdp?'$'+ZT.grp(B.gdp):'—',Z?'购买力平价，国际元':'PPP, international $','']]
  .map(function(x){return '<div><small>'+x[0]+'</small><b class="'+x[3]+'">'+x[1]+'</b><em>'+x[2]+'</em></div>'}).join('');
 var Q=window.TD.quick.map(function(i){return by[i]}).filter(function(c){return c&&c!==A});
 $('quick').innerHTML='<table><thead><tr><th>'+(Z?'地方':'Where')+'</th><th>'+(Z?'同等生活要花':'Same life costs')+'</th><th>'+(Z?'折合 ':'In ')+A.cur+'</th><th>'+(Z?'物价比':'Price ratio')+'</th></tr></thead><tbody>'+
  Q.map(function(c){var nd=amt/A.ppp*c.ppp;return '<tr'+(c===B?' class="me"':'')+'><td>'+nm(c)+'</td><td>'+mon(c,nd)+'</td><td>'+mon(A,nd/c.fx*A.fx)+'</td><td class="'+(c.level>A.level?'up':'dn')+'">'+(c.level/A.level).toFixed(2)+'×</td></tr>'}).join('')+'</tbody></table>';
 var L=C.slice().sort(function(a,b){return b.level-a.level}),mx=L[0].level;
 $('list').innerHTML=L.map(function(c){return '<div class="cbar'+(c===A?' a':c===B?' b':c.iso==='USA'?' us':'')+'" data-iso="'+c.iso+'" title="'+(Z?'点击设为对比地':'Click to compare')+'"><span>'+nm(c)+'</span><div class="bar" style="width:'+(c.level/mx*100).toFixed(1)+'%"></div><b>'+c.level.toFixed(0)+'</b></div>'}).join('');
}
$('list').addEventListener('click',function(e){var d=e.target.closest('.cbar');if(!d)return;$('cb').value=d.dataset.iso;$('cb').dispatchEvent(new Event('change',{bubbles:true}));window.scrollTo({top:0,behavior:'smooth'})});
ZT.state(render);
})();
"""
