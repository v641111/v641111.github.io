/* City pages (scripts/gen_city.py): the ZIP code map, the list, and the bar of links that follows the reader. */
(function(){var $=Z.$,T=Z.T,svg=$('map'),hm=$('hm'),G,ps={},K=Object.keys(D.Z).length?1:2,SEL='',V=[0,0,1000,1000],raf,OF={},LO=[],HI=[];
function mon(v){return Z.zh?(v>=1e6?Math.round(v/1e4):+(v/1e4).toFixed(1))+' 万美元':v>=1e6?'$'+(v/1e6).toFixed(2)+'m':'$'+Z.fmt(v,0)}
function inc(v){return v>=250000?T('25 万美元以上','over $250,000'):mon(v)}
var F=[0,mon,inc,function(v){return Math.round(v)+'%'},function(v){return (v<10?+v.toFixed(1):Math.round(v))+'%'}],NM=['',T('挂牌价','Asking price'),T('家庭收入','Income'),T('本科以上','Degrees'),T('华人','Chinese')];
/* 1 price, 2 income, 3 degrees, 4 Chinese share */
function val(z,k){if(k===1){var q=D.Z[z];return q&&q[4]>=(D.big>5?3:2)?q[0]:null}var g=G.z[z];return g[1]<200?null:g[k]}
var ST=[[42,45,92],[92,70,166],[166,132,230],[239,230,255]];
function col(t){t=Math.max(0,Math.min(1,t))*3;var i=Math.min(2,Math.floor(t)),a=ST[i],b=ST[i+1];return 'rgb('+a.map(function(x,j){return Math.round(x+(b[j]-x)*(t-i))})+')'}
function L(v){return K===1?Math.log(v):v}
function scale(){[1,2,3,4].forEach(function(k){var a=[];for(var z in G.z){var v=val(z,k);if(v!=null)a.push(v)}a.sort(function(x,y){return x-y});if(!a.length){LO[k]=0;HI[k]=1;return}
 LO[k]=k===4?0:a[Math.floor(a.length*.05)];HI[k]=a[Math.min(a.length-1,Math.floor(a.length*(k===4?.98:.96)))];if(k===4)HI[k]=Math.max(3,HI[k]);if(HI[k]<=LO[k])HI[k]=LO[k]*1.2+1})}
function shade(z){var v=val(z,K);return v==null?'#1b1d3a':col((L(v)-L(LO[K]))/(L(HI[K])-L(LO[K])))}
function paint(){for(var z in ps)ps[z].style.fill=shade(z);$('k0').textContent=F[K](LO[K]);$('k1').textContent=F[K](HI[K])+T(' 以上',' and up')}
if(D.sl)(function(){var go=function(){fetch('/assets/metro/geo/'+D.sl+'.json').then(function(r){return r.json()}).then(function(g){G=g;scale();if(hm)back();if(svg)start()})};
 if(hm||!('IntersectionObserver' in window)||!svg)return go();var o=new IntersectionObserver(function(e){if(e[0].isIntersecting){o.disconnect();go()}},{rootMargin:'900px'});o.observe(svg)})();
/* no photo: the map itself is the picture at the top */
function back(){var h='';for(var z in G.z)h+='<path d="'+G.z[z][0]+'" fill="'+shade(z)+'"/>';hm.innerHTML=h;hm.classList.add('on')}
function start(){var h='';for(var z in G.z)h+='<path d="'+G.z[z][0]+'" data-z="'+z+'"/>';$('mz').innerHTML=h;
 [].forEach.call($('mz').children,function(p){var z=p.getAttribute('data-z');ps[z]=p;p.onpointermove=function(e){var q=D.Z[z],g=G.z[z],s='<b>'+z+'</b>'+(q?' '+q[5]:'');
   [1,2,3,4].forEach(function(k){var v=val(z,k);if(v!=null)s+='<br>'+NM[k]+' '+F[k](v)});Z.tip(e,s)};p.onpointerleave=function(){Z.tip()};p.onclick=function(){if(OF[z])pick(OF[z],1);else one(z)}});
 for(var k in D.N)D.N[k].forEach(function(z){if(!OF[z])OF[z]=k});
 paint();labels();Z.seg($('mode'),function(v){K=+v;paint()});
 [].forEach.call($('pk').querySelectorAll('button'),function(b){b.onclick=function(){pick(b.getAttribute('data-k'),1)}});$('full').onclick=function(){view([0,0,1000,1000])};
 pick(Object.keys(D.N)[0],0)}
var LB=[];
function labels(){var o={};for(var z in ps){var q=D.Z[z];if(!q)continue;var b=ps[z].getBBox(),w=G.z[z][1],c=o[q[5]]=o[q[5]]||{x:0,y:0,w:0,n:q[5]};c.x+=(b.x+b.width/2)*w;c.y+=(b.y+b.height/2)*w;c.w+=w}
 LB=Object.keys(o).map(function(k){var c=o[k];return {n:c.n,x:c.x/c.w,y:c.y/c.w,w:c.n===D.nm?1e12:c.w}}).filter(function(c){return c.x>20&&c.x<980&&c.y>20&&c.y<980}).sort(function(a,b){return b.w-a.w});put()}
function put(){var s=V[2]*(svg.clientWidth<480?.036:.023),done=[],h='';LB.forEach(function(c){if(done.length>13||c.x<V[0]||c.x>V[0]+V[2]||c.y<V[1]||c.y>V[1]+V[3])return;var w=c.n.replace(/[^\x00-\xff]/g,'aa').length*s*.29;
  if(done.some(function(d){return Math.abs(d.x-c.x)<d.w+w+s*.5&&Math.abs(d.y-c.y)<s*1.7})||c.x-w<V[0]||c.x+w>V[0]+V[2])return;done.push({x:c.x,y:c.y,w:w});
  h+='<text x="'+c.x.toFixed(1)+'" y="'+(c.y+s*.35).toFixed(1)+'" style="font-size:'+s.toFixed(1)+'px;stroke-width:'+(s*.24).toFixed(1)+'px">'+c.n+'</text>'});$('lb').innerHTML=h}
function view(b){cancelAnimationFrame(raf);var a=V.slice(),t0=0;$('full').hidden=b[2]>=999;if(Z.still){V=b;svg.setAttribute('viewBox',V.join(' '));put();return}
 raf=requestAnimationFrame(function f(t){t0=t0||t;var k=Math.min(1,(t-t0)/600),e=1-Math.pow(1-k,3);V=a.map(function(v,i){return v+(b[i]-v)*e});svg.setAttribute('viewBox',V.join(' '));svg.style.setProperty('--w',V[2]/1000);put();if(k<1)raf=requestAnimationFrame(f)})}
function near(zs){var x=1e9,y=1e9,X=0,Y=0;zs.forEach(function(z){if(!ps[z])return;var b=ps[z].getBBox();x=Math.min(x,b.x);y=Math.min(y,b.y);X=Math.max(X,b.x+b.width);Y=Math.max(Y,b.y+b.height)});if(x>1e8)return [0,0,1000,1000];
 var w=Math.min(1000,Math.max(240,(X-x)*2.4,(Y-y)*2.4)),f=function(v){return Math.max(0,Math.min(1000-w,v))};return [f((x+X-w)/2),f((y+Y-w)/2),w,w]}
function span(a,f){a=a.filter(function(v){return v!=null});if(!a.length)return '—';var x=f(Math.min.apply(0,a)),y=f(Math.max.apply(0,a));return x===y?x:Z.zh?x.replace(/ 万美元$/,' 万').replace(/万美元以上/,'万以上')+' 到 '+y:x+' to '+y}
function mark(zs){for(var z in ps)ps[z].classList.remove('sel');zs.forEach(function(z){if(ps[z]){ps[z].classList.add('sel');ps[z].parentNode.appendChild(ps[z])}})}
function facts(zs){var q=zs.map(function(z){return D.Z[z]}).filter(Boolean),g=zs.map(function(z){return G.z[z]}).filter(function(x){return x&&x[1]>=200}),n=0,p=0,cn=0;q.forEach(function(x){n+=x[4]||0});g.forEach(function(x){p+=x[1];cn+=x[1]*(x[4]||0)/100});
 return [[T('挂牌中位价','Median asking price'),span(q.map(function(x){return x[0]}),mon)],[T('每平方英尺','Per square foot'),span(q.map(function(x){return x[1]}),function(v){return '$'+Z.fmt(v,0)})],[T('在售','For sale'),n?Z.fmt(n,0)+T(' 套',''):'—'],
  [T('家庭年收入','Household income'),span(g.map(function(x){return x[2]}),inc)],[T('本科以上学历','Adults with a degree'),span(g.map(function(x){return x[3]}),F[3])],[T('华人','Chinese residents'),p?F[4](cn/p*100):'—'],[T('邮编','ZIP codes'),zs.join(Z.zh?'、':', ')]]
  .filter(function(r){return r[1]!=='—'}).map(function(r){return '<dt>'+r[0]+'</dt><dd>'+r[1]+'</dd>'}).join('')}
function pick(k,go){SEL=k;[].forEach.call($('pk').querySelectorAll('button'),function(b){b.className=b.getAttribute('data-k')===k?'on':''});[].forEach.call($('nb').children,function(a){a.hidden=a.id!==k});
 var x=$('one');if(x)x.remove();$(k).querySelector('dl').innerHTML=facts(D.N[k]);mark(D.N[k]);if(go)view(near(D.N[k]))}
/* a ZIP code nobody wrote about */
function one(z){pick(SEL,0);[].forEach.call($('pk').querySelectorAll('button'),function(b){b.className=''});[].forEach.call($('nb').children,function(a){a.hidden=true});var a=document.createElement('article');a.id='one';
 a.innerHTML='<h3>'+(D.Z[z]?D.Z[z][5]:z)+'<small>'+(D.Z[z]?z:'')+'</small></h3><dl>'+facts([z])+'</dl>';$('nb').appendChild(a);mark([z])}

/* the list */
var zk=0,all=0,box=$('zl');
function zl(){var a=Object.keys(D.Z).map(function(z){return [z].concat(D.Z[z])}).filter(function(x){return x[5]>=(zk>1?Math.max(D.big,12):D.big)&&(zk<2||zk>3||x[3]!=null)&&(zk<4||x[4]!=null)});if(a.length<3)a=Object.keys(D.Z).map(function(z){return [z].concat(D.Z[z])}).filter(function(x){return x[3]!=null&&x[4]!=null});
 a.sort([function(x,y){return y[1]-x[1]},function(x,y){return x[1]-y[1]},function(x,y){return y[3]-x[3]},function(x,y){return x[3]-y[3]},function(x,y){return x[4]-y[4]}][zk]);var m=Math.max.apply(0,a.map(function(x){return x[1]}));if(!all)a=a.slice(0,12);
 box.innerHTML=a.map(function(x){return '<div><span><b>'+x[0]+'</b><small>'+x[6]+'</small></span><i><u style="width:'+(x[1]/m*100).toFixed(1)+'%"></u></i><em class="n">$'+x[1].toLocaleString('en-US')+'</em><em class="n '+(x[3]>0?'up':x[3]<0?'dn':'')+'">'+(x[3]==null?'—':Z.pc(x[3],1))+'</em><em class="n d">'+(x[4]==null?'—':x[4])+'</em></div>'}).join('');if($('more'))$('more').textContent=all?T('收起','Show fewer'):T('显示全部','Show all')}
if(box){Z.seg($('zs'),function(v){zk=+v;zl()});if($('more'))$('more').onclick=function(){all=!all;zl();if(!all)$('zips').scrollIntoView()}}

/* the picture of the map; the share kit draws neither transforms nor clip paths, so outlines are cut and scaled here */
function cut(p,i,lim,lo){var o=[];p.forEach(function(b,j){var a=p[(j||p.length)-1],A=lo?a[i]>=lim:a[i]<=lim,B=lo?b[i]>=lim:b[i]<=lim;if(A!==B){var t=(lim-a[i])/(b[i]-a[i]);o.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t])}if(B)o.push(b)});return o}
function fit(d,k,x){return d.split('M').slice(1).map(function(r){var n=r.match(/-?\d*\.?\d+/g).map(Number),X=n[0],Y=n[1],p=[[X,Y]];for(var i=2;i+1<n.length;i+=2){X+=n[i];Y+=n[i+1];p.push([X,Y])}
 p=cut(cut(cut(cut(p,0,0,1),0,1000,0),1,0,1),1,1000,0);return p.length<3?'':'M'+p.map(function(q){return (x+q[0]*k).toFixed(1)+' '+(q[1]*k).toFixed(1)}).join('L')+'Z'}).join('')}
