/* Charts of the bitcoin and gold sections (D.au marks gold). D comes from scripts/gen_btc.py and gen_gold.py; each part runs only where its element is. */
(function(Z){var $=Z.$,T=Z.T,AU=!!D.au,A=AU?'#e9cb62':'#f2b56b',V='#a684e6',S='#7cd6f0',PK='#e08bc6',DAY=864e5;
function ts(d){return Date.parse(d+'T00:00Z')}
function day(t){var d=new Date(t);return Z.zh?d.getUTCFullYear()+' 年 '+(d.getUTCMonth()+1)+' 月 '+d.getUTCDate()+' 日':d.toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})}
/* cold sky, violet, hot amber: v from 0 to 100 */
function heat(v){var a=v<50?[79,168,204]:[143,116,210],b=v<50?[143,116,210]:[242,165,80],t=(v<50?v:v-50)/50;return 'rgb('+a.map(function(q,i){return Math.round(Z.mix(q,b[i],t))}).join(',')+')'}
/* One time or number axis, any number of lines. o: {x:[numbers], num (x is not a date), xt(v), s:[{n,c,y,fill,w,dash}], bars, log, f(v), lo, hi, marks:[[y,label]], tip(i), end, dy (moves the whole plot down)} */
function plot(o,w,h,lt){var big=w>700,ML=o.end===false?big?48:36:0,MR=o.end===false?8:big?74:56,P=[];o.s.forEach(function(s){s.y.forEach(function(v){if(v!=null)P.push(v)})});
 var lo=o.lo!=null?o.lo:Math.min.apply(0,P),hi=o.hi!=null?o.hi:Math.max.apply(0,P),L=o.log?Math.log:function(v){return v},pad=o.lo!=null?0:(L(hi)-L(lo))*.05,l=L(lo)-pad,u=L(hi)+(o.hi!=null?0:(L(hi)-L(lo))*.06),
  x0=o.x[0],x1=o.x[o.x.length-1],X=function(v){return ML+2+(v-x0)/(x1-x0||1)*(w-MR-ML-2)},dy=o.dy||0,Y=function(v){return dy+10+(u-L(v))/(u-l)*(h-36)},grid=lt?'#cbc6e8':'#20234a',H='',tk=[],k,st;
 if(o.log){for(k=-1;k<7;k++)[1,2,5].forEach(function(m){tk.push(m*Math.pow(10,k))});tk=tk.filter(function(v){return L(v)>l&&L(v)<u});if(tk.length>7)tk=tk.filter(function(v){return /^1/.test(String(v))||/^0\.0*1/.test(String(v))})}
 else{st=Math.pow(10,Math.floor(Math.log((hi-lo)/4)/Math.LN10));st=[1,2,2.5,5,10].map(function(m){return m*st}).filter(function(q){return (hi-lo)/q<=5})[0];for(k=Math.ceil(l/st)*st;k<=u;k+=st)tk.push(+k.toFixed(6))}
 var ends=o.end===false?[]:o.s.filter(function(s){return s.last!==false}).map(function(s){var i=s.y.length-1;while(i>0&&s.y[i]==null)i--;return {y:Y(s.y[i]),x:X(o.x[i]),v:s.y[i],c:s.c}});
 tk.forEach(function(v){var y=Y(v);H+='<line x1="'+ML+'" x2="'+(w-MR)+'" y1="'+y.toFixed(1)+'" y2="'+y.toFixed(1)+'" stroke="'+grid+'"/>';if(o.end===false)H+='<text x="'+(ML-8)+'" y="'+(y+4).toFixed(1)+'" text-anchor="end">'+o.f(v)+'</text>';else if(!ends.some(function(e){return Math.abs(e.y-y)<15}))H+='<text x="'+(w-MR+8)+'" y="'+(y+4).toFixed(1)+'">'+o.f(v)+'</text>'});
 if(o.num)o.num.forEach(function(v){if(v<=x1)H+='<text x="'+X(v)+'" y="'+(h-4+dy)+'" text-anchor="'+(v===x0?'start':'middle')+'">'+o.xt(v)+'</text>'});
 else{var a=new Date(x0),span=(x1-x0)/DAY,px=-99,m=new Date(Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1));for(;+m<x1;m=new Date(Date.UTC(m.getUTCFullYear(),m.getUTCMonth()+1,1))){if(span>900&&m.getUTCMonth())continue;var x=X(+m);if(x-px<(big?66:50)||x>w-MR-16||x<14)continue;px=x;H+='<text x="'+x.toFixed(1)+'" y="'+(h-4+dy)+'" text-anchor="middle">'+(span>900?m.getUTCFullYear():(m.getUTCMonth()?'':m.getUTCFullYear()+T(' 年 ',' '))+T((m.getUTCMonth()+1)+' 月',m.toLocaleDateString('en-US',{month:'short',timeZone:'UTC'})))+'</text>'}}
 (o.marks||[]).forEach(function(q){H+='<line x1="0" x2="'+(w-MR)+'" y1="'+Y(q[0])+'" y2="'+Y(q[0])+'" stroke="'+(lt?'#6b6d98':'#8487b3')+'" stroke-dasharray="4 4"/><text x="'+(w-MR-4)+'" y="'+(Y(q[0])-6)+'" text-anchor="end">'+q[1]+'</text>'});
 o.s.forEach(function(s,j){var d='',z=0,a=null,b;if(s.bars){var bw=Math.max(1,(w-MR-ML)/s.y.length-(w/s.y.length>5?1.5:.4));s.y.forEach(function(v,i){if(v!=null)H+='<rect x="'+(X(o.x[i])-bw/2).toFixed(1)+'" y="'+Y(v).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+Math.max(.5,Y(Math.max(lo,0))-Y(v)).toFixed(1)+'" fill="'+(s.cf?s.cf(v):s.c)+'"/>'});return}
  s.y.forEach(function(v,i){if(v==null){z=0;return}if(a==null)a=i;b=i;d+=(z?'L':'M')+X(o.x[i]).toFixed(1)+' '+Y(v).toFixed(1);z=1});
  if(s.fill)H+='<path d="'+d+'L'+X(o.x[b]).toFixed(1)+' '+Y(s.base!=null?s.base:o.log?Math.exp(l):l).toFixed(1)+'L'+X(o.x[a]).toFixed(1)+' '+Y(s.base!=null?s.base:o.log?Math.exp(l):l).toFixed(1)+'Z" fill="'+s.c+'" opacity="'+(lt?.22:.2)+'"/>';
  H+='<path d="'+d+'" fill="none" stroke="'+s.c+'" stroke-width="'+(s.w||2.2)+'" stroke-linejoin="round"'+(s.dash?' stroke-dasharray="5 4"':'')+'/>'});
 ends.sort(function(p,q){return p.y-q.y}).forEach(function(e,i){if(i&&e.y-ends[i-1].ty<15)e.ty=ends[i-1].ty+15;else e.ty=e.y;H+='<circle cx="'+e.x.toFixed(1)+'" cy="'+e.y.toFixed(1)+'" r="4" fill="'+e.c+'"/><text x="'+(w-MR+8)+'" y="'+(e.ty+4).toFixed(1)+'" style="fill:'+(lt?'#15162f':'#fff')+';font-weight:700">'+o.f(e.v)+'</text>'});
 return {html:H,X:X,Y:Y,l:ML,w:w-MR-ML}}
function live(el,get){var lt=!!el.closest('.light');function draw(){var o=get(),w=el.clientWidth,h=el.clientHeight,p=plot(o,w,h,lt);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html+'<g></g>';var g=el.lastChild,n=o.x.length;
  el.onpointermove=function(e){var q=(e.clientX-el.getBoundingClientRect().left),v=o.x[0]+(q-p.l-2)/(p.w-2)*(o.x[n-1]-o.x[0]),i=0,a=0,b=n-1;while(a<b){var m=a+b>>1;if(o.x[m]<v)a=m+1;else b=m}i=a&&v-o.x[a-1]<o.x[a]-v?a-1:a;var t=o.tip(i);if(!t){g.innerHTML='';Z.tip();return}
   g.innerHTML='<line x1="'+p.X(o.x[i])+'" x2="'+p.X(o.x[i])+'" y1="0" y2="'+(h-24)+'" stroke="'+(lt?'#6b6d98':'#8487b3')+'"/>'+o.s.map(function(s){return s.y[i]==null||s.bars?'':'<circle cx="'+p.X(o.x[i])+'" cy="'+p.Y(s.y[i])+'" r="4.5" fill="'+s.c+'" stroke="'+(lt?'#fff':'#0c0d20')+'"/>'}).join('');Z.tip(e,t)};
  el.onpointerleave=function(){g.innerHTML='';Z.tip()}}
 draw();redraw.push(draw);return draw}
var redraw=[],rw=innerWidth,rz;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){redraw.forEach(function(f){f()})},150)});
/* pictures: every heading marked data-s gets a button */
var SH={};function wire(){[].forEach.call(document.querySelectorAll('[data-s]'),function(h){var f=SH[h.dataset.s];if(!f)return;var b=Z.share(h.textContent.trim(),function(){return Object.assign({file:(AU?'zx-gold-':'zx-btc-')+h.dataset.s,title:h.textContent.trim()},f())});if(h.dataset.at)$(h.dataset.at).appendChild(b);else Z.row(h,b)})}
function pp(get,a,b){return function(w,wide){var h=wide?a||380:b||290;return {h:h,html:plot(get(),w,h).html,cls:'sp'}}}
/* a table of percentages as a picture; full: the value with the deepest colour, dp: decimals */
function grid(cols,rows,full,dp){return function(pw,wide){var t=ZShare.text,q=ZShare.rect,L=wide?150:rows.some(function(r){return r[0].length>6})?78:52,cw=(pw-L)/cols.length,ch=wide?34:32,o='',ml=Math.max.apply(0,cols.map(function(c){return /[^\x00-\x7f]/.test(c)?c.length*1.7:c.length})),fs=wide?13:Math.min(12,cw/4.6);
   cols.forEach(function(c,i){o+=t(L+(i+.5)*cw,11,c,Math.min(wide?12:10.5,cw/(ml*.62)),500,'#b3b6da','middle')});
   rows.forEach(function(r,j){var y=20+j*ch;o+=t(0,y+ch/2+4,r[0],wide?14:12.5,700,'#f0f1ff');r[1].forEach(function(v,i){o+=q(L+i*cw+1.2,y+1.2,cw-2.4,ch-2.4,v==null?'#20234a':Z.tone(v,full),2)+t(L+(i+.5)*cw,y+ch/2+4.5,v==null?'—':Z.pc(v,dp!=null?dp:Math.abs(v)>=9.95&&cols.length>8?0:1),fs,600,'#fff','middle')})});return {h:20+rows.length*ch,html:o}}}
function leg(o){return o.s.length>1?o.s.map(function(s){return [s.n,s.c]}):null}
function lgd(el,o){el.innerHTML=o.s.map(function(s){return '<span><i style="background:'+s.c+'"></i>'+s.n+'</span>'}).join('')}

