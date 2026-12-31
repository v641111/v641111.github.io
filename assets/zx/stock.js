/* Charts of the individual stock pages. All words and figures are in the HTML already; D holds only what the charts draw. */
(function(Z){
var $=Z.$,T=Z.T,pc=Z.pc,cl=Z.cl,css=getComputedStyle(document.documentElement),UP=css.getPropertyValue('--up').trim(),DN=css.getPropertyValue('--dn').trim(),SY=D.cur||'';
/* series arrive as a start date and the day gaps between points, one digit each */
function open(s){if(!s)return;if(s.d){s.p=s.a;return s}var t=Date.parse(s.s+'T12:00Z'),d=[s.s];s.k.split('').forEach(function(k){t+=k*864e5;d.push(new Date(t).toISOString().slice(0,10))});s.d=d;s.p=s.p||s.a;return s}
/* A-share pages keep their weekly history in a block of its own, which tomorrow's build reads back */
if(D.hd){var hd=JSON.parse($('hd').textContent),z=null;D.w={d:hd.d,a:hd.p.map(function(v){return z=v||z||hd.p.filter(Boolean)[0]})};D.pe=hd.e.map(function(v){return v>0?+v.toFixed(1):null})}
var W=open(D.w),Q=open(D.d);
function day(s){return Z.zh?+s.slice(0,4)+' 年 '+ +s.slice(5,7)+' 月 '+ +s.slice(8)+' 日':new Date(s+'T12:00Z').toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})}
function mon(s,y){return (y&&s.slice(5,7)==='01'?s.slice(0,4)+T(' 年 ',' '):'')+T(+s.slice(5,7)+' 月',new Date(s+'T12:00Z').toLocaleDateString('en-US',{month:'short',timeZone:'UTC'}))}
/* prices under a dollar need more decimals, and a coin can cost 0.0000031 */
function P(v){return Z.fmt(v,v>=1e4?0:v>=1||!v?2:v>=.01?4:2-Math.floor(Math.log(v)/Math.LN10+1e-9))}
function px(v){return SY+P(v)}
/* every chart is sized in real pixels so text never stretches */
var pic=null;/* while set, the chart is drawn into it at its size instead of on the page */
function svg(id){var e=$(id);if(!e)return;if(pic)return pic;e.setAttribute('viewBox','0 0 '+e.clientWidth+' '+e.clientHeight);return{e:e,w:e.clientWidth,h:e.clientHeight}}
function path(a,X,Y,gap){var d='',on=0;a.forEach(function(v,i){if(v===null||v===undefined){if(gap)on=0;return}d+=(on?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);on=1});return d}
function hover(c,n,X,Xi,at,dots,col){var g=document.createElementNS('http://www.w3.org/2000/svg','g');c.e.appendChild(g);
 c.e.onpointermove=function(e){var r=c.e.getBoundingClientRect(),i=Math.max(0,Math.min(n-1,Xi(e.clientX-r.left)));g.innerHTML='<line x1="'+X(i)+'" x2="'+X(i)+'" y1="0" y2="'+(c.h-24)+'" stroke="'+col+'"/>'+dots(i).map(function(p){return '<circle cx="'+X(i)+'" cy="'+p[0]+'" r="4.5" fill="'+p[1]+'"/>'}).join('');Z.tip(e,at(i))};
 c.e.onpointerleave=function(){g.innerHTML='';Z.tip()}}
/* year labels under a chart, never closer than 46 px */
function years(c,d,X,R){var o='',last='',x0=-99;d.forEach(function(s,i){var y=s.slice(0,4);if(last&&y!==last){var x=X(i);if(x>22&&x<c.w-R-16&&x-x0>46){x0=x;o+='<text x="'+x+'" y="'+(c.h-5)+'" text-anchor="middle">'+y+'</text>'}}last=y});return o}
function step(r,n){var p=Math.pow(10,Math.floor(Math.log(r/n)/Math.LN10));return [1,2,5,10].map(function(m){return m*p}).filter(function(x){return r/x<=n})[0]}

