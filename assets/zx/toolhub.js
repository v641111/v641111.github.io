/* /calculator/: p money now, m saved each month, x spent a year. The five sums follow compound.js, fire.js, portfolio.js,
   freedom.js and living.js with those pages' own starting settings, so a click opens the same answer. */
(function(Z,K){var $=Z.$,T=Z.T,Y=T('¥','$'),tx=K.tx,ln=K.ln,bx=K.bx,TX=K.TX,MID=K.MID,DIM=K.DIM,VIO=K.VIO,SKY=K.SKY,BLU=K.BLU,C;
function M(v){return K.M(v,Y)}
function yr(n){return n+T(' 年',n===1?' year':' years')}
function say(i,q,v,d){$('q_'+i).textContent=q;$('v_'+i).textContent=v;$('d_'+i).textContent=d}
function link(i,q){var a=$('t_'+i);a.href=a.pathname+'?'+Object.keys(q).map(function(k){return k+'='+q[k]}).join('&')}
function render(){var p=K.num('p'),m=K.num('m'),x=K.num('x'),t,b;
 var c=[{b:p,i:p}];b=p;for(t=1;t<=360;t++){b=b*(1+.07/12)+m;if(t%12===0)c.push({b:b,i:p+m*t})}
 var inc=x+m*12,goal=x/.04,A=p,f=[p];for(t=0;A<goal&&t<70;t++){A=A*1.05+(inc*Math.pow(1.01,t)-x);f.push(A)}
 var w=p,g=1.04/1.02,run=0;if(!x||(w-x)*g>=w-1e-9)run=null;else for(;run<100&&w>=x-1e-9;run++)w=(w-x)*g;
 var B=D.mix.t.map(function(k,i){return {t:k,v:p*D.mix.L[i]+m*D.mix.A[i],i:p+m*k}}),e=B[B.length-1],H=D.pl[0],O=D.pl[1],mo=x/12;
 C={p:p,m:m,x:x,c:c,f:f,hit:A>=goal,goal:goal,run:run,B:B,mo:mo};var L=c[30];
 say('c',T('每年赚 7%，放 30 年后有','At 7% a year, after 30 years'),M(L.b),T('自己投 '+M(L.i)+'，复利赚 '+M(L.b-L.i),M(L.i)+' put in, '+M(L.b-L.i)+' of growth'));link('c',{p:p,m:m});
 say('f',T('想不上班，还要存','Until you can stop working'),!x?'—':C.hit?f.length<2?T('现在就够','Ready now'):yr(f.length-1):T('70 年不够','Over 70 years'),x?T('攒够 '+M(goal)+'，每年取 4% 花',M(goal)+' saved, 4% taken out a year'):T('先填一年要花多少','Enter your spending first'));link('f',{a:p,inc:inc,exp:x,rexp:x});
 say('b',T('六成美股四成美债，从 '+D.mix.y+' 年投到现在','60% US stocks, 40% bonds, since '+D.mix.y),M(e.v),T('一共投入 '+M(e.i)+'，中间最深跌过 '+D.mix.dd+'%',M(e.i)+' put in; the deepest fall was '+D.mix.dd+'%'));link('b',{p:p,m:m});
 say('r',T('从今天起没有收入，能用','With no income from today'),run===null?T('花不完','For good'):run>=100?T('100 年','100 years'):run?yr(run):T('不到 1 年','Under a year'),T('钱每年赚 4%，花费每年涨 2%','Money earns 4%, spending rises 2%'));
 say('l',T('每月 '+M(mo)+' 的日子，搬到'+O.n+'要','A '+M(mo)+' a month life in '+O.n+' costs'),K.F(mo/H.p*O.p,O.y),T('按汇率只能换到 '+K.F(mo/H.f*O.f,O.y),'The exchange rate gives you '+K.F(mo/H.f*O.f,O.y)));link('l',{ca:H.i,cb:O.i,amt:Math.round(mo)});
 draw()}

function comp(w,h){var R=C.c,mx=R[30].b*1.04||1,x=function(t){return t/30*w},y=function(v){return h-v/mx*(h-6)},o='',b=[],i=[],z=[[0,h],[w,h]];R.forEach(function(r,t){b.push([x(t),y(r.b)]);i.push([x(t),y(r.i)])});
 o+=K.area(b,i,VIO)+K.area(i,z,BLU)+K.path(b,TX,2.5);var q=R[26];if(y(q.i)<h-26)o+=tx(x(26),(y(q.i)+h)/2+5,T('自己投的','Put in'),13,700,'#fff','middle');if(y(q.i)-y(q.b)>40)o+=tx(x(26),(y(q.i)+y(q.b))/2+16,T('复利赚的','Growth'),13,700,'#fff','middle');
 [10,20].forEach(function(t){o+=ln(x(t),y(R[t].b),x(t),h,'#fff',1,'2 4')+'<circle cx="'+x(t)+'" cy="'+y(R[t].b).toFixed(1)+'" r="4.5" style="fill:#fff"/>'+tx(x(t)-10,y(R[t].b)-12,T('第 '+t+' 年 ','Year '+t+' ')+M(R[t].b),13,700,TX,'end')});return o}
function fire(w,h){var F=C.f,n=Math.max(1,F.length-1),mx=Math.max(C.goal,F[n]||0)*1.16||1,x=function(t){return t/n*(w-30)},y=function(v){return h-Math.max(0,v)/mx*h},p=F.map(function(v,t){return [x(t),y(v)]}),o='',gy=y(C.goal);if(!C.x)return '';
 if(p.length>1)o+=K.area(p,[[0,h],[p[n][0],h]],'#fff',';fill-opacity:.2')+K.path(p,'#fff',3);o+=ln(0,gy,w,gy,'#fff',1.5,'3 5')+tx(24,gy-9,T('目标 ','Target ')+M(C.goal),13,700,'#fff');if(C.hit&&p.length>1)o+='<circle cx="'+p[n][0]+'" cy="'+p[n][1].toFixed(1)+'" r="8" style="fill:#fff;stroke:#5a35a8;stroke-width:4"/>';return o}
function back(w,h){var B=C.B,n=B[B.length-1].t,mx=Math.max.apply(0,B.map(function(b){return b.v}))*1.05||1,x=function(t){return t/n*w},H=h-26,y=function(v){return H-v/mx*H},p=B.map(function(b){return [x(b.t),y(b.v)]}),q=B.map(function(b){return [x(b.t),y(b.i)]}),o=K.area(p,[[0,H],[w,H]],SKY,';fill-opacity:.22')+K.path(p,SKY,2.5)+K.path(q,TX,1.5,';stroke-dasharray:3 4');
 [2000,2010,2020].forEach(function(a){var t=(a-D.mix.y)*12-D.mix.m;o+=tx(x(t),h-8,a,12,500,MID,'middle')});return o}
/* one square a year, up to fifty */
function yearsOf(w,h){var c=10,s=Math.min((w-48+4)/c,(h-14)/5),o='',n=C.run===null?50:C.run;for(var i=0;i<50;i++)o+=bx(24+i%c*s,h-20-s*(5-Math.floor(i/c))+4,s-4,s-4,i<n?SKY:'#262a55',3);return o}
function live(w,h){var P=D.pl,o='',r=(h-8)/P.length,mx=Math.max.apply(0,P.map(function(q){return q.l})),L=T(74,84),bw=w-48-L-T(96,92);P.forEach(function(q,i){var y=i*r,v=bw*q.l/mx,me=!i;o+=tx(24,y+r/2+4,q.n.replace(/^the /,''),13,me?800:500,'#15162f')+bx(24+L,y+r/2-6,v,12,me?'#7a4fd0':q.l>P[0].l?'#c4711a':'#1f86a8',2)+tx(w-24,y+r/2+4,K.F(C.mo/P[0].p*q.p,q.y),13,700,'#15162f','end')});return o}
function draw(){[['c',comp],['f',fire],['b',back],['r',yearsOf],['l',live]].forEach(function(a){var e=$('g_'+a[0]),b=e.getBoundingClientRect(),w=e.clientWidth||b.width,h=e.clientHeight||b.height;if(!w||!h)return;e.setAttribute('viewBox','0 0 '+w+' '+h);e.innerHTML=a[1](w,h)})}
K.onwidth(draw);if(document.fonts)document.fonts.ready.then(function(){if(C)draw()});
K.state(['p','m','x'],render);
})(Z,K);