/* ---------------- dashboard */
if($('fng')){(function(){var F=D.fng,f0=ts(F.first),last=F.v.length-1,now=F.v[last],rg=1;
 function word(v){return v<25?T('极度恐惧','Extreme fear'):v<45?T('恐惧','Fear'):v<56?T('中性','Neutral'):v<75?T('贪婪','Greed'):T('极度贪婪','Extreme greed')}
 function dial(){var s='',R=118,cx=150,cy=140,q=function(a,r){return (cx-Math.cos(a)*r).toFixed(1)+' '+(cy-Math.sin(a)*r).toFixed(1)};for(var i=0;i<50;i++){var a=i/50*Math.PI+.012,b=(i+1)/50*Math.PI-.012;s+='<path d="M'+q(a,R)+'A'+R+' '+R+' 0 0 1 '+q(b,R)+'" fill="none" stroke="'+heat(i*2+1)+'" stroke-width="22" opacity="'+(i*2<now?1:.25)+'"/>'}
  var n=now/100*Math.PI;return s+'<circle cx="'+q(n,R).split(' ')[0]+'" cy="'+q(n,R).split(' ')[1]+'" r="9" fill="#fff"/><text class="v" x="150" y="122" text-anchor="middle">'+now+'</text><text class="w" x="150" y="150" text-anchor="middle">'+word(now)+'</text>'}
 $('gz').innerHTML=dial();
 var o=function(){var k=rg===9?last:rg*365,st=rg===9?7:rg>1?3:1,x=[],y=[];for(var i=last-k;i<=last;i+=st){if(i<0)continue;var a=F.v.slice(Math.max(0,i-st+1),i+1).filter(function(v){return v!=null});x.push(f0+i*DAY);y.push(a.length?a.reduce(function(p,q){return p+q},0)/a.length:null)}
  return {x:x,lo:0,hi:100,end:false,f:function(v){return v},s:[{n:T('恐惧贪婪指数','Fear and Greed'),c:V,y:y,bars:1,cf:heat}],tip:function(i){return y[i]==null?'':day(x[i])+'<br><b>'+Math.round(y[i])+'</b> '+word(y[i])}}};
 var dr=live($('fng'),o);Z.seg($('fr'),function(v){rg=+v;dr()});
 SH.fng=function(){return {num:[String(now),word(now),heat(now),day(f0+last*DAY)],sub:$('fsay').textContent,plot:pp(o)}}})();

(function(){var C=D.cyc,co=[S,V,A],xs=[],o;for(var i=0;i<=1460;i+=4)xs.push(i);
 o={x:xs,num:[0,365,730,1095,1460],xt:function(v){return v?T('第 '+v/365+' 年','Year '+v/365):T('减半日','Halving')},log:1,f:function(v){return v>=10?Math.round(v)+'×':v>=1?+v.toFixed(1)+'×':v.toFixed(2)+'×'},marks:[[1,T('减半当天的价格','Price on halving day')]],
  s:C.map(function(c,j){var m={};c.pts.forEach(function(p){m[Math.round(p[0]/4)]=p[1]});return {n:c.h.slice(0,4),c:co[j],w:j===C.length-1?3.2:2,y:xs.map(function(x,i){return x>c.pts[c.pts.length-1][0]?null:m[i]!=null?m[i]:m[i-1]!=null?m[i-1]:null})}}),
  tip:function(i){return T('减半后第 '+xs[i]+' 天','Day '+xs[i])+o.s.map(function(s){return s.y[i]==null?'':'<br><b>'+o.f(s.y[i])+'</b> '+s.n}).join('')}};
 live($('cyc'),function(){return o});SH.cyc=function(){return {legend:leg(o),sub:T('把每次减半当天的价格记为 1 倍，看之后四年','Each line starts at 1x on halving day and runs four years'),plot:pp(function(){return o},420,310)}}})()}

/* ---------------- both dashboards */
if($('ddc')){
(function(){var x=D.dd[0].map(ts),y=D.dd[1],o={x:x,lo:D.ddlo||-90,hi:0,f:function(v){return v?'−'+Math.abs(Math.round(v))+'%':'0'},s:[{n:'',c:A,y:y,fill:1,base:0,w:1.8}],tip:function(i){return day(x[i])+'<br>'+T('比前高低 ','Below the last high by ')+'<b>'+Math.abs(y[i]).toFixed(1)+'%</b>'}};
 live($('ddc'),function(){return o});SH.dd=function(){return {num:[Z.pc(y[y.length-1],1),T('离历史高点','from the record'),'#b3b6da',day(x[x.length-1])],plot:pp(function(){return o})}}})();

if(D.hash)(function(){var x=D.hash.map(function(r){return ts(r[0])}),y=D.hash.map(function(r){return r[1]}),o={x:x,lo:0,f:function(v){return Z.fmt(v,0)},s:[{n:'EH/s',c:A,y:y,fill:1}],tip:function(i){return day(x[i])+'<br><b>'+Z.fmt(y[i],0)+'</b> EH/s'}};
 live($('hsh'),function(){return o});SH.net=function(){return {num:[Z.fmt(y[y.length-1],0),'EH/s','#b3b6da',day(x[x.length-1])+T('，7 日平均',', 7-day average')],plot:pp(function(){return o})}}})();

SH.mon=function(){return {sub:$('msay').textContent,plot:function(w,wide){var t=ZShare.text,r=ZShare.rect,M=D.mon,L=wide?46:30,Y=wide?70:0,cw=(w-L-Y)/12,ch=wide?28:26,o='';
  for(var m=0;m<12;m++)o+=t(L+(m+.5)*cw,11,T((m+1)+(wide?' 月':''),'JFMAMJJASOND'[m]),wide?11.5:10,500,'#8f92bd','middle');if(wide)o+=t(w-Y/2+2,11,T('全年','Year'),11.5,500,'#8f92bd','middle');
  M.forEach(function(q,i){var y=18+i*ch;o+=t(0,y+ch/2+3.5,wide?q[0]:"'"+String(q[0]).slice(2),wide?13:11,700,'#f0f1ff');q[1].forEach(function(v,m){if(v==null)return;o+=r(L+m*cw+1,y+1,cw-2,ch-2,Z.tone(v,D.mf||30),2)+t(L+(m+.5)*cw,y+ch/2+4,D.md?Math.abs(v)>=9.95||!wide&&Math.abs(v)>=9.5?Math.round(v):v.toFixed(1):Math.round(v),wide?12:10,600,'#fff','middle')});if(wide&&q[2]!=null)o+=r(w-Y+6,y+1,Y-6,ch-2,Z.tone(q[2],D.yf||100),2)+t(w-Y/2+3,y+ch/2+4,Z.pc(q[2],0),12,700,'#fff','middle')});
  return {h:18+M.length*ch,html:o}}}};
SH.vs=function(){return {plot:function(w,wide){var t=ZShare.text,r=ZShare.rect,Q=D.vs,L=wide?60:44,cw=(w-L)/Q.n.length,ch=wide?28:30,o='';Q.n.forEach(function(n,i){o+=t(L+(i+.5)*cw,12,n,Math.min(13,cw/(n.length*(/[^\x00-\x7f]/.test(n)?1.02:.6))),700,'#f0f1ff','middle')});
  Q.y.forEach(function(y,j){o+=t(0,20+j*ch+ch/2+4,y[0],13,700,'#f0f1ff');y[1].forEach(function(v,i){if(v!=null)o+=r(L+i*cw+1.5,20+j*ch+1.5,cw-3,ch-3,Z.tone(v,Q.f||60),2)+t(L+(i+.5)*cw,20+j*ch+ch/2+4.5,Z.pc(v,1),13,600,'#fff','middle')})});return {h:20+Q.y.length*ch,html:o}}}};
SH.hold=function(){return {sub:$('hsay').textContent,plot:function(w,wide){return ZShare.rows(w,D.hold.map(function(h){return {n:T('拿 ','Held ')+h[0],s:T('结果中位数 ','Median ')+h[2],v:h[1]/100,t:h[1].toFixed(0)+'%',c:A}}),wide,{val:80,lab:260})}}};
SH.dca=function(){return {sub:$('dsay').textContent,plot:function(w,wide){var R=[];D.dca.forEach(function(x){R.push({head:x[0]});x[1].forEach(function(m,i){R.push({n:(D.dcn||D.vs.n)[i],v:m/D.dcam,t:m.toFixed(2)+'×',c:(AU?[A,'#b9bddf',S]:[A,'#e6d27a',S])[i]})})});return ZShare.rows(w,R,wide,{val:80,lab:120})}}}}

/* ---------------- gold: real yields, the silver ratio, a share among stocks */
if($('rg')){(function(){var R=D.real,x=R[0].map(ts),big=function(v){return '$'+Z.fmt(v,0)},pc=function(v){return (v<0?'−':'')+Math.abs(v).toFixed(1)+'%'},tip=function(i){return day(x[i])+'<br>'+T('金价 ','Gold ')+'<b>'+big(R[1][i])+'</b><br>'+T('实际利率 ','Real yield ')+'<b>'+(R[2][i]<0?'−':'')+Math.abs(R[2][i]).toFixed(2)+'%</b>'},
 a={x:x,log:1,f:big,s:[{n:T('金价','Gold'),c:A,y:R[1],fill:1}],tip:tip},b={x:x,f:pc,marks:[[0,'']],s:[{n:T('实际利率','Real yield'),c:S,y:R[2]}],tip:tip};
 live($('rg'),function(){return a});live($('rt'),function(){return b});
 SH.real=function(){return {sub:$('rsay').textContent,legend:[[T('金价，美元/盎司','Gold, $ an ounce'),A],[T('美国 10 年期实际利率','US 10-year real yield'),S]],plot:function(w,wide){var h=wide?240:190,k=wide?160:130;return {h:h+k+8,html:plot(a,w,h).html+plot(Object.assign({dy:h+8},b),w,k).html,cls:'sp'}}}};
 var q=D.ratio[0].map(ts),y=D.ratio[1],o={x:q,f:function(v){return v.toFixed(0)},marks:[[D.med,T('中位数 ','Median ')+D.med.toFixed(0)]],s:[{n:'',c:A,y:y,fill:1,w:1.8}],tip:function(i){return day(q[i])+'<br>'+T('金银比 ','Ratio ')+'<b>'+y[i].toFixed(1)+'</b>'}};
 live($('rat'),function(){return o});SH.ratio=function(){return {sub:$('qsay').textContent,plot:pp(function(){return o})}};
 SH.mix=function(){return {sub:$('xsay').textContent,plot:function(w,wide){var R=D.mix,m=Math.max.apply(0,R.map(function(r){return -r[2]}));return ZShare.rows(w,R.map(function(r){return {n:r[0],s:T('年化收益 ','A year ')+Z.pc(r[1],1),v:-r[2]/m,t:Z.pc(r[2],0),c:A}}),wide,{val:80,lab:260})}}}})()}