/* ---- price ---- */
var rg=D.r0,TD=null,TC='';/* TD: the latest session, once day.js has read it; TC: its code */
function price(anim){if(rg==='day')return today();var c=svg('pc'),R=D.rg[rg],S=R[1]==='d'?Q:W,f=R[2],a=S.a.slice(f),d=S.d.slice(f),n=a.length-1,b=S.b&&S.b.slice(f),k=b&&a[0]/b[0],m=b?b.map(function(v){return v*k}):[],ra=R[3]!=null?R[3]:(a[n]/a[0]-1)*100;
 var lo=Math.min.apply(0,a.concat(m)),hi=Math.max.apply(0,a.concat(m)),log=hi/lo>3,L=log?Math.log:function(v){return v},q=(L(hi)-L(lo))*.06||1,l0=L(lo)-q,h0=L(hi)+q,MR=c.w<700?60:Math.max(96,c.w*.044+58);
 function X(i){return i/n*(c.w-MR)}function Y(v){return 8+(h0-L(v))/(h0-l0)*(c.h-38)}
 var col=ra>=0?UP:DN,o='<defs><linearGradient id="g" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="'+col+'" stop-opacity=".34"/><stop offset="1" stop-color="'+col+'" stop-opacity="0"/></linearGradient></defs>',tk=[],v,s;
 if(log){for(v=2.5;v>lo;)v/=2;for(;v<=hi*1.2;v*=2)tk.push(v)}else{s=step(hi-lo,5);for(v=Math.ceil(lo/s)*s;v<=hi;v+=s)tk.push(v)}
 tk.forEach(function(v){var y=Y(v);if(y>12&&y<c.h-34&&Math.abs(y-Y(a[n]))>13)o+='<line x1="0" x2="'+(c.w-MR)+'" y1="'+y+'" y2="'+y+'" stroke="#20234a"/><text x="'+(c.w-MR+10)+'" y="'+(y+4)+'">'+(v<1&&v?P(v):Z.fmt(v,v<10&&v%1?2:0))+'</text>'});
 if(R[1]==='w'&&n>60)o+=years(c,d,X,MR);else{var last='',x0=-99;d.forEach(function(s,i){var x=X(i),mm=s.slice(5,7),short=R[1]==='d'&&n<30;if((short?i%5===2:last&&mm!==last)&&x>26&&x<c.w-MR-10&&x-x0>56){x0=x;o+='<text x="'+x+'" y="'+(c.h-5)+'" text-anchor="middle">'+(short?+mm+'/'+ +s.slice(8):mon(s,1))+'</text>'}last=mm})}
 o+='<path d="'+path(a,X,Y)+'L'+X(n)+' '+(c.h-24)+'L0 '+(c.h-24)+'Z" fill="url(#g)"/>'+(b?'<path d="'+path(m,X,Y)+'" fill="none" stroke="#7cd6f0" stroke-width="1.4" opacity=".85"/>':'')+'<path id="pl" d="'+path(a,X,Y)+'" fill="none" stroke="'+col+'" stroke-width="2.6" stroke-linejoin="round"/>';
 o+='<circle cx="'+X(n)+'" cy="'+Y(a[n])+'" r="5" fill="'+col+'"/><text x="'+(c.w-MR+10)+'" y="'+(Y(a[n])+4)+'" style="fill:#fff;font-weight:700">'+P(S.p[S.p.length-1])+'</text>';c.e.innerHTML=o;
 if(anim&&!Z.still){var p=$('pl'),len=p.getTotalLength();p.style.strokeDasharray=len;p.animate([{strokeDashoffset:len},{strokeDashoffset:0}],{duration:900,easing:'ease-out'}).onfinish=function(){p.style.strokeDasharray=''}}
 var rb=b?(b[n]/b[0]-1)*100:0;
 $('lg').innerHTML='<span><i style="background:'+col+'"></i>'+D.nm+T('，','')+' '+R[0]+'<b class="'+cl(ra)+'">'+pc(ra,1)+'</b></span>'+(b?'<span><i style="background:var(--sky)"></i>'+D.bn+'<b class="'+cl(rb)+'">'+pc(rb,1)+'</b></span>':'');
 hover(c,n+1,X,function(x){return Math.round(x/(c.w-MR)*n)},function(i){return day(d[i])+'<br>'+T('收盘 ','Close ')+'<b>'+px(S.p[f+i])+'</b>'+(i?'<br>'+T('期初以来 ','Since the start ')+D.nm+' '+pc((a[i]/a[0]-1)*100,1)+(b?T('，',', ')+D.bn+' '+pc((b[i]/b[0]-1)*100,1):''):'')},function(i){return (b?[[Y(m[i]),'#7cd6f0']]:[]).concat([[Y(a[i]),'#fff']])},'#8487b3')}
