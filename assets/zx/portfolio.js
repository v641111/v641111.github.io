/* Portfolio backtest. D.r holds monthly returns in % per asset ([first month, [..]]) and US CPI; D.a the assets, D.p the
   common mixes. Money added comes in at the end of each month in the target weights; portfolio_page.run() repeats the core. */
(function(Z){var $=Z.$,T=Z.T,A=D.a,TX='#f0f1ff',MID='#b3b6da',DIM='#8487b3',RULE='#2b2e58',SKY='#7cd6f0',UP=Z.zh?'#ff5f6e':'#2ecf90',DN=Z.zh?'#2ecf90':'#ff5f6e';
var MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],BY={},W={},C=null,want='',last='',kt=0;
A.forEach(function(a){BY[a.k]=a;W[a.k]=a.w});
function idx(s){var p=s.split('-');return +p[0]*12+ +p[1]-1}
function lab(i){return Z.zh?Math.floor(i/12)+' 年 '+(i%12+1)+' 月':MN[i%12]+' '+Math.floor(i/12)}
function ret(k,i){var a=D.r[k],j=i-idx(a[0]);return j>=0&&j<a[1].length?a[1][j]/100:NaN}
function amt(i){return Math.max(0,parseFloat($(i).value.replace(/[^\d.]/g,''))||0)}
function P(v,d,s){var x=(v*100).toFixed(d==null?1:d);if(+x===0)x=(0).toFixed(d==null?1:d);return (v<0&&+x?'−':s&&+x>0?'+':'')+x.replace('-','')+'%'}
function M(v,big){var s=$('cur').value,a=Math.abs(v),t;if(Z.zh)t=a>=1e8?(a/1e8).toFixed(2)+' 亿':a>=1e4?(a/1e4).toFixed(a>=1e6?0:1)+' 万':Z.fmt(a,0);else t=a>=1e9?(a/1e9).toFixed(2)+'B':a>=1e6?(a/1e6).toFixed(2)+'M':a>=1e4?Z.fmt(a/1e3,0)+'K':Z.fmt(a,0);return (v<0?'−':'')+s+t.replace(/(\.\d*?)0+(?=\D*$)/,'$1').replace(/\.(?=\D*$)/,'')}
function names(w){return A.filter(function(a){return w[a.k]>0}).map(function(a){return a.n+' '+Math.round(w[a.k]*1000)/10+'%'}).join(T('，',', '))}
function share(w){var t=0,o={};A.forEach(function(a){t+=W[a.k]});A.forEach(function(a){if(W[a.k]>0)o[a.k]=W[a.k]/t});return o}

/* months for which everything in w has data */
function span(w,real){var lo=-1,hi=1e9,by='';Object.keys(w).forEach(function(k){var a=D.r[k],s=idx(a[0]);if(s>lo){lo=s;by=k}hi=Math.min(hi,s+a[1].length-1)});if(real)hi=Math.min(hi,idx(D.r.cpi[0])+D.r.cpi[1].length-1);return {lo:lo,hi:hi,by:by}}
/* value[t], in[t], held[k][t] at t=0 (the start) to n; idx follows one unit put in at the start */
function run(w,s0,hi,o){var ks=Object.keys(w),n=hi-s0+1,h={},H={},b=o.p,put=o.p,I=1,pk=1,v=[b],inn=[b],ix=[1],dd=[0],mon=[],flow=[-b],s=0;
 /* u is one sum left alone, so the mix's own figures do not depend on when money is added */
 var u={};ks.forEach(function(k){h[k]=o.p*w[k];u[k]=w[k];H[k]=[h[k]]});
 for(var t=0;t<n;t++){var i=s0+t,inf=o.real?ret('cpi',i):0,pu=0,nu=0,hv=0;
  ks.forEach(function(k){var r=(1+ret(k,i))/(1+inf);pu+=u[k];u[k]*=r;nu+=u[k];h[k]*=r;hv+=h[k]});
  var g=nu/pu;I*=g;mon.push(g-1);pk=Math.max(pk,I);ix.push(I);dd.push(I/pk-1);b=hv;
  if(o.m){ks.forEach(function(k){h[k]+=o.m*w[k]});b+=o.m;put+=o.m}flow.push(-o.m);
  if(o.rb==='y'&&i%12===11||o.rb==='q'&&i%3===2)ks.forEach(function(k){h[k]=b*w[k];u[k]=nu*w[k]});
  ks.forEach(function(k){H[k].push(h[k])});v.push(b);inn.push(put)}
 flow[n]+=b;var mu=mon.reduce(function(a,c){return a+c},0)/n;mon.forEach(function(x){s+=(x-mu)*(x-mu)});
 var md=Math.min.apply(0,dd);return {s0:s0,hi:hi,n:n,v:v,put:inn,H:H,ix:ix,dd:dd,mon:mon,flow:flow,cagr:Math.pow(I,12/n)-1,vol:Math.sqrt(s/(n-1)*12),mdd:md,at:dd.indexOf(md),x:I}}
function irr(f){function npv(r){var s=0,d=1;f.forEach(function(x){s+=x/d;d*=1+r});return s}var a=-.99/12,b=1/12;if(!(npv(a)*npv(b)<0))return NaN;for(var q=0;q<80;q++){var c=(a+b)/2;if(npv(a)*npv(c)<=0)b=c;else a=c}return Math.pow(1+(a+b)/2,12)-1}
/* falls from a high until it is passed again; months counted from the high */
function falls(R){var o=[],pk=0,cur=null;R.ix.forEach(function(v,j){if(v>=R.ix[pk]){if(cur){cur.c=j;o.push(cur);cur=null}pk=j}else{if(!cur)cur={a:pk,b:j};if(v<R.ix[cur.b])cur.b=j}});if(cur)o.push(cur);o.forEach(function(e){e.d=R.ix[e.b]/R.ix[e.a]-1});return o.sort(function(x,y){return x.d-y.d})}
var EV=[['1990-08','1990-10','海湾战争','Gulf War'],['1998-07','1998-10','俄罗斯债务危机','Russian default'],['2000-09','2003-03','互联网泡沫破裂','Dot-com bust'],['2008-01','2009-06','金融危机','Financial crisis'],['2011-07','2011-10','欧债危机','Euro debt crisis'],['2015-07','2016-02','A股股灾','China crash','csi hsi'],['2018-10','2018-12','贸易战、加息','Trade war, rate rises'],['2020-02','2020-04','疫情','Covid'],['2022-01','2022-12','大幅加息','Steep rate rises','spx ndx intl hsi csi bond']];
function span2(a,b,c){return T('跌 '+a+' 个月，','Fell '+a+(a>1?' months, ':' month, '))+(c?T('涨回 '+b+' 个月','back up in '+b):b?T('之后 '+b+' 个月还没涨回','not back '+b+' later'):T('还在低点','still at the low'))}
/* an event names a fall only when a fifth of the mix is in the assets it hit (shares, unless listed) */
function why(i){var w=share(),e=EV.filter(function(x){return i>=idx(x[0])&&i<=idx(x[1])&&(x[4]||'spx ndx intl hsi csi').split(' ').reduce(function(a,k){return a+(w[k]||0)},0)>=.2})[0];return e?T(e[2],e[3]):''}

/* ---- drawing: strings of plain shapes, so the shared picture can use the same ones ---- */
function tx(x,y,s,z,b,col,a){return '<text x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'"'+(a?' text-anchor="'+a+'"':'')+' style="font:'+b+' '+z+'px var(--num);fill:'+col+'">'+String(s).replace(/&/g,'&amp;')+'</text>'}
function ln(x,y,X,Y,col,w,d){return '<line x1="'+x.toFixed(1)+'" y1="'+y.toFixed(1)+'" x2="'+X.toFixed(1)+'" y2="'+Y.toFixed(1)+'" style="stroke:'+col+';stroke-width:'+(w||1)+(d?';stroke-dasharray:'+d:'')+'"/>'}
function bx(x,y,w,h,col,r,st){return '<rect x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+Math.max(0,w).toFixed(1)+'" height="'+h.toFixed(1)+'" rx="'+(r||0)+'" style="fill:'+col+(st||'')+'"/>'}
function nice(m,k){var p=Math.pow(10,Math.floor(Math.log(m/k)/Math.LN10)),q=m/k/p;return p*(q>5?10:q>2?5:q>1?2:1)}
/* geometry shared by the drawing and the crosshair: growth on top, distance from the high below, one time axis */
function geo(R,w,h){var L=w<560?44:58,hb=Math.round(h*.24),top=8,H1=h-hb-46;return {L:L,w:w-L-6,top:top,h1:H1-top,y2:H1+20,h2:hb,x:function(t){return L+t/R.n*(w-L-6)}}}
function growth(R,w,h){var g=geo(R,w,h),mx=Math.max.apply(0,R.v)*1.03||1,o='',st=nice(mx,w<560?3:4),ks=A.filter(function(a){return R.H[a.k]}),base=[],z=w<560?10.5:12;
 function y(v){return g.top+g.h1*(1-v/mx)}
 for(var v=0;v<=mx;v+=st)o+=ln(g.L,y(v),g.L+g.w,y(v),RULE)+tx(g.L-8,y(v)+4,M(v),z,500,DIM,'end');
 var sk=Math.max(1,Math.floor(R.n/(w*1.1))),pts=[];for(var t=0;t<=R.n;t+=sk)pts.push(t);if(pts[pts.length-1]!==R.n)pts.push(R.n);
 pts.forEach(function(){base.push(0)});
 ks.forEach(function(a){var up=pts.map(function(t,i){return base[i]+R.H[a.k][t]});o+='<path d="M'+pts.map(function(t,i){return g.x(t).toFixed(1)+' '+y(up[i]).toFixed(1)}).join('L')+'L'+pts.map(function(t,i){return g.x(t).toFixed(1)+' '+y(base[i]).toFixed(1)}).reverse().join('L')+'Z" style="fill:'+a.c+';fill-opacity:.9;stroke:#0c0d20;stroke-width:1"/>';base=up});
 o+='<path d="M'+pts.map(function(t){return g.x(t).toFixed(1)+' '+y(R.v[t]).toFixed(1)}).join('L')+'" style="fill:none;stroke:'+TX+';stroke-width:2;stroke-linejoin:round"/>';
 o+='<path d="M'+pts.map(function(t){return g.x(t).toFixed(1)+' '+y(R.put[t]).toFixed(1)}).join('L')+'" style="fill:none;stroke:'+TX+';stroke-width:1.6;stroke-dasharray:3 4"/>';
 o+=tx(g.L+10,g.top+15,T('资产','Value'),z,700,TX)+tx(g.x(R.n)-6,y(R.put[R.n])-7,T('投入的钱','Money put in'),z,700,TX,'end');
 /* below: how far under the last high */
 var dm=Math.min(-.05,R.mdd*1.08);function q(v){return g.y2+g.h2*v/dm}
 o+=ln(g.L,g.y2,g.L+g.w,g.y2,RULE)+tx(g.L-8,g.y2+4,'0',z,500,DIM,'end')+tx(g.L-8,q(R.mdd)+4,P(R.mdd,0),z,500,DIM,'end')+'<path d="M'+g.x(0).toFixed(1)+' '+g.y2+'L'+R.dd.map(function(v,t){return g.x(t).toFixed(1)+' '+q(v).toFixed(1)}).join('L')+'L'+g.x(R.n).toFixed(1)+' '+g.y2+'Z" style="fill:'+DN+';fill-opacity:.55;stroke:'+DN+';stroke-width:1.2"/>';
 var used=[];falls(R).slice(0,6).forEach(function(e){if(e.d>-.05)return;var s=(why(R.s0+e.b-1)||Math.floor((R.s0+e.b-1)/12))+' '+P(e.d,0),x=g.x(e.b),hw=s.length*(Z.zh?4.6:3.4)+6;x=Math.max(g.L+hw,Math.min(g.L+g.w-hw,x));if(used.some(function(u){return Math.abs(u[0]-x)<u[1]+hw}))return;used.push([x,hw]);o+=tx(x,Math.min(q(e.d)+13,g.y2+g.h2+7),s,w<560?10:11.5,700,TX,'middle')});
 var y0=Math.floor(R.s0/12)+1,y1=Math.floor(R.hi/12),sy=[1,2,5,10].filter(function(s){return (y1-y0)/s<=w/(w<560?62:92)})[0]||10;for(var yy=Math.ceil(y0/sy)*sy;yy<=y1;yy+=sy)o+=tx(g.x(yy*12-R.s0),h-4,yy,z,500,DIM,'middle');
 return o}

/* every full year as a tile, in columns ten points wide */
function years(R){var o={},ks=[];R.mon.forEach(function(r,t){var y=Math.floor((R.s0+t)/12);if(!(y in o)){o[y]={y:y,v:1,m:0};ks.push(y)}o[y].v*=1+r;o[y].m++});return ks.map(function(y){var e=o[y];e.v-=1;e.full=e.m===12;return e})}
function tiles(R,w,lt){var Y=years(R),lo=0,hi=0,col={};Y.forEach(function(e){e.b=Math.floor(e.v*10+1e-9);lo=Math.min(lo,e.b);hi=Math.max(hi,e.b);(col[e.b]=col[e.b]||[]).push(e)});
 var n=hi-lo+1,cw=Math.min(150,w/n),x0=(w-cw*n)/2,mx=Math.max.apply(0,Object.keys(col).map(function(k){return col[k].length})),th=mx>12?22:w<560?24:28,h=mx*(th+3)+30,o='',ink=lt?'#15162f':TX,dim=lt?'#4b4d78':MID,sm=cw<50,all=[];
 for(var b=lo;b<=hi;b++){var x=x0+(b-lo)*cw;(col[b]||[]).forEach(function(e,i){var y=h-30-(i+1)*(th+3),k=Math.min(1,.55+Math.abs(e.v)*1.6),c=e.v>=0===Z.zh?[196,33,58]:[6,122,80],bg=lt?[228,225,246]:[32,35,74],f='rgb('+c.map(function(q,j){return Math.round(bg[j]+(q-bg[j])*k)})+')';
   o+='<g class="tl" data-i="'+all.length+'">'+(e.full?bx(x+1.5,y,cw-3,th,f,4):bx(x+2.5,y+1,cw-5,th-2,'none',4,';stroke:'+f+';stroke-width:1.5'))+tx(x+cw/2,y+th/2+4.5,sm?('0'+e.y%100).slice(-2):e.y,sm?11:13,700,e.full?'#fff':ink,'middle')+'</g>';all.push(e)});
  o+=tx(x,h-9,String(b*10).replace('-','−')+(sm?'':'%'),sm?10.5:12,b?500:800,b?dim:ink,b===lo&&x<8?'start':'middle')}
 o+=tx(Math.min(w,x0+cw*n),h-9,(hi+1)*10+'%',sm?10.5:12,500,dim,x0<14?'end':'middle')+ln(x0,h-25,x0+cw*n,h-25,ink,1)+(lo<0?ln(x0-lo*cw,0,x0-lo*cw,h-22,ink,1,'3 4'):'');
 return {h:h,html:o,all:all}}

/* buy at the end of any month and hold for y years */
function holds(R){return [1,3,5,10,15,20].filter(function(y){return y*12<=R.n-11}).map(function(y){var L=y*12,a=[];for(var s=0;s+L<=R.n;s++)a.push(Math.pow(R.ix[s+L]/R.ix[s],1/y)-1);a.sort(function(p,q){return p-q});return {y:y,n:a.length,lo:a[0],mid:a[Math.floor(a.length/2)],hi:a[a.length-1],win:a.filter(function(v){return v>0}).length/a.length}})}
function range(R,w){var Q=holds(R),sm=w<640,L=sm?0:92,V=sm?0:130,rh=sm?66:56,lo=0,hi=0,o='';Q.forEach(function(q){lo=Math.min(lo,q.lo);hi=Math.max(hi,q.hi)});var pad=sm?54:58,X=function(v){return L+pad+(v-lo)/(hi-lo)*(w-L-V-2*pad)},h=Q.length*rh+24;
 o+=ln(X(0),sm?18:14,X(0),h-22,DIM,1,'3 4')+tx(X(0),h-6,T('不赚不亏','Break even'),11.5,500,DIM,'middle');
 Q.forEach(function(q,i){var y=i*rh+(sm?28:12),a=X(q.lo),b=X(q.hi),z=X(0),win=Math.floor(q.win*100+1e-9),full=q.lo>0;o+=sm?tx(0,y-8,T('拿 '+q.y+' 年','Held '+q.y+(q.y>1?' years':' year')),13.5,700,TX)+tx(w,y-8,T('赚钱的占 ','Made money ')+win+'%',13.5,700,full?SKY:MID,'end'):tx(0,y+17,T('拿 '+q.y+' 年',q.y+(q.y>1?' years':' year')),16,700,TX)+tx(w,y+17,win+'%',22,800,full?SKY:TX,'end')+(i?'':tx(w-62,y+16,T('赚钱的占','Made money'),11.5,500,DIM,'end'));
  if(q.lo<0)o+=bx(a,y,Math.min(b,z)-a,24,DN,4);if(q.hi>0)o+=bx(Math.max(a,z),y,b-Math.max(a,z),24,UP,4);
  o+=bx(X(q.mid)-1.5,y-3,3,30,TX,1.5)+tx(a-7,y+17,P(q.lo,1,1),12.5,700,MID,'end')+tx(b+7,y+17,P(q.hi,1,1),12.5,700,MID);if(b-a>130)o+=tx(X(q.mid)+(b-X(q.mid)>56?8:-8),y+17,P(q.mid,1,1),12.5,800,'#fff',b-X(q.mid)>56?'':'end')});
 return {h:h,html:o,q:Q}}

function arc(cx,cy,r,a,b){function p(t){return (cx+r*Math.sin(t*6.28318531)).toFixed(2)+' '+(cy-r*Math.cos(t*6.28318531)).toFixed(2)}if(b-a>.9999)return 'M'+p(0)+'A'+r+' '+r+' 0 1 1 '+p(.5)+'A'+r+' '+r+' 0 1 1 '+p(1);return 'M'+p(a)+'A'+r+' '+r+' 0 '+(b-a>.5?1:0)+' 1 '+p(b)}
function donut(w,cx,cy,r,t,gap){var s=0,o='',n=Object.keys(w).length;A.forEach(function(a){if(!w[a.k])return;var e=s+w[a.k],d=n>1?gap/r/6.28/2:0;if(e-s>2*d)o+='<path class="sgm" d="'+arc(cx,cy,r,s+d,e-d)+'" style="fill:none;stroke:'+a.c+';stroke-width:'+t+'"/>';s=e});return o}
/* return against volatility over the same months, for each asset, the common mixes and yours */
function peers(R,o){function has(w){return Object.keys(w).every(function(k){var a=D.r[k],s=idx(a[0]);return s<=R.s0&&s+a[1].length-1>=R.hi})}var L=[],miss=[],me=share();
 A.forEach(function(a){var w={};w[a.k]=1;if(has(w)){var r=run(w,R.s0,R.hi,{p:1,m:0,rb:'n',real:o.real});L.push({n:a.n,c:a.c,w:w,r:r,one:a.k})}else miss.push(a)});
 D.p.forEach(function(p){var t=0,w={};for(var k in p.w)t+=p.w[k];for(k in p.w)w[k]=p.w[k]/t;if(Object.keys(w).length<2||!has(w)||names(w)===names(me))return;L.push({n:p.n,w:w,r:run(w,R.s0,R.hi,{p:1,m:0,rb:o.rb,real:o.real})})});
 return {L:L,miss:miss}}
function scat(R,Q,w,h){var P0=[{n:T('你的组合','Your mix'),me:1,r:R}].concat(Q.L.filter(function(q){return q.one}),Q.L.filter(function(q){return !q.one})),mxX=0,mnY=0,mxY=0,o='',L=40,B=40,z=w<560?11:12.5;P0.forEach(function(q){mxX=Math.max(mxX,q.r.vol);mxY=Math.max(mxY,q.r.cagr);mnY=Math.min(mnY,q.r.cagr)});mxX*=1.16;mxY*=1.14;mnY*=1.2;
 function x(v){return L+v/mxX*(w-L-8)}function y(v){return 12+(mxY-v)/(mxY-mnY)*(h-B-12)}
 var sx=nice(mxX*100,w<560?4:6)/100,sy=nice((mxY-mnY)*100,5)/100;for(var v=Math.ceil(mnY/sy)*sy;v<=mxY;v+=sy)o+=ln(L,y(v),w-8,y(v),RULE)+tx(L-8,y(v)+4,P(v,0),z-1,500,DIM,'end');for(v=0;v<=mxX;v+=sx)o+=tx(x(v),h-B+18,P(v,0),z-1,500,DIM,'middle');
 o+=tx(w-8,h-3,T('波动越往右越大','More volatile to the right'),z-.5,500,MID,'end')+tx(L,h-3,T('年化收益越往上越高','Higher return towards the top'),z-.5,500,MID);
 var box=[];function free(b){return b[0]>=L&&b[2]<=w&&b[1]>=0&&!box.some(function(c){return b[0]<c[2]&&b[2]>c[0]&&b[1]<c[3]&&b[3]>c[1]})}
 P0.forEach(function(q){var r=q.me?15:q.one?7:6,X=x(q.r.vol),Y=y(q.r.cagr);box.push([X-r,Y-r,X+r,Y+r])});
 P0.map(function(q,i){var r=q.me?15:q.one?7:6,X=x(q.r.vol),Y=y(q.r.cagr),f=q.me?z+2:z,b=q.n.replace(/[^\x00-\x7f]/g,'aa').length*f*.55,c=[[X+r+5,Y+f*.36,''],[X-r-5,Y+f*.36,'end'],[X,Y-r-6,'middle'],[X,Y+r+f+1,'middle']],s='',k=null;
  c.some(function(p){var a=p[2]==='end'?p[0]-b:p[2]?p[0]-b/2:p[0],e=[a-3,p[1]-f*.85,a+b+4,p[1]+f*.25];if(free(e)){box.push(e);k=p;return true}});
  s+=q.me?'<circle cx="'+X.toFixed(1)+'" cy="'+Y.toFixed(1)+'" r="18" style="fill:#0c0d20"/>'+donut(share(),X,Y,11,9,1.5):'<circle cx="'+X.toFixed(1)+'" cy="'+Y.toFixed(1)+'" r="'+r+'" style="'+(q.one?'fill:'+q.c:'fill:#0c0d20;stroke:'+MID+';stroke-width:2')+'"/>';
  if(k)s+=tx(k[0],k[1],q.n,f,q.me?800:q.one?700:500,q.me?TX:q.one?TX:MID,k[2]);return '<g class="pt" data-i="'+i+'">'+s+'</g>'}).reverse().forEach(function(s){o+=s});
 return {html:o,P:P0}}

/* ---- the controls ---- */
$('sl').innerHTML=A.map(function(a){return '<div id="d_'+a.k+'" style="--c:'+a.c+'"><label for="r_'+a.k+'">'+a.n+'</label><input type="range" id="r_'+a.k+'" min="0" max="100" step="5"><span><input type="text" id="w_'+a.k+'" inputmode="decimal" autocomplete="off" aria-label="'+a.n+T(' 比例',' weight')+'">%</span></div>'}).join('');
$('pre').innerHTML=D.p.map(function(p,i){var t=0,w={};for(var k in p.w)t+=p.w[k];for(k in p.w)w[k]=p.w[k]/t;return '<button type="button" data-i="'+i+'"><svg viewBox="0 0 30 30" aria-hidden="true">'+donut(w,15,15,10,8,1.5)+'</svg>'+p.n+'</button>'}).join('');
function same(p){return A.every(function(a){return (p.w[a.k]||0)===W[a.k]})}
function ring(w,R){var s=0,o=donut(w,150,150,116,46,4),L=A.filter(function(a){return w[a.k]});
 L.forEach(function(a){var m=(s+w[a.k]/2)*6.28318531;if(w[a.k]>=.045)o+=tx(150+116*Math.sin(m),150-116*Math.cos(m)+5,Math.round(w[a.k]*100)+'%',w[a.k]<.08?11.5:14.5,800,'#fff','middle');s+=w[a.k]});
 if(R)o+=tx(150,113,T('组合年化','Return a year'),13,500,MID,'middle')+tx(150,158,P(R.cagr),43,800,TX,'middle')+tx(150,186,T('最深跌 ','Deepest fall ')+P(Math.abs(R.mdd)),13.5,700,DN,'middle');
 s=0;L.slice(0,-1).forEach(function(a,i){s+=w[a.k];var t=s*6.28318531,x=150+116*Math.sin(t),y=150-116*Math.cos(t);o+='<g class="hd" data-i="'+i+'"><circle cx="'+x+'" cy="'+y+'" r="22" style="fill:transparent"/><circle cx="'+x+'" cy="'+y+'" r="8" style="fill:#fff;stroke:#0c0d20;stroke-width:3"/></g>'});
 $('ring').innerHTML=o}
function knobs(w){A.forEach(function(a){var v=w[a.k]||0,r=$('r_'+a.k),t=$('w_'+a.k);r.value=v;r.style.setProperty('--v',Math.min(100,v)+'%');if(document.activeElement!==t)t.value=Math.round(v*10)/10;$('d_'+a.k).classList.toggle('on',v>0)})}
var still=0;
/* the ring turns into the next mix; the charts are drawn once, for where it ends */
function go(to){var from={},t0=performance.now(),me=++still;A.forEach(function(a){from[a.k]=W[a.k];W[a.k]=to[a.k]||0});render(true);if(Z.still||document.hidden)return;
 (function step(){if(me!==still)return;var t=Math.min(1,(performance.now()-t0)/480),e=1-Math.pow(1-t,3),w={},s=0,q={};A.forEach(function(a){w[a.k]=from[a.k]+(W[a.k]-from[a.k])*e;s+=w[a.k]});A.forEach(function(a){if(w[a.k]>.05)q[a.k]=w[a.k]/s});knobs(w);ring(q,C&&C.R);if(t<1)requestAnimationFrame(step);else{knobs(W);ring(share(),C&&C.R)}})()}
$('pre').onclick=function(e){var b=e.target.closest('button');if(!b)return;$('start').value='';go(D.p[+b.dataset.i].w)};
var tick=0;function soon(){still++;if(!tick)tick=requestAnimationFrame(function(){tick=0;render()})}
$('sl').addEventListener('input',function(e){var k=e.target.id.slice(2),v=Math.max(0,Math.min(100,parseFloat(e.target.value)||0));W[k]=v;soon()});
$('sl').addEventListener('focusout',function(){knobs(W)});
$('ws').onclick=function(e){if(e.target.tagName!=='BUTTON')return;var w=share(),t=0,big='',o={};A.forEach(function(a){if(!w[a.k])return;o[a.k]=Math.round(w[a.k]*100);t+=o[a.k];if(!big||o[a.k]>o[big])big=a.k});o[big]+=100-t;go(o)};
/* a handle moves weight between its two neighbours, five points at a time */
$('ring').addEventListener('pointerdown',function(e){var h=e.target.closest('.hd');if(!h)return;e.preventDefault();still++;var i=+h.dataset.i,L=A.filter(function(a){return W[a.k]>0}),tot=0,low=0;L.forEach(function(a,j){tot+=W[a.k];if(j<i)low+=W[a.k]});var a=L[i].k,b=L[i+1].k,sum=W[a]+W[b];
 function mv(q){var r=$('ring').getBoundingClientRect(),t=Math.atan2(q.clientX-r.left-r.width/2,r.top+r.height/2-q.clientY)/6.28318531;if(t<0)t+=1;var mid=(low+sum/2)/tot;if(t-mid>.5)t-=1;else if(mid-t>.5)t+=1;var c=Math.round(t*tot/5)*5-low;c=Math.max(Math.min(5,sum/2),Math.min(sum-Math.min(5,sum/2),c));if(c!==W[a]){W[a]=c;W[b]=sum-c;soon()}}
 function up(){removeEventListener('pointermove',mv);removeEventListener('pointerup',up);removeEventListener('pointercancel',up)}addEventListener('pointermove',mv);addEventListener('pointerup',up);addEventListener('pointercancel',up)});
['p','m'].forEach(function(i){var e=$(i);function fit(){e.style.width=Math.max(3,e.value.length)+.6+'ch'}e.oninput=function(){fit();soon()};e.onblur=function(){e.value=Z.fmt(amt(i),0);fit()};e.fit=fit});
['start','rb','real','cur'].forEach(function(i){$(i).onchange=function(){render(true)}});

/* ---- the address keeps the mix, so a link carries it ---- */
var F=['p','m','start','rb','real','cur'],DEF={p:'100000',m:'1000',start:'',rb:'y',real:'0',cur:$('cur').value};
(function(){var q=new URLSearchParams(location.search);A.forEach(function(a){var v=parseFloat(q.get('w_'+a.k));if(v>=0&&v<=100)W[a.k]=v});['p','m'].forEach(function(i){var v=parseFloat(q.get(i));if(v>=0)$(i).value=Z.fmt(v,0)});['rb','real','cur'].forEach(function(i){var v=q.get(i);if(v&&[].some.call($(i).options,function(o){return o.value===v}))$(i).value=v});want=q.get('start')||''})();
function keep(){var q=new URLSearchParams(location.search);A.forEach(function(a){if(W[a.k]===a.w)q.delete('w_'+a.k);else q.set('w_'+a.k,Math.round(W[a.k]*10)/10)});F.forEach(function(i){var v=i==='p'||i==='m'?String(amt(i)):$(i).value;if(v===DEF[i])q.delete(i);else q.set(i,v)});var s=q.toString();if(s!==last){last=s;history.replaceState(null,'',location.pathname+(s?'?'+s:''))}}

function render(fresh){var w=share(),ks=Object.keys(w),tot=0;A.forEach(function(a){tot+=W[a.k]});knobs(W);[].forEach.call($('pre').children,function(b,i){b.classList.toggle('on',same(D.p[i]))});
 if(!ks.length){$('ring').innerHTML='<circle cx="150" cy="150" r="116" style="fill:none;stroke:#20234a;stroke-width:46"/>';$('ws').innerHTML='<b>'+T('至少给一种资产分配比例','Give at least one asset a weight')+'</b>';C=null;return}
 $('ws').innerHTML=Math.abs(tot-100)>.05?'<b>'+T('加起来是 ','Adds up to ')+Math.round(tot*10)/10+'%</b>'+T('，按比例换算',', scaled to fit')+'<button type="button">'+T('凑成 100%','Make it 100%')+'</button>':ks.length>1?T('拖动圆点，改相邻两种的比例','Drag a dot to shift weight between neighbours'):'';
 var o={p:amt('p'),m:amt('m'),rb:$('rb').value,real:$('real').value==='1'},sp=span(w,o.real),s=$('start'),cur=want||s.value,h='<option value="">'+lab(sp.lo)+'</option>';want='';
 for(var y=Math.floor(sp.lo/12)+1;y<Math.floor(sp.hi/12);y++)h+='<option value="'+y+'">'+y+T(' 年','')+'</option>';s.innerHTML=h;s.value=cur;if(s.selectedIndex<0)s.value='';
 if(!o.p&&!o.m)o.p=1e5;var s0=s.value?Math.max(sp.lo,+s.value*12):sp.lo,R=run(w,s0,sp.hi,o),e=falls(R),Y=years(R).filter(function(q){return q.full}),Q=peers(R,o);C={R:R,o:o,w:w,Q:Q,e:e};
 [].forEach.call(document.querySelectorAll('.mo i'),function(i){i.textContent=$('cur').value});['p','m'].forEach(function(i){$(i).fit()});
 if(!fresh||Z.still||document.hidden)ring(w,R);
 var end=R.v[R.n],inp=R.put[R.n],net=end-inp;$('lb').textContent=T('到 '+lab(R.hi)+(o.real?'，按今天的购买力':''),'By '+lab(R.hi)+(o.real?', in today’s money':''));$('big').textContent=M(end);
 $('gain').innerHTML=T('一共投入 <b>'+M(inp)+'</b><br>'+(net>=0?'赚了 <b>':'亏了 <b>')+M(Math.abs(net))+'</b>，是投入的 <b>'+(end/inp).toFixed(1)+' 倍</b>','Put in <b>'+M(inp)+'</b><br>'+(net>=0?'Gained <b>':'Lost <b>')+M(Math.abs(net))+'</b>, <b>'+(end/inp).toFixed(1)+'×</b> the money');
 $('lim').textContent=s0===sp.lo&&ks.length>1?T('从 '+lab(sp.lo)+' 开始，因为'+BY[sp.by].n+'的数据从那时才有。','Starts in '+lab(sp.lo)+', when the '+BY[sp.by].n+' data begins.'):'';
 var best=Y.length?Y.reduce(function(a,b){return b.v>a.v?b:a}):null,worst=Y.length?Y.reduce(function(a,b){return b.v<a.v?b:a}):null,I=irr(R.flow);
 $('stx').innerHTML=[[T('组合年化','Return a year'),P(R.cagr),T('不管什么时候投钱','whenever money went in')],[T('你的年化','Your return'),isFinite(I)?P(I):'—',T('按你投钱的时间算','on when you paid in')],[T('一年的波动','Volatility'),P(R.vol),T('越小越平稳','lower is steadier')],[T('最好的一年','Best year'),best?P(best.v,1,1):'—',best?best.y+T(' 年',''):'',best?Z.cl(best.v):''],[T('最差的一年','Worst year'),worst?P(worst.v,1,1):'—',worst?worst.y+T(' 年',''):'',worst?Z.cl(worst.v):'']].map(function(a){return '<div><small>'+a[0]+'</small><b class="'+(a[3]||'')+'">'+a[1]+'</b><em>'+a[2]+'</em></div>'}).join('');
 /* falls */
 var d=e[0];$('h_dd').textContent=!d?T('这段时间没有下跌过','It never fell'):d.c?T('最深的一次，'+(d.c-d.a)+' 个\u2060月才回到原来的高点','The deepest fall took '+(d.c-d.a)+' months to win back'):T('最深的一次，到现在还没涨回来','The deepest fall has not been won back yet');
 $('t_dd').textContent=T('跌得最深的五次：先跌了多久，再花多久涨回来。按月底算。','The five deepest: how long it fell, then how long it took to recover. Month-end figures.');
 var E=e.slice(0,5),mm=Math.max.apply(0,E.map(function(q){return (q.c||R.n)-q.a}));
 $('ep').innerHTML=E.map(function(q){var a=q.b-q.a,b=(q.c||R.n)-q.b,c=why(R.s0+q.b-1),f=function(t){var i=R.s0+t-1;return Math.floor(i/12)+'.'+(i%12+1)};return '<div><b class="dn">'+P(q.d)+'</b><div><h3>'+(c||T(Math.floor((R.s0+q.b-1)/12)+' 年的下跌','Fall of '+Math.floor((R.s0+q.b-1)/12)))+'</h3><small class="n">'+f(q.a)+' – '+(q.c?f(q.c):T('现在','now'))+'</small></div><div class="br"><i style="width:'+(a/mm*66).toFixed(1)+'%"></i>'+(b?'<i class="'+(q.c?'':'no')+'" style="width:'+(b/mm*66).toFixed(1)+'%"></i>':'')+'<span>'+span2(a,b,q.c)+'</span></div></div>'}).join('');
 /* years, holding periods, comparison: titles; the drawings follow the width */
 var win=Y.filter(function(q){return q.v>0}).length;$('h_yr').textContent=T(Y.length+' 个完整年份，'+win+' 年赚钱',win+' of '+Y.length+' full years made money');$('t_yr').textContent=T('每块是一年，放在当年收益所在的那一格。空心的是不满一年。','Each tile is a year, placed by what it returned. Outlined ones are part years.');
 var H=holds(R),sure=H.filter(function(q){return q.lo>0})[0],top=H[H.length-1];$('s_hold').hidden=!H.length;
 if(H.length){$('h_hold').textContent=sure?T('不管哪个月买入，拿满 '+sure.y+' 年都没亏过','Held '+sure.y+(sure.y>1?' years':' year')+', it never lost, whichever month you bought'):T('拿满 '+top.y+' 年，也有 '+Math.max(1,Math.round((1-top.win)*100))+'% 的时候在亏钱','Even held '+top.y+' years, it lost money '+Math.max(1,Math.round((1-top.win)*100))+'% of the time');$('t_hold').textContent=T('把每个月都当成一次买入，算拿满几年后的年化收益：最差、中间、最好。','Every month taken as a buy: the annual return after holding on, from worst to middle to best.')+(o.real?T('已扣通胀。',' After inflation.'):'')}
 $('h_vs').textContent=T('多赚一点，要多晃多少','What the extra return costs in swings');$('t_vs').textContent=T('都从 '+lab(s0)+' 算起，一次投入。点图上任意一个，换成它。','All from '+lab(s0)+', one sum put in. Click any point to switch to it.');
 var one=Q.L.filter(function(q){return q.one});one.push({n:T('你的组合','Your mix'),me:1,r:R});one.sort(function(a,b){return b.r.cagr-a.r.cagr});
 $('tb').innerHTML='<tr><th></th><th>'+T('年化','A year')+'</th><th>'+T('波动','Volatility')+'</th><th>'+T('最深跌','Deepest fall')+'</th><th>'+T('1 元变成','1 became')+'</th></tr>'+one.map(function(q){return '<tr class="'+(q.me?'me':'')+'"><td><i style="background:'+(q.me?TX:q.c)+'"></i>'+q.n+'</td><td>'+P(q.r.cagr)+'</td><td>'+P(q.r.vol)+'</td><td>'+P(q.r.mdd)+'</td><td>'+q.r.x.toFixed(2)+'</td></tr>'}).join('');
 var ly=Math.ceil(Math.max.apply(0,A.map(function(a){return idx(D.r[a.k][0])}))/12);$('miss').innerHTML=Q.miss.length?T('没有列出：','Not shown: ')+Q.miss.map(function(a){return a.n}).join(T('、',', '))+T('，数据从更晚才有。',', whose data starts later. ')+(ly*12<sp.hi-24?'<button type="button" data-y="'+ly+'">'+T('改成从 '+ly+' 年算起，全部一起比','Start from '+ly+' to compare them all')+'</button>':''):'';
 size(fresh);clearTimeout(kt);kt=setTimeout(keep,350)}
$('miss').onclick=function(e){if(e.target.dataset.y){want=e.target.dataset.y;render(true)}};
var TL=[],PT=[];
function size(fresh){if(!C)return;var R=C.R,e=$('ch'),w=e.clientWidth,h=e.clientHeight;e.setAttribute('viewBox','0 0 '+w+' '+h);e.innerHTML='<g class="rv">'+growth(R,w,h)+'</g><g id="xh"></g>';if(fresh){e.classList.remove('go2');void e.getBoundingClientRect();e.classList.add('go2')}
 function put(i,q,w){var s=$(i);s.setAttribute('viewBox','0 0 '+w+' '+q.h);s.style.height=q.h+'px';s.innerHTML=q.html}
 w=$('yr').parentNode.clientWidth;var q=tiles(R,w,true);TL=q.all;put('yr',q,w);if(!$('s_hold').hidden){w=$('hold').parentNode.clientWidth;put('hold',range(R,w),w)}
 w=$('vs').parentNode.clientWidth;var sh=w<560?340:430;q=scat(R,C.Q,w,sh);PT=q.P;q.h=sh;put('vs',q,w)}
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;size()}});

