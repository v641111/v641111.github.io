/* Credit card section: live ranking, compare, calculators, filters. Pages read fine without it. */
(function(){
var T=Z.T,all=function(s,r){return [].slice.call((r||document).querySelectorAll(s))};
function usd(n){n=Math.round(n);return (n<0?'−$':'$')+Math.abs(n).toLocaleString('en-US')}
function fill(el){el.style.setProperty('--p',(el.value-el.min)/(el.max-el.min)*100+'%')}
function bar(el,b,c,f,max){el.style.setProperty('--b',b/max*100+'%');el.style.setProperty('--c',c/max*100+'%');el.style.setProperty('--f',f/max*100+'%')}

/* ranking */
var rk=Z.$('rk');
if(rk){(function(){
 var steps=[300,500,1000,1500,2000,3000,5000,1e9],S={m:4,mode:'r',kind:'p',fee:'9999',iss:''},open=false;
 var rows=all('li',rk).map(function(li){var d=li.dataset;return {li:li,b:{r:+d.r,l:+d.l},c:+d.c,f:+d.f,s:+d.s,mo:+d.mo||1,af:+d.af,biz:d.biz==='1',iss:d.iss,v:li.querySelector('.v b'),bar:li.querySelector('.vb'),k:li.querySelector('.k'),why:li.querySelector('.why')}});
 var sl=Z.$('spend'),more=Z.$('more');
 var fb=Z.$('fbtn');if(fb)fb.addEventListener('click',function(){var on=Z.$('flt').classList.toggle('on');fb.setAttribute('aria-expanded',on)});
 function draw(){
  var cap=steps[S.m];fill(sl);
  Z.$('spendv').textContent=cap>1e8?T('不限','No limit'):usd(cap);
  var old=rows.map(function(r){return r.li.hidden?null:r.li.getBoundingClientRect().top});
  var vis=rows.filter(function(r){
   r.ok=r.s/r.mo<=cap;r.bv=r.ok?r.b[S.mode]:0;r.net=r.bv+r.c-r.f;
   return (S.kind==='a'||(S.kind==='b')===r.biz)&&r.af<=+S.fee&&(!S.iss||r.iss===S.iss)});
  vis.sort(function(x,y){return (y.ok-x.ok)||(y.net-x.net)});
  var max=Math.max.apply(null,vis.map(function(r){return r.bv+r.c}).concat(1));
  rows.forEach(function(r){r.li.hidden=true});
  vis.forEach(function(r,i){rk.appendChild(r.li);r.li.hidden=!open&&i>=12;r.k.textContent=r.ok?i+1:'–';r.v.textContent=usd(r.net);
   r.li.classList.toggle('off',!r.ok);if(!r.ok)r.why.textContent=T('需要每月刷 ','Needs ')+usd(r.s/r.mo)+T('，按你的消费拿不到开卡奖励',' a month, so no bonus at your spending');
   bar(r.bar,r.bv,r.c,r.f,max)});
  Z.$('cnt').textContent=vis.length?T('符合条件 '+vis.length+' 张',vis.length+(vis.length===1?' card matches':' cards match')):T('没有符合条件的卡，放宽一个条件试试','No card matches. Loosen one filter.');
  more.hidden=open||vis.length<=12;more.textContent=T('显示全部 '+vis.length+' 张','Show all '+vis.length);
  if(!Z.still)rows.forEach(function(r,i){if(r.li.hidden||old[i]===null)return;var d=old[i]-r.li.getBoundingClientRect().top;if(Math.abs(d)>2)r.li.animate([{transform:'translateY('+d+'px)'},{transform:'none'}],{duration:320,easing:'cubic-bezier(.2,.7,.3,1)'})});
 }
 sl.addEventListener('input',function(){S.m=+sl.value;draw()});
 [['mode','mode'],['kind','kind'],['feecap','fee']].forEach(function(x){Z.seg(Z.$(x[0]),function(v){S[x[1]]=v;draw()})});
 Z.$('isel').addEventListener('change',function(){S.iss=this.value;if(S.iss&&S.kind==='p'&&!rows.some(function(r){return r.iss===S.iss&&!r.biz})){S.kind='a'}draw()});
 more.addEventListener('click',function(){open=true;draw()});
 sl.value=S.m;draw();
})()}

/* compare */
var cd=Z.$('cmpdata');
if(cd){(function(){
 var C=JSON.parse(cd.textContent),A=Z.$('sel_a'),B=Z.$('sel_bb'),q=new URLSearchParams(location.search);
 function find(s){return C.filter(function(c){return c.slug===s})[0]}
 var a=find(q.get('a'))||find('chase-sapphire-preferred')||C[0],b=find(q.get('b'))||C.filter(function(c){return c!==a&&c.cur===a.cur})[0];
 if(!b||b===a)b=C[0]===a?C[1]:C[0];
 [[A,a],[B,b]].forEach(function(x){C.forEach(function(c){var o=new Option(c.name,c.slug);o.selected=c===x[1];x[0].add(o)})});
 function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\*\*/g,'')}
 function lst(l){return l.length?'<ul>'+l.map(function(x){return '<li>'+esc(x)+'</li>'}).join('')+'</ul>':'–'}
 function draw(){
  var x=find(A.value),y=find(B.value),max=Math.max(x.b+x.c,y.b+y.c,1);
  [['a',x],['b',y]].forEach(function(p){var c=p[1],k=p[0],i=Z.$('im_'+k);i.src=c.img;i.alt=c.name;Z.$('v_'+k).textContent=usd(c.v);bar(Z.$('b_'+k),c.b,c.c,c.f,max);var l=Z.$('l_'+k);l.href=c.url});
  function row(t,u,v,w){return '<tr><td>'+t+'</td><td'+(w===1?' class="win"':'')+'>'+u+'</td><td'+(w===2?' class="win"':'')+'>'+v+'</td></tr>'}
  function hi(m,n){return m===n?0:m>n?1:2}
  function sp(c){return c.s?usd(c.s)+T(' / '+c.mo+' 个月',' in '+c.mo+' months'):T('无','None')}
  function fee(c){return usd(c.af)+(c.w?T('，首年免',', free first year'):'')}
  Z.$('cmpt').innerHTML=row(T('第一年净价值','First-year value'),usd(x.v),usd(y.v),hi(x.v,y.v))+row(T('第二年起，每年','Each year after'),usd(x.y),usd(y.y),hi(x.y,y.y))
   +row(T('只换现金时','If you only cash out'),usd(x.l),usd(y.l),hi(x.l,y.l))+row(T('年费','Annual fee'),fee(x),fee(y),hi(-x.af,-y.af))
   +row(T('开卡奖励','Bonus'),esc(x.bonus),esc(y.bonus))+row(T('消费门槛','Required spending'),sp(x),sp(y),x.s&&y.s?hi(-x.s/x.mo,-y.s/y.mo):0)
   +row(T('外汇手续费','Foreign fee'),x.fx?x.fx+'%':T('无','None'),y.fx?y.fx+'%':T('无','None'),hi(-x.fx,-y.fx))+row(T('点数','Points'),esc(x.curn),esc(y.curn))
   +row(T('消费倍率','Earning rates'),lst(x.earn),lst(y.earn))+row(T('福利','Benefits'),lst(x.perks),lst(y.perks))+row(T('适合谁','Best for'),esc(x.best),esc(y.best));
 }
 function chg(){history.replaceState(null,'','?a='+A.value+'&b='+B.value);draw()}
 A.addEventListener('change',chg);B.addEventListener('change',chg);draw();
})()}

