/* HK IPO fund allocation. All inputs are the visitor's; IPO facts come from this site's own data files. */
(function(){
var T=Z.T,$=Z.$,zh=Z.zh,KEY='zx-ipo-funds',LEV=10,ER=null,AS='',OPEN={},S={cap:1e6,src:'model',risk:'gain',pa:2e5,ppl:3e4,cost:0,reuse:true,g:{}},R=[],GR=[],PX=null,CO=['#9a78e0','#c98a35','#2f9f83','#5f86e6','#d66aa8','#7c9a3a'],CL=['#6a4cc4','#b06f14','#1f8a72','#3f6fd0','#b8478a','#6a7a1e'];
try{var o=JSON.parse(localStorage.getItem(KEY));for(var k in o)if(k in S)S[k]=o[k]}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
function E(s){return String(s).replace(/[&<>"]/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function hk(v){var a=Math.abs(v);return zh?(a>=1e4?Z.fmt(v/1e4,a>=1e6?0:1)+' 万':Z.fmt(v,0)):a>=1e6?Z.fmt(v/1e6,2)+'M':a>=1e4?Z.fmt(v/1e3,0)+'K':Z.fmt(v,0)}
function day(d){return zh?+d.slice(5,7)+' 月 '+ +d.slice(8,10)+' 日':['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+d.slice(5,7)-1]+' '+ +d.slice(8,10)}
/* public tranche with the Chapter 18C clawback, same rule as public_tranche() in gen_sections.py */
function lots(r,rate,ch){var n=r.public_lots,p=r.public_pct;if(ch==='18C'&&rate!=null&&r.offer_shares&&p){var q=Math.max(p,rate>=50?20:rate>=10?10:p);if(q>p)n=Math.floor(r.offer_shares*q/100/r.lot)}return n}
function get(f){return fetch('/data/'+f+'.json',{cache:'no-cache'}).then(function(r){if(!r.ok)throw 0;return r.json()})}
Promise.all([get('hkipo'),get('hkipo_margin'),get('hkipo_prospectus').catch(function(){return {}}),get('hkipo_odds').catch(function(){return {}})]).then(function(a){
 var now=Date.now(),hkt=new Date(now+288e5).toISOString().slice(0,10),op=a[3].open||{};ER=((a[3].model||{}).err||{}).pts;
 R=a[0].upcoming.map(function(r){var m=a[1].rows[r.code]||{},f=a[2][r.code]||{},ts=f.total_shares,d=(r.close_date||'').replace(/\//g,'-'),end=m.close||d+' 12:00',n=lots(r,m.rate,f.chapter),px=r.price_hi*r.lot,o=op[r.code]||{},w=o.fc,
   /* the tranche the odds are worked out on, after the clawback expected at the final cover */
   pl=w&&w.claw?Math.round(r.public_lots*w.claw):n;
  return {c:r.code,n:zh&&r.sc||r.name,d:end.slice(0,10),end:Date.parse(end.replace(' ','T')+':00+08:00'),cl:!!m.phase&&m.phase!=='open'||Date.parse(end.replace(' ','T')+':00+08:00')<=now,li:(r.list_date||'').replace(/\//g,'-'),mc:ts?[ts*(r.price_lo||r.price_hi),ts*r.price_hi]:r.mcap_hkd_hi?[r.mcap_hkd_lo||r.mcap_hkd_hi,r.mcap_hkd_hi]:null,x:m.rate,ch:f.chapter,px:px,lb:pl?Math.floor(pl/2):null,pl:pl,p0:r.public_lots,
   w:w&&w.pts?w:null,z:o.sizes,half:Math.floor(r.public_shares/2/r.lot)}})
  .filter(function(r){return (!r.li||r.li>=hkt)&&r.px>0&&r.lb}).sort(function(p,q){return p.cl-q.cl||p.end-q.end||(q.x||0)-(p.x||0)});
 R.forEach(function(r,i){r.k=CO[i]||'#8f92bd';r.kl=CL[i]||'#66688f';ladder(r)});
 $('asof').textContent=T('孖展倍数更新于 ','Margin multiples as of ')+new Date(Date.parse(a[1].changed_utc.replace('Z',':00Z'))).toLocaleString(zh?'zh-CN':'en-GB',{timeZone:'Asia/Hong_Kong',month:zh?'numeric':'short',day:'numeric',hour:'2-digit',minute:'2-digit'})+T('（香港时间）。',' Hong Kong time. ')+T('截止时间按券商孖展截止计。','Closing times are those of margin applications.');
 AS=new Date(Date.parse(a[1].changed_utc.replace('Z',':00Z'))+288e5).toISOString();table();run()
}).catch(function(){$('rows').innerHTML='<p class="ld">'+T('没有取到新股数据，请稍后刷新。','Could not load the IPO data. Please refresh in a moment.')+'</p>';$('plan').hidden=true});

/* ---------- every permitted application, and what it is expected to get ----------
   The model gives average lots at ten sizes: six across pool A and four across pool B, evenly
   spaced in the log of the size (points() in update_hkipo_odds.py). Sizes between are read off
   the straight line in logs. */
var AT=[[0,.2,.4,.6,.8,1],[0,1/3,2/3,1]],FEE=1.010085;
function ladder(r){var z=(r.z||[]).slice();if(z.length<8){z=[];for(var k=1;k<=r.half;k*=10)for(var i=1;i<10;i++)if(i*k<=r.half)z.push(i*k);z.push(r.half)}
 r.z=z.filter(function(n,i){return n>0&&z.indexOf(n)===i}).sort(function(a,b){return a-b});
 var A=r.z.filter(function(n){return n*r.px<=5e6});r.ja=A[A.length-1]||1;r.yb=r.z.filter(function(n){return n>r.ja})[0]||0;r.top=r.z[r.z.length-1]}
/* pool, position in it from 0 to 1 */
function where(r,n){var b=n>r.ja,lo=b?r.yb:1,hi=b?r.top:r.ja;return [b?1:0,hi>lo?Math.min(1,Math.max(0,Math.log(n/lo)/Math.log(hi/lo))):0]}
function line(v,at,u){var i=0;while(i<at.length-2&&u>at[i+1])i++;var f=(u-at[i])/(at[i+1]-at[i]);return v[i]+(v[i+1]-v[i])*f}
/* average lots for n applied for. By headcount: pool-B lots / applicants is what the first line of
   pool B gets, and pool-A lots / applicants what a size 40% of the way up pool A gets (where the
   average applicant sat in this year's allotments); the other sizes keep the model's proportions. */
function avg(r,n){var w=where(r,n),b=w[0],P=r.w&&r.w.pts,g=P&&(b?P.slice(6):P.slice(0,6)).map(Math.log),v=P?line(g,AT[b],w[1]):Math.log(n)*(b?.6:.4);
 if(S.src==='ppl'||!P)v+=Math.log(r.lb/(b?S.ppl:S.pa))-(P?line(g,AT[b],b?0:.4):b?Math.log(r.yb)*.6:Math.log(r.ja)*.16);
 return Math.min(n,Math.exp(v))}
/* factor that covers four in five forecasts of unseen IPOs, at this size and distance from the close */
function band(r,n){if(!ER||!r.w||S.src==='ppl')return 0;var w=where(r,n),x=r.w.x,i=Math.min(Math.floor(x),2),f=function(d){return line(w[0]?ER[d].slice(6):ER[d].slice(0,6),AT[w[0]],w[1])};return f(i)+(f(i+1)-f(i))*(x-i)}
function pick(r,n){var a=avg(r,n),ex=r.px*r.g/100*a;return {n:n,p:a,amt:n*r.px*FEE,dep:n*r.px*FEE/LEV,ex:ex,net:ex-S.cost}}
function range(r,o){var e=band(r,o.n);return e?(odds(o.p/e)+T(' 至 ',' to ')+odds(Math.min(o.p*e,o.n))).replace(/ lots?( to .*lots?)$/,'$1'):''}
function tier(r,n){return n===r.ja?T('甲尾','Top of pool A'):n===r.yb?T('乙头','First of pool B'):n===1?T('一手','One lot'):n===r.top?T('顶格','Largest allowed'):n<r.ja?T('甲组','Pool A'):T('乙组','Pool B')}
function L(n){return Z.fmt(n,0)+T(' 手',n===1?' lot':' lots')}
/* below one lot each it is a chance, from one lot up a number of lots */
function odds(p){return p<1?Z.fmt(p*100,p<.1?1:0)+'%':Z.fmt(p,p<10?1:0)+T(' 手',p.toFixed(1)==='1.0'?' lot':' lots')}

function table(){
 if(!R.length){$('rows').innerHTML='<p class="ld">'+T('眼下没有正在招股的新股。有新股开始招股后，这里会自动列出。','Nothing is open for subscription right now. New books appear here as they open.')+'</p>';$('plan').hidden=true;return}
 $('rows').innerHTML=R.map(function(r){return '<div class="r'+(r.cl?' end':'')+'" id="r'+r.c+'" style="--c:'+r.k+'"><div class="nm"><b>'+E(r.n)+'</b><small>'+r.c+T('，',', ')+(r.cl?T('孖展已截止','margin closed'):zh?+r.d.slice(5,7)+'/'+ +r.d.slice(8,10)+' 截止':day(r.d)+' close')+(r.ch?T('，',', ')+r.ch:'')+'</small></div>'
  +'<label class="in"><span>'+T('预测涨幅','Your expected gain')+'</span><i><input data-c="'+r.c+'" inputmode="decimal" autocomplete="off" aria-label="'+E(r.n)+T(' 预测涨幅，百分比',' expected gain, percent')+'" value="'+(S.g[r.c]||0)+'"'+(r.cl?' disabled':'')+'>%</i></label>'
  +cell('mc',T('市值','Market cap'),cap(r.mc))+cell('px',T('一手价格','One lot'),Z.fmt(r.px,0))+cell('pl',T('公配手数','Public lots'),r.pl?Z.fmt(r.pl,0):'–',r.pl>r.p0?T('回拨前 '+Z.fmt(r.p0,0),'up from '+Z.fmt(r.p0,0)):'')+cell('mx',T('申购倍数（孖展）','Margin cover'),cover(r.x),r.w&&!r.cl?T('最终约 ','final ~')+cover(+r.w.sub.toPrecision(2)):'',r.x!=null?'<i class="ht" style="--h:'+Math.max(3,Math.min(100,25*Math.log10(Math.max(r.x,1))))+'%"></i>':'')+cell('ap',T('建议申购','Suggested size'),'')+cell('od',T('中签率','Odds'),'')+cell('ex',T('预期收益','Expected profit'),'')+cell('dp',T('占用本金','Own money at 10x'),'')
  +'<button class="mo" type="button" data-o="'+r.c+'" aria-expanded="false">'+T('看各档位','All sizes')+'</button><div class="tz" hidden></div></div>'}).join('')}
/* market value at the offer price, low to high end of the range */
function cap(m){if(!m)return '–';var u=zh?1e8:1e9,f=function(v){return Z.fmt(v/u,v/u<100?1:0)},a=f(m[0]),b=f(m[1]);return (a===b?a:a+'–'+b)+(zh?' 亿':'B')}
function cell(c,l,v,s,x){return '<div class="'+c+'"><span>'+l+'</span><b class="n">'+v+'</b><small>'+(s||'')+'</small>'+(x||'')+'</div>'}
function cover(x){return x==null?'–':Z.fmt(x,x<100?1:0)+T(' 倍','x')}

/* one size per IPO, or none, so that the sum of expected profits is largest within the money.
   Merges the IPOs one at a time and keeps only plans no cheaper plan beats; exact up to .02%.
   Money left idle earns nothing, so spare cash goes into whatever still adds to the sum. */
function best(a,cap){var F=[{u:0,v:0,p:null}];
 a.forEach(function(r){var N=F.slice();F.forEach(function(x){r.opt.forEach(function(o){if(x.u+o.dep<=cap)N.push({u:x.u+o.dep,v:x.v+o.net,p:{r:r,o:o,q:x.p}})})});
  N.sort(function(x,y){return x.u-y.u||y.v-x.v});F=[];var t=-1;N.forEach(function(x){if(x.v>t*1.0002+1e-9){F.push(x);t=x.v}})});
 var y=[];for(var q=F[F.length-1].p;q;q=q.q){q.r.at=q.o;y.push(q.r)}return y.reverse()}
/* The cautious plan. Cold IPOs break their offer price more often, so margin leads and not the
   sum of expected profits. Pool B is only for IPOs whose margin has passed 200 times. When one is
   at 500 times or more and forecast to end at twice the cover of every other one or higher, it
   gets the first line of pool B before anything else; what is left goes to the others from the
   hottest down, and spare cash then raises the sizes in the same order. */
var POOLB=200,LEAD=500;
function heat(r){return r.w?r.w.sub:r.x||0}
function leader(a){var s=a.filter(function(r){return r.g>0}).sort(function(p,q){return heat(q)-heat(p)}),r=s[0];return r&&r.x>=LEAD&&(!s[1]||heat(r)>=2*heat(s[1]))?r:null}
function careful(a,cap){var T1=leader(a),b=a.filter(function(r){r.opt=r.opt.filter(function(o){return o.n<=r.ja||r.x>POOLB});return r.opt.length});
 if(!T1||!T1.opt.some(function(o){return o.n>T1.ja}))return best(b,cap);
 b.sort(function(p,q){return p===T1?-1:q===T1?1:heat(q)-heat(p)});var left=cap;
 function put(r,ok){var had=r.at?r.at.dep:0,o=r.opt.filter(function(o){return ok(o)&&o.dep<=left+had}).sort(function(p,q){return q.net-p.net||p.dep-q.dep})[0];if(o&&(!r.at||o.net>r.at.net)){r.at=o;left-=o.dep-had}}
 b.forEach(function(r){put(r,function(o){return r===T1?o.n===r.yb:o.n<=(r.x>POOLB&&r.yb||r.ja)})});
 if(!T1.at)put(T1,function(o){return o.n>T1.ja});
 b.forEach(function(r){put(r,function(){return true})});
 return b.filter(function(r){return r.at})}
function sizes(r){var z=[1];AT[0].slice(1,5).forEach(function(u){z.push(near(r,Math.pow(r.ja,u)))});z.push(r.ja);if(r.yb){z.push(r.yb);[1/3,2/3].forEach(function(u){z.push(near(r,r.yb*Math.pow(r.top/r.yb,u)))});z.push(r.top)}if(r.at)z.push(r.at.n);
 return z.filter(function(n,i){return z.indexOf(n)===i}).sort(function(p,q){return p-q})}
function near(r,v){return r.z.reduce(function(b,n){return Math.abs(Math.log(n/v))<Math.abs(Math.log(b/v))?n:b})}
function detail(r){var e=$('r'+r.c),b=e.querySelector('.mo'),t=e.querySelector('.tz'),on=!!OPEN[r.c];b.setAttribute('aria-expanded',on);b.textContent=on?T('收起','Close'):T('看各档位','All sizes');t.hidden=!on;if(!on)return;
 t.innerHTML='<table class="n"><thead><tr>'+T(['档位','申购','认购金额','中签率','误差范围','预期收益','占用本金','每万本金收益'],['Size','Lots','Amount','Odds','Range','Expected profit','Own money','Profit per 10K']).map(function(x){return '<th>'+x+'</th>'}).join('')+'</tr></thead><tbody>'
  +sizes(r).map(function(n){var o=pick(r,n);return '<tr'+(r.at&&r.at.n===n?' class="on"':'')+'><th>'+tier(r,n)+'</th><td>'+L(n)+'</td><td>'+hk(n*r.px*FEE)+'</td>'+(o?'<td>'+odds(o.p)+'</td><td>'+range(r,o)+'</td><td>'+(r.g?hk(o.net).replace('-','−'):'–')+'</td>':'<td>–</td><td></td><td>–</td>')+'<td>'+hk(n*r.px*FEE/LEV)+'</td><td>'+(r.g?hk(o.net/o.dep*1e4).replace('-','−'):'–')+'</td></tr>'}).join('')+'</tbody></table>'}
function run(){if(!R.length)return;var any=false,G=[],O=R.filter(function(r){return !r.cl});
 $('pa').parentNode.hidden=$('ph').hidden=$('pw').hidden=S.src==='model'&&O.every(function(r){return r.w});
 R.forEach(function(r){r.g=S.g[r.c]||0;r.yes=false;r.at=null;r.opt=[];if(r.cl)return;if(r.g)any=true;
  if(r.g>0)r.opt=r.z.map(function(n){return pick(r,n)}).filter(function(o){return o&&o.net>0&&o.dep<=S.cap});
  var k=S.reuse?r.d:'all',x=G.filter(function(y){return y.k===k})[0];if(!x)G.push(x={k:k,a:[]});x.a.push(r)});
 /* the common habit for comparison: nothing above the first line of pool B, the rest elsewhere */
 var alt=0,top=0,safe=S.risk==='safe';G.forEach(function(x){var a=x.a.filter(function(r){return r.opt.length});
  a.forEach(function(r){r.all=r.opt;r.opt=r.opt.filter(function(o){return o.n<=(r.yb||r.ja)})});best(a,S.cap).forEach(function(r){alt+=r.at.net});
  a.forEach(function(r){r.opt=r.all;r.at=null});
  if(safe){best(a,S.cap).forEach(function(r){top+=r.at.net});a.forEach(function(r){r.at=null})}});
 G.forEach(function(x){x.y=safe?careful(x.a,S.cap):best(x.a.filter(function(r){return r.opt.length}),S.cap);x.y.forEach(function(r){r.yes=true;r.net=r.at.net;r.dep=r.at.dep});x.u=x.y.reduce(function(t,r){return t+r.dep},0)});
 R.forEach(function(r){var e=$('r'+r.c),q=function(c,v,t){e.querySelector('.'+c+' b').textContent=v;e.querySelector('.'+c+' small').textContent=t||''},o=r.at;
  e.classList.toggle('yes',r.yes);e.classList.toggle('no',!r.yes);
  if(o){q('ap',L(o.n),tier(r,o.n)+T('，',', ')+hk(o.amt));q('od',odds(o.p),range(r,o));q('ex',hk(o.net),S.cost?T('已扣成本','after cost'):'');q('dp',hk(o.dep),T('认购','Apply'))}
  else{var a=avg(r,r.ja),b=r.yb?avg(r,r.yb):null;q('ap','–');q('od',(odds(a)+' / '+(b===null?'–':odds(b))).replace(/ lots?( \/ .*lots?)$/,'$1'),T('甲尾 / 乙头','top of A / first of B'));q('ex','–');
   q('dp','–',r.cl?T('已截止','Closed'):!r.g?T('不认购','Skip'):!r.opt.length?r.g>0&&r.px*FEE/LEV>S.cap?T('资金不够','Not enough money'):T('不划算','Not worth it'):T('让给更优的','Outbid'))}
  detail(r)});
 var Y=R.filter(function(r){return r.yes}),tot=Y.reduce(function(t,r){return t+r.net},0);
 $('sum').textContent=any?hk(tot).replace(' 万',zh?' 万':''):'–';
 $('sumc').textContent=!any?T('填上预测涨幅就开始算','enter an expected gain to start'):T('预期收益合计，港元','total expected profit, HK$')+(S.cost?T('，已扣成本',', after cost'):'');
 var need=O.filter(function(r){return r.g>0}).reduce(function(t,r){return Math.min(t,r.px*FEE/LEV)},Infinity);
 $('say').textContent=!O.length?T('这几只都已截止，等下一批新股开始招股。','These have all closed. Wait for the next IPOs to open.'):!any?T('上面还没有填预测涨幅。填 0 表示这只不认购。','No expected gains yet. Leave a zero to skip an IPO.')
  :!Y.length?(need<Infinity&&need>S.cap?T('资金不够申购一手，最少要 '+hk(need)+'港元本金。','Not enough for one lot: the smallest needs HK$'+hk(need)+' of your own money.'):T('按现在填的数，没有一只的预期收益是正的，建议都不打。','On these numbers no IPO has a positive expected profit.'))
  :T('认购 '+Y.length+' 只：'+Y.map(function(r){return r.n+' '+L(r.at.n)}).join('、')+'。','Apply for '+Y.length+': '+Y.map(function(r){return r.n+' '+L(r.at.n)}).join(', ')+'.')+(Y.some(function(r){return S.src==='model'&&r.w&&r.w.x>=1.5})?T('离截止还早，中签率误差大，截止当天再看一次更准。',' It is early: the odds can still move a lot, so check again on the closing day.'):'');
 if(safe&&any&&Y.length)$('say').textContent+=cautious(G,top-tot);
 if(!safe&&alt>0&&tot>alt*1.01&&Y.some(function(r){return r.yb&&r.at.n>r.yb}))$('say').textContent+=T('如果乙组只打乙头、剩下的钱打其他，预期收益是 '+hk(alt)+'，比现在少 '+hk(tot-alt)+'。',' Stopping at the first line of pool B and putting the rest elsewhere would make '+hk(alt)+', '+hk(tot-alt)+' less.');
 var odd=O.filter(function(r){return r.g>0&&(S.src==='ppl'||!r.w)&&r.yb&&avg(r,r.yb)<avg(r,r.ja)}).map(function(r){return r.n});
 if(odd.length)$('say').textContent+=T('按你填的人数，'+odd.join('、')+'的乙头比甲尾还难中，今年六只新股里只有一只这样，乙组人数可能填高了。',' With your headcounts the first line of pool B does worse than the top of pool A for '+odd.join(', ')+'. That happened in one IPO out of six this year, so the pool-B number may be too high.');
 GR=G;curve(any);
 $('bars').innerHTML=G.filter(function(x){return x.a.some(function(r){return r.g})}).map(function(x){var left=S.cap-x.u;
  return '<div class="bar"><h3>'+(x.k==='all'?T('全部新股共用一笔钱','One pot for every IPO'):day(x.k)+T('截止',' close'))+'</h3><div class="tr">'
   +x.y.map(function(r){return '<i style="width:'+r.dep/S.cap*100+'%;background:'+r.kl+'">'+(r.dep/S.cap>.09?Math.round(r.dep/S.cap*100)+'%':'')+'</i>'}).join('')+'</div><ul>'
   +x.y.map(function(r){return '<li><u style="background:'+r.kl+'"></u><b>'+E(r.n)+'</b><span class="n">'+L(r.at.n)+T('，',', ')+hk(r.dep)+'</span><em class="n">'+T('预期 +','expected +')+hk(r.net)+'</em></li>'}).join('')
   +'<li><u class="lf"></u><b>'+T('没用到','Unused')+'</b><span class="n">'+hk(left)+'</span></li></ul></div>'}).join('')}

/* why the cautious plan looks the way it does */
function cautious(G,less){var s='';G.forEach(function(x){var a=x.a.filter(function(r){return r.g>0}),l=leader(a);if(!a.length)return;
  var second=a.filter(function(r){return r!==l}).sort(function(p,q){return heat(q)-heat(p)})[0],on=l&&l.at&&l.at.n>l.ja;
  if(on)s+=T(l.n+'孖展已过 500 倍，预计最终约 '+cover(+heat(l).toPrecision(2))+(second?'，是第二名的 '+Z.fmt(heat(l)/heat(second),1)+' 倍':'')+'，所以先上乙组'+(second?'，剩下的钱按热度往下分':'')+'。',' '+l.n+' has passed 500x margin and is forecast to end near '+cover(+heat(l).toPrecision(2))+(second?', '+Z.fmt(heat(l)/heat(second),1)+' times the next one':'')+', so it goes into pool B first'+(second?' and the rest follows the heat':'')+'.');
  else if(l)s+=T(l.n+'够热，应该先上乙组，但本金不够，乙头要 '+hk(l.yb*l.px*FEE/LEV)+'。',' '+l.n+' is hot enough for pool B, but its first line needs HK$'+hk(l.yb*l.px*FEE/LEV)+'.');
  var c=a.filter(function(r){return !(r.x>POOLB)}).map(function(r){return r.n});if(c.length)s+=T(c.join('、')+'的孖展没超过 200 倍，只打甲组。',' '+c.join(', ')+': margin has not passed 200x, pool A only.')});
 if(less>=1)s+=T('比优先收益的预期收益少 '+hk(less)+'。',' Expected profit is '+hk(less)+' below the profit-first plan.');return s}

/* ---------- what more money in one IPO brings ----------
   One line per IPO over every permitted size, broken where pool A ends; without any gain entered
   it shows the value of the shares an application gets on average. */
function curve(any){var el=$('cv'),O=R.filter(function(r){return !r.cl&&(any?r.g>0:true)});$('cb').hidden=!O.length;if(!O.length)return;
 $('ct').textContent=any?T('同一只，多打一点能多赚多少','What more money in one IPO brings'):T('多打一点，平均能多中多少','What more money gets you on average');
 $('cs').textContent=any?T('横轴是投入的本金，纵轴是预期收益。圆点是现在建议的档位；线越平，再加钱多赚得越少。','Own money across, expected profit up. Circles mark the suggested sizes; the flatter the line, the less extra money adds.')
  :T('横轴是投入的本金，纵轴是平均能中到的股票金额。填上预测涨幅后，这里会换成预期收益。','Own money across, average value of shares allotted up. Enter an expected gain and this turns into expected profit.');
 var W=el.clientWidth,H=el.clientHeight,l=zh?58:52,rr=W<600?14:120,t=14,b=44;
 var C=O.map(function(r){return {r:r,p:r.z.map(function(n){var o=pick(r,n);return [o.dep,Math.max(0,any?o.net:o.p*r.px),n]}).filter(function(q){return q[0]<=S.cap})}}).filter(function(c){return c.p.length});if(!C.length){$('cb').hidden=true;return}
 var mx=0,my=0;C.forEach(function(c){c.p.forEach(function(q){mx=Math.max(mx,q[0]);my=Math.max(my,q[1])})});my=(my||1)*1.08;
 var X=function(v){return l+v/mx*(W-l-rr)},Y=function(v){return H-b-v/my*(H-t-b)},h='',st=function(m){var u=Math.pow(10,Math.floor(Math.log10(m/4)));return [1,2,2.5,5,10].map(function(k){return k*u}).filter(function(k){return m/k<=5})[0]},v,e;
 for(v=0,e=st(my);v<=my;v+=e)h+='<path class="gr" d="M'+l+' '+Y(v)+'H'+(W-rr)+'"/><text x="'+(l-9)+'" y="'+(Y(v)+4)+'" text-anchor="end">'+hk(v)+'</text>';
 for(v=0,e=st(mx);v<=mx*1.001;v+=e)h+='<text x="'+X(v)+'" y="'+(H-b+20)+'" text-anchor="middle">'+hk(v)+'</text>';
 h+='<text x="'+(W-rr)+'" y="'+(H-4)+'" text-anchor="end">'+T('投入本金，港元','Own money, HK$')+'</text>';
 var g=5e6*FEE/LEV;if(mx>g)h+='<path d="M'+X(g)+' '+t+'V'+(H-b)+'" stroke="#8d88b8" stroke-dasharray="3 4"/><text x="'+(X(g)-7)+'" y="'+(t+10)+'" text-anchor="end">'+T('甲组','Pool A')+'</text><text x="'+(X(g)+7)+'" y="'+(t+10)+'">'+T('乙组','Pool B')+'</text>';
 var ends=[];C.forEach(function(c){var d='',last=null;c.p.forEach(function(q){d+=(last===null||last<=c.r.ja&&q[2]>c.r.ja?'M':'L')+X(q[0]).toFixed(1)+' '+Y(q[1]).toFixed(1);last=q[2]});
  h+='<path d="'+d+'" fill="none" stroke="'+c.r.kl+'" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>';var q=c.p[c.p.length-1];ends.push({r:c.r,x:X(q[0]),y:Y(q[1])+4})});
 if(rr>20){ends.sort(function(p,q){return p.y-q.y});ends.forEach(function(m,i){if(i&&m.y-ends[i-1].y<17)m.y=ends[i-1].y+17});var ov=Math.max(0,ends[ends.length-1].y-(H-b+4));ends.forEach(function(m){h+='<circle cx="'+(W-rr+13)+'" cy="'+(m.y-ov-4)+'" r="4.5" fill="'+m.r.kl+'"/><text class="ol" x="'+(W-rr+23)+'" y="'+(m.y-ov)+'">'+E(m.r.n.length>7?m.r.n.slice(0,6)+'…':m.r.n)+'</text>'})}
 C.forEach(function(c){if(c.r.at)h+='<circle cx="'+X(c.r.at.dep)+'" cy="'+Y(Math.max(0,c.r.at.net))+'" r="7" fill="'+c.r.kl+'" stroke="#fff" stroke-width="2.5"/>'});
 $('cl').hidden=rr>20;$('cl').innerHTML=C.map(function(c){return '<span><i style="background:'+c.r.kl+'"></i>'+E(c.r.n)+'</span>'}).join('');
 el.innerHTML='<svg viewBox="0 0 '+W+' '+H+'">'+h+'<path id="cx" stroke="#4b4d78" stroke-width="1" d=""/></svg>';
 PX=function(ev){var x=ev.clientX-el.getBoundingClientRect().left,m=(x-l)/(W-l-rr)*mx;if(m<0||m>mx*1.03){$('cx').setAttribute('d','');return Z.tip()}
  $('cx').setAttribute('d','M'+x+' '+t+'V'+(H-b));Z.tip(ev,'<b>'+T('本金 ','HK$')+hk(m)+'</b>'+C.map(function(c){var q=c.p.filter(function(k){return k[0]<=m}).pop();return q?'<br>'+E(c.r.n)+' '+L(q[2])+T('，',', ')+(any?T('预期 ','expected '):T('平均中 ','average '))+hk(q[1]):''}).join(''))}}
$('cv').addEventListener('pointermove',function(e){if(PX)PX(e)});$('cv').addEventListener('pointerdown',function(e){if(PX)PX(e)});$('cv').addEventListener('pointerleave',function(){Z.tip();if($('cx'))$('cx').setAttribute('d','')});
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;run()}});

/* ---------- picture to save or share ---------- */
ZShare($('shr'),function(){var Y=R.filter(function(r){return r.yes});
 if(!Y.length)return T('先填预测涨幅，算出分配后就能保存或分享。','Enter an expected gain first. Once there is a plan you can save or share it.');
 var left=R.filter(function(r){return !r.cl&&r.g>0&&!r.yes}).map(function(r){return r.n}),B=GR.filter(function(x){return x.y.length});
 return {file:T('港股打新资金分配','hk-ipo-plan')+'-'+AS.slice(0,10),title:T('港股打新资金分配','HK IPO fund allocation'),
  stamp:T('数据 ','Data as of ')+day(AS)+' '+AS.slice(11,16)+T('（香港时间）',' Hong Kong time'),
  lead:[$('sum').textContent,$('sumc').textContent,T('可用资金 ','Own money HK$')+hk(S.cap)+T('，10 倍孖展',', 10x margin')+(S.risk==='safe'?T('，优先风控',', caution first'):T('，优先收益',', profit first'))],
  bars:B.map(function(x){return [B.length>1?day(x.k)+T('截止',' close'):'',x.y.map(function(r){return [r.dep/S.cap,r.k]})]}),
  cards:Y.map(function(r){var o=r.at;return {name:r.n,sub:r.c+T('，',', ')+day(r.d)+T('截止',' close')+T('，孖展 ',', margin ')+cover(r.x),right:L(o.n),rsub:tier(r,o.n)+T('，认购 ',', HK$')+hk(o.amt),col:r.k,dot:o.p,
   facts:[[T('中签率','Odds'),odds(o.p),range(r,o)],[T('预期收益','Expected profit'),hk(o.net)],[T('预测涨幅','Expected gain'),Z.fmt(r.g,r.g%1?1:0)+'%'],[T('占用本金','Own money'),hk(o.dep)]]}}),
  note:(left.length?T('这次没有分到资金：'+left.join('、')+'。','No money left for '+left.join(', ')+'. '):'')+T('预测涨幅是自己填的，中签率'+(S.src==='model'?'由模型估算。':'按自填的申购人数估算。')+'100 个点代表 100 个申购人，亮的能中签。','Gains are the user\'s own guess; odds are '+(S.src==='model'?'model estimates':'worked out from an assumed headcount')+'. 100 dots are 100 applicants; the lit ones get shares.')}});

/* ---------- inputs ---------- */
function num(s,lo,hi){var v=parseFloat(String(s).replace(/[,，\s%]/g,''));return isFinite(v)?Math.min(hi,Math.max(lo,v)):null}
$('rows').addEventListener('input',function(e){var c=e.target.dataset.c;if(!c)return;S.g[c]=num(e.target.value,-100,1000)||0;save();run()});
$('rows').addEventListener('click',function(e){var c=e.target.dataset.o;if(!c)return;OPEN[c]=!OPEN[c];detail(R.filter(function(r){return r.c===c})[0])});
$('rows').addEventListener('focusin',function(e){if(e.target.dataset.c)e.target.select()});
$('rows').addEventListener('focusout',function(e){var c=e.target.dataset.c;if(c)e.target.value=S.g[c]||0});
[['cap',1,1e10],['pa',1,1e7],['ppl',1,1e7],['cost',0,1e7]].forEach(function(x){var el=$(x[0]);el.value=Z.fmt(S[x[0]],0);
 el.oninput=function(){var v=num(el.value,x[1],x[2]);if(v!==null){S[x[0]]=v;save();run()}};el.onblur=function(){el.value=Z.fmt(S[x[0]],0)}});
$('reuse').checked=S.reuse;$('reuse').onchange=function(){S.reuse=this.checked;save();run()};
['src','risk'].forEach(function(k){[].forEach.call($(k).children,function(b){b.classList.toggle('on',b.dataset.v===S[k])});Z.seg($(k),function(v){S[k]=v;save();run()})});
})();