/* ---- pointing at things ---- */
$('ch').addEventListener('pointermove',function(e){if(!C)return;var R=C.R,b=this.getBoundingClientRect(),g=geo(R,b.width,b.height),t=Math.round((e.clientX-b.left-g.L)/g.w*R.n);if(t<0||t>R.n)return out();var x=g.x(t),mx=Math.max.apply(0,R.v)*1.03||1,y=g.top+g.h1*(1-R.v[t]/mx);
 $('xh').innerHTML=ln(x,g.top,x,g.y2+g.h2,TX,1)+'<circle cx="'+x+'" cy="'+y+'" r="5" style="fill:#fff;stroke:#0c0d20;stroke-width:2"/>';
 Z.tip(e,'<b>'+lab(R.s0+t-1)+'　'+M(R.v[t])+'</b>'+A.filter(function(a){return R.H[a.k]}).map(function(a){return '<br><span style="color:'+a.c+'">●</span> '+a.n+' '+M(R.H[a.k][t])}).join('')+'<br>'+T('投入 ','Put in ')+M(R.put[t])+(R.dd[t]<-.0005?'<br>'+T('比高点低 ','Below the high ')+P(Math.abs(R.dd[t])):''))});
function out(){var x=$('xh');if(x)x.innerHTML='';Z.tip(null)}
$('ch').addEventListener('pointerleave',out);
$('yr').addEventListener('pointermove',function(e){var g=e.target.closest('.tl');if(!g)return Z.tip(null);var q=TL[+g.dataset.i];Z.tip(e,'<b>'+q.y+'　'+P(q.v,1,1)+'</b>'+(q.full?'':T('<br>只有 '+q.m+' 个月','<br>'+q.m+' months only')))});
$('vs').addEventListener('pointermove',function(e){var g=e.target.closest('.pt');if(!g)return Z.tip(null);var q=PT[+g.dataset.i];Z.tip(e,'<b>'+q.n+'</b><br>'+T('年化 ','A year ')+P(q.r.cagr)+'<br>'+T('波动 ','Volatility ')+P(q.r.vol)+'<br>'+T('最深跌 ','Deepest fall ')+P(Math.abs(q.r.mdd)))});
['yr','vs'].forEach(function(i){$(i).addEventListener('pointerleave',function(){Z.tip(null)})});
$('vs').addEventListener('click',function(e){var g=e.target.closest('.pt');if(!g||!+g.dataset.i)return;var w={},q=PT[+g.dataset.i].w;for(var k in q)w[k]=Math.round(q[k]*100);want=$('start').value||'';Z.tip(null);go(w)});

