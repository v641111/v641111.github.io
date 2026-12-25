/* The history chart of the fear index (index above, S&P 500 below, one time axis) and the pictures to share. D is the page's data. */
(function(){var T=Z.T,$=Z.$,box=$('ch'),rg='0',RED='#ff6464',SKY='#7cd6f0',DIM='#8f92bd';
function col(v){return D.cols[Math.min(4,Math.floor(v/20))]}
function word(v){return D.words[Math.min(4,Math.floor(v/20))]}
function cut(){var A=rg==='0'?D.m:D.y,f=rg==='1'?Math.max(0,D.y.d.length-252):0;return {d:A.d.slice(f),v:A.v.slice(f),s:A.s.slice(f)}}
function txt(x,y,s,a,c,z){return '<text x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" style="text-anchor:'+(a||'start')+';fill:'+(c||DIM)+';font-size:'+(z||12)+'px">'+s+'</text>'}
/* everything inside an <svg> w wide and h high; m keeps the measures for the pointer */
function draw(w,h,m){var A=cut(),n=A.v.length,R=40,pw=w-R,h1=h*.56,g=30,y2=h1+g,h2=h-y2-24,o='',i,
 all=rg==='0',bw=pw/n,X=function(i){return all?(i+.5)*bw:i/(n-1)*pw},Y=function(v){return 6+(1-v/100)*(h1-6)},lo=Math.log(Math.min.apply(0,A.s)),hi=Math.log(Math.max.apply(0,A.s)),S=function(v){return y2+(1-(Math.log(v)-lo)/(hi-lo))*h2},
 at=function(d){var a=0,b=n;while(a<b){var c=(a+b)>>1;if(A.d[c]<d)a=c+1;else b=c}return a};
 if(!all)D.eps.forEach(function(e){if(e[1]&&e[1]<=A.d[0])return;var a=X(at(e[0])),b=e[1]?X(Math.min(n-1,at(e[1]))):pw;o+='<rect x="'+a.toFixed(1)+'" y="6" width="'+Math.max(1.5,b-a).toFixed(1)+'" height="'+(h-30).toFixed(1)+'" style="fill:'+RED+';fill-opacity:.2"/>'});
 [0,20,40,60,80,100].forEach(function(v){o+='<line x1="0" x2="'+pw+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'" style="stroke:'+(v===80?RED:'#262852')+';stroke-width:1'+(v===80?';stroke-dasharray:4,4':'')+'"/>'+txt(w,Y(v)+4,v,'end',v===80?RED:DIM)});
 var yr=0,last=-99,few=n>260||all;
 A.d.forEach(function(d,i){var k=few?d.slice(0,4):d.slice(0,7);if(k===yr)return;var f=!yr;yr=k;if(f)return;var x=X(i);if(x-last<(few?44:52)||x>pw-16)return;last=x;o+=txt(x,h-4,few?k:T(+k.slice(5)+' 月',['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+k.slice(5)-1]),'middle')});
 function line(a,f,c,z){return '<polyline points="'+a.map(function(v,i){return X(i).toFixed(1)+','+f(v).toFixed(1)}).join(' ')+'" style="fill:none;stroke:'+c+';stroke-width:'+z+';stroke-linejoin:round"/>'}
 o+=all?A.v.map(function(v,i){return '<rect x="'+(i*bw+bw*.12).toFixed(1)+'" y="'+Y(v).toFixed(1)+'" width="'+(bw*.76).toFixed(1)+'" height="'+(Y(0)-Y(v)).toFixed(1)+'" style="fill:'+col(v)+'"/>'}).join(''):line(A.v,Y,'#f0f1ff',1.7);o+=line(A.s,S,SKY,1.8);
 var ch=(A.s[n-1]/A.s[0]-1)*100;if(!all)o+='<circle cx="'+pw+'" cy="'+Y(A.v[n-1]).toFixed(1)+'" r="4.5" style="fill:'+col(A.v[n-1])+'"/>';o+='<circle cx="'+X(n-1)+'" cy="'+S(A.s[n-1]).toFixed(1)+'" r="4" style="fill:'+SKY+'"/>';
 o+=txt(0,y2-8,T('标普 500，这段时间 ','S&amp;P 500, over this span ')+Z.pc(ch,0),'start',SKY,12);
 if(m){m.A=A;m.X=X;m.Y=Y;m.S=S;m.n=n;m.pw=pw;m.h=h}return o}
var M={};
function show(){var w=box.clientWidth,h=box.clientHeight;box.innerHTML='<svg role="img" aria-label="'+T('恐慌指数与标普 500 历史走势','History of the fear index and the S&P 500')+'">'+draw(w,h,M)+'<g id="hv"></g></svg>';
 var s=box.firstChild,hv=$('hv');
 s.onpointermove=function(e){var r=s.getBoundingClientRect(),f=(e.clientX-r.left)/M.pw,i=Math.max(0,Math.min(M.n-1,rg==='0'?Math.floor(f*M.n):Math.round(f*(M.n-1)))),x=M.X(i),v=M.A.v[i];
  hv.innerHTML='<line x1="'+x+'" x2="'+x+'" y1="6" y2="'+(M.h-24)+'" style="stroke:#8f92bd"/><circle cx="'+x+'" cy="'+M.Y(v)+'" r="4" style="fill:'+col(v)+'"/><circle cx="'+x+'" cy="'+M.S(M.A.s[i])+'" r="4" style="fill:'+SKY+'"/>';
  Z.tip(e,'<b>'+M.A.d[i]+'</b><br>'+(rg==='0'?T('当月最高 ','Highest that month '):T('恐慌指数 ','Fear index '))+Math.round(v)+T('，',', ')+word(v)+'<br>'+T('标普 500 到最新 ','S&amp;P 500 since then ')+Z.pc((M.A.s[M.n-1]/M.A.s[i]-1)*100,1))};
 s.onpointerleave=function(){hv.innerHTML='';Z.tip()}}
/* the colour keys: [words, colour, height] */
function keys(){return rg==='0'?[[T('恐慌指数，每月最高','Fear index, highest each month'),D.cols[4],12]]:[[T('恐慌指数','Fear index'),'#f0f1ff',3],[T('到过 80 的时段','Spells that reached 80'),'#8a4152',12]]}
function lg(){var k=keys();['k1','k2'].forEach(function(e,i){$(e).innerHTML=k[i]?'<i style="background:'+k[i][1]+';height:'+k[i][2]+'px"></i>'+k[i][0]:''})}
lg();show();Z.seg($('rg'),function(v){rg=v;lg();show()});
var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;show()}});
/* ---- pictures ---- */
if(!Z.share)return;
function say(e){return e.textContent.replace(/\s+/g,' ').trim()}
var h1=say(document.querySelector('h1')),stamp=D.asof+T(' 收盘',' close'),num=function(){return [String(Math.round(D.now)),word(D.now),col(D.now),stamp+T('，0 最亢奋，100 最恐慌','; 0 euphoric, 100 panic')]};
function parts(w,wide){return ZShare.rows(w,[].map.call($('pts').children,function(r){var s=r.querySelector('span'),v=+say(r.querySelector('b'));return {n:s.firstChild.textContent,s:wide?say(s.querySelector('em')):'',v:v/100,t:String(v),c:col(v)}}),wide,{lab:220,val:60})}
$('st').parentNode.insertBefore(Z.share(h1,function(){return {file:'zx-fear-index-'+D.asof,title:h1,num:num(),sub:say($('st')),plot:parts}}),$('at'));
var hh=document.querySelector('.hs h2');Z.row(hh,Z.share(say(hh),function(){return {file:'zx-fear-index-history-'+D.asof,title:say(hh),num:num(),
 legend:keys().map(function(k){return [k[0],k[1]]}).concat([[T('标普 500','S&P 500'),SKY]]),plot:function(w,wide){var h=wide?400:380;return {h:h,html:draw(w,h),cls:'',box:'ch'}}}}));
var bh=document.querySelector('.bn h2');Z.row(bh,Z.share(say(bh),function(){var mx=Math.max.apply(0,D.bands.map(function(b){return b[2]}));return {file:'zx-fear-index-after-'+D.asof,title:say(bh),sub:say(document.querySelector('.bn .sub')),
 plot:function(w,wide){return ZShare.rows(w,D.bands.map(function(b,i){return {n:i===5?T('随便哪天买','Any day'):T('指数 ','Index ')+b[0]+'–'+b[1]+' '+D.words[i],s:wide?T('一年后赚钱的比例 ','up a year later ')+b[3]+'%':'',v:Math.max(0,b[2]/mx),t:Z.pc(b[2],1),c:i===5?'#6a62c4':D.cols[i]}}).reverse(),wide,{lab:220,val:90})}}}))
})();
