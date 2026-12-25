"""Page scripts: compound interest."""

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