/* ---- pictures to share ---- */
function me(){var p=D.p.filter(same)[0];return p?p.n:T('我的组合','My mix')}
function since(){return T(lab(C.R.s0)+'到 '+lab(C.R.hi),lab(C.R.s0)+' to '+lab(C.R.hi))+(C.o.real?T('，扣掉通胀',', after inflation'):'')}
function pic(k,label,spec){$('b_'+k).appendChild(Z.share(label,function(){if(!C)return T('先给资产分配比例。','Give the assets weights first.');var s=spec(C.R);s.file='zx-portfolio-'+k;return s}))}
pic('main',T('组合增长','growth of the mix'),function(R){return {title:me()+T('，每年赚 ',', ')+P(R.cagr)+T('',' a year'),num:[M(R.v[R.n]),T('最深跌 ','deepest fall ')+P(Math.abs(R.mdd)),DN,T('先投 ','')+M(C.o.p)+T('',' to start')+(C.o.m?T('，每月再投 ',', then ')+M(C.o.m)+T('',' a month'):'')],sub:since(),legend:A.filter(function(a){return C.w[a.k]}).map(function(a){return [a.n+' '+Math.round(C.w[a.k]*100)+'%',a.c]}),plot:function(w,wide){var h=wide?400:360;return {h:h,html:growth(R,w,h),cls:'pc'}}}});
pic('dd',T('最深的几次下跌','deepest falls'),function(R){var E=C.e.slice(0,5),mm=E.length?-E[0].d:1;return {title:$('h_dd').textContent,sub:names(C.w)+T('。','. ')+since(),plot:function(w,wide){return ZShare.rows(w,E.map(function(q){var a=q.b-q.a,b=(q.c||R.n)-q.b,y=Math.floor((R.s0+q.b-1)/12);return {n:why(R.s0+q.b-1)||T(y+' 年','Fall of '+y),s:wide?span2(a,b,q.c):'',v:-q.d/mm,t:P(q.d),c:DN}}),wide,{val:80,lab:260})}}});
pic('yr',T('每一年的收益','every year'),function(R){return {title:$('h_yr').textContent,sub:names(C.w)+T('。','. ')+since(),plot:function(w){var q=tiles(R,w);return {h:q.h,html:q.html,cls:'pc'}}}});
pic('hold',T('拿多久不亏','holding periods'),function(R){return {title:$('h_hold').textContent,sub:names(C.w)+T('。','. ')+since(),plot:function(w){var q=range(R,w);return {h:q.h,html:q.html,cls:'pc'}}}});
pic('vs',T('收益和波动','return and volatility'),function(R){return {title:T('收益和波动，谁更划算','Return against volatility'),sub:T('你的组合：','Your mix: ')+names(C.w)+T('。','. ')+since(),plot:function(w,wide){var h=wide?430:380;return {h:h,html:scat(R,C.Q,w,h).html,cls:'pc'}}}});
render(true);ring(share(),C&&C.R);
})(Z);
