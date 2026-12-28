/* The rare earths section (scripts/gen_industry_rare_earths.py): the board of 17 elements, America's price floor and the
   magnet calculator. Plain charts are data drawn by plot.js. */
(function(P){var $=Z.$,T=Z.T;
function num(e){return Math.max(0,parseFloat(e.value.replace(/[,，]/g,''))||0)}
function us(v){return '$'+Z.fmt(v,v>=20?0:v<10?2:1)}
function bar(id,L){var m=Math.max.apply(0,L.map(function(r){return r[1]}))||1;$(id).innerHTML=L.map(function(r){return '<div><span>'+r[0]+'</span><i style="width:'+Math.max(.4,r[1]/m*100)+'%;background:var(--c'+r[3]+')"></i><b>'+r[2]+'</b></div>'}).join('')}
function pic(L,o){var m=Math.max.apply(0,L.map(function(r){return r[1]}))||1;return function(w,wide){return ZShare.rows(w,L.map(function(r){return {n:r[0],s:'',v:r[1]/m,t:r[2],c:P.col[r[3]]}}),wide,o)}}

/* the board: coloured by control, price or use; a pick shows below and in the address */
if($('eb'))(function(){var el=$('eb'),B=[].slice.call(el.children),E={},v='c',cur,K=$('ek').innerHTML;D.el.forEach(function(e){E[e.s]=e});
 function last(e){return e.p.length?e.p[e.p.length-1]:null}
 function mix(q){var a=[35,38,77],b=[166,132,230];return 'rgb('+a.map(function(x,i){return Math.round(x+(b[i]-x)*q)}).join()+')'}
 function tone(e){var p=last(e);if(v==='p')return p==null?['#1c1f42','#8d91bd']:(function(q){return [mix(q),q>.55?'#0c0d20':'#f0f1ff']})(Math.max(0,Math.min(1,Math.log(p)/Math.log(1000))));
  if(v==='m')return e.m?['#7cd6f0','#06222c']:['#1c1f42','#8d91bd'];return e.c==='a'?['#f2b56b','#231503']:e.c==='o'?['#2a2347','#f2b56b']:['#1c1f42','#b3b6da']}
 function sub(e){var p=last(e);return v==='p'?(p==null?'—':us(p)):e.n}
 function paint(){el.classList.toggle('off',v!=='c');B.forEach(function(b){var e=E[b.dataset.s],t=tone(e);b.style.background=t[0];b.style.color=t[1];b.lastChild.textContent=sub(e)});
  $('ek').innerHTML=v==='c'?K:'<p class="ek">'+(v==='p'?'<span><i class="r"></i>'+T('2025 年均价，美元/公斤，越亮越贵','2025 average, dollars a kilogram; brighter is dearer')+'</span>':'<span><i style="background:#7cd6f0;box-shadow:none"></i>'+T('做磁铁用','Used in magnets')+'</span><span><i></i>'+T('其他用途','Other uses')+'</span>')+'</p>'}
 function show(s,own){var e=E[s],p=last(e);cur=s;B.forEach(function(b){b.classList.toggle('cur',b.dataset.s===s);b.setAttribute('aria-pressed',b.dataset.s===s)});
  var m=Math.max.apply(0,e.p),full=e.p.length&&e.p[0]!=null;
  $('ed').innerHTML='<h3>'+e.n+' '+e.s+'<small>'+T('第 '+e.z+' 号 · ','No. '+e.z+' · ')+e.g+'</small><em class="ct x'+(e.c||'n')+'">'+e.cc+'</em></h3><div><p><b>'+e.u+'</b></p><p>'+e.t+'</p></div><div class="pv">'+(p==null?'<small>'+T('没有公开的市场价','No published price')+'</small>':'<b>'+us(p)+'</b><small>'+T('每公斤氧化物，2025 年平均','a kilogram of oxide, 2025 average')+'</small>'+(full?'<div class="yrs">'+e.p.map(function(x,i){return '<i style="height:'+x/m*100+'%" title="'+(2021+i)+' '+us(x)+'"></i>'}).join('')+'</div><div class="yrx"><span>2021 '+us(e.p[0])+'</span><span>2025</span></div>':''))+'</div>';
  if(own)history.replaceState(null,'','#'+s)}
 el.onclick=function(x){var b=x.target.closest('button');if(b)show(b.dataset.s,1)};
 Z.seg($('em'),function(x){v=x;paint()});paint();
 function hash(){var h=location.hash.slice(1);return E[h]?h:null}
 show(hash()||'Dy');addEventListener('hashchange',function(){if(hash())show(hash())});
 P.SH.board=function(){var N=D.el.filter(function(e){return e.c==='a'}).length;return {title:T('十七种稀土元素','The 17 rare earth elements'),num:v==='c'?[N+T(' 种',''),T('出口要许可证','need an export licence'),'#f2b56b','']:null,
  sub:v==='c'?T('橙色现在要许可证，描边的管制暂停中','Amber needs a licence now; outlined ones are suspended'):v==='p'?T('2025 年平均价，美元/公斤','Average price in 2025, dollars a kilogram'):T('蓝色的用来做磁铁','Blue ones go into magnets'),
  plot:function(w,wide){var n=wide?9:6,g=4,W=(w-g*(n-1))/n,H=wide?W*.72:W*1.05,h='';D.el.forEach(function(e,i){var X=i%n*(W+g),Y=Math.floor(i/n)*(H+g),t=tone(e),s=sub(e);h+=ZShare.rect(X,Y,W,H,t[0],4)+(v==='c'&&e.c==='o'?'<rect x="'+(X+1)+'" y="'+(Y+1)+'" width="'+(W-2)+'" height="'+(H-2)+'" rx="4" fill="none" stroke="#a9773b" stroke-width="1.5"/>':'')+ZShare.text(X+7,Y+15,e.z,10,500,t[1])+ZShare.text(X+7,Y+H*.62,e.s,wide?25:23,700,t[1])+ZShare.text(X+7,Y+H-8,s,Math.min(12,(W-12)/(s.length*(Z.zh&&v!=='p'?1:.56))).toFixed(1),500,t[1])});return {h:Math.ceil(17/n)*(H+g),html:h}}}}})();

/* the price floor */
if($('np'))(function(){var a=$('np'),x=$('nx'),s=$('ns'),p;
 function pay(){return Math.max(0,D.fl-p)*num(s)*1e3}
 function money(v){return Z.zh?Z.fmt(v/1e4,0)+' 万美元':'$'+(v/1e6).toFixed(1)+' million'}
 function rows(){return [[T('现在的市场价','Market price'),p,'$'+Z.fmt(p,1),'g'],[T('保底价','Floor'),D.fl,'$'+D.fl,'a']]}
 function go(){p=num(x)?num(a)/1.13/num(x)/1e3:0;$('nv').textContent='$'+Z.fmt(p,1);
  $('nt').innerHTML=p<D.fl?T('比保底价低 <b>$'+Z.fmt(D.fl-p,1)+'</b>。按这个价差，政府一个季度补 <b>'+money(pay())+'</b>。这是粗算，合同用的市价和这里不完全一样。','<b>$'+Z.fmt(D.fl-p,1)+'</b> under the floor, or about <b>'+money(pay())+'</b> a quarter from the government. This is a rough figure: the contract uses its own reference price.'):T('已经高于保底价，政府不用补。涨过 110 美元后，磁铁厂投产起政府还能分走三成的上涨部分。','Above the floor, so nothing is paid. Once the new magnet plant runs, the government takes 30% of the gain over $110.');bar('nb',rows())}
 [a,x,s].forEach(function(e){e.oninput=go});go();
 P.SH.floor=function(){return {num:['$'+Z.fmt(p,1),T('每公斤镨钕','a kilogram of NdPr'),'#f2b56b',''],sub:p<D.fl?T('比 110 美元保底价低 $'+Z.fmt(D.fl-p,1)+'，一个季度约补 '+money(pay()),'$'+Z.fmt(D.fl-p,1)+' under the $110 floor, about '+money(pay())+' a quarter'):T('高于 110 美元保底价','Above the $110 floor'),disc:T('按使用者填的价格粗算','A rough figure from the user’s inputs'),plot:pic(rows(),{val:80,lab:150})}}})();

/* magnets for robots, cars and turbines */
if($('mr'))(function(){var r=$('mr'),k=$('mk'),c=$('mc'),w=$('mw'),U=Z.zh?1e4:1e6,L,t;
 function tn(v){return Z.zh?(v>=1e4?+(v/1e4).toFixed(v>=1e6?0:1)+' 万吨':Z.fmt(v,0)+' 吨'):Z.fmt(v,0)+' t'}
 function go(){var R=num(r)*U*num(k)/1e3,C=num(c)*U*D.kg.ev/1e3,W=num(w)*D.kg.wt/1e3;t=R+C+W;L=[[T('人形机器人','Humanoid robots'),R,tn(R),'p'],[T('电动车','Electric cars'),C,tn(C),'a'],[T('海上风机','Offshore turbines'),W,tn(W),'s'],[T('中国 2025 年出口','China’s 2025 exports'),D.y25,tn(D.y25),'g']];
  $('mt').textContent=tn(t);$('ms').innerHTML=T('是中国 2025 年磁铁出口量的 <b>'+Z.fmt(t/D.y25,1)+' 倍</b>。按每辆电动车 '+D.kg.ev.toFixed(1)+' 公斤、每台海上风机 '+(D.kg.wt/1e3).toFixed(1)+' 吨算。','<b>'+Z.fmt(t/D.y25,1)+' times</b> China’s magnet exports in 2025, at '+D.kg.ev.toFixed(1)+' kg a car and '+(D.kg.wt/1e3).toFixed(1)+' t a turbine.');bar('mb',L)}
 [r,k,c,w].forEach(function(e){e.oninput=go});go();
 P.SH.need=function(){return {num:[tn(t),T('磁铁','of magnets'),'#f2b56b',''],sub:T(r.value+' 万台机器人（每台 '+k.value+' 公斤）、'+c.value+' 万辆电动车、'+w.value+' 台海上风机',r.value+' million robots at '+k.value+' kg, '+c.value+' million cars, '+w.value+' turbines'),disc:T('假设由使用者设定，不是预测','Assumptions set by the user; not a forecast'),plot:pic(L,{val:100,lab:170})}}})();
P.wire()})(Z.P);
