/* First screen of the gold and bitcoin pages: price, edge-to-edge chart with range and currency switches, rulers. HD comes from gen_assets.hero(). */
(function(Z){var $=Z.$,T=Z.T,pc=Z.pc,cl=Z.cl,M=HD.main,cur='usd',rg=HD.r0,s=$('fpc');if(!s)return;
var UP=getComputedStyle(document.documentElement).getPropertyValue('--up').trim(),DN=getComputedStyle(document.documentElement).getPropertyValue('--dn').trim();
function day(d){return Z.zh?+d.slice(0,4)+' 年 '+ +d.slice(5,7)+' 月 '+ +d.slice(8,10)+' 日':new Date(d+'T12:00Z').toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})}
function set(){var m=M[cur],yr=rg==='all'?0:+rg,a=yr===1?m.d:m.w,i=0;if(yr){var l=a[0][a[0].length-1],y=(+l.slice(0,4)-yr)+l.slice(4);while(a[0][i]<y)i++}return{d:a[0].slice(i),p:a[1].slice(i),ov:yr!==1&&m.ov?m.ov.slice(i):null}}
function num(v){var m=M[cur];return m.sym+Z.fmt(v,m.dp||0)}
function draw(anim,pic){var w=pic?pic[0]:s.clientWidth,h=pic?pic[1]:s.clientHeight,q=set(),a=q.p,n=a.length-1,ov=q.ov,lo=Math.min.apply(0,a),hi=Math.max.apply(0,a),MR=w<700?58:Math.max(96,w*.044+60),lg=hi/lo>4,L=lg?Math.log:function(v){return v};
 if(ov)ov.forEach(function(v){if(v){lo=Math.min(lo,v);hi=Math.max(hi,v)}});
 var g=(L(hi)-L(lo))*.06,l0=L(lo)-g,h0=L(hi)+g,r=(a[n]/a[0]-1)*100,c=r>=0?UP:DN,o,k=[],v,e;
 function X(i){return i/n*(w-MR)}function Y(v){return 8+(h0-L(v))/(h0-l0)*(h-38)}
 function path(b){var d='';b.forEach(function(v,i){if(v)d+=(d?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)});return d}
 o='<defs><linearGradient id="hg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="'+c+'" stop-opacity=".36"/><stop offset="1" stop-color="'+c+'" stop-opacity="0"/></linearGradient></defs>';
 if(lg){for(e=Math.floor(Math.log(lo)/Math.LN10);e<8;e++)[1,2,5].forEach(function(m){k.push(m*Math.pow(10,e))});if(hi/lo>300)k=k.filter(function(v){return /^1/.test(String(v))||v<1&&/10*1$/.test(String(v))})}
 else{var st=Math.pow(10,Math.floor(Math.log((hi-lo)/4)/Math.LN10));st=[1,2,5,10].map(function(m){return m*st}).filter(function(x){return (hi-lo)/x<=5})[0];for(v=Math.ceil(lo/st)*st;v<=hi;v+=st)k.push(v)}
 k.forEach(function(v){var y=Y(v);if(y>12&&y<h-34&&Math.abs(y-Y(a[n]))>14)o+='<line x1="0" x2="'+(w-MR)+'" y1="'+y+'" y2="'+y+'" stroke="#20234a"/><text x="'+(w-MR+10)+'" y="'+(y+4)+'">'+(v<1?M[cur].sym+v:M[cur].sym+Z.fmt(v,0))+'</text>'});
 var last='',px=-99;q.d.forEach(function(d,i){var t=rg==='1'?d.slice(0,7):d.slice(0,4);if(last&&t!==last){var x=X(i);if(x>30&&x<w-MR-20&&x-px>(w<700?52:70)){px=x;o+='<text x="'+x+'" y="'+(h-6)+'" text-anchor="middle">'+(rg==='1'?(d.slice(5,7)==='01'?d.slice(0,4)+T(' 年 ',' '):'')+T(+d.slice(5,7)+' 月',new Date(d+'T12:00Z').toLocaleDateString('en-US',{month:'short',timeZone:'UTC'})):d.slice(0,4))+'</text>'}}last=t});
 o+='<path d="'+path(a)+'L'+X(n)+' '+(h-24)+'L0 '+(h-24)+'Z" fill="url(#hg)"/>'+(ov?'<path d="'+path(ov)+'" fill="none" stroke="#7cd6f0" stroke-width="1.6"/>':'')+'<path id="hpl" d="'+path(a)+'" fill="none" stroke="'+c+'" stroke-width="2.6" stroke-linejoin="round"/>';
 o+='<circle cx="'+X(n)+'" cy="'+Y(a[n])+'" r="5" fill="'+c+'"/><text x="'+(w-MR+10)+'" y="'+(Y(a[n])+4)+'" style="fill:#fff;font-weight:700">'+num(a[n])+'</text><g id="hx"></g>';
 if(pic)return o;
 s.setAttribute('viewBox','0 0 '+w+' '+h);s.innerHTML=o;
 if(anim&&!Z.still){var p=$('hpl'),len=p.getTotalLength();p.style.strokeDasharray=len;p.animate([{strokeDashoffset:len},{strokeDashoffset:0}],{duration:900,easing:'ease-out'}).onfinish=function(){p.style.strokeDasharray=''}}
 $('flg').innerHTML='<span>'+HD.rn[rg]+' <b class="'+cl(r)+'">'+(r>999?'+'+Z.fmt(r,0)+'%':pc(r,1))+'</b></span>'+(ov?'<span><i style="background:var(--sky)"></i>'+HD.ovn+'</span>':'');
 s.onpointermove=function(e){var b=s.getBoundingClientRect(),i=Math.max(0,Math.min(n,Math.round((e.clientX-b.left)/(w-MR)*n)));$('hx').innerHTML='<line x1="'+X(i)+'" x2="'+X(i)+'" y1="0" y2="'+(h-24)+'" stroke="#8487b3"/><circle cx="'+X(i)+'" cy="'+Y(a[i])+'" r="4.5" fill="#fff"/>';
  Z.tip(e,day(q.d[i])+'<br><b>'+num(a[i])+'</b>'+(ov&&ov[i]?'<br>'+HD.ovn+' '+num(ov[i]):'')+(i<n?'<br>'+T('到现在 ','since then ')+pc((a[n]/a[i]-1)*100,1):''))};
 s.onpointerleave=function(){$('hx').innerHTML='';Z.tip()}}
