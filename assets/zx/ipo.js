/* One IPO: price since listing, margin through the offer, lots as dots, the picture to share. */
(function(){
var T=Z.T,css=getComputedStyle(document.documentElement),UP=css.getPropertyValue('--up').trim(),DN=css.getPropertyValue('--dn').trim();
/* the close, on the reader's clock in Hong Kong time */
var hk=new Date(Date.now()+288e5),day=hk.toISOString().slice(0,10),h=hk.getUTCHours();
[].forEach.call(document.querySelectorAll('[data-close]'),function(x){var c=x.dataset.close;
 if(day>c||day===c&&h>=10)x.textContent=day===c&&h<12?T('孖展已截止，现金申购到中午','Margin closed, cash orders until noon'):T('已截止，等配发结果','Closed, results pending');else if(day===c)x.textContent=T('今天中午截止','Closes at noon today')});
function two(n){return (n<10?'0':'')+n}
function when(t,hr){var d=new Date(t+288e5);return T(d.getUTCMonth()+1+' 月 '+d.getUTCDate()+' 日',d.getUTCDate()+' '+'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[d.getUTCMonth()])+(hr?' '+two(d.getUTCHours())+':'+two(d.getUTCMinutes()):'')}
function step(r,n){var p=Math.pow(10,Math.floor(Math.log(r/n)/Math.LN10));return [1,2,5,10].map(function(m){return m*p}).filter(function(x){return r/x<=n})[0]}
/* pic: [width, height] of a picture to share; then the drawing is returned and the page left alone */
/* o: pts [[x,value]], log, col, ticks, lines [[value,text]], lab(value), at(i), xs [[x,text]] */
function line(id,o,pic){var e=Z.$(id),W=pic?pic[0]:e.clientWidth,H=pic?pic[1]:e.clientHeight,R=W<700?58:84,n=o.pts.length-1,F=o.log?Math.log:function(v){return v},V=o.pts.map(function(p){return F(p[1])}).concat((o.fit||[]).map(F)),lo=Math.min.apply(0,V),hi=Math.max.apply(0,V),q=(hi-lo)*.07||.1;lo-=q;hi+=q;
 var x0=o.pts[0][0],x1=o.pts[n][0],X=function(v){return (v-x0)/(x1-x0||1)*(W-R)},Y=function(v){return 10+(hi-F(v))/(hi-lo)*(H-40)},s='<defs><linearGradient id="g'+id+'" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="'+o.col+'" stop-opacity=".34"/><stop offset="1" stop-color="'+o.col+'" stop-opacity="0"/></linearGradient></defs>',L=Y(o.pts[n][1]);
 o.ticks.forEach(function(v){var y=Y(v);if(y>8&&y<H-30&&Math.abs(y-L)>14)s+='<path d="M0 '+y+'H'+(W-R)+'" stroke="#20234a"/><text x="'+(W-R+10)+'" y="'+(y+4)+'">'+o.lab(v)+'</text>'});
 var d='';o.pts.forEach(function(p,i){d+=(i?'L':'M')+X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)});
 s+='<path d="'+d+'L'+X(x1)+' '+(H-26)+'L0 '+(H-26)+'Z" fill="url(#g'+id+')"/>';
 (o.lines||[]).forEach(function(l){var y=Y(l[0]),z=function(a,b){var m=1e9;o.pts.forEach(function(p){var x=X(p[0]);if(x>=a&&x<=b)m=Math.min(m,Math.abs(Y(p[1])-y+12))});return m},w=l[1].length*9+10,rt=z(W-R-w,W-R)>z(0,w);if(y>4&&y<H-26)s+='<path d="M0 '+y+'H'+(W-R)+'" stroke="#f0f1ff" stroke-dasharray="4 5" opacity=".6"/><text x="'+(rt?W-R-8:0)+'" y="'+(y-7)+'"'+(rt?' text-anchor="end"':'')+' style="fill:#d3d5f0;paint-order:stroke;stroke:#0c0d20;stroke-width:4px">'+l[1]+'</text>'});
 s+='<path d="'+d+'" fill="none" stroke="'+o.col+'" stroke-width="2.6" stroke-linejoin="round"/>'+(n<25?o.pts.map(function(p){return '<circle cx="'+X(p[0])+'" cy="'+Y(p[1])+'" r="2.6" fill="'+o.col+'"/>'}).join(''):'')+'<circle cx="'+X(x1)+'" cy="'+L+'" r="5" fill="'+o.col+'"/><text x="'+(W-R+10)+'" y="'+(L+4)+'" style="fill:#fff;font-weight:700">'+o.lab(o.pts[n][1])+'</text>';
 var end=-99;o.xs.forEach(function(t){var x=X(t[0]),w=t[1].length*7+6,c=x>w/2;if(x>=0&&(c?x-w/2:x)>end+10&&x<W-R-6){end=c?x+w/2:x+w;s+='<text x="'+x+'" y="'+(H-6)+'"'+(c?' text-anchor="middle"':'')+'>'+t[1]+'</text>'}});
 if(pic)return s;
 e.setAttribute('viewBox','0 0 '+W+' '+H);e.innerHTML=s+'<g></g>';var g=e.lastChild;
 e.onpointermove=e.onpointerdown=function(ev){var m=ev.clientX-e.getBoundingClientRect().left,k=0;o.pts.forEach(function(p,i){if(Math.abs(X(p[0])-m)<Math.abs(X(o.pts[k][0])-m))k=i});var p=o.pts[k];g.innerHTML='<path d="M'+X(p[0])+' 0V'+(H-26)+'" stroke="#8487b3"/><circle cx="'+X(p[0])+'" cy="'+Y(p[1])+'" r="4.5" fill="#fff"/>';Z.tip(ev,o.at(k))};
 e.onpointerleave=function(){g.innerHTML='';Z.tip()}}
var IN={px:function(W){if(!D.s)return;var t=Date.parse(D.s.s+'T04:00Z'),ts=[t];D.s.k.forEach(function(k){t+=k*864e5;ts.push(t)});var c=D.s.c,o=D.s.o,n=c.length-1,hi=Math.max.apply(0,c.concat(o)),lo=Math.min.apply(0,c.concat(o)),s=step(hi-lo||1,4),tk=[],v,k=Math.max(1,Math.round(n/(W/130)));for(v=Math.ceil(lo/s)*s;v<=hi;v+=s)tk.push(v);
  var f=function(v){return Z.fmt(v,v<10?2:v<100?1:0)};
  return {num:[f(c[n]),Z.pc((c[n]/o-1)*100,1),c[n]>=o?UP:DN,when(ts[n])+T('收盘，和发行价比',' close, against the offer price')],pts:c.map(function(v,i){return [i,v]}),fit:[o],col:c[n]>=o?UP:DN,ticks:tk,lines:[[o,T('发行价 ','Offer ')+f(o)]],lab:f,xs:ts.map(function(t,i){return [i,when(t)]}).filter(function(_,i){return i%k===0}),
   at:function(i){return when(ts[i])+'<br>'+T('收盘 ','Close ')+'<b>'+Z.fmt(c[i],2)+'</b><br>'+T('比发行价 ','Against the offer ')+Z.pc((c[i]/o-1)*100,1)}}},
 mg:function(){if(!D.h)return;var P=D.h.map(function(p){return [Date.parse(p[0].replace('Z',':00Z')),p[1]]}),lab=function(v){return Z.fmt(v,v>=100||v%1===0?0:v>=1?1:2)+T(' 倍','x')},xs=[],d0=Math.ceil((P[0][0]+288e5)/864e5)*864e5-288e5;for(;d0<P[P.length-1][0];d0+=864e5)xs.push([d0,when(d0)]);if(!xs.length||xs[0][0]-P[0][0]>216e5)xs.unshift([P[0][0],when(P[0][0],1)]);
  return {num:[lab(P[P.length-1][1]),'','',when(P[P.length-1][0],1)+T(' 的孖展倍数',' margin cover')],pts:P,log:1,col:'#a684e6',ticks:[.1,1,10,100,1000,1e4],lines:D.cc?[[10,T('10 倍，公配 10%','10x: 10% public')],[50,T('50 倍，公配 20%','50x: 20% public')]]:[[1,T('1 倍，刚好足额','1x: fully covered')]],lab:lab,xs:xs,at:function(i){return when(P[i][0],1)+'<br>'+T('孖展 ','Margin ')+'<b>'+lab(P[i][1])+'</b>'}}}};
function draw(){Object.keys(IN).forEach(function(id){var e=Z.$(id),o=e&&IN[id](e.clientWidth);if(o)line(id,o)})}
draw();var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;draw()}});
var od=document.querySelector('.od');if(od)ZShare.field(od);
Object.keys(IN).forEach(function(id){var e=Z.$(id),h=e&&e.parentNode.querySelector('.hd'),t=h&&h.querySelector('h2').textContent;if(!h||!IN[id](900))return;
 var nt=h.querySelector('.nt');if(nt)nt.style.marginRight='auto';
 h.appendChild(Z.share(t,function(){var p=h.querySelector('.nt');return {file:D.n+'-'+D.c+(id==='px'?T('-股价','-price'):T('-孖展','-margin')),title:D.n+T('：',': ')+t,num:IN[id](900).num,sub:p&&/[。.]$/.test(p.textContent)?p.textContent:'',
  plot:function(w,wide){var H=wide?400:300;return {h:H,html:line(id,IN[id](w),[w,H])}}}}))});