/* ---------------- funds */
if($('tmap')){(function(){var R=D.funds,el=$('tmap'),col=['#8a5fd6','#4a5fb8','#a0568f','#2f7f9c','#6b52b0','#4b6a9a','#7d4f86','#3c6d80'];
 function len(s){return s.length+(s.match(/[^\x00-\x7f]/g)||[]).length*.45}function fits(t,q){return q[3]>len(t.n)*6.5+10&&q[4]>17}function hue(t,i){return t.c||(i<8?col[i]:'#3d4178')}function put(w,h){return Z.squares(R.slice().sort(function(a,b){return b.v-a.v}),0,0,w,h)}
 function draw(){el.innerHTML=put(el.clientWidth,el.clientHeight).map(function(q,i){var t=q[0],f=Math.max(9,Math.min(46,Math.sqrt(q[3]*q[4])/5,(q[3]-14)/len(t.n)/.72));return '<div data-i="'+i+'" style="left:'+(q[1]+1)+'px;top:'+(q[2]+1)+'px;width:'+(q[3]-2)+'px;height:'+(q[4]-2)+'px;background:'+hue(t,i)+';--f:'+f+'px'+(q[3]<70||q[4]<52?';padding:4px 6px':'')+'">'+(fits(t,q)?'<b>'+t.n+'</b>':'')+(q[3]>136&&q[4]>66?'<span class="n">'+t.a+T('，占 ',', ')+t.p+'</span>':'')+'</div>'}).join('');
  [].forEach.call(el.children,function(c,i){var t=put(10,10)[i][0];c.onpointermove=function(e){Z.tip(e,'<b>'+t.n+'</b> '+t.l+'<br>'+t.a+T('，占 ',', ')+t.p)};c.onpointerleave=function(){Z.tip()}})}
 draw();redraw.push(draw);
 SH.funds=function(){return {legend:D.flg||null,num:[D.aum,'','#b3b6da',D.aumn],plot:function(w,wide){var h=wide?400:380;return {h:h,html:put(w,h).map(function(q,i){var t=q[0],f=Math.max(8,Math.min(34,Math.sqrt(q[3]*q[4])/5,q[3]/len(t.n)/.72));return ZShare.rect(q[1]+1,q[2]+1,q[3]-2,q[4]-2,hue(t,i),2)+(q[4]>14&&q[3]>len(t.n)*5.8+4?ZShare.text(q[1]+q[3]/2,q[2]+q[4]/2+(q[3]>84&&q[4]>54?0:f*.35),t.n,f.toFixed(1),700,'#fff','middle'):'')+(q[3]>84&&q[4]>54?ZShare.text(q[1]+q[3]/2,q[2]+q[4]/2+f*.5+8,t.a+' · '+t.p,12,500,'#fff','middle'):'')}).join('')}}}};
 if($('vol'))(function(){var x=D.vol[0].map(ts),y=D.vol[1],o={x:x,lo:0,f:D.zh?function(v){return Math.round(v*10)+' 亿'}:function(v){return '$'+(+v.toFixed(1))+'B'},end:false,s:[{n:'',c:A,y:y,bars:1}],tip:function(i){return T(day(x[i])+' 那周，平均每天','Week of '+day(x[i])+', a day')+'<br><b>'+T((y[i]*10).toFixed(1)+' 亿美元','$'+y[i].toFixed(2)+'B')+'</b>'}};
 live($('vol'),function(){return o});SH.vol=function(){return {plot:pp(function(){return o})}}})();
 var P=D.perf,px=P.d.map(ts),co=P.c||{'BTC-USD':A,IBIT:S,GBTC:V,MSTR:PK,COIN:'#b9bddf'},q=function(){return {x:px,log:1,f:function(v){return Z.fmt(v,0)},marks:[],s:P.s.map(function(k){return {n:P.n[k],c:co[k],y:P.v[k],w:k===P.s[0]?3:1.8}}),tip:function(i){return day(px[i])+P.s.map(function(k){return P.v[k][i]==null?'':'<br><b>'+Z.fmt(P.v[k][i],0)+'</b> '+P.n[k]}).join('')}}};
 lgd($('plg'),q());live($('perf'),q);SH.perf=function(){var f=function(){var o=q();if(P.cd)o.s.forEach(function(s,i){s.c=P.cd[P.s[i]]});return o};return {sub:$('psay').textContent,legend:leg(f()),plot:pp(f,400,310)}}
 function fee(L,m){return {plot:function(w,wide){return ZShare.rows(w,L.map(function(f){return {n:f[0],s:f[3],v:f[1]/m,t:f[2],c:AU?A:V}}),wide,{val:90,lab:250})}}}
 SH.fee=function(){return fee(D.fees,D.feem)};SH.feec=function(){return fee(D.feec,D.feecm)};
 if(D.firms)SH.firms=function(){return {plot:function(w,wide){return ZShare.rows(w,D.firms.slice(0,wide?12:15).map(function(f){return {n:f[0],v:Math.max(.004,f[1]/D.firms[0][1]),t:Z.fmt(f[1],0),c:A}}),wide,{val:110,lab:260})}}}})()}

/* ---------------- exchanges */
if($('xl')){(function(){var R=D.rows,kind='a',per='d',all=false,open=false,HL='hyperliquid',N0=20,
 KN={a:T('合约加现货','perpetuals and spot'),p:T('合约','perpetuals'),s:T('现货','spot')},PN={d:T('过去 24 小时','Past 24 hours'),w:T('近 7 天日均','Daily average, 7 days'),m:T('近 30 天日均','Daily average, 30 days'),y:T('近一年日均','Daily average, 1 year')};
 function usd(m,s){return Z.zh?(m>=1e4?Z.fmt(m/100,0)+' 亿':m>=100?(m/100).toFixed(1)+' 亿':Z.fmt(m*100,0)+' 万'):(m>=1e5?'$'+Z.fmt(m/1e3,0)+'B':m>=1e3?'$'+(m/1e3).toFixed(1)+'B':'$'+Z.fmt(m,0)+'M')}
 function list(){return R.filter(function(r){return all||r.m}).map(function(r){var v=r.v[per]||[null,null],p=kind==='s'?0:v[0]||0,s=kind==='p'?0:v[1]||0;return {k:r.k,n:r.n,l:r.l,x:r.x,p:p,s:s,t:p+s,oi:r.oi,tv:r.oi&&r.v.d[0]?r.v.d[0]/r.oi:null}}).filter(function(r){return r.t>0}).sort(function(a,b){return b.t-a.t})}
 function times(a){return a<.01?'&lt;0.01×':a>=10?Z.fmt(a,0)+'×':a>=.1?a.toFixed(1)+'×':a.toFixed(2)+'×'}
 function pic(r){return r.l?'<img src="/assets/ex/'+r.k+'.webp?v='+r.l+'" data-k="'+r.k+'" alt="" width="24" height="24">':'<s></s>'}
 /* a logo in a shared picture, taken from the one on the page */
 function stamp(k,x,y,z){return '<image data-from="img[data-k=&quot;'+k+'&quot;]" x="'+x+'" y="'+y+'" width="'+z+'" height="'+z+'" rx="'+(z*.24).toFixed(1)+'"/>'}
 function row(r,i,mx,h){var me=r.k===HL,tm=h?times(r.t/h):'—',tv=r.tv==null?'—':r.tv>=100?'>100×':r.tv.toFixed(1)+'×';
  return '<div class="'+(me?'me':'')+'"><span class="k n">'+(i+1)+'</span><span class="nm">'+pic(r)+r.n+(r.x?'<em class="tg">'+T('链上','On-chain')+'</em>':'')+'</span><span class="br">'+(r.p?'<i style="width:'+(r.p/mx*100).toFixed(2)+'%"></i>':'')+(r.s?'<u style="width:'+(r.s/mx*100).toFixed(2)+'%"></u>':'')+'</span><b class="t n">'+usd(r.t)+'</b><span class="n">'+(me?T('基准','base'):tm)+'</span><span class="n">'+(r.oi?usd(r.oi):'—')+'</span><span class="n'+(r.tv>8?' hot':'')+'">'+tv+'</span><span class="m">'+(me?'':T('是 Hyperliquid 的 ','Hyperliquid × ')+tm.replace('×',T(' 倍','')))+(r.oi?(me?'':T('，',', '))+T('未平仓 ','open interest ')+usd(r.oi):'')+'</span></div>'}
 function say(L){var i=L.map(function(r){return r.k}).indexOf(HL),a=L[0],h=L[i];if(i<0)return '';return PN[per]+T('，','. ')+a.n+T(' 以 '+usd(a.t)+'美元排第一。Hyperliquid 是 '+usd(h.t)+'美元，排第 '+(i+1)+'，相当于 '+a.n+' 的 '+(h.t/a.t*100).toFixed(0)+'%。',' leads with '+usd(a.t)+'. Hyperliquid did '+usd(h.t)+', no. '+(i+1)+', or '+(h.t/a.t*100).toFixed(0)+'% of '+a.n+'.')}
 function draw(){var L=list(),mx=L.length?L[0].t:1,i=L.map(function(r){return r.k}).indexOf(HL),h=i<0?0:L[i].t,n=open?L.length:Math.min(N0,L.length),H='<div class="h"><span></span><span>'+T('交易所','Exchange')+'</span><span></span><span>'+T('成交额','Volume')+'</span><span>'+T('是 Hyperliquid 的','× Hyperliquid')+'</span><span>'+T('合约未平仓','Open interest')+'</span><span>'+T('成交/未平仓','Volume / OI')+'</span></div>';
  for(var j=0;j<n;j++)H+=row(L[j],j,mx,h);if(i>=n)H+='<div class="gap">···</div>'+row(L[i],i,mx,h);$('xl').innerHTML=H;$('st').textContent=say(L);
  $('rk').textContent=i<0?'—':T('第 '+(i+1)+' 名','No. '+(i+1));$('rn').textContent=T('Hyperliquid，'+L.length+' 家里','Hyperliquid, of '+L.length);
  $('mo').hidden=L.length<=N0;$('mo').textContent=open?T('收起','Show fewer'):T('展开全部 '+L.length+' 家','Show all '+L.length);$('xg').style.visibility=kind==='a'?'':'hidden'}
 Z.seg($('kd'),function(v){kind=v;draw()});Z.seg($('pd'),function(v){per=v;draw()});Z.seg($('sc'),function(v){all=!!+v;open=false;draw()});$('mo').onclick=function(){open=!open;draw()};draw();
 SH.rank=function(){var L=list(),i=L.map(function(r){return r.k}).indexOf(HL);return {title:T('交易所成交额排行：','Exchanges by volume: ')+KN[kind],sub:say(L),side:false,legend:kind==='a'?[[T('合约','Perpetuals'),V],[T('现货','Spot'),S]]:null,plot:function(w,wide){var t=ZShare.text,r=ZShare.rect,n=Math.min(wide?14:16,L.length),K=L.slice(0,n),o='',ch=wide?27:28,nw=wide?214:146,vw=wide?80:66;if(i>=n)K[n-1]=L[i];
   K.forEach(function(q,j){var y=j*ch,me=q.k===HL,k=(w-nw-vw)/L[0].t,ix=me?i:j;if(me)o+=r(-6,y,w+12,ch-2,'#4a3a3c',4);o+=t(16,y+ch/2+4,ix+1,11,400,me?A:'#8f92bd','end')+stamp(q.k,23,y+ch/2-9,18)+t(47,y+ch/2+4,q.n.length>15&&!wide?q.n.slice(0,14)+'…':q.n,13,700,me?A:'#f0f1ff')+r(nw,y+ch/2-7,q.p*k,12,V,2)+r(nw+q.p*k+(q.p&&q.s?1.5:0),y+ch/2-7,q.s*k,12,S,2)+t(w,y+ch/2+4,usd(q.t),13,700,me?A:'#f0f1ff','end')});return {h:n*ch,html:o}}}};
 /* Hyperliquid against one exchange, seven-day averages */
 var X=D.hist,f0=ts(D.first),vs='binance',md='r';function avg(a){return a.map(function(_,i){var q=a.slice(Math.max(0,i-6),i+1).filter(function(v){return v!=null});return q.length>=4?q.reduce(function(p,c){return p+c},0)/q.length:null})}
 var cache={};function ser(k){return cache[k]||(cache[k]=avg(X[k]))}function nm(k){return R.filter(function(r){return r.k===k})[0].n}
 var o=function(){var a=ser(HL),b=ser(vs),x=a.map(function(_,i){return f0+i*DAY});if(md==='r'){var y=a.map(function(v,i){return v!=null&&b[i]?v/b[i]*100:null});return {x:x,lo:0,f:function(v){return Math.round(v)+'%'},s:[{n:'Hyperliquid / '+nm(vs),c:'#b8690f',y:y,fill:1,w:2.6}],tip:function(i){return y[i]==null?'':day(x[i])+'<br>'+T('相当于 '+nm(vs)+' 的 ','Hyperliquid is ')+'<b>'+y[i].toFixed(1)+'%</b>'+T('',' of '+nm(vs))}}}
  return {x:x,log:1,f:function(v){return usd(v)},s:[{n:nm(vs),c:'#5a3fb0',y:b},{n:'Hyperliquid',c:'#b8690f',y:a,w:2.8}],tip:function(i){return day(x[i])+'<br><b>'+(a[i]==null?'—':usd(a[i]))+'</b> Hyperliquid<br><b>'+(b[i]==null?'—':usd(b[i]))+'</b> '+nm(vs)}}};
 function hsay(){var a=ser(HL),b=ser(vs),q=a.map(function(v,i){return v!=null&&b[i]?v/b[i]*100:null}).filter(function(v){return v!=null}),l=q.length-1,m=Math.max.apply(0,q);$('hs').textContent=T('七天平均，现在是 '+nm(vs)+' 的 '+q[l].toFixed(1)+'%，这段时间最高 '+m.toFixed(1)+'%，最低 '+Math.min.apply(0,q).toFixed(1)+'%。','On a seven-day average it is '+q[l].toFixed(1)+'% of '+nm(vs)+' now; the range over this period is '+Math.min.apply(0,q).toFixed(1)+'% to '+m.toFixed(1)+'%.')}
 var dr=live($('hv'),o);function go(){hsay();lgd($('hlg'),o());dr()}$('vs').onchange=function(){vs=this.value;go()};Z.seg($('hm'),function(v){md=v;go()});go();
 function bright(q){q.s.forEach(function(s){s.c=s.c==='#b8690f'?A:V});return q}
 SH.hist=function(){return {title:T('Hyperliquid 合约成交额，对比 ','Hyperliquid perpetuals against ')+nm(vs),sub:$('hs').textContent,legend:leg(bright(o())),plot:pp(function(){return bright(o())})}};
 SH.turn=function(){return {plot:function(w,wide){var o=ZShare.rows(w,D.turn.map(function(r){return {n:'\u2003\u2003'+r[0],v:Math.min(1,r[1]/D.turnm),t:r[1]>=100?'>100×':r[1].toFixed(1)+'×',c:r[2]?A:V}}),wide,{val:80,lab:214});D.turn.forEach(function(r,i){o.html+=stamp(r[3],0,wide?i*36+5:i*48-1,18)});return o}}}})()}

