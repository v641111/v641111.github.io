/* Sort, search and unfold the table of past IPOs; the rows are already in the page. */
(function(){
var hk=new Date(Date.now()+288e5),day=hk.toISOString().slice(0,10);
[].forEach.call(document.querySelectorAll('[data-close]'),function(x){var c=x.dataset.close;
 var h=hk.getUTCHours();if(day>c||day===c&&h>=10){x.textContent=day===c&&h<12?Z.T('孖展已截止，现金申购到中午','Margin closed, cash orders until noon'):Z.T('已截止，等配发结果','Closed, results pending');var w=x.closest('.cd');w.classList.add('end');w.parentNode.appendChild(w)}else if(day===c)x.textContent=Z.T('今天中午截止','Closes at noon today')});
var t=Z.$('pt'),b=t.tBodies[0],rows=[].slice.call(b.rows),q=Z.$('q'),more=Z.$('more');
function show(){t.classList.toggle('cut',!more.hidden&&!q.value.trim())}
function mark(){rows.forEach(function(r,i){r.classList.toggle('x',i>=30)})}
function val(r,c){var v=r.cells[c].dataset.v;return c?+v:v}
t.tHead.addEventListener('click',function(e){var k=e.target.closest('button');if(!k)return;
 var c=+k.dataset.c,h=k.parentNode,up=h.getAttribute('aria-sort')==='descending';
 [].forEach.call(t.tHead.rows[0].cells,function(x){x.removeAttribute('aria-sort')});h.setAttribute('aria-sort',up?'ascending':'descending');
 rows.sort(function(x,y){var a=val(x,c),d=val(y,c);if(a===-1||d===-1)return a===d?0:a===-1?1:-1;return (a<d?-1:a>d?1:0)*(up?1:-1)});
 rows.forEach(function(r){b.appendChild(r)});mark()});
q.addEventListener('input',function(){var s=q.value.trim().toLowerCase();rows.forEach(function(r){r.hidden=!!s&&r.dataset.q.indexOf(s)<0});show()});
more.onclick=function(){more.hidden=true;show()};
show();
/* this year's IPOs, and where the open ones should land */
var T=Z.T,CO=['#3fa9cc','#c98a35','#9a78e0'],box=Z.$('sc'),tier=0,PT=[];
function ended(o){var e=document.querySelector('.cd[data-c="'+o.c+'"]');return !e||e.classList.contains('end')}
function hand(v){return v<1?(v<.01?+(v*100).toPrecision(2):v<.1?Z.fmt(v*100,1):Z.fmt(v*100,0))+'%':Z.fmt(v,v<10?1:0)+T(' 手',' lots')}
function chart(){box.innerHTML='<svg viewBox="0 0 '+box.clientWidth+' '+box.clientHeight+'">'+plot(box.clientWidth,box.clientHeight)+'</svg>';Z.$('k2').hidden=!D.open.some(function(o){return !ended(o)});box.closest('.sc').style.setProperty('--tc',CO[tier])}
function plot(W,H){var l=52,r=14,t=16,b=40,k=3+tier,op=D.open.filter(function(o){return !ended(o)}),L=Math.log10;
 var ys=D.past.map(function(p){return p[k]}).concat(op.map(function(o){return o.t[tier][1]})),y0=L(Math.min.apply(0,ys))-.12,y1=L(Math.max.apply(0,ys.concat(op.map(function(o){return o.t[tier][2]}))))+.12,xs=D.past.map(function(p){return p[2]}).concat(op.map(function(o){return o.s})),x0=L(Math.min.apply(0,xs))-.08,x1=L(Math.max.apply(0,xs))+.08;
 var X=function(v){return l+(L(v)-x0)/(x1-x0)*(W-l-r)},Y=function(v){return H-b-(L(v)-y0)/(y1-y0)*(H-t-b)},h='',c=CO[tier];
 for(var e=Math.ceil(y0);e<=y1;e++){var v=Math.pow(10,e),y=Y(v);h+='<path class="gr" d="M'+l+' '+y+'H'+(W-r)+'"/><text x="'+(l-9)+'" y="'+(y+4)+'" text-anchor="end">'+(v<1?+(v*100).toPrecision(1)+'%':Z.fmt(v,0)+T(' 手',v===1?' lot':' lots'))+'</text>'}
 for(e=Math.ceil(x0);e<=x1;e++){v=Math.pow(10,e);h+='<text x="'+X(v)+'" y="'+(H-b+20)+'" text-anchor="middle">'+Z.fmt(v,0)+T(' 倍','x')+'</text>'}
 h+='<text x="'+(W-r)+'" y="'+(H-3)+'" text-anchor="end">'+T('最终认购倍数，越往右越热','Final cover, hotter to the right')+'</text>';
 PT=D.past.map(function(p){var q={x:X(p[2]),y:Y(p[k]),h:'<b>'+p[0]+'</b> '+p[1]+'<br>'+T('最终认购 ','Final cover ')+Z.fmt(p[2],p[2]<100?1:0)+T(' 倍','x')+'<br>'+T('实际 ','Actual ')+hand(p[k])+(p[6]?T('，按比例分配',', pro rata'):'')};
  h+=p[6]?'<circle cx="'+q.x+'" cy="'+q.y+'" r="4" fill="none" stroke="'+c+'" stroke-width="1.6"/>':'<circle cx="'+q.x+'" cy="'+q.y+'" r="4.6" fill="'+c+'" fill-opacity=".82" stroke="#15172f" stroke-width="1"/>';return q});
 var lab=[];op.sort(function(p,q){return q.t[tier][0]-p.t[tier][0]}).forEach(function(o){var u=o.t[tier],x=X(o.s),y=Y(u[0]),z=x>W-130;
  h+='<path d="M'+x+' '+Y(u[1])+'V'+Y(u[2])+'" stroke="#fff" stroke-opacity=".55" stroke-width="2" stroke-linecap="round"/><path d="M'+x+' '+(y-7.6)+'L'+(x+7.6)+' '+y+'L'+x+' '+(y+7.6)+'L'+(x-7.6)+' '+y+'Z" fill="#fff" stroke="#15172f" stroke-width="2" stroke-linejoin="round"/>';
  var ly=y+4;lab.forEach(function(m){if(Math.abs(m[0]-x)<120&&Math.abs(m[1]-ly)<17)ly=m[1]+17});lab.push([x,ly]);
  h+='<text class="ol" x="'+(z?x-13:x+13)+'" y="'+ly+'"'+(z?' text-anchor="end"':'')+'>'+o.n+'</text>';
  PT.push({x:x,y:y,h:'<b>'+o.n+'</b> '+o.c+'<br>'+T('预计最终认购 ','Expected cover ')+o.st+'<br>'+T('预测 ','Forecast ')+u[3]+T('，范围 ',', range ')+u[4]})});
 return h}
function near(e){var q=box.getBoundingClientRect(),x=e.clientX-q.left,y=e.clientY-q.top,m=null,g=26;PT.forEach(function(p){var u=Math.hypot(p.x-x,p.y-y);if(u<=g){g=u;m=p}});Z.tip(e,m&&m.h)}
box.addEventListener('pointermove',near);box.addEventListener('pointerdown',near);box.addEventListener('pointerleave',function(){Z.tip()});
Z.seg(Z.$('tier'),function(v){tier=+v;chart()});chart();
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;chart()}});
ZShare.field(document.querySelector('.now'));
if(Z.share){var ph=document.querySelector('.past .hd h2'),hs=document.createElement('div');Z.$('q').before(hs);hs.style.marginLeft='auto';hs.appendChild(Z.share(ph.textContent,function(){var keep=PT,n=T(['一手','甲尾','乙头'],['One lot','Top of pool A','First of pool B'])[tier];
 return {file:T('港股新股中签率-','hk-ipo-odds-')+n,title:ph.textContent+T('：',': ')+n,sub:T('一个点是一只新股，取自港交所的配发结果公告。实心照顾小额申购，空心按比例分配。','One dot per IPO, from the results filed with HKEX. Filled: small orders favoured. Hollow: pro rata.'),
  plot:function(w,wide){var h=wide?440:400,s=plot(w,h);PT=keep;return {h:h,html:'<g id="sc">'+s+'</g>'}}}}))}
