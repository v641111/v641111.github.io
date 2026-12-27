/* /calculator/fire-cashflow.html: a life laid out in cards, one column a year. Three parts: SIM, the sums (scripts/check_cashflow.py
   does them again on its own); ART, the pictures on the cards; then the table, the hand and the walk through the years. */
/* One life, year by year, in today's money. No page code in here, so the checks can run it on its own.
   P: age end a t4 r4 inc sv svt(T|R) exp bar r ssa ss free tax   (rates as fractions)
   S: [{age,k}] in order, k = w (full-time) b (barista) o (not working); each lasts until the next one starts
   E: [{k,age,v,n}]  events */
var SIM=(function(){
var OPEN=60,PEN=.1;                       /* 401(k) money is free to take from 59½; before that 10% more goes to the tax office */
function tax(x,P){return Math.max(0,x-P.free)*P.tax}
/* how much to take out of an account that is taxed as income, so that `need` is left after tax and penalty */
function gross(need,base,P,pen){var room=Math.max(0,P.free-base),k0=1-pen,k1=1-pen-P.tax;return need<=room*k0?need/k0:room+(need-room*k0)/k1}
function stageAt(S,age){var k=S[0].k;for(var i=0;i<S.length;i++)if(S[i].age<=age)k=S[i].k;return k}
function year(B,age,k,E,P){
 var on=E.filter(function(e){return age>=e.age&&age<e.age+e.n}),has=function(q){return on.filter(function(e){return e.k===q})},sum=function(q){return has(q).reduce(function(s,e){return s+e.v},0)};
 var idle=has('gap').length||has('fired').length,w=k==='w'&&!idle?P.inc+sum('raise'):0,b=k==='b'&&!idle?P.bar:0,s=age>=P.ssa?P.ss:0,x=sum('win');
 var spend=Math.max(0,P.exp-sum('cheap')),extra=sum('baby')+sum('big')+sum('ill');
 function go(c){var inc=w+b+.85*s-(P.svt==='T'?c:0),t=tax(inc,P);return {c:c,inc:inc,t:t,net:w+b+s+x-t-c-spend-extra}}
 var c=Math.min(P.sv,w),q=go(c);if(q.net<0&&-q.net>B.a)q=go(0);
 var y={age:age,k:k,idle:!!idle,w:w,b:b,s:s,x:x,spend:spend,extra:extra,tax:q.t,pen:0,s4:q.c,sa:0,da:0,dt:0,dr:0,short:0},a=B.a,t=B.t,r=B.r,need=Math.max(0,-q.net),inc=q.inc,g,m;
 function fromTrad(cap){if(need<=.5||t<=0)return;var pen=age<OPEN?PEN:0;g=Math.min(gross(need,inc,P,pen),t,cap);if(g<=0)return;m=tax(inc+g,P)-tax(inc,P);y.tax+=m;y.pen+=pen*g;y.dt+=g;t-=g;inc+=g;need-=g-m-pen*g}
 function fromA(){g=Math.min(need,a);a-=g;y.da+=g;need-=g}
 function fromRoth(){if(need<=.5||r<=0)return;var pen=age<OPEN?PEN:0;g=Math.min(need/(1-pen),r);r-=g;y.dr+=g;y.pen+=pen*g;need-=g*(1-pen)}
 if(need>0){if(age>=OPEN){fromTrad(Math.max(0,P.free-inc));fromA();fromRoth();fromTrad(1/0)}else{fromA();fromTrad(1/0);fromRoth()}}
 y.short=need>.5?need:0;y.sa=Math.max(0,q.net);
 var cr=has('crash'),G=cr.length?cr.reduce(function(z,e){return z*(1-e.v/100)},1):1+P.r;
 y.a=a*G+y.sa;y.t=t*G+(P.svt==='T'?q.c:0);y.r=r*G+(P.svt==='R'?q.c:0);y.G=G;return y}
function run(S,E,P){var B={a:P.a,t:P.t4,r:P.r4},Y=[],out=null;for(var g=P.age;g<P.end;g++){var y=year(B,g,stageAt(S,g),E,P);Y.push(y);if(y.short&&out===null)out=g;B=y}return {Y:Y,out:out,left:B.a+B.t+B.r}}
/* the earliest age at which make(age) lasts to the end; null when none does */
function first(make,E,P,lo,hi){for(var x=lo;x<=hi;x++)if(run(make(x),E,P).out===null)return x;return null}
return {run:run,first:first,stageAt:stageAt,tax:tax,gross:gross,OPEN:OPEN}})();