/* ---------------- arbitrage: spot plus a short perpetual (the same sums as run() in scripts/gen_arb.py) */
if($('at')){(function(){var Q=D.arb,C=Q.c,N=Q.n,f0=ts(Q.first),by={},mode='g',k='BTC',w=365,m=1,PL=Z.zh?'#c4213a':'#067a50',MN=Z.zh?'#067a50':'#c4213a';
 /* coins listed later have a shorter record: empty days go in front */
 C.forEach(function(c){by[c.k]=c;c.days=c.f.length;while(c.f.length<N){c.f.unshift(null);c.c.unshift(null)}});
 function has(c,d){return c.days>d}
 function num(i,d){var v=parseFloat($(i).value);return isFinite(v)&&v>=0?v:d}
 function fees(){return [2*num('af',Q.fees[0][0]),2*num('ap',Q.fees[0][1])]}
 function run(c,w,fee){var a=N-1-w,s=0,up=0,L=[-fee],be=fee>0?null:0,i;for(i=a+1;i<N;i++){s+=c.f[i]/1e4;up=Math.max(up,c.c[i]/c.c[a]-1);L.push(s-fee);if(s<fee)be=null;else if(be==null)be=i-a}
  return {fund:s,net:s-fee,g:s/w*365,y:(s-fee)/w*365,up:up,L:L,be:be,a:a,px:c.c[N-1]/c.c[a]-1}}
 function tot(){var f=fees();return f[0]+f[1]}
 function wn(){return Q.w.filter(function(q){return q[0]===w})[0][1]}
 function val(c,d){if(!has(c,d))return null;var r=run(c,d,tot());return mode==='g'?r.g:r.y}
 function pf(v){return +v.toFixed(3)+'%'}
 function how(){var f=fees();return T('现货一买一卖 '+pf(f[0])+'，合约一开一平 '+pf(f[1])+'，一共 '+pf(f[0]+f[1]),'spot in and out '+pf(f[0])+', perpetual in and out '+pf(f[1])+', '+pf(f[0]+f[1])+' in all')}
 function rank(){var star=0;[].forEach.call($('at').tBodies[0].rows,function(tr){var c=by[tr.dataset.k];Q.w.forEach(function(q,i){var v=val(c,q[0]),t=tr.cells[i+1],s=mode==='n'&&v!=null&&run(c,q[0],0).up>=.95;star|=s;t.textContent=v==null?'—':Z.pc(v,1)+(s?'*':'');t.style.background=v==null?'':Z.tone(v,15)})});
  $('ao').style.display=mode==='g'?'none':'';
  $('as').textContent=mode==='g'?T('资金费折成年化，还没扣手续费。点币种看明细。','Funding, annualised, before any fees. Tap a coin for the detail.'):T('资金费减去手续费，再折成年化。手续费：','Funding less fees, then annualised. Fees: ')+how()+T('。','.')+(star?T('* 期间涨幅接近或超过一倍，空单中途要补保证金。',' * The price about doubled or more along the way, so the short needed extra margin.'):'')}
 var cv=function(){var r=run(by[k],w,tot()),x=r.L.map(function(_,i){return f0+(r.a+i)*DAY}),a=Math.min.apply(0,r.L.concat(0)),b=Math.max.apply(0,r.L.concat(0)),g=(b-a)*.06;return {x:x,lo:a-g,hi:b+g,marks:[[0,'']],f:function(v){return Z.pc(v,b-a<1.2?2:Math.abs(v)<10?1:0)},s:[{n:by[k].n,c:'#5a3fb0',y:r.L,fill:1,base:0,w:2.6}],tip:function(i){return day(x[i])+'<br><b>'+Z.pc(r.L[i],2)+'</b>'}}};
 function money(v){return (v<0?'−':'+')+'$'+Z.fmt(Math.abs(v),Math.abs(v)<100?1:0)}
 function calc(){if(!has(by[k],w))w=365;[].forEach.call($('aw').children,function(b){var ok=has(by[k],+b.dataset.v);b.disabled=!ok;b.title=ok?'':T('上线时间不够长','Not listed that long');b.classList.toggle('on',+b.dataset.v===w)});
  var c=by[k],f=fees(),inn=num('ai',1e4),r=run(c,w,f[0]+f[1]),pos=inn/(1+m),u=pos/100;
  $('ar').textContent=money(r.net*u);$('ar').style.color=r.net<0?MN:PL;$('ay').textContent=T('扣费前年化 '+Z.pc(r.g,1)+'，扣费后年化 '+Z.pc(r.y,1),'Annualised '+Z.pc(r.g,1)+' before fees, '+Z.pc(r.y,1)+' after');
  var R=[[T('资金费','Funding'),r.fund],[T('现货一买一卖','Spot, in and out'),-f[0]],[T('合约一开一平','Short, in and out'),-f[1]],[T('净赚','Net'),r.net]],mx=Math.max.apply(0,R.map(function(q){return Math.abs(q[1])}))||1;
  $('wf').innerHTML=R.map(function(q){return '<div><span>'+q[0]+'</span><i><u style="'+(q[1]<0?'right:50%':'left:50%')+';width:'+Math.max(.6,Math.abs(q[1])/mx*50).toFixed(1)+'%;background:'+(q[1]<0?MN:PL)+'"></u></i><b>'+money(q[1]*u)+'<small>'+Z.pc(q[1],2)+'</small></b></div>'}).join('');
  $('an').innerHTML=T('现货和空单各 $'+Z.fmt(pos,0)+'，保证金 $'+Z.fmt(pos*m,0)+'，摊到总资金年化 '+Z.pc(r.y/(1+m),1)+'。','$'+Z.fmt(pos,0)+' of the coin against a short of the same size, with $'+Z.fmt(pos*m,0)+' of margin: '+Z.pc(r.y/(1+m),1)+' a year on all the money in. ')
   +(r.be==null?T('这段时间没赚回手续费','Fees were not earned back')+(r.g>0?T('，按这个费率要拿约 '+Math.ceil((f[0]+f[1])/(r.g/365))+' 天。','; at this rate that takes about '+Math.ceil((f[0]+f[1])/(r.g/365))+' days. '):T('。','. ')):T('拿到第 '+r.be+' 天回本。','Break-even on day '+r.be+'. '))
   +T('价格从头到尾'+(r.px<0?'跌':'涨')+'了 '+Math.abs(r.px*100).toFixed(0)+'%，现货和空单互相抵消。','The price moved '+Z.pc(r.px*100,0)+', which the two sides cancel out. ')
   +(r.up>=m*.95?'<b>'+T('但中途最多涨了 '+Z.pc(r.up*100,0)+'，超过保证金，不补钱空单会被强平。','But it rose as much as '+Z.pc(r.up*100,0)+' on the way, more than the margin: without a top-up the short is liquidated.')+'</b>':'');
  [].forEach.call($('at').tBodies[0].rows,function(t){t.classList.toggle('on',t.dataset.k===k)});dr()}
 var dr=live($('acv'),cv);
 Z.seg($('am'),function(v){mode=v;rank()});Z.seg($('ao'),function(v){$('af').value=Q.fees[v][0];$('ap').value=Q.fees[v][1];calc();rank()});Z.seg($('aw'),function(v){w=+v;calc()});Z.seg($('ag'),function(v){m=+v;calc()});$('ac').onchange=function(){k=this.value;calc()};$('ai').oninput=calc;
 $('af').oninput=$('ap').oninput=function(){[].forEach.call($('ao').children,function(b,i){b.classList.toggle('on',num('af',-1)===Q.fees[i][0]&&num('ap',-1)===Q.fees[i][1])});calc();rank()};
 [].forEach.call($('at').tBodies[0].rows,function(t){t.tabIndex=0;t.onclick=function(){k=t.dataset.k;$('ac').value=k;calc();$('calc').scrollIntoView({behavior:Z.still?'auto':'smooth'})};t.onkeydown=function(e){if(e.key==='Enter')t.onclick()}});
 calc();rank();
 /* pictures */
 SH.arank=function(){return {title:mode==='g'?T('资金费套利年化（扣费前）','Funding arbitrage, annualised before fees'):T('资金费套利年化（扣费后）','Funding arbitrage, annualised after fees'),sub:T('买现货，做空等量永续合约，截至 ','Buy the coin, short its perpetual, to ')+day(f0+(N-1)*DAY)+(mode==='g'?'':T('。',': ')+how()),plot:grid(Q.w.map(function(q){return q[1]}),C.map(function(c){return [c.k,Q.w.map(function(q){return val(c,q[0])})]}),15)}};
 SH.acalc=function(){var f=fees(),r=run(by[k],w,f[0]+f[1]);return {title:by[k].n+T(' 资金费套利，',' funding arbitrage, ')+wn(),num:[Z.pc(r.y,1),T('扣费后年化','a year after fees'),'#b3b6da',T('扣费前 ','Before fees ')+Z.pc(r.g,1)],sub:T('这段时间资金费 ','Funding ')+Z.pc(r.fund,2)+T('，手续费 ',', fees ')+Z.pc(-f[0]-f[1],2)+T('，净赚 ',', net ')+Z.pc(r.net,2),plot:pp(function(){var o=cv();o.s[0].c=V;return o})}};
 SH.amon=function(){return {sub:$('ams').textContent,plot:grid(Q.m[0].map(function(s){return innerWidth&&s.replace(' 月','')}),C.map(function(c){return [c.k,Q.m[1][c.k]]}),15)}};
 SH.aven=function(){return {title:T('各交易所现在的资金费年化','Funding by exchange right now, annualised'),sub:$('avs').textContent,plot:grid(Q.v[0],Object.keys(Q.v[1]).map(function(v){return [v,Q.v[0].map(function(c){var x=Q.v[1][v][c];return x==null?null:x})]}),15)}};
 SH.adat=function(){var mx=Math.max.apply(0,Q.d.map(function(d){return d.y})),o=[];['BTC','ETH'].forEach(function(c){var L=Q.d.filter(function(d){return d.c===c}).sort(function(a,b){return b.y-a.y}).slice(0,5);if(!L.length)return;o.push({head:by[c].n});L.forEach(function(d){o.push({n:d.v+T('，',', ')+d.l,v:Math.max(0,d.y/mx),t:Z.pc(d.y,1),c:c==='BTC'?A:S})})});
  return {title:T('期现套利，持有到期的年化','Dated futures: annualised if held to expiry'),sub:T('买现货，做空到期合约，未扣手续费。每种列最高的五个','Buy spot, short the future, before fees. Five highest for each'),plot:function(pw,wide){return ZShare.rows(pw,o,wide,{val:90,lab:240})}}};
})()}