/* points or cash? */
all('.ptc').forEach(function(w){
 var g=function(n){return w.querySelector('[name='+n+']')},out=w.querySelector('.res');
 function draw(){
  var o=g('cur').selectedOptions[0],fl=+o.dataset.v,cash=+g('cash').value,tax=+g('tax').value||0,p=+g('pts').value;
  if(!(cash>0&&p>0)){out.innerHTML='<p>'+T('填上现金价和所需点数。','Enter the cash price and the points.')+'</p>';return}
  var c=(cash-tax)/p*100,d=(c/fl-1)*100,good=c>=fl;
  out.innerHTML='<b class="n">'+c.toFixed(2)+'¢</b><p>'+(good
   ?T('每点换到 '+c.toFixed(2)+' 美分，比我们的保底估值 '+fl.toFixed(1)+' 高 '+Math.round(d)+'%。用点数划算。','You get '+c.toFixed(2)+' cents a point, '+Math.round(d)+'% above our '+fl.toFixed(1)+'-cent floor. Points are the better deal.')
   :T('每点只换到 '+c.toFixed(2)+' 美分，低于我们的保底估值 '+fl.toFixed(1)+'。付现金，点数留着。','You get only '+c.toFixed(2)+' cents a point, below our '+fl.toFixed(1)+'-cent floor. Pay cash and keep the points.'))+'</p>';
 }
 w.addEventListener('input',draw);draw();
});

