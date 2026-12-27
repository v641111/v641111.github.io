/* The AI compute section (scripts/gen_industry_compute.py): the ranking of owners played through time, the rental
   calculator and the contract filter. Plain charts are data drawn by plot.js. */
(function(P){var $=Z.$,T=Z.T;
/* thousands of H100 equivalents */
function hh(v){return Z.zh?(v>=1000?Z.fmt(v/10,0):(v/10).toFixed(1))+' 万':v>=1000?(v/1000).toFixed(1)+' million':Z.fmt(v,0)+',000'}

/* who holds the most, quarter by quarter */
if($('race'))(function(){var O=D.own,N=O.q.length-1,box=$('race'),R={},t=N,run=0,last,b=$('rp'),r=$('rr'),seen=0;
 [].forEach.call(box.children,function(e){R[e.dataset.k]=e});
 function at(i,x){var a=Math.floor(x),c=Math.min(a+1,N);return O.v[i][a]+(O.v[i][c]-O.v[i][a])*(x-a)}
 function show(x){t=x;var L=O.k.map(function(k,i){return [k,at(i,x)]}),m=0,s=0;L.sort(function(a,c){return c[1]-a[1]});L.forEach(function(q){m=Math.max(m,q[1]);s+=q[1]});
  L.forEach(function(q,i){var e=R[q[0]];e.style.setProperty('--i',i);e.children[1].style.width=q[1]/m*100+'%';e.lastChild.textContent=q[1]<.5?T('不到 0.1 万','under 1,000'):hh(q[1])});
  $('rq').textContent=O.q[Math.round(x)];$('rt').textContent=T('全世界合计 ','World total ')+hh(s);r.value=x;r.style.setProperty('--v',x/N*100+'%')}
 function icon(){b.className=run?'on':'';b.setAttribute('aria-label',run?T('暂停','Pause'):T('播放','Play'))}
 function step(n){if(!run)return;var d=Math.min(200,n-(last||n));last=n;var x=t+d/850;if(x>=N){show(N);run=0;icon();return}show(x);requestAnimationFrame(step)}
 function play(){if(t>=N)show(0);run=1;last=0;icon();requestAnimationFrame(step)}
 b.onclick=function(){if(run){run=0;icon()}else play()};r.oninput=function(){run=0;icon();show(+r.value)};show(N);icon();
 if(!matchMedia('(prefers-reduced-motion:reduce)').matches&&window.IntersectionObserver)new IntersectionObserver(function(e,o){if(e[0].isIntersecting&&!seen){seen=1;o.disconnect();setTimeout(function(){if(!run&&t>=N)play()},500)}},{threshold:.6}).observe(box);
 P.SH.race=function(){var x=run?N:Math.round(t),L=O.k.map(function(k,i){return {n:O.n[i],y:O.v[i][x],c:O.c[i]}}).filter(function(q){return q.y>0}).sort(function(a,c){return c.y-a.y}),s=L.reduce(function(a,q){return a+q.y},0);
  L.forEach(function(q){q.v=q.y/L[0].y;q.t=hh(q.y);q.s=Z.fmt(q.y/s*100,0)+'%'});
  return {num:[hh(s),T('全世界合计','world total'),'#b3b6da',O.q[x]],sub:T('持有的 AI 算力，折算成 H100 块数','AI computing held, in H100 equivalents'),plot:function(w,wide){return ZShare.rows(w,L,wide,{val:130,lab:190})}}}})();

/* buying a GPU and renting it out: what is still owed, month by month */
if($('cal'))(function(){var E={},I=['c1','c2','c3','c4','c5','c6','c7'],Y=7,S,who='B200';I.forEach(function(i){E[i]=$(i)});
 var F={c1:function(v){return '$'+Z.fmt(v,0)},c2:function(v){return '$'+v.toFixed(2)},c3:function(v){return v+'%'},c4:function(v){return v+'%'},c5:function(v){return v.toFixed(1)+' kW'},c6:function(v){return '$'+v.toFixed(2)},c7:function(v){return v+'%'}};
 function sim(o,months){var bal=o.c1,L=[bal],pay=null,m,rent,net;for(m=1;m<=months;m++){rent=o.c2*Math.pow(1-o.c4/100,(m-1)/12)*730*o.c3/100;net=rent-o.c5*730*o.c6;bal=bal>0?bal*(1+o.c7/1200)-net:bal-net;if(pay==null&&bal<=0)pay=m;L.push(bal)}return {L:L,pay:pay}}
 function dur(m){var y=Math.floor(m/12),k=m%12;return Z.zh?(y?y+' 年':'')+(k?(y?' ':'')+k+' 个月':''):(y?y+(y>1?' years':' year'):'')+(k?(y?' ':'')+k+(k>1?' months':' month'):'')}
 function go(){var o={};I.forEach(function(i){var e=E[i];o[i]=+e.value;$(i+'v').textContent=F[i](+e.value);e.style.setProperty('--v',(e.value-e.min)/(e.max-e.min)*100+'%')});
  var R=sim(o,120),e5=R.L[60],a=.05,b=60,k,x;for(k=0;k<40;k++){x=(a+b)/2;if(sim(Object.assign({},o,{c2:x}),60).L[60]>0)a=x;else b=x}
  S={o:o,R:R,be:b};$('py').textContent=R.pay?dur(R.pay):T('10 年内回不了本','Not within 10 years');$('po').textContent=R.pay?T('回本时间','Pays back in'):T('结果','Result');
  $('pt').innerHTML=(e5>0?T('五年后还差 <b>$'+Z.fmt(e5,0)+'</b>。','After five years <b>$'+Z.fmt(e5,0)+'</b> is still owed.'):T('五年后净赚 <b>$'+Z.fmt(-e5,0)+'</b>，是投入的 '+Z.fmt(-e5/o.c1*100,0)+'%。','After five years it has made <b>$'+Z.fmt(-e5,0)+'</b>, '+Z.fmt(-e5/o.c1*100,0)+'% of the cost.'))+T(' 其他条件不变，第一年的租金至少要 <b>$'+b.toFixed(2)+'</b> 每小时，五年才能回本。',' With everything else unchanged, it needs a first-year rent of at least <b>$'+b.toFixed(2)+'</b> an hour to pay back in five years.');
  var mx=Math.max.apply(0,R.L.slice(0,Y*12+1).filter(function(v,i){return i%12===0}).map(Math.abs)),h='';for(k=0;k<=Y;k++){var v=R.L[k*12];h+='<div class="'+(v>0?'ow':'ok')+'"><b class="n">'+(v>0?'−':'+')+'$'+Z.fmt(Math.abs(v)/1000,0)+'k</b><i style="height:'+Math.max(2,Math.abs(v)/mx*100).toFixed(1)+'px"></i><small>'+(k?T('第 '+k+' 年','Year '+k):T('买入','Start'))+'</small></div>'}$('yb').innerHTML=h}
 function set(k){var c=D.cal[k];who=k;E.c1.value=c.c;E.c2.value=c.r;E.c5.value=c.w;go()}
 I.forEach(function(i){E[i].oninput=go});Z.seg($('pre'),set);set(who);
 P.SH.pay=function(){var o=S.o,L=[];for(var k=0;k<=Y;k++)L.push({n:k?T('第 '+k+' 年','Year '+k):T('买入','Start'),v:S.R.L[k*12]});var m=Math.max.apply(0,L.map(function(q){return Math.abs(q.v)}));L.forEach(function(q){var v=q.v;q.t=(v>0?'−$':'+$')+Z.fmt(Math.abs(v),0);q.c=v>0?'#565a8c':'#f2b56b';q.v=Math.abs(v)/m;q.s=''});
  return {num:[S.R.pay?dur(S.R.pay):T('回不了本','Never'),S.R.pay?T('回本','to pay back'):T('10 年内','in 10 years'),'#f2b56b',who],sub:T('每块投入 ','Cost ')+F.c1(o.c1)+T('，租金每小时 ',', rent ')+F.c2(o.c2)+T('，每年降 ',' an hour, falling ')+o.c4+T('%，出租率 ','% a year, rented ')+o.c3+T('%，利率 ','% of the time, borrowing at ')+o.c7+'%',disc:T('假设由使用者设定，不是预测','Assumptions set by the user, not a forecast'),plot:function(w,wide){return ZShare.rows(w,L,wide,{val:120,lab:110})}}}})();

/* contracts of one buyer */
if($('dl'))(function(){var on='';Z.seg($('df'),function(v){on=v;[].forEach.call($('dl').tBodies[0].rows,function(r){r.hidden=!!v&&r.dataset.b!==v})});
 P.SH.dl=function(){var L=D.dl.filter(function(r){return r[3]&&r[4]!=='off'&&(!on||r[0]===on)}).slice().sort(function(a,b){return b[3]-a[3]}).slice(0,10),m=L[0][3],s=L.reduce(function(a,r){return a+r[3]},0);
  return {title:on?T(on+' 的算力合同',on+'’s computing contracts'):T('最大的 '+L.length+' 份 AI 算力合同','The '+L.length+' largest AI computing contracts'),num:[Z.usd(s*1e9/Z.U||s),'','#b3b6da',''],sub:T('公布的金额，最高可到','Announced value, at most'),plot:function(w,wide){return ZShare.rows(w,L.map(function(r){return {n:on?r[1]:r[0]+T('：',': ')+r[1].split(/[：:]/)[0],s:D.dn[r[4]],v:r[3]/m,t:r[2],c:r[4]==='on'?'#a684e6':'#7cd6f0'}}),wide,{val:130,lab:250})}}}})();
P.wire()})(Z.P);