/* ---------------- across exchanges; the sums for the text are in scripts/gen_cross.py */
if($('cxm')){(function(){var Q=D.cross,k='BTC',av=0,net=0,PD=Z.zh?'#ff6b81':'#3ecf9b',ND=Z.zh?'#3ecf9b':'#ff6b81',PL=Z.zh?'#c4213a':'#067a50',ML=Z.zh?'#067a50':'#c4213a',L='',S='';
 function num(i,d){var v=parseFloat($(i).value);return isFinite(v)&&v>=0?v:d}
 function fs(){return num('cxs',Q.fee[0])}function fp(){return num('cxp',Q.fee[1])}
 function get(q){return av?Q.avg[k][q]:Q[q][k]}
 function ends(o){var v=Object.keys(o).sort(function(a,b){return o[a]-o[b]}),a=v[0],b=v[v.length-1];return {a:a,b:b,d:o[b]-o[a]}}
 function pf(v){return +v.toFixed(3)+'%'}
 function card(h,big,c,a,b){return '<div><small>'+h+'</small><b style="color:'+c+'">'+big+'</b><p>'+a+'</p><p>'+b+'</p></div>'}
 function cards(){var s=ends(get('s')),p=ends(get('p')),f=ends(get('f')),ns=s.d-2*fs(),np=p.d-4*fp(),be=4*fp()/(f.d/365);
  $('cx3').innerHTML=card(T('现货搬砖，做一次','Spot, one round'),Z.pc(ns,2),ns<0?ND:PD,T(s.a+' 买，'+s.b+' 卖。价差 '+s.d.toFixed(2)+'%，两笔手续费 '+pf(2*fs())+'。','Buy on '+s.a+', sell on '+s.b+'. Gap '+s.d.toFixed(2)+'%, two fees '+pf(2*fs())+'.'),ns<0?T('单边手续费低于 '+pf(s.d/2)+' 才不亏。','Breaks even only with fees under '+pf(s.d/2)+' a side.'):T('还没算滑点。','Before slippage.'))
   +card(T('合约价差，做一次','Perpetual prices, one round'),Z.pc(np,2),np<0?ND:PD,T(p.a+' 做多，'+p.b+' 做空。价差 '+p.d.toFixed(2)+'%，开平四笔手续费 '+pf(4*fp())+'。','Long on '+p.a+', short on '+p.b+'. Gap '+p.d.toFixed(2)+'%, four fees '+pf(4*fp())+'.'),np<0?T('单边手续费低于 '+pf(p.d/4)+' 才不亏。','Breaks even only with fees under '+pf(p.d/4)+' a side.'):T('还没算滑点。','Before slippage.'))
   +card(T('资金费率差，拿一年','Funding spread, held a year'),Z.pc(f.d-4*fp(),1),f.d<4*fp()?ND:PD,T(f.a+' 做多，'+f.b+' 做空。费率差年化 '+f.d.toFixed(1)+'%，开平四笔手续费 '+pf(4*fp())+'。','Long on '+f.a+', short on '+f.b+'. The spread is '+f.d.toFixed(1)+'% a year, four fees '+pf(4*fp())+'.'),T('约 '+Math.ceil(be)+' 天赚回手续费。前提是费率一直不变，实际每几小时变一次。','Fees come back in about '+Math.ceil(be)+' days, if rates hold. They reset every few hours.'))}
 function cell(b,s){var o=get('s');return b===s||o[b]==null||o[s]==null?null:((1+o[s]/100)/(1+o[b]/100)-1)*100-(net?2*fs():0)}
 function say(){var s=ends(get('s'));return net?T('扣掉买卖两笔手续费 '+pf(2*fs())+' 之后。','After two fees, '+pf(2*fs())+'. ')+(s.d>2*fs()?T('最好的是 '+s.a+' 买、'+s.b+' 卖。','Best: buy on '+s.a+', sell on '+s.b+'.'):T('每一对都是亏的。','Every pair loses.')):T('行是买入的交易所，列是卖出的。最大的是 '+s.a+' 买、'+s.b+' 卖，差 '+s.d.toFixed(2)+'%。','Rows buy, columns sell. Widest: buy on '+s.a+', sell on '+s.b+', '+s.d.toFixed(2)+'%.')}
 function mat(){$('cxms').textContent=say();[].forEach.call($('cxm').tBodies[0].rows,function(tr,i){Q.v.forEach(function(c,j){var v=cell(Q.v[i],c),t=tr.cells[j+1];t.textContent=v==null?i===j?'':'—':Z.pc(v,2);t.style.background=v==null?'':Z.tone(v,net?.3:.12);t.className=v==null?'na':''})})}
 function money(v){return (v<0?'−':'+')+'$'+Z.fmt(Math.abs(v),Math.abs(v)<100?1:0)}
 function res(){var f=get('f'),d=Math.max(1,num('cxd',30)),fe=4*fp(),a=-f[L]*d/365,b=f[S]*d/365;return {d:d,a:a,b:b,fe:fe,net:a+b-fe,y:(a+b-fe)/d*365,g:f[S]-f[L]}}
 function calc(){var r=res(),u=num('cxi',1e4)/100,f=get('f'),mx=Math.max.apply(0,Object.keys(f).map(function(v){return Math.abs(f[v])}))||1;
  $('cxl').value=L;$('cxh2').value=S;$('cxr').textContent=money(r.net*u);$('cxr').style.color=r.net<0?ML:PL;
  $('cxy').textContent=T('扣费前年化 '+Z.pc(r.g,1)+'，扣费后年化 '+Z.pc(r.y,1),'Annualised '+Z.pc(r.g,1)+' before fees, '+Z.pc(r.y,1)+' after');
  var R=[[T(L+' 做多',L+', long'),r.a],[T(S+' 做空',S+', short'),r.b],[T('四笔手续费','Four fees'),-r.fe],[T('净赚','Net'),r.net]],m=Math.max.apply(0,R.map(function(q){return Math.abs(q[1])}))||1;
  $('cxw').innerHTML=R.map(function(q){return '<div><span>'+q[0]+'</span><i><u style="'+(q[1]<0?'right:50%':'left:50%')+';width:'+Math.max(.6,Math.abs(q[1])/m*50).toFixed(1)+'%;background:'+(q[1]<0?ML:PL)+'"></u></i><b>'+money(q[1]*u)+'<small>'+Z.pc(q[1],2)+'</small></b></div>'}).join('');
  $('cxt').textContent=L===S?T('两边选了同一家，费率互相抵消。','Both sides are on the same exchange, so funding cancels out.'):r.g<=0?T('方向反了：'+S+' 的费率不比 '+L+' 高，拿着只会亏。','The wrong way round: '+S+' pays no more than '+L+', so holding it only loses.'):T('按现在的费率，约 '+Math.ceil(r.fe/(r.g/365))+' 天赚回手续费。年化按单边仓位算，两边都要另备保证金。','At these rates the fees come back in about '+Math.ceil(r.fe/(r.g/365))+' days. Yields are on one side of the position; both sides need margin.');
  $('cxf').innerHTML=Object.keys(f).sort(function(a,b){return f[b]-f[a]}).map(function(v){return '<button type="button" data-x="'+v+'"'+(v===S||v===L?' class="on"':'')+'><span>'+v+(v===S?'<small>'+T('做空','short')+'</small>':v===L?'<small>'+T('做多','long')+'</small>':'')+'</span><i><u style="width:'+Math.max(1,Math.abs(f[v])/mx*100).toFixed(1)+'%;background:'+(f[v]<0?ML:PL)+'"></u></i><b>'+Z.pc(f[v],1)+'</b></button>'}).join('')}
 function pick(){var f=ends(get('f'));L=f.a;S=f.b}
 function all(){cards();mat();calc()}
 $('cxf').onclick=function(e){var b=e.target.closest('button');if(!b)return;var v=b.dataset.x;if(v===L)L=S;S=v;calc()};
 $('cxl').onchange=function(){L=this.value;calc()};$('cxh2').onchange=function(){S=this.value;calc()};$('cxi').oninput=$('cxd').oninput=calc;$('cxs').oninput=$('cxp').oninput=all;
 Z.seg($('cxk'),function(v){k=v;pick();all()});Z.seg($('cxn'),function(v){net=v==='n';mat()});if($('cxa'))Z.seg($('cxa'),function(v){av=+v;pick();all()});
 pick();all();
 function when(f){return av?$('cxa').lastChild.textContent:f?Q.at:Q.past}
 SH.xmat=function(){return {title:Q.nm[k]+T('跨交易所价差（',' gaps between exchanges, ')+(net?T('扣费后','after fees'):T('扣费前','before fees'))+T('）',''),sub:(Z.zh?when()+'的中间值。':'Median, '+when()+'. ')+say(),plot:grid(Q.v,Q.v.map(function(b){return [b,Q.v.map(function(s){return cell(b,s)})]}),net?.3:.12,2)}};
 SH.xfun=function(){var r=res(),f=get('f'),mx=Math.max.apply(0,Object.keys(f).map(function(v){return Math.abs(f[v])}))||1;return {title:Q.nm[k]+T('资金费率差套利',' funding spread'),num:[Z.pc(r.g,1),T('费率差，年化','spread, a year'),'#b3b6da',when(1)],sub:T(L+' 做多，'+S+' 做空。拿 '+r.d+' 天，扣掉手续费年化 '+Z.pc(r.y,1),'Long on '+L+', short on '+S+'. Held '+r.d+' days: '+Z.pc(r.y,1)+' a year after fees'),
  plot:function(pw,wide){return ZShare.rows(pw,[{head:T('各家资金费，折成年化','Funding by exchange, annualised')}].concat(Object.keys(f).sort(function(a,b){return f[b]-f[a]}).map(function(v){return {n:v,v:Math.abs(f[v])/mx,t:Z.pc(f[v],1),c:f[v]<0?S_:v===S?A:V}})),wide,{val:90,lab:170})}}};
 var S_='#7cd6f0';
 if($('cxhv')){var x=Q.h.map(function(r){return r[0]*36e5}),o={x:x,f:function(v){return Z.pc(v,1)},marks:[[0,'']],s:[{n:Q.nm.BTC,c:A,y:Q.h.map(function(r){return r[1]})},{n:Q.nm.ETH,c:V,y:Q.h.map(function(r){return r[2]})}],tip:function(i){return day(x[i])+' '+new Date(x[i]).getUTCHours()+':00 UTC'+o.s.map(function(s){return '<br><b>'+Z.pc(s.y[i],2)+'</b> '+s.n}).join('')}},ys=o.s[0].y.concat(o.s[1].y);
  o.lo=Math.min(0,Math.min.apply(0,ys))-.1;o.hi=Math.max(0,Math.max.apply(0,ys))+.1;live($('cxhv'),function(){return o});lgd($('cxhl'),o);SH.xkor=function(){return {legend:leg(o),sub:T('Upbit 的价格比其他大交易所高多少','Upbit against the other large exchanges'),plot:pp(function(){return o})}}}
})()}

