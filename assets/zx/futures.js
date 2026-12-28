/* Index futures (scripts/gen_futures.py): the live table of discounts, the map of strategies and three calculators.
   Prices are read by the browser: contracts from Eastmoney, the four indices from Tencent. */
(function(P){var $=Z.$,DAY=864e5,NOW=D.now||{},W=function(v,d){return Z.fmt(v/1e4,d==null?1:d)+' 万'},LIVE=null;
function mn(v,d){return (v>0?'+':v<0?'−':'')+Z.fmt(Math.abs(v),d)}
function days(e,t){return Math.round((Date.parse(e+'T00:00Z')-Date.parse(t+'T00:00Z'))/DAY)}
function rate(p,c,t){var b=(c[1]/p.s-1)*100,n=days(c[2],t);return {b:b,a:n>=5?b*365/n:null,n:n}}
function today(){return new Date(Date.now()+288e5).toISOString().slice(0,10)}
var day=D.asof;
/* quotes */
var CODE={'04':'IF','07':'IH','06':'IC','15':'IM'};
function quotes(){var codes=Object.keys(NOW).map(function(k){return NOW[k].q});
 return Promise.all([fetch('https://qt.gtimg.cn/q='+codes.join(',')).then(function(r){return r.text()}),fetch('https://futsseapi.eastmoney.com/list/8?pageSize=80&pageIndex=0&orderBy=dm&sort=asc&field=dm,name,p,ccl').then(function(r){return r.json()})]).then(function(a){
  var x={},f={},tm='';a[0].split(';').forEach(function(s){var m=s.match(/v_(\w+)="([^"]+)"/);if(!m)return;var q=m[2].split('~');x[m[1]]=+q[3];if(q[30]>tm)tm=q[30]});
  a[1].list.forEach(function(q){var p=CODE[q.dm.slice(0,2)],m=q.name.match(/\d{4}$/);if(p&&q.dm[2]==='1'&&m&&+q.p)f[p+m[0]]=[+q.p,q.ccl]});
  return {x:x,f:f,day:tm.slice(0,4)+'-'+tm.slice(4,6)+'-'+tm.slice(6,8),at:tm.slice(8,10)+':'+tm.slice(10,12)}})}
function cell(td,h){if(td.innerHTML!==h){td.innerHTML=h;if(LIVE&&!Z.still){td.classList.add('fl');setTimeout(function(){td.classList.remove('fl')},500)}}}
function col(v,t){return '<span class="'+(v>0?'up':v<0?'dn':'')+'">'+t+'</span>'}
function paint(){Object.keys(NOW).forEach(function(k){var p=NOW[k],h=document.querySelector('#bt [data-x='+k+'] i');if(h)h.textContent=Z.fmt(p.s,2);p.c.forEach(function(c){var r=document.querySelector('#bt [data-c='+c[0]+']');if(!r)return;var q=rate(p,c,day),t=r.children,g=c[1]-p.s;
  cell(t[1],Z.fmt(c[1],1));cell(t[2],col(q.b,mn(g,1)));cell(t[3],col(q.b,Z.pc(q.b,2)));cell(t[4],q.a==null?'—':col(q.a,Z.pc(q.a,1)));cell(t[5],(g<0?'−':'')+Z.fmt(Math.abs(g*p.m),0)+' 元');if(c[3])cell(t[6],Z.fmt(c[3],0))})})}
var calc=[];
function ask(){quotes().then(function(q){if(q.day<=D.asof)return;
  /* the index stops at noon and at 15:00 and so do the contracts: one time serves both */
  Object.keys(NOW).forEach(function(k){var p=NOW[k];if(!q.x[p.q]||!p.c.every(function(c){return q.f[c[0]]}))return;p.s=q.x[p.q];p.c.forEach(function(c){c[1]=q.f[c[0]][0];c[3]=q.f[c[0]][1]})});
  day=q.day;LIVE=q.at;paint();calc.forEach(function(f){f()});
  var open=q.at<'15:00'&&q.day===today();if($('lt'))$('lt').textContent=(open?'盘中 '+q.at+'，每 30 秒刷新':+q.day.slice(5,7)+' 月 '+ +q.day.slice(8)+' 日收盘价')+'。绿色是贴水，期货比指数便宜；红色是升水。';
  if($('hn')){var c=NOW.IC.c[2],r=rate(NOW.IC,c,day);if(r.a!=null){$('hn').textContent=Z.pc(r.a,1);$('ht').textContent='IC 当季合约折合一年，'+(open?'盘中 '+q.at:+q.day.slice(5,7)+' 月 '+ +q.day.slice(8)+' 日收盘')}}}).catch(function(){})}
if(D.now&&($('bt')||calc)){ask();setInterval(function(){var n=new Date(Date.now()+288e5),m=n.getUTCHours()*60+n.getUTCMinutes(),w=n.getUTCDay();if(!document.hidden&&w%6&&(m>=569&&m<=691||m>=779&&m<=902))ask()},3e4)}
P.SH.cv=function(){return {sub:(LIVE&&LIVE<'15:00'?'盘中 '+LIVE:+day.slice(5,7)+' 月 '+ +day.slice(8)+' 日收盘')+'，折合一年',plot:function(w,wide){var y=0,h='',H=wide?21:30,mx=0;['IC','IM','IF','IH'].forEach(function(k){NOW[k].c.forEach(function(c){var a=rate(NOW[k],c,day).a;if(a!=null)mx=Math.max(mx,Math.abs(a))})});
  ['IC','IM','IF','IH'].forEach(function(k){h+=ZShare.text(0,y+12,NOW[k].n+'，指数 '+Z.fmt(NOW[k].s,0),12,600,'#b3b6da');y+=20;NOW[k].c.forEach(function(c){var r=rate(NOW[k],c,day),v=r.a==null?0:r.a;h+=ZShare.text(0,y+H*.62,c[0],13,600,'#f0f1ff')+ZShare.rect(74,y+H*.2,Math.max(1,Math.abs(v)/(mx||1)*(w-220)),H*.55,v<0?'#2ecf90':'#ff5f6e',2)+ZShare.text(w-70,y+H*.62,mn(c[1]-NOW[k].s,0)+' 点',12,500,'#b3b6da','end')+ZShare.text(w,y+H*.62,r.a==null?'临近到期':Z.pc(r.a,1),13,700,'#fff','end');y+=H});y+=8});return {h:y,html:h}}}};
/* the map: yearly return against the worst fall */
if($('map'))(function(){var el=$('map'),C=P.col;
 function draw(w,h,sm){var M=D.map,x0=Math.min.apply(0,M.map(function(m){return m.x}))-3,y1=Math.max.apply(0,M.map(function(m){return m.y}))+1.4,y0=Math.min.apply(0,M.map(function(m){return m.y}))-1.4,L=42,B=h-34,X=function(v){return L+16+v/x0*(w-L-30)},Y=function(v){return 12+(y1-v)/(y1-y0)*(B-12)},H='',k;
  for(k=Math.ceil(y0/2)*2;k<=y1;k+=2)H+='<line x1="'+L+'" x2="'+w+'" y1="'+Y(k)+'" y2="'+Y(k)+'" stroke="'+(k?'#20234a':'#6b6d98')+'"/><text x="'+(L-8)+'" y="'+(Y(k)+4)+'" text-anchor="end">'+(k?Z.pc(k,0):'0')+'</text>';
  for(k=0;k>x0;k-=10)H+='<text x="'+X(k)+'" y="'+(h-14)+'" text-anchor="middle">'+(k?'跌过 '+(-k)+'%':'没跌过')+'</text>';
  var bx=[],pts=M.map(function(m){return {m:m,x:X(m.x),y:Y(m.y)}}).sort(function(a,b){return a.y-b.y});
  pts.forEach(function(p){bx.push([p.x-7,p.y-7,p.x+7,p.y+7])});
  pts.forEach(function(p){var t=p.m.n,W=0,i;for(i=0;i<t.length;i++)W+=t.charCodeAt(i)>255?12.4:6.8;var best=null;[[11,4],[-11-W,4],[-W/2,-12],[-W/2,21],[8,-9],[8,17],[-8-W,-9],[-8-W,17],[11,30],[-W/2,-26]].some(function(o){var a=[p.x+o[0],p.y+o[1]-11,p.x+o[0]+W,p.y+o[1]+3];if(a[0]<L||a[2]>w||a[1]<0||a[3]>B+6)return false;if(bx.some(function(b){return a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1]&&!(b[0]===p.x-7&&b[1]===p.y-7)}))return false;best=o;bx.push(a);return true});
   H+='<circle cx="'+p.x.toFixed(1)+'" cy="'+p.y.toFixed(1)+'" r="6.5" fill="'+C[p.m.c]+'"/>'+(best?'<text x="'+(p.x+best[0]).toFixed(1)+'" y="'+(p.y+best[1]).toFixed(1)+'" style="fill:#f0f1ff;font-size:12.5px;font-weight:600">'+t+'</text>':'')});
  return {html:H,p:pts}}
 function go(){var w=el.clientWidth,h=el.clientHeight,r=draw(w,h);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=r.html;el.onpointermove=el.onpointerdown=function(e){var b=el.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top,m=null,d=900;r.p.forEach(function(p){var q=(p.x-x)*(p.x-x)+(p.y-y)*(p.y-y);if(q<d){d=q;m=p.m}});if(m)Z.tip(e,'<b>'+m.n+'</b><br>'+m.t+'<br>每年 <b>'+Z.pc(m.y,1)+'</b>，最大回撤 <b>'+Z.pc(m.x,0)+'</b>');else Z.tip()};el.onpointerleave=function(){Z.tip()}}
 go();P.redraw.push(go);
 P.SH.map=function(){return {sub:'2022 年 7 月以来，每年平均收益和最大跌幅，不加杠杆',legend:[['滚贴水',C.a],['价差',C.v],['加期权',C.s],['对冲',C.p],['对照',C.g]],plot:function(w,wide){var h=wide?390:430;return {h:h,html:draw(w,h).html,cls:'sp'}}}}})();
/* calculators */
function n(e){return parseFloat(e.value.replace(/[,，]/g,''))||0}
function box(a){return a.map(function(r){return '<div><small>'+r[0]+'</small><b class="'+(r[3]||'')+'">'+r[1]+'</b><p>'+r[2]+'</p></div>'}).join('')}
function pic(id,sub,rows){P.SH[id]=function(){return {sub:sub(),plot:function(w,wide){var y=0,h='',H=wide?52:64;rows().forEach(function(r){h+=ZShare.rect(0,y,w,.8,'#2b2e58',0)+ZShare.text(0,y+H*.4,r[0],13,500,'#b3b6da')+ZShare.text(0,y+H*.76,r[2],11,400,'#8487b3')+ZShare.text(w,y+H*.56,r[1],19,700,r[3]==='up'?'#ff5f6e':r[3]==='dn'?'#2ecf90':'#f2b56b','end');y+=H});return {h:y,html:h}}}}}
function tool(id,ins,fn,sh,sub){var o=$(id+'-o');if(!o)return;var last,e=ins.map(function(i){return $(id+'-'+i)}),go=function(){last=fn.apply(0,[NOW[e[0].value]].concat(e.slice(1).map(n),[e[0].value]));o.innerHTML=box(last)};e.forEach(function(x){x.oninput=x.onchange=go});calc.push(go);go();pic(sh,function(){return sub(NOW[e[0].value],e)},function(){return last})}
tool('cr',['p','m','g'],function(p,m,g){var c=p.c[2],one=p.c[0][1]*p.m,k=Math.floor(m*1e4/one),r=rate(p,c,day),v=k*one,b=-(r.a||0)/100*v,x=g/100*v;
 if(!k)return [['能买','0 手','一手要 '+W(one)+'，不加杠杆还不够'],['一手金额',W(one),'按当月合约'],['可以考虑','指数基金','几百元就能买','']];
 return [['能买',k+' 手','合约金额 '+W(v)+'，占投入的 '+Math.round(v/m/100)+'%'],['保证金约',W(v*.14),'按 14% 算，其余可以放货币基金'],['一年贴水',(b<0?'−':'+')+W(Math.abs(b)),c[0]+' 折合一年 '+Z.pc(r.a,1),b>0?'up':'dn'],['加上指数涨跌',(b+x<0?'−':'+')+W(Math.abs(b+x)),'指数 '+Z.pc(g,0)+'，一年合计 '+Z.pc((b+x)/v*100,1),b+x>0?'up':'dn']]},'cr',function(p,e){return p.n+'，投入 '+e[1].value+' 万元，不加杠杆'});
tool('ch',['p','m','b'],function(p,m,b){var one=p.c[2][1]*p.m,h=m*1e4*b/one,k=Math.round(h),r=rate(p,p.c[2],day),v=k*one,c=(r.a||0)/100*v;
 return [['要卖',k+' 手','算出来是 '+h.toFixed(2)+' 手，取整数'],['对冲掉',m?Math.round(v/(m*b||1)/100)+'%':'—','合约金额 '+W(v)],[c<0?'一年付出':'一年多得',k?W(Math.abs(c)):'—',p.c[2][0]+' 折合一年 '+Z.pc(r.a,1),c<0?'dn':'up'],['账户里至少留',W(v*.3),'合约金额的三成，应付大涨']]},'chc',function(p,e){return '用'+p.n+'期货对冲 '+e[1].value+' 万元股票'});
tool('cm',['p','m','n','r'],function(p,m,k,r){var c=p.c[0],N=c[1]*p.m*k,E=m*1e4,q=r/100,f=N?(E/N-q)/(1-q):0,z=N?E/N:0;
 if(!N)return [['先填手数','—','至少 1 手']];
 if(f<0)return [['合约金额',W(N),k+' 手 '+c[0]],['保证金',W(N*q),'账户只有 '+W(E)],['结果','买不了','还差 '+W(N*q-E),'dn']];
 return [['合约金额',W(N),'账户资金的 '+(N/E).toFixed(1)+' 倍'],['保证金占用',W(N*q),'剩下 '+W(E-N*q)+' 可用'],['跌多少要补钱',f>=1?'不会':'−'+(f*100).toFixed(1)+'%',f>=1?'资金足够':'期货跌到 '+Z.fmt(c[1]*(1-f),0)+' 点左右',f>=1?'':'dn'],['亏光',z>=1?'不会':'−'+(z*100).toFixed(1)+'%',z>=1?'没有加杠杆':'期货跌到 '+Z.fmt(c[1]*(1-z),0)+' 点左右',z>=1?'':'dn']]},'cm',function(p,e){return p.n+'，'+e[1].value+' 万元买 '+e[2].value+' 手'});
P.wire()})(Z.P);