/* savings interest */
var bl=Z.$('bal');
if(bl){(function(){var st=[1000,2500,5000,10000,25000,50000,100000,250000];
 function draw(){fill(bl);var v=st[bl.value];Z.$('balv').textContent=usd(v);all('[data-apy]').forEach(function(t){t.textContent=usd(v*t.dataset.apy/1200)})}
 bl.addEventListener('input',draw);draw()})()}

/* transfer matrix filter */
var mf=Z.$('mf');
if(mf)Z.seg(mf,function(v){all('.mx tbody tr').forEach(function(r){r.hidden=v!=='all'&&r.dataset.g!==v})});

/* Hyatt chart: points or dollars */
var hy=Z.$('hyu');
if(hy)Z.seg(hy,function(v){all('[data-p]').forEach(function(t){t.textContent=v==='d'?usd(t.dataset.p*.017):(+t.dataset.p).toLocaleString('en-US')})});
/* 手机上子菜单放不下时，把当前栏目滚进视野 */
(function(){var n=document.querySelector('.csub'),a=n&&n.querySelector('.on,[aria-current]');if(a&&n.scrollWidth>n.clientWidth)n.scrollLeft=a.offsetLeft+a.offsetWidth-n.clientWidth+24})();

/* guide calculators: each [data-calc] block recomputes its .res on input */
var K={
 hyatt:function(w,v){
  var c=w.dataset.chart.split(';').map(function(r){return r.split(',').map(Number)}),need=c[+v.cat][+v.lv],out=Math.ceil(need*(+v.r)/1000-1e-6)*1000,line=out*w.dataset.cpp,cash=+v.cash,good=cash>line;
  return [out.toLocaleString('en-US')+T(' 点',' points'),T('要转出这么多 UR，换 '+need.toLocaleString('en-US')+' 凯悦点。保本价 '+usd(line)+'。','Chase points to send for '+need.toLocaleString('en-US')+' Hyatt points. Break-even is '+usd(line)+'.'),
   cash>0?(good?T('现金价高出 '+usd(cash-line)+'，转点划算。','The cash price is '+usd(cash-line)+' higher, so transfer.'):T('现金价低于保本价 '+usd(line-cash)+'，付现金，点数留着。','The cash price is '+usd(line-cash)+' below break-even. Pay cash and keep the points.')):'',good]},
 tax:function(w,v){
  var a=+v.amt||0,fee=Math.max(2.5,a*.0175),back=a*v.rate/100,bo=+v.bonus||0,net=back+bo-fee;
  return [usd(net),T('奖励 '+usd(back)+(bo?' 加开卡奖励 '+usd(bo):'')+'，减手续费 '+usd(fee)+'。','Rewards of '+usd(back)+(bo?' plus a '+usd(bo)+' bonus':'')+', minus a '+usd(fee)+' fee.'),
   net>0?T('划算，前提是账单能全额还清。','Worth it, if you pay the card in full.'):T('不划算，直接用银行账户交，免费。','Not worth it. Pay from a bank account for free.'),net>0]},
 rent:function(w,v){
  var r=+v.rent||0,s=+v.sp||0,q=r?s/r:0,m=q>=1?1.25:q>=.75?1:q>=.5?.75:q>=.25?.5:0,p=m?r*m:250,net=(p+s)*v.v/100-s*.02,nx=[.25,.5,.75,1].filter(function(t){return q<t})[0];
  return [usd(net)+T(' / 月',' / month'),T('房租得 '+Math.round(p).toLocaleString('en-US')+' 点'+(m?'（'+m+' 倍）':'（保底）')+'，消费得 '+Math.round(s).toLocaleString('en-US')+' 点，再减去 2% 卡本来能返的 '+usd(s*.02)+'。','Rent earns '+Math.round(p).toLocaleString('en-US')+' points'+(m?' ('+m+'x)':' (the minimum)')+' and spending '+Math.round(s).toLocaleString('en-US')+', minus the '+usd(s*.02)+' a 2% card would return.'),
   nx&&r?T('再刷 '+usd(nx*r-s)+' 就到下一档。',usd(nx*r-s)+' more spending reaches the next tier.'):T('已经是最高一档。','You are on the top tier.'),net>0]},
 after:function(w,v){
  var b=+v.b||0,t=(+v.t+(+v.s||0))/100,k=b*(1-t);
  return [usd(k),T('要交 '+usd(b*t)+' 的税，到手 '+Math.round((1-t)*100)+'%。',usd(b*t)+' goes to tax. You keep '+Math.round((1-t)*100)+'%.'),'',true]},
 china:function(w,v){
  var a=+v.amt||0,app=v.way==='app'&&a>200?3:0,fx=+v.fx,c=a*(app+fx)/100;
  return ['¥'+(Math.round(c*100)/100).toLocaleString('en-US'),app+fx?T('App 收 '+app+'%，银行收 '+fx+'%，合计多付 '+Math.round((app+fx)*10)/10+'%。','The app adds '+app+'% and your bank '+fx+'%, '+Math.round((app+fx)*10)/10+'% in total.'):T('没有额外费用。','No extra cost.'),
   app?T('超过 ¥200，手续费按整笔算。','Above ¥200 the fee applies to the full amount.'):fx?T('换一张没有外汇手续费的卡，这笔就省了。','A card without a foreign fee would save this.'):'',!(app+fx)]},
 check:function(w){
  var fee=+w.dataset.fee,base=+w.dataset.base,sum=0;all('input:checked',w).forEach(function(i){sum+=+i.value});
  var net=fee-sum;
  if(w.dataset.mode==='vs'){var win=net<=base;return [usd(net),T('用掉 '+usd(sum)+' 报销之后，Reserve 每年实际要付的钱。Preferred 是 '+usd(base)+'。','What the Reserve really costs a year after '+usd(sum)+' of credits. The Preferred costs '+usd(base)+'.'),
   win?T('光看报销，Reserve 已经不比 Preferred 贵。','On credits alone the Reserve is no more expensive.'):T('还差 '+usd(net-base)+'，要靠贵宾室和更高倍率补上。',usd(net-base)+' still has to come from lounges and higher earning rates.'),win]}
  return [usd(-net),net>0?T('用掉 '+usd(sum)+'，还盖不住 '+usd(fee)+' 年费。','You use '+usd(sum)+', less than the '+usd(fee)+' fee.'):T('用掉 '+usd(sum)+'，超过 '+usd(fee)+' 年费。','You use '+usd(sum)+', more than the '+usd(fee)+' fee.'),
   net>0?T('贵宾室和会籍对你每年值不值 '+usd(net)+'？不值就降级。','Are the lounges and hotel status worth '+usd(net)+' a year to you? If not, downgrade.'):T('可以留。','Worth keeping.'),net<=0]}
};
all('[data-calc]').forEach(function(w){
 var out=w.querySelector('.res'),kind=w.dataset.calc;
 if(kind==='f524'){(function(){
  var box=w.querySelector('.in'),now=new Date();
  function ym(d){return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)}
  function add(back){var i=document.createElement('input');i.type='month';i.max=ym(now);i.setAttribute('aria-label',T('开户月份','Month opened'));if(back)i.value=ym(new Date(now.getFullYear(),now.getMonth()-back,1));box.appendChild(i);return i}
  function draw(){
   var on=all('input',box).filter(function(i){return /^\d{4}-\d{2}$/.test(i.value)}).map(function(i){var p=i.value.split('-');return new Date(+p[0],+p[1]-1+25,1)}).filter(function(d){return d>now}).sort(function(a,b){return a-b}),n=on.length;
   var msg=n<5?T('低于 5/24，Chase 的大门还开着。再开 '+(5-n)+' 张就会碰到线。','Under 5/24, so Chase is still open to you. '+(5-n)+' more new cards would bring you to the limit.'):T('到 '+on[n-5].getFullYear()+' 年 '+(on[n-5].getMonth()+1)+' 月会降到 4/24，那之后再申 Chase。','You drop to 4/24 in '+on[n-5].toLocaleString('en-US',{month:'long',year:'numeric'})+'. Apply to Chase after that.');
   if(n===4)msg=T('4/24，还能申 Chase。先申 Chase，再开别的卡。','4/24. You can still apply to Chase, so do that before opening anything else.');
   out.innerHTML='<b class="n '+(n<5?'ok':'bad')+'">'+n+'/24</b><p>'+msg+'</p>'}
  add();add();add();w.querySelector('button').addEventListener('click',function(){add().focus()});w.addEventListener('input',draw);draw()})();return}
 function draw(){var v={};all('[name]',w).forEach(function(i){v[i.name]=i.value});var r=K[kind](w,v);
  out.innerHTML='<b class="n '+(r[3]?'ok':'bad')+'">'+r[0]+'</b><p>'+r[1]+'</p>'+(r[2]?'<p>'+r[2]+'</p>':'')}
 w.addEventListener('input',draw);w.addEventListener('change',draw);draw();
});