Z.seg($('sg'),function(v){rg=v;price(1)});
function today(){var c=svg('pc');ZDay.draw(c,TD,TC,P,SY,D.nm);if(pic)return;
 $('lg').innerHTML='<em>'+T('最高 ','High ')+P(TD.hi)+T('　最低 ',', low ')+P(TD.lo)+'</em><span><i style="background:'+(TD.v<TD.pc?DN:UP)+'"></i>'+D.nm+T('，',', ')+ZDay.when(TD).d+'<b class="'+cl(TD.chg)+'">'+pc(TD.chg)+'</b></span>'}
/* the latest session: a button before the others, and the headline price once it is newer than the page */
(function(){var m=location.pathname.match(/\/(a-share\/stock|hk\/stock|stock|etf)\/([A-Z0-9.]+)\.html$/),sg=$('sg'),b,s;if(!m||!sg)return;
 TC=m[1]==='hk/stock'?'hk'+m[2]:m[1]!=='a-share/stock'?'us'+m[2]:(/^[69]/.test(m[2])&&!/^92/.test(m[2])?'sh':/^[03]/.test(m[2])?'sz':'bj')+m[2];
 b=document.createElement('button');b.dataset.v='day';b.textContent=T('当天','1D');b.disabled=true;sg.insertBefore(b,sg.firstChild);
 s=document.createElement('script');s.src='/assets/zx/day.js?n=1';s.onerror=function(){b.remove()};s.onload=function(){ZDay(TC,function(q){
  if(!q||q.d<D.asof){b.hidden=true;return}
  TD=q;b.hidden=b.disabled=false;D.rg.day=[ZDay.when(q).d];if(rg==='day')today();
  if(q.d===D.asof&&q.end)return;
  var p=document.querySelector('.pr b'),g=document.querySelector('.pr span'),h=$('ah');p.textContent=px(q.v);g.textContent=pc(q.chg);g.className=cl(q.chg);D.price=q.v;
  if(CL)CL=ZDay.when(q).s;if(CL&&h.querySelector('b')&&q.end)return;h.innerHTML=h.innerHTML.replace(CL?/^[\s\S]*$/:/^[^<]*?(?= · |$)/,ZDay.when(q).s)})};document.head.appendChild(s)})();

/* ---- perpetual price while the exchange is shut ---- */
var CL='';
if(D.coin){CL=$('ah').innerHTML;var live=function(){if(document.hidden||TD&&!TD.end||Date.now()-Date.parse(D.asof)>45e7)return;fetch('https://api.hyperliquid.xyz/info',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({type:'metaAndAssetCtxs',dex:'xyz'})}).then(function(r){return r.json()}).then(function(j){j[0].universe.forEach(function(u,i){if(u.name!==D.coin||!j[1][i].markPx)return;var v=+j[1][i].markPx,g=(v/D.price-1)*100;if(Math.abs(g)>40)return;$('ah').innerHTML=CL+T('，暗盘现在 ','. Off-hours perpetual now ')+'<b class="n '+cl(g)+'">'+px(v)+T('（','  (')+pc(g)+T('）',')')+'</b> <a href="'+T('/zh','')+'/us/after-hours/">'+T('看暗盘','After-hours board')+'</a>'})}).catch(function(){})};live();setInterval(live,15e3)}