/* ---------------- what stablecoins earn; the rows come from scripts/gen_stable.py */
if($('syl')){(function(){var Q=D.stable,P=Q.p,w='1',g='',days=+($('syw').querySelector('.on').dataset.v),IN='#a684e6',RW='#f2b56b',C=[A,V,S,PK],on={},el=$('syl'),R={};
 [].forEach.call(el.querySelectorAll('[data-k]'),function(r){R[r.dataset.k]=r});
 function val(k){if(k==='tb')return Q.tb;var a=P[k].a[w];return a?a[0]+a[1]:null}
 function money(v){return (v<0?'−$':'$')+Z.fmt(Math.abs(v),Math.abs(v)<100?1:0)}
 function amt(){var v=parseFloat($('syi').value);return isFinite(v)&&v>0?v:0}
 function list(){return Object.keys(R).filter(function(k){return k==='tb'||!g||P[k].g===g}).sort(function(a,b){var x=val(a),y=val(b);return (y==null?-99:y)-(x==null?-99:x)})}
 function draw(){var L=list(),mx=Math.max.apply(0,L.map(function(k){return val(k)||0}))||1;Object.keys(R).forEach(function(k){R[k].hidden=L.indexOf(k)<0});
  L.forEach(function(k){var r=R[k],v=val(k),a=k==='tb'?[v,0]:P[k].a[w]||[0,0],u=r.querySelectorAll('u'),q=function(c){return r.querySelector('.'+c)};u[0].style.width=Math.max(0,a[0]/mx*100).toFixed(1)+'%';if(u[1])u[1].style.width=Math.max(0,a[1]/mx*100).toFixed(1)+'%';
   q('t').textContent=v==null?'—':v.toFixed(2)+'%';q('y').textContent=a[1]>=.05?a[0].toFixed(1)+' + '+a[1].toFixed(1):'';q('m').textContent=v==null?'—':money(amt()*v/100);el.appendChild(r)})}
 Z.seg($('sya'),function(v){w=v;draw()});if($('syg'))Z.seg($('syg'),function(v){g=v;draw()});$('syi').oninput=draw;draw();
 /* history: seven-day averages, so one odd day does not set the scale */
 var x0=ts(Q.first),x=[];for(var i=0;i<Q.n;i++)x.push(x0+i*DAY);
 Object.keys(P).forEach(function(k){var h=P[k].h,o=Q.n-h.length;P[k].y=x.map(function(_,i){var j=i-o;if(j<0)return null;var a=h.slice(Math.max(0,j-6),j+1).filter(function(v){return v!=null});return !a.length?null:a.reduce(function(p,q){return p+q},0)/a.length})});
 Q.on.forEach(function(k,i){on[k]=i});
 function full(k){return P[k].n+(P[k].n.indexOf(P[k].c)<0?' '+P[k].c:'')}
 function opt(){var K=Object.keys(on).sort(function(a,b){return on[a]-on[b]}),xs=x.slice(-days),o={x:xs,f:function(v){return +v.toFixed(1)+'%'},marks:Q.tb?[[Q.tb,'']]:[],s:K.map(function(k){return {n:full(k),c:C[on[k]],y:P[k].y.slice(-days)}})},v=[];
  o.s.forEach(function(s){s.y.forEach(function(q){if(q!=null)v.push(q)})});if(Q.tb)v.push(Q.tb);o.lo=Math.max(0,Math.floor(Math.min.apply(0,v)-.5));o.hi=Math.max.apply(0,v)*1.05;
  o.tip=function(i){return day(xs[i])+o.s.map(function(s){return s.y[i]==null?'':'<br><b style="color:'+s.c+'">'+s.y[i].toFixed(1)+'%</b> '+s.n}).join('')};return o}
 var dr=live($('syc'),opt);
 function chips(){[].forEach.call($('syk').children,function(b){var k=b.dataset.k,s=on[k]!=null;b.setAttribute('aria-pressed',s);b.style.order=innerWidth<901&&s?-1:0;b.firstChild.style.background=s?C[on[k]]:''})}
 $('syk').onclick=function(e){var b=e.target.closest('button');if(!b)return;var k=b.dataset.k,K=Object.keys(on);if(on[k]!=null){if(K.length<2)return;delete on[k]}
  else{var free=[0,1,2,3].filter(function(i){return !K.some(function(q){return on[q]===i})})[0];if(free==null){var last=K[K.length-1];free=on[last];delete on[last]}on[k]=free}chips();dr()};
 chips();Z.seg($('syw'),function(v){days=+v;dr()});
 SH.syr=function(){var L=list().filter(function(k){return val(k)!=null}),mx=Math.max.apply(0,L.map(val))||1,wn=$('sya').querySelector('.on').textContent;return {title:(Q.nm?Q.nm+T(' ',' '):'')+T('稳定币收益，',Q.nm?'stablecoin yields, ':'Stablecoin yields, ')+(w==='1'?T('现在年化','a year'):wn+T('平均年化',' average')),sub:T('更新于','Updated ')+Q.at,legend:[[T('利息','Interest'),IN],[T('平台奖励，随时可能停','Rewards, which can stop'),RW]],
  plot:function(pw,wide){var t=ZShare.text,q=ZShare.rect,h='',y=0,lb=wide?250:0,vw=wide?80:0,bw=pw-lb-vw;L.forEach(function(k){var a=k==='tb'?[Q.tb,0]:P[k].a[w],v=val(k),n=k==='tb'?T('美国短期国债，对照','US T-bills, for comparison'):full(k),by=wide?y+4:y+19,bh=wide?16:9,p1=bw*a[0]/mx,p2=bw*a[1]/mx,tc=k==='tb'?'#b3b6da':'#f0f1ff';
    h+='<image data-from="#syl [data-k='+k+'] img" x="0" y="'+(y+(wide?2:-1))+'" width="'+(wide?20:17)+'" height="'+(wide?20:17)+'" rx="5"/>'+t(wide?28:24,y+(wide?17:13),n,wide?14:13,700,tc)+t(pw,y+(wide?17:13),v.toFixed(2)+'%',wide?15:13.5,700,tc,'end')+q(lb,by,p1,bh,k==='tb'?'#8487b3':IN,2)+(a[1]>=.05?q(lb+p1+2,by,Math.max(1,p2-2),bh,RW,2):'');y+=wide?29:37});return {h:y-4,html:h}}}};
 SH.syh=function(){var o=opt();return {title:(Q.nm?Q.nm+' ':'')+T('稳定币利率走势，',Q.nm?'stablecoin rates, ':'Stablecoin rates, ')+$('syw').querySelector('.on').textContent,sub:T('7 天平均年化','Seven-day average, a year')+(Q.tb?T('。虚线是美国短期国债 ','. Dashed: US T-bills ')+Q.tb.toFixed(1)+'%':''),legend:o.s.map(function(s){return [s.n,s.c]}),plot:pp(function(){return o})}};
})()}