/* the open books as a picture to save or share */
ZShare(Z.$('shr'),function(){var on=D.open.filter(function(o){return !ended(o)}),off=D.open.filter(ended);
 if(!D.open.length)return T('现在没有可以分享的预测，等新股开始招股再来。','There is no forecast to share right now. Come back when an IPO opens.');
 var names=T(['一手','甲尾','乙头'],['One lot','Top of pool A','First of pool B']);
 return {file:T('港股新股中签率预测','hk-ipo-odds')+'-'+day,title:T('港股新股中签率预测','HK IPO allotment odds'),stamp:Z.$('stamp').textContent,legend:names.map(function(n,i){return [n,CO[i]]}),
  cards:on.map(function(o){return {name:o.n,right:o.m,rsub:T('孖展认购','margin cover'),sub:o.c+T('，',', ')+document.querySelector('.cd[data-c="'+o.c+'"] i[data-close]').textContent,
    tiers:o.t.map(function(u,i){return [u[0],u[3],u[4],CO[i]]}),foot:T('一手 ','One lot HK$')+o.k+T(' 港元，预计最终认购 ',', final cover about ')+o.st+T('，公配 ',', ')+o.p+T(' 手',' public lots')}})
   .concat(off.length?[{head:T('已截止，等配发结果','Closed, results pending')}].concat(off.map(function(o){return {line:[o.n].concat(o.t.map(function(u){return u[3]}))}})):[]),
  note:T('100 个点代表 100 个申购人，亮的能中签；平均一手以上写人均手数，小字是误差范围。按多数新股照顾小额申购估算。','100 dots are 100 applicants and the lit ones get shares; from one lot up the average is shown, with the error range below. Assumes small applications are favoured, as in most IPOs.')}});
})();