/* ---- price-earnings history: weekly price over the trailing-year earnings public that week ---- */
var PE=D.md?D.pe:null;
if(!D.pe&&D.e){PE=W.d.map(function(d,i){var e=null,s=null;D.e.forEach(function(x){if(x[0]<=d){s=x[0];e=x[1]}});return s&&e>0&&Date.parse(d)-Date.parse(s)<200*864e5?+(W.p[i]/e).toFixed(1):null});if(D.pn)PE[PE.length-1]=D.pn}
function pe(){var c=svg('pe');if(!c||!PE)return;var N=PE.length,vs=PE.filter(function(v){return v}).sort(function(a,b){return a-b}),md=D.md,cap=Math.max(md*8,vs[Math.floor(vs.length*.97)]),lo=Math.log(vs[0]*.85),hi=Math.log(Math.min(vs[vs.length-1],cap)*1.12),MR=c.w<700?48:60,pn=PE[N-1],H=c.h-28;
 var f=0;while(!PE[f])f++;f=Math.max(0,f-2);var n=N-1-f,P=PE.slice(f),d=W.d.slice(f);
 function X(i){return i/n*(c.w-MR)}function Y(v){return Math.max(2,6+(hi-Math.log(v))/(hi-lo)*(c.h-34))}
 var o='',x=T(' 倍','×');[1.25,2.5,5,10,20,40,80,160,320,640].forEach(function(v){var y=Y(v);if(y>8&&y<H-4)o+='<line x1="0" x2="'+(c.w-MR)+'" y1="'+y+'" y2="'+y+'" stroke="#cbc6e8"/><text x="'+(c.w-MR+8)+'" y="'+(y+4)+'">'+v+x+'</text>'});
 /* fill each unbroken stretch on its own, so loss-making periods stay empty */
 var seg=[],cur=null;P.forEach(function(v,i){if(v){if(!cur)seg.push(cur=[i,i]);cur[1]=i}else cur=null});
 seg.forEach(function(s){var q='';for(var i=s[0];i<=s[1];i++)q+='L'+X(i).toFixed(1)+' '+Y(P[i]).toFixed(1);o+='<path d="M'+X(s[0]).toFixed(1)+' '+H+q+'L'+X(s[1]).toFixed(1)+' '+H+'Z" fill="#a684e6" opacity=".22"/>'});
 o+='<path d="'+path(P,X,Y,1)+'" fill="none" stroke="#6a45b8" stroke-width="2.2" stroke-linejoin="round"/>';
 var hl='paint-order:stroke;stroke:#e4e1f6;stroke-width:4px',ym=Y(md),near=pn&&Math.abs(Y(pn)-ym)<34;
 o+='<line x1="0" x2="'+(c.w-MR)+'" y1="'+ym+'" y2="'+ym+'" stroke="#15162f" stroke-dasharray="4 4"/><text x="0" y="'+(ym-7)+'" style="fill:#15162f;font-weight:600;'+hl+'">'+T('中位数 ','Median ')+md+x+'</text>';
 if(pn){var up=near?(Y(pn)<=ym?-14:26):-14;if(Y(pn)+up<16)up=26;o+='<circle cx="'+X(n)+'" cy="'+Y(pn)+'" r="6" fill="#15162f"/><text x="'+(X(n)-4)+'" y="'+(Y(pn)+up)+'" text-anchor="end" style="fill:#15162f;font-weight:700;font-size:16px;'+hl+'">'+T('现在 ','Now ')+pn+x+'</text>'}
 c.e.innerHTML=o+years(c,d,X,MR);
 hover(c,n+1,X,function(v){return Math.round(v/(c.w-MR)*n)},function(i){return day(d[i])+'<br>'+(P[i]?T('市盈率 ','P/E ')+'<b>'+P[i]+'</b>'+T(' 倍',''):T('前四个季度亏损，没有市盈率','Loss over the past four quarters, no P/E'))+T('，收盘 ',', close ')+px(W.p[f+i])},function(i){return P[i]?[[Y(P[i]),'#15162f']]:[]},'#8487b3')}

