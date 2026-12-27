/* The commodities section (scripts/gen_industry_commodities.py): the board of tiles, the ranking by year and the
   converters. Plain charts are data drawn by plot.js. */
(function(P){var $=Z.$,T=Z.T;
function pc(v){return Z.pc(v,Math.abs(v)<10?1:0)}
if($('bd'))(function(){var K=Object.keys(D.per),F={w1:6,m1:14,ytd:50,y1:50,y5:120,y10:220},v='ytd';
 function go(){var i=K.indexOf(v);[].forEach.call(document.querySelectorAll('#bd a'),function(a){var x=D.b[a.dataset.k][i];a.style.backgroundColor=Z.tone(x,F[v]);a.querySelector('b').textContent=pc(x)})}
 Z.seg($('per'),function(x){v=x;go()});go();
 P.SH.board=function(){var i=K.indexOf(v);return {sub:T('大宗商品期货涨跌，','Change in commodity futures, ')+(Z.zh?D.per[v]:D.per[v].toLowerCase()),plot:function(w,wide){var n=wide?6:4,g=2,h='',y=0,W=(w-g*(n-1))/n,H=wide?46:50;
  D.g.forEach(function(q){h+=ZShare.text(0,y+12,q[0],12,500,'#b3b6da');y+=19;var L=q[1].slice().sort(function(a,b){return D.b[b][i]-D.b[a][i]});L.forEach(function(k,j){var X=(j%n)*(W+g),Y=y+Math.floor(j/n)*(H+g),x=D.b[k][i];h+=ZShare.rect(X,Y,W,H,Z.tone(x,F[v]),1.5)+ZShare.text(X+W/2,Y+H*.42,D.n[k],Math.min(13,W/Math.max(4,D.n[k].length*(Z.zh?1.15:.62))),600,'#fff','middle')+ZShare.text(X+W/2,Y+H*.8,pc(x),13,700,'#fff','middle')});y+=Math.ceil(L.length/n)*(H+g)+9});return {h:y-9,html:h}}}}})();
if($('qt'))(function(){var el=$('qt'),on=null,h='';
 D.q.forEach(function(c){h+='<div><h4>'+c[0]+'</h4>'+c[1].map(function(r){return '<button type="button" data-k="'+r[0]+'" style="background:'+Z.tone(r[1],55)+'"><span>'+D.n[r[0]]+'</span><i>'+Z.pc(r[1],0)+'</i></button>'}).join('')+'</div>'});el.innerHTML=h;
 el.onclick=function(e){var b=e.target.closest('button');if(!b)return;on=on===b.dataset.k?null:b.dataset.k;el.classList.toggle('pick',!!on);[].forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x.dataset.k===on)})};
 el.parentNode.scrollLeft=1e5;
 P.SH.quilt=function(){return {sub:T('每年的涨跌，从高到低排','Change in each year, best at the top')+(on?T('；高亮的是','; highlighted: ')+D.n[on]:''),plot:function(w,wide){var Q=wide?D.q:D.q.slice(-5),n=Q.length,W=(w-2*(n-1))/n,H=wide?21:25,o='',R=0;Q.forEach(function(c,i){var X=i*(W+2);o+=ZShare.text(X+W/2,12,c[0],12,700,'#f0f1ff','middle');R=Math.max(R,c[1].length);c[1].forEach(function(r,j){var Y=19+j*(H+1.5),hot=!on||on===r[0],nm=D.n[r[0]],f=Math.min(11,(W-(wide?30:32))/(nm.length*(Z.zh?1:.56)));o+=ZShare.rect(X,Y,W,H,hot?Z.tone(r[1],55):'#23264d',1)+ZShare.text(X+4,Y+H*.66,nm,f.toFixed(1),500,hot?'#fff':'#7a7ea8')+ZShare.text(X+W-3,Y+H*.66,Z.pc(r[1],0),wide?9:10,600,hot?'#fff':'#7a7ea8','end')})});return {h:19+R*(H+1.5),html:o}}}}})();
if($('ct'))(function(){var p=$('cp'),q=$('cq'),x=$('cx');function n(e){return parseFloat(e.value.replace(/[,，]/g,''))||0}
 function f(v){var a=Math.abs(v);return Z.fmt(v,a>=1000?0:a>=1?2:a>=.01?3:5)}
 function rows(){return [].map.call(document.querySelectorAll('#ct tbody tr'),function(r){return [r,n(p)*n(q)*r.dataset.f]})}
 function go(){rows().forEach(function(r){var c=r[0].children;c[1].textContent='$'+f(r[1]);c[2].textContent='¥'+f(r[1]*n(x))})}
 [p,q,x].forEach(function(e){e.oninput=go});go();
 P.SH.conv=function(){return {sub:T('价格 ','At $')+p.value+T(' 美元，数量 ',', quantity ')+q.value+T('，汇率 ',', at ')+x.value+T('',' yuan to the dollar'),plot:function(w,wide){var y=0,h='',H=wide?30:38;h+=ZShare.text(w*.76,12,T('美元','Dollars'),12,500,'#b3b6da','end')+ZShare.text(w,12,T('人民币','Yuan'),12,500,'#b3b6da','end');y=20;rows().slice(0,wide?10:12).forEach(function(r){h+=ZShare.rect(0,y,w,.8,'#2b2e58',0)+ZShare.text(0,y+H*.64,r[0].children[0].textContent,Math.min(13,w*.56/(r[0].children[0].textContent.length*(Z.zh?.9:.54))).toFixed(1),500,'#f0f1ff')+ZShare.text(w*.76,y+H*.64,'$'+f(r[1]),13,600,'#f2b56b','end')+ZShare.text(w,y+H*.64,'¥'+f(r[1]*n(x)),13,600,'#f0f1ff','end');y+=H});return {h:y,html:h}}}}})();
P.wire()})(Z.P);
