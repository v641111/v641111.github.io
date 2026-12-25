/* /calculator/compound.html. Each month earns interest, then that month's addition goes in; additions rise once a year. */
(function(Z,K){var $=Z.$,T=Z.T,M=K.M,P=K.P,tx=K.tx,ln=K.ln,bx=K.bx,TX=K.TX,MID=K.MID,DIM=K.DIM,VIO=K.VIO,BLU=K.BLU,AMB=K.AMB,C=null,S=null;
function rm(r,f){return Math.pow(1+r/f,f/12)-1}
function sim(p,m,g,r,f,n,inf){var b=p,inv=p,mr=rm(r,f),mi=Math.pow(1+inf,1/12)-1,c=m,defl=1,R=[{y:0,bal:p,inv:p,add:0,gain:0,real:p}];
 for(var y=1;y<=n;y++){var s=b,add=0;for(var k=0;k<12;k++){b=b*(1+mr)+c;add+=c;defl*=1+mi}inv+=add;R.push({y:y,bal:b,inv:inv,add:add,gain:b-s-add,real:b/defl});c*=1+g}return R}
function fv(p,m,g,r,f,n){return sim(p,m,g,r,f,n,0)[n].bal}
function solve(lo,hi,fn,t){for(var i=0;i<80;i++){var c=(lo+hi)/2;if(fn(c)<t)lo=c;else hi=c}return (lo+hi)/2}
function yr(n){return n+T(' 年',n===1?' year':' years')}
var MODE={years:'n',pmt:'m',rate:'r'};
function no(a,b){C=null;document.querySelector('.cal').classList.add('no');$('lb').textContent='';$('big').className='big w';$('big').textContent=a;$('gain').textContent=b}
function render(fresh){var mode=$('mode').value,q=K.num,p=q('p'),m=q('m'),g=q('g')/100,r=q('r')/100,f=+$('f').value,n=Math.max(1,Math.min(80,Math.round(q('n')))),inf=q('inf')/100,t=q('t'),X=MODE[mode];
 [].forEach.call($('mode_s').children,function(b){b.classList.toggle('on',b.dataset.v===mode)});$('k_t').hidden=mode==='fv';
 ['n','m','r'].forEach(function(i){var a=i===X;$('k_'+i).classList.toggle('ans',a);$(i).readOnly=a;$('r_'+i).disabled=a});
 if(mode==='years'){var A=sim(p,m,g,r,f,100,0),hit=-1;A.some(function(x){if(x.bal>=t){hit=x.y;return true}});if(hit<0)return no(T('100 年也到不了 '+M(t),'Not within 100 years'),T('每月多投一点，或者收益率调高一点试试。','Try adding more each month, or a higher return.'));n=Math.max(1,hit);$('n').value=n}
 if(mode==='pmt'){m=fv(p,0,g,r,f,n)>=t?0:Math.ceil(solve(0,t,function(x){return fv(p,x,g,r,f,n)},t)-1e-6);$('m').value=Z.fmt(m,0)}
 if(mode==='rate'){if(fv(p,m,g,1,f,n)<t)return no(T('年化 100% 也到不了','Not even at 100% a year'),T('把目标调低，或者多给几年。','Lower the target or allow more years.'));r=fv(p,m,g,-.5,f,n)>=t?-.5:solve(-.5,1,function(x){return fv(p,m,g,x,f,n)},t);$('r').value=(r*100).toFixed(2)}
 document.querySelector('.cal').classList.remove('no');var R=sim(p,m,g,r,f,n,inf),L=R[n],gain=L.bal-L.inv,eff=Math.pow(1+r/f,f)-1,dbl=eff>0?Math.log(2)/Math.log(1+eff):0;C={R:R,p:p,m:m,g:g,r:r,f:f,n:n,inf:inf,t:t,mode:mode,eff:eff,dbl:dbl};
 $('big').className='big n';$('lb').textContent=mode==='fv'?T(n+' 年后','After '+yr(n)):mode==='years'?T('攒到 '+M(t)+'，要','To reach '+M(t)):mode==='pmt'?T(n+' 年攒到 '+M(t)+'，每月要投','To reach '+M(t)+' in '+yr(n)+', add each month'):T(n+' 年攒到 '+M(t)+'，每年要赚','To reach '+M(t)+' in '+yr(n)+', earn a year');
 $('big').textContent=mode==='fv'?M(L.bal):mode==='years'?yr(n):mode==='pmt'?K.F(m):P(r,2);
 $('gain').innerHTML=(mode==='fv'?'':T('到时有 <b>'+M(L.bal)+'</b><br>','You would have <b>'+M(L.bal)+'</b><br>'))+T('你投 <b>'+M(L.inv)+'</b>，复利赚 <b>'+M(gain)+'</b>','You put in <b>'+M(L.inv)+'</b>, growth adds <b>'+M(gain)+'</b>')+(mode==='fv'&&L.bal>0?T('<br>每 100 块里有 '+Math.round(gain/L.bal*100)+' 块是赚来的','<br>'+Math.round(gain/L.bal*100)+' of every 100 are growth'):'');
 $('stx').innerHTML=[[T('赚的是投的','Growth on money in'),L.inv?(gain/L.inv).toFixed(1)+T(' 倍','×'):'—',T('复利 ÷ 投入','growth ÷ put in')],[T('相当于今天的','In today’s money'),M(L.real),T('通胀每年 '+P(inf),'at '+P(inf)+' inflation')],[T('实际年利率','Effective rate'),P(eff,2),T('算上利滚利','interest on interest')],[T('翻一倍要','Doubles in'),dbl?dbl.toFixed(1)+T(' 年',' yrs'):'—',dbl?T('72 法则估 ','rule of 72: ')+(72/eff/100).toFixed(1):''],[T('最后一年赚','Final year adds'),M(L.gain),m?T('是当年投入的 ','')+(L.add?(L.gain/L.add).toFixed(1):'')+T(' 倍','× that year’s additions'):T('一年的收益','in one year')]].map(function(a){return '<div><small>'+a[0]+'</small><b>'+a[1]+'</b><em>'+a[2]+'</em></div>'}).join('');
 var y5=dbl?Math.floor(n/dbl):0;$('s_dbl').hidden=!dbl||dbl>80;$('h_dbl').textContent=T('每 '+dbl.toFixed(1)+' 年翻一倍','It doubles every '+dbl.toFixed(1)+' years');$('t_dbl').textContent=T('只看最开始的 '+M(p||1)+'，一分钱不加。'+(y5?n+' 年里能翻 '+y5+' 次。':n+' 年还不够翻一次。'),'Only the first '+M(p||1)+', nothing added. '+(y5?yr(n)+' is enough for '+y5+(y5>1?' doublings.':' doubling.'):yr(n)+' is not enough for one doubling.'));
 var d=n>=20?5:n>=8?2:1,W=[0,1,2,3].map(function(i){return {d:i*d,v:n-i*d>0?fv(p,m,g,r,f,n-i*d):0}}).filter(function(x){return n-x.d>0});C.W=W;var w=W[Math.min(2,W.length-1)];
 $('s_late').hidden=W.length<2;$('h_late').textContent=T('晚 '+w.d+' 年开始，最后少 '+M(L.bal-w.v),'Start '+yr(w.d)+' later and end with '+M(L.bal-w.v)+' less');$('t_late').textContent=T('都在第 '+n+' 年收手，每月投的一样多，只是开始得晚。','Everyone stops in year '+n+' and adds the same each month; some just start later.');
 $('h_grid').textContent=T('多赚一点、多放几年，差多少','A little more return, a few more years');$('t_grid').textContent=T('其他条件不变。点任意一格，就换成它。','Everything else stays the same. Click any cell to use it.');
 $('yt').innerHTML='<tr>'+[T('年','Year'),T('当年投','Added'),T('当年赚','Growth'),T('一共投','Put in'),T('年末有','Balance'),T('扣通胀','Real')].map(function(h){return '<th>'+h+'</th>'}).join('')+'</tr>'+R.slice(1).map(function(o){return '<tr><td>'+o.y+'</td>'+[o.add,o.gain,o.inv,o.bal,o.real].map(function(v){return '<td>'+K.F(v)+'</td>'}).join('')+'</tr>'}).join('');
 size(fresh)}

function geo(w,h){var L=w<560?50:58;return {L:L,w:w-L-6,top:14,h:h-40,x:function(t){return L+t/C.n*(w-L-6)}}}
function chart(w,h){var R=C.R,g=geo(w,h),z=w<560?10.5:12,need=C.mode==='fv'?0:C.t,mx=Math.max(R[C.n].bal,need,1)*1.06,o='',st=K.nice(mx,w<560?3:4);function y(v){return g.top+g.h*(1-v/mx)}
 for(var v=0;v<=mx;v+=st)o+=ln(g.L,y(v),g.L+g.w,y(v),K.RULE)+tx(g.L-8,y(v)+4,M(v),z,500,DIM,'end');
 function up(k){return R.map(function(r){return [g.x(r.y),y(r[k])]})}var zero=[[g.x(0),y(0)],[g.x(C.n),y(0)]],B=up('bal'),I=up('inv'),n=C.n,L=R[n];
 var pos=L.bal>L.inv,room=K.room(w,h);if(pos)o+=K.area(B,I,VIO,';fill-opacity:.92');o+=K.area(pos?I:B,zero,BLU,';fill-opacity:.92')+K.path(B,TX,2);if(C.inf>0)o+=K.path(up('real'),AMB,2,';stroke-dasharray:5 4');
 if(need)o+=ln(g.L,y(need),g.L+g.w,y(need),K.SKY,1.5,'2 4')+tx(g.L+8,y(need)-7,T('目标 ','Target ')+M(need),z+1,700,K.SKY);
 /* names sit inside their own area, where it is tall enough */
 var t=n*.86,i0=Math.floor(t),at=function(k){return R[i0][k]+(R[Math.min(n,i0+1)][k]-R[i0][k])*(t-i0)},a=y(at('inv')),b=y(at('bal')),c=y(0);if(c-a>22)o+=tx(g.x(t),(a+c)/2+5,T('你投的','Put in'),z+2,700,'#fff','middle');if(a-b>26)o+=tx(g.x(t),Math.min(a-10,(a+b)/2+12),T('复利赚的','Growth'),z+2,700,'#fff','middle');
 var x=R.filter(function(r){return r.y&&r.bal-r.inv>r.inv})[0];if(x&&x.y<n){var X=g.x(x.y),Y=y(x.bal),s=T('第 '+x.y+' 年起，赚的比投的多','Year '+x.y+': growth takes over'),hw=K.wide(s,z+1);o+=ln(X,Y,X,y(0),'#fff',1.2,'3 3')+'<circle cx="'+X.toFixed(1)+'" cy="'+Y.toFixed(1)+'" r="4.5" style="fill:#fff;stroke:#0c0d20;stroke-width:2"/>'+tx(Math.max(g.L+hw+4,X-10),Math.max(14,Y-12),s,z+1,700,TX,'end');room.put([Math.max(g.L+hw+4,X-10)-hw,Y-34,X+4,Y])}
 if(C.inf>0&&n>5){var ds=T('虚线：扣掉通胀','Dashed: after inflation'),dw=K.wide(ds,z+.5);[.4,.3,.5,.6,.7,.8].some(function(k){var q=Math.round(n*k),X=g.x(q)-8,Y=y(R[q].bal)-12;if(X-dw>g.L+4&&Y>16&&room.free([X-dw,Y-14,X,Y+4])){o+=tx(X,Y,ds,z+.5,700,AMB,'end');return true}})}
 var sy=[1,2,5,10,20].filter(function(k){return n/k<=w/(w<560?52:80)})[0]||20;for(var i=0;i<=n;i+=sy)o+=tx(g.x(i),h-5,i?T(i+' 年','Yr '+i):T('现在','Now'),z,500,DIM,i===n?'end':i?'middle':'start');return o}

/* squares whose areas double */
function doubling(w){var sm=w<560,p=C.p||1,k=sm?5:6,gap=sm?8:18,u=0,i;for(i=0;i<k;i++)u+=Math.pow(2,i/2);var s=(w-gap*(k-1))/u,top=s*Math.pow(2,(k-1)/2),cap=sm?210:330;if(top>cap){s*=cap/top;top=cap}var x=(w-s*u-gap*(k-1))/2,h=top+50,o='';
 for(i=0;i<k;i++){var a=s*Math.pow(2,i/2),yrs=C.dbl*i,ok=yrs<=C.n,z=Math.max(sm?10:12,Math.min(30,a*.17)),t=M(p*Math.pow(2,i));o+=ok?bx(x,top-a,a,a,VIO,4,';fill-opacity:'+(.45+.55*i/(k-1)).toFixed(2)):bx(x+1,top-a+1,a-2,a-2,'none',4,';stroke:'+VIO+';stroke-width:1.5;stroke-dasharray:4 4');var inside=K.wide(t,z)<a-8;
  o+=inside?tx(x+a/2,top-a/2+z*.36,t,z,800,ok?'#fff':MID,'middle'):tx(x+a/2,top-a-8,t,sm?10:12,700,TX,'middle');o+=tx(x+a/2,top+21,i?T(yrs.toFixed(yrs<10?1:0)+(sm&&i<2?'':' 年'),'Yr '+yrs.toFixed(yrs<10?1:0)):T('现在','Now'),sm?10.5:13,700,ok?TX:DIM,'middle');x+=a+gap}
 return {h:h,html:o}}
function later(w,lt){var W=C.W,sm=w<560,L=sm?0:150,rh=sm?74:62,mx=W[0].v||1,o='',ink=lt?'#15162f':TX,mid=lt?'#4b4d78':MID,h=W.length*rh-(sm?22:18);
 W.forEach(function(q,i){var y=i*rh+(sm?20:0),bw=(w-L)*q.v/mx,own=C.R.length&&sim(C.p,C.m,C.g,C.r,C.f,C.n-q.d,0)[C.n-q.d].inv,iw=Math.min(bw,(w-L)*own/mx),t=i?T('晚 '+q.d+' 年',yr(q.d)+' later'):T('现在开始','Start now'),v=M(q.v);
  o+=tx(0,sm?y-7:y+29,t,sm?13.5:16,700,ink);if(i)o+=bx(L,y,w-L,44,'none',5,';stroke:'+(lt?'#b9b2e0':K.RULE)+';stroke-width:1;stroke-dasharray:4 4');o+=bx(L,y,iw,44,lt?'#1f86a8':BLU,5)+bx(L+iw+(iw?2:0),y,bw-iw-(iw?2:0),44,lt?'#7a4fd0':VIO,5);
  var z=sm?15:18,vw=K.wide(v,z);o+=bw>vw+24?tx(L+bw-12,y+29,v,z,800,'#fff','end'):tx(L+bw+10,y+29,v,z,800,ink);if(i){var s=T('少 ','')+M(W[0].v-q.v)+T('',' less');if(w-L-bw>K.wide(s,13)+(bw>vw+24?24:vw+34))o+=tx(w-12,y+28,s,13,700,mid,'end');else if(sm)o+=tx(w,y-7,s,12.5,700,mid,'end')}
 });return {h:h,html:o}}
function table(w){var sm=w<560,n=C.n,Y=(sm?[10,20,30]:[5,10,15,20,25,30,40]).filter(function(y){return y!==n}).concat(n).sort(function(a,b){return a-b}),r0=C.r*100,R=[-3,-2,-1,0,1,2,3].map(function(d){return +(r0+d).toFixed(4)}).filter(function(x){return x>=0||x===r0}),V=R.map(function(r){return Y.map(function(y){return fv(C.p,C.m,C.g,r/100,C.f,y)})}),all=[].concat.apply([],V),lo=Math.log(Math.max(1,Math.min.apply(0,all))),hi=Math.log(Math.max(2,Math.max.apply(0,all)));
 function hue(v){var t=(Math.log(Math.max(1,v))-lo)/(hi-lo||1),a=[32,35,74],b=[190,164,244];return ['rgb('+a.map(function(q,i){return Math.round(q+(b[i]-q)*t)}).join(',')+')',t>.64?'#0c0d20':'#f0f1ff']}return {Y:Y,R:R,V:V,hue:hue}}
function rt(r){return +r.toFixed(2)+'%'}
function grid(){var q=table($('grid').parentNode.clientWidth),r0=+(C.r*100).toFixed(4);$('grid').innerHTML='<tr><th></th>'+q.Y.map(function(y){return '<th class="'+(y===C.n?'me':'')+'">'+T(y+' 年',y+' yrs')+'</th>'}).join('')+'</tr>'+q.R.map(function(r,i){return '<tr><th class="'+(r===r0?'me':'')+'">'+rt(r)+'</th>'+q.Y.map(function(y,j){var h=q.hue(q.V[i][j]);return '<td class="'+(r===r0&&y===C.n?'me':'')+'"><button type="button" data-r="'+r+'" data-n="'+y+'" style="background:'+h[0]+';color:'+h[1]+'">'+M(q.V[i][j])+'</button></td>'}).join('')+'</tr>'}).join('')}
function size(fresh){if(!C)return;K.fit($('big'));var e=$('ch'),w=e.clientWidth,h=e.clientHeight;e.setAttribute('viewBox','0 0 '+w+' '+h);e.innerHTML='<g class="rv">'+chart(w,h)+'</g><g id="xh"></g>';K.sweep(e,fresh);if(!$('s_dbl').hidden){w=K.wd('dbl');K.put('dbl',doubling(w),w)}if(!$('s_late').hidden){w=K.wd('late');K.put('late',later(w,true),w)}grid()}
K.onwidth(function(){size()});

S=K.state(['mode','t','p','m','r','n','f','g','inf','cur'],render,function(i){return i===MODE[$('mode').value]||i==='t'&&$('mode').value==='fv'});
$('mode_s').onclick=function(e){var b=e.target.closest('button');if(!b)return;$('mode').value=b.dataset.v;['m','r','n'].forEach(function(i){$(i).readOnly=false});S.go()};
$('grid').onclick=function(e){var b=e.target.closest('button');if(!b)return;$('mode').value='fv';S.set('r',+(+b.dataset.r).toFixed(2));S.set('n',b.dataset.n);S.go()};
$('ch').addEventListener('pointermove',function(e){if(!C)return;var b=this.getBoundingClientRect(),g=geo(b.width,b.height),t=Math.round((e.clientX-b.left-g.L)/g.w*C.n);if(t<0||t>C.n)return out();var r=C.R[t];$('xh').innerHTML=ln(g.x(t),g.top,g.x(t),g.top+g.h,TX,1);
 Z.tip(e,'<b>'+(t?T('第 '+t+' 年','Year '+t):T('现在','Now'))+'　'+M(r.bal)+'</b><br>'+T('你投的 ','Put in ')+M(r.inv)+'<br>'+T('复利赚的 ','Growth ')+M(r.bal-r.inv)+(C.inf>0?'<br>'+T('扣掉通胀 ','After inflation ')+M(r.real):''))});
function out(){var x=$('xh');if(x)x.innerHTML='';Z.tip(null)}$('ch').addEventListener('pointerleave',out);

var none=T('先把数字填好。','Fill in the numbers first.'),F='zx-compound';
function deal(){return T('先投 '+M(C.p)+'，每月再投 '+M(C.m)+'，年化 '+rt(C.r*100),M(C.p)+' to start, '+M(C.m)+' a month, '+rt(C.r*100)+' a year')}
K.pic('main',T('钱怎么长大','how the money grows'),F,function(){if(!C)return none;var L=C.R[C.n];return {title:C.mode==='years'?T('攒到 '+M(C.t)+'，要 '+C.n+' 年',M(C.t)+' takes '+yr(C.n)):T('放 '+C.n+' 年，能变成多少','What '+yr(C.n)+' can do'),num:[M(L.bal),T('复利赚 ','growth ')+M(L.bal-L.inv),K.SKY,T('自己投 ','put in ')+M(L.inv)],sub:deal(),legend:[[T('你投的','Put in'),BLU],[T('复利赚的','Growth'),VIO]].concat(C.inf>0?[[T('扣掉通胀','After inflation'),AMB,true]]:[]),plot:function(w,wide){var h=wide?390:330;return {h:h,html:chart(w,h),cls:'pc'}}}});
K.pic('dbl',T('翻倍','doubling'),F,function(){if(!C)return none;return {title:$('h_dbl').textContent,sub:T('年化 ','At ')+rt(C.r*100)+T('，只看最开始的 ',' a year, the first ')+M(C.p||1),plot:function(w){var q=doubling(w);return {h:q.h,html:q.html,cls:'pc'}}}});
K.pic('late',T('晚开始的代价','the cost of starting late'),F,function(){if(!C)return none;return {title:$('h_late').textContent,sub:deal()+T('，都在第 '+C.n+' 年收手',', all stopping in year '+C.n),legend:[[T('自己投的','Put in'),BLU],[T('复利赚的','Growth'),VIO]],plot:function(w){var q=later(w);return {h:q.h,html:q.html,cls:'pc'}}}});
K.pic('grid',T('收益率和年限','return and years'),F,function(){if(!C)return none;return {title:$('h_grid').textContent,sub:T('先投 '+M(C.p)+'，每月再投 '+M(C.m),M(C.p)+' to start, '+M(C.m)+' a month'),plot:function(w){var q=table(w),L=48,cw=(w-L)/q.Y.length,rh=w<560?40:44,o='',r0=+(C.r*100).toFixed(4);q.Y.forEach(function(y,j){o+=tx(L+cw*(j+.5),14,T(y+' 年',y+' yrs'),13,700,y===C.n?TX:DIM,'middle')});
 q.R.forEach(function(r,i){var y=24+i*rh;o+=tx(0,y+rh/2+4,rt(r),13,700,r===r0?TX:DIM);q.Y.forEach(function(t,j){var h=q.hue(q.V[i][j]),me=r===r0&&t===C.n;o+=bx(L+cw*j+1.5,y+1.5,cw-3,rh-3,h[0],3,me?';stroke:#fff;stroke-width:3':'')+tx(L+cw*(j+.5),y+rh/2+5,M(q.V[i][j]),w<560?12:14,700,h[1],'middle')})});return {h:26+q.R.length*rh,html:o,cls:'pc'}}}});
})(Z,K);
