/* Market hubs: whole-market map (US, China), freshness of each tool. D is the page's data. */
(function(){var T=Z.T,$=Z.$,zh=Z.zh,NS='http://www.w3.org/2000/svg';
/* ---------- map ---------- */
if(D.r){var box=$('tm'),col=4,A=[],H=[];
 function name(r){return zh||D.k==='us'?r[D.k==='us'?1:2]:r[2]}
 function show(e,r){Z.tip(e,'<b>'+r[2]+'</b> '+r[1]+'<br>'+T('今日 ','Day ')+Z.pc(r[4])+(r[5]===null?'':T('，近一年 ',', one year ')+Z.pc(r[5],1))+'<br>'+T('市值 ','Market value ')+(D.k==='us'?Z.usd(r[3]):zh?(r[3]>=1e4?(r[3]/1e4).toFixed(2)+' 万亿':Z.fmt(r[3],0)+' 亿')+'元':'¥'+Z.fmt(r[3]/10,0)+'bn'))}
 function paint(){A.forEach(function(x){var v=x.r[col];x.a.style.backgroundColor=v===null?'#323560':Z.tone(v,col===4?3:60);if(x.s)x.s.textContent=v===null?'—':Z.pc(v,col===4?2:0)})}
 function draw(){var w=box.clientWidth,small=w<700,R=small?D.r.slice(0,170):D.r,g=D.s.map(function(s,i){return {i:i,v:0,k:[]}});
  if(small)box.style.height=Math.round(w*2.1)+'px';var h=box.clientHeight;
  R.forEach(function(r){g[r[0]].v+=r[3];g[r[0]].k.push({r:r,v:r[3]})});g=g.filter(function(x){return x.v}).sort(function(a,b){return b.v-a.v});
  box.textContent='';A=[];
  Z.squares(g,0,0,w,h).forEach(function(q){var x=q[1],y=q[2],W=q[3],Hh=q[4],top=W>44&&Hh>46?20:0;
   if(top){var i=document.createElement('i');i.textContent=D.s[q[0].i];i.style.cssText='left:'+x+'px;top:'+y+'px;width:'+W+'px;height:20px';box.appendChild(i)}
   Z.squares(q[0].k,x,y+top,W-3,Hh-top-3).forEach(function(c){var r=c[0].r,a=document.createElement('a'),cw=c[3],ch=c[4],n=name(r),cj=/[\u4e00-\u9fff]/.test(n),fs;if(!cj&&cw<n.length*7+4)n=r[1];fs=Math.min(30,Math.max(10,Math.min(cw/(n.length*(cj?1.16:.76)),ch/2.6)));
    a.href=r[6];a.setAttribute('aria-label',r[2]);a.style.cssText='left:'+c[1]+'px;top:'+c[2]+'px;width:'+cw+'px;height:'+ch+'px';var o={a:a,r:r};
    if(cw>=n.length*fs*(cj?1:.6)+3&&ch>fs*1.25){var b=document.createElement('b');b.textContent=n;b.style.fontSize=fs.toFixed(1)+'px';a.appendChild(b);if(cw>44&&ch>fs*1.2+17){o.s=document.createElement('small');a.appendChild(o.s)}}
    a.onpointermove=function(e){show(e,r)};a.onpointerleave=function(){Z.tip()};box.appendChild(a);A.push(o)})});paint()}
 /* headline figures follow the switch; the year is weighted by value at its start, so winners do not count twice */
 var hb=$('sg').parentNode.querySelectorAll('b'),h0=[].map.call(hb,function(b){return [b.textContent,b.className]});
 function head(){if(col===4)return hb.forEach(function(b,i){b.textContent=h0[i][0];b.className=h0[i][1]});var a=0,z=0,u=0,d=0;
  D.r.forEach(function(r){var c=r[5];if(c===null)return;z+=r[3];a+=r[3]/(1+c/100);if(c>0)u++;if(c<0)d++});var v=(z/a-1)*100;hb[0].textContent=Z.pc(v,1);hb[0].className='n '+(v>0?'up':'dn');hb[1].textContent=u;hb[2].textContent=d}
 Z.seg($('sg'),function(v){col=+v;paint();head()});draw();
 if(Z.share){var sg=$('sg'),ct=document.createElement('div');ct.className='ctl';sg.parentNode.insertBefore(ct,sg);ct.appendChild(sg);ct.appendChild(Z.share(document.querySelector('h1').textContent,function(){
  var us=D.k==='us',nt=document.querySelector('.nt.hn'),dt=(/\d{4}-\d\d-\d\d/.exec(nt&&nt.textContent)||[''])[0],q=[].map.call(hb,function(b){return b.textContent}),yr=col!==4;
  return {file:T(us?'美股热力图-':'A股热力图-',us?'us-market-map-':'a-share-map-')+(yr?T('近一年-','one-year-'):'')+dt,title:T(us?'美股热力图':'A股热力图',us?'US market map':'China A-share map')+(yr?T('：近一年',', one year'):''),
   num:[q[0],'','#b3b6da',T('市值加权，'+q[1]+' 只涨，'+q[2]+' 只跌','weighted by value; '+q[1]+' up, '+q[2]+' down')+(dt?T('，',', ')+dt:'')],
   plot:function(w,wide){var h=wide?460:640,G=D.s.map(function(s){return {n:s,k:[]}}),R=D.r.slice().sort(function(a,b){return b[3]-a[3]}).slice(0,wide?260:150);
    R.forEach(function(r){var n=name(r);G[r[0]].k.push({n:!/[\u4e00-\u9fff]/.test(n)&&n.length>6?r[1]:n,v:r[3],c:r[col]})});return {h:h,html:ZShare.map(w,h,G,yr?60:3,yr?0:2)}}}}))}
 var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;draw()}})}
/* ---------- the fear index (US) ---------- */
if(D.f&&window.ZFear){var fk=ZFear(D.f);fk.mount($('fk'));if(Z.share)$('fk').querySelector('.fxh').appendChild(Z.share(T('珍兴恐慌指数','ZX fear index'),fk.spec))}
/* ---------- freshness ---------- */
var C={};function ago(ms){var m=Math.max(1,Math.round(ms/6e4)),h=Math.round(m/60),d=Math.round(h/24);return m<60?m+T(' 分钟前',' min ago'):h<48?h+T(' 小时前',' h ago'):d+T(' 天前',' days ago')}
function put(e,s){var t=Date.parse(s);if(!t)throw 0;var a=Date.now()-t;e.textContent=T('更新于 ','Updated ')+ago(a);e.classList.toggle('old',a>e.dataset.stale*36e5)}
[].forEach.call(document.querySelectorAll('.fr'),function(e){if(e.dataset.t)return put(e,e.dataset.t);var u=e.dataset.fresh;if(!u)return;
 (C[u]=C[u]||fetch(u,{cache:'no-cache'}).then(function(r){if(!r.ok)throw 0;return r.json()})).then(function(j){put(e,e.dataset.ts.split('.').reduce(function(a,k){return a&&a[k]},j));
  var v=$('ahv');if(v&&u.indexOf('afterhours')>0){var x=j.rows.filter(function(r){return r.t==='VOO'})[0];if(x){v.firstChild.textContent=Z.pc(x.chg);v.firstChild.className='n '+Z.cl(x.chg)}}}).catch(function(){e.textContent=''})})
})();