/* ---------------- coins: the market as tiles */
if($('cmap')){(function(){var el=$('cmap'),per=0,R=D.coins,F=[5,15,80],PN=[T('24 小时','24 hours'),T('7 天','7 days'),T('近 1 年','1 year')];
 /* bitcoin alone is over half the market, so sizes go by the square root and the small coins stay legible */
 function it(){return R.map(function(r){return {n:r[1],s:r[0],v:Math.sqrt(r[2]),m:r[2],c:r[3][per]}}).sort(function(a,b){return b.v-a.v})}
 function draw(){el.innerHTML=Z.squares(it(),0,0,el.clientWidth,el.clientHeight).map(function(q){var t=q[0],a=q[3],b=q[4],sm=a<92||b<64,f=Math.max(sm?9:11,Math.min(40,Math.sqrt(a*b)/5,sm?(a-8)/t.s.length/.74:99));return '<a href="'+D.base+t.s+'.html" data-s2="'+t.s+'" style="left:'+(q[1]+1)+'px;top:'+(q[2]+1)+'px;width:'+(a-2)+'px;height:'+(b-2)+'px;background:'+(t.c==null?'#323560':Z.tone(t.c,F[per]))+(sm?';padding:3px 4px':'')+'"><b style="font-size:'+f+'px">'+(a<f*t.n.length*(/[^\x00-\x7f]/.test(t.n)?1.02:.62)+(sm?14:32)?(a>f*t.s.length*.7+6&&b>f*1.4+6?t.s:''):t.n)+'</b>'+(b>f*1.4+(sm?24:40)&&a>(sm?54:80)&&t.c!=null?'<span class="n">'+Z.pc(t.c,1)+'</span>':'')+'</a>'}).join('');
  var by={};it().forEach(function(t){by[t.s]=t});[].forEach.call(el.children,function(c){var t=by[c.dataset.s2];c.onpointermove=function(e){Z.tip(e,'<b>'+t.n+'</b> '+t.s+'<br>'+PN[per]+' '+(t.c==null?'—':Z.pc(t.c,1))+'<br>'+T('市值 ','Market cap ')+Z.usd(t.m/1e9))};c.onpointerleave=function(){Z.tip()}})}
 draw();redraw.push(draw);Z.seg($('cp'),function(v){per=+v;draw()});
 $('cs').appendChild(Z.share(T('加密货币热力图','Crypto market map'),function(){return {file:'zx-crypto-map',title:T('加密货币：','Crypto: ')+PN[per].toLowerCase(),sub:T('方块越大市值越大，颜色是涨跌','Bigger tiles are bigger coins; colour is the price move'),plot:function(w,wide){var h=wide?440:520;return {h:h,html:ZShare.map(w,h,[{n:'',k:it().map(function(t){return {n:t.n.length>9?t.s:t.n,v:t.v,c:t.c}})}],F[per],1)}}}}));
 [['stb',D.stb,V,T('稳定币总量','Stablecoins')],['tvl',D.tvl,S,T('DeFi 锁仓','DeFi value locked')]].forEach(function(q){var x=q[1].map(function(r){return ts(r[0])}),y=q[1].map(function(r){return r[1]}),f=Z.zh?function(v){return Z.fmt(v*10,0)+' 亿'}:function(v){return '$'+Z.fmt(v,0)+'B'},o={x:x,lo:0,f:f,s:[{n:q[3],c:q[2],y:y,fill:1}],tip:function(i){return day(x[i])+'<br><b>'+f(y[i])+(Z.zh?'美元':'')+'</b>'}};live($(q[0]),function(){return o});SH[q[0]]=function(){return {num:[f(y[y.length-1])+(Z.zh?'美元':''),'','#b3b6da',day(x[x.length-1])],plot:pp(function(){return o})}}})})()}
