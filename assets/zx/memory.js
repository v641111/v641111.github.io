/* The memory section (scripts/memory_deep.py): each block below runs where its chart is on the page; the plain charts are drawn by plot.js. D.months; D.ix: index series {all,dram,nand} with *_now and now_date; D.ev: [month, label];
   D.rg: [name, % of own high by month and now, index of the high, % below it, still at the high, key]; D.vs: contract and spot of one part. */
(function(){
var $=Z.$,T=Z.T,M=D.months,N=M.length;
/* y: 1 with the year, 2 with a short one where room is tight */
function mo(m,y){var a=m.split('-');if(y===2)a[0]=(Z.zh?'':'’')+a[0].slice(2);return Z.zh?(y?a[0]+'年':'')+(+a[1])+'月':['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][a[1]-1]+(y?' '+a[0]:'')}
function dy(d){var a=d.split('-');return Z.zh?(+a[1])+'月'+(+a[2])+'日':mo(d)+' '+(+a[2])}
function tx(x,y,s,c,a){return '<text x="'+x+'" y="'+y+'"'+(c?' class="'+c+'"':'')+(a?' text-anchor="'+a+'"':'')+'>'+s+'</text>'}
function usd(v){return '$'+Z.fmt(v,v>=100?0:2)}
function box(e){var W=e.clientWidth,H=e.clientHeight;e.setAttribute('viewBox','0 0 '+W+' '+H);return [W,H,W<700]}
/* line that skips missing points */
function path(a,X,Y){var s='',on=0;a.forEach(function(v,i){if(v==null){on=0;return}s+=(on?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1);on=1});return s}

/* ---- the index */
var ix=$('ix'),from=0,log=true,HX;
function heroS(W,H,ph,pad,R){
 var X0=D.ix,L=M.slice(from),S=['all','dram','nand'].map(function(k){var a=X0[k].slice(from);if(X0[k+'_now'])a=a.concat(X0[k+'_now']);return a});
 var n=S[0].length-1,top=ph?26:34,B=H-30;
 var all=[].concat.apply([],S),lo=Math.min.apply(null,all),hi=Math.max.apply(null,all),f=log?Math.log:function(v){return v};if(!log)lo=0;
 var a=f(lo),z=f(hi),Y=function(v){return B-6-(f(v)-a)/(z-a)*(B-top-6)},X=function(i){return pad+i/n*(W-pad-R)},h='';
 h+='<defs><linearGradient id="mg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a684e6" stop-opacity=".42"/><stop offset="1" stop-color="#a684e6" stop-opacity="0"/></linearGradient></defs>';
 (log?[100,200,500,1000,2000,5000]:[500,1000,1500,2000,3000,4000]).forEach(function(v){if(v<lo*.99||v>hi*1.02)return;var y=Y(v);h+='<path class="gd" d="M'+pad+' '+y+'H'+(W-R)+'"/>'+tx(pad,y-6,Z.fmt(v,0))});
 h+='<path d="'+path(S[0],X,Y)+'L'+X(n)+' '+B+'L'+X(0)+' '+B+'Z" fill="url(#mg)"/>';
 h+='<path class="ln" stroke="#f2b56b" d="'+path(S[2],X,Y)+'"/><path class="ln" stroke="#7cd6f0" d="'+path(S[1],X,Y)+'"/><path class="ln k" stroke="#c9b2f5" d="'+path(S[0],X,Y)+'"/>';
 D.ev.forEach(function(e,j){var i=L.indexOf(e[0]);if(i<1)return;var y=Y(Math.max(S[0][i],S[1][i],S[2][i])),u=ph?(i<n/2?60:34):52;h+='<path class="ev" d="M'+X(i)+' '+(y-8)+'V'+(y-u)+'"/><circle cx="'+X(i)+'" cy="'+Y(S[0][i])+'" r="4.5" fill="#f0f1ff"/>'+tx(X(i)+(i>n*.75&&ph?6:0),y-u-7,mo(e[0])+T('，',': ')+(ph&&e[2]||e[1]),'et',i>n*.7&&ph?'end':'middle')});
 var E=[['#c9b2f5',T('总指数','Index'),0],['#7cd6f0','DRAM',1],['#f2b56b','NAND',2]].map(function(q){return {c:q[0],t:q[1],v:S[q[2]][n],y:Y(S[q[2]][n])}}).sort(function(p,q){return p.y-q.y});
 for(var j=1;j<3;j++)if(E[j].y-E[j-1].y<19)E[j].y=E[j-1].y+19;
 E.forEach(function(q){h+='<text class="en" x="'+(X(n)+10)+'" y="'+(q.y+4)+'" style="fill:'+q.c+'">'+q.t+(ph?'':' '+Z.fmt(q.v,0))+'</text>'});
 var st=ph?6:n>14?3:2;L.forEach(function(m,i){if(i%st===0&&X(i)<X(n)-34)h+=tx(X(i),H-8,mo(m,ph?2:i===0||m.slice(5)==='01'),'',i?'middle':'')});
 if(X0.now_date)h+=tx(X(n),H-8,dy(X0.now_date),'','middle');
 return {h:H,html:h,at:{X:X,n:n,S:S,L:L,B:B,top:top,pad:pad,R:R,W:W}}}
function hero(){var b=box(ix),pad=b[2]?18:Math.min(72,Math.max(18,b[0]*.044)),g=heroS(b[0],b[1],b[2],pad,b[2]?74:pad+92);ix.innerHTML=g.html+'<path id="hl" class="hl" d=""/>';HX=g.at}
function hov(ev){var r=ix.getBoundingClientRect(),q=HX,i=Math.round((ev.clientX-r.left-q.pad)/(q.W-q.pad-q.R)*q.n);if(i<0||i>q.n){Z.tip();$('hl').setAttribute('d','');return}
 $('hl').setAttribute('d','M'+q.X(i)+' '+q.top+'V'+q.B);
 Z.tip(ev,'<b>'+(q.L[i]?mo(q.L[i],1):dy(D.ix.now_date))+'</b><br>'+T('总指数 ','Index ')+Z.fmt(q.S[0][i],0)+(i?' ('+Z.pc((q.S[0][i]/q.S[0][i-1]-1)*100,1)+')':'')+'<br>DRAM '+Z.fmt(q.S[1][i],0)+'<br>NAND '+Z.fmt(q.S[2][i],0))}
if(ix){ix.onpointermove=hov;ix.onpointerleave=function(){Z.tip(0,'');$('hl').setAttribute('d','')};
Z.seg($('ixr'),function(v){from=v==='0'?0:Math.max(0,N-(+v));hero()});Z.seg($('ixs'),function(v){log=v==='log';hero()})}

/* ---- who peaked first: each row is a price as a share of its own high */
var rg=$('rg'),RX;
function ridgeS(W,ph,st,amp){
 var R=D.rg,l=ph?0:232,r=ph?64:96,top=ph?amp+12:amp+4,H=top+st*R.length+22;
 var X=function(i){return l+i/N*(W-l-r)},h='';
 for(var i=0;i<N;i+=ph?6:3)h+='<path class="gd" d="M'+X(i)+' '+(top-20)+'V'+(H-22)+'"/>'+tx(X(i),H-4,mo(M[i],ph?2:!i&&W<1000?2:!i||M[i].slice(5)==='01'),'',i?'middle':'');
 R.forEach(function(q,k){var y0=top+st*(k+1)-14,v=q[1],Y=function(x){return y0-x/100*amp},last=v.length-1;while(last&&v[last]==null)last--;var f=0;while(v[f]==null)f++;
  var pk=Math.min(q[2],last),A=v.map(function(x,i){return i<=pk?x:null}),B=v.map(function(x,i){return i>=pk?x:null}),s=q[5]==='stocks';
  h+='<g class="rw'+(s?' sk':'')+'" data-k="'+k+'"><rect x="0" y="'+(y0-st+8)+'" width="'+W+'" height="'+st+'" fill="transparent"/>';
  h+='<path class="a" d="'+path(A,X,Y)+'L'+X(pk)+' '+y0+'L'+X(f)+' '+y0+'Z"/>';
  if(last>pk)h+='<path class="b" d="'+path(B,X,Y)+'L'+X(last)+' '+y0+'L'+X(pk)+' '+y0+'Z"/>';
  h+='<path class="al" d="'+path(A,X,Y)+'"/>'+(last>pk?'<path class="bl" d="'+path(B,X,Y)+'"/>':'');
  h+='<circle cx="'+X(pk)+'" cy="'+Y(v[pk])+'" r="4.5"/>';
  if(!q[4])h+=tx(X(pk)-9,Y(v[pk])+1,mo(M[q[2]]),'pm','end');
  h+=ph?tx(0,y0-amp-6,q[0],'nm'):tx(0,y0-8,q[0],'nm');
  h+=tx(W,y0-(ph?8:8),q[4]?T('高点','High'):Z.pc(q[3],0),q[4]?'hi':'dd','end')+'</g>'});
 return {h:H,html:h,at:{X:X,l:l,w:W-l-r}}}
function ridge(){var W=rg.clientWidth,ph=W<700,g=ridgeS(W,ph,ph?58:50,ph?32:54);rg.style.height=g.h+'px';rg.setAttribute('viewBox','0 0 '+W+' '+g.h);rg.innerHTML=g.html;RX=g.at}
if(rg){rg.onpointermove=function(ev){var g=ev.target.closest&&ev.target.closest('g');if(!g){Z.tip();return}var q=D.rg[g.dataset.k],b=rg.getBoundingClientRect(),i=Math.max(0,Math.min(N,Math.round((ev.clientX-b.left-RX.l)/RX.w*N)));
 if(q[1][i]==null){Z.tip(0,'');return}Z.tip(ev,'<b>'+q[0]+'</b><br>'+(i<N?mo(M[i],1):T('最新','Latest'))+T('，是最高价的 ',': ')+q[1][i].toFixed(0)+'%'+T('',' of its high'))};
rg.onpointerleave=function(){Z.tip(0,'')}}

/* ---- contract and spot of the same part, with the premium underneath */
var vs=$('vs'),cur=0,VX;
function prem(q,i){var c=i<N?q.c[i]:q.cl[1],s=i<N?q.s[i]:q.now&&q.now[1];return c&&s?(s/c-1)*100:null}
function verS(W,H,ph){
 var q=D.vs[cur],f=0;while(q.c[f]==null&&q.s[f]==null)f++;
 var e=q.now?N:N-1,C=q.c.concat([null]),S=q.s.concat([q.now?q.now[1]:null]);
 var R=ph?58:110,B=H-(ph?118:140),pb=H-28,ph0=B+(ph?34:40),X=function(i){return (i-f+.5)/(e-f+1)*(W-R)},hi=Math.max.apply(null,C.concat(S)),Y=function(v){return B-v/hi*(B-14)},h='';
 var sp=[1,2,5,10,20,25,50].filter(function(x){return hi/x<=5})[0]||50;for(var g=0;g<=hi;g+=sp)h+='<path class="gd" d="M0 '+Y(g)+'H'+(W-R)+'"/>'+(g?tx(0,Y(g)-6,'$'+g):'');
 var lc=N-1;while(C[lc]==null)lc--;var CC=C.slice();for(var i=lc+1;i<=e;i++)CC[i]=C[lc];
 for(i=f;i<e;i++){if(CC[i]==null||CC[i+1]==null||S[i]==null||S[i+1]==null)continue;h+='<path d="M'+X(i)+' '+Y(S[i])+'L'+X(i+1)+' '+Y(S[i+1])+'L'+X(i+1)+' '+Y(CC[i+1])+'L'+X(i)+' '+Y(CC[i])+'Z" fill="#7cd6f0" opacity=".13"/>'}
 h+='<path class="ln k" stroke="#a684e6" d="'+path(C,X,Y)+'"/>'+(e>lc?'<path class="ln" stroke="#a684e6" stroke-dasharray="3 4" d="M'+X(lc)+' '+Y(C[lc])+'H'+X(e)+'"/>':'')+'<path class="ln k" stroke="#7cd6f0" d="'+path(S,X,Y)+'"/>';
 var ls=e;while(S[ls]==null)ls--;var ys=Y(S[ls]),yc=Y(C[lc]);if(Math.abs(ys-yc)<20){var m=(ys+yc)/2,up=S[ls]>=C[lc];ys=m+(up?-10:10);yc=m+(up?10:-10)}
 h+='<circle cx="'+X(ls)+'" cy="'+Y(S[ls])+'" r="4" fill="#7cd6f0"/><text class="en" x="'+(X(e)+12)+'" y="'+(ys+4)+'" style="fill:#7cd6f0">'+T('现货','Spot')+(ph?'':' '+usd(S[ls]))+'</text><text class="en" x="'+(X(e)+12)+'" y="'+(yc+4)+'" style="fill:#bda4f0">'+T('合约','Contract')+(ph?'':' '+usd(C[lc]))+'</text>';
 var P=[],mx=0,mn=0;for(i=f;i<=e;i++){P[i]=prem(q,i);if(P[i]!=null){mx=Math.max(mx,P[i]);mn=Math.min(mn,P[i])}}
 var k=(pb-ph0)/Math.max(mx-mn,20),z=ph0+mx*k,bw=Math.max(4,(W-R)/(e-f+1)*.62);
 h+=tx(0,B+(ph?22:24),T('现货比合约贵多少','Spot premium over contract'),'cap')+'<path class="gd z" d="M0 '+z+'H'+(W-R)+'"/>';
 for(i=f;i<=e;i++){if(P[i]==null)continue;var hh=Math.max(2,Math.abs(P[i])*k);h+='<rect x="'+(X(i)-bw/2)+'" y="'+(P[i]>=0?z-hh:z)+'" width="'+bw+'" height="'+hh+'" fill="'+(P[i]>=0?'#7cd6f0':'#f2b56b')+'" opacity="'+(i===e?1:.62)+'"/>'}
 h+='<text class="en" x="'+(X(e)+bw/2+7)+'" y="'+(z+4)+'" style="fill:'+(P[e]>=0?'#7cd6f0':'#f2b56b')+'">'+(P[e]==null?'':Z.pc(P[e],1))+'</text>';
 var stp=ph?6:3;for(i=f;i<N;i++)if((i-f)%stp===0&&(i<e-1||e===N-1))h+=tx(X(i),H-6,mo(M[i],ph?2:i===f||M[i].slice(5)==='01'),'',i===f?'':'middle');
 if(q.now&&!ph)h+=tx(X(N),H-6,dy(q.now[0]),'','middle');
 return {h:H,html:h,at:{X:X,f:f,e:e,w:(W-R)/(e-f+1),B:pb}}}
function ver(){var b=box(vs),g=verS(b[0],b[1],b[2]);vs.innerHTML=g.html+'<path id="vl" class="hl" d=""/>';VX=g.at;read(VX.e)}
function read(i){var q=D.vs[cur],p=prem(q,i),c=i<N?q.c[i]:q.cl[1],s=i<N?q.s[i]:q.now&&q.now[1];
 $('vr').innerHTML='<span>'+(i<N?mo(M[i],1):dy(q.now[0]))+'</span><span><i style="background:#7cd6f0"></i>'+T('现货 ','Spot ')+'<b>'+(s?'$'+Z.fmt(s,2):'—')+'</b></span><span><i style="background:#a684e6"></i>'+(i<N?T('合约 ','Contract '):T(mo(q.cl[0])+'合约 ',mo(q.cl[0])+' contract '))+'<b>'+(c?'$'+Z.fmt(c,2):'—')+(i<N&&c&&!q.raw[i]?'*':'')+'</b></span><span>'+T(p<0?'现货便宜 ':'现货贵 ',p<0?'Spot cheaper by ':'Spot dearer by ')+'<b>'+(p==null?'—':Math.abs(p).toFixed(1)+'%')+'</b></span>'+(i<N&&c&&!q.raw[i]?'<span>'+T('* 当月无报价，按前后月推算','* no print that month, interpolated')+'</span>':'')}
if(vs){vs.onpointermove=function(ev){var b=vs.getBoundingClientRect(),i=Math.floor((ev.clientX-b.left)/VX.w)+VX.f;if(i>VX.e||i<VX.f){i=VX.e}$('vl').setAttribute('d','M'+VX.X(i)+' 10V'+VX.B);read(i)};
vs.onpointerleave=function(){$('vl').setAttribute('d','');read(VX.e)};
Z.seg($('vt'),function(v){cur=+v;ver()})}

/* ---- change or price in the monthly grid */
var q=[].slice.call(document.querySelectorAll('#hm .q'));q.forEach(function(c){c.dataset.c=c.textContent});
if($('hm')){Z.seg($('hs'),function(v){q.forEach(function(c){c.textContent=c.dataset[v]});$('hm').classList.toggle('pr',v==='p')});
var tw=$('hm').parentNode;tw.scrollLeft=tw.scrollWidth}

/* ---- every chart as a picture (share.js); the tables and bars are redrawn from what the page shows */
function Q(s,e){return [].slice.call((e||document).querySelectorAll(s))}
function one(s){var e=document.querySelector(s);return e?e.textContent.trim():''}
function E(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;')}
function tt(x,y,s,z,c,a,f){return '<text x="'+x+'" y="'+y+'" class="'+(c||'t')+'" style="font-size:'+z+'px'+(f?';'+f:'')+'"'+(a?' text-anchor="'+a+'"':'')+'>'+E(s)+'</text>'}
function rc(x,y,w,h,f,r,o){return '<rect x="'+x+'" y="'+y+'" width="'+Math.max(0,w)+'" height="'+h+'" rx="'+(r||0)+'" style="fill:'+f+(o?';'+o:'')+'"/>'}
function hue(e){return 'font-weight:700;fill:'+(e.classList.contains('up')?'var(--up)':e.classList.contains('dn')?'var(--dn)':'var(--tx)')}
function own(e){return e.firstChild?e.firstChild.textContent.trim():''}
function low(s){return s.charAt(0).toLowerCase()+s.slice(1)}
function rule(y,W){return '<path class="gd" d="M0 '+y+'H'+W+'"/>'}
function heatS(W,wide){var price=$('hm').classList.contains('pr'),R=Q('#hm tbody tr'),all=Q('.q,.e',R[1]).length,n=wide?all:price?9:12,nw=wide?186:Z.zh?134:147,lw=wide?74:52,yw=wide?60:0,cw=(W-nw-lw-yw)/n,rh=wide?30:27,y=30,h='';
 for(var i=all-n,j=0;i<all;i++,j++){var m=M[i+1],x=nw+(j+.5)*cw;h+=tt(x,20,m?(+m.slice(5))+(Z.zh&&wide?'月':''):T('本月','Now'),wide?11:10,m?'m':'t','middle');if(m&&(!j||m.slice(5)==='01'))h+=tt(x,7,m.slice(0,4),10,'t','middle')}
 h+=tt(W-yw,20,T('最新价','Latest'),wide?11:10,'m','end')+(wide?tt(W,20,T('近 1 年','1 year'),11,'m','end'):'');
 R.forEach(function(r){if(r.className==='g'){y+=8;h+=tt(0,y+11,one('#hm .g th')&&r.textContent.trim(),11,'m');y+=18;return}
  h+=tt(0,y+rh/2+3,own(r.cells[0]),wide?13:10.5);
  Q('.q,.e',r).slice(-n).forEach(function(c,j){var x=nw+j*cw;h+=rc(x+1,y+1,cw-2,rh-2,c.style.background||'#15172f',2);if(c.textContent)h+=tt(x+cw/2,y+rh/2+(wide?4:3.5),c.textContent,wide?11:price?9:9.5,'t','middle','fill:#fff'+(c.classList.contains('x')?';fill-opacity:.62':''))});
  h+=tt(W-yw,y+rh/2+4,own(r.querySelector('.v')),wide?13:11,'t','end','font-weight:700');if(wide){var l=r.cells[r.cells.length-1];h+=tt(W,y+rh/2+4,l.textContent,12.5,'t','end',hue(l))}
  y+=rh});return {h:y+4,html:h}}
function gbS(W,wide){var y=4,h='',nw=wide?210:0,bw=wide?W-nw-84:W;
 Q('.gb>div').forEach(function(d){var c=d.className,hb=c==='hbm',col=hb?'#7cd6f0':c==='nand'?'#5d62a6':'#8f7bd6',u=d.querySelector('u'),by=wide?y+9:y+23,H=wide?16:11,p=function(k,e){return parseFloat((e||d.querySelector('i')).style[k])/100*bw};
  h+=rule(y,W)+tt(0,wide?y+22:y+16,own(d.querySelector('span')),wide?14:12.5,'t','',hb?'font-weight:700':'font-weight:500')+tt(W,wide?y+23:y+16,d.querySelector('b').textContent,wide?16:14,'t','end','font-weight:700')+rc(nw,by,Math.max(2,p('width')),H,col,3);
  if(u)h+=rc(nw+p('left',u)+.75,by+.75,p('width',u)-1.5,H-1.5,col,3,'fill-opacity:.2;stroke:'+col+';stroke-width:1.5;stroke-dasharray:4 3')+tt(nw+p('left',u),by+H+15,d.querySelector('small').textContent,11,'m');
  y+=(wide?34:42)+(u?18:0)});return {h:y,html:h}}
function shS(W,wide){var y=0,h='',l=wide?104:0,bh=wide?82:66;
 Q('.shs .sh').forEach(function(s){var t=s.querySelector('h3'),x=l;if(wide)h+=tt(0,y+38,own(t),19,'t','','font-weight:700')+tt(0,y+57,t.querySelector('small').textContent,11.5,'m');else{h+=tt(0,y+14,own(t),15,'t','','font-weight:700')+tt(52,y+14,t.querySelector('small').textContent,11,'m');y+=23}
  var C=Q(':scope>div>div',s),sum=C.reduce(function(a,d){return a+parseFloat(d.style.flexGrow)},0);
  C.forEach(function(d){var w=parseFloat(d.style.flexGrow)/sum*(W-l),b=d.querySelector('b'),pd=wide?10:5;h+=rc(x,y,w-2,bh,getComputedStyle(d).backgroundColor,3);
   if(b)h+=tt(x+pd,y+(wide?21:17),b.textContent,wide?13:w<50?9.5:10.5,'ik')+tt(x+pd,y+(wide?48:38),d.querySelector('span').textContent,wide?24:w<50?14:17,'ik','','font-weight:800')+tt(x+pd,y+(wide?67:54),d.querySelector('small').textContent,wide?12:10.5,'ik');x+=w});
  y+=bh+(wide?12:18)});return {h:y-10,html:h}}
function coS(W,wide){var C=wide?{r:300,y:370,g:400,gw:130,p:[[640,3],[704,5],[768,6],[832,7],[W,9]]}:{r:222,y:0,g:240,gw:80,p:[[W,7]]},rh=wide?46:54,y=wide?24:22,h='',th=Q('.co thead th').map(function(e){return e.textContent}),z=wide?11:10;
 h+=tt(0,12,th[0],z,'m')+tt(C.r,12,th[1],z,'m','end')+(wide?tt(C.y,12,th[2],z,'m','end'):'')+tt(C.g,12,wide?th[3]:T('毛利率','Margin'),z,'m')+C.p.map(function(p){return tt(p[0],12,th[p[1]+1],z,'m','end')}).join('');
 Q('.co tbody tr').forEach(function(r){var c=[].slice.call(r.cells,1),nm=r.cells[0],I=Q('.rv i',r),sp=c[0].querySelector('span'),bx=wide?166:Z.zh?104:112,mid=y+rh/2,gi=c[2].querySelector('i');
  h+=rule(y,W)+tt(0,mid-1,own(nm),wide?14.5:Z.zh?12.5:11,'t','','font-weight:700')+(wide?tt(0,mid+15,nm.querySelector('small').textContent,10.5,'m'):tt(0,mid+14,T('营收 ','Sales ')+c[1].textContent,10.5,'t','',hue(c[1])));
  I.forEach(function(b,i){var H=parseFloat(b.style.height)/100*28;h+=rc(bx+i*7,mid+13-H,5,H,'#a684e6',1,i<I.length-1?'fill-opacity:.55':'')});
  h+=tt(C.r,mid+4,own(sp),wide?13:10,'t','end','font-weight:700');if(wide)h+=tt(C.y,mid+4,c[1].textContent,13,'t','end',hue(c[1]));
  if(gi){var L=parseFloat(gi.style.left)/100*C.gw,w=parseFloat(gi.style.width)/100*C.gw,a=parseFloat(c[2].querySelector('u').style.left)/100*C.gw,b=parseFloat(c[2].querySelector('b').style.left)/100*C.gw;h+=rc(C.g,mid-10,C.gw,8,'#23264f',4)+rc(C.g+L,mid-8,w,4,'#7cd6f0')+'<circle cx="'+(C.g+a)+'" cy="'+(mid-6)+'" r="4" style="fill:#8f92bd"/><circle cx="'+(C.g+b)+'" cy="'+(mid-6)+'" r="4.5" style="fill:#7cd6f0"/>'+tt(C.g,mid+14,c[2].querySelector('small').textContent,11,'m')}
  C.p.forEach(function(p){h+=tt(p[0],mid+4,c[p[1]].textContent,wide?13:14,'t','end',hue(c[p[1]]))});y+=rh});return {h:y+2,html:h}}
/* ---- latest spot prices over the span the reader picks */
var SW=30,SN={7:T('近一周','past week'),30:T('近一个月','past month'),91:T('近三个月','past 3 months'),365:T('近一年','past year')};
function ord(d){return Date.parse(d+'T00:00:00Z')/864e5}
function spn(k){var s=D.sq,e=s.d.length-1,a=ord(s.d[e])-SW,r=[],i,o;for(i=0;i<=e;i++)if(s.r[k][i]!=null){o=ord(s.d[i]);if(o<=a)r=[];r.push([s.d[i],s.r[k][i],o])}return r}
function sqD(){Q('.sq>div').forEach(function(c,k){var r=spn(k),n=r.length-1,v=r.map(function(x){return x[1]}),lo=Math.min.apply(null,v),hi=Math.max.apply(null,v),g=(v[n]/v[0]-1)*100,m=Math.abs(g)<.05?'':g>0?'up':'dn',e=c.querySelector('em'),s=c.querySelector('svg'),t=Q('small i',c),R=r[n][2]-r[0][2]||1;
 e.className='n '+m;e.textContent=Z.pc(g,1);t[0].textContent=SW>300?mo(r[0][0].slice(0,7),1):dy(r[0][0]);c.querySelector('.lo .n').textContent=usd(lo)+'–'+usd(hi);
 s.setAttribute('class',m||'fl');s.innerHTML='<path d="M'+r.map(function(x){return ((x[2]-r[0][2])/R*100).toFixed(1)+' '+(hi>lo?27-(x[1]-lo)/(hi-lo)*24:15).toFixed(1)}).join('L')+'"/><path class="cu"/>';
 s.onpointermove=function(ev){var b=s.getBoundingClientRect(),a=r[0][2]+(ev.clientX-b.left)/b.width*R,q=r.reduce(function(p,x){return Math.abs(x[2]-a)<Math.abs(p[2]-a)?x:p});
  s.lastChild.setAttribute('d','M'+((q[2]-r[0][2])/R*100).toFixed(1)+' 0V30');Z.tip(ev,'<b>'+q[0].slice(0,4)+T('年',' · ')+dy(q[0])+'</b><br>'+usd(q[1])+(q===r[n]?'':T('，到现在 ',', to now ')+Z.pc((v[n]/q[1]-1)*100,1)))};
 s.onpointerleave=function(){s.lastChild.setAttribute('d','');Z.tip(0,'')}})}
if(D.sq){Z.seg($('sqw'),function(v){SW=+v;sqD()});sqD()}
function sqS(W,wide){var n=wide?4:2,g=wide?30:22,w=(W-g*(n-1))/n,H=wide?140:116,h='',C=Q('.sq>div');
 C.forEach(function(d,i){var x=(i%n)*(w+g),y=Math.floor(i/n)*H,b=d.querySelector('b').textContent,e=d.querySelector('em'),p=d.querySelector('svg path'),s=d.querySelector('svg'),up=s.classList.contains('up'),z=wide?24:20;
  h+='<path class="gd" d="M'+x+' '+(y+2)+'h'+w+'"/>'+tt(x,y+22,d.querySelector('span').textContent,wide?13:12,'m')+tt(x,y+(wide?50:44),b,z,'t','','font-weight:700')+tt(x+w,y+(wide?50:44),e.textContent,wide?15:13,'t','end',hue(e));
  if(p)h+='<path d="'+p.getAttribute('d').replace(/([ML])([\d.]+) ([\d.]+)/g,function(_,c,a,q){return c+(x+a/100*w).toFixed(1)+' '+(y+(wide?62:52)+q/30*(wide?40:32)).toFixed(1)})+'" style="fill:none;stroke-width:2;stroke-linejoin:round;stroke:'+(s.classList.contains('fl')?'#8f92bd':up?'var(--up)':'var(--dn)')+'"/>';
  var l=Q('small i',d);h+=tt(x,y+(wide?116:97),l[0].textContent,wide?11:10,'m')+tt(x+w,y+(wide?116:97),l[1].textContent,wide?11:10,'m','end')});
 return {h:Math.ceil(C.length/n)*H,html:h}}
var asof=T('截至 '+dy(D.now),'to '+dy(D.now)),P={
 ix:function(){var e=document.querySelector('.ix div span'),st=Q('.st>div').map(function(d){return low(d.children[0].textContent)+' '+d.children[1].textContent}).join(T('，',', '));return {file:T('价格指数','price-index'),title:T('存储芯片：','Memory chips: ')+low(one('.vd')),num:[one('.ix b'),e.textContent,getComputedStyle(e).color,one('.ix p')+T('，',', ')+one('.ix small').replace('the end of ','end-')],sub:st,plot:function(w,wide){return heroS(w,wide?330:330,!wide,0,wide?96:62)}}},
 rg:function(){return {file:T('谁先见顶','who-peaked-first'),title:one('#peak h2'),sub:T('每条线是价格占自身最高价的百分比，按见顶先后排，','Each price as a share of its own high, in order of when it peaked, ')+asof+T('。','.'),legend:[[one('.lgd span'),'#6a58b0'],[Q('.lgd span')[1].textContent,'#d98a3c']],plot:function(w,wide){var g=ridgeS(w,!wide,wide?34:46,wide?38:26);g.cls='pk';return g}}},
 vs:function(){var q=D.vs[cur],p=q.now||q.cl?prem(q,q.now?N:N-1):0,a=Math.abs(p).toFixed(1)+'%';return {file:T('现货与合约-','spot-contract-')+q.n.replace(/ /g,'-'),title:T(q.n+' 现货比合约'+(p<0?'便宜 ':'贵 ')+a,q.n+' spot is '+a+(p<0?' below':' above')+' contract'),sub:T('现货 $'+Z.fmt(q.sl[1],2)+'（'+(q.sl[0].length>7?dy(q.sl[0]):mo(q.sl[0]))+'），合约 $'+Z.fmt(q.cl[1],2)+'（'+mo(q.cl[0])+'）','Spot $'+Z.fmt(q.sl[1],2)+' ('+(q.sl[0].length>7?dy(q.sl[0]):mo(q.sl[0]))+'), contract $'+Z.fmt(q.cl[1],2)+' ('+mo(q.cl[0])+')'),plot:function(w,wide){return verS(w,wide?380:380,!wide)}}},
 sq:function(){var g=/nand/.test(location.pathname)?'NAND':'DRAM';return {file:g+T('现货价','-spot-prices')+'-'+SW,title:g+T(' 现货价，'+SN[SW],' spot prices, '+SN[SW]),sub:T('美元，','Dollars, ')+T('截至 '+dy(D.sq.d[D.sq.d.length-1]),'to '+dy(D.sq.d[D.sq.d.length-1])),plot:sqS}},
 hm:function(){var p=$('hm').classList.contains('pr');return {file:T(p?'每月价格':'每月涨跌',p?'monthly-prices':'monthly-changes'),title:one('#monthly h2'),sub:p?T('每月底的价格，美元，','Month-end prices in dollars, ')+asof:T('比上个月涨跌多少，单位 %，','Change on the month before, in %, ')+asof,plot:heatS}},
 gb:function(){return {file:T('每GB价格','price-per-gb'),title:one('#gb h2'),sub:T('每 GB 价格，美元，','Dollars per GB, ')+asof,plot:gbS}},
 sh:function(){return {file:T('市场份额','market-share'),title:one('#makers h2'),sub:one('#makers .sub'),plot:shS}},
 co:function(){return {file:T('厂商业绩与股价','makers'),title:T('存储公司：','Memory makers: ')+low(own(document.querySelector('#makers .lh'))),sub:one('#makers .lh small'),plot:coS}}};
Q('.shr').forEach(function(b){ZShare(b,function(){var s=P[b.dataset.s]();s.file=T('存储芯片-','memory-')+s.file+'-'+D.now;s.url='zxcapitalgroup.com'+location.pathname.replace(/\.html$|\/$/,'');return s})});

if(Z.P)Z.P.wire();
function draw(){if(ix)hero();if(rg)ridge();if(vs)ver()}draw();var w=innerWidth;addEventListener('resize',function(){if(innerWidth!==w){w=innerWidth;draw()}});
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(draw);
})();
