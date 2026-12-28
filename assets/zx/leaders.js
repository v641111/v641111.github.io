/* Sector leaders (scripts/gen_leaders.py; leaders_cn.py for the mainland and Hong Kong, which name their market in D.mk). Overview: D.sec = [[sector, [[industry, [t,t,t]]]]], D.s = {t: [name, ticker, day, this year, one year %]}.
   A sector's page: D.sub = [{id, n, how, line, r: [[name, ticker, figure, what it does, one year %]], y: {d: [dates], s: [[multiple of the first]]}}]. */
(function(){var T=Z.T,mk=D.mk?D.mk+(Z.zh?'':' '):'',$=Z.$,K=['#a684e6','#7cd6f0','#f2b56b'],big=function(v){return Z.pc(v,Math.abs(v)>=100?0:1)};
/* The session in progress. The page itself holds the last close; the browser reads Tencent's quotes, as the market pages do. While they are of a later
   day than the page, "During the session" stands beside "Last close"; otherwise there is only the close. now = {d day, t time, on trading, q {ticker: [price, day %]}} */
var now=null,MK=/\/a-share\//.test(location.pathname)?'a':/\/hk\//.test(location.pathname)?'hk':'us',HRS={us:['America/New_York',570,965],a:['Asia/Shanghai',565,905],hk:['Asia/Hong_Kong',565,975]}[MK];
function clock(){return new Date(new Date().toLocaleString('en-US',{timeZone:HRS[0]}))}
function iso(d){return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)}
function sym(c){return MK==='us'?'us'+c.replace('-','.'):MK==='hk'?'hk'+c:(/^(6|9(?!2))/.test(c)?'sh':/^[489]/.test(c)?'bj':'sz')+c}
function open(){var h=clock(),m=h.getHours()*60+h.getMinutes(),d=h.getDay();return d>0&&d<6&&m>=HRS[1]&&m<HRS[2]}
function dn(d){return T((+d.slice(5,7))+' 月 '+(+d.slice(8,10))+' 日',['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+d.slice(5,7)-1]+' '+(+d.slice(8,10)))}
function closed(d){var t=clock(),a=iso(t);t.setDate(t.getDate()-1);return d===a?T('今日收盘','Today’s close'):d===iso(t)?T('昨日收盘','Yesterday’s close'):dn(d)+T('收盘',' close')}
function during(){return now.on?T('盘中 ','Live ')+now.t:closed(now.d)}
function quotes(codes,done){var B=[],by={},L=codes.map(function(c){by[sym(c)]=c;return sym(c)});for(var i=0;i<L.length;i+=220)B.push(L.slice(i,i+220));
 Promise.all(B.map(function(b){return fetch('https://qt.gtimg.cn/q='+b.join(','),{cache:'no-store'}).then(function(r){return r.arrayBuffer()})})).then(function(R){var q={},n=0,at='';
  R.forEach(function(b){new TextDecoder('gbk').decode(b).split(';').forEach(function(x){var m=/v_([\w.]+)="(.*)"/.exec(x);if(!m||!by[m[1]])return;var f=m[2].split('~'),p=+f[3],g=+f[32],s=(f[30]||'').replace(/\D/g,'');if(!p||!isFinite(g)||s.length<12)return;q[by[m[1]]]=[p,g,s.slice(0,8)];n++;if(s>at)at=s})});
  var d=at.slice(0,4)+'-'+at.slice(4,6)+'-'+at.slice(6,8);if(n<codes.length*.6||d<=D.asof)return;
  for(var c in q)if(q[c][2]!==at.slice(0,8))delete q[c];          /* not traded today */
  now={d:d,t:at.slice(8,10)+':'+at.slice(10,12),on:open(),q:q};done()}).catch(function(){})}
/* box: the switch the two belong to; use(live?) shows one of them */
function follow(codes,box,last,use){var bn=null,touched=false;last.textContent=closed(D.asof);box.addEventListener('click',function(){touched=true});
 function got(){if(!bn){bn=document.createElement('button');bn.type='button';bn.dataset.v='n';box.insertBefore(bn,box.firstChild);if(!touched){[].forEach.call(box.children,function(b){b.classList.toggle('on',b===bn)})}}
  bn.textContent=during();if(bn.classList.contains('on'))use(true)}
 quotes(codes,got);setInterval(function(){if(!document.hidden&&open())quotes(codes,got)},3e4)}
if(D.s){var per=0,PN=T(['今日','今年以来','近一年'],['today','this year','over a year']),FULL=[4,50,100],C=[].slice.call(document.querySelectorAll('.lt .c')),val=function(t){return per==='n'?now.q[t]?now.q[t][1]:null:D.s[t][2+per]};
 PN[0]=T('','on ')+dn(D.asof);FULL.n=4;
 var avg=function(ts){var a=ts.map(val).filter(function(v){return v!=null});return a.length?a.reduce(function(x,y){return x+y},0)/a.length:null};
 var paint=function(){C.forEach(function(a){var v=val(a.dataset.t);a.style.backgroundColor=v==null?'#323560':Z.tone(v,FULL[per]);a.lastChild.textContent=v==null?per==='n'?'—':T('新上市','New'):big(v)});
  var all=[];D.sec.forEach(function(s){s[1].forEach(function(q){var v=avg(q[1]);if(v!=null)all.push([q[0],v])})});all.sort(function(a,b){return b[1]-a[1]});
  var say=function(l){return l.map(function(x){return x[0]+' '+big(x[1])}).join(T('、',', '))},n=all.filter(function(x){return x[1]>0}).length;
  $('say').textContent=T('三只龙头的平均涨跌，'+PN[per]+'有 '+n+' 个子板块上涨。最强的是'+say(all.slice(0,3))+'；最弱的是'+say(all.slice(-3).reverse())+'。','Average move of the three leaders: '+n+' of '+all.length+' industries are up '+PN[per]+'. Strongest: '+say(all.slice(0,3))+'. Weakest: '+say(all.slice(-3).reverse())+'.')};
 Z.seg($('per'),function(v){per=v==='n'?v:+v;paint()});paint();
 follow(Object.keys(D.s),$('per'),$('per').querySelector('button'),function(){per='n';PN.n=now.on?T('盘中（'+now.t+'）','at '+now.t+' today'):T('','on ')+dn(now.d);paint()});
 /* a picture of one part of the list: the whole of it would be too small to read */
 var cur=0,box=document.querySelector('.map .hd');
 [].forEach.call(document.querySelectorAll('.sr'),function(e,i){var h=e.querySelector('h3'),b=Z.share(D.sec[i][0],function(){var s=D.sec[i];return {file:mk+T('板块龙头-','leaders-')+s[0]+'-'+(per==='n'?now.d:D.asof),title:mk+T(s[0]+(/[A-Z]$/.test(s[0])?' ':'')+'板块龙头',s[0]+': the leaders'),sub:T('颜色是'+PN[per]+'的涨跌，截至 ','Colours show the move '+PN[per]+', to ')+(per==='n'?now.d:D.asof),plot:function(w,wide){
   var x=ZShare.text,q=ZShare.rect,A=wide?150:0,rh=wide?44:64,o='',cw=(w-A)/3;s[1].forEach(function(u,r){var y=r*rh+(wide?0:18);o+=wide?x(0,y+26,u[0],13,500,'#b3b6da'):x(0,y-4,u[0],12,500,'#b3b6da');u[1].forEach(function(t,c){var d=D.s[t],v=val(t),X=A+c*cw,H=wide?rh-3:rh-24;o+=q(X,y,cw-3,H,v==null?'#323560':Z.tone(v,FULL[per]));o+=x(X+8,y+H/2+5,cut(d[0],cw-(v==null?16:66)),13,700,'#fff');if(v!=null)o+=x(X+cw-11,y+H/2+5,big(v),12,600,'#fff','end')})});return {h:s[1].length*rh+(wide?0:4),html:o,cls:'sp'}}}});
  h.appendChild(b)});
}
function cut(s,w){var a=0,o='';for(var i=0;i<s.length;i++){a+=/[\u4e00-\u9fff]/.test(s[i])?13:7.4;if(a>w)return o+'…';o+=s[i]}return o}
if(D.sub){
 var chart=function(q,w,h){var P=[],o='',n=q.d.length;q.s.forEach(function(s){s.forEach(function(v){if(v!=null)P.push(v)})});var lo=Math.min.apply(0,P),hi=Math.max.apply(0,P),lg=hi/lo>4,F=lg?Math.log:function(v){return v},l=F(lo),u=F(hi),pd=(u-l)*.07||.05;l-=pd;u+=pd;var R=58,X=function(i){return i/(n-1)*(w-R)},Y=function(v){return 6+(u-F(v))/(u-l)*(h-30)},tk=[],st;
  if(lg)[.1,.25,.5,1,2,4,8,16,32].forEach(function(v){if(F(v)>l&&F(v)<u)tk.push(v)});else{st=[.05,.1,.2,.25,.5,1].filter(function(s){return (hi-lo)/s<=4.5})[0]||1;for(var k=Math.ceil((l-1)/st)*st+1;k<=u;k+=st)tk.push(+k.toFixed(4))}
  tk.forEach(function(v){var y=Y(v).toFixed(1),one=Math.abs(v-1)<1e-6;o+='<line x1="0" x2="'+(w-R)+'" y1="'+y+'" y2="'+y+'" stroke="'+(one?'#5b5f95':'#20234a')+'"/><text x="0" y="'+(+y-4)+'">'+(one?'0%':Z.pc((v-1)*100,0))+'</text>'});
  var pm='',ev=(w-R)/12>42?1:(w-R)/6>42?2:3;q.d.forEach(function(d,i){var m=d.slice(0,7);if(m!==pm){pm=m;var x=X(i),mm=+m.slice(5);if(i&&x>14&&x<w-R-12&&(mm-1)%ev===0){o+='<text x="'+x.toFixed(1)+'" y="'+(h-4)+'" text-anchor="middle">'+(mm===1?m.slice(0,4):T(mm+' 月',['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][mm-1]))+'</text>'}}});
  var E=[];q.s.forEach(function(s,j){var d='',z=0,last=-1;s.forEach(function(v,i){if(v==null){z=0;return}d+=(z?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);z=1;last=i});o+='<path d="'+d+'" fill="none" stroke="'+K[j]+'" stroke-width="2.2" stroke-linejoin="round"/>';if(last>=0)E.push({x:X(last),y:Y(s[last]),v:s[last],c:K[j]})});
  E.sort(function(a,b){return a.y-b.y}).forEach(function(e,i){e.t=i&&e.y-E[i-1].t<15?E[i-1].t+15:e.y});for(var i=E.length-1,m=h-28;i>=0;i--){if(E[i].t>m)E[i].t=m;m=E[i].t-15}
  E.forEach(function(e){o+='<circle cx="'+e.x.toFixed(1)+'" cy="'+e.y.toFixed(1)+'" r="4" fill="'+e.c+'"/><text x="'+(w-R+10)+'" y="'+(e.t+4).toFixed(1)+'" style="fill:#f0f1ff;font-weight:600">'+big((e.v-1)*100)+'</text>'});return {html:o,X:X,Y:Y}};
 var ini=function(s){var el=$('l-'+s.id),q=s.y,draw=function(){var w=el.clientWidth,h=el.clientHeight;if(!w)return;var p=chart(q,w,h);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html+'<g></g>';var g=el.lastChild;
   el.onpointermove=function(e){var i=Math.max(0,Math.min(q.d.length-1,Math.round((e.clientX-el.getBoundingClientRect().left)/(w-58)*(q.d.length-1))));g.innerHTML='<line x1="'+p.X(i)+'" x2="'+p.X(i)+'" y1="0" y2="'+(h-22)+'" stroke="#8487b3"/>';Z.tip(e,'<b>'+q.d[i]+'</b>'+q.s.map(function(v,j){return v[i]==null?'':'<br>'+s.r[j][0]+' '+big((v[i]-1)*100)}).join(''))};
   el.onpointerleave=function(){g.innerHTML='';Z.tip()}};draw();var W=innerWidth;addEventListener('resize',function(){if(innerWidth!==W){W=innerWidth;draw()}});
  document.querySelector('#'+s.id+' .hd').appendChild(Z.share(s.n,function(){return {file:mk+s.n+T('-龙头-','-leaders-')+D.asof,title:mk+T(s.n+'：龙一、龙二、龙三',s.n+': the top three'),sub:s.how+T('，截至 ',', to ')+D.asof+T('。','. ')+s.line,plot:function(w,wide){
   var x=ZShare.text,r=ZShare.rect,o='',cw=wide?(w-24)/3:w,ch=wide?168:112,L=T(['龙一','龙二','龙三'],['No. 1','No. 2','No. 3']);
   s.r.forEach(function(c,i){var X=wide?i*(cw+12):0,y=wide?0:i*(ch+10),m=wrap(c[3],cw-28,wide?3:2);o+=r(X,y,cw,ch,'#181a38')+r(X,y,cw,3,K[i]);
    if(wide){o+=x(X+14,y+26,L[i],12,700,K[i])+x(X+14,y+54,cut(c[0],cw-90),20,900,'#f0f1ff')+x(X+cw-14,y+26,c[1],12,500,'#8f92bd','end')+x(X+14,y+80,c[2],15,700,'#f0f1ff')+(c[4]==null?'':x(X+cw-14,y+80,T('近一年 ','1Y ')+big(c[4]),12,500,'#b3b6da','end'));m.forEach(function(t,k){o+=x(X+14,y+106+k*19,t,12,400,'#b3b6da')})}
    else{o+=x(14,y+24,L[i],12,700,K[i])+x(14,y+50,cut(c[0]+' ',w*.5),20,900,'#f0f1ff')+x(w-14,y+24,c[1]+(c[4]==null?'':T('　近一年 ','  1Y ')+big(c[4])),12,500,'#8f92bd','end')+x(w-14,y+50,c[2],16,700,'#f0f1ff','end');m.forEach(function(t,k){o+=x(14,y+75+k*19,t,12,400,'#b3b6da')})}});
   var top=wide?ch+16:3*(ch+10)+12,H=wide?170:200;o+=x(0,top+8,T('近一年回报，含分红','One-year return with dividends'),12,500,'#b3b6da');o+='<g>'+shift(chart(q,w,H).html,top+16)+'</g>';return {h:top+16+H,html:o,cls:'sp'}}}}))};
 D.sub.forEach(ini);
 /* the cards: price and day's move, now or at the close */
 var bar=document.createElement('div'),F=[],SG={us:'$',a:'¥',hk:'HK$'}[MK];bar.className='sg lv';bar.innerHTML='<button type="button" class="on" data-v="0"></button>';document.querySelector('.lh').appendChild(bar);
 D.sub.forEach(function(q){[].forEach.call(document.querySelectorAll('#'+q.id+' .pd article'),function(a,i){var s=a.querySelectorAll('.ft>span');F.push({c:q.r[i][1],p:s[0].lastChild,p0:s[0].lastChild.data,l:s[1].querySelector('small'),m:s[1].querySelector('i')});var f=F[F.length-1];f.l0=f.l.textContent;f.m0=f.m.textContent;f.k0=f.m.className})});
 var px=function(v){return SG+(MK!=='hk'?Z.fmt(v,2):Z.fmt(v,v<10?3:v<100?2:1).replace(/(\.\d\d)0$/,'$1'))},cards=function(on){F.forEach(function(f){var q=on&&now.q[f.c];f.p.data=q?px(q[0]):f.p0;f.l.textContent=q?during():f.l0;f.m.textContent=q?Z.pc(q[1],1):f.m0;f.m.className=q?q[1]>0?'up':q[1]<0?'dn':'':f.k0})};
 Z.seg(bar,function(v){cards(v==='n')});follow(F.map(function(f){return f.c}).filter(function(c,i,a){return a.indexOf(c)===i}),bar,bar.firstChild,cards)}
/* lines of at most w, on words or characters */
function wrap(s,w,max){var o=[],c='',a=0,u=Z.zh?s.split(''):s.split(/(?<= )/);u.forEach(function(p){var k=0;for(var i=0;i<p.length;i++)k+=/[\u3000-\u9fff\uff00-\uffef]/.test(p[i])?12:6.3;if(a+k>w&&c&&!/^[，。、；：]/.test(p)){o.push(c);c='';a=0}c+=p;a+=k});if(c)o.push(c);if(o.length>max){o=o.slice(0,max);o[max-1]=o[max-1].slice(0,-1)+'…'}return o}
function shift(h,y){return h.replace(/ (y|y1|y2|cy)="([-\d.]+)"/g,function(_,k,v){return ' '+k+'="'+(+v+y)+'"'}).replace(/ d="([^"]+)"/g,function(_,d){return ' d="'+d.replace(/([ML])([-\d.]+) ([-\d.]+)/g,function(_,c,a,b){return c+a+' '+(+b+y).toFixed(1)})+'"'})}
})();
