/* The gold sub-pages (scripts/gold_more.py). btc.js calls GOLD with its chart helpers before it adds the share buttons. */
window.GOLD=function(B){var Z=window.Z,$=Z.$,T=Z.T,A=B.A,V=B.V,S=B.S,SH=B.SH,MD='#b3b6da',C6=['#e9cb62','#7cd6f0','#e08bc6','#a684e6','#8fd19e','#f2a26b'];
function m2t(k){return Date.UTC(+k.slice(0,4),+k.slice(5,7)-1,15)}
function mon(k){return T(k.slice(0,4)+' 年 '+(+k.slice(5,7))+' 月',new Date(m2t(k)).toLocaleDateString('en-US',{month:'short',year:'numeric',timeZone:'UTC'}))}
function n0(v){return Z.fmt(v,0)}
function sg(v,d){return (v>0?'+':v<0?'−':'')+Z.fmt(Math.abs(v),d||0)}
function pk(v){return v<0?'−'+Math.abs(v):String(v)}
function rows(L,o){return {plot:function(w,wide){return ZShare.rows(w,L,wide,o||{val:110,lab:200})}}}
/* two charts, one above the other, in a share picture */
function two(a,ta,b,tb){return function(w,wide){var h=wide?190:170,t=ZShare.text,o1=Object.assign({},a(),{dy:22}),y=h+44,o2=Object.assign({},b(),{dy:y+22});return {h:y+22+h,cls:'sp',html:t(0,13,ta,13,700,'#f0f1ff')+B.plot(o1,w,h).html+t(0,y+13,tb,13,700,'#f0f1ff')+B.plot(o2,w,h).html}}}
function one(get){return {plot:B.pp(get)}}
var ds=[];function live(e,f){var lt=!!e.closest('.light');ds.push(B.live(e,function(){var o=f();if(lt)o.s.forEach(function(q){if(q.c===A)q.c='#9a7414'});return o}))}function redraw(){ds.forEach(function(f){f()})}
function dv(L,mx){return function(w,wide){return ZShare.rows(w,L.map(function(r){return {n:r[0],v:Math.max(.006,Math.abs(r[1])/mx),t:r[2],c:r[1]<0?V:A,u:r[3],uc:MD}}),wide,{val:200,lab:220})}}

/* ---- central banks */
if(D.cn)(function(){var M=D.cn.m,t=D.cn.t,x=M.map(m2t),add=t.map(function(v,i){return i?+(v-t[i-1]).toFixed(1):null}),
 a=function(){return {x:x,lo:0,f:n0,s:[{n:T('增持','Added'),c:A,y:add,bars:1,last:false}],tip:function(i){return add[i]==null?'':mon(M[i])+'<br>'+T('增持 ','Added ')+'<b>'+add[i].toFixed(1)+'</b> '+T('吨','t')}}},
 b=function(){return {x:x,f:n0,s:[{n:T('持有','Held'),c:A,y:t,fill:1}],tip:function(i){return mon(M[i])+'<br><b>'+n0(t[i])+'</b> '+T('吨','t')}}};
 live($('cna'),a);live($('cnt'),b);SH.cn=function(){return {num:[n0(t[t.length-1]),T('吨','tonnes'),MD,mon(M[M.length-1])+T('底',' end')],plot:two(a,T('每月增持，吨','Added each month, tonnes'),b,T('总持有量，吨','Total held, tonnes'))}};
 var C=D.cc,cx0=C.m.map(m2t),cc=function(){return {x:cx0,lo:0,f:n0,s:[{n:T('金价','Gold price'),c:S,y:C.g}].concat(C.y?[{n:T('近一年买入成本','Past year\'s purchases'),c:C6[2],y:C.y}]:[],[{n:T('全部平均成本','Average of all'),c:A,y:C.a}]),tip:function(i){return mon(C.m[i])+'<br>'+T('金价 ','Gold ')+'<b>¥'+n0(C.g[i])+'</b><br>'+(C.y&&C.y[i]!=null?T('近一年买入 ','Past year\'s purchases ')+'<b>¥'+n0(C.y[i])+'</b><br>':'')+T('全部平均 ','Average of all ')+'<b>¥'+n0(C.a[i])+'</b>'}}};
 B.lgd($('ccl'),cc());live($('ccs'),cc);SH.cost=function(){var e=C.a.length-1,q=C.y&&C.y[e],z=C.now;return {num:[T('','¥')+n0(q||C.a[e]),T('元/克','a gram'),MD,(q?T('近一年买入成本；','Paid over the past year; '):'')+T('现在金价 '+n0(z)+' 元','gold is ¥'+n0(z)+' now')+(q?T('，全部平均 '+n0(C.a[e])+' 元',', average of all ¥'+n0(C.a[e])):'')],legend:B.leg(cc()),plot:B.pp(cc)}};
 SH.paid=function(){var mx=Math.max(D.usd,D.pd[0][1]);return Object.assign(rows(D.pd.map(function(r){return {n:r[0],s:n0(r[2])+T(' 吨',' t'),v:r[1]/mx,t:'$'+n0(r[1]),c:r[1]>D.usd?V:A,u:sg((D.usd/r[1]-1)*100)+'%',uc:MD}}),{val:140,lab:230}),{sub:T('估算的买入均价，美元/盎司；后面是现价高出多少。现价 $','Estimated average price paid per ounce, and how far gold is above it. Gold now $')+n0(D.usd)})};
 var L=D.cb,k='u',s='5',open=0,ix={1:5,5:6,10:7,0:8},sn={1:T('近 1 年','1 year'),5:T('近 5 年','5 years'),10:T('近 10 年','10 years'),0:T('2000 年以来','Since 2000')},on=D.on.slice();
 function list(){var j=ix[s],q=L.filter(function(r){return k==='h'||r[j]!=null&&(k==='u'?r[j]>=1:r[j]<=-1)});return q.sort(function(p,r){return k==='h'?r[2]-p[2]:k==='u'?r[j]-p[j]:p[j]-r[j]})}
 function val(r){return k==='h'?r[2]:r[ix[s]]}
 function line(r){var c=r[ix[s]];return k==='h'?T('占储备 ','')+r[3].toFixed(0)+'%'+T('',' of reserves')+(c==null?'':' · '+sn[s]+' '+sg(c)):T('现有 ','holds ')+n0(r[2])+T(' 吨',' t')+' · '+T('占储备 ','')+r[3].toFixed(0)+'%'+T('',' of reserves')}
 function draw(){var q=list(),n=open?q.length:12,mx=q.length?Math.abs(val(q[0])):1;$('cbl').innerHTML=q.slice(0,n).map(function(r,i){var v=val(r);return '<div data-k="'+r[0]+'"'+(on.indexOf(r[0])>=0?' class="on"':'')+'><em>'+(i+1)+'</em><span><b>'+r[1]+'</b><small>'+line(r)+'</small></span><i class="br"><u class="'+(k==='d'?'q':'p')+'" style="width:'+Math.max(.6,Math.abs(v)/mx*100).toFixed(1)+'%"></u></i><b>'+(k==='h'?n0(v):sg(v))+T(' 吨',' t')+'</b></div>'}).join('')||'<p>'+T('这段时间没有国家明显减持。','No country sold a meaningful amount.')+'</p>';
  $('cbm').hidden=q.length<=12;$('cbm').textContent=open?T('收起','Show fewer'):T('显示全部 '+q.length+' 个','Show all '+q.length)}
 Z.seg($('cbk'),function(v){k=v;open=0;draw()});Z.seg($('cbs'),function(v){s=v;open=0;draw()});$('cbm').onclick=function(){open=!open;draw()};
 SH.cb=function(){var q=list().slice(0,10),mx=q.length?Math.abs(val(q[0])):1;if(!q.length)return T('这段时间没有数据。','Nothing to show.');return Object.assign(rows(q.map(function(r){return {n:r[1],s:line(r),v:Math.abs(val(r))/mx,t:(k==='h'?n0(val(r)):sg(val(r)))+T(' 吨',' t'),c:k==='d'?V:A}}),{val:120,lab:230}),{title:k==='h'?T('各国央行黄金储备排名','Gold reserves by country'):sn[s]+T(k==='u'?'买黄金最多的央行':'卖黄金最多的央行',k==='u'?': the biggest central bank buyers':': the biggest central bank sellers'),sub:T('截至 '+D.cy[D.cy.length-1]+' 年底','To the end of '+D.cy[D.cy.length-1])})};
 var nm={};L.forEach(function(r){nm[r[0]]=r[1]});var cx=D.cy.map(function(y){return Date.UTC(y,11,31)}),slot=on.slice();while(slot.length<6)slot.push(null);
 function cmp(){return {x:cx,lo:0,f:n0,s:slot.map(function(q,i){return q&&{n:nm[q],c:C6[i],y:D.cs[q]}}).filter(Boolean),tip:function(i){return D.cy[i]+T(' 年底',' year end')+slot.map(function(q,j){return !q||D.cs[q][i]==null?'':'<br><i style="display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px;background:'+C6[j]+'"></i>'+nm[q]+' <b>'+n0(D.cs[q][i])+'</b>'}).join('')}}}
 var pool=L.slice(0,24).map(function(r){return r[0]});D.on.forEach(function(q){if(pool.indexOf(q)<0)pool.push(q)});
 function chips(){$('cmk').innerHTML=pool.map(function(q){var j=slot.indexOf(q);return '<button type="button" data-k="'+q+'" aria-pressed="'+(j>=0)+'"><i style="background:'+(j>=0?C6[j]:'var(--rule)')+'"></i>'+nm[q]+'</button>'}).join('')}
 function flip(q){var j=slot.indexOf(q);if(j>=0){if(slot.filter(Boolean).length>1)slot[j]=null}else{if(pool.indexOf(q)<0)pool.push(q);j=slot.indexOf(null);if(j<0)j=5;slot[j]=q}on=slot.filter(Boolean);chips();redraw();draw()}
 $('cmk').onclick=function(e){var b=e.target.closest('button');if(b)flip(b.dataset.k)};$('cbl').onclick=function(e){var b=e.target.closest('[data-k]');if(b)flip(b.dataset.k)};
 live($('cmp'),cmp);chips();draw();SH.cmp=function(){return {title:T('各国央行黄金储备，吨','Central bank gold, tonnes'),legend:B.leg(cmp()),plot:B.pp(cmp)}};
 SH.shr=function(){return rows(D.shr.map(function(r){return {n:r[0],v:r[1]/100,t:r[1].toFixed(0)+'%',c:A}}),{val:70,lab:130})};
 SH.us=function(){var mx=Math.max.apply(0,D.us.map(function(r){return r[1]}));return rows(D.us.slice().sort(function(p,q){return q[1]-p[1]}).map(function(r){return {n:r[0],v:r[1]/mx,t:n0(r[1])+T(' 吨',' t'),c:A}}),{val:110,lab:250})}})();

/* ---- history */
if(D.rl)(function(){var M=D.rl.m,x=M.map(m2t),from='1971-01';function get(){var i=0;while(M[i]<from)i++;return {x:x.slice(i),log:1,f:function(v){return '$'+n0(v)},s:[{n:T('扣掉通胀，今天的美元','After inflation, today\'s dollars'),c:A,y:D.rl.r.slice(i)},{n:T('当时的价格','Price at the time'),c:S,y:D.rl.n.slice(i)}],tip:function(j){j+=i;return mon(M[j])+'<br>'+T('当时 ','Then ')+'<b>$'+n0(D.rl.n[j])+'</b><br>'+T('折成今天 ','In today\'s dollars ')+'<b>$'+n0(D.rl.r[j])+'</b>'}}}
 B.lgd($('rll'),get());live($('rl'),get);Z.seg($('rls'),function(v){from=v;redraw()});SH.rl=function(){return {legend:B.leg(get()),plot:B.pp(get)}};
 SH.sw=function(){var mx=Math.max.apply(0,D.sw.map(function(r){return Math.abs(Math.log(1+r[1]/100))}));return rows(D.sw.map(function(r){return {n:r[0],s:r[2],v:Math.abs(Math.log(1+r[1]/100))/mx,t:sg(r[1])+'%',c:r[1]>0?A:V}}),{val:90,lab:250})};
 SH.dec=function(){return {plot:function(w,wide){var t=ZShare.text,r=ZShare.rect,Q=D.dec,o='',L=wide?90:0,ch=wide?40:34,cw=(w-(wide?90:78))/3;Q.n.forEach(function(n,j){o+=t((wide?90:78)+(j+.5)*cw,13,n,13,700,'#f0f1ff','middle')});Q.c.forEach(function(c,i){var y=22+i*ch;o+=t(0,y+ch/2+4,c,wide?14:12,700,'#f0f1ff');Q.v.forEach(function(v,j){o+=r((wide?90:78)+j*cw+1.5,y+1.5,cw-3,ch-3,j===2?'#32355f':Z.tone(v[i],300),2)+t((wide?90:78)+(j+.5)*cw,y+ch/2+5,sg(v[i])+'%',14,700,'#fff','middle')})});return {h:22+Q.c.length*ch,html:o}}}};
 SH.rec=function(){var mx=Math.max.apply(0,D.rc.map(function(r){return Math.max(Math.abs(r[1]),Math.abs(r[2]))})),R=[];D.rc.forEach(function(r){R.push({head:r[0]});[[T('黄金','Gold'),r[1],A],[T('标普500','S&P 500'),r[2],MD]].forEach(function(q){R.push({n:q[0],v:Math.max(.005,Math.abs(q[1])/mx),t:sg(q[1])+'%',c:q[2]})})});return {plot:function(w,wide){return ZShare.rows(w,R,wide,{val:80,lab:110})}}};
 SH.inf=function(){var mx=Math.max.apply(0,D.inf.map(function(r){return Math.abs(r[1])}));return rows(D.inf.map(function(r){return {n:T('物价涨 ','Prices up ')+r[0],s:T('跑赢物价的比例 ','Beat prices ')+r[2]+'%'+T('',' of the time'),v:Math.max(.01,Math.abs(r[1])/mx),t:sg(r[1])+'%',c:r[1]<0?V:A}}),{val:80,lab:240})};
 var gx=D.sgr.m.map(m2t),g=function(){return {x:gx,f:function(v){return v.toFixed(1)},s:[{n:T('标普500 / 金价','S&P 500 / gold'),c:A,y:D.sgr.v,fill:1}],tip:function(i){return mon(D.sgr.m[i])+'<br><b>'+D.sgr.v[i].toFixed(2)+'</b> '+T('盎司','ounces')}}};live($('sgr'),g);SH.sg=function(){return one(g)}})();

/* ---- futures positions */
if(D.ct)(function(){var x=D.ct.d.map(B.ts),n=520,u=T(1e4,1e3),un=T(' 万张','k contracts');function cut(a){return a.slice(-n)}
 function tip(i){i+=x.length-Math.min(n,x.length);return B.day(x[i])+'<br>'+T('净多单 ','Net long ')+'<b>'+sg(D.ct.n[i]/u,T(1,0))+un+'</b><br>'+T('占总持仓 ','Of open interest ')+'<b>'+pk(D.ct.p[i])+'%</b><br>'+T('金价 ','Gold ')+'<b>'+(D.ct.g[i]?'$'+n0(D.ct.g[i]):'—')+'</b>'}
 var a=function(){return {x:cut(x),f:function(v){return (v<0?'−':'')+Math.abs(v).toFixed(T(1,0))},s:[{n:'n',c:A,y:cut(D.ct.n).map(function(v){return v/u}),fill:1,base:0}],tip:tip}},b=function(){return {x:cut(x),f:function(v){return '$'+n0(v)},s:[{n:'g',c:S,y:cut(D.ct.g)}],tip:tip}};
 live($('ctn'),a);live($('ctg'),b);Z.seg($('cts'),function(v){n=+v;redraw()});
 SH.cot=function(){return {num:[sg(D.ct.n[x.length-1]/u,T(1,0)),un,MD,B.day(x[x.length-1])+T('，比历史上 '+D.rk+'% 的时候高',', above '+D.rk+'% of readings')],plot:two(a,T('投机资金净多单，万张','Money managers net long, thousand contracts'),b,T('金价，美元/盎司','Gold, $ an ounce'))}};
 SH.who=function(){var mx=Math.max.apply(0,D.who.map(function(r){return Math.abs(r[1])}));return {sub:T('净仓位，后面是比上周的变化。紫色是净做空。','Net position, then the change on the week. Violet is net short.'),plot:dv(D.who.map(function(r){return [r[0],r[1],sg(r[1]/u,T(1,0))+T(' 万','k'),sg(r[2]/u,T(1,0))]}),mx)}};
 SH.aft=function(){var mx=Math.max.apply(0,D.aft.map(function(r){return Math.abs(r[1])}));return Object.assign(rows(D.aft.map(function(r){return {n:r[0]+(r[3]?T('（现在）',' (now)'):''),s:T('一年后上涨的比例 ','Up after a year ')+r[2]+'%',v:Math.max(.01,Math.abs(r[1])/mx),t:sg(r[1])+'%',c:r[3]?A:V}}),{val:80,lab:240}),{sub:T('一年后金价涨跌的中位数，2006 年以来每周数据','Median move in gold a year later, weekly since 2006')})}})();

/* ---- miners */
if(D.mra)(function(){var tb=$('mt').tBodies[0],R=[].slice.call(tb.rows),g='a',key='cap',dir=-1,H=[].slice.call($('mt').querySelectorAll('th[data-k]'));
 function v(tr,k){var c=tr.cells[1+H.findIndex(function(h){return h.dataset.k===k})].dataset.v;return c===''?null:+c}
 function draw(){R.sort(function(p,q){var a=v(p,key),b=v(q,key);return a==null?1:b==null?-1:(a-b)*dir}).forEach(function(tr){tr.hidden=g!=='a'&&tr.dataset.g!==g;tb.appendChild(tr)});H.forEach(function(h){h.setAttribute('aria-sort',h.dataset.k===key?dir<0?'descending':'ascending':'none')})}
 Z.seg($('mg'),function(q){g=q;draw()});H.forEach(function(h){h.onclick=function(){if(key===h.dataset.k)dir=-dir;else{key=h.dataset.k;dir=key==='p'||key==='pe'?1:-1}draw()}});draw();
 SH.mt=function(){var k=key==='p'?'y':key,j=1+H.findIndex(function(h){return h.dataset.k===k}),Q=R.filter(function(tr){return !tr.hidden&&v(tr,k)!=null}).slice(0,12),mx=Math.max.apply(0,Q.map(function(tr){return Math.abs(v(tr,k))}))||1,hn=H[j-1].textContent;
  return Object.assign(rows(Q.map(function(tr){var q=v(tr,k);return {n:tr.cells[0].querySelector('b').textContent,v:Math.max(.006,Math.abs(q)/mx),t:tr.cells[j].textContent,c:q<0?V:A,u:k==='y'?null:tr.cells[2].textContent,uc:MD}}),{val:k==='y'?90:180,lab:180}),{title:T('黄金公司：','Gold companies: ')+hn,sub:k==='y'?'':T('右边是今年涨跌','Right: this year')})};
 var x=D.mra.d.map(B.ts),m=function(){return {x:x,f:n0,marks:[[100,T('起点 = 100','Start = 100')]],s:[{n:'GDX',c:A,y:D.mra.v}],tip:function(i){return B.day(x[i])+'<br><b>'+D.mra.v[i].toFixed(0)+'</b>'}}};live($('mra'),m);SH.rat=function(){return one(m)};
 function lev(){var d=+$('lvr').value;return D.lv.map(function(r){return {n:r[0],o:r[1],c:d/r[1]*100,r:r[2]}})}
 function lv(){var d=+$('lvr').value,L=lev(),mx=Math.max(20,30/D.lv[0][1]*100);$('lvv').textContent=sg(d)+'%';$('lvl').innerHTML=L.map(function(r){return '<div><span><b>'+r.n+'</b><small>'+T('利润率 ','margin ')+r.o.toFixed(0)+'%'+(r.r?T(' · 特许权',' · royalty'):'')+'</small></span><i class="dv"><u class="'+(r.c<0?'q':'p')+'" style="width:'+(Math.abs(r.c)/mx*50).toFixed(1)+'%"></u></i><b>'+sg(r.c)+'%</b></div>'}).join('')}
 $('lvr').oninput=lv;lv();SH.lev=function(){var d=+$('lvr').value,L=lev(),mx=Math.max.apply(0,L.map(function(r){return Math.abs(r.c)}))||1;return Object.assign(rows(L.map(function(r){return {n:r.n,s:T('利润率 ','margin ')+r.o.toFixed(0)+'%',v:Math.max(.006,Math.abs(r.c)/mx),t:sg(r.c)+'%',c:r.c<0?V:A}}),{val:90,lab:190}),{title:T('金价'+(d<0?'跌 ':'涨 ')+Math.abs(d)+'%，矿商利润变多少','If gold '+(d<0?'falls ':'rises ')+Math.abs(d)+'%, what happens to profits'),sub:T('假设产量和成本不变','Assuming output and costs stay the same')})};
 var gk='o';function geo(){return D.geo.map(function(r){return [r[0],gk==='o'?r[1]:gk==='r'?r[2]:r[2]/r[1]]}).sort(function(p,q){return q[1]-p[1]})}function gt(v){return n0(v)+(gk==='y'?T(' 年',' yrs'):T(' 吨',' t'))}
 function gd(){var L=geo(),mx=L[0][1];$('gl').innerHTML=L.map(function(r){return '<div><span><b>'+r[0]+'</b></span><i class="br"><u class="p" style="width:'+(r[1]/mx*100).toFixed(1)+'%"></u></i><b>'+gt(r[1])+'</b></div>'}).join('')}
 Z.seg($('gk'),function(q){gk=q;gd()});gd();SH.geo=function(){var L=geo(),mx=L[0][1];return Object.assign(rows(L.map(function(r){return {n:r[0],v:r[1]/mx,t:gt(r[1]),c:A}}),{val:110,lab:140}),{sub:gk==='o'?T('2025 年产量，估计数','Mined in 2025, estimates'):gk==='r'?T('已探明储量','Reserves'):T('储量除以年产量','Reserves divided by yearly output')})};
 SH.use=function(){var mx=D.use[0][1];return rows(D.use.map(function(r){return {n:r[0],v:r[1]/mx,t:r[1]+'%',c:r[2]}}),{val:60,lab:200})}})();

/* ---- converter */
if(D.cv)(function(){var Q=D.cv,cur=[[T('人民币','Yuan'),'¥',Q.cny],[T('美元','US dollars'),'$',1],[T('港元','HK dollars'),'HK$',Q.hkd]];if(!Z.zh)cur=[cur[1],cur[0],cur[2]];
 function g(){return Q.usd/Q.oz}function mny(v,s){return s+Z.fmt(v,v<1e3?1:0)}
 function val(){var n=parseFloat($('cvn').value);n=isFinite(n)&&n>0?n:0;return {n:n,w:n*+$('cvu').value*+$('cvf').value}}
 function calc(){var q=val();$('cvr').innerHTML=cur.map(function(c,i){return '<div><small>'+c[0]+'</small><b class="n">'+mny(q.w*g()*c[2],c[1])+'</b></div>'}).join('')+'<p>'+T('含纯金 ','Pure gold: ')+Z.fmt(q.w,2)+T(' 克',' grams')+'</p>'}
 var per=T(Q.cny,1),sy=T('¥','$'),M=[].slice.call(document.querySelectorAll('.be [data-i]'));
 function num(e){var v=parseFloat(e.value);return isFinite(v)&&v>=0?v:0}
 function be(tr){var p=g()*per,i=tr.querySelectorAll('input'),a=num(i[0]),b=num(i[1]);return {n:tr.querySelector('b').textContent,up:(a+b)/p*100,ls:(a+b)/(p+a)*1e4}}
 function beat(){M.forEach(function(tr){var r=be(tr);tr.querySelector('strong').textContent='+'+r.up.toFixed(1)+'%';tr.querySelector('em').textContent=sy+n0(r.ls)})}
 var W=[[T('1 克','1 gram'),1],[T('5 克','5 grams'),5],[T('10 克','10 grams'),10],[T('20 克','20 grams'),20],[T('1 盎司（31.1 克）','1 ounce (31.1 g)'),Q.oz],[T('1 香港两（37.4 克）','1 HK tael (37.4 g)'),37.429],[T('50 克','50 grams'),50],[T('100 克','100 grams'),100],[T('1 公斤','1 kilogram'),1000]];
 function wt(){$('wt').tHead.rows[0].innerHTML='<th>'+T('重量','Weight')+'</th>'+cur.map(function(c){return '<th>'+c[0]+'</th>'}).join('');$('wt').tBodies[0].innerHTML=W.map(function(w){return '<tr><td><b>'+w[0]+'</b></td>'+cur.map(function(c){return '<td>'+mny(w[1]*.9999*g()*c[2],c[1])+'</td>'}).join('')+'</tr>'}).join('')}
 function all(){calc();beat();wt();$('cvg').textContent=sy+Z.fmt(g()*per,1);$('cvo').textContent='$'+n0(Q.usd)}
 ['cvn','cvu','cvf'].forEach(function(i){$(i).oninput=calc});M.forEach(function(tr){tr.oninput=beat});all();
 fetch('https://api.gold-api.com/price/XAU',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){var p=+j.price;if(p>Q.usd*.7&&p<Q.usd*1.4){Q.usd=p;all();$('cvw').textContent=T('最新现货价','latest spot price')}}).catch(function(){});
 function lab(i){var s=$(i);return s.options[s.selectedIndex].textContent}
 SH.cv=function(){var q=val();return Object.assign(rows(cur.map(function(c){return {n:c[0],v:1,t:mny(q.w*g()*c[2],c[1]),c:A}}),{val:150,lab:130}),{title:T(q.n+' '+lab('cvu')+lab('cvf')+(lab('cvu').length>3?'':' ')+'值多少钱',q.n+' '+lab('cvu')+' of '+lab('cvf')+' gold'),sub:T('金价 $','Gold at $')+n0(Q.usd)+T(' 一盎司，只算金子本身',' an ounce, metal only')})};
 SH.be=function(){var L=M.map(be),mx=Math.max.apply(0,L.map(function(r){return r.up}))||1;return Object.assign(rows(L.map(function(r){return {n:r.n,s:T('现在卖，每 1 万元亏 ','Sold today, lost per $10,000: ')+sy+n0(r.ls),v:r.up/mx,t:'+'+r.up.toFixed(1)+'%',c:A}}),{val:100,lab:270}),{sub:T('金价要涨多少才回本，按我填的报价算','How far gold must rise, on the quotes entered')})};
 SH.wt=function(){var c=cur[0],d=cur[1];return Object.assign(rows(W.map(function(w){return {n:w[0],v:Math.max(.004,w[1]/1000),t:mny(w[1]*.9999*g()*c[2],c[1]),u:null,c:A}}),{val:130,lab:190}),{sub:T('金价 $','Gold at $')+n0(Q.usd)+T(' 一盎司，足金，不含工费',' an ounce, 24K, metal only')})};
 var x=D.pw.map(function(r){return Date.UTC(+r[0],6,1)}),y=D.pw.map(function(r){return r[1]}),p=function(){return {x:x,lo:0,f:function(v){return v.toFixed(v<20?1:0)},s:[{n:T('克','Grams'),c:A,y:y,fill:1}],tip:function(i){return D.pw[i][0]+T(' 年','')+'<br><b>'+y[i].toFixed(1)+'</b> '+T('克','grams')}}};live($('pw'),p);SH.pw=function(){return one(p)}})();
};