Z.seg($('frg'),function(v){rg=v;draw(1)});if($('fcu'))Z.seg($('fcu'),function(v){cur=v;head();draw(1)});
var P=HD.price,CH=HD.chg,when=HD.when;
function head(){$('fpr').innerHTML='<b>'+(cur==='cny'?'¥'+Z.fmt(P*HD.k,1):'$'+Z.fmt(P,HD.dp))+'</b><span class="'+cl(CH)+'">'+pc(CH)+'</span>'+(cur==='cny'?'<small>'+T('元/克','yuan per gram')+'</small>':HD.unit?'<small>'+HD.unit+'</small>':'');$('fwh').innerHTML=when}
/* bitcoin trades round the clock, so the live price is the headline; gold keeps the futures close up top and quotes spot under it */
function live(){if(document.hidden)return;fetch(HD.live,{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
 if(HD.src==='cb'){var v=+j.last;if(!(v>0)||Math.abs(v/HD.price-1)>.4)return;P=v;CH=(v/+j.open-1)*100;when=T('实时价格，涨跌是和 24 小时前比','Live price, change over 24 hours');head();return}
 var x=+j.price;if(!(x>0)||Math.abs(x/HD.price-1)>.2)return;when=HD.when+T('。现货现在 <b class="n">$'+Z.fmt(x,1)+'</b>，约合 <b class="n">¥'+Z.fmt(x*HD.k,1)+'</b> 一克','. Spot is <b class="n">$'+Z.fmt(x,1)+'</b> now');head()}).catch(function(){})}
if(Z.share)$('frg').parentNode.appendChild(Z.share(document.querySelector('.fst h1').firstChild.textContent,function(){var n=document.querySelector('.fst h1').firstChild.textContent.trim(),g=$('fpr').querySelector('span'),u=$('fpr').querySelector('small'),b=$('flg').querySelector('b').textContent,ov=$('flg').children[1];
 return {file:n.replace(/\s/g,'-').toLowerCase()+T('-走势','-price'),title:n+T('，',', ')+HD.rn[rg]+' '+b,num:[$('fpr').querySelector('b').textContent,g.textContent,getComputedStyle(g).color,(u?u.textContent+T('，',', '):'')+$('fwh').textContent.split(/。|\. /)[0]],legend:ov?[[n,s.querySelector('#hpl').getAttribute('stroke')],[HD.ovn,'#7cd6f0']]:null,
  plot:function(w,wide){var h=wide?380:290;return {h:h,html:draw(0,[w,h]),cls:'sp'}}}}));
head();draw(1);live();setInterval(live,30e3);
$('frl').innerHTML=HD.rulers.map(function(r){return '<div><h2>'+r[0]+'</h2><p>'+r[1]+'</p><div class="fbar">'+(r[3]===null?'':'<u style="left:'+r[3]+'%"></u>')+'<i style="left:'+Math.max(0,Math.min(100,r[2]))+'%"></i></div><div class="fen n">'+r[4].map(function(x){return '<em>'+x+'</em>'}).join('')+'</div></div>'}).join('');
var rw=innerWidth,rz;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){draw()},150)});
})(Z);