/* ---- quarters, figures in millions ---- */
function rv(){var c=svg('rv'),q=D.q,A=D.ann;if(!c||!q)return;var u=Z.zh?100:1000,n=q.length,w=Math.min(c.w/n,A?170:1e4),mx=0,mn=0;q.forEach(function(r){mx=Math.max(mx,r[1],r[2]);mn=Math.min(mn,r[2])});var dp=mx/u<10?(mx/u<1?2:1):Z.zh||mx/u>=100?0:1,H=c.h-52,z=24+H*mx/(mx-mn),o='';
 function h(v){return Math.abs(v)/(mx-mn)*H}function s(v){return Z.fmt(v/u,dp)}
 q.forEach(function(r,i){var x=i*w+w*.12,b=w*.76,y=z-h(r[1]);o+='<rect x="'+x+'" y="'+y+'" width="'+b+'" height="'+h(r[1])+'" rx="2" fill="#a684e6"/>'+(r[2]?'<rect x="'+x+'" y="'+(r[2]>0?z-h(r[2]):z)+'" width="'+b+'" height="'+h(r[2])+'" rx="2" fill="#7cd6f0"/>':'');
  if(w>38||i===n-1||i===0)o+='<text x="'+(w<38?(i?x+b:x):x+b/2)+'" y="'+(Math.min(y,r[2]>0?z-h(r[2]):y)-7)+'" text-anchor="'+(w<38?(i?'end':'start'):'middle')+'" style="fill:#b3b6da">'+s(r[1])+'</text>';
  if(A||i%(w>34?2:6)===0)o+='<text x="'+(i||A?x+b/2:x)+'" y="'+(c.h-6)+'" text-anchor="'+(i||A?'middle':'start')+'">'+(A?r[0].slice(0,4):r[0].slice(2,4)+'/'+r[0].slice(5,7))+'</text>'});
 if(mn<0)o+='<line x1="0" x2="'+c.w+'" y1="'+z+'" y2="'+z+'" stroke="#8487b3"/>';
 var U=T(' 亿',' billion');c.e.innerHTML=o;c.e.onpointermove=function(e){var i=Math.max(0,Math.min(n-1,Math.floor((e.clientX-c.e.getBoundingClientRect().left)/w))),r=q[i],y=q[i-(A?1:4)];Z.tip(e,T(A?r[0].slice(0,4)+' 年':'截至 '+r[0]+' 的一季','Quarter to '+day(r[0]))+'<br>'+T('营收 ','Revenue ')+'<b>'+Z.fmt(r[1]/u,dp+1)+'</b>'+U+(y&&y[1]>0?T('，同比 ',', y/y ')+pc((r[1]/y[1]-1)*100,0):'')+'<br>'+T(r[2]<0?'亏损 ':'净利润 ',r[2]<0?'Net loss ':'Net income ')+Z.fmt(Math.abs(r[2])/u,dp+1)+U)};c.e.onpointerleave=function(){Z.tip()}}

/* ---- risk ---- */
function under(a){var m=0;return a.map(function(v){m=Math.max(m,v);return (v/m-1)*100})}
var ua=under(W.a),ub=W.b&&under(W.b);
function dd(){var c=svg('dd');if(!c)return;var N=ua.length,mn=Math.min.apply(0,ua.concat(ub||[],[D.mdd])),lo=mn*1.12,MR=46,st=step(-mn,4),o='',v;function X(i){return i/(N-1)*(c.w-MR)}function Y(v){return 6+v/lo*(c.h-34)}
 for(v=0;v>=lo;v-=st)if(Y(v)<c.h-26)o+='<line x1="0" x2="'+(c.w-MR)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="'+(v?'#20234a':'#8487b3')+'"/><text x="'+(c.w-MR+8)+'" y="'+(Y(v)+4)+'">'+(v?'−'+-v:0)+'%</text>';
 o+='<path d="'+path(ua,X,Y)+'L'+X(N-1)+' '+Y(0)+'L0 '+Y(0)+'Z" fill="'+DN+'" opacity=".32"/><path d="'+path(ua,X,Y)+'" fill="none" stroke="'+DN+'" stroke-width="1.8"/>'+(ub?'<path d="'+path(ub,X,Y)+'" fill="none" stroke="#7cd6f0" stroke-width="1.4"/>':'')+years(c,W.d,X,MR);
 var k=ua.indexOf(Math.min.apply(0,ua)),l=X(k)>90;o+='<text x="'+(X(k)+(l?-10:10))+'" y="'+(Y(ua[k])+4)+'" text-anchor="'+(l?'end':'start')+'" style="fill:#fff;font-weight:700;font-size:14px;paint-order:stroke;stroke:#0c0d20;stroke-width:3px">'+pc(D.mdd,1)+'</text>';
 c.e.innerHTML=o;hover(c,N,X,function(x){return Math.round(x/(c.w-MR)*(N-1))},function(i){return day(W.d[i])+'<br>'+D.nm+T('离前高 ',' from its high ')+'<b>'+pc(ua[i],1)+'</b>'+(ub?'<br>'+D.bn+' '+pc(ub[i],1):'')},function(i){return (ub?[[Y(ub[i]),'#7cd6f0']]:[]).concat([[Y(ua[i]),'#fff']])},'#8487b3')}
