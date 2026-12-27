/* /calculator/cost-of-living.html. D.c: a place, its purchasing-power parity (p) and exchange rate (f), both in local money
   per US dollar, price level (l, US = 100), income per head (g) and its spot on the map of tiles (t). */
(function(Z,K){var $=Z.$,T=Z.T,tx=K.tx,ln=K.ln,bx=K.bx,TX=K.TX,MID=K.MID,DIM=K.DIM,SKY=K.SKY,AMB=K.AMB,BY={},C=null,all=false;
D.c.forEach(function(c){BY[c.i]=c});
function M(c,v){return v>=1e7||c.p>200&&v>=1e6?K.M(v,c.y):K.F(v,c.y)}
/* English names that take an article */
function en(c){return (/^(United|Nether|Philip|Czech R)/.test(c.n)?'the ':'')+c.n}
function times(r){return r.toFixed(2)+T(' 倍','×')}
/* cheaper than home is sky, dearer is amber; full colour at about 2.5 times */
function tone(r,lt){var t=Math.max(-1,Math.min(1,Math.log(r)/Math.log(2.5))),z=t<0?[124,214,240]:[242,181,107],n=[44,47,90],k=Math.pow(Math.abs(t),.75),c=n.map(function(v,i){return Math.round(v+(z[i]-v)*k)});return ['rgb('+c.join(',')+')',k>.5?'#0c0d20':'#f0f1ff']}
function render(fresh){var A=BY[$('ca').value],B=BY[$('cb').value],v=K.num('amt'),r=B.l/A.l,need=v/A.p*B.p,fx=v/A.f*B.f;C={A:A,B:B,v:v,r:r,need:need,fx:fx};$('sa').textContent=A.y;
 $('big').textContent=M(B,need);var back=need/B.f*A.f,p=Math.round(Math.abs(r-1)*100);
 $('gain').innerHTML=A===B?T('选另一个地方来比。','Pick another place to compare.'):T('折合 <b>'+M(A,back)+'</b>，'+(p?B.n+'的物价比'+A.n+(r>1?'贵 ':'便宜 ')+'<b>'+p+'%</b>':'两地物价差不多')+'<br>同样的钱按汇率换过去是 <b>'+M(B,fx)+'</b>，'+(r>1.005?'只够过 '+Math.round(100/r)+'% 的日子':r<.995?'过完还剩 '+Math.round((1-r)*100)+'%':'刚好够'),
  'That is <b>'+M(A,back)+'</b>; prices in '+en(B)+(p?' are <b>'+p+'%</b> '+(r>1?'higher':'lower')+' than in '+en(A):' are about the same as in '+en(A))+'<br>The exchange rate turns your money into <b>'+M(B,fx)+'</b>, '+(r>1.005?'enough for '+Math.round(100/r)+'% of that life':r<.995?'which leaves '+Math.round((1-r)*100)+'% over':'just enough'));
 var ch=D.c.filter(function(c){return c!==A&&c.l<A.l}).length,o=D.c.length-1;$('h_map').textContent=ch>=o/2?T(o+' 个地方里，'+ch+' 个比'+A.n+'便宜',ch+' of '+o+' places are cheaper than '+en(A)):T(o+' 个地方里，'+(o-ch)+' 个比'+A.n+'贵',(o-ch)+' of '+o+' places cost more than '+en(A));
 $('t_map').textContent=T('格子里的数字是当地物价相当于'+A.n+'的几倍。点一格就换成它。','The number is local prices as a multiple of '+en(A)+'. Click a tile to compare with it.');
 D.c.forEach(function(c){var b=$('m_'+c.i);if(!b)return;var t=tone(c.l/A.l);b.style.background=c===A?'#0c0d20':t[0];b.style.color=c===A?TX:t[1];b.className=c===A?'a':c===B?'b':'';b.lastChild.textContent=(c.l/A.l).toFixed(c.l/A.l>=9.95?1:2);b.setAttribute('aria-label',c.n+' '+times(c.l/A.l))});
 $('h_rk').textContent=T('在'+A.n+'花 '+M(A,v)+' 的日子，到别处要多少','What '+M(A,v)+' in '+en(A)+' buys, elsewhere');$('t_rk').textContent=T('先是物价倍数，再是当地货币的金额。虚线是'+A.n+'。','Prices as a multiple, then the amount in local money. The dashed line is '+en(A)+'.');
 $('h_gdp').textContent=T('收入越高的地方，东西往往越贵','Richer places tend to cost more');$('t_gdp').textContent=T('横轴是人均 GDP（按购买力算，美元），纵轴是物价，美国是 100。','Across: GDP per head at purchasing-power parity, in dollars. Up: price level, US = 100.');rank();size(fresh)}
function rows(){var L=all?D.c.slice():D.q.map(function(i){return BY[i]});if(L.indexOf(C.A)<0)L.push(C.A);if(L.indexOf(C.B)<0)L.push(C.B);return L.sort(function(a,b){return b.l-a.l})}
function rank(){var L=rows(),mx=L[0].l,e=$('rk'),m=(C.A.l/mx*100).toFixed(2)+'%';e.classList.toggle('two',all);e.style.setProperty('--m',m);[].forEach.call($('rk_s').children,function(b){b.classList.toggle('on',(b.dataset.v==='all')===all)});
 e.innerHTML=L.map(function(c){var h=C.v*c.l/C.A.l;return '<button type="button" data-i="'+c.i+'" class="'+(c===C.A?'a':(c===C.B?'b ':'')+(c.l>C.A.l?'d':'c'))+'"><span>'+c.n+'</span><u><i style="width:'+(c.l/mx*100).toFixed(1)+'%"></i></u><b>'+times(c.l/C.A.l)+'</b><em>'+M(c,C.v/C.A.p*c.p)+'</em></button>'}).join('')}

/* two squares, one inside the other: what the life there costs and what the money turns into */
function squares(w){var sm=w<480,S=Math.min(w,sm?300:380),up=C.r>=1,big=up?C.need:C.fx,small=up?C.fx:C.need,s=S*Math.sqrt(small/(big||1)),x=(w-S)/2,o='',ca=up?AMB:SKY,cb=up?SKY:AMB,q=[T('要花','It costs'),T('按汇率换到','You get')];if(!up)q.reverse();if(C.A===C.B)return {h:20,html:''};
 var a=M(C.B,big),b=M(C.B,small),L=S-s,z=Math.min(30,S*.075),room=L>=z*2.6,y0=room?0:30,y=S+y0;o+=bx(x,y0,S,S,ca,6)+bx(x,y-s,s,s,cb,6);if(s<S-2)o+='<path d="M'+x.toFixed(1)+' '+(y-s).toFixed(1)+'H'+(x+s).toFixed(1)+'V'+y.toFixed(1)+'" style="fill:none;stroke:#0c0d20;stroke-width:2"/>';
 var I='#0c0d20';o+=room?tx(x+16,z*.9+6,q[0],z*.62,700,I)+tx(x+16,z*2+6,a,z,800,I):bx(x,5,12,12,ca,2)+tx(x+20,17,q[0]+' '+a,z*.62,800,TX);
 var t=K.wide(b,z)<s-30;o+=tx(x+16,y-(t?z*1.35+14:34),q[1],t?z*.62:12,700,I)+tx(x+16,y-16,b,t?z:Math.max(11,z*.6),800,I);return {h:S+y0,html:o}}
/* the same tiles as one drawing: a single row of regions when wide, two rows when not */
function tiles(w,wide){var o='',G=wide?[['am','eu','me','as']]:[['am','eu'],['me','as']],y0=0,name={am:T('美洲','Americas'),eu:T('欧洲','Europe'),me:T('中东和非洲','Mideast, Africa'),as:T('亚太','Asia-Pacific')};
 G.forEach(function(R){var n=R.reduce(function(a,r){return a+D.cols[r]},0),gap=wide?20:16,cw=(w-gap*(R.length-1))/n,ch=wide?52:42,x0=0;R.forEach(function(r){o+=tx(x0,y0+12,name[r],wide?13:11.5,500,DIM);D.c.forEach(function(c){if(!c.t||c.t[0]!==r)return;var x=x0+(c.t[1]-1)*cw,y=y0+20+(c.t[2]-1)*ch,v=c.l/C.A.l,t=tone(v),me=c===C.A,s=T(c.s,wide?c.s:c.i),z=Math.min(wide?11.5:10.5,(cw-5)/K.wide(s,1)),cx=x+cw/2;
  o+=bx(x+1.5,y+1.5,cw-3,ch-3,me?'#0c0d20':t[0],3,me?';stroke:'+K.VIO+';stroke-width:2':c===C.B?';stroke:#fff;stroke-width:2.5':'')+tx(cx,y+ch*.42,s,z,500,me?TX:t[1],'middle')+tx(cx,y+ch*.8,v.toFixed(2),wide?16:13,800,me?TX:t[1],'middle')});x0+=cw*D.cols[r]+gap});y0+=20+6*ch+(wide?0:16)});return {h:y0,html:o}}
function income(w){var L=D.c.filter(function(c){return c.g}),sm=w<560,h=sm?380:500,l=36,o='',lx=Math.log,g0=Math.min.apply(0,L.map(function(c){return c.g}))*.88,g1=Math.max.apply(0,L.map(function(c){return c.g}))*1.15,mx=Math.max.apply(0,L.map(function(c){return c.l}))*1.08,room=K.room(w,h-24);
 function x(v){return l+(lx(v)-lx(g0))/(lx(g1)-lx(g0))*(w-l-6)}function y(v){return 8+(h-34)*(1-v/mx)}
 for(var v=0;v<=mx;v+=25)o+=ln(l,y(v),w,y(v),K.RULE)+tx(l-8,y(v)+4,v,12,500,DIM,'end');[5000,10000,20000,50000,100000].forEach(function(v){if(v>g0&&v<g1)o+=tx(x(v),h-5,'$'+Z.fmt(v,0),sm?10.5:12,500,DIM,'middle')});
 var first=[C.B,C.A].concat(D.q.map(function(i){return BY[i]}),L.slice().sort(function(a,b){return b.l-a.l})),seen={};first=first.filter(function(c){if(seen[c.i]||!c.g)return false;seen[c.i]=1;return true});
 /* the two being compared are named first, so they always get a label */
 function spots(L,r){L.forEach(function(c){room.put([x(c.g)-r,y(c.l)-r,x(c.g)+r,y(c.l)+r])})}var two=first.filter(function(c){return c===C.A||c===C.B});spots(two,8);var P=first.map(function(c,i){if(i===two.length)spots(first.slice(i),5);var X=x(c.g),Y=y(c.l),me=c===C.A||c===C.B,r=me?8:5,z=me?15:sm?10.5:12,b=K.wide(c.s,z)*1.04,k=null,t=tone(c.l/C.A.l);[[X+r+4,Y+z*.35,''],[X-r-4,Y+z*.35,'end'],[X,Y-r-5,'middle'],[X,Y+r+z,'middle']].some(function(p){var a=p[2]==='end'?p[0]-b:p[2]?p[0]-b/2:p[0];if(room.free([a-1,p[1]-z*.8,a+b+1,p[1]+z*.2])){k=p;return true}});
  return '<g class="pt" data-i="'+c.i+'"><circle cx="'+X.toFixed(1)+'" cy="'+Y.toFixed(1)+'" r="'+r+'" style="fill:'+(c===C.A?K.VIO:t[0])+(me?';stroke:#fff;stroke-width:2.5':';stroke:#0c0d20;stroke-width:1')+'"/>'+(k?tx(k[0],k[1],c.s,z,me?800:500,me?TX:MID,k[2]):'')+'</g>'});return {h:h,html:o+P.reverse().join('')}}
function size(){if(!C)return;K.fit($('big'));var w=K.wd('sq');K.put('sq',squares(w),w);w=K.wd('gdp');K.put('gdp',income(w),w)}K.onwidth(size);

/* tiles are made once, then only recoloured */
D.c.forEach(function(c){if(!c.t)return;var b=document.createElement('button');b.type='button';b.id='m_'+c.i;b.dataset.i=c.i;b.style.gridColumn=c.t[1];b.style.gridRow=c.t[2];b.innerHTML='<small>'+c.s+'</small><b></b>';document.querySelector('#g_'+c.t[0]+' .tl').appendChild(b)});
$('key').innerHTML=T('便宜','Cheaper')+'<i style="background:linear-gradient(90deg,'+[.4,.63,1,1.58,2.5].map(function(r){return tone(r)[0]}).join(',')+')"></i>'+T('贵','Dearer');
var S=K.state(['ca','cb','amt'],render);
function pick(i,up){if(i===$('ca').value)return;S.set('cb',i);S.go();if(up)scrollTo({top:0,behavior:Z.still?'auto':'smooth'})}
$('swap').onclick=function(){var a=C.A,b=C.B,v=C.need;$('ca').value=b.i;$('cb').value=a.i;var p=Math.pow(10,Math.max(0,Math.floor(Math.log(Math.max(1,v))/Math.LN10)-2));S.set('amt',Math.round(v/p)*p);S.go()};
['wmap','rk'].forEach(function(i){$(i).onclick=function(e){var b=e.target.closest('button');if(b)pick(b.dataset.i,true)}});
$('gdp').addEventListener('click',function(e){var g=e.target.closest('.pt');if(g){Z.tip(null);pick(g.dataset.i)}});
$('rk_s').onclick=function(e){var b=e.target.closest('button');if(b){all=b.dataset.v==='all';rank()}};
function hint(e,s){var g=e.target.closest(s);if(!g||!g.dataset.i)return Z.tip(null);var c=BY[g.dataset.i];Z.tip(e,'<b>'+c.n+'</b><br>'+(c===C.A?T('你住的地方','Where you live'):T('同样的日子 ','The same life ')+M(c,C.v/C.A.p*c.p)+'<br>'+T('折合 ','Equal to ')+M(C.A,C.v/C.A.p*c.p/c.f*C.A.f))+'<br>'+T('物价 ','Price level ')+c.l.toFixed(0)+T('（美国 100）',' (US 100)')+(c.g?'<br>'+T('人均 GDP $','GDP per head $')+Z.fmt(c.g,0):''))}
[['wmap','button'],['gdp','.pt']].forEach(function(p){$(p[0]).addEventListener('pointermove',function(e){if(e.pointerType!=='touch')hint(e,p[1])});$(p[0]).addEventListener('pointerleave',function(){Z.tip(null)})});
/* on a phone the map scrolls sideways: begin at the region being compared */
(function(){var e=$('wmap'),r=C.B.t&&$('g_'+C.B.t[0]);if(r&&e.scrollWidth>e.clientWidth)e.scrollLeft=r.offsetLeft-e.offsetLeft-(e.clientWidth-r.offsetWidth)/2})();

var F='zx-living';
var sq=document.createElement('div');sq.style.marginTop='14px';$('swap').after(sq);sq.appendChild(Z.share(T('两地生活成本','Two places compared'),function(){if(C.A===C.B)return T('先选两个不同的地方，再来分享。','Pick two different places first.');var p=Math.round(Math.abs(C.r-1)*100);
 return {file:F+'-'+C.A.i+'-'+C.B.i,title:T('在'+C.A.n+'花 '+M(C.A,C.v)+' 的日子，到'+C.B.n+'要多少','What '+M(C.A,C.v)+' in '+en(C.A)+' buys, in '+en(C.B)),num:[M(C.B,C.need),'',MID,p?T(C.B.n+'的物价比'+C.A.n+(C.r>1?'贵 ':'便宜 ')+p+'%',en(C.B)+' is '+p+'% '+(C.r>1?'dearer':'cheaper')):T('两地物价差不多','prices are about the same')],sub:T('按居民日常消费的物价算','At prices for everyday household spending'),
  plot:function(w){var q=squares(w);return {h:q.h+4,html:q.html,cls:'pc'}}}}));
K.pic('map',T('各地物价','prices by country'),F,function(){return {title:$('h_map').textContent,sub:T('数字是当地物价相当于'+C.A.n+'的几倍','Local prices as a multiple of '+en(C.A)),legend:[[T('比'+C.A.n+'便宜','Cheaper'),SKY],[T('比'+C.A.n+'贵','Dearer'),AMB]],plot:function(w,wide){var q=tiles(w,wide);return {h:q.h,html:q.html,cls:'pc'}}}});
K.pic('rk',T('同样的日子要花多少','the same life elsewhere'),F,function(){var L=D.q.map(function(i){return BY[i]});if(L.indexOf(C.B)<0)L.push(C.B);L=L.filter(function(c){return c!==C.A}).sort(function(a,b){return b.l-a.l});return {title:$('h_rk').textContent,sub:T('按居民日常消费的物价算','At prices for everyday household spending'),plot:function(w,wide){return ZShare.rows(w,L.map(function(c){return {n:c.n,s:wide?M(c,C.v/C.A.p*c.p):'',v:c.l/L[0].l,t:wide?times(c.l/C.A.l):M(c,C.v/C.A.p*c.p),c:c===C.B?'#fff':c.l>C.A.l?AMB:SKY}}),wide,{val:100,lab:260})}}});
K.pic('gdp',T('收入和物价','income and prices'),F,function(){return {title:$('h_gdp').textContent,sub:T('横轴人均 GDP（按购买力算），纵轴物价，美国是 100','Across: GDP per head (PPP). Up: price level, US = 100'),plot:function(w){var q=income(w);return {h:q.h,html:q.html,cls:'pc'}}}});
})(Z,K);