/* the ranking and the bar lists as pictures to save or share */
if(Z.share)(function(){function x(e){return e?e.textContent.replace(/\s+/g,' ').trim():''}
 function own(e){return e.firstChild&&e.firstChild.nodeType===3?e.firstChild.textContent.trim():x(e)}
 function pct(e,k){return (parseFloat(e.style.getPropertyValue(k))||0)/100}
 var BO='#a684e6',CR='#7cd6f0',FE='#f2b56b';
 all('ol.rk').forEach(function(l){if(!l.querySelector('.vb'))return;var live=l.id==='rk',h=live?document.querySelector('h1'):l.previousElementSibling;while(h&&!/^H[1-4]$/.test(h.tagName))h=h.previousElementSibling;if(!h)return;
  var b=Z.share(x(h),function(){var R=all('li',l).filter(function(r){return !r.hidden&&r.offsetParent}).slice(0,12);if(!R.length)return T('现在没有符合条件的卡。','No card matches right now.');
   return {file:T('信用卡净价值','card-value'),title:x(h),sub:T('第一年净价值：开卡奖励加报销，减去年费。','First-year value: bonus plus credits, minus the annual fee.')+(live?T('每月能刷 ',' Monthly spending: ')+x(Z.$('spendv'))+T('。','.'):''),legend:[[T('开卡奖励','Bonus'),BO],[T('报销','Credits'),CR],[T('年费','Annual fee'),FE]],
    plot:function(w,wide){var S=ZShare.text,B=ZShare.rect,L=wide?270:0,V=wide?90:0,W=w-L-V,H=wide?42:52,o='';R.forEach(function(r,i){var y=i*H,v=r.querySelector('.vb'),bw=pct(v,'--b')*W,cw=pct(v,'--c')*W,fw=pct(v,'--f')*W,by=wide?y+8:y+24;
     o+=S(0,wide?y+23:y+15,(i+1)+'  '+x(r.querySelector('b')),wide?15:13.5,700,'#f0f1ff')+S(w,wide?y+23:y+15,x(r.querySelector('.v b')),wide?17:14.5,800,'#f0f1ff','end')+B(L,by,cw,14,CR,2)+B(L+cw,by,bw,14,BO,2)+B(L,by+16,fw,4,FE,1)});return {h:R.length*H-(wide?6:4),html:o}}}});
  if(live){var c=Z.$('cnt');Z.row(c,b)}else Z.row(h,b)});
 all('ol.sc').forEach(function(l){if(!l.querySelector('.br i'))return;var h=l.previousElementSibling;while(h&&!/^H[1-4]$/.test(h.tagName))h=h.previousElementSibling;if(!h)return;var mark=!!l.querySelector('.br u');
  var d=document.createElement('div');d.style.marginTop='18px';l.before(d);
  d.appendChild(Z.share(x(h),function(){var R=all('li',l),lg=l.parentNode.querySelector('.lg');return {file:T('点数价值','point-values'),title:x(h),sub:T('单位是美分。',' In US cents.').trim()+(mark?T('竖线是只换现金时的价值。',' The line is the value as plain cash.'):''),
   plot:function(w,wide){var m=ZShare.rows(w,R.map(function(r){var b=r.querySelector('b');return {n:own(b),v:parseFloat(r.querySelector('.br i').style.width)/100||0,t:x(r.querySelector('.n'))}}),wide,{lab:270,val:80});
    if(mark)R.forEach(function(r,i){var u=r.querySelector('.br u');if(!u)return;var q=parseFloat(u.style.left)/100;m.html+=wide?ZShare.rect(270+(w-350)*q-1,i*36+2,2,24,CR):ZShare.rect(w*q-1,i*48+18,2,18,CR)});return m}}}))})})();
})();
