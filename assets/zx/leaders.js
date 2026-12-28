/* Sector leaders (scripts/gen_leaders.py; leaders_cn.py for the mainland and Hong Kong, which name their market in D.mk). Overview: D.sec = [[sector, [[industry, [t,t,t]]]]], D.s = {t: [name, ticker, day, this year, one year %]}.
   A sector's page: D.sub = [{id, n, how, line, r: [[name, ticker, figure, what it does, one year %]], y: {d: [dates], s: [[multiple of the first]]}}]. */
(function(){var T=Z.T,mk=D.mk?D.mk+(Z.zh?'':' '):'',$=Z.$,K=['#a684e6','#7cd6f0','#f2b56b'],big=function(v){return Z.pc(v,Math.abs(v)>=100?0:1)};
if(D.s){var per=0,PN=T(['今日','今年以来','近一年'],['today','this year','over a year']),FULL=[4,50,100],C=[].slice.call(document.querySelectorAll('.lt .c')),b0=$('per').querySelector('button');
 if(/\d/.test(b0.textContent))PN[0]=T('','on ')+b0.textContent;
 var avg=function(ts){var a=ts.map(function(t){return D.s[t][2+per]}).filter(function(v){return v!=null});return a.length?a.reduce(function(x,y){return x+y},0)/a.length:null};
 var paint=function(){C.forEach(function(a){var v=D.s[a.dataset.t][2+per];a.style.backgroundColor=v==null?'#323560':Z.tone(v,FULL[per]);a.lastChild.textContent=v==null?T('新上市','New'):big(v)});
  var all=[];D.sec.forEach(function(s){s[1].forEach(function(q){var v=avg(q[1]);if(v!=null)all.push([q[0],v])})});all.sort(function(a,b){return b[1]-a[1]});
  var say=function(l){return l.map(function(x){return x[0]+' '+big(x[1])}).join(T('、',', '))},n=all.filter(function(x){return x[1]>0}).length;
  $('say').textContent=T('三只龙头的平均涨跌，'+PN[per]+'有 '+n+' 个子板块上涨。最强的是'+say(all.slice(0,3))+'；最弱的是'+say(all.slice(-3).reverse())+'。','Average move of the three leaders: '+n+' of '+all.length+' industries are up '+PN[per]+'. Strongest: '+say(all.slice(0,3))+'. Weakest: '+say(all.slice(-3).reverse())+'.')};
 Z.seg($('per'),function(v){per=+v;paint()});paint();
 /* a picture of one part of the list: the whole of it would be too small to read */
 var cur=0,box=document.querySelector('.map .hd');
 [].forEach.call(document.querySelectorAll('.sr'),function(e,i){var h=e.querySelector('h3'),b=Z.share(D.sec[i][0],function(){var s=D.sec[i];return {file:mk+T('板块龙头-','leaders-')+s[0]+'-'+D.asof,title:mk+T(s[0]+(/[A-Z]$/.test(s[0])?' ':'')+'板块龙头',s[0]+': the leaders'),sub:T('颜色是'+PN[per]+'的涨跌，截至 ','Colours show the move '+PN[per]+', to ')+D.asof,plot:function(w,wide){
   var x=ZShare.text,q=ZShare.rect,A=wide?150:0,rh=wide?44:64,o='',cw=(w-A)/3;s[1].forEach(function(u,r){var y=r*rh+(wide?0:18);o+=wide?x(0,y+26,u[0],13,500,'#b3b6da'):x(0,y-4,u[0],12,500,'#b3b6da');u[1].forEach(function(t,c){var d=D.s[t],v=d[2+per],X=A+c*cw,H=wide?rh-3:rh-24;o+=q(X,y,cw-3,H,v==null?'#323560':Z.tone(v,FULL[per]));o+=x(X+8,y+H/2+5,cut(d[0],cw-(v==null?16:66)),13,700,'#fff');if(v!=null)o+=x(X+cw-11,y+H/2+5,big(v),12,600,'#fff','end')})});return {h:s[1].length*rh+(wide?0:4),html:o,cls:'sp'}}}});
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
 D.sub.forEach(ini)}
/* lines of at most w, on words or characters */
function wrap(s,w,max){var o=[],c='',a=0,u=Z.zh?s.split(''):s.split(/(?<= )/);u.forEach(function(p){var k=0;for(var i=0;i<p.length;i++)k+=/[\u3000-\u9fff\uff00-\uffef]/.test(p[i])?12:6.3;if(a+k>w&&c&&!/^[，。、；：]/.test(p)){o.push(c);c='';a=0}c+=p;a+=k});if(c)o.push(c);if(o.length>max){o=o.slice(0,max);o[max-1]=o[max-1].slice(0,-1)+'…'}return o}
function shift(h,y){return h.replace(/ (y|y1|y2|cy)="([-\d.]+)"/g,function(_,k,v){return ' '+k+'="'+(+v+y)+'"'}).replace(/ d="([^"]+)"/g,function(_,d){return ' d="'+d.replace(/([ML])([-\d.]+) ([-\d.]+)/g,function(_,c,a,b){return c+a+' '+(+b+y).toFixed(1)})+'"'})}
})();