if(svg)Z.P.SH.map=function(){if(!G)return {sub:'',plot:function(w){return {h:10,html:''}}};var t=T(['','每个邮编的挂牌中位价','每个邮编的家庭年收入中位数','每个邮编的本科以上学历比例','每个邮编的华人比例'][K],['','Median asking price by ZIP code','Median household income by ZIP code','Adults with a degree, by ZIP code','Share of residents who are Chinese'][K]);
 return {title:D.nm+T('：',': ')+NM[K],sub:t,num:null,plot:function(w,wide){var s=wide?Math.min(w,560):w,k=s/1000,x=(w-s)/2,h=ZShare.rect(x,0,s,s,'#10122a',0);for(var z in G.z)h+='<path d="'+fit(G.z[z][0],k,x)+'" style="fill:'+shade(z)+';stroke:#10122a;stroke-width:.8px"/>';
  LB.slice(0,60).reduce(function(done,c){var fs=wide?13:15,W=c.n.replace(/[^\x00-\xff]/g,'aa').length*fs*.29,X=x+c.x*k,Y=c.y*k;if(done.length>10||X-W<x||X+W>x+s||done.some(function(d){return Math.abs(d[0]-X)<d[2]+W+6&&Math.abs(d[1]-Y)<fs*1.7}))return done;h+=ZShare.text(X,Y+5,c.n,fs,700,'#fff','middle').replace('fill:','paint-order:stroke;stroke:rgba(12,13,32,.8);stroke-width:4px;fill:');done.push([X,Y,W]);return done},[]);
  h+=ZShare.text(x,s+26,F[K](LO[K]),13,500,'#b3b6da')+ZShare.text(x+s,s+26,F[K](HI[K])+T(' 以上',' and up'),13,500,'#b3b6da','end');for(var i=0;i<24;i++)h+=ZShare.rect(x+s*.3+i*s*.4/24,s+16,s*.4/24+.5,10,col(i/23));return {h:s+36,html:h}}}};
Z.P.wire();

/* the bar under the menu */
var js=[].slice.call($('jump').children),cur;function where(){var c=null;js.forEach(function(a){var e=document.querySelector(a.getAttribute('href'));if(e&&e.getBoundingClientRect().top<180)c=a});if(c===cur)return;cur=c;js.forEach(function(a){a.className=a===c?'on':''});if(c)$('jump').scrollLeft=c.offsetLeft-$('jump').clientWidth/2+c.offsetWidth/2}
addEventListener('scroll',where,{passive:true});where()})();
