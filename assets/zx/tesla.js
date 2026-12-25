/* The Tesla section: the charts are data drawn by plot.js; here are the two calculators. D comes from scripts/gen_industry_tesla.py. */
(function(P){var $=Z.$,T=Z.T;
/* what the shares require: every part is a year's profit times a multiple, brought back to today */
if($('cal'))(function(){var V=D.v,K=['car','fsd','taxi','en','bot'],S,R=[].slice.call(document.querySelectorAll('#cal .rg'));
 function set(a){S=JSON.parse(JSON.stringify(a))}
 /* wide ranges run on a power scale, so small figures can still be set */
 function pos(r,v){var a=+r.dataset.lo,b=+r.dataset.hi,q=Math.max(0,Math.min(1,(v-a)/(b-a)));return 1000*(+r.dataset.lg?Math.pow(q,1/4):q)}
 function val(r,x){var a=+r.dataset.lo,b=+r.dataset.hi,s=+r.dataset.st,q=x/1000;if(+r.dataset.lg)q=Math.pow(q,4);var v=a+q*(b-a);if(+r.dataset.lg&&v>=10)s=Math.max(s,Math.pow(10,Math.floor(Math.log(v)/Math.LN10)-1));return +(Math.round(v/s)*s).toFixed(2)}
 function get(r){var k=r.dataset.k;return typeof S[k]==='number'?S[k]:S[k][+r.dataset.i]}
 function put(r,v){var k=r.dataset.k;if(typeof S[k]==='number')S[k]=v;else S[k][+r.dataset.i]=v}
 /* yearly profit in $bn */
 function prof(k){var a=S[k];return k==='car'?a[0]*a[1]*a[2]/100:k==='fsd'?a[0]*a[1]*12/1e3*a[2]/100:k==='taxi'?a[0]*a[1]/1e3*a[2]/100:k==='en'?a[0]*a[1]/100:a[0]*a[1]/1e3*a[2]/100}
 function mult(k){return S[k][S[k].length-1]}
 function run(skip){var d=Math.pow(1+S.r/100,-S.yr),W=K.map(function(k){return prof(k)*mult(k)*d}),tot=W.reduce(function(a,b){return a+b},0)+V.cash,mx=Math.max(tot,V.cap)*1.02,q=tot/V.cap*100;
  R.forEach(function(r){var v=get(r);r.value=pos(r,v);r.style.setProperty('--v',r.value/10+'%');var i=$(r.id+'n');if(i!==skip)i.value=v});
  K.forEach(function(k,i){$('v-'+k).textContent=Z.usd(W[i])});$('v-yr').textContent='×'+d.toFixed(2);
  $('vt').textContent=Z.usd(tot);
  $('vs').innerHTML=T('是现在市值的 <b>'+Z.fmt(q,0)+'%</b>，折合每股 <b>$'+Z.fmt(tot/V.sh,0)+'</b>。这是你的假设算出来的，不是目标价。','<b>'+Z.fmt(q,0)+'%</b> of the market value, or <b>$'+Z.fmt(tot/V.sh,0)+'</b> a share. It follows from your assumptions and is not a price target.');
  $('vb').innerHTML=K.map(function(k,i){return '<i class="c-'+V.c[k]+'" style="width:'+Math.max(0,W[i]/mx*100)+'%"></i>'}).join('')+'<i style="--c:var(--tx);width:'+V.cash/mx*100+'%"></i>';
  var x=V.cap/mx*100,l=$('vl');$('vm').style.left=x+'%';l.textContent=T('现在的市值 ','Market value ')+Z.usd(V.cap);l.style.left=x>50?'auto':x+'%';l.style.right=x>50?100-x+'%':'auto';
  $('vlg').innerHTML=K.map(function(k){return '<span><i style="background:var(--c'+V.c[k]+')"></i>'+V.n[k]+'</span>'}).join('')+'<span><i style="background:var(--tx)"></i>'+T('净现金','Net cash')+'</span>';
  var oth=tot-W[2],gap=V.cap-oth,one=S.taxi[1]/1e3*S.taxi[2]/100*S.taxi[3]*d,n=gap/one*1e3,m;
  m=gap<=0?T('按上面的假设，不算 Robotaxi 也已经超过现在的市值。','On the assumptions above, the other parts already exceed the market value.'):!(one>0)?T('先给 Robotaxi 一个大于零的车费和利润率。','Give the robotaxis some fares and a margin first.'):
   T('其他几块按上面的设定不变，Robotaxi 每辆每年收 '+Z.fmt(S.taxi[1]*1e3,0)+' 美元车费、净利润率 '+S.taxi[2]+'%、按 '+S.taxi[3]+' 倍利润算'+(S.yr?'，'+S.yr+' 年后做到':'')+'，需要 <b>'+P.F.k(n)+'辆</b>。现在有 '+Z.fmt(V.now,0)+' 辆。',
     'With the other parts as set above, and each robotaxi taking $'+Z.fmt(S.taxi[1]*1e3,0)+' a year at a '+S.taxi[2]+'% margin and '+S.taxi[3]+' times profit'+(S.yr?', '+S.yr+' years from now':'')+', it would take <b>'+P.F.k(n)+'</b>. Today there are '+Z.fmt(V.now,0)+'.');
  $('ask').innerHTML=m;$('ask3').innerHTML=gap<=0?'':[10,25,40].map(function(g){var c=gap/(S.taxi[1]/1e3*g/100*S.taxi[3]*d)*1e3;return '<div><small>'+T('如果净利润率是 ','At a margin of ')+g+'%</small><b>'+(isFinite(c)?P.F.k(c)+T('辆',''):'—')+'</b><p>'+(isFinite(c)?T('是现在的 ','')+Z.fmt(c/V.now,0)+T(' 倍',' times today’s fleet'):'')+'</p></div>'}).join('');S.w=W;S.t=tot}
 R.forEach(function(r){r.oninput=function(){put(r,val(r,+r.value));own();run()};var i=$(r.id+'n');i.oninput=function(){var v=parseFloat(i.value);if(isFinite(v)&&v>=0){put(r,Math.min(v,+r.dataset.hi));own();run(i)}};i.onblur=function(){run()}});
 function own(){[].forEach.call($('pre').children,function(b){b.classList.remove('on')});history.replaceState(null,'','#'+K.map(function(k){return S[k].join(',')}).join(';')+';'+S.yr+','+S.r)}
 Z.seg($('pre'),function(v){set(V[v]);history.replaceState(null,'',location.pathname);run()});
 set(V.today);var h=location.hash.slice(1).split(';').map(function(x){return x.split(',').map(Number)});
 if(h.length===6&&h.every(function(a,i){return a.every(isFinite)&&a.length===(i<5?V.today[K[i]].length:2)})){K.forEach(function(k,i){S[k]=h[i]});S.yr=h[5][0];S.r=h[5][1];[].forEach.call($('pre').children,function(b){b.classList.remove('on')})}
 run();
 P.SH.val=function(){var L=K.map(function(k,i){return {n:V.n[k],s:T('年利润 ','Profit a year ')+Z.usd(prof(k)),v:S.w[i],t:Z.usd(S.w[i]),c:P.col[V.c[k]]}}).concat({n:T('净现金','Net cash'),v:V.cash,t:Z.usd(V.cash),c:'#f0f1ff'},{n:T('现在的市值','Market value now'),v:V.cap,t:Z.usd(V.cap),c:'#53578a'}),m=Math.max.apply(0,L.map(function(r){return r.v}));L.forEach(function(r){r.v/=m});
  return {title:T('我给特斯拉算的账','My numbers for Tesla'),num:[Z.fmt(S.t/V.cap*100,0)+'%',T('的现市值','of today’s value'),'#b3b6da',T('合计 ','Total ')+Z.usd(S.t)],sub:T('每块业务的年利润乘以市盈率，'+(S.yr?S.yr+' 年后做到，每年折价 '+S.r+'%':'按现在算'),'Each business: profit a year times a multiple'+(S.yr?', '+S.yr+' years out, discounted '+S.r+'% a year':'')),disc:T('假设由使用者设定，不是预测，也不是目标价','Assumptions set by the user; not a forecast or a price target'),plot:function(w,wide){return ZShare.rows(w,L,wide,{val:150,lab:190})}}}})();

/* the award at a given market value */
if($('pay'))(function(){var A=D.pay,r=$('pc'),c,n,w;
 function run(){c=+r.value;n=A.caps.filter(function(x){return c>=x-1e-9}).length;var p=c*1e3/A.sh,v=n*A.tr*Math.max(0,p-A.off)/1e3;w=v;r.style.setProperty('--v',(c-1.5)/7.5*100+'%');
  $('pt').textContent=n?Z.usd(v):T('0','$0');
  $('ps').innerHTML=T('市值 <b>'+c.toFixed(1)+' 万亿美元</b>，股价约 <b>$'+Z.fmt(p,0)+'</b>，是现在的 '+(c/A.now).toFixed(1)+' 倍。过了 <b>'+n+'</b> 道市值关，最多拿到 <b>'+Z.fmt(n*A.tr/100,2)+' 亿股</b>。','At <b>$'+c.toFixed(1)+' trillion</b>, about <b>$'+Z.fmt(p,0)+'</b> a share or '+(c/A.now).toFixed(1)+' times today, he passes <b>'+n+'</b> goals and can earn up to <b>'+Z.fmt(n*A.tr,0)+' million shares</b>.');
  $('pk').innerHTML=A.caps.map(function(x,i){return '<span class="'+(i<n?'on':'')+'">'+x+T(' 万亿','T')+'</span>'}).join('')}
 r.oninput=run;run();
 P.SH.get=function(){var L=A.caps.map(function(x,i){var p=x*1e3/A.sh;return {n:x+T(' 万亿美元','T'),s:'$'+Z.fmt(p,0)+T(' 一股',' a share'),v:(i+1)*A.tr*Math.max(0,p-A.off)/1e3}}),m=L[11].v;L=L.filter(function(_,i){return i%2===1||i===0});L.forEach(function(q){q.t=Z.usd(q.v);q.v/=m;q.c=P.col.v});
  return {sub:T('市值到这些关口、经营目标也同时达到时，已扣每股 '+A.off+' 美元','If the operating goals are met too, after the $'+A.off+' a share offset'),plot:function(w,wide){return ZShare.rows(w,L,wide,{val:130,lab:180})}}}})();
P.wire()})(Z.P);