/* ---------------- technical signals */
if($('sg')){(function(){var N=D.s.length,t0=ts(D.d0),C=D.c.slice(D.e),cs=[0],UP=T('#ff5f6e','#2ecf90'),DN=T('#2ecf90','#ff5f6e'),rg=innerWidth<760?1:3,NN=AU?T('黄金','Gold'):T('比特币','Bitcoin'),UT=AU?'':T('（UTC）',' (UTC)'),UD=AU?T(' 个交易日',' sessions'):T(' 天',' days'),NM={dtr:T('下降趋势里又转弱','Weaker again in a downtrend'),up:T('超跌反弹','Oversold rebound'),mup:T('美元与利率转顺风','Dollar and rates turn supportive'),mdn:T('美元与利率转逆风','Dollar and rates turn adverse'),m200:T('跌破 200 日均线','Fell below the 200-day average')},
  EN=T({H:'高',L:'低',G:'金',D:'死'},{H:'H',L:'L',G:'G',D:'D'}),EL=T({H:'52 周新高',L:'52 周新低',G:'50 日线上穿 200 日线',D:'50 日线下穿 200 日线'},{H:'52-week high',L:'52-week low',G:'50-day crossed above the 200-day',D:'50-day crossed below the 200-day'});
 D.c.forEach(function(v,i){cs.push(cs[i]+v)});
 function dn(i){return D.x?D.x[i]:i}function at(i){return t0+dn(i)*DAY}function pos(d){return D.x?D.x.indexOf(d):d}
 function ma(k){return C.map(function(v,i){var e=i+D.e+1;return e<k?null:(cs[e]-cs[e-k])/k})}
 var M5=ma(50),M2=ma(200),AR=D.ar.map(function(a){return {d:a[0],i:a[0]<0?-1:pos(a[0]),u:a[1],b:a[1]&&a[2],k:a[3],p:a[4],f:a[5],n:a[6],r:a[7],m:a[8]}}),P=function(v){return '$'+Z.fmt(v,0)},sn=function(v,d){if(Math.abs(v)<.5*Math.pow(10,-(d||0)))v=0;return (v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(d||0)};
 function tri(x,y,r,u,fill,st,w){var s=u?1:-1;return '<path d="M'+(x-r).toFixed(1)+' '+(y+s*r*.8).toFixed(1)+'L'+(x+r).toFixed(1)+' '+(y+s*r*.8).toFixed(1)+'L'+x.toFixed(1)+' '+(y-s*r*.9).toFixed(1)+'Z" fill="'+fill+'" stroke="'+st+'" stroke-width="'+(w||1)+'" stroke-linejoin="round"/>'}
 function why(a){return a.k==='up'?T('RSI 跌到 '+a.r+' 后第一次收涨','RSI fell to '+a.r+', then the first up close'):a.k==='m200'?NM.m200:a.k==='dtr'?T('RSI 跌破 50，价格在向下的 200 日均线下面','RSI fell through 50 below a falling 200-day average'):T('美元与利率评分到了 ','Dollar and rates score reached ')+sn(a.m[3])}
 function mac(a){var q=function(v){return v>0?T('有利','helps'):v<0?T('不利','hurts'):T('中性','neutral')};return T('美元','Dollar ')+q(a.m[0])+T('，实际利率',', real yield ')+q(a.m[1])+T('，降息预期',', rate path ')+q(a.m[2])}
 function res(a){return a.f==null?T('观察期还没满','still open'):Z.pc(a.f,1)}
 function first(){var L=new Date(at(N-1));L.setUTCFullYear(L.getUTCFullYear()-rg);var i=0;while(i<N-1&&at(i)<+L)i++;return i}
 /* price, technical score and dollar score on one time axis */
 function pic(w,h){var big=w>700,MR=big?72:50,W=w-MR,i0=first(),n=N-i0,hs=big?74:56,hm=big?42:34,g=big?28:26,hp=h-24-hs-hm-2*g,sy=hp+g,my=sy+hs+g,H='',x0=at(i0),x1=at(N-1),X=function(i){return 2+(at(i)-x0)/(x1-x0)*(W-8)},log=rg>3,F=log?Math.log:function(v){return v},A1=[],i,k,tk=[];
  for(i=i0;i<N;i++){A1.push(C[i]);if(M5[i])A1.push(M5[i]);if(M2[i])A1.push(M2[i])}var lo=Math.min.apply(0,A1),hi=Math.max.apply(0,A1),l=F(lo),u=F(hi),Y=function(v){return 18+(u-F(v))/(u-l)*(hp-54)};
  if(log)for(k=2;k<7;k++)[1,2,5].forEach(function(m){var v=m*Math.pow(10,k);if(v>=lo*.9&&v<=hi*1.05)tk.push(v)});else{var st=Math.pow(10,Math.floor(Math.log((hi-lo)/4)/Math.LN10));st=[1,2,2.5,5,10].map(function(m){return m*st}).filter(function(q){return (hi-lo)/q<=5})[0];for(k=Math.ceil(lo/st)*st;k<=hi;k+=st)tk.push(k)}
  var ends=[[C[N-1],A],[M5[N-1],V],[M2[N-1],S]].map(function(e){return {v:e[0],c:e[1],y:Y(e[0])}}).sort(function(p,q){return p.y-q.y});ends.forEach(function(e,j){e.t=j&&e.y-ends[j-1].t<15?ends[j-1].t+15:e.y});
  tk.forEach(function(v){var y=Y(v);H+='<line x1="0" x2="'+W+'" y1="'+y.toFixed(1)+'" y2="'+y.toFixed(1)+'" stroke="#20234a"/>';if(!ends.some(function(e){return Math.abs(e.t-y)<15}))H+='<text x="'+(W+6)+'" y="'+(y+4).toFixed(1)+'">'+Z.fmt(v,0)+'</text>'});
  /* dates */
  var a=new Date(x0),px=-99,mo=new Date(Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1));for(;+mo<x1;mo=new Date(Date.UTC(mo.getUTCFullYear(),mo.getUTCMonth()+1,1))){if(rg>1&&mo.getUTCMonth()%(rg>3?12:6))continue;var x=2+(+mo-x0)/(x1-x0)*(W-8);if(x-px<(big?66:44)||x>W-14||x<14)continue;px=x;H+='<text x="'+x.toFixed(1)+'" y="'+(h-5)+'" text-anchor="middle">'+(rg>3||!mo.getUTCMonth()?mo.getUTCFullYear():T((mo.getUTCMonth()+1)+' 月',mo.toLocaleDateString('en-US',{month:'short',timeZone:'UTC'})))+'</text>'}
  function ln(y,c,wd){var d='',z=0;for(var i=i0;i<N;i++){if(!y[i])continue;d+=(z?'L':'M')+X(i).toFixed(1)+' '+Y(y[i]).toFixed(1);z=1}return ['<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="'+wd+'" stroke-linejoin="round"/>',d]}
  var p=ln(C,A,big?2.2:1.8);H+='<path d="'+p[1]+'L'+X(N-1).toFixed(1)+' '+hp+'L'+X(i0).toFixed(1)+' '+hp+'Z" fill="'+A+'" opacity=".12"/>'+ln(M2,S,1.5)[0]+ln(M5,V,1.5)[0]+p[0];
  /* 52-week extremes and crosses along the foot */
  var ex=-99;D.ev.forEach(function(e){if(e[0]<i0)return;var x=Math.min(W-9,Math.max(9,X(e[0])));if(x-ex<19)return;ex=x;H+='<circle cx="'+x.toFixed(1)+'" cy="'+(hp-11)+'" r="8" fill="#15172f" stroke="#5a5e94"/><text x="'+x.toFixed(1)+'" y="'+(hp-7.5)+'" text-anchor="middle" style="font-size:9.5px;fill:#b3b6da">'+EN[e[1]]+'</text>'});
  var sz=(rg>3?.72:1)*(big?1:.85);AR.forEach(function(a,j){if(a.i<i0)return;var y=Y(C[a.i]),r=(a.u?a.b?10:7:6)*sz,L=j===AR.length-1;H+=tri(X(a.i),a.u?y+r+7:y-r-7,r,a.u,a.u?UP:'#0c0d20',L?'#fff':a.u?'#0c0d20':'#b3b6da',L?1.8:a.u?.8:1.5)});
  ends.forEach(function(e){H+='<circle cx="'+X(N-1).toFixed(1)+'" cy="'+e.y.toFixed(1)+'" r="'+(e.c===A?4:3)+'" fill="'+e.c+'"/><text x="'+(W+6)+'" y="'+(e.t+4).toFixed(1)+'" style="fill:'+(e.c===A?'#fff':e.c)+';font-weight:700">'+Z.fmt(e.v,0)+'</text>'});
  function strip(v,full,y,hh,name,d){var q=function(t){return y+hh/2-t/full*hh/2},z=q(0).toFixed(1),up='M'+X(i0).toFixed(1)+' '+z,dw=up,ed='',c=v[N-1];for(var i=i0;i<N;i++){var t=v[i]||0,x=X(i).toFixed(1);up+='L'+x+' '+q(Math.max(0,t)).toFixed(1);dw+='L'+x+' '+q(Math.min(0,t)).toFixed(1);ed+=(ed?'L':'M')+x+' '+q(t).toFixed(1)}
   var e='L'+X(N-1).toFixed(1)+' '+z+'Z';return '<rect x="0" y="'+y+'" width="'+W+'" height="'+hh+'" fill="#15172f"/><path d="'+up+e+'" fill="'+UP+'" opacity=".55"/><path d="'+dw+e+'" fill="'+DN+'" opacity=".55"/><line x1="0" x2="'+W+'" y1="'+z+'" y2="'+z+'" stroke="#5a5e94"/><text x="0" y="'+(y-7)+'" style="fill:#b3b6da">'+name+'</text><text x="'+(W+6)+'" y="'+(q(c)+4).toFixed(1)+'" style="fill:#fff;font-weight:700">'+sn(c,d)+'</text>'}
  H+=strip(D.s,10,sy,hs,T('技术评分（−10 到 +10）','Technical score (−10 to +10)'),1)+strip(D.m,3,my,hm,T('美元与利率评分（−3 到 +3）','Dollar and rates score (−3 to +3)'),0);
  return {html:H,X:X,Y:Y,W:W,i0:i0,foot:my+hm,n:n}}
 var el=$('sg');function draw(){var w=el.clientWidth,h=el.clientHeight,p=pic(w,h);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html+'<g></g>';var g=el.lastChild;
  el.onpointermove=function(e){var q=e.clientX-el.getBoundingClientRect().left,i=Math.max(p.i0,Math.min(N-1,Math.round(p.i0+(q-2)/(p.W-8)*(p.n-1)))),a=null,b=10,o=null;AR.forEach(function(r){var d=r.i<p.i0?99:Math.abs(p.X(r.i)-q);if(d<b){b=d;a=r}});if(a)i=a.i;D.ev.forEach(function(r){if(Math.abs(r[0]-i)<=(a?0:Math.ceil(p.n/250))){o=r;if(!a)i=r[0]}});
   var x=p.X(i),t=day(at(i))+'<br>'+T('收盘 ','Close ')+'<b>'+P(C[i])+'</b><br>'+T('技术评分 ','Technical ')+sn(D.s[i]||0,1)+T('，美元与利率 ',', dollar and rates ')+sn(D.m[i]);
   if(a)t+='<br><b>'+(a.u?'▲ ':'▽ ')+NM[a.k]+(a.b?T('（大）',' (big)'):'')+'</b><br>'+why(a)+'<br>'+mac(a)+'<br>'+(a.u?T('之后 60','Next 60')+UD+' ':T('之后 40'+UD+'最大跌幅 ','Worst drop in 40'+UD+' '))+'<b>'+res(a)+'</b>'+T('，至今 ',', since ')+'<b>'+Z.pc(a.n,1)+'</b>';
   if(o)t+='<br>'+EL[o[1]];g.innerHTML='<line x1="'+x+'" x2="'+x+'" y1="0" y2="'+p.foot+'" stroke="#8487b3"/><circle cx="'+x+'" cy="'+p.Y(C[i])+'" r="4.5" fill="'+A+'" stroke="#0c0d20"/>';Z.tip(e,t)};
  el.onpointerleave=function(){g.innerHTML='';Z.tip()}}
 [].forEach.call($('sgr').children,function(b){b.classList.toggle('on',+b.dataset.v===rg)});draw();redraw.push(draw);Z.seg($('sgr'),function(v){rg=+v;draw()});
 SH.sig=function(){var c=C[N-1]/C[N-2]*100-100,s=D.s[N-1];return {title:NN+T('技术信号：',' technical signals: ')+D.w,num:[P(C[N-1]),Z.pc(c,1),c>0?UP:DN,day(at(N-1))+UT+T('，技术评分 ',', technical score ')+sn(s,1)],legend:[[T('收盘价','Close'),A],[T('50 日均线','50-day'),V],[T('200 日均线','200-day'),S]],plot:function(w,wide){var h=wide?420:430;return {h:h,html:pic(w,h).html,cls:'sp'}}}};
 /* every past mark as a bar */
 function bars(L,line,w,h,lt){var ys=L.map(function(a){return a.f}),lo=Math.min.apply(0,ys.concat(0)),hi=Math.max.apply(0,ys.concat(0)),MR=46,W=w-MR,s=W/L.length,Y=function(v){return 8+(hi-v)/(hi-lo)*(h-34)},H='',py='',st=hi-lo>150?50:hi-lo>60?20:10,k,px=-99,col=lt?T(['#c4213a','#067a50'],['#067a50','#c4213a']):[UP,DN];
  for(k=Math.ceil(lo/st)*st;k<=hi;k+=st)H+='<line x1="0" x2="'+W+'" y1="'+Y(k).toFixed(1)+'" y2="'+Y(k).toFixed(1)+'" stroke="'+(k?(lt?'#cbc6e8':'#20234a'):(lt?'#6b6d98':'#8487b3'))+'"/><text x="'+(W+6)+'" y="'+(Y(k)+4).toFixed(1)+'">'+(k?sn(k)+'%':'0')+'</text>';
  L.forEach(function(a,i){var y=Y(Math.max(0,a.f)),b=Y(Math.min(0,a.f)),yr=String(new Date(t0+a.d*DAY).getUTCFullYear()),x=i*s;H+='<rect x="'+(x+s*.14).toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+(s*.72).toFixed(1)+'" height="'+Math.max(1,b-y).toFixed(1)+'" fill="'+col[a.f>0?0:1]+'"'+(line!=null&&a.f>line?' opacity=".38"':'')+'/>';if(yr!==py){py=yr;if(x-px>34){px=x;H+='<text x="'+x.toFixed(1)+'" y="'+(h-4)+'">'+yr+'</text>'}}});
  if(line!=null)H+='<line x1="0" x2="'+W+'" y1="'+Y(line)+'" y2="'+Y(line)+'" stroke="'+(lt?'#15162f':'#fff')+'" stroke-dasharray="4 4"/>';return {html:H,s:s}}
 [['su','ups',1,null],['sd','dns',0,D.dd]].forEach(function(q){var L=AR.filter(function(a){return a.u===q[2]&&a.f!=null&&new Date(t0+a.d*DAY).getUTCFullYear()>=D.since}),el=$(q[0]);function dr(){var w=el.clientWidth,h=el.clientHeight,p=bars(L,q[3],w,h,1);el.setAttribute('viewBox','0 0 '+w+' '+h);el.innerHTML=p.html;
   el.onpointermove=function(e){var a=L[Math.floor((e.clientX-el.getBoundingClientRect().left)/p.s)];if(!a){Z.tip();return}Z.tip(e,day(t0+a.d*DAY)+'<br><b>'+(a.u?'▲ ':'▽ ')+NM[a.k]+(a.b?T('（大）',' (big)'):'')+'</b><br>'+T('当时 ','At ')+P(a.p)+'<br>'+(a.u?T('60'+UD+'后 ','60'+UD+' later '):T('40'+UD+'内最大跌幅 ','Worst drop in 40'+UD+' '))+'<b>'+Z.pc(a.f,1)+'</b>')};el.onpointerleave=function(){Z.tip()}}
  dr();redraw.push(dr);SH[q[1]]=function(){return {title:NN+T(' ',': ')+el.parentNode.querySelector('h3').firstChild.textContent.trim(),num:q[2]?[D.up+'%','','#b3b6da',T('60'+UD+'后涨了的次数占比，随便哪天买是 '+D.base+'%','higher 60'+UD+' later, against '+D.base+'% for any day')]:[D.dn+'%','','#b3b6da',T('40'+UD+'内跌超 '+-D.dd+'% 的次数占比，平时是 '+D.bdd+'%','fell more than '+-D.dd+'% within 40'+UD+', against '+D.bdd+'% normally')],plot:function(w,wide){var h=wide?380:300;return {h:h,html:bars(L,q[3],w,h).html,cls:'sp'}}}}});
 SH.ind=function(){return {title:NN+T('技术评分 ',' technical score ')+sn(D.s[N-1],1)+T('，','; ')+D.w,sub:T('8 项指标各加减多少分','What each of the eight indicators adds or takes away'),plot:function(w,wide){return ZShare.rows(w,D.ind.map(function(r){return {n:r[0],v:Math.max(.012,Math.min(1,Math.abs(r[1])/1.5)),t:sn(r[1],1),c:Math.abs(r[1])<.05?'#8487b3':r[1]>0?UP:DN}}),wide,{val:70,lab:250})}}};
 SH.lev=function(){var L=D.lv.map(function(r){return {n:r[0],p:r[1]}}),j=L.findIndex(function(r){return r.p<=D.px});L.splice(j<0?L.length:j,0,{n:T('现价','Price'),p:D.px,me:1});var m=Math.max.apply(0,L.map(function(r){return Math.abs(r.p/D.px-1)}));return {title:NN+T('支撑与阻力',' support and resistance'),num:[P(D.px),'','#b3b6da',day(at(N-1))+UT+T('收盘',' close')],plot:function(w,wide){return ZShare.rows(w,L.map(function(r){var d=(r.p/D.px-1)*100;return {n:r.n,v:r.me?1:Math.max(.012,Math.abs(d)/100/m),t:P(r.p)+(r.me?'':'  '+Z.pc(d,1)),c:r.me?A:d>0?UP:DN}}),wide,{val:170,lab:220})}}}})()}
if(window.GOLD)GOLD({plot:plot,live:live,pp:pp,leg:leg,lgd:lgd,ts:ts,day:day,SH:SH,A:A,V:V,S:S});
wire();
})(Z);