function yr(){var c=svg('yr'),K=D.yr;if(!c||!K)return;var n=K.length,al=[0];K.forEach(function(k){al.push(k[1]);if(k[2]!=null)al.push(k[2])});var hi=Math.max.apply(0,al),lo=Math.min.apply(0,al),w=c.w/Math.max(n,5),H=c.h-66,o,cut=hi>400;if(cut)hi=400;/* a coin's +11,000% year would flatten the rest: such columns are cut and marked */
 function Y(v){return 20+(hi-Math.min(v,hi))/(hi-lo||1)*H}o='<line x1="0" x2="'+c.w+'" y1="'+Y(0)+'" y2="'+Y(0)+'" stroke="#8487b3"/>';
 K.forEach(function(v,i){var x=i*w+w*.16,b=w*.68,u=v[1]>=0,B=v[2]==null?v[1]:v[2];o+='<rect x="'+x+'" y="'+Math.min(Y(0),Y(v[1]))+'" width="'+b+'" height="'+Math.max(1,Math.abs(Y(0)-Y(v[1])))+'" rx="2" fill="'+(u?UP:DN)+'"/>'+(cut&&v[1]>hi?'<path d="M'+(x-3)+' '+(Y(hi)+22)+'l'+(b+6)+' -9" stroke="#0c0d20" stroke-width="5"/>':'')+(v[2]==null?'':'<line x1="'+(x-3)+'" x2="'+(x+b+3)+'" y1="'+Y(v[2])+'" y2="'+Y(v[2])+'" stroke="#f0f1ff" stroke-width="2.4" opacity=".8"/>')+'<text x="'+(x+b/2)+'" y="'+(u?Math.min(Y(v[1]),Y(B))-7:Math.max(Y(v[1]),Y(B))+16)+'" text-anchor="middle" style="fill:#f0f1ff;font-weight:600">'+(v[1]>0?'+':v[1]<0?'−':'')+Z.fmt(Math.abs(v[1]),0)+'</text><text x="'+(x+b/2)+'" y="'+(c.h-5)+'" text-anchor="middle">'+v[0].slice(2)+'</text>'});
 c.e.innerHTML=o;c.e.onpointermove=function(e){var i=Math.floor((e.clientX-c.e.getBoundingClientRect().left)/w),v=K[Math.max(0,Math.min(n-1,i))];Z.tip(e,v[0]+T(' 年','')+(v===K[n-1]?T('至今',' to date'):'')+'<br>'+D.nm+' <b>'+pc(v[1],1)+'</b>'+(v[2]==null?'':'<br>'+D.bn+' '+pc(v[2],1)))};c.e.onpointerleave=function(){Z.tip()}}
