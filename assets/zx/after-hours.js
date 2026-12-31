/* After-hours page. D is the build-time snapshot from scripts/gen_afterhours.py; prices then come live from Hyperliquid.
   Chinese pages run on Beijing time, English ones on New York time. */
(function(){
var $=Z.$,T=Z.T,pc=Z.pc,cl=Z.cl,TZ='America/New_York',SZ=T('Asia/Shanghai',TZ),LC=T('zh-CN','en-US'),IV=9e5,R={},ts=[],WD=T('日一二三四五六',['Sun','Mon','Tue','Wed','Thu','Fri','Sat']);
D.rows.forEach(function(r){R[r.t]=r;ts.push(r.t)});
var M7=ts.filter(function(t){return R[t].g==='m7'});
/* ---- window rule, same as the live page: last regular close to the next open, New York time ---- */
function ny(ms){var p={};new Intl.DateTimeFormat('en-US',{timeZone:TZ,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(new Date(ms)).forEach(function(x){p[x.type]=x.value});return p}
function at(ds,h,m){var a=ds.split('-'),g=Date.UTC(+a[0],a[1]-1,+a[2],h,m),p=ny(g),w=Date.UTC(+p.year,p.month-1,+p.day,(+p.hour)%24,+p.minute);return g-(w-g)}
function ymd(ms){var p=ny(ms);return p.year+'-'+p.month+'-'+p.day}
function add(ds,n){var a=ds.split('-');return new Date(Date.UTC(+a[0],a[1]-1,+a[2]+n)).toISOString().slice(0,10)}
function dow(ds){var a=ds.split('-');return new Date(Date.UTC(+a[0],a[1]-1,+a[2])).getUTCDay()}
function trading(ds){var w=dow(ds);return w>0&&w<6&&D.hol.indexOf(ds)<0}
function closeAt(ds){return D.early.indexOf(ds)>=0?at(ds,13,0):at(ds,16,0)}
function win(now){var d=ymd(now);for(var i=0;i<14&&!(trading(d)&&closeAt(d)<=now);i++)d=add(d,-1);var n=add(d,1);while(!trading(n))n=add(n,1);return{s:closeAt(d),e:at(n,9,30),sd:d}}
var S0=Date.parse(D.start),W=win(S0+6e4),LV={},CUR=null,busy=0,mode='',G=[];
/* prices by bar end time */
ts.forEach(function(t){var m={},r=R[t];r.ts.forEach(function(k,i){m[(k+900)*1e3]=ref(t)*(1+r.sp[i]/100)});r.m=m});
function live(){return Date.now()<W.e}
function ref(t){return R[t].direct?R[t].close:R[t].base}
function grid(){var s={};ts.forEach(function(t){for(var k in R[t].m)if(+k>W.s&&+k<=W.e)s[k]=1});G=Object.keys(s).map(Number).sort(function(a,b){return a-b});
 ts.forEach(function(t){var l=null;R[t].v=G.map(function(k){if(R[t].m[k])l=R[t].m[k];return l===null?null:(l/ref(t)-1)*100});if(LV[t]&&live())R[t].v.push((LV[t]/ref(t)-1)*100);else if(live()&&Object.keys(LV).length)R[t].v.push(R[t].v[R[t].v.length-1])});
 X=G.slice();if(live()&&Object.keys(LV).length)X.push(Date.now())}
var X=[];
function chg(t,i){var v=R[t].v;return v[i===undefined||i===null?v.length-1:i]}
function m7(i){var s=0,n=0;M7.forEach(function(t){var c=chg(t,i);if(c!==null){s+=c;n++}});return n?s/n:0}
function bj(ms,o){return new Date(ms).toLocaleString(LC,Object.assign({timeZone:SZ,hour:'2-digit',minute:'2-digit',hourCycle:'h23'},o||{}))}
function dur(ms){var m=Math.max(0,Math.round(ms/6e4)),h=Math.floor(m/60);return h>47?Math.round(h/24)+T(' 天',' days'):(h?h+T(' 小时 ','h '):'')+m%60+T(' 分','m')}

/* ---- map ---- */
var tm=$('tm'),TL={},GN={m7:T('七姐妹','Magnificent 7'),chip:T('芯片','Chips'),ipo:T('新上市','New listings'),soft:T('软件与 AI 云','Software, AI cloud'),con:T('医药消费','Health, consumer'),fin:T('金融加密','Finance, crypto')};
Object.keys(GN).forEach(function(g){if(!ts.some(function(t){return R[t].cap&&R[t].g===g})){delete GN[g];return}var i=document.createElement('i');i.textContent=GN[g];tm.appendChild(i);TL['#'+g]=i});
ts.forEach(function(t){if(!R[t].cap)return;var a=document.createElement('a');a.className='n';if(R[t].u)a.href=R[t].u;tm.appendChild(a);TL[t]=a;
 a.onpointermove=function(e){var c=chg(t,CUR);Z.tip(e,'<b>'+R[t].n+'</b> '+t+T('<br>收盘 ','<br>Close ')+px(R[t].close)+T('，暗盘 ',', now ')+px(R[t].close*(1+c/100))+'<br>'+pc(c)+T('，市值 ',', market cap ')+Z.usd(R[t].cap)+'<br>'+T('24 小时暗盘成交 ','24h contract volume ')+money(R[t].vol))};a.onpointerleave=function(){Z.tip()}});
function money(v){return T(v>=1e8?(v/1e8).toFixed(1)+' 亿美元':Z.fmt(v/1e4,0)+' 万美元','$'+(v>=1e7?(v/1e6).toFixed(0)+'M':v>=1e6?(v/1e6).toFixed(1)+'M':(v/1e3).toFixed(0)+'K'))}
function px(v){return Z.fmt(v,v<1000?2:1)}
/* tile area: compressed market value, more so on a narrow map, where the smallest would lose their figures */
function area(t,slim){return slim?Math.pow(Math.max(R[t].cap,90),.3):Math.pow(Math.max(R[t].cap,60),.36)}
function layout(){var w=tm.clientWidth,h=tm.clientHeight,gs=Object.keys(GN).map(function(g){var it=ts.filter(function(t){return R[t].cap&&R[t].g===g}).map(function(t){return{t:t,v:area(t,w<600)}}).sort(function(a,b){return b.v-a.v});return{g:g,it:it,v:it.reduce(function(s,x){return s+x.v},0)}}).sort(function(a,b){return b.v-a.v});
 Z.squares(gs,0,0,w,h).forEach(function(b){var g=b[0],i=TL['#'+g.g];i.style.cssText='left:'+b[1]+'px;top:'+b[2]+'px;width:'+b[3]+'px;height:22px';
  Z.squares(g.it,b[1],b[2]+22,b[3],b[4]-22).forEach(function(q){var t=q[0].t,a=TL[t],f=Math.min(30,Math.sqrt(q[3]*q[4])/4.6,(q[3]-6)/(t.length*.84));a.style.left=q[1]+'px';a.style.top=q[2]+'px';a.style.width=q[3]+'px';a.style.height=q[4]+'px';
   var nm=q[4]>f*3.4+14&&q[3]>R[t].n.length*11.5&&f>=15&&R[t].n!==t&&R[t].n.toUpperCase()!==t;var up=q[3]<t.length*7.5+6&&q[4]>t.length*7+44;a.classList.toggle('v',up);a.innerHTML=up?'<b style="font-size:11px">'+t+'</b><span style="font-size:11px"></span>':q[3]<t.length*7+4||q[4]<16?'':'<b style="font-size:'+Math.max(9,f)+'px">'+t+'</b>'+(nm?'<small>'+R[t].n+'</small>':'')+(q[4]>f*2.2+4&&q[3]>33?'<span style="font-size:'+Math.max(q[3]<42?9:10,f*.64)+'px"></span>':'')})})}
function paint(){ts.forEach(function(t){var a=TL[t];if(!a)return;var c=chg(t,CUR)||0;a.style.backgroundColor=Z.tone(c,4);var s=a.querySelector('span');if(s)s.textContent=pc(c)});
 var i=CUR===null?X.length-1:CUR,k=[[T('标普 500','S&P 500'),chg('VOO',CUR)],[T('纳指 100','Nasdaq-100'),chg('QQQ',CUR)],[T('半导体','Chips'),chg('SMH',CUR)],[T('七姐妹平均','Magnificent 7'),m7(CUR)]];
 $('kp').innerHTML=k.map(function(x){return '<div><b class="'+cl(x[1])+'">'+pc(x[1])+'</b>'+x[0]+'</div>'}).join('');
 var Zn=T(' 北京时间',' New York');$('nw').innerHTML=CUR===null&&live()?'<b>'+T('现在','Now')+'</b>'+bj(X[i])+Zn:'<b>'+bj(X[i])+'</b>'+new Date(X[i]).toLocaleDateString(LC,{timeZone:SZ,month:'numeric',day:'numeric'})+Zn;
 var h=$('hd');if(h){var x=PX(X[i]);h.setAttribute('transform','translate('+x+',0)')}
 $('ln').setAttribute('aria-valuetext',bj(X[i]))}

/* ---- the night's lines, also the slider ---- */
var ln=$('ln'),LW=0,LH=0,x1=1,ML=0,MR=0;
function PX(t){return ML+(t-W.s)/(x1-W.s)*(LW-ML-MR)}
function lines(){var o=curve(ln.clientWidth,ln.clientHeight);ln.setAttribute('viewBox','0 0 '+LW+' '+LH);ln.innerHTML=o}
function curve(w,h){LW=w;LH=h;ML=0;MR=LW<600?92:118;x1=live()?Math.max(X[X.length-1],W.s+IV):W.e;x1=Math.max(x1,X[X.length-1]);
 var S=[[T('标普 500','S&P 500'),'#7cd6f0',R.VOO.v],[T('纳指 100','Nasdaq-100'),'#a684e6',R.QQQ.v],[T('七姐妹','Mag 7'),'#f2b56b',X.map(function(_,i){return m7(i)})]],al=[0];S.forEach(function(s){s[2].forEach(function(v){if(v!==null)al.push(v)})});
 var lo=Math.min.apply(0,al),hi=Math.max.apply(0,al),p=(hi-lo)*.08||.1;lo-=p;hi+=p;function Y(v){return 10+(hi-v)/(hi-lo)*(LH-38)}
 var o='<rect width="'+LW+'" height="'+LH+'" fill="transparent"/><line x1="0" x2="'+(LW-MR)+'" y1="'+Y(0)+'" y2="'+Y(0)+'" stroke="#8487b3" stroke-dasharray="2 4"/><text x="4" y="'+(Y(0)-5)+'" font-size="12" fill="#8487b3">'+T('收盘价','Close')+'</text>';
 var st=(x1-W.s>9e7?(LW<600?24:12):LW<600?4:2)*36e5;for(var t=Math.ceil(W.s/st)*st;t<x1;t+=st){var x=PX(t);if(x>40&&x<LW-MR-14)o+='<text class="n" x="'+x+'" y="'+(LH-6)+'" font-size="12" fill="#8487b3" text-anchor="middle">'+(x1-W.s>9e7?new Date(t).toLocaleDateString(LC,{timeZone:SZ,weekday:'short'})+' ':'')+bj(t)+'</text>'}
 var E=S.map(function(s){var v=s[2],d='';v.forEach(function(q,i){if(q!==null)d+=(d?'L':'M')+PX(X[i]).toFixed(1)+' '+Y(q).toFixed(1)});o+='<path d="M0 '+Y(0)+d.replace('M','L')+'" fill="none" stroke="'+s[1]+'" stroke-width="2.2" stroke-linejoin="round"/>';return{y:Y(v[v.length-1]),s:s,v:v[v.length-1]}}).sort(function(a,b){return a.y-b.y});
 for(var i=1;i<3;i++)E[i].y=Math.max(E[i].y,E[i-1].y+18);var ov=E[2].y-(LH-26);if(ov>0){E[2].y-=ov;for(i=1;i>=0;i--)E[i].y=Math.min(E[i].y,E[i+1].y-18)}
 E.forEach(function(e){var x=PX(X[X.length-1])+12;o+='<rect x="'+x+'" y="'+(e.y-1.5)+'" width="9" height="3" fill="'+e.s[1]+'"/><text class="n" x="'+(x+14)+'" y="'+(e.y+4)+'" font-size="12" fill="#f0f1ff">'+e.s[0]+'</text>'});
 o+='<g id="hd"><line y1="0" y2="'+(LH-22)+'" stroke="#fff" stroke-width="2"/><circle cy="'+(LH-22)+'" r="8" fill="#fff"/></g>';
 return o}
function near(t){var b=0;X.forEach(function(x,i){if(Math.abs(x-t)<Math.abs(X[b]-t))b=i});return b}
function set(i){CUR=i>=X.length-1?null:Math.max(0,i);paint()}
function drag(e){var r=ln.getBoundingClientRect();set(near(W.s+(e.clientX-r.left-ML)/(LW-ML-MR)*(x1-W.s)))}
var dn=0;ln.addEventListener('pointerdown',function(e){stop();dn=1;ln.setPointerCapture(e.pointerId);drag(e)});ln.addEventListener('pointermove',function(e){if(dn)drag(e)});
['pointerup','pointercancel'].forEach(function(n){ln.addEventListener(n,function(){dn=0;list()})});
ln.addEventListener('keydown',function(e){var i=CUR===null?X.length-1:CUR,d=e.key==='ArrowLeft'?-1:e.key==='ArrowRight'?1:0;if(d){e.preventDefault();stop();set(i+d);list()}});
function stop(){busy=0;$('pl').textContent=T('回放这一夜','Replay');$('pl').classList.remove('on')}
function play(ms){if(busy){stop();return}busy=1;$('pl').textContent=T('停止','Stop');$('pl').classList.add('on');var t0=0;ms=ms>0?ms:8000;
 requestAnimationFrame(function f(t){if(!busy)return;t0=t0||t;var i=Math.floor((t-t0)/ms*X.length);if(i>=X.length-1){CUR=null;stop();paint();list();return}if(i!==CUR){CUR=i;paint()}requestAnimationFrame(f)})}
$('pl').onclick=play;

/* ---- ranking ---- */
function spark(t){var v=R[t].v.filter(function(x){return x!==null}),lo=Math.min.apply(0,v.concat(0)),hi=Math.max.apply(0,v.concat(0)),r=(hi-lo)||1;function y(a){return (2+(hi-a)/r*26).toFixed(1)}
 return '<svg viewBox="0 0 130 30" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="130" y1="'+y(0)+'" y2="'+y(0)+'" stroke="#2b2e58"/><polyline fill="none" vector-effect="non-scaling-stroke" stroke="var(--'+(v[v.length-1]>=0?'up':'dn')+')" stroke-width="1.6" points="'+v.map(function(a,i){return (i/(v.length-1)*130).toFixed(1)+','+y(a)}).join(' ')+'"/></svg>'}
function order(){return ts.filter(function(t){return (!mode||R[t].g===mode)&&chg(t,CUR)!==null}).sort(function(x,y){return Math.abs(chg(y,CUR))-Math.abs(chg(x,CUR))})}
function list(){var a=order(),mx=Math.max.apply(0,ts.map(function(t){return Math.abs(chg(t,CUR)||0)}));
 $('tb').innerHTML='<div class="rw h"><span>'+T('名称','Name')+'</span><span>'+lab()+'</span><span>'+(CUR===null?T('最新','Latest'):bj(X[CUR]))+'</span><span style="text-align:center">'+T('相对收盘的涨跌','Move since the close')+'</span><span>'+T('收盘以来','Path')+'</span><span>'+T('24 小时成交','24h volume')+'</span></div>'+a.map(function(t){var r=R[t],c=chg(t,CUR),w=Math.abs(c)/mx*36,tag=r.u?'a':'div';
  return '<'+tag+' class="rw"'+(r.u?' href="'+r.u+'"':'')+'><span><b>'+r.n+'</b>'+'<span class="n">'+(r.n.toUpperCase()===t?'':t+'<em> · </em>')+'<em>'+money(r.vol)+'</em></span>'+'</span><span class="n o">'+px(r.close)+'</span><span class="n">'+px(r.close*(1+c/100))+'</span><span class="br n"><i class="'+(c>=0?'up':'dn')+'" style="width:'+w+'%"></i><span class="'+cl(c)+'" style="--w:'+(50+w)+'%" data-s="'+(c>=0?1:0)+'">'+pc(c)+'</span></span>'+spark(t)+'<span class="n o">'+money(r.vol)+'</span></'+tag+'>'}).join('')}
Z.seg($('sg'),function(v){mode=v;list()});
/* the dated sentence under the heading and the folded table: also written by the build, for readers without a script */
function facts(){var x=Math.min(X[X.length-1],W.e),w=T(new Date(x).toLocaleString('sv-SE',{timeZone:SZ}).slice(0,16)+'（北京时间）',new Date(x).toLocaleDateString('en-US',{timeZone:SZ,month:'short',day:'numeric',year:'numeric'})+', '+bj(x)+' New York time'),L=lab()+T('（'+W.sd+'）',' ('+W.sd+')'),
 s=M7.filter(function(t){return chg(t)!==null}).sort(function(a,b){return chg(b)-chg(a)}),z=s[s.length-1];if(!z)return;
 $('ab').textContent=T('截至 '+w+'，相对'+L+'，标普 500 '+pc(chg('VOO'))+'，纳指 100 '+pc(chg('QQQ'))+'，七姐妹平均 '+pc(m7())+'；七姐妹里最强的是'+R[s[0]].n+' '+pc(chg(s[0]))+'，最弱的是'+R[z].n+' '+pc(chg(z))+'。',
  'As of '+w+', against the '+L+': S&P 500 '+pc(chg('VOO'))+', Nasdaq-100 '+pc(chg('QQQ'))+', Magnificent 7 average '+pc(m7())+'; the strongest of the seven is '+R[s[0]].n+' '+pc(chg(s[0]))+', the weakest '+R[z].n+' '+pc(chg(z))+'.');
 $('dc').textContent=T('截至 '+w+'，价格单位美元','As of '+w+', prices in US dollars');
 $('db').parentNode.querySelectorAll('th')[3].textContent=L;
 [].forEach.call($('db').rows,function(r){var t=r.cells[1].textContent,c=R[t]?chg(t):null;if(c===null)return;r.cells[3].textContent=px(R[t].close);r.cells[4].textContent=px(R[t].close*(1+c/100));r.cells[5].textContent=pc(c);r.cells[5].className=cl(c);r.cells[6].textContent=money(R[t].vol)})}
/* over a weekend or a holiday (more than a day from close to open) the page and its pictures are headed "weekend" */
function head(){return live()&&Date.parse(ymd(W.e))-Date.parse(W.sd)>864e5?T('美股周末暗盘','US weekend trading'):T('美股暗盘','US after-hours')}
function lab(){return T('周'+WD[dow(W.sd)]+'收盘',WD[dow(W.sd)]+' close')}
function words(){var c=ts.map(function(t){return [t,chg(t)]}).filter(function(x){return x[1]!==null}).sort(function(a,b){return Math.abs(b[1])-Math.abs(a[1])}),u=c.filter(function(x){return x[1]>0}).length,d=c.filter(function(x){return x[1]<0}).length,L=lab(),U='<b class="up n">'+u+'</b>',N='<b class="dn n">'+d+'</b>',B='<b class="n '+cl(c[0][1])+'">'+pc(c[0][1])+'</b>';
 document.querySelector('.top h1').textContent=head();
 $('st').innerHTML=live()?T('<b>正在交易</b>，'+L+'到现在，离开盘还有 '+dur(W.e-Date.now()),'<b>Trading now</b>, moves since the '+L+'. The market opens in '+dur(W.e-Date.now())):T('已经开盘，这里是'+L+'到开盘前的最后价格','The market has opened. These are the last prices before the open, against the '+L);
 $('ls').innerHTML=T(c.length+' 只里 '+U+' 只上涨，'+N+' 只下跌。动得最多的是'+R[c[0][0]].n+'，'+B+'。',U+' of '+c.length+' are up and '+N+' are down. The biggest move is '+R[c[0][0]].n+', '+B+'.');
 var w=bj(X[X.length-1],{month:'numeric',day:'numeric'}),l=M7.map(function(t){return R[t].n+' '+pc(chg(t))});
 $('q7').textContent=T('截至 '+w+'（北京时间），相对'+L+'，七姐妹等权平均 '+pc(m7())+'：'+l.join('，')+'。','As of '+w+' New York time, against the '+L+', the equal-weight average is '+pc(m7())+': '+l.join(', ')+'.');
 facts()}

/* ---- live ---- */
function post(b){return fetch('https://api.hyperliquid.xyz/info',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json()})}
function load(){var now=Date.now();return Promise.all(ts.map(function(t){var k=Object.keys(R[t].m).map(Number),f=k.length?Math.max.apply(0,k)-2*IV:W.s-72e5;
 return post({type:'candleSnapshot',req:{coin:D.dex+':'+R[t].coin,interval:'15m',startTime:Math.max(f,W.s-72e5),endTime:now}}).then(function(c){c.forEach(function(q){if(q.t+IV<=now)R[t].m[q.t+IV]=+q.c})}).catch(function(){})}))}
function draw(){grid();if(!X.length)return;if(CUR!==null&&CUR>=X.length)CUR=null;lines();paint();if(!busy&&!dn&&CUR===null)list();words()}
function tick(){if(document.hidden||!live())return;post({type:'metaAndAssetCtxs',dex:D.dex}).then(function(j){var M={},V={};j[0].universe.forEach(function(u,i){var k=u.name.split(':')[1];if(j[1][i]&&j[1][i].markPx){M[k]=+j[1][i].markPx;V[k]=+j[1][i].dayNtlVlm}});ts.forEach(function(t){var k=R[t].coin;if(M[k]){LV[t]=M[k];R[t].vol=V[k]}});if(!busy&&!dn)draw()}).catch(function(){})}
/* a later night than the one baked in: same roll-over as the live page, rebased on the candle at the close */
function roll(){var N=win(Date.now());if(N.s<=W.s)return load().then(draw);var o=W;W=N;return load().then(function(){var ok=0;ts.forEach(function(t){var b=null;Object.keys(R[t].m).map(Number).sort(function(a,b){return a-b}).forEach(function(k){if(k<=W.s)b=R[t].m[k]});if(b&&R[t].m[W.s]){R[t].close=R[t].direct?b:R[t].close*b/R[t].base;R[t].base=b;ok++}});if(ok<ts.length/2)W=o;draw()})}
/* ---- how earlier weekends turned out: the contracts on the last evening against the open ---- */
var hc=$('hc'),PC=['#7cd6f0','#f2b56b'];
function past(k){return D.hist.map(function(w){var v=w[2][k];if(k==='M7'){var a=M7.map(function(t){return w[2][t]}).filter(Boolean);v=a.length?[0,1].map(function(i){return a.reduce(function(s,x){return s+x[i]},0)/a.length}):null}return v&&[w[0],w[1],v[0],v[1]]}).filter(Boolean).reverse()}
function bars(w,k){var a=past(k),mx=Math.max.apply(0,a.map(function(r){return Math.max(Math.abs(r[2]),Math.abs(r[3]))}))||1,L=w<520?52:128,V=54,m=L+V+(w-L-2*V)/2,hf=(w-L-2*V)/2,rh=44,o='';
 function t(x,y,s,c,b,an){o+='<text class="n" x="'+x+'" y="'+y+'" font-size="12" fill="'+c+'"'+(b?' font-weight="700"':'')+(an?' text-anchor="'+an+'"':'')+' style="font:'+(b?700:400)+' 12px var(--num);fill:'+c+'">'+s+'</text>'}
 [T('开市前一晚的暗盘','Final evening'),T('实际开盘','Actual open')].forEach(function(n,i){var x=L+i*T(136,110);o+='<rect x="'+x+'" y="2" width="10" height="10" rx="2" style="fill:'+PC[i]+'"/>';t(x+16,11,n,'#b3b6da')});
 a.forEach(function(r,i){var y=30+i*rh,d=r[1].slice(5).replace('-','/');t(0,y+(w<520?21:21),w<520?d:r[0].slice(5).replace('-','/')+T(' 收盘 → ',' to ')+d,'#b3b6da');
  [r[2],r[3]].forEach(function(v,j){var l=Math.max(1.5,Math.abs(v)/mx*hf),x=v<0?m-l:m,q=y+3+j*17;o+='<rect x="'+x+'" y="'+q+'" width="'+l+'" height="13" rx="2" style="fill:'+PC[j]+'"/>';t(v<0?x-6:x+l+6,q+11,pc(v),'#f0f1ff',j,v<0?'end':'')})});
 var h=30+a.length*rh;o+='<rect x="'+(m-.5)+'" y="28" width="1" height="'+(h-28)+'" style="fill:#8487b3"/>';return{h:h,html:o}}
function hist(){if(!hc)return;var w=hc.clientWidth,b=bars(w,$('hs').value);hc.innerHTML='<svg width="'+w+'" height="'+b.h+'" viewBox="0 0 '+w+' '+b.h+'" role="img" aria-label="'+T('暗盘与实际开盘的对比','Contracts against the actual open')+'">'+b.html+'</svg>'}
if(hc){$('hs').onchange=hist;hist()}
/* ---- pictures to save or share: the first screen, and the ranking as it is filtered ---- */
if(Z.share){(function(){
 /* a replay in progress is cut short, a moment picked by hand stays */
 function now(){if(busy){stop();CUR=null;paint();list()}}
 function when(){var i=CUR===null?X.length-1:CUR;return bj(X[i],{month:'numeric',day:'numeric'})+T(' 北京时间，相对',' New York time, against the ')+lab()}
 function name(){var d=new Date(CUR===null?X[X.length-1]:X[CUR]).toLocaleString('sv-SE',{timeZone:SZ});return d.slice(0,16).replace(/\D/g,'')}
 function split(a){var u=0,d=0;a.forEach(function(t){var c=chg(t,CUR);if(c>0)u++;if(c<0)d++});return [u,d]}
 var h1=document.querySelector('.top h1'),hr=document.createElement('div');hr.className='ctl';hr.style.cssText='justify-content:flex-start;gap:4px 22px';h1.parentNode.insertBefore(hr,h1);hr.appendChild(h1);hr.appendChild(Z.share(head(),function(){now();var a=ts.filter(function(t){return chg(t,CUR)!==null}),n=split(a);
  return {file:head().replace(/ /g,'-')+'-'+name(),title:head()+T('：'+n[0]+' 只涨，'+n[1]+' 只跌',': '+n[0]+' up, '+n[1]+' down'),sub:when(),plot:function(w,wide){
   var R4=[[T('标普 500','S&P 500'),chg('VOO',CUR)],[T('纳指 100','Nasdaq-100'),chg('QQQ',CUR)],[T('半导体','Chips'),chg('SMH',CUR)],[T('七姐妹平均','Magnificent 7'),m7(CUR)]],o='',mh=wide?340:430,lh=wide?120:130,y=62,x=ZShare.text;
   R4.forEach(function(k,i){var p=wide?i*170:i*w/4;o+=x(p,22,pc(k[1]),wide?26:21,700,k[1]?'var(--'+cl(k[1])+')':'#f0f1ff')+x(p,41,k[0],12,400,'#b3b6da')});
   var G=Object.keys(GN).map(function(g){return {n:GN[g],k:ts.filter(function(t){return R[t].cap&&R[t].g===g}).map(function(t){return {n:t,v:area(t,!wide),c:chg(t,CUR)}})}});
   o+=shift(ZShare.map(w,mh,G,4),y);y+=mh+18;
   var l=curve(w,lh).replace(/<g id="hd">.*?<\/g>/,CUR===null?'':'<line x1="'+PX(X[CUR])+'" x2="'+PX(X[CUR])+'" y1="0" y2="'+(lh-22)+'" stroke="#fff" stroke-width="1.6"/>').replace(/<rect[^>]*transparent"\/>/,'');lines();paint();
   return {h:y+lh,html:o+shift(l,y)}}}}));
 /* everything in a drawing moved down by y; a tracer that knows no transforms reads it */
 function shift(h,y){var d=document.createElementNS('http://www.w3.org/2000/svg','svg');d.innerHTML=h;[].forEach.call(d.querySelectorAll('*'),function(e){['y','y1','y2','cy'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,+e.getAttribute(k)+y)});
  if(e.hasAttribute('d'))e.setAttribute('d',e.getAttribute('d').replace(/([ML])(-?[\d.]+) (-?[\d.]+)/g,function(_,m,a,b){return m+a+' '+(+b+y).toFixed(1)}))});return d.innerHTML}
 var B=Z.share(T('涨跌排行','Biggest moves'),function(){now();var a=order(),n=split(a),k=$('sg').querySelector('.on').textContent;
  return {file:head().replace(/ /g,'-')+T('-排行-','-moves-')+name(),title:mode?head()+T('：',': ')+k+T('，'+n[0]+' 涨 '+n[1]+' 跌',', '+n[0]+' up, '+n[1]+' down'):head()+T('：动得最多的 '+(a=a.slice(0,20)).length+' 只',': the '+a.length+' biggest moves'),sub:when(),plot:function(w,wide){
   var x=ZShare.text,b=ZShare.rect,o='',cols=wide&&a.length>8?2:1,gap=44,W=(w-gap*(cols-1))/cols,N=Math.ceil(a.length/cols),rh=wide?27:29,mx=Math.max.apply(0,a.map(function(t){return Math.abs(chg(t,CUR))}))||1;
   a.forEach(function(t,i){var c=chg(t,CUR),r=R[t],X0=Math.floor(i/N)*(W+gap),y=(i%N)*rh,nm=r.n.length>T(9,17)?t:r.n,mid=X0+W*.6,half=W*.13,L=Math.abs(c)/mx*half,co='var(--'+(c<0?'dn':'up')+')';
    o+=x(X0,y+18,nm,13,700,'#f0f1ff')+x(X0+W*.45,y+18,px(r.close*(1+c/100)),12,400,'#b3b6da','end')+b(c<0?mid-L:mid,y+7,Math.max(1.5,L),14,co,2)+b(mid-.5,y,1,rh,'#3d4178')+x(X0+W,y+18,pc(c),13,700,c?co:'#f0f1ff','end')});
   return {h:N*rh,html:o}}}});
 var g=$('sg'),d=document.createElement('div');d.className='ctl';g.parentNode.insertBefore(d,g);d.appendChild(g);d.appendChild(B);
 if(hc){var q=$('hs'),e=document.createElement('div');e.className='ctl';q.parentNode.insertBefore(e,q);e.appendChild(q);e.appendChild(Z.share(T('周末暗盘与开盘','Weekend moves and the open'),function(){var n=q.options[q.selectedIndex].text;
  return {file:T('周末暗盘-','weekend-')+q.value,title:n+T('：周末暗盘和实际开盘',': weekend contracts and the open'),sub:T('最近 '+past(q.value).length+' 个周末和假期，相对休市前收盘','The last '+past(q.value).length+' weekends and holidays, against the close before'),plot:function(w){return bars(w,q.value)}}}))}})()}
layout();draw();if(!Z.still)play(3500);
roll().then(tick);setInterval(tick,15e3);setInterval(function(){if(!document.hidden&&!busy)load().then(function(){if(!busy&&!dn)draw()})},3e5);
var rz,rw=innerWidth;addEventListener('resize',function(){clearTimeout(rz);rz=setTimeout(function(){layout();draw();hist()},150)});
})();
