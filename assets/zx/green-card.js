/* /green-card/: D.hist[FA|DF][category][area] = [[month no., value],...] counted from 2015-10; see scripts/visa_data.py. */
(function(Z){var $=Z.$,T=Z.T,zh=Z.zh,A='#a684e6',B='#7cd6f0',DAY=30.4375,n=D.n,AR=T({CN:'中国大陆',IN:'印度',MX:'墨西哥',PH:'菲律宾',ROW:'其他地区'},{CN:'mainland China',IN:'India',MX:'Mexico',PH:'the Philippines',ROW:'other countries'}),
N={EB1:['EB-1',T('杰出人才、教授、跨国高管','Priority workers')],EB2:['EB-2',T('高学历、国家利益豁免 NIW','Advanced degrees, NIW')],EB3:['EB-3',T('专业人员、技工','Professionals, skilled')],EW:[T('EB-3 其他劳工','EB-3 other'),T('不需要两年经验的工作','Unskilled workers')],EB4:['EB-4',T('特殊移民','Special immigrants')],EB5:['EB-5',T('投资移民，非预留','Investors, unreserved')],
 EB5R:[T('EB-5 乡村','EB-5 rural'),T('预留签证','Set aside')],EB5H:[T('EB-5 高失业区','EB-5 high unemp.'),T('预留签证','Set aside')],EB5I:[T('EB-5 基建','EB-5 infrastr.'),T('预留签证','Set aside')],
 F1:['F1',T('公民的成年未婚子女',"Citizens' unmarried adult children")],F2A:['F2A',T('绿卡持有人的配偶和未成年子女',"Residents' spouses, minor children")],F2B:['F2B',T('绿卡持有人的成年未婚子女',"Residents' unmarried adult children")],F3:['F3',T('公民的已婚子女',"Citizens' married children")],F4:['F4',T('公民的兄弟姐妹',"Citizens' siblings")]},
KIND={E:['EB1','EB2','EB3','EW','EB4','EB5','EB5R','EB5H','EB5I'],F:['F1','F2A','F2B','F3','F4']},S={a:zh?'CN':'IN',k:'E',c:'EB2',pd:'2024-01-01',mine:0};
try{var o=JSON.parse(localStorage.getItem('zx-gc'));if(o&&AR[o.a]&&N[o.c]&&/^\d{4}-\d\d-\d\d$/.test(o.pd))S=o}catch(e){}
function mo(s){var p=s.split('-');return (Date.UTC(+p[0],p[1]-1,+p[2])/864e5+719163)/DAY}
var ORG=mo('2015-10-01'),MN='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
function ym(i){i=Math.round(i)+2015*12+9;return [Math.floor(i/12),i%12+1]}
function mon(i){var q=ym(i);return zh?q[0]+' 年 '+q[1]+' 月':MN[q[1]-1]+' '+q[0]}
function dt(v){if(v==='C')return T('无需排队','Current');if(v==='U'||!v)return T('暂停','Paused');var p=v.split('-');return zh?p.join('/'):MN[p[1]-1]+' '+(+p[2])+', '+p[0]}
function h(k,c,a){return ((D.hist[k][c]||{})[a||S.a])||[]}
function at(k,c,i,a){var v=null;h(k,c,a).forEach(function(x){if(x[0]<=i)v=x[1]});return v}
/* where the cut-off stood each month; current counts as the month itself, unavailable keeps the last date */
function pos(k,c){var o=[],p=null,x=h(k,c),j=0,v=null;for(var i=0;i<n;i++){while(j<x.length&&x[j][0]<=i)v=x[j++][1];if(v==='C')p=ORG+i;else if(v&&v!=='U')p=mo(v);o.push(p)}return o}
function span(m){var y=Math.floor(m/12),r=Math.round(m-y*12);if(r===12){y++;r=0}if(!y&&!r)return T(Math.max(1,Math.round(m*DAY))+' 天',Math.max(1,Math.round(m*DAY))+' days');return zh?(y?y+' 年':'')+(y&&r?' ':'')+(r?r+' 个月':''):(y?y+(y>1?' years':' year'):'')+(y&&r?' ':'')+(r?r+(r>1?' months':' month'):'')}
function move(a,b){if(a===b||!a||!b)return [T('没动','no change'),''];if(b==='C')return [T('变为无需排队','now current'),'g'];if(b==='U')return [T('名额用完','ran out'),'r'];if(a==='C')return [T('开始排队','no longer current'),'r'];if(a==='U')return [T('恢复','reopened'),'g'];var d=mo(b)-mo(a);return [(d>0?T('前进 ','up '):T('倒退 ','back '))+span(Math.abs(d)),d>0?'g':'r']}
/* ---- estimate: distance / average speed since 2015, corrected by how such estimates turned out ---- */
function grp(){return S.c[0]==='F'?'F':/^(EB[123]|EW)$/.test(S.c)&&D.q[S.a]?S.a:'EB'}
function guess(k){var v=at(k,S.c,n-1),p=pos(k,S.c),pd=mo(S.pd),now=p[n-1];if(!v)return null;if(v==='C')return {done:1,cur:1};if(v!=='U'&&now>pd+1e-6)return {done:1,v:v};
 var f=0;while(p[f]===null)f++;var g=Math.max(.4,pd-now),sp=Math.max((now-p[f])/Math.max(1,n-1-f),.08),w=g/sp,Q=D.q[grp()],K=[4,18,48],x=Math.log(Math.min(48,Math.max(4,g))),i=x<Math.log(18)?0:1,t=(x-Math.log(K[i]))/(Math.log(K[i+1])-Math.log(K[i])),
 m=[0,1,2].map(function(j){var a=Q[K[i]][j],b=Q[K[i+1]][j];if(a===null||b===null)return (t<.5?a:b);return a+(b-a)*t});
 return {v:v,gap:pd-now,sp:sp,lo:Math.max(1,w*m[0]),mid:Math.max(1,w*m[1]),hi:m[2]===null?null:Math.max(1,w*m[2]),from:now}}
function both(){var b=guess('DF'),a=guess('FA');if(a&&b&&!a.done&&!b.done){a.lo=Math.max(a.lo,b.lo);a.mid=Math.max(a.mid,b.mid);if(a.hi!==null)a.hi=b.hi===null?null:Math.max(a.hi,b.hi)}return [b,a]}
var FAR=240;
function when(r){return r.done?T('已经排到','Reached'):r.mid>FAR?T('20 年以上','Over 20 years'):T('约 ','About ')+mon(n-1+r.mid)}
function range(r){return r.done?'':r.mid>FAR?T('按过去的平均速度，等待超过 20 年','At the average past speed, the wait is over 20 years'):r.hi===null||r.hi>FAR?T('最快 ','As early as ')+mon(n-1+r.lo)+T('，也可能慢很多',', possibly far later'):T('大致在 ','Roughly ')+mon(n-1+r.lo)+T('到 ',' to ')+mon(n-1+r.hi)+T('之间','')}
/* ---- all categories ---- */
function rows(){var L=KIND[S.k].filter(function(c){return at('FA',c,n-1)});var r=['EB5R','EB5H','EB5I'];if(S.k==='E'&&r.every(function(c){return at('FA',c,n-1)==='C'&&at('DF',c,n-1)==='C'}))L=L.filter(function(c){return c!=='EB5H'&&c!=='EB5I'});
 return L.map(function(c){var set=c==='EB5R'&&L.indexOf('EB5H')<0;return {c:c,n:set?T('EB-5 预留','EB-5 set-aside'):N[c][0],s:set?T('乡村、高失业区、基建','Rural, high unemp., infrastr.'):N[c][1],a:at('FA',c,n-1),b:at('DF',c,n-1),a0:at('FA',c,n-2),b0:at('DF',c,n-2)}})}
function where(v){return v==='C'?ORG+n:v==='U'||!v?null:mo(v)}
function dom(R){var lo=mo(S.pd);R.forEach(function(r){[r.a,r.b].forEach(function(v){var p=where(v);if(p!==null&&p<lo)lo=p})});lo-=6;return [lo,ORG+n]}
function ticks(d,max){var y0=Math.ceil((d[0]/12)+.02),y1=Math.floor(d[1]/12),st=1,o=[];while((y1-y0)/st>max)st=st===1?2:st===2?5:st+5;for(var y=1980;y<2060;y+=st){var p=mo(y+'-01-01');if(p>d[0]+2&&p<d[1]-2)o.push([y,p])}return o}
function lanes(){var R=rows(),d=dom(R),W=d[1]-d[0],pc=function(p){return Math.max(0,Math.min(100,(p-d[0])/W*100)).toFixed(2)+'%'},tk=ticks(d,innerWidth<900?6:12),pd=mo(S.pd),grid=tk.map(function(t){return '<u style="left:'+pc(t[1])+'"></u>'}).join('')+'<em style="left:'+pc(pd)+'"></em>';
 $('ln').innerHTML='<div class="lr h"><span>'+T('类别','Category')+'</span><span class="ax"><em style="left:'+pc(pd)+';transform:translateX('+((pd-d[0])/W>.85?'-100%':(pd-d[0])/W<.1?'0':'-50%')+')">'+T('你的优先日','Your date')+'</em>'+tk.map(function(t){return '<span style="left:'+pc(t[1])+'">'+t[0]+'</span>'}).join('')+'</span><span class="v"><i class="ka"></i>'+T('表 A','Chart A')+'</span><span class="v"><i class="kb"></i>'+T('表 B','Chart B')+'</span></div>'+
 R.map(function(r){var cell=function(v,o){var m=move(o,v);return '<span class="v"><b>'+dt(v)+'</b><small>'+m[0]+'</small></span>'},bar=function(k,v){var p=where(v);return p===null?'':'<i class="'+k+'" style="width:'+pc(p)+'"></i>'};
  return '<button class="lr'+(r.c===S.c?' on':'')+'" data-c="'+r.c+'"><span><b>'+r.n+'</b><small>'+r.s+'</small></span><span class="tr">'+grid+bar('a',r.a)+bar('b',r.b)+'</span>'+cell(r.a,r.a0)+cell(r.b,r.b0)+'</button>'}).join('')}
/* ---- one's own ---- */
function tx(x,y,s,z,b,c,a){return '<text x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'"'+(a?' text-anchor="'+a+'"':'')+' style="font:'+b+' '+z+'px var(--num);fill:'+c+'">'+s+'</text>'}
function graph(w,H,z){var R=both(),b=R[0],a=R[1],pd=mo(S.pd),far=0,L=[['FA',A,a],['DF',B,b]],vals=[pd];
 L.forEach(function(l){l[3]=pos(l[0],S.c);l[4]=l[3].map(function(p,i){return at(l[0],S.c,i)==='C'?null:p});l[4].forEach(function(p){if(p!==null)vals.push(p)});if(l[2]&&!l[2].done&&l[2].mid<=FAR)far=Math.max(far,Math.min(l[2].hi===null?l[2].mid*1.5:l[2].hi,l[2].mid*2.2,FAR))});
 var x1=n-1+Math.max(14,far*1.06),y0=Math.min.apply(0,vals)-4,y1=Math.max.apply(0,vals)+Math.max(5,(Math.max.apply(0,vals)-Math.min.apply(0,vals))*.08),l0=z*3.4,X=function(i){return l0+(w-l0-4)*i/x1},Y=function(p){return H-z*2-(H-z*2-6)*(p-y0)/(y1-y0)},o='',ys=Math.ceil((y1-y0)/12/6),xs=Math.max(1,Math.ceil(x1/12/(w/(z*5))));
 for(var y=1980;y<2060;y++){var p=mo(y+'-01-01');if(p>y0&&p<y1&&y%ys===0)o+='<line x1="'+l0+'" x2="'+w+'" y1="'+Y(p).toFixed(1)+'" y2="'+Y(p).toFixed(1)+'" stroke="#2b2e58"/>'+tx(0,Y(p)+z*.35,y,z,400,'#8f92bd');var i=(y-2015)*12-9;if(i>=0&&i<=x1&&(y-2016)%xs===0)o+=tx(X(i),H-z*.3,y,z,400,'#8f92bd','middle')}
 o+='<line x1="'+X(n-1).toFixed(1)+'" x2="'+X(n-1).toFixed(1)+'" y1="6" y2="'+(H-z*2)+'" stroke="#8f92bd" stroke-dasharray="2 4"/>'+tx(X(n-1)-6,H-z*2.6,T('现在','now'),z,400,'#b3b6da','end');
 L.forEach(function(l){var g=l[2],P='',pen=0;l[4].forEach(function(p,i){if(p===null){pen=0;return}P+=(pen?'L'+X(i).toFixed(1)+' '+Y(l[4][i-1]).toFixed(1)+'L':'M')+X(i).toFixed(1)+' '+Y(p).toFixed(1);pen=1});
  if(g&&!g.done&&g.mid<=FAR){var lim=x1,s=X(n-1),f=Y(g.from),q=Y(pd),e=X(Math.min(lim,n-1+(g.hi===null?1e4:g.hi))),m=X(Math.min(lim,n-1+g.mid));o+='<polygon points="'+[s,f,X(Math.min(lim,n-1+g.lo)),q,e,q].map(function(v){return v.toFixed(1)}).join(' ')+'" fill="'+l[1]+'" fill-opacity=".18"/>';if(n-1+g.mid<=lim)o+='<line x1="'+s.toFixed(1)+'" y1="'+f.toFixed(1)+'" x2="'+m.toFixed(1)+'" y2="'+q.toFixed(1)+'" stroke="'+l[1]+'" stroke-width="2" stroke-dasharray="5 5"/><circle cx="'+m.toFixed(1)+'" cy="'+q.toFixed(1)+'" r="5" fill="'+l[1]+'"/>'}
  o+='<path d="'+P+'" fill="none" stroke="'+l[1]+'" stroke-width="2.5" stroke-linejoin="round"/>'});
 o+='<line x1="'+l0+'" x2="'+w+'" y1="'+Y(pd).toFixed(1)+'" y2="'+Y(pd).toFixed(1)+'" stroke="#fff" stroke-width="1.5"/>'+tx(l0+4,Y(pd)-7,T('优先日 ','Priority date ')+dt(S.pd),z+1,700,'#fff');
 return {html:o,at:function(px){return Math.round((px-l0)/(w-l0-4)*x1)}}}
function gapline(r,name){if(!r)return T('这个类别没有这张表的数据。','No data for this chart.');if(r.cur)return T(name+' 现在无需排队，不看优先日。',name+' is current: any priority date qualifies.');if(r.done)return T(name+' 排到 '+dt(r.v)+'，已经过了你的优先日。',name+' stands at '+dt(r.v)+', past your date.');
 return T(name+(r.v==='U'?' 这个月名额已用完，之前排到 ':' 现在排到 '),name+(r.v==='U'?' has run out of numbers this month; it last stood at ':' stands at '))+dt(r.v==='U'?last(name):r.v)+T('，还差 ',', ')+span(Math.max(r.gap,.04))+T('。',' to go.')}
/* USCIS wants chart A this month for this kind of case */
function lock(){return (D.use||[])[S.c[0]==='F'?0:1]==='FA'}
function last(name){var k=/B$/.test(name)?'DF':'FA',v=null;h(k,S.c).forEach(function(x){if(x[1]!=='U'&&x[1]!=='C')v=x[1]});return v}
function mine(){var R=both(),nm=[T('表 B','Chart B'),T('表 A','Chart A')],hd=[T('能递 I-485（表 B）','File the I-485 (chart B)'),T('绿卡名额排到（表 A）','Green card number available (chart A)')];
 $('mt').textContent=N[S.c][0]+T('，',', ')+(S.a==='ROW'?T('其他地区出生','born in another country'):T(AR[S.a]+'出生','born in '+AR[S.a]))+T('，优先日 ',', priority date ')+dt(S.pd)+(S.mine?'':T('（举例，改成你自己的）',' (an example, enter yours)'));
 $('rs').innerHTML=R.map(function(r,i){return '<div><h3><i class="'+(i?'ka':'kb')+'"></i>'+hd[i]+'</h3><strong>'+(r?when(r):'')+'</strong><p>'+(r&&!r.done?range(r)+T('。','. '):'')+gapline(r,nm[i])+(i||!lock()?'':T('移民局这个月只看表 A，在美国境内暂时不能按表 B 递交。',' USCIS goes by chart A this month, so filing by chart B inside the US is not open now.'))+'</p></div>'}).join('');
 var el=$('ch'),w=el.clientWidth,H=w<700?300:420,G=graph(w,H,12);el.innerHTML='<svg viewBox="0 0 '+w+' '+H+'" style="height:'+H+'px" role="img" aria-label="'+T('排期走势和预估','Cut-off dates and estimate')+'">'+G.html+'</svg>';
 el.onpointermove=function(e){var i=G.at(e.clientX-el.getBoundingClientRect().left);if(i<0||i>=n)return Z.tip();if(D.miss.indexOf(i)>=0)return Z.tip(e,'<b>'+mon(i)+'</b><br>'+T('这一期公告没有收录','This bulletin is not on file'));Z.tip(e,'<b>'+mon(i)+'</b><br>'+nm[1]+' '+dt(at('FA',S.c,i))+'<br>'+nm[0]+' '+dt(at('DF',S.c,i)))};el.onpointerleave=function(){Z.tip()};
 $('ht').textContent=N[S.c][0]+T('，最近 12 期公告',': the last 12 bulletins');
 var q='<tr><th>'+T('公告','Bulletin')+'</th><th>'+nm[1]+'</th><th>'+nm[0]+'</th></tr>';for(var i=n-1;i>n-13;i--)q+='<tr><td>'+mon(i)+'</td>'+['FA','DF'].map(function(k){var v=at(k,S.c,i);return '<td><b>'+dt(v)+'</b><small>'+mini(move(at(k,S.c,i-1),v))+'</small></td>'}).join('')+'</tr>';$('hs').innerHTML=q}
/* ---- a face for each move: g laughing, r in floods of tears, none at rest. Plain shapes, so the picture can draw it too ---- */
function face(x,y,r,m){var p=function(a,b){return (x+a*r).toFixed(2)+' '+(y+b*r).toFixed(2)},K='#3a2408',ln=function(d,w){return '<path d="'+d+'" style="fill:none;stroke:'+K+';stroke-width:'+(w*r).toFixed(2)+';stroke-linecap:round;stroke-linejoin:round"/>'},fl=function(d,c){return '<path d="'+d+'" style="fill:'+c+'"/>'},dot=function(a,b,q,c){return '<circle cx="'+(x+a*r).toFixed(2)+'" cy="'+(y+b*r).toFixed(2)+'" r="'+(q*r).toFixed(2)+'" style="fill:'+c+'"/>'},
 q=function(a,b,c,d,e,f){return 'M'+p(a,b)+'Q'+p(c,d)+' '+p(e,f)},o=dot(0,0,1,'#ffcb3d');
 if(m==='g')return o+dot(-.62,.18,.16,'#ff9a5c')+dot(.62,.18,.16,'#ff9a5c')+ln(q(-.56,-.14,-.36,-.5,-.16,-.14),.12)+ln(q(.16,-.14,.36,-.5,.56,-.14),.12)+fl('M'+p(-.52,.12)+'Q'+p(0,.24)+' '+p(.52,.12)+'C'+p(.5,.96)+' '+p(-.5,.96)+' '+p(-.52,.12)+'Z',K)+fl('M'+p(-.27,.58)+'Q'+p(0,.34)+' '+p(.27,.58)+'Q'+p(0,.86)+' '+p(-.27,.58)+'Z','#ff6b6b');
 if(m==='r')return o+[-1,1].map(function(s){return fl('M'+p(s*.54,-.1)+'L'+p(s*.24,-.1)+'C'+p(s*.22,.3)+' '+p(s*.3,.6)+' '+p(s*.34,.92)+'L'+p(s*.7,.7)+'C'+p(s*.62,.4)+' '+p(s*.56,.2)+' '+p(s*.54,-.1)+'Z','#4db5ff')+ln(q(s*.62,-.2,s*.38,.04,s*.14,-.2),.12)+ln(q(s*.62,-.42,s*.4,-.6,s*.2,-.62),.08)}).join('')+fl('M'+p(-.22,.62)+'C'+p(-.26,.08)+' '+p(.26,.08)+' '+p(.22,.62)+'Q'+p(0,.74)+' '+p(-.22,.62)+'Z',K);
 return o+dot(-.34,-.14,.1,K)+dot(.34,-.14,.1,K)+ln('M'+p(-.32,.36)+'L'+p(.32,.36),.1)}
function mini(m){return (m[1]?'<svg class="em" viewBox="0 0 20 20" aria-hidden="true">'+face(10,10,9.6,m[1])+'</svg>':'')+m[0]}
/* ---- controls ---- */
function mark(id,v){[].forEach.call($(id).children,function(b){b.classList.toggle('on',b.dataset.v===v);if(b.dataset.v===v){var p=b.parentNode;if(p.scrollWidth>p.clientWidth)p.scrollLeft=b.offsetLeft-(p.clientWidth-b.offsetWidth)/2}})}
function cats(){$('cs').innerHTML=rows().map(function(r){return '<button data-v="'+r.c+'"'+(r.c===S.c?' class="on"':'')+'>'+r.n+'</button>'}).join('')}
function all(save){if(!rows().some(function(r){return r.c===S.c}))S.c=S.k==='E'?'EB2':'F2A';if(save)try{localStorage.setItem('zx-gc',JSON.stringify(S))}catch(e){}mark('ar',S.a);mark('kd',S.k);cats();mark('cs',S.c);$('pd').value=$('pd2').value=S.pd;lanes();mine()}
Z.seg($('ar'),function(v){S.a=v;all(1)});Z.seg($('kd'),function(v){S.k=v;S.c=v==='E'?'EB2':'F2A';all(1)});Z.seg($('cs'),function(v){S.c=v;all(1)});
['pd','pd2'].forEach(function(id){$(id).max=new Date().toISOString().slice(0,10);$(id).onchange=function(){var v=this.value;if(!v||v<'1985-01-01'||v>this.max)return;S.pd=v;S.mine=1;all(1)}});
$('ln').onclick=function(e){var b=e.target.closest('button');if(!b)return;S.c=b.dataset.c;all(1);$('me').scrollIntoView()};
/* ---- pictures ---- */
var DISC=T('排期每月会变，仅供参考，不是法律意见','Dates change monthly. For reference only, not legal advice'),LEG=[[T('表 A：绿卡名额排到','Chart A: final action'),A],[T('表 B：可以递交','Chart B: dates for filing'),B]];
$('cb').appendChild(Z.share(T('各类别排期','All categories'),function(){var R=rows();return {file:T('绿卡排期-','green-card-dates-')+S.a+'-'+D.last,title:T('绿卡排期：'+AR[S.a],'Green card dates: '+AR[S.a]),sub:T(mon(n-1)+'公告，'+(S.k==='E'?'职业类':'亲属类')+'。小字是比上个月的变化。',mon(n-1)+' Visa Bulletin, '+(S.k==='E'?'employment':'family')+'. Small print: change on the month.'),legend:LEG,disc:DISC,
 plot:function(w,wide){var d=dom(R),x=ZShare.text,r=ZShare.rect,o='',rh=wide?44:66,nw=wide?190:0,vw=wide?250:0,bw=w-nw-vw-(wide?24:0),X=function(p){return nw+Math.max(2,bw*(p-d[0])/(d[1]-d[0]))},top=wide?22:20,tk=ticks(d,wide?9:6);
  tk.forEach(function(t){o+=x(X(t[1]),10,t[0],11,400,'#8f92bd','middle')+r(X(t[1])-.5,top-4,1,R.length*rh,'#2b2e58')});
  R.forEach(function(q,i){var y=top+i*rh,by=y+(wide?8:38);if(i)o+=r(0,y-3,w,1,'#2b2e58');o+=x(0,y+(wide?15:14),q.n,wide?14:14,700,'#f0f1ff');if(wide)o+=x(0,y+31,q.s,11,400,'#8f92bd');
   [[q.a,q.a0,A],[q.b,q.b0,B]].forEach(function(v,j){var p=where(v[0]),R0=wide?w-(1-j)*126:w-(1-j)*116;if(p!==null)o+=r(nw,by+j*11,X(p)-nw,8,v[2],2);o+=x(R0,y+14,dt(v[0]),13,700,v[2],'end')+x(R0,y+(wide?31:28),move(v[1],v[0])[0],10.5,400,'#8f92bd','end')})});
  return {h:top+R.length*rh,html:o}}}}));
Z.row($('mh'),Z.share(T('我的排期','My date'),function(){var R=both();return {file:T('我的绿卡排期-','my-green-card-date-')+S.c+'-'+D.last,title:T('绿卡排期预估：','Green card estimate: ')+N[S.c][0],sub:(S.a==='ROW'?T('其他地区出生','Born in another country'):T(AR[S.a]+'出生','Born in '+AR[S.a]))+T('，优先日 ',', priority date ')+dt(S.pd)+T('。按 '+mon(n-1)+'公告估算。','. Based on the '+mon(n-1)+' bulletin.'),disc:DISC,
 plot:function(w,wide){var x=ZShare.text,o='',c=wide?w/2:w,H=wide?300:270,top=wide?92:172;[0,1].forEach(function(i){var X=wide?i*c:0,y=wide?0:i*84,r=R[i];o+=ZShare.rect(X,y+4,14,8,i?A:B,2)+x(X+21,y+13,i?T('绿卡名额排到（表 A）','Green card number (chart A)'):T('能递 I-485（表 B）','File the I-485 (chart B)'),12.5,500,'#b3b6da')+x(X,y+43,r?when(r):'',wide?28:26,800,'#f0f1ff')+x(X,y+63,r?(r.done?(r.cur?T('现在无需排队','Current'):T('现在排到 ','Now at ')+dt(r.v)):range(r)):'',12,400,'#b3b6da')});
  return {h:top+H,html:o+graph(w,H,11).html.replace(/<(line|path|polygon|circle|text)([^>]*)>/g,function(m){return shift(m,top)})}}}}));
/* the latest bulletin's move leads; chart A speaks first, chart B when A stood still */
Z.row($('ht'),Z.share(T('最近 12 期变动','Last 12 bulletins'),function(){var c=S.c,mv=function(k,i){return move(at(k,c,i-1),at(k,c,i))},A1=mv('FA',n-1),B1=mv('DF',n-1),M=A1[1]||!B1[1]?A1:B1,ch=[T('表 A','chart A'),T('表 B','chart B')],who=M===A1?ch[0]:ch[1],nm=N[c][0];
 return {file:T('绿卡排期变动-','green-card-move-')+c+'-'+D.last,title:M[1]?T(nm+' '+who+' '+M[0],nm+' '+who+' '+M[0]):T(nm+' 这个月没动',nm+' did not move'),sub:(S.a==='ROW'?T('其他地区出生','Born in another country'):T(AR[S.a]+'出生','Born in '+AR[S.a]))+T('，'+mon(n-1)+'签证公告。',', '+mon(n-1)+' Visa Bulletin.'),disc:DISC,
 plot:function(w,wide){var x=ZShare.text,r=ZShare.rect,o='',R=wide?74:56,fx=wide?R+6:R+2,fy=R+4,col={g:'#ffcb3d',r:'#7cc4ff','':'#b3b6da'};o+=face(fx,fy,R,M[1]);
  [['FA',A,A1],['DF',B,B1]].forEach(function(k,j){var X=wide?0:R*2+28,Y=wide?R*2+36+j*74:8+j*60;o+=r(X,Y,14,8,k[1],2)+x(X+21,Y+9,j?T('表 B：可以递交','Chart B: dates for filing'):T('表 A：绿卡名额','Chart A: final action'),12,500,'#b3b6da')+x(X,Y+(wide?38:34),dt(at(k[0],c,n-1)),wide?25:21,800,'#f0f1ff')+x(w-(wide?w-290:0),Y+(wide?38:34),k[2][0],wide?13:12,700,col[k[2][1]],'end')});
  var x0=wide?345:0,top=wide?16:R*2+46,rh=wide?26:39,ea=wide?590:248,eb=wide?795:w;o+=x(x0,top,T('公告','Bulletin'),11,400,'#8f92bd')+x(ea,top,T('表 A','Chart A'),11,400,'#8f92bd','end')+x(eb,top,T('表 B','Chart B'),11,400,'#8f92bd','end');
  for(var i=0;i<12;i++){var t=n-1-i,y=top+8+i*rh;o+=r(x0,y,w-x0,1,'#2b2e58')+x(x0,y+(wide?18:24),mon(t),12.5,i?400:700,i?'#b3b6da':'#f0f1ff');
   [['FA',ea],['DF',eb]].forEach(function(k){var m=mv(k[0],t);o+=x(k[1],y+(wide?18:17),dt(at(k[0],c,t)),13,700,'#f0f1ff','end')+(wide?x(k[1]+30,y+18,m[0],11,400,m[1]?col[m[1]]:'#8f92bd'):x(k[1],y+32,m[0],10.5,400,m[1]?col[m[1]]:'#8f92bd','end'));if(m[1])o+=wide?face(k[1]+17,y+13.5,8,m[1]):face(k[1]-(zh?98:120),y+20,10,m[1])})}
  return {h:Math.max(top+8+12*rh,wide?R*2+160:0),html:o}}}}));
/* the picture has no groups with an offset, so the graph is moved down number by number */
function shift(m,t){return m.replace(/ (y|y1|y2|cy)="([-\d.]+)"/g,function(_,k,v){return ' '+k+'="'+(+v+t)+'"'}).replace(/ points="([^"]+)"/,function(_,p){return ' points="'+p.split(' ').map(function(v,i){return i%2?+v+t:v}).join(' ')+'"'}).replace(/ d="([^"]+)"/,function(_,p){return ' d="'+p.replace(/([ML])([-\d.]+) ([-\d.]+)/g,function(_,c,x,y){return c+x+' '+(+y+t).toFixed(1)})+'"'})}
all();
var rz,rw=innerWidth;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){lanes();mine()},150)});
})(Z);