/* ---- Hong Kong shares: the part mainland investors hold through Stock Connect, weekly ---- */
function sb(){var c=svg('sb'),S=D.sb;if(!c||!S)return;var a=S.v,N=a.length,k=a.filter(function(v){return v!==null}),lo=Math.min.apply(0,k),hi=Math.max.apply(0,k),q=Math.max((hi-lo)*.12,.15),MR=c.w<700?52:64,H=c.h-26,o='',v;lo=Math.max(0,lo-q);hi+=q;var st=step(hi-lo,4),dp=st<1?1:0;
 function X(i){return i/(N-1)*(c.w-MR)}function Y(v){return 10+(hi-v)/(hi-lo)*(H-14)}
 for(v=Math.ceil(lo/st)*st;v<=hi;v+=st)o+='<line x1="0" x2="'+(c.w-MR)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="#20234a"/>'+(Math.abs(Y(v)-Y(a[N-1]))>13?'<text x="'+(c.w-MR+10)+'" y="'+(Y(v)+4)+'">'+v.toFixed(dp)+'%</text>':'');
 var f=0;while(a[f]===null)f++;var d=path(a,X,Y);
 o+='<path d="'+d+'L'+X(N-1)+' '+H+'L'+X(f)+' '+H+'Z" fill="#a684e6" opacity=".16"/><path d="'+d+'" fill="none" stroke="#a684e6" stroke-width="2.4" stroke-linejoin="round"/><circle cx="'+X(N-1)+'" cy="'+Y(a[N-1])+'" r="5" fill="#a684e6"/><text x="'+(c.w-MR+10)+'" y="'+(Y(a[N-1])+4)+'" style="fill:#fff;font-weight:700">'+a[N-1].toFixed(1)+'%</text>';
 var last='',x0=-99;S.d.forEach(function(s,i){var x=X(i),m=s.slice(0,7);if(last&&m!==last&&x>24&&x<c.w-MR-20&&x-x0>(c.w<700?64:84)){x0=x;o+='<text x="'+x+'" y="'+(c.h-5)+'" text-anchor="middle">'+mon(s,1)+'</text>'}last=m});
 c.e.innerHTML=o;hover(c,N,X,function(x){return Math.round(x/(c.w-MR)*(N-1))},function(i){return day(S.d[i])+'<br>'+T('内地资金持有 ','Mainland investors held ')+'<b>'+(a[i]===null?'—':a[i].toFixed(2)+'%')+'</b>'},function(i){return a[i]===null?[]:[[Y(a[i]),'#fff']]},'#8487b3')}
