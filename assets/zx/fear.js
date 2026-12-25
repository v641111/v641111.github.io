/* The fear index page: history (index above, S&P 500 below, one time axis), returns by step, and the pictures to share. */
(function(){var T=Z.T,$=Z.$,K=ZFear(D.f),box=$('ch'),rg='0',RED='#ff6464',SKY='#7cd6f0',DIM='#8f92bd',txt=K.txt,sp=T('标普 500','S&amp;P 500');
K.mount($('fk'));
function r1(x){return x.toFixed(1)}
function cut(){var A=rg==='0'?D.m:D.y,f=rg==='1'?Math.max(0,D.y.d.length-252):0;return {d:A.d.slice(f),v:A.v.slice(f),s:A.s.slice(f)}}
/* everything inside an <svg> w wide and h high; m keeps the measures for the pointer */
function draw(w,h,m){var A=cut(),n=A.v.length,all=rg==='0',pw=w-40,h1=h*.55,y2=h1+34,h2=h-y2-26,bw=pw/n,o='',
 X=function(i){return all?(i+.5)*bw:i/(n-1)*pw},Y=function(v){return 6+(1-v/100)*(h1-6)},lo=Math.log(Math.min.apply(0,A.s)),hi=Math.log(Math.max.apply(0,A.s)),S=function(v){return y2+(1-(Math.log(v)-lo)/(hi-lo))*h2},
 at=function(d){var a=0,b=n;while(a<b){var c=(a+b)>>1;if(A.d[c]<d)a=c+1;else b=c}return a};
 if(!all)D.eps.forEach(function(e){if(e[1]&&e[1]<=A.d[0])return;var a=X(at(e[0])),b=e[1]?X(Math.min(n-1,at(e[1]))):pw;o+='<rect x="'+r1(a)+'" y="6" width="'+r1(Math.max(1.5,b-a))+'" height="'+r1(h-32)+'" style="fill:'+RED+';fill-opacity:.1"/>'});
 [0,20,40,60,80,100].forEach(function(v){o+='<line x1="0" x2="'+pw+'" y1="'+r1(Y(v))+'" y2="'+r1(Y(v))+'" style="stroke:'+(v===80?RED:'#20223f')+';stroke-width:1'+(v===80?';stroke-dasharray:4,4':'')+'"/>'+txt(w,Y(v)+4,v,12,v===80?700:400,v===80?RED:DIM,'end')});
 var yr=0,last=-99,few=n>260||all;
 A.d.forEach(function(d,i){var k=few?d.slice(0,4):d.slice(0,7);if(k===yr)return;var f=!yr;yr=k;if(f)return;var x=X(i);if(x-last<(few?44:52)||x>pw-16)return;last=x;o+=txt(x,h-4,few?k:T(+k.slice(5)+' 月',['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+k.slice(5)-1]),12,400,DIM,'middle')});
 /* calm months stay in the background, so the panics stand out */
 if(all)A.v.forEach(function(v,i){o+='<rect x="'+r1(i*bw+bw*.14)+'" y="'+r1(Y(v))+'" width="'+r1(bw*.72)+'" height="'+r1(Y(0)-Y(v))+'" rx="'+r1(Math.min(2,bw*.3))+'" style="fill:'+K.mix(v)+';fill-opacity:'+(v>=80?1:v>=60?.5:.28)+'"/>'});
 else o+=K.wave(A.v,X,Y,Y(0),n>400?1.6:2.2,true);
 var pts=A.s.map(function(v,i){return r1(X(i))+' '+r1(S(v))}),b0=h-26;
 o+='<path d="M'+pts.join('L')+'L'+r1(X(n-1))+' '+b0+'L'+r1(X(0))+' '+b0+'Z" style="fill:'+SKY+';fill-opacity:.1"/><polyline points="'+pts.map(function(p){return p.replace(' ',',')}).join(' ')+'" style="fill:none;stroke:'+SKY+';stroke-width:2;stroke-linejoin:round"/>';
 if(!all)o+='<circle cx="'+pw+'" cy="'+r1(Y(A.v[n-1]))+'" r="5" style="fill:'+K.mix(A.v[n-1])+';stroke:#fff;stroke-width:1.5"/>';
 o+='<circle cx="'+r1(X(n-1))+'" cy="'+r1(S(A.s[n-1]))+'" r="4" style="fill:'+SKY+'"/>'+txt(0,y2-9,sp+T('，这段时间 ',', over this span ')+Z.pc((A.s[n-1]/A.s[0]-1)*100,0),13,600,SKY);
 if(m){m.A=A;m.X=X;m.Y=Y;m.S=S;m.n=n;m.pw=pw;m.h=h;m.all=all}return o}
var M={};
function show(){box.innerHTML='<svg role="img" aria-label="'+T('恐慌指数与标普 500 历史走势','History of the fear index and the S&amp;P 500')+'">'+draw(box.clientWidth,box.clientHeight,M)+'<g id="hv"></g></svg>';
 var s=box.firstChild,hv=$('hv');
 s.onpointermove=function(e){var r=s.getBoundingClientRect(),f=(e.clientX-r.left)/M.pw,i=Math.max(0,Math.min(M.n-1,M.all?Math.floor(f*M.n):Math.round(f*(M.n-1)))),x=M.X(i),v=M.A.v[i];
  hv.innerHTML='<line x1="'+x+'" x2="'+x+'" y1="6" y2="'+(M.h-26)+'" style="stroke:#8f92bd"/><circle cx="'+x+'" cy="'+M.Y(v)+'" r="5" style="fill:'+K.mix(v)+';stroke:#fff;stroke-width:1.5"/><circle cx="'+x+'" cy="'+M.S(M.A.s[i])+'" r="4" style="fill:'+SKY+'"/>';
  Z.tip(e,'<b>'+M.A.d[i]+'</b><br>'+(M.all?T('当月最高 ','Highest that month '):T('恐慌指数 ','Fear index '))+'<b style="color:'+K.mix(v)+'">'+Math.round(v)+' '+K.word(v)+'</b><br>'+T('标普 500 从那时到现在 ','S&amp;P 500 since then ')+Z.pc((M.A.s[M.n-1]/M.A.s[i]-1)*100,1))};
 s.onpointerleave=function(){hv.innerHTML='';Z.tip()}}
/* the colour keys: [words, colour, height] */
function keys(){return rg==='0'?[[T('恐慌指数，每月最高','Fear index, highest each month'),RED,12]]:[[T('恐慌指数','Fear index'),'#a684e6',3],[T('到过 80 的时段','Spells that reached 80'),'#5b2f4a',12]]}
function lg(){var k=keys();['k1','k2'].forEach(function(e,i){$(e).innerHTML=k[i]?'<i style="background:'+k[i][1]+';height:'+k[i][2]+'px"></i>'+k[i][0]:''})}
lg();show();Z.seg($('rg'),function(v){rg=v;lg();show()});
/* ---- average move after a day in each step ---- */
var hz='y1',ORD=['m1','m3','m6','y1'];
function bars(w,h,night){var j=3+ORD.indexOf(hz),B=D.b.slice(0,5),any=D.b[5][j][0],mx=Math.max.apply(0,D.b.map(function(b){return b[j][0]}).concat([.1]))*1.04,top=36,b0=h-62,s=w/5,o='',TX=night?'#f0f1ff':'#15162f',SUB=night?'#b3b6da':'#4b4d78',y=function(v){return b0-Math.max(0,v)/mx*(b0-top)},narrow=w<560;
 B.forEach(function(b,i){var v=b[j][0],x=i*s+s*.12,k=K.mix(i*20+10);o+='<rect x="'+r1(x)+'" y="'+r1(y(v))+'" width="'+r1(s*.76)+'" height="'+r1(Math.max(2,b0-y(v)))+'" rx="4" style="fill:'+k+'"/>'
  +txt(i*s+s/2,b0+18,D.f.words[i],narrow?12.5:15,800,TX,'middle')+txt(i*s+s/2,b0+36,b[0]+'–'+b[1]+(narrow?'':T('，占 ',', ')+Math.round(b[2])+'%'+T('',' of days')),narrow?11:12.5,500,SUB,'middle')
  +txt(i*s+s/2,b0+54,narrow?T('赚钱 ','up ')+b[j][1]+'%':T('赚钱的概率 ','gained ')+b[j][1]+'%'+T('',' of the time'),narrow?11:12.5,500,SUB,'middle')});
 var ya=y(any),lab=T('随便哪天买入，平均 ','Bought on any day: ')+Z.pc(any,1);o+='<line x1="0" x2="'+w+'" y1="'+r1(ya)+'" y2="'+r1(ya)+'" style="stroke:'+TX+';stroke-width:1.5;stroke-dasharray:5,5"/>'
 +'<line x1="0" x2="26" y1="9" y2="9" style="stroke:'+TX+';stroke-width:1.5;stroke-dasharray:5,5"/>'+txt(34,13.5,lab,13,700,TX);
 B.forEach(function(b,i){var v=b[j][0],z=narrow?12:22,k=K.mix(i*20+10),ins=b0-y(v)>z+16;o+=txt(i*s+s/2,ins?y(v)+z+7:y(v)-8,Z.pc(v,1),z,800,ins?'#15162f':TX,'middle',ins?';paint-order:stroke;stroke:'+k+';stroke-width:'+(narrow?2:5)+'px':'')});return o}
function b5(){var e=$('b5'),h=innerWidth<900?300:360;e.innerHTML='<svg style="height:'+h+'px" role="img" aria-label="'+T('不同读数买入后的平均涨跌','Average move by index step')+'">'+bars(e.clientWidth,h)+'</svg>'}
b5();Z.seg($('hz'),function(v){hz=v;b5()});
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;show();b5()}});
/* ---- pictures ---- */
if(!Z.share)return;
function say(e){return e.textContent.replace(/\s+/g,' ').trim()}
$('tl').appendChild(Z.share(say(document.querySelector('h1')),K.spec));
var hh=document.querySelector('.hs h2'),bh=document.querySelector('.bn h2');
Z.row(hh,Z.share(say(hh),function(){return {file:'zx-fear-index-history-'+D.f.asof,title:say(hh),sub:D.f.lead,
 legend:keys().map(function(k){return [k[0],k[1]]}).concat([[T('标普 500','S&P 500'),SKY]]),plot:function(w,wide){var h=wide?410:430;return {h:h,html:draw(w,h)}}}}));
Z.row(bh,Z.share(say(bh),function(){return {file:'zx-fear-index-after-'+D.f.asof,title:hz==='y1'?say(bh):T('按恐慌指数买入标普 500，','S&P 500 by fear index, ')+say($('hz').querySelector('.on'))+T('的平均涨跌',': average move'),sub:hz==='y1'?say(document.querySelector('.bn .sub')):'',
 plot:function(w,wide){var h=wide?380:330;return {h:h,html:bars(w,h,true)}}}}));
})();