function dealt(){var s=D.sh;if(!s)return T('还没有读到孖展数据，有了预测再来分享。','There is no margin reading yet. Come back once there is a forecast.');
 var col=['#3fa9cc','#c98a35','#9a78e0'],nm=T(['一手','甲尾','乙头'],['One lot','Top of pool A','First of pool B']),st=document.querySelector('[data-close]');
 return {file:D.n+'-'+D.c,title:D.n+(D.got?T(' 配发结果',': how it was dealt'):T(' 中签率预测',': allotment odds')),stamp:s.stamp,legend:nm.map(function(n,i){return [n,col[i]]}),
  cards:[{name:D.n,right:s.right,rsub:s.rsub,sub:D.c+(st?T('，',', ')+st.textContent:''),tiers:s.t,foot:s.foot}],
  note:D.got?T('100 个点代表 100 个申购人，亮的分到了股份；平均一手以上写人均手数。数据来自港交所配发结果公告。','100 dots are 100 applicants and the lit ones got shares; from one lot up the average is shown. From the results filed with HKEX.'):T('100 个点代表 100 个申购人，亮的能中签；平均一手以上写人均手数，小字是误差范围。按多数新股照顾小额申购估算。','100 dots are 100 applicants and the lit ones get shares; from one lot up the average is shown, with the error range below.')}}
ZShare(Z.$('shr'),dealt);
if(od&&D.sh){var oh=od.querySelector('h2');Z.row(oh,Z.share(oh.textContent,dealt))}
})();
