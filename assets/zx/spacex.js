/* The SpaceX section (scripts/gen_industry_spacex.py): the valuation calculator, the price of a kilogram and the picture of
   the Starship flight table. Plain charts are data drawn by plot.js. */
(function(P){var $=Z.$,T=Z.T;
/* what the shares require: every part is a year's profit times a multiple, brought back to today */
if($('cal'))(function(){var V=D.v,K=Object.keys(V.n),AI=K.indexOf('ai'),S,R=[].slice.call(document.querySelectorAll('#cal .rg'));
 function set(a){S=JSON.parse(JSON.stringify(a))}
 /* wide ranges run on a power scale, so small figures can still be set */
 function pos(r,v){var a=+r.dataset.lo,b=+r.dataset.hi,q=Math.max(0,Math.min(1,(v-a)/(b-a)));return 1000*(+r.dataset.lg?Math.pow(q,1/3):q)}
 function val(r,x){var a=+r.dataset.lo,b=+r.dataset.hi,s=+r.dataset.st,q=x/1000;if(+r.dataset.lg)q=Math.pow(q,3);var v=a+q*(b-a);if(+r.dataset.lg&&v>=10)s=Math.max(s,Math.pow(10,Math.floor(Math.log(v)/Math.LN10)-1)/2);return +(Math.round(v/s)*s).toFixed(2)}
 function get(r){var k=r.dataset.k;return typeof S[k]==='number'?S[k]:S[k][+r.dataset.i]}
 function put(r,v){var k=r.dataset.k;if(typeof S[k]==='number')S[k]=v;else S[k][+r.dataset.i]=v}
 /* yearly profit in $bn: revenue is the product of the figures before the margin */
 function prof(k){var a=S[k],v=V.k[k],i;for(i=0;i<a.length-2;i++)v*=a[i];return v*a[a.length-2]/100}
 function mult(k){return S[k][S[k].length-1]}
 function run(skip){var d=Math.pow(1+S.r/100,-S.yr),W=K.map(function(k){return prof(k)*mult(k)*d}),tot=W.reduce(function(a,b){return a+b},0)+V.cash,mx=Math.max(tot,V.cap)*1.02,q=tot/V.cap*100;
  R.forEach(function(r){var v=get(r);r.value=pos(r,v);r.style.setProperty('--v',r.value/10+'%');var i=$(r.id+'n');if(i!==skip)i.value=v});
  K.forEach(function(k,i){$('v-'+k).textContent=W[i]?Z.usd(W[i]):T('0','$0')});$('v-yr').textContent='×'+d.toFixed(2);
  $('vt').textContent=Z.usd(tot);
  $('vs').innerHTML=T('是现在市值的 <b>'+Z.fmt(q,0)+'%</b>，折合每股 <b>$'+Z.fmt(tot/V.sh,0)+'</b>。这是你的假设算出来的，不是目标价。','<b>'+Z.fmt(q,0)+'%</b> of the market value, or <b>$'+Z.fmt(tot/V.sh,0)+'</b> a share. It follows from your assumptions and is not a price target.');
  $('vb').innerHTML=K.map(function(k,i){return '<i class="c-'+V.c[k]+'" style="width:'+Math.max(0,W[i]/mx*100)+'%"></i>'}).join('')+'<i style="--c:var(--tx);width:'+V.cash/mx*100+'%"></i>';
  var x=V.cap/mx*100,l=$('vl');$('vm').style.left=x+'%';l.textContent=T('现在的市值 ','Market value ')+Z.usd(V.cap);l.style.left=x>50?'auto':x+'%';l.style.right=x>50?100-x+'%':'auto';
  $('vlg').innerHTML=K.map(function(k){return '<span><i style="background:var(--c'+V.c[k]+')"></i>'+V.n[k]+'</span>'}).join('')+'<span><i style="background:var(--tx)"></i>'+T('净现金','Net cash')+'</span>';
  var gap=V.cap-(tot-W[AI]),a=S.ai,n=gap/(a[1]*a[2]/100*a[3]*d);
  $('ask').innerHTML=gap<=0?T('按上面的假设，不算 AI 算力也已经超过现在的市值。','On the assumptions above, the other parts already exceed the market value.'):!(n<1e6)?T('先给 AI 算力一个大于零的单价和利润率。','Give the computing a price and a margin first.'):
   T('其他几块按上面的设定不变，每 GW 每年收 '+Z.fmt(a[1]*10,0)+' 亿美元、净利润率 '+a[2]+'%、按 '+a[3]+' 倍利润算'+(S.yr?'，'+S.yr+' 年后做到':'')+'，需要 <b>'+Z.fmt(n,0)+' GW</b>。9 月底在用的是 '+V.now+' GW。',
     'With the other parts as set above, and each GW earning $'+Z.fmt(a[1],1)+' billion a year at a '+a[2]+'% margin and '+a[3]+' times profit'+(S.yr?', '+S.yr+' years from now':'')+', it would take <b>'+Z.fmt(n,0)+' GW</b>. In September it had '+V.now+' GW in use.');
  $('ask3').innerHTML=gap<=0?'':[10,25,40].map(function(g){var c=gap/(a[1]*g/100*a[3]*d);return '<div><small>'+T('如果净利润率是 ','At a margin of ')+g+'%</small><b>'+(isFinite(c)?Z.fmt(c,0)+' GW':'—')+'</b><p>'+(isFinite(c)?T('是现在的 ','')+Z.fmt(c/V.now,0)+T(' 倍',' times today’s'):'')+'</p></div>'}).join('');S.w=W;S.t=tot}
 function off(){[].forEach.call($('pre').children,function(b){b.classList.remove('on')})}
 function own(){off();history.replaceState(null,'','#'+K.map(function(k){return S[k].join(',')}).join(';')+';'+S.yr+','+S.r)}
 R.forEach(function(r){r.oninput=function(){put(r,val(r,+r.value));own();run()};var i=$(r.id+'n');i.oninput=function(){var v=parseFloat(i.value);if(isFinite(v)&&v>=0){put(r,Math.min(v,+r.dataset.hi));own();run(i)}};i.onblur=function(){run()}});
 Z.seg($('pre'),function(v){set(V[v]);history.replaceState(null,'',location.pathname);run()});
 set(V.today);var h=location.hash.slice(1).split(';').map(function(x){return x.split(',').map(Number)});
 if(h.length===K.length+1&&h.every(function(a,i){return a.every(isFinite)&&a.length===(i<K.length?V.today[K[i]].length:2)})){K.forEach(function(k,i){S[k]=h[i]});S.yr=h[K.length][0];S.r=h[K.length][1];off()}
 run();
 P.SH.val=function(){var L=K.map(function(k,i){return {n:V.n[k],s:T('年利润 ','Profit a year ')+(prof(k)?Z.usd(prof(k)):T('0','$0')),v:S.w[i],t:S.w[i]?Z.usd(S.w[i]):T('0','$0'),c:P.col[V.c[k]]}}).concat({n:T('净现金','Net cash'),v:V.cash,t:Z.usd(V.cash),c:'#f0f1ff'},{n:T('现在的市值','Market value now'),v:V.cap,t:Z.usd(V.cap),c:'#53578a'}),m=Math.max.apply(0,L.map(function(r){return r.v}));L.forEach(function(r){r.v/=m});
  return {title:T('我给 SpaceX 算的账','My numbers for SpaceX'),num:[Z.fmt(S.t/V.cap*100,0)+'%',T('的现市值','of today’s value'),'#b3b6da',T('合计 ','Total ')+Z.usd(S.t)],sub:T('每块业务的年利润乘以市盈率，'+(S.yr?S.yr+' 年后做到，每年折价 '+S.r+'%':'按现在算'),'Each business: profit a year times a multiple'+(S.yr?', '+S.yr+' years out, discounted '+S.r+'% a year':'')),disc:T('假设由使用者设定，不是预测，也不是目标价','Assumptions set by the user; not a forecast or a price target'),plot:function(w,wide){return ZShare.rows(w,L,wide,{val:150,lab:190})}}}})();

/* dollars a kilogram */
if($('kc'))(function(){var c=$('kc'),p=$('kp'),F9=74e6/17500,v;
 function mo(){return T(c.value<100?Z.fmt(c.value*100,0)+' 万美元':+(c.value/100).toFixed(2)+' 亿美元','$'+c.value+'M')}
 function rows(){return [['Falcon 9',F9,'g'],['Starship',v,'a']]}
 function go(){v=+c.value*1e6/(+p.value*1e3);[c,p].forEach(function(r){r.style.setProperty('--v',(r.value-r.min)/(r.max-r.min)*100+'%')});
  $('kcv').textContent=mo();$('kpv').textContent=p.value+T(' 吨',' t');$('kv').textContent='$'+Z.fmt(v,0);
  $('ks').innerHTML=v<F9?T('是猎鹰九号报价的 <b>'+Z.fmt(v/F9*100,0)+'%</b>。把 100 万吨送上轨道，要飞 <b>'+Z.fmt(1e6/p.value,0)+' 次</b>，花 '+Z.usd(v)+'。','<b>'+Z.fmt(v/F9*100,0)+'%</b> of the Falcon 9 list price. A million tonnes to orbit would take <b>'+Z.fmt(1e6/p.value,0)+' flights</b> and '+Z.usd(v)+'.'):T('比猎鹰九号还贵。带得越满、用得越多次才划算。','More than a Falcon 9. It pays only when full and flown often.');
  var m=Math.max(v,F9);$('kb').innerHTML=rows().map(function(r){return '<div><span>'+r[0]+'</span><i style="width:'+r[1]/m*100+'%;background:var(--c'+r[2]+')"></i><b>$'+Z.fmt(r[1],0)+'</b></div>'}).join('')}
 c.oninput=p.oninput=go;go();
 P.SH.kgc=function(){var m=Math.max(v,F9);return {num:['$'+Z.fmt(v,0),T('每公斤','a kilogram'),'#f2b56b',''],sub:T('假设星舰每次飞行花 '+mo()+'，带 '+p.value+' 吨','If a Starship flight costs $'+c.value+' million and carries '+p.value+' tonnes'),disc:T('假设由使用者设定','Assumptions set by the user'),plot:function(w,wide){return ZShare.rows(w,rows().map(function(r){return {n:r[0],s:r[2]==='g'?T('7,400 万美元报价，17.5 吨','$74M list price, 17.5 t'):T('按你的假设','on your assumptions'),v:r[1]/m,t:'$'+Z.fmt(r[1],0),c:P.col[r[2]]}}),wide,{val:90,lab:210})}}}})();

/* the flight table as a picture */
if(D.fl)P.SH.fl=function(){var C={catch:['#5a3fb0','#fff'],sea:['#1d4f68','#d9f3fd'],lost:['#1c1f42','#8d91bd']},n=function(k){return D.fl.filter(function(f){return f[k]==='catch'}).length};
 return {num:[n(2)+n(3)+'',T('次被发射塔夹住','catches by the tower'),'#b3b6da',''],sub:T('星舰每次试飞，助推器和飞船的结果','How each stage of every Starship flight ended'),plot:function(w,wide){var c=wide?2:1,W=(w-(c-1)*34)/c,H=wide?37:29,N=Math.ceil(D.fl.length/c),h='';
  D.fl.forEach(function(f,i){var X=Math.floor(i/N)*(W+34),y=i%N*H+(18),p=W*.27;h+=ZShare.text(X,y+H*.62,f[0],15,700,'#f0f1ff')+ZShare.text(X+30,y+H*.62,f[1],Z.zh?11:12,500,'#b3b6da');[2,3].forEach(function(k,j){var q=X+W-(2-j)*(p+5)+5;h+=ZShare.rect(q,y+4,p,H-8,C[f[k]][0],3)+ZShare.text(q+p/2,y+H*.62,D.ot[f[k]],11,600,C[f[k]][1],'middle')})});
  for(var j=0;j<c;j++){var X=j*(W+34),p=W*.27;h+=ZShare.text(X+W-2*(p+5)+5+p/2,11,T('助推器','Booster'),11,500,'#8d91bd','middle')+ZShare.text(X+W-p+p/2,11,T('飞船','Ship'),11,500,'#8d91bd','middle')}
  return {h:N*H+18,html:h}}}};
P.wire()})(Z.P);