function all(a){price(a);pe();rv();dd();yr();sb()}
all(1);
/* ---- pictures to save or share ---- */
(function(){if(!Z.share)return;/* a cached zx.js from before the button */
 var h1=document.querySelector('.top h1'),NM=h1.firstChild.textContent.trim(),CODE=h1.querySelector('span')?h1.querySelector('span').textContent.trim():'',WHO=NM+(CODE&&CODE!==NM?' '+CODE:''),file=(CODE||NM).replace(/[^\w.-]/g,'');
 function txt(e){return e?e.textContent.replace(/\s+/g,' ').trim():''}
 function plot(fn,H,HW,night){return function(w,wide){var h=wide?HW:H,o;pic={e:document.createElementNS('http://www.w3.org/2000/svg','svg'),w:w,h:h};try{fn();o=pic.e.innerHTML}finally{pic=null}
  /* the price-earnings chart stands on a light ground; pictures are dark */
  if(night)o=o.replace(/#cbc6e8/g,'#2b2e58').replace(/#15162f/g,'#f0f1ff').replace(/#e4e1f6/g,'#0c0d20').replace(/#6a45b8/g,'#b79aee').replace(/opacity="\.22"/g,'opacity=".3"');return {h:h,html:o,cls:'c'}}}
 function bench(){return D.bn&&(D.w.b||W.b)?[[D.nm,DN],[D.bn,'#7cd6f0']]:null}
 var cx=document.querySelector('.cx');if(cx)cx.appendChild(Z.share(WHO,function(){var p=document.querySelector('.pr b'),g=document.querySelector('.pr span'),L=[].map.call(document.querySelectorAll('#lg>span'),function(s){return [txt(s).replace(/([，,]) +/,T('$1','$1 ')).replace(/([+−][\d.,]+%)$/,' $1'),getComputedStyle(s.querySelector('i')).backgroundColor]}),r=document.querySelector('#lg b');
  return {file:file+T('-股价','-price'),title:WHO+T('，',', ')+D.rg[rg][0]+' '+txt(r),num:[txt(p),txt(g),getComputedStyle(g).color,txt($('ah')).split(/，暗盘|\. Off-hours/)[0]],legend:L.length>1?L:null,plot:plot(function(){price()},270,360)}}));
 function sec(e){return e&&e.closest('section')}
 function add(id,H,HW,f){var e=$(id),s=sec(e);if(!e||!e.innerHTML)return;var two=e.closest('.two'),h=two?e.parentNode.querySelector('h3'):s.querySelector('h2'),h2=s.querySelector('h2');if(!h)return;
  var b=Z.share(txt(h),function(){var q=f(s,h2,h);q.title=WHO+T('：',': ')+txt(q.h||h2);q.file=file+'-'+id;q.plot=plot(q.fn,H,HW,q.night);return q});Z.row(h,b)}
 function lead(s){return txt(s.querySelector('h2~p,.shrow~p'))}
 add('pe',270,360,function(s){return {fn:pe,night:1,sub:lead(s)}});
 add('rv',280,360,function(s){return {fn:rv,sub:lead(s),legend:[].map.call(s.querySelectorAll('.lg span'),function(x){return [txt(x),getComputedStyle(x.querySelector('i')).backgroundColor]})}});
 add('sb',260,340,function(s){return {fn:sb,sub:lead(s)}});
 add('dd',260,340,function(s){return {fn:dd,sub:lead(s),legend:ub?bench():null}});
 add('yr',270,340,function(s,h2,h){return {fn:yr,h:h,sub:txt(h.closest('.two>div').querySelector('p'))}});
 [].forEach.call(document.querySelectorAll('.mix'),function(m,i){var s=sec(m),h2=s.querySelector('h2'),h3=m.parentNode.querySelector('h3'),h=h3||h2,first=s.querySelector('.mix')===m;
  Z.row(h,Z.share(txt(h),function(){return {file:file+'-mix'+(i+1),title:WHO+T('：',': ')+txt(first?h2:h3),sub:h3?first?txt(h3):'':lead(s),plot:function(w,wide){return ZShare.rows(w,[].map.call(m.children,function(r){return {n:txt(r.querySelector('span')),v:parseFloat(r.querySelector('i').style.width)/100||0,t:txt(r.querySelector('b'))}}),wide)}}}))})})();
/* the table of peers: bars from one of its columns, and the past year where it has one */
(function(){if(!Z.share)return;
 var n1=document.querySelector('.top h1').firstChild.textContent.trim(),fn=n1.replace(/[^\w.\u4e00-\u9fff-]/g,''),x=function(e){return e?e.textContent.replace(/\s+/g,' ').trim():''};
 [].forEach.call(document.querySelectorAll('.pt table'),function(t,no){var s=t.closest('section'),h=s&&s.querySelector('h2');if(!h||h.parentNode.className==='shrow')return;
 var H=[].map.call(t.rows[0].cells,x),at=function(r){for(var i=1;i<H.length;i++)if(r.test(H[i]))return i;return 0},c=at(/规模|assets|AUM|size/i)||1,y=at(/近 ?[1一] ?年|1 year|past year|1y/i),R=[].slice.call(t.rows,1);
 if(!R.length||!R[0].cells[c]||!R[0].cells[c].querySelector('i'))return;
 Z.row(h,Z.share(x(h),function(){return {file:fn+T('-对比','-table')+(no+1),title:n1+T('：',': ')+x(h),sub:T('条形是','Bars: ')+H[c].replace(/（.*）/,'')+(y?T('，右边是',', then ')+H[y]:'')+T('。','.'),
  plot:function(w,wide){return ZShare.rows(w,R.map(function(r){var a=r.cells[0].querySelector('a'),q=r.cells[0].querySelector('span'),u=y&&r.cells[y];return {n:x(a||r.cells[0])+(a&&q&&x(q)!==x(a)?' '+x(q):''),v:parseFloat(r.cells[c].querySelector('i').style.width)/100||0,t:x(r.cells[c]),u:u?x(u):'',uc:u?getComputedStyle(u.querySelector('b')||u).color:'',c:r.classList.contains('me')?'#7cd6f0':'#a684e6'}}),wide,{lab:300,val:y?220:130})}}}))});
 /* where the price change came from: multiple and earnings */
 var e=document.querySelector('.src'),h=e&&e.closest('section').querySelector('h2');if(!h)return;
 Z.row(h,Z.share(x(h),function(){return {file:fn+T('-涨跌来源','-drivers'),title:n1+T('：',': ')+x(h),sub:x(e.closest('section').querySelector('.nt')),
  plot:function(w,wide){return ZShare.rows(w,[].map.call(e.children,function(r){var m=r.querySelector('em'),b=r.querySelector('b'),n=x(r.querySelector('span')).replace(x(m),'').trim();return {n:wide?n:n+T('，',', ')+x(m),s:wide?x(m):'',v:Math.min(1,parseFloat(r.querySelector('i').style.width)/50)||0,t:x(b),c:getComputedStyle(b).color}}),wide,{lab:220,val:110})}}}))})();
var rz,rw=innerWidth;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){all(0)},150)});
})(Z);
