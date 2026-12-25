/* A market's page: map, indexes, sectors, well-known shares. /hk/, /us/ and /a-share/ (scripts/mkt_page.py). D.m says which market:
   {k hk|us|a, n its name, on [indexes on the chart at first], ref the index shares are compared with, q {Tencent symbol: index}, mark the share whose quote time is shown,
   tz, open [minutes of the day], w how shares are weighted (words for the pictures), pe the P/E column's name, lines the closes for the charts}.
   D.s = {code:[sector, name, price, day %, value on the map, whole company, P/E, [week, month, quarter, this year, year] %, off the year's high %, [first day, change] or none, its page]}.
   Values are in HK$100m, US$bn or CNY 100m. Day moves are read live from Tencent; the longer ones, reckoned at the last close, move along with the price. */
(function(){var MK=D.m,HK=MK.k==='hk',US=MK.k==='us',T=Z.T,$=Z.$,zh=Z.zh,pc=Z.pc,cl=Z.cl,S=D.s,CO=['#a684e6','#d18a1f','#2f9fc9','#d6569c'],REF='#b3b6da',DAY=864e5,L=null,per=0,PN=T(['今日','近一周','近一月','近三月','今年以来','近一年'],['today','past week','past month','past three months','this year','past year']);
var codes=Object.keys(S),P0={},I0={};codes.forEach(function(c){P0[c]=S[c][2]});Object.keys(D.ix).forEach(function(k){I0[k]=D.ix[k].p});
function get(c,i){var s=S[c];if(!i)return s[3];var v=s[7][i-1];return v==null?null:((1+v/100)*s[2]/P0[c]-1)*100}
function hkd(y){if(US)return Z.usd(y);if(!HK)return zh?(y>=1e4?(y/1e4).toFixed(2)+' 万亿':Z.fmt(y,0)+' 亿')+'元':'¥'+(y>=1e4?(y/1e4).toFixed(2)+'tn':Z.fmt(y/10,0)+'bn');return zh?(y>=1e4?(y/1e4).toFixed(2)+' 万亿':Z.fmt(y,0)+' 亿'):y>=1e4?'HK$'+(y/1e4).toFixed(2)+'tn':'HK$'+Z.fmt(y/10,0)+'bn'}
function code(c){return zh||!HK?c:c.replace(/^0/,'')}
function big(v){return pc(v,Math.abs(v)>=100?0:1)}
function px(v){return !HK?Z.fmt(v,2):Z.fmt(v,v<10?3:v<100?2:1).replace(/(\.\d\d)0$/,'$1')}

/* ---------- lines ---------- */
function plot(o,w,h,lt){var B=w>700,MR=B?Math.max(150,72+Math.max.apply(0,o.s.map(function(s){return s.n.length*(/[\u4e00-\u9fff]/.test(s.n)?12:7)}))):78,P=[],grid=lt?'#cbc6e8':'#20234a',H='';o.s.forEach(function(s){s.y.forEach(function(v){if(v!=null)P.push(v)})});var lo=Math.min.apply(0,P),hi=Math.max.apply(0,P),log=hi/lo>3,F=log?Math.log:function(v){return v},pad=(F(hi)-F(lo))*.05||.01,l=F(lo)-pad,u=F(hi)+pad,x0=o.x[0],x1=o.x[o.x.length-1];
 function X(v){return 2+(v-x0)/(x1-x0||1)*(w-MR-2)}function Y(v){return 10+(u-F(v))/(u-l)*(h-36)}var tk=[],k,st;
 if(log)[.1,.2,.5,1,2,5,10,20,50].forEach(function(v){if(F(v)>l&&F(v)<u)tk.push(v)});else{st=Math.pow(10,Math.floor(Math.log((hi-lo)/4)/Math.LN10));st=[1,2,2.5,5,10].map(function(m){return m*st}).filter(function(q){return (hi-lo)/q<=5})[0]||.01;for(k=Math.ceil((l-1)/st)*st+1;k<=u;k+=st)tk.push(+k.toFixed(6))}
 var E=o.s.map(function(s){var i=s.y.length-1;while(i>0&&s.y[i]==null)i--;return {y:Y(s.y[i]),x:X(o.x[i]),v:s.y[i],c:s.c,n:s.n}}).sort(function(a,b){return a.y-b.y});
 E.forEach(function(e,i){e.ty=i&&e.y-E[i-1].ty<(B?17:26)?E[i-1].ty+(B?17:26):e.y});var ov=E.length?E[E.length-1].ty-(h-(B?26:36)):0;if(ov>0)for(k=E.length-1;k>=0;k--){var mx=k===E.length-1?h-(B?26:36):E[k+1].ty-(B?17:26);if(E[k].ty>mx)E[k].ty=mx}
 tk.forEach(function(v){var y=Y(v).toFixed(1);H+='<line x1="0" x2="'+(w-MR)+'" y1="'+y+'" y2="'+y+'" stroke="'+(Math.abs(v-1)<1e-9?(lt?'#8d89b8':'#5b5f95'):grid)+'"/><text x="2" y="'+(+y-4)+'">'+pc((v-1)*100,0)+'</text>'});
 var a=new Date(x0),px0=-99,m=new Date(Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1));if(x1-x0<40*DAY)for(k=0;k<o.x.length;k+=5){var dd=new Date(o.x[k]);if(X(o.x[k])<w-MR-20)H+='<text x="'+X(o.x[k]).toFixed(1)+'" y="'+(h-4)+'" text-anchor="'+(k?'middle':'start')+'">'+(dd.getUTCMonth()+1)+'/'+dd.getUTCDate()+'</text>'}
 else for(;+m<x1;m=new Date(Date.UTC(m.getUTCFullYear(),m.getUTCMonth()+1,1))){var x=X(+m);if(x-px0<(B?56:44)||x>w-MR-10||x<14)continue;px0=x;H+='<text x="'+x.toFixed(1)+'" y="'+(h-4)+'" text-anchor="middle">'+(m.getUTCMonth()?T((m.getUTCMonth()+1)+' 月',m.toLocaleDateString('en-US',{month:'short',timeZone:'UTC'})):m.getUTCFullYear())+'</text>'}
 o.s.forEach(function(s){var d='',z=0;s.y.forEach(function(v,i){if(v==null){z=0;return}d+=(z?'L':'M')+X(o.x[i]).toFixed(1)+' '+Y(v).toFixed(1);z=1});H+='<path d="'+d+'" fill="none" stroke="'+s.c+'" stroke-width="'+(s.ref?1.6:2.2)+'" stroke-linejoin="round"'+(s.ref?' stroke-dasharray="5 4"':'')+'/>'});
 E.forEach(function(e){var t=big((e.v-1)*100),n=e.n;if(!B)n=n.slice(0,/[\u4e00-\u9fff]/.test(n)?5:10);H+='<circle cx="'+e.x.toFixed(1)+'" cy="'+e.y.toFixed(1)+'" r="4" fill="'+e.c+'"/>'+(B?'<text x="'+(w-MR+12)+'" y="'+(e.ty+4).toFixed(1)+'" style="fill:'+(lt?'#15162f':'#f0f1ff')+';font-weight:600">'+n+' '+t+'</text>':'<text x="'+(w-MR+9)+'" y="'+e.ty.toFixed(1)+'" style="fill:#b3b6da;font-size:11px">'+n+'</text><text x="'+(w-MR+9)+'" y="'+(e.ty+13).toFixed(1)+'" style="fill:#f0f1ff;font-weight:600">'+t+'</text>')});
 return {html:H,X:X,Y:Y,w:w-MR}}
var redraw=[];
function live(el,get){function draw(){var o=get(),w=el.clientWidth,h=el.clientHeight;if(!o)return;var p=plot(o,w,h),n=o.x.length;el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html+'<g></g>';var g=el.lastChild;
  el.onpointermove=function(e){var i=Math.round((e.clientX-el.getBoundingClientRect().left-2)/(p.w-2)*(n-1));i=Math.max(0,Math.min(n-1,i));while(i&&p.X(o.x[i])>e.clientX-el.getBoundingClientRect().left+4)i--;
   g.innerHTML='<line x1="'+p.X(o.x[i])+'" x2="'+p.X(o.x[i])+'" y1="0" y2="'+(h-24)+'" stroke="#8487b3"/>'+o.s.map(function(s){return s.y[i]==null?'':'<circle cx="'+p.X(o.x[i])+'" cy="'+p.Y(s.y[i])+'" r="4.5" fill="'+s.c+'" stroke="#0c0d20"/>'}).join('');
   Z.tip(e,'<b>'+new Date(o.x[i]).toISOString().slice(0,10)+'</b>'+o.s.map(function(s){return s.y[i]==null?'':'<br><span style="color:'+s.c+'">●</span> '+s.n+' '+big((s.y[i]-1)*100)}).join(''))};
  el.onpointerleave=function(){g.innerHTML='';Z.tip()}}
 redraw.push(draw);return draw}
/* a range of the closes as multiples of the first one in it, with the latest quote as the last point */
function cut(r){var n=L.t.length,a=0,last=L.t[n-1],y=L.days[n-1].slice(0,4),lim=r==='ytd'?Date.parse(y+'-01-01')-1:last-r*DAY;for(var i=0;i<n;i++)if(L.t[i]<=lim)a=i;return a}
function ser(c,a,now){var y=c.slice(a),b=null;if(now)y[y.length-1]=now;return y.map(function(v){if(v&&b===null)b=v;return v?v/b:null})}
function rel(k,a){return ser(L.ix[k],a,D.ix[k].p)}
var RN={30:T('近一月','one month'),91:T('近三月','three months'),182:T('近半年','six months'),ytd:T('今年以来','this year'),365:T('近一年','one year')};

/* indexes */
var IO=Object.keys(D.ix),ion=MK.on.slice(),ir='365';
function ispec(){if(!L)return null;var a=cut(ir);return {x:L.t.slice(a),s:ion.map(function(k,j){return {n:D.ix[k].n,c:col(k),y:rel(k,a)}})}}
var slot={};ion.forEach(function(k,i){slot[k]=i});function col(k){return CO[slot[k]]}
function ichips(){$('ik').innerHTML=IO.map(function(k){var o=ion.indexOf(k)>=0;return '<button data-k="'+k+'" class="'+(o?'on':'')+'" aria-pressed="'+o+'"><i'+(o?' style="background:'+col(k)+'"':'')+'></i>'+D.ix[k].n+'</button>'}).join('')}
var idraw=live($('ip'),ispec);
$('ik').onclick=function(e){var b=e.target.closest('button');if(!b)return;var k=b.dataset.k,i=ion.indexOf(k);if(i>=0){if(ion.length>1){ion.splice(i,1);delete slot[k]}}else{if(ion.length===4)delete slot[ion.shift()];for(var s=0;s<4;s++)if(!ion.some(function(q){return slot[q]===s})){slot[k]=s;break}ion.push(k)}ichips();idraw()};
Z.seg($('ir'),function(v){ir=v;idraw()});ichips();

/* ---------- map ---------- */
var box=$('tm'),A=[];
function show(e,c){var s=S[c],v=per?get(c,per):null;Z.tip(e,'<b>'+s[1]+'</b> '+code(c)+'<br>'+(US?'$':'')+px(s[2])+T(HK?' 港元，今日 ':US?'，今日 ':' 元，今日 ',HK?' HK$, today ':US?', today ':' CNY, today ')+pc(s[3])+(per?'<br>'+PN[per]+' '+(v==null?'—':big(v)):'')+(s[9]?'<br>'+T('上市至今 ','Since listing ')+big(((1+s[9][1]/100)*s[2]/P0[c]-1)*100):'')+'<br>'+(HK?T('公司总市值 ','Company value '):T('市值 ','Market value '))+hkd(s[5]))}
var FULL=[3,8,15,30,45,45];
function paint(){A.forEach(function(x){var v=get(x.c,per);x.a.style.backgroundColor=v==null?'#323560':Z.tone(v,FULL[per]);if(x.s)x.s.textContent=v==null?T('新上市','New'):per?big(v).replace(/\.\d/,''):pc(v)})}
function draw(){var w=box.clientWidth,small=w<700,G=D.sec.map(function(s,i){return {i:i,v:0,k:[]}}),C=codes.slice().sort(function(a,b){return S[b][4]-S[a][4]});if(small)C=C.slice(0,170);if(small)box.style.height=Math.round(w*2)+'px';else box.style.height='';var h=box.clientHeight;
 C.forEach(function(c){var g=G[S[c][0]];g.v+=S[c][4];g.k.push({c:c,v:S[c][4]})});G=G.filter(function(g){return g.v}).sort(function(a,b){return b.v-a.v});box.textContent='';A=[];
 Z.squares(G,0,0,w,h).forEach(function(q){var x=q[1],y=q[2],W=q[3],Hh=q[4],top=W>40&&Hh>46?20:0;if(top){var i=document.createElement('i');i.textContent=D.sec[q[0].i][1];i.style.cssText='left:'+x+'px;top:'+y+'px;width:'+W+'px;height:20px';box.appendChild(i)}
  Z.squares(q[0].k,x,y+top,W-3,Hh-top-3).forEach(function(t){var c=t[0].c,a=document.createElement('a'),cw=t[3],ch=t[4],n=US?c:S[c][1],cj=/[\u4e00-\u9fff]/.test(n),fs;if(!cj&&cw<n.length*7+4)n=code(c);fs=Math.min(30,Math.max(10,Math.min(cw/(n.length*(cj?1.16:.76)),ch/2.6)));
   a.href=S[c][10]||'#ch';a.setAttribute('aria-label',S[c][1]);a.style.cssText='left:'+t[1]+'px;top:'+t[2]+'px;width:'+cw+'px;height:'+ch+'px';var o={a:a,c:c};
   if(cw>=n.length*fs*(cj?1:.6)+3&&ch>fs*1.25){var b=document.createElement('b');b.textContent=n;b.style.fontSize=fs.toFixed(1)+'px';a.appendChild(b);if(cw>44&&ch>fs*1.2+17){o.s=document.createElement('small');a.appendChild(o.s)}}
   a.onpointermove=function(e){show(e,c)};a.onpointerleave=function(){Z.tip()};if(!S[c][10])a.onclick=function(){if(pk.indexOf(c)<0)pick(c)};box.appendChild(a);A.push(o)})});paint()}
Z.seg($('sg'),function(v){per=+v;paint();words()});

/* ---------- sectors ---------- */
/* the longer moves come reckoned day by day, so that a share counts from its first day of trading; the live price only carries them on */
function sector(i,q){var a=0,b=0;codes.forEach(function(c){if(S[c][0]!==i)return;var m=S[c][4]*S[c][2]/P0[c];a+=m;b+=q?S[c][4]:m/(1+S[c][3]/100)});return ((q?1+D.sec[i][3][q-1]/100:1)*a/b-1)*100}
var SR=[],sk=0,sd=1,MANY=D.sec.length>16,all=false;
function sectors(){SR=D.sec.map(function(s,i){if(!s[3])return null;var k=codes.filter(function(c){return S[c][0]===i}).sort(function(a,b){return S[b][3]-S[a][3]});return {n:s[1],pe:s[2],v:[0,1,2,3,4,5].map(function(q){return sector(i,q)}),up:k[0],dn:k[k.length-1]}}).filter(Boolean);table()}
function val(r,k){return k<6?r.v[k]:r.pe}
function table(){var H=T(['板块','今日','一周','一月','三月','今年','一年',MK.pe,'今日最强','今日最弱'],['Sector','Day','Week','Month','3 mo','YTD','1 year',MK.pe,'Best today','Worst today']),R=SR.slice().sort(function(a,b){var x=val(a,sk),y=val(b,sk);if(x==null)return 1;if(y==null)return -1;return (y-x)*sd}),n=R.length;if(MANY&&!all)R=R.slice(0,7).concat(R.slice(-5));
 function who(c){var n=S[c][1];return '<td class="l">'+(n.length>24?n.slice(0,22).trim()+'…':n)+' <b class="n '+cl(S[c][3])+'">'+pc(S[c][3],1)+'</b></td>'}
 $('st').innerHTML='<thead><tr>'+H.map(function(h,i){return '<th'+(i>7?' class="l"':'')+'>'+(i&&i<8?'<button data-k="'+(i-1)+'" class="'+(sk===i-1?'on'+(sd<0?' a':''):'')+'">'+h+'</button>':h)+'</th>'}).join('')+'</tr></thead><tbody>'+R.map(function(r,j){return (MANY&&!all&&j===7?'<tr class="mo"><td colspan="10"><button data-all="1">'+T('中间还有 '+(n-12)+' 个行业，全部展开',(n-12)+' more in between, show all')+'</button></td></tr>':'')+'<tr><td>'+r.n+'</td>'+r.v.map(function(v,i){return '<td><i style="background:'+Z.tone(v,FULL[i])+'">'+pc(v,1)+'</i></td>'}).join('')+'<td>'+(r.pe?r.pe.toFixed(1):T('多数亏损','Losses'))+'</td>'+who(r.up)+who(r.dn)+'</tr>'}).join('')+'</tbody>';
 var a=SR.slice().sort(function(x,y){return y.v[0]-x.v[0]}),b=SR.slice().sort(function(x,y){return y.v[4]-x.v[4]}),z=a.length-1;
 $('ss').textContent=T('今天最强：'+a[0].n+'（'+pc(a[0].v[0],1)+'），最弱：'+a[z].n+'（'+pc(a[z].v[0],1)+'）。今年领先：'+b[0].n+'（'+pc(b[0].v[4],1)+'），垫底：'+b[z].n+'（'+pc(b[z].v[4],1)+'）。',
  'Strongest today: '+a[0].n+' ('+pc(a[0].v[0],1)+'); weakest: '+a[z].n+' ('+pc(a[z].v[0],1)+'). Ahead this year: '+b[0].n+' ('+pc(b[0].v[4],1)+'); behind: '+b[z].n+' ('+pc(b[z].v[4],1)+').')}
$('st').onclick=function(e){var b=e.target.closest('button');if(!b)return;if(b.dataset.all){all=true;return table()}var k=+b.dataset.k;sd=k===sk?-sd:k===6?-1:1;sk=k;table()};

/* ---------- well-known shares ---------- */
var pk=D.sets[0].slice(),cr='ytd',cs={};
/* a share keeps its colour while others come and go */
function hue(){Object.keys(cs).forEach(function(c){if(pk.indexOf(c)<0)delete cs[c]});pk.forEach(function(c){if(cs[c]!=null)return;for(var i=0;i<4;i++)if(!pk.some(function(q){return cs[q]===i})){cs[c]=i;break}})}
hue();
function year(c){var v=get(c,4);return v==null&&S[c][9]?[T('上市至今 ','Listed '),((1+S[c][9][1]/100)*S[c][2]/P0[c]-1)*100]:[T('今年 ','YTD '),v]}
function spark(c){var a=L.c[c],w=240,h=54,y=a.filter(function(v){return v}).concat(S[c][2]),lo=Math.min.apply(0,y),hi=Math.max.apply(0,y),n=y.length-1,d=y.map(function(v,i){return (i?'L':'M')+(2+i/n*(w-4)).toFixed(1)+' '+(3+(hi-v)/(hi-lo)*(h-6)).toFixed(1)}).join('');return '<path d="'+d+'" fill="none" stroke="#a684e6" stroke-width="1.8" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>'}
function cards(){$('cd').innerHTML=D.cards.map(function(c){var s=S[c],y=year(c);return '<button data-c="'+c+'" class="'+(pk.indexOf(c)>=0?'on':'')+'"><b>'+s[1]+'</b><span class="n p">'+px(s[2])+'</span><small class="n">'+code(c)+'</small><span class="n c '+cl(s[3])+'">'+pc(s[3])+'</span><svg viewBox="0 0 240 54" preserveAspectRatio="none" aria-hidden="true">'+(L?spark(c):'')+'</svg><span class="f"><span>'+y[0]+'<span class="n '+cl(y[1])+'">'+big(y[1])+'</span></span><span>'+T('距高点 ','Off high ')+'<span class="n">'+pc(s[8],0)+'</span></span></span></button>'}).join('')}
$('cd').onclick=function(e){var b=e.target.closest('button');if(b)pick(b.dataset.c)};
function pick(c){var i=pk.indexOf(c);if(i>=0){if(pk.length>1)pk.splice(i,1)}else{if(pk.length===4)pk.shift();pk.push(c)}both()}
function cspec(){if(!L)return null;var a=cut(cr);return {x:L.t.slice(a),s:pk.map(function(c){return {n:S[c][1],c:CO[cs[c]],y:ser(L.c[c],a,S[c][2])}}).concat({n:D.ix[MK.ref].n,c:REF,ref:1,y:rel(MK.ref,a)})}}
var cdraw=live($('cp'),cspec);
function both(){hue();cards();var sg=$('ps').children;[].forEach.call(sg,function(b){b.classList.toggle('on',D.sets[b.dataset.i].join()===pk.join())});
 $('ct').innerHTML='<thead><tr>'+T(['股票','现价','今日','近一月','今年','距一年高点',MK.pe,HK?'公司总市值':'市值',''],['Share','Price','Day','Month','YTD','Off 1y high',MK.pe,HK?'Company value':'Value','']).map(function(h){return '<th>'+h+'</th>'}).join('')+'</tr></thead><tbody>'+pk.map(function(c){var s=S[c];function p(v){return '<td class="'+cl(v)+'">'+(v==null?'—':big(v))+'</td>'}return '<tr><td><i style="background:'+CO[cs[c]]+'"></i>'+(s[10]?'<a href="'+s[10]+'">'+s[1]+'</a>':s[1])+(US&&!zh&&s[1]===c?'':'<small>'+code(c)+'</small>')+'</td><td>'+px(s[2])+'</td>'+'<td class="'+cl(s[3])+'">'+pc(s[3])+'</td>'+p(get(c,2))+(get(c,4)==null&&S[c][9]?'<td class="'+cl(year(c)[1])+'"><small>'+T('上市至今 ','Listed ')+'</small>'+big(year(c)[1])+'</td>':p(get(c,4)))+'<td>'+pc(s[8],0)+'</td><td>'+(s[6]?s[6].toFixed(1):T('亏损','Loss'))+'</td><td>'+hkd(s[5])+'</td><td>'+(pk.length>1?'<button data-c="'+c+'" aria-label="'+T('去掉 ','Remove ')+s[1]+'">×</button>':'')+'</td></tr>'}).join('')+'</tbody>';
 if(L){var a=cut(cr),late=pk.filter(function(c){return !L.c[c][a]&&S[c][9]});$('cn').textContent=late.length?late.map(function(c){return S[c][1]}).join(T('、',', '))+T(' 从上市首日收盘价算起，',' counted from the first-day close; ')+T('虚线是'+D.ix[MK.ref].n+'。','the dashed line is the '+D.ix[MK.ref].n+'.'):T('虚线是'+D.ix[MK.ref].n+'，最多比四只。','The dashed line is the '+D.ix[MK.ref].n+'. Up to four shares.')}cdraw()}
$('ct').onclick=function(e){var b=e.target.closest('button');if(b){pk.splice(pk.indexOf(b.dataset.c),1);both()}};
$('ps').onclick=function(e){var b=e.target.closest('button');if(b){pk=D.sets[b.dataset.i].slice();both()}};
$('ad').onchange=function(){if(this.value&&pk.indexOf(this.value)<0)pick(this.value);this.value=''};
Z.seg($('cr'),function(v){cr=v;both()});

/* ---------- Southbound ---------- */
var sbn=60;
function sbp(w,h,lt){var v=D.sb.v.slice(-sbn),d=D.sb.d.slice(-sbn),hi=Math.max.apply(0,v.concat(0)),lo=Math.min.apply(0,v.concat(0)),ML=46,k=(h-34)/(hi-lo||1),y0=8+hi*k,st=(w-ML)/v.length,H='',q=[50,100,200,500].filter(function(s){return (hi-lo)/s<=6})[0]||500,m='';
 for(var g=Math.ceil(lo/q)*q;g<=hi;g+=q)H+='<line x1="'+ML+'" x2="'+w+'" y1="'+(y0-g*k)+'" y2="'+(y0-g*k)+'" stroke="'+(lt?g?'#cbc6e8':'#8d89b8':g?'#2f3264':'#5b5f95')+'"/><text x="'+(ML-8)+'" y="'+(y0-g*k+4)+'" text-anchor="end">'+(zh?g:g/10)+'</text>';
 v.forEach(function(x,i){H+='<rect x="'+(ML+i*st+st*.12).toFixed(1)+'" width="'+(st*.76).toFixed(1)+'" y="'+(x>0?y0-x*k:y0).toFixed(1)+'" height="'+Math.max(1,Math.abs(x)*k).toFixed(1)+'" rx="'+(st>8?2:0)+'" fill="'+(x>0?lt?'#5a3fb0':'#a684e6':lt?'#b9822f':'#d18a1f')+'"/>';var t=d[i].slice(0,7);if(t!==m){var X=ML+i*st;if(m&&X<w-30&&!(sbn>99&&w<700&&+t.slice(5)%2))H+='<text x="'+X.toFixed(1)+'" y="'+(h-4)+'">'+(t.slice(5)==='01'?t.slice(0,4):T(+t.slice(5)+' 月',new Date(d[i]).toLocaleDateString('en-US',{month:'short',timeZone:'UTC'})))+'</text>';m=t}});return {html:H,st:st,ML:ML}}
function net(v){return zh?(v>0?'+':v<0?'−':'')+Z.fmt(Math.abs(v),1)+' 亿':(v<0?'−':'+')+(Math.abs(v)>=10?Z.fmt(Math.abs(v)/10,1)+'bn':Z.fmt(Math.abs(v)*100,0)+'m')}
function sbd(){var e=$('bp');if(!e)return;var w=e.clientWidth,h=e.clientHeight,p=sbp(w,h,1);e.setAttribute('viewBox','0 0 '+w+' '+h);e.innerHTML=p.html;
 e.onpointermove=function(ev){var i=Math.floor((ev.clientX-e.getBoundingClientRect().left-p.ML)/p.st),v=D.sb.v.slice(-sbn);if(i<0||i>=v.length)return Z.tip();Z.tip(ev,'<b>'+D.sb.d.slice(-sbn)[i]+'</b><br>'+(v[i]>0?T('净买入 ','Net bought '):T('净卖出 ','Net sold '))+net(Math.abs(v[i])).replace('+',T('','HK$'))+T('港元',''))};e.onpointerleave=function(){Z.tip()}}
if(D.sb){Z.seg($('br'),function(v){sbn=+v;sbd()});var M=Math.max.apply(0,D.sb.top.map(function(r){return Math.abs(r[2])}));
 $('bt').innerHTML=D.sb.top.filter(function(r){return Math.abs(r[2])>=.05}).map(function(r){return '<div><b>'+r[1]+'</b><span><i class="'+(r[2]<0?'d':'')+'" style="width:'+Math.max(1,Math.abs(r[2])/M*100)+'%"></i></span><span class="n">'+net(r[2])+'</span><span class="n '+cl(r[3])+'">'+pc(r[3],1)+'</span></div>'}).join('');redraw.push(sbd);sbd()}

/* ---------- words and live quotes ---------- */
function words(){var u=0,d=0;codes.forEach(function(c){var v=get(c,per);if(v>0)u++;if(v<0)d++});var a=D.asof.split(/[- ]/);
 $('now').textContent=T(PN[per]+' '+u+' 只涨，'+d+' 只跌。行情时间 '+(+a[1])+' 月 '+(+a[2])+' 日 '+a[3]+(US?'，美东时间':'')+'。',PN[per].charAt(0).toUpperCase()+PN[per].slice(1)+': '+u+' up, '+d+' down. Quotes of '+D.asof+', '+(HK?'Hong Kong':US?'New York':'Beijing')+' time.')}
function heads(){[].forEach.call(document.querySelectorAll('[data-ix]'),function(e){var q=D.ix[e.dataset.ix];e.children[1].textContent=Z.fmt(q.p,0);e.children[2].textContent=pc(q.chg);e.children[2].className='n '+cl(q.chg)})}
function sym(c){return HK?'hk'+c:US?'us'+c:(/^(6|9(?!2))/.test(c)?'sh':/^[489]/.test(c)?'bj':'sz')+c}
var BY={};codes.forEach(function(c){BY[sym(c)]=c});
/* a basket such as the Magnificent 7 has no quote of its own: it moves with its members, by market value */
function basket(){if(!MK.b||!D.ix[MK.b.k])return;var a=0,b=0,z=0,o=D.ix[MK.b.k];MK.b.c.forEach(function(c){var s=S[c];if(!s)return;var m=s[4]*s[2]/P0[c];z+=s[4];a+=m;b+=m/(1+s[3]/100)});if(z){o.p=I0[MK.b.k]*a/z;o.chg=(a/b-1)*100}}
function quotes(){var L=Object.keys(MK.q).concat(codes.map(sym)),B=[];for(var i=0;i<L.length;i+=220)B.push(L.slice(i,i+220));
 return Promise.all(B.map(function(b){return fetch('https://qt.gtimg.cn/q='+b.join(','),{cache:'no-store'}).then(function(r){return r.arrayBuffer()})})).then(function(R){var n=0;R.forEach(function(b){
 new TextDecoder('gbk').decode(b).split(';').forEach(function(x){var m=/v_([\w.]+)="(.*)"/.exec(x);if(!m)return;var f=m[2].split('~'),p=+f[3],g=+f[32],k=MK.q[m[1]],c=BY[m[1]];if(!p||!isFinite(g))return;if(k){if(D.ix[k]){D.ix[k].p=p;D.ix[k].chg=g}}else if(c){if(c===MK.mark&&f[30])D.asof=f[30].replace(/\//g,'-').replace(/^(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)\d\d$/,'$1-$2-$3 $4:$5').slice(0,16);S[c][2]=p;S[c][3]=g;n++}})});
 if(n){basket();heads();paint();words();sectors();if(!document.activeElement||!$('cd').contains(document.activeElement))cards()}}).catch(function(){})}
function open(){var h=new Date(new Date().toLocaleString('en-US',{timeZone:MK.tz})),m=h.getHours()*60+h.getMinutes(),d=h.getDay();return d&&d<6&&m>=MK.open[0]&&m<MK.open[1]}
draw();words();sectors();both();quotes();setInterval(function(){if(!document.hidden&&open())quotes()},3e4);
fetch(MK.lines+'?v='+encodeURIComponent(D.ver)).then(function(r){return r.json()}).then(function(j){j.t=j.days.map(function(d){return Date.parse(d)});
 /* a new trading day the file does not have yet: one more point */
 var q=D.asof.slice(0,10);if(q>j.days[j.days.length-1]){j.days.push(q);j.t.push(Date.parse(q));Object.keys(j.c).forEach(function(c){j.c[c].push(j.c[c][j.c[c].length-1])});Object.keys(j.ix).forEach(function(k){j.ix[k].push(j.ix[k][j.ix[k].length-1])})}
 L=j;idraw();both()}).catch(function(){});
var rw=innerWidth,rz;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){draw();redraw.forEach(function(f){f()})},150)});
/* books close at noon on the last day */
var io=$('ipn');if(io){var t=new Date(Date.now()+288e5),dy=t.toISOString().slice(0,10);var on=D.ipo.filter(function(c){return c[0]&&(c[0]>dy||c[0]===dy&&t.getUTCHours()<12)}).length;io.textContent=on||D.ipo.filter(function(c){return c[0]&&c[1]>=dy}).length;if(!on)io.nextSibling.textContent=T('只待上市','about to list')}

/* ---------- pictures ---------- */
var dt=function(){return D.asof.slice(0,10)};
var fn=MK.k==='hk'?'hong-kong':MK.k==='us'?'us':'a-share';
$('ms').appendChild(Z.share(MK.n+T('热力图',' market map'),function(){var h=D.ix[IO[0]],x=D.ix[IO[1]],mv=function(k,q){return per?((1+q.r[per-1]/100)*q.p/I0[k]-1)*100:q.chg},hv=mv(IO[0],h);return {file:T(MK.n+'热力图-',fn+'-map-')+dt(),title:MK.n+T('热力图',' market map')+(per?T('：',': ')+PN[per]:''),
 num:[Z.fmt(h.p,0),pc(hv,per?1:2),getComputedStyle(document.documentElement).getPropertyValue(hv>0?'--up':'--dn').trim(),h.n+T('；','; ')+x.n+' '+pc(mv(IO[1],x),per?1:2)+T('，',', ')+dt()],
 plot:function(w,wide){var hh=wide?460:640,G=D.sec.map(function(s){return {n:s[1],k:[]}}),R=codes.slice().sort(function(a,b){return S[b][4]-S[a][4]}).slice(0,HK?wide?140:100:wide?260:150);R.forEach(function(c){var n=US?c:S[c][1];G[S[c][0]].k.push({n:!/[\u4e00-\u9fff]/.test(n)&&n.length>7?code(c):n,v:S[c][4],c:get(c,per)})});return {h:hh,html:ZShare.map(w,hh,G.filter(function(g){return g.k.length}),FULL[per],per?0:2)}}}}));
function lines(f,a,b){return function(w,wide){var h=wide?a:b;return {h:h,html:plot(f(),w,h).html,cls:'sp'}}}
function leg(o){return o.s.map(function(s){return [s.n,s.c]})}
Z.row($('ih'),Z.share($('ih').textContent,function(){if(!L)return T('走势还在加载。','Still loading.');var o=ispec();return {file:T(MK.n+'指数-',fn+'-indexes-')+dt(),title:T(MK.n+'指数：',MK.n+' indexes, ')+RN[ir],sub:T('截至 ','To ')+dt(),legend:leg(o),plot:lines(ispec,380,300)}}));
Z.row($('ch'),Z.share($('ch').textContent,function(){if(!L)return T('走势还在加载。','Still loading.');var o=cspec(),i=D.sets.map(function(s){return s.join()}).indexOf(pk.join());return {file:T(MK.n+'对比-',fn+'-shares-')+pk.join('-'),title:(i>=0?$('ps').querySelector('[data-i="'+i+'"]').textContent:pk.map(function(c){return S[c][1]}).join(T('、',', ')))+T('：',', ')+RN[cr],sub:T('截至 ','To ')+dt()+T('。',', ')+$('cn').textContent,legend:leg(o),plot:lines(cspec,380,300)}}));
Z.row($('sh'),Z.share($('sh').textContent,function(){return {file:T(MK.n+'板块-',fn+'-sectors-')+dt(),title:T(MK.n+'板块涨跌',MK.n+' sectors'),sub:MK.w+T('，截至 ',', to ')+dt(),plot:function(w,wide){var x=ZShare.text,q=ZShare.rect,A=wide?170:104,N=T(['今日','一周','一月','今年','一年'],['Day','Week','Month','YTD','1 year']),K=[0,1,2,4,5],cw=(w-A)/5,ch=MANY?24:33,o='',R=SR.slice().sort(function(a,b){return (val(b,sk)-val(a,sk))*sd});
 N.forEach(function(n,i){o+=x(A+(i+.5)*cw,12,n,12,500,'#b3b6da','middle')});R.forEach(function(r,j){var y=20+j*ch;o+=x(0,y+ch/2+4,r.n.length>16&&!wide?r.n.slice(0,14)+'…':r.n,wide?14:zh?13:11,700,'#f0f1ff');K.forEach(function(k,i){o+=q(A+i*cw+1.5,y+1.5,cw-3,ch-3,Z.tone(r.v[k],FULL[k]),2)+x(A+(i+.5)*cw,y+ch/2+4,pc(r.v[k],1),wide?13:11,600,'#fff','middle')})});return {h:20+R.length*ch,html:o}}}}));
if(D.sb)Z.row($('bh'),Z.share($('bh').textContent,function(){return {file:T('南向资金-','southbound-')+D.sb.td,title:T('南向资金每日净买入','Southbound net buying a day'),sub:document.querySelector('#bh').closest('section').querySelector('.sub').textContent,legend:[[T('净买入','Net buying'),'#a684e6'],[T('净卖出','Net selling'),'#d18a1f']],plot:function(w,wide){var h=wide?320:260;return {h:h,html:'<text x="0" y="0" style="font-size:1px"> </text>'+sbp(w,h,0).html,cls:'sp'}}}}));
})();