/* card pictures, all drawn here */
var ART=(function(){
function win(x,y,on){return '<rect x="'+x+'" y="'+y+'" width="4" height="5" fill="'+(on?'#ffe39a':'#ffffff33')+'"/>'}
function tower(x,y,w,h,c,seed){var s='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+c+'"/>';for(var r=0;r*9+6<h-4;r++)for(var k=0;k*8+4<w-4;k++)s+=win(x+4+k*8,y+6+r*9,(seed=(seed*31+7)%11)<5);return s}
var A={
w:'<svg viewBox="0 0 112 92" preserveAspectRatio="xMidYMax slice"><circle cx="86" cy="22" r="9" fill="#fff" opacity=".85"/><g opacity=".45"><rect x="4" y="46" width="20" height="50" fill="#0d2c57"/><rect x="82" y="50" width="26" height="46" fill="#0d2c57"/></g>'+tower(16,34,24,62,'#143a6d',3)+tower(43,16,28,80,'#0e2d58',5)+tower(74,40,22,56,'#143a6d',8)+'<path d="M57 16V6" stroke="#0e2d58" stroke-width="2.5"/><circle cx="57" cy="6" r="2" fill="#ff8a70"/></svg>',
b:'<svg viewBox="0 0 112 92" preserveAspectRatio="xMidYMax slice"><path d="M44 30c-5-6 5-9 0-17M57 27c-5-6 5-10 0-18M70 30c-5-6 5-9 0-17" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".65"/><rect y="80" width="112" height="14" fill="#5a2f16"/><ellipse cx="55" cy="80" rx="38" ry="5" fill="#fff4e4"/><path d="M82 46h7a10 10 0 010 20h-9" fill="none" stroke="#fff4e4" stroke-width="6"/><path d="M28 38h55v20c0 13-9 20-19 20H47c-10 0-19-7-19-20z" fill="#fff4e4"/><ellipse cx="55.5" cy="38" rx="27.5" ry="6.5" fill="#fff4e4"/><ellipse cx="55.5" cy="38.5" rx="23.5" ry="4.7" fill="#7a431f"/><path d="M55.5 41.5c-9-2.6-6-5.6-3-5 1.5.2 3 1.3 3 1.3s1.5-1.100 3-1.3c3-.6 6 2.400-3 5z" fill="#fbe3c0"/></svg>',
o:'<svg viewBox="0 0 112 92" preserveAspectRatio="xMidYMax slice"><circle cx="38" cy="58" r="17" fill="#ffe9b8"/><rect y="60" width="112" height="34" fill="#5a3fae"/><path d="M22 66h32M27 72h22M32 78h12" stroke="#ffe9b8" stroke-width="2.5" stroke-linecap="round" opacity=".8"/><path d="M62 92c6-12 20-17 50-17v19H62z" fill="#f3d3a2"/><path d="M88 80c2-17 0-32-7-46" fill="none" stroke="#3a2370" stroke-width="4.5" stroke-linecap="round"/><path d="M81 34c-8-9-19-9-26-2 9-2 17-1 26 2zM81 34c-4-12-13-17-23-16 9 3 16 8 23 16zM81 34c2-12 11-18 21-16-9 3-15 8-21 16zM81 34c8-7 20-6 26 4-9-4-17-5-26-4zM81 34c-10 0-16 6-17 14 5-7 10-11 17-14zM81 34c9 2 14 8 14 17-4-8-8-13-14-17z" fill="#3a2370"/></svg>'};
function ic(d){return '<svg viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">'+d+'</svg>'}
A.gap=ic('<path d="M4 18l24-11-8 21-5-8z"/><path d="M15 20l13-13"/>');
A.fired=ic('<path d="M5 13h22v14H5z"/><path d="M5 13l3-5h16l3 5M16 8V4M12 18h8"/>');
A.baby=ic('<path d="M5 15h22a11 9 0 01-22 0zM16 15V5a11 10 0 0111 10M5 15L3 9"/><circle cx="11" cy="27" r="1.8"/><circle cx="21" cy="27" r="1.8"/>');
A.big=ic('<path d="M4 15L16 5l12 10M7 13v14h18V13M13 27v-8h6v8"/>');
A.ill=ic('<path d="M12 5h8v7h7v8h-7v7h-8v-7H5v-8h7z"/>');
A.crash=ic('<path d="M4 7l8 8 5-4 11 14M28 17v8h-8"/>');
A.cheap=ic('<path d="M16 28s9-8.5 9-15a9 9 0 00-18 0c0 6.5 9 15 9 15z"/><circle cx="16" cy="13" r="3.2"/>');
A.win=ic('<path d="M5 12h22v5H5zM7 17v10h18V17M16 12v15M16 12c-8 0-8-7-4-7 3 0 4 7 4 7s1-7 4-7c4 0 4 7-4 7z"/>');
A.raise=ic('<path d="M4 27h6v-7h6v-6h6V7h6M20 7h8v8"/>');
return A})();

(function(Z,K){
var $=Z.$,T=Z.T,M=K.M,F=K.F,tx=K.tx,ln=K.ln,bx=K.bx,MID=K.MID,DIM=K.DIM,TX=K.TX;
/* an age, a span of years, the end of a sentence */
function A(a){return T(a+' 岁',String(a))}function yrs(n){return n+T(' 年',n===1?' year':' years')}var DOT=T('。','.');
var C={w:'#2f9fd0',b:'#e8a453',s:'#7cd6f0',a:'#8a68e4',t:'#e0609a',r:'#f7b3cd',x:'#f0f1ff',go:'#6a6ea6',tax:'#ff8a70'};
var LIFE={w:{n:T('上班','Work'),d:T('拿全职工资','Full-time pay')},b:{n:T('咖啡师','Barista'),d:T('少赚点，轻松点','Easier, less pay')},o:{n:T('不上班','Not working'),d:T('靠存款生活','Live on savings')}};
/* v = how much, st = one step of it, y = years, d = its label, f = the whole of it in words; v and y can be changed on the table */
function per(a,b){return function(v){return T(a+' '+M(v),b.replace('#',M(v)))}}function nopay(){return T('一年没工资','no pay for a year')}
var EV={gap:{n:T('歇一年','Year off'),v:0,y:1,f:nopay},baby:{n:T('生孩子','New baby'),v:20000,st:5000,y:18,d:T('每年多花','Cost a year'),f:per('每年多花','# a year')},big:{n:T('大笔开支','Big bill'),v:80000,st:10000,y:1,d:T('花掉','Cost'),f:per('花掉','costs #')},cheap:{n:T('搬去便宜处','Cheaper city'),v:15000,st:5000,y:10,d:T('每年少花','Saved a year'),f:per('每年少花','saves # a year'),c:'good'},
 crash:{n:T('股市大跌','Crash'),v:30,st:5,y:1,d:T('跌','Fall'),f:function(v){return T('跌 '+v+'%','down '+v+'%')},c:'bad'},win:{n:T('意外之财','Windfall'),v:50000,st:10000,y:1,d:T('进账','Amount'),f:per('进账','# in'),c:'good'},
 fired:{n:T('被裁员','Laid off'),v:0,y:1,f:nopay,c:'bad'},ill:{n:T('生一场病','Illness'),v:60000,st:10000,y:1,d:T('花掉','Cost'),f:per('花掉','costs #'),c:'bad'},raise:{n:T('升职加薪','Pay rise'),v:20000,st:5000,y:10,d:T('每年多赚','Extra a year'),f:per('每年多赚','# more a year'),c:'good'}};
var HAND=['gap','baby','big','cheap','crash','win'],LUCK=['fired','ill','crash','win','raise'],YRS={gap:1,baby:1,cheap:1,fired:1,raise:1};
function eff(k,v){return EV[k].f(v)}
var Y0=new Date().getFullYear(),P={},S=[],E=[],plan='b',PL={},R=null,cur=0,sel=null,pop=null,uid=1,tm=0,svt='T',msg='',drag=null,kt=0;
var IDS=['age','end','a','t4','r4','inc','sv','exp','bar','r','ssa','ss','free','tax'];
/* the cards in the address: s = b (a plan) or 30w.41b.58o, e = baby.33.20000.18_crash.47.30.1, k = R for a Roth 401(k) */
(function(){var q=new URLSearchParams(location.search),s=q.get('s')||'',m=s.match(/\d+[wbo]/g);if(/^[wbo]$/.test(s))plan=s;else if(m){plan=null;S=m.map(function(x){return {age:parseInt(x,10),k:x.slice(-1)}})}if(q.get('k')==='R')svt='R';
 (q.get('e')||'').split('_').slice(0,40).forEach(function(x){var p=x.split('.'),v=+p[2],n=+p[3];if(EV[p[0]]&&+p[1]>0&&v>=0&&n>=1)E.push({id:uid++,k:p[0],age:Math.round(p[1]),v:v,n:Math.round(n)})})})();
function save(){clearTimeout(kt);kt=setTimeout(function(){var q=new URLSearchParams(location.search);function put(k,v){if(v)q.set(k,v);else q.delete(k)}put('s',plan?plan==='b'?'':plan:S.map(function(x){return x.age+x.k}).join('.'));put('e',E.map(function(e){return [e.k,e.age,e.v,e.n].join('.')}).join('_'));put('k',svt==='R'?'R':'');var s=q.toString();history.replaceState(null,'',location.pathname+(s?'?'+s:''))},450)}

/* ---- the rules ---- */
function read(){var n=K.num;P={svt:svt};IDS.forEach(function(i){P[i]=Math.max(0,n(i))});P.age=Math.min(99,Math.max(16,Math.round(P.age)));P.end=Math.min(110,Math.max(P.age+2,Math.round(P.end)));P.ssa=Math.round(P.ssa);P.r=n('r')/100;P.tax=Math.min(.9,P.tax/100)}
function tidy(s){s=s.filter(function(q){return q.age<P.end}).sort(function(a,b){return a.age-b.age});var i=0;while(i+1<s.length&&s[i+1].age<=P.age)i++;s=s.slice(i);if(!s.length)s=[{k:'w'}];s[0]={age:P.age,k:s[0].k};return s.filter(function(q,j){return !j||q.k!==s[j-1].k})}
function seq(l){return tidy(l.filter(function(q,i){return !l[i+1]||l[i+1][0]>q[0]}).map(function(q){return {age:q[0],k:q[1]}}))}
function mk(p,x){return p==='b'?seq([[P.age,'w'],[x,'b'],[60,'o']]):seq([[P.age,'w'],[x,'o']])}
function plans(){var top=Math.min(P.end-1,80);PL={w:P.age<65&&P.end>65?65:null,b:P.age<59&&P.end>60?SIM.first(function(x){return mk('b',x)},E,P,P.age,59):null,o:SIM.first(function(x){return mk('o',x)},E,P,P.age,top)}}
/* the first job kept until y, whatever came before y gone */
function work(y){var k=SIM.stageAt(S,y);return tidy([{age:P.age,k:'w'},{age:y,k:k}].concat(S.filter(function(q){return q.age>y})))}
function hint(){var L=S[S.length-1],ok=R.out===null;if(L.k!=='o')return ok?T('打一张“不上班”，看看最早能几岁停下。','Play a Not working card to see how early you can stop.'):T('一直工作也不够花，试试每年少花一点。','Work alone does not cover it. Try spending a little less.');
 var pre=S.slice(0,-1),x=SIM.first(function(x){return tidy(pre.filter(function(q){return q.age<x}).concat({age:x,k:'o'}))},E,P,P.age,Math.min(P.end-1,80));
 if(x===null){var y=S.length>2&&S[0].k==='w'?SIM.first(work,E,P,S[1].age+1,Math.min(P.end-1,80)):null;return y===null?T('光靠推迟不够，试试每年少花一点。','Stopping later is not enough. Try spending a little less.'):T('先上班到 '+y+' 岁，后面就够用了。','Work full-time to '+y+' and the rest is covered.')+' <button type="button" data-wk="'+y+'">'+T('挪过去','Do it')+'</button>'}if(x===L.age)return ok?T('再早一年不上班，钱就不够了。','Stop a year earlier and it runs out.'):'';
 return (ok?T('其实 '+x+' 岁就可以不上班。','You could stop at '+x+'.'):T('推迟到 '+x+' 岁再不上班，就够用了。','Stop at '+x+' instead and it lasts.'))+' <button type="button" data-mv="'+x+'">'+T('挪过去','Do it')+'</button>'}
function word(r){return r.out===null?T('够用到 '+P.end+' 岁','Lasts to '+P.end):T(r.out+' 岁花光','Broke at '+r.out)}

function calc(){read();S=tidy(S);E=E.filter(function(e){return e.age>=P.age&&e.age<P.end});plans();if(plan&&PL[plan]!==null)S=mk(plan,PL[plan]);else if(!S.length||plan){plan=null}R=SIM.run(S,E,P);cur=Math.min(cur,R.Y.length-1);save()}
function all(){stop();calc();draw()}
function draw(){answer();board();bill();tell();if($('ytd').open)table()}

function answer(){var c={w:0,b:0,o:0};R.Y.forEach(function(y){c[y.k]++});$('ans').className='ans'+(R.out===null?'':' lost');$('big').textContent=word(R);
 $('gain').innerHTML=(R.out===null?T(P.end+' 岁时还剩 <b>'+M(R.left)+'</b>。','<b>'+M(R.left)+'</b> left at '+P.end+'. '):T('后面 '+(P.end-R.out)+' 年没着落。',yrs(P.end-R.out)+' not covered. '))+['w','b','o'].filter(function(k){return c[k]}).map(function(k){return T(LIFE[k].n+' <b>'+c[k]+'</b> 年',LIFE[k].n+' <b>'+c[k]+'</b>')}).join(T('，',', '))+T('。',' years.')+'<br>'+hint();
 [['w',T('干到 65 岁','Work to 65')],['b',T('咖啡师自由','Barista FIRE')],['o',T('提早不上班','Stop early')]].forEach(function(q){var b=$('p_'+q[0]),x=PL[q[0]];b.disabled=x===null;b.className=plan===q[0]?'on':'';b.innerHTML=q[1]+(q[0]==='w'?'':x===null?'<b>'+T('做不到','not yet')+'</b>':'<b>'+(x<=P.age?T('现在就行','now'):T(x+' 岁起','from '+x))+'</b>')})}

/* ---- the table ---- */
var G={};
function geo(W){var w=W||$('bd').clientWidth,sm=w<560;G={w:w,sm:sm,L:sm?46:56,n:R.Y.length};G.cw=(w-G.L-10)/G.n;G.x=function(i){return G.L+i*G.cw}}
function ages(){var z=G.sm?10.5:12,o='',step=[1,2,5,10,20].filter(function(k){return G.cw*k>=(G.sm?30:34)})[0]||20;for(var a=Math.ceil(P.age/step)*step;a<P.end;a+=step)o+=tx(G.x(a-P.age)+G.cw/2,15,a+(a===Math.ceil(P.age/step)*step?T(' 岁',''):''),z,500,DIM,'middle');return o}
function flags(h){var o='';[[SIM.OPEN,T('401k 能取了','401(k) opens'),'end'],[P.ssa,T('领退休金','Pension starts'),'start',1]].forEach(function(q){if(q[0]<=P.age||q[0]>=P.end)return;var x=G.x(q[0]-P.age),e=q[2];if(q[3]&&q[0]<SIM.OPEN)e='end';o+=ln(x,4,x,h,MID,1,'2 4')+tx(x+(e==='end'?-6:6),13,q[1],G.sm?10.5:12,500,MID,e)});return o}
function wealth(h){var Y=R.Y,top=22,b=h-6,tot=[P.a+P.t4+P.r4].concat(Y.map(function(y){return y.a+y.t+y.r})),mx=Math.max.apply(0,tot)*1.06||1,o='',st=K.nice(mx,3),y=function(v){return b-(b-top)*v/mx},z=G.sm?10.5:12;
 for(var v=0;v<=mx;v+=st)o+=ln(G.L,y(v),G.w-10,y(v),K.RULE)+tx(G.L-7,y(v)+4,M(v),z,500,DIM,'end');
 var B=[{a:P.a,t:P.t4,r:P.r4}].concat(Y),lo=B.map(function(q,i){return [G.x(i),y(0)]}),acc=B.map(function(){return 0});
 ['a','t','r'].forEach(function(k){if(!B.some(function(q){return q[k]>0}))return;var up=B.map(function(q,i){acc[i]+=q[k];return [G.x(i),y(acc[i])]});o+=K.area(up,lo,C[k]);lo=up});
 o+=K.path(lo,'#fff',2)+flags(h);return o}
var IN=[['w','w'],['b','b'],['s','s'],['x','x'],['da','a'],['dt','t'],['dr','r']],OUT=[['go','go'],['tx','tax'],['sa','a'],['s4','4']];
function flow(h){var Y=R.Y,o='',z=G.sm?10.5:12,mx=1,g=Math.min(3,G.cw*.2),mid,half=(h-10)/2;Y.forEach(function(y){y.go=y.spend+y.extra;y.tx=y.tax+y.pen;mx=Math.max(mx,y.go+y.tx+y.sa+y.s4)});mx*=1.04;mid=5+half;
 var st=K.nice(mx,2),sy=function(v){return v/mx*half};for(var v=st;v<=mx;v+=st)o+=ln(G.L,mid-sy(v),G.w-10,mid-sy(v),K.RULE)+ln(G.L,mid+sy(v),G.w-10,mid+sy(v),K.RULE)+tx(G.L-7,mid-sy(v)+4,'+'+M(v),z,500,DIM,'end')+tx(G.L-7,mid+sy(v)+4,'−'+M(v),z,500,DIM,'end');
 Y.forEach(function(y,i){var x=G.x(i)+g/2,w=G.cw-g,u=mid-1,d=mid+1;IN.forEach(function(q){var t=sy(y[q[0]]);if(t<.3)return;u-=t;o+=bx(x,u,w,Math.max(.5,t-.8),C[q[1]],1)});if(y.short){var s=sy(y.short);u-=s;o+='<rect x="'+x.toFixed(1)+'" y="'+u.toFixed(1)+'" width="'+w.toFixed(1)+'" height="'+s.toFixed(1)+'" rx="1" style="fill:none;stroke:'+C.tax+';stroke-width:1.2"/>'}
  OUT.forEach(function(q){var t=sy(y[q[0]]);if(t<.3)return;o+=bx(x,d,w,Math.max(.5,t-.8),q[1]==='4'?C[P.svt==='T'?'t':'r']:C[q[1]],1);d+=t})});
 return o+ln(G.L,mid,G.w-10,mid,'#fff',1)}
function board(){geo();var h1=G.sm?130:136,h2=G.sm?170:158;
 [['v1',h1,wealth],['v2',h2,flow],['v3',22,ages]].forEach(function(q){var s=$(q[0]);s.setAttribute('viewBox','0 0 '+G.w+' '+q[1]);s.style.height=q[1]+'px';s.innerHTML=q[2](q[1])});
 $('lane').innerHTML=S.map(function(q,i){var to=S[i+1]?S[i+1].age:P.end,x=G.x(q.age-P.age),w=(to-q.age)*G.cw-2;return '<button type="button" class="sc '+q.k+(w<34?' s1 s2':w<92?' s1':'')+(pop&&pop.t==='s'&&pop.i===i?' sel':'')+'" data-i="'+i+'" style="left:'+(x+1).toFixed(1)+'px;width:'+w.toFixed(1)+'px" aria-label="'+LIFE[q.k].n+T('，'+q.age+' 岁到 '+to+' 岁',', age '+q.age+' to '+to)+'">'+ART[q.k].replace('xMidYMax slice','xMidYMax meet')+'<span>'+LIFE[q.k].n+'<em>'+(w<200?T(q.age+' 岁起','from '+q.age):T(q.age+' 到 '+to+' 岁，'+(to-q.age)+' 年',q.age+' to '+to+', '+yrs(to-q.age)))+'</em></span>'+(i?'<u></u>':'')+'</button>'}).join('');
 var row=[],need=0;$('evl').innerHTML=E.slice().sort(function(a,b){return a.age-b.age}).map(function(e){var x=Math.min(G.w-24,G.x(e.age-P.age)+G.cw/2),k=0,bw=G.sm?28:33;while(row[k]!==undefined&&x-row[k]<bw)k++;row[k]=x;need=Math.max(need,k);var end=Math.min(P.end,e.age+e.n);
  return (e.n>1?'<i class="sn" style="left:'+x.toFixed(1)+'px;width:'+Math.max(0,G.x(end-P.age)-x).toFixed(1)+'px;top:'+(17+k*42)+'px"></i>':'')+'<button type="button" class="ev '+(EV[e.k].c||'')+(pop&&pop.t==='e'&&pop.id===e.id?' sel':'')+'" data-e="'+e.id+'" style="left:'+x.toFixed(1)+'px;top:'+k*42+'px" aria-label="'+EV[e.k].n+T('，'+e.age+' 岁',', age '+e.age)+'">'+ART[e.k]+'</button>'}).join('')||'<p>'+T('事件牌放这里','Event cards go here')+'</p>';$('evl').style.height=(44+need*42)+'px';
 var bot=$('evl').offsetHeight+16,cl=$('col');cl.style.left=G.x(cur).toFixed(1)+'px';cl.style.width=Math.max(3,G.cw).toFixed(1)+'px';cl.style.bottom=bot+'px';$('drop').style.bottom=bot+'px';
 var de=$('dead');de.hidden=R.out===null;if(R.out!==null){de.style.left=G.x(R.out-P.age).toFixed(1)+'px';de.style.bottom=bot+'px'}
 popup();if(live)where()}
function at(e){var b=$('bd').getBoundingClientRect();return Math.max(0,Math.min(G.n-1,Math.floor((e.clientX-b.left-G.L)/G.cw)))}
function over(e){var b=$('bd').getBoundingClientRect();return e.clientX>=b.left&&e.clientX<=b.right&&e.clientY>=b.top&&e.clientY<=b.bottom}
function shade(k,i){var d=$('drop');if(!k){d.style.display='none';return}var a=P.age+i,to;if(LIFE[k])to=till(k,a);else to=Math.min(P.end,a+EV[k].y);d.style.display='block';d.style.left=G.x(i)+'px';d.style.width=Math.max(4,(to-a)*G.cw)+'px';d.firstChild.textContent=T(a+' 岁'+(LIFE[k]?'起':'')+(LIFE[k]||EV[k]).n,(LIFE[k]||EV[k]).n+(LIFE[k]?' from ':' at ')+a);
 var b=d.firstChild,w=b.offsetWidth/2,c=G.x(i)+(to-a)*G.cw/2;b.style.marginLeft=(c-w<4?4-(c-w):c+w>G.w-4?G.w-4-(c+w):0)+'px'}

/* ---- playing a card ---- */
/* a way of living lasts until the next card; work laid over years off is a five-year job, then off again */
function till(k,a){var to=P.end;S.forEach(function(q){if(q.age>a)to=Math.min(to,q.age)});return k!=='o'&&SIM.stageAt(S,a)==='o'?Math.min(to,a+5):to}
function put(k,i){var a=P.age+i;stop();if(LIFE[k]){var here=SIM.stageAt(S,a),to=till(k,a),back=to<P.end&&!S.some(function(q){return q.age===to})?[{age:to,k:here}]:[];S=S.filter(function(q){return q.age!==a}).concat({age:a,k:k},back).sort(function(x,y){return x.age-y.age});S=tidy(S);plan=null;msg=here===k?T(a+' 岁本来就是“'+LIFE[k].n+'”。','Age '+a+' is already '+LIFE[k].n+'.'):''}
 else{var e={id:uid++,k:k,age:a,v:EV[k].v,n:EV[k].y};E.push(e);if(plan){plan=null}pop={t:'e',id:e.id};msg=''}
 cur=i;pick(null);all()}
function pick(k){sel=k;[].forEach.call(document.querySelectorAll('.cd'),function(c){c.classList.toggle('on',c.dataset.k===k);if(c.dataset.k)c.setAttribute('aria-pressed',c.dataset.k===k)});$('bd').classList.toggle('arm',!!k);if(!k)shade(null);if(R)tell();if(k){var q=$('lane').getBoundingClientRect();if(q.top<80||q.bottom>innerHeight-20)$('lane').scrollIntoView({block:'center',behavior:'smooth'})}}
function tell(){$('say2').innerHTML=sel?T('再点时间轴上的年份，放下“<b>'+(LIFE[sel]||EV[sel]).n+'</b>”。','Now click a year to place <b>'+(LIFE[sel]||EV[sel]).n+'</b>.'):msg||(matchMedia('(pointer:coarse)').matches?T('点一张牌，再点时间轴上的年份。','Tap a card, then tap a year on the table.'):T('把牌拖到时间轴上，或者先点牌、再点年份。','Drag a card onto the years, or click the card and then a year.'))}
function luck(){stop();var was=word(R),k,a,c,i=0;do{k=LUCK[Math.floor(Math.random()*LUCK.length)];c=R.Y.filter(function(y){return k==='fired'||k==='raise'?y.k==='w':y.age<P.end-3});i++}while(!c.length&&i<40);if(!c.length)return;a=c[Math.floor(Math.random()*c.length)].age;var e={id:uid++,k:k,age:a,v:EV[k].v,n:EV[k].y};plan=null;pop=null;E.push(e);cur=a-P.age;calc();var now=word(R);
 msg=T('抽到 <b>'+EV[k].n+'</b>：'+a+' 岁，'+eff(k,e.v)+'。'+(was===now?'还是'+now+'。':'从“'+was+'”变成“<b>'+now+'</b>”。'),'You drew <b>'+EV[k].n+'</b> at '+a+': '+eff(k,e.v)+'. '+(was===now?'Still “'+now+'”.':'From “'+was+'” to “<b>'+now+'</b>”.'))+'<button type="button" data-undo="'+e.id+'">'+T('放回去','Put it back')+'</button>';draw();var el=document.querySelector('[data-e="'+e.id+'"]');if(el)el.classList.add('fl')}

/* ---- the small panel for a card on the table ---- */
function stp(l,k,v){return '<div class="r"><span>'+l+'</span><span class="st"><button type="button" data-d="'+k+'-" aria-label="'+l+T(' 减',', less')+'">−</button><b>'+v+'</b><button type="button" data-d="'+k+'+" aria-label="'+l+T(' 加',', more')+'">+</button></span></div>'}
function popup(){var p=$('pop'),h='',x,q;if(pop&&pop.t==='s'&&!S[pop.i]||pop&&pop.t==='e'&&!E.some(function(e){return e.id===pop.id}))pop=null;if(!pop){p.hidden=true;return}
 if(pop.t==='s'){q=S[pop.i];x=G.x(q.age-P.age);var to=S[pop.i+1]?S[pop.i+1].age:P.end;h='<h3>'+LIFE[q.k].n+'</h3>'+(q.k==='w'?T('一年 '+M(P.inc),M(P.inc)+' a year'):q.k==='b'?T('一年 '+M(P.bar),M(P.bar)+' a year'):T('靠存款和退休金','Savings and pension'))+(pop.i?stp(T('从几岁开始','From age'),'a',A(q.age)):'')+(S[pop.i+1]?stp(T('到几岁','To age'),'z',A(to)):'')+(S.length>1?'<button type="button" class="rm">'+T('收回这张牌','Take this card back')+'</button>':'')}
 else{q=E.filter(function(e){return e.id===pop.id})[0];x=G.x(q.age-P.age);h='<h3>'+EV[q.k].n+'</h3>'+stp(T('几岁','At age'),'a',A(q.age))+(EV[q.k].st?stp(EV[q.k].d,'v',q.k==='crash'?q.v+'%':M(q.v)):'')+(YRS[q.k]?stp(T('持续','Lasts'),'n',yrs(q.n)):'')+'<button type="button" class="rm">'+T('收回这张牌','Take this card back')+'</button>'}
 p.innerHTML='<button type="button" class="x" aria-label="'+T('关上','Close')+'">×</button>'+h;p.hidden=false;p.style.left=Math.max(6,Math.min(G.w-242,x-40))+'px';p.style.top=Math.max(6,(pop.t==='s'?$('lane').offsetTop:$('evl').offsetTop)-p.offsetHeight-8)+'px'}
$('pop').onclick=function(ev){var b=ev.target.closest('button');if(!b)return;ev.stopPropagation();if(b.className==='x'){pop=null;board();return}
 var s=pop.t==='s',e=s?S[pop.i]:E.filter(function(q){return q.id===pop.id})[0];
 if(b.className==='rm'){if(s){S.splice(pop.i,1);S[0].age=P.age}else E=E.filter(function(q){return q!==e});pop=null}
 else{var d=b.dataset.d,g=d[1]==='+'?1:-1;if(s){var j=d[0]==='a'?pop.i:pop.i+1;shift(j,S[j].age+g)}else if(d[0]==='a')e.age=Math.max(P.age,Math.min(P.end-1,e.age+g));else if(d[0]==='n')e.n=Math.max(1,Math.min(60,e.n+g));else e.v=Math.max(EV[e.k].st,Math.min(e.k==='crash'?90:1e8,e.v+g*EV[e.k].st))}
 plan=null;msg='';all()};
function shift(j,a){if(j<1)return;S[j].age=Math.max(S[j-1].age+1,Math.min((S[j+1]?S[j+1].age:P.end)-1,a))}

/* ---- the year's bill ---- */
function doing(y){return y.idle&&y.k!=='o'?T('没在工作','No job'):LIFE[y.k].n}
function li(c,n,v){return v>.5?'<li><span><i style="background:'+c+'"></i>'+n+'</span><b>'+F(v)+'</b></li>':''}
function bill(){var y=R.Y[cur],a4=C[P.svt==='T'?'t':'r'],i=y.w+y.b+y.s+y.x+y.da+y.dt+y.dr;$('yh').innerHTML=T(y.age+' 岁','Age '+y.age)+'<small>'+(Y0+cur)+T(' 年，',', ')+doing(y)+'</small>';
 $('yl').innerHTML='<li class="h"><span>'+T('进来','Money in')+'</span><b>'+F(i)+'</b></li>'+li(C.w,T('工资','Pay'),y.w)+li(C.b,T('咖啡师工资','Barista pay'),y.b)+li(C.s,T('退休金','Pension'),y.s)+li(C.x,T('意外之财','Windfall'),y.x)+li(C.a,T('从投资里取','From investments'),y.da)+li(C.t,T('从传统 401k 取','From traditional 401(k)'),y.dt)+li(C.r,T('从 Roth 401k 取','From Roth 401(k)'),y.dr)+
 '<li class="h"><span>'+T('出去','Money out')+'</span><b>'+F(i+y.short)+'</b></li>'+li(C.go,T('生活开支','Living costs'),y.spend)+li(C.go,T('事件开支','Event costs'),y.extra)+li(C.tax,T('税','Tax'),y.tax)+li(C.tax,T('提前取 401k 罚金','Early 401(k) penalty'),y.pen)+li(C.a,T('存进投资','Into investments'),y.sa)+li(a4,T('存进 401k','Into 401(k)'),y.s4)+(y.short?'<li style="color:#ff8a70"><span><i style="background:none;border:1.5px solid #ff8a70"></i>'+T('还差','Not covered')+'</span><b style="color:#ff8a70">'+F(y.short)+'</b></li>':'')+'<li class="h"><span>'+T('年底一共有','Year-end total')+'</span><b>'+F(y.a+y.t+y.r)+'</b></li>'}
function go(i){cur=Math.max(0,Math.min(R.Y.length-1,i));$('col').style.left=G.x(cur).toFixed(1)+'px';bill()}

/* ---- walking through the years: a piece hops along, what lies ahead stays covered ---- */
var live=false,on=false,SP=[1,2,5],sp=0,CALM=matchMedia('(prefers-reduced-motion:reduce)').matches,seen=null,roll=0;
function start(){return P.a+P.t4+P.r4}
function wealthAt(i){if(i<0)return start();var y=R.Y[i];return y.a+y.t+y.r}
function facts(i){var y=R.Y[i],inc=y.w+y.b+y.s+y.x,out=y.spend+y.extra+y.tax+y.pen-y.short,net=wealthAt(i);return {inc:inc,out:out+y.short,gain:net-wealthAt(i-1)-inc+out,net:net}}
/* what is worth stopping for in year i */
function news(i){var y=R.Y[i],p=R.Y[i-1],n=[];if(y.short&&!(p&&p.short))return [T('钱花光了','The money runs out')];
 if(p&&p.k!==y.k)n.push(y.k==='o'?T('不上班了','You stop working'):y.k==='b'?T('去做咖啡师','You become a barista'):T('回去上班','Back to full-time work'));E.forEach(function(e){if(e.age===y.age)n.push(EV[e.k].n+T('，',', ')+eff(e.k,e.v))});
 if(p&&y.age===P.ssa&&y.s)n.push(T('开始领退休金','Pension starts'));if(p&&y.age===SIM.OPEN&&p.t+p.r>1)n.push(T('401k 能取了','401(k) opens'));
 if(p&&y.pen&&!R.Y.slice(0,i).some(function(q){return q.pen}))n.push(T('提前动用 401k','First early 401(k) withdrawal'));else if(p&&p.a>1&&y.a<1)n.push(T('投资花完了','Investments are used up'));
 [1e6,2e6,5e6,1e7].forEach(function(m){if(wealthAt(i)>=m&&!R.Y.slice(0,i).some(function(q,j){return wealthAt(j)>=m})&&wealthAt(-1)<m)n.push(T('净资产过了 '+M(m),'Net worth passes '+M(m)))});return n.slice(0,2)}
function sg(v){return (v>0?'+':'')+F(Math.round(v))}
function face(i,f){var y=R.Y[i];$('hn').textContent=F(Math.round(f.net));$('hi').textContent=sg(f.inc);$('ho').textContent=f.out>.5?'−'+F(Math.round(f.out)):F(0);$('hg').textContent=sg(f.gain);$('ha').innerHTML='<b>'+T(y.age+' 岁','Age '+y.age)+'</b><span>'+(Y0+i)+T(' 年','')+'</span>'}
function where(){var x=G.x(cur)+G.cw/2,t=$('tok'),h=$('hud'),top=$('bd').getBoundingClientRect().top,v1=$('v1').getBoundingClientRect().top-top,v3=$('v3').getBoundingClientRect().top-top,c=$('cover');t.style.left=x.toFixed(1)+'px';t.style.top=(v3-14)+'px';var w=h.offsetWidth,l=x+20;if(l+w>G.w-8)l=x-w-20;h.style.left=Math.max(6,l).toFixed(1)+'px';h.style.top=(v1+(G.sm?14:20))+'px';
 c.style.left=G.x(cur+1).toFixed(1)+'px';c.style.top=v1+'px';c.style.height=(v3-v1)+'px'}
function walk(i,ms){var from=seen||{inc:0,out:0,gain:0,net:start()},to=facts(i),n=news(i),y=R.Y[i],t0=Date.now(),dur=CALM?0:Math.min(420,ms*.6);$('bd').style.setProperty('--tt',Math.min(.28,ms*.0006).toFixed(3)+'s');go(i);seen=to;where();
 $('hw').textContent=n.join(T('；','; '));$('hud').classList.toggle('hot',n.length>0);$('hud').classList.toggle('out',y.short>0);
 clearInterval(roll);function put(){var q=dur?Math.min(1,(Date.now()-t0)/dur):1,e=1-Math.pow(1-q,3),f={};Object.keys(to).forEach(function(k){f[k]=from[k]+(to[k]-from[k])*e});face(i,f);if(q===1)clearInterval(roll)}put();if(dur)roll=setInterval(put,30);
 if(!CALM){$('tok').firstChild.animate([{transform:'none'},{transform:'translateY(-20px) scale(1.06)',offset:.45},{transform:'none',offset:.85},{transform:'scale(1.12,.86)',offset:.93},{transform:'none'}],{duration:Math.min(380,ms*.6),easing:'ease-out'});
  E.forEach(function(e){if(e.age===y.age){var el=document.querySelector('[data-e="'+e.id+'"]');if(el)el.animate([{transform:'none'},{transform:'scale(1.55)'},{transform:'none'}],600)}});
  if(i&&R.Y[i-1].k!==y.k)[].forEach.call(document.querySelectorAll('.sc'),function(c){if(S[+c.dataset.i].age===y.age)c.animate([{filter:'none'},{filter:'brightness(1.5)'},{filter:'none'}],700)})}
 return n.length>0}
function label(){$('play').textContent=on?'❚❚ '+T('停一下','Pause'):live?$('bd').classList.contains('done')?'▶ '+T('再走一遍','Again'):'▶ '+T('接着走','Go on'):'▶ '+T('过一生','Live it')}
function last(){return R.out!==null?R.out-P.age:R.Y.length-1}
function step(i){var ms=760/SP[sp],hot=walk(i,ms);if(i>=last()){on=false;tm=0;$('bd').classList.add('done');$('hud').classList.add('hot');$('hw').textContent=R.out===null?word(R):T('钱花光了，这年还差 ','Broke, short by ')+M(R.Y[i].short);label();return}
 tm=setTimeout(function(){if(on)step(cur+1)},hot?ms*2.4:ms)}
function pause(){on=false;clearTimeout(tm);tm=0;label()}
/* leaves the walk and shows the whole table again */
function stop(){if(!live)return;pause();live=false;clearInterval(roll);$('bd').classList.remove('live','done');label()}
$('play').onclick=function(){if(on)return pause();pop=null;popup();if(!live||$('bd').classList.contains('done')){seen=null;cur=0;$('bd').classList.remove('done')}else cur=Math.min(cur+1,last());live=on=true;$('bd').classList.add('live');label();
 var b=$('bd').getBoundingClientRect();var off=G.sm?118:84;if(b.top<off-4||b.bottom>innerHeight)window.scrollBy({top:b.top-off,behavior:CALM?'auto':'smooth'});step(cur)};
$('spd').onclick=function(){sp=(sp+1)%SP.length;this.textContent=SP[sp]+'×'};
$('hx').onclick=function(){stop()};
function hopTo(i){$('bd').classList.remove('done');pause();walk(Math.max(0,Math.min(last(),i)),760)}
$('prev').onclick=function(){live?hopTo(cur-1):go(cur-1)};$('next').onclick=function(){live?hopTo(cur+1):go(cur+1)};

function table(){$('yt').innerHTML='<tr>'+T('年份 年龄 在做什么 工资 退休金 从投资取 从_401k_取 花掉 税和罚金 存起来 年底一共有','Year Age Doing Pay Pension From_investments From_401(k) Spent Tax_and_penalty Saved Year-end_total').split(' ').map(function(x){return '<th>'+x.replace(/_/g,' ')+'</th>'}).join('')+'</tr>'+R.Y.map(function(y){var n=function(v){return v>.5?F(v):'—'};return '<tr'+(y.short?' class="no2"':'')+'><td>'+(Y0+y.age-P.age)+'</td><td>'+y.age+'</td><td>'+doing(y)+'</td><td>'+n(y.w+y.b)+'</td><td>'+n(y.s)+'</td><td>'+n(y.da)+'</td><td>'+n(y.dt+y.dr)+'</td><td>'+n(y.spend+y.extra)+'</td><td>'+n(y.tax+y.pen)+'</td><td>'+n(y.sa+y.s4)+'</td><td>'+F(y.a+y.t+y.r)+'</td></tr>'}).join('')}
$('ytd').addEventListener('toggle',function(){if(this.open)table()});

/* ---- the hand ---- */
$('life').innerHTML=['w','b','o'].map(function(k){return '<button type="button" class="cd '+k+'" data-k="'+k+'"><span class="art">'+ART[k]+'</span><b>'+LIFE[k].n+'</b><small>'+LIFE[k].d+'</small></button>'}).join('');
$('evs').innerHTML=HAND.map(function(k){return '<button type="button" class="cd '+(EV[k].c||'')+'" data-k="'+k+'">'+ART[k]+'<b>'+EV[k].n+'</b><small>'+T(k==='crash'||k==='gap'?eff(k,EV[k].v):EV[k].d.replace('每年','')+' '+M(EV[k].v),k==='gap'?'No pay':k==='crash'?'Down 30%':k==='win'?'+'+M(EV[k].v):M(EV[k].v)+(YRS[k]?' a year':''))+'</small></button>'}).join('')+'<button type="button" class="cd luck" id="luck"><i>?</i><b>'+T('抽运气','Luck')+'</b></button>';
$('luck').onclick=luck;
document.querySelector('.hs').addEventListener('pointerdown',function(e){var c=e.target.closest('.cd');if(!c||!c.dataset.k||e.button)return;drag={t:'c',k:c.dataset.k,x:e.clientX,y:e.clientY,el:c,touch:e.pointerType==='touch'}});
document.querySelector('.hs').addEventListener('click',function(e){var c=e.target.closest('.cd');if(c&&c.dataset.k&&!c.moved)pick(sel===c.dataset.k?null:c.dataset.k);if(c)c.moved=false});
document.querySelector('.hs').addEventListener('dragstart',function(e){e.preventDefault()});
$('bd').addEventListener('pointerdown',function(e){if(e.button||e.target.closest('.pop,#play,#spd,#hud'))return;var s=e.target.closest('.sc'),v=e.target.closest('.ev');drag=sel?null:s?{t:'s',i:+s.dataset.i,x:e.clientX,y:e.clientY,a:S[+s.dataset.i].age}:v?{t:'e',id:+v.dataset.e,x:e.clientX,y:e.clientY}:null});
document.addEventListener('pointermove',function(e){if(!drag){if(sel&&R&&e.pointerType!=='touch')shade(over(e)?sel:null,at(e));return}
 if(!drag.on&&Math.abs(e.clientX-drag.x)+Math.abs(e.clientY-drag.y)<7)return;
 if(drag.t==='c'){if(drag.touch){drag=null;return}if(!drag.on){drag.on=true;drag.el.moved=true;stop();var g=drag.g=drag.el.cloneNode(true);g.className+=' ghost';g.style.width=drag.el.offsetWidth+'px';g.style.margin=0;document.body.appendChild(g);g.style.position='fixed'}drag.g.style.left=e.clientX+'px';drag.g.style.top=e.clientY+'px';shade(over(e)?drag.k:null,at(e));return}
 if(!drag.on){drag.on=true;stop();pop=null}
 if(drag.t==='s'){if(!drag.i){drag.on=false;return}var o=S[drag.i].age;shift(drag.i,drag.a+Math.round((e.clientX-drag.x)/G.cw));if(S[drag.i].age!==o){plan=null;msg='';cur=S[drag.i].age-P.age;all()}}
 else{var ev=E.filter(function(q){return q.id===drag.id})[0],a=P.age+at(e);if(ev&&ev.age!==a){ev.age=a;plan=null;msg='';cur=a-P.age;all()}}});
document.addEventListener('pointerup',function(e){var d=drag;drag=null;if(d&&d.g){d.g.remove();shade(null);if(over(e))put(d.k,at(e));return}
 if(!R||e.button||!e.target.closest('#bd')||e.target.closest('.pop'))return;if(d&&d.on)return;if(sel){put(sel,at(e));return}if(live&&!d&&!e.target.closest('button')){hopTo(at(e));return}if(e.target.closest('#play,#spd,#hud'))return;stop();pop=d&&d.t==='s'?{t:'s',i:d.i}:d&&d.t==='e'?{t:'e',id:d.id}:null;cur=at(e);bill();board()});
document.addEventListener('pointercancel',function(){if(drag&&drag.g)drag.g.remove();drag=null;shade(null)});
/* the keyboard: a press on a card on the table */
$('bd').addEventListener('click',function(e){if(e.detail)return;var s=e.target.closest('.sc'),v=e.target.closest('.ev');if(!s&&!v)return;pop=s?{t:'s',i:+s.dataset.i}:{t:'e',id:+v.dataset.e};board();var f=$('pop').querySelector('.st button')||$('pop').querySelector('button');f.focus()});
document.addEventListener('keydown',function(e){if(e.key==='Escape'){pick(null);if(pop){pop=null;board()}}else if(e.key==='Enter'&&sel&&document.activeElement.dataset.k===sel){e.preventDefault();put(sel,cur)}});
$('say2').onclick=function(e){var u=e.target.dataset.undo;if(!u)return;E=E.filter(function(q){return q.id!==+u});msg='';all()};
$('gain').onclick=function(e){var x=e.target.dataset.mv,y=e.target.dataset.wk;if(y){S=work(+y);plan=null;pop=null;cur=+y-P.age;all();return}if(!x)return;var L=S.pop();S=tidy(S.filter(function(q){return q.age<+x}).concat({age:+x,k:L.k}));plan=null;pop=null;cur=Math.max(0,+x-P.age);all()};
['w','b','o'].forEach(function(k){$('p_'+k).onclick=function(){plan=k;pop=null;msg='';stop();calc();cur=S[1]?S[1].age-P.age:0;draw()}});
$('clr').onclick=function(){E=[];plan='b';pop=null;msg='';cur=0;stop();all()};
function sw(){[].forEach.call(document.querySelectorAll('.two button'),function(b){b.className=b.dataset.v===svt?'on':'';b.setAttribute('aria-pressed',b.dataset.v===svt)})}
document.querySelector('.two').onclick=function(e){if(e.target.dataset.v){svt=e.target.dataset.v;sw();all()}};sw();
K.onwidth(function(){if(R)board()});
K.state(IDS,function(){all()});

/* the shared picture: the two charts and the cards under them; none of the numbers typed in */
function strip(){var o='',z=G.sm?11:13,L=[],ink={w:'#2b69a8',b:'#b8713a',o:'#7450c4'};S.forEach(function(q,i){var to=S[i+1]?S[i+1].age:P.end,x=G.x(q.age-P.age)+1,w=(to-q.age)*G.cw-2,n=LIFE[q.k].n,a=q.age+'–'+to;o+=bx(x,0,w,46,ink[q.k],6);if(K.wide(n,z+1)+12<w)o+=tx(x+w/2,20,n,z+1,700,'#fff','middle');if(K.wide(a,z-1)+8<w)o+=tx(x+w/2,37,a,z-1,500,'#fff','middle')});
 E.slice().sort(function(a,b){return a.age-b.age}).forEach(function(e){var x=G.x(e.age-P.age)+G.cw/2,n=EV[e.k].n+' '+e.age,w=K.wide(n,z-1)+14,l=x+w>G.w-4?x-w:x-5,k=0;while(L[k]!==undefined&&L[k]>l-4)k++;if(k>3)return;L[k]=l+w;var y=66+k*20;o+='<circle cx="'+x.toFixed(1)+'" cy="'+(y-4)+'" r="3.5" style="fill:'+(EV[e.k].c==='bad'?C.tax:EV[e.k].c==='good'?C.s:'#fff')+'"/>'+(l<x-6?tx(x-8,y,n,z-1,500,MID,'end'):tx(x+8,y,n,z-1,500,MID))});return {h:50+(L.length?L.length*20+6:0),html:o}}
K.pic('main',T('我的牌局','my hand'),'zx-fire-cashflow',function(){if(!R)return T('先把数字填好。','Fill in the numbers first.');var n={w:0,b:0,o:0};R.Y.forEach(function(y){n[y.k]++});
 return {title:T('我的 FIRE 现金流','My FIRE cash flow'),num:[word(R),'',R.out===null?C.s:C.tax,['w','b','o'].filter(function(k){return n[k]}).map(function(k){return LIFE[k].n+' '+yrs(n[k])}).join(T('，',', '))],legend:[[T('投资','Investments'),C.a],[T('传统 401k','Traditional 401(k)'),C.t],['Roth 401k',C.r],[T('工资','Pay'),C.w],[T('咖啡师','Barista'),C.b],[T('退休金','Pension'),C.s]],
 plot:function(w,wide){var h1=wide?150:130,h2=wide?160:150,o,s;geo(w);try{s=strip();o=low(wealth(h1),0)+low(flow(h2),h1+10)+low(ages(),h1+h2+12)+low(s.html,h1+h2+36)}finally{geo()}return {h:h1+h2+36+s.h,html:o,cls:'pc'}}}});
/* moves shapes drawn from zero down by d; the picture's tracer reads coordinates only, no transforms */
function low(s,d){if(!d)return s;return s.replace(/ (y|y1|y2|cy)="(-?[\d.]+)"/g,function(m,k,v){return ' '+k+'="'+(+v+d).toFixed(1)+'"'}).replace(/ d="([^"]+)"/g,function(m,p){return ' d="'+p.replace(/([ML])(-?[\d.]+) (-?[\d.]+)/g,function(q,c,x,y){return c+x+' '+(+y+d).toFixed(1)})+'"'})}
})(Z,K);
