
var ZHP=RE.zh,C3=['#a684e6','#7cd6f0','#f2b56b'];
function tms(s){var a=s.split('-');return Date.UTC(+a[0],(+a[1]||1)-1,+a[2]||1)}
function mlab(t,q){var d=new Date(t),y=d.getUTCFullYear(),m=d.getUTCMonth()+1;if(q)return y+'Q'+Math.ceil(m/3);return ZHP?y+'年'+m+'月':d.toLocaleString('en-US',{month:'short',year:'numeric',timeZone:'UTC'})}
function nice(lo,hi,n){var r=(hi-lo)||1,s=Math.pow(10,Math.floor(Math.log10(r/n))),k=[1,2,2.5,5,10].map(function(x){return x*s}).filter(function(x){return r/x<=n})[0]||s*10,o=[];for(var v=Math.ceil(lo/k)*k;v<=hi+1e-9;v+=k)o.push(+v.toFixed(10));return o}
function LC(el,S,o){o=o||{};if(!el)return;el.z=[S,o];S=S.filter(function(s){return s.p.length>1});var LG=S.length>1?22:0,W=el.clientWidth,H=el.clientHeight-LG,ml=o.ml||46,mr=12,mt=o.title?24:8,mb=22,iw=W-ml-mr,ih=H-mt-mb;
if(!S.length||iw<50){el.innerHTML='';return}
var x0=1/0,x1=-1/0,lo=o.zero?0:1/0,hi=o.zero?0:-1/0;S.forEach(function(s){s.p.forEach(function(q){x0=Math.min(x0,q[0]);x1=Math.max(x1,q[0]);lo=Math.min(lo,q[1]);hi=Math.max(hi,q[1])})});
var pad=(hi-lo)*.08||1;lo-=pad;hi+=pad;if(o.floor0&&lo<0&&!o.zero)lo=0;
function X(t){return ml+(t-x0)/((x1-x0)||1)*iw}function Y(v){return mt+(hi-v)/(hi-lo)*ih}
var f=o.fmt||function(v){return v.toFixed(1)},yf=o.yfmt||f,h=[];
if(o.title)h.push('<text class="ttl" x="'+ml+'" y="14">'+o.title+'</text>');
nice(lo,hi,5).forEach(function(v){if(v<lo||v>hi)return;h.push('<line class="'+(Math.abs(v)<1e-9&&o.zero?'z':'gl')+'" x1="'+ml+'" x2="'+(ml+iw)+'" y1="'+Y(v)+'" y2="'+Y(v)+'"/><text class="ax" x="'+(ml-6)+'" y="'+(Y(v)+3.5)+'" text-anchor="end">'+yf(v)+'</text>')});
var y0=new Date(x0).getUTCFullYear(),y1=new Date(x1).getUTCFullYear(),st=[1,2,5,10].filter(function(s){return (y1-y0)/s<=Math.max(3,Math.floor(iw/70))})[0]||10;
for(var y=Math.ceil(y0/st)*st;y<=y1;y+=st){var t=Date.UTC(y,0,1);if(t<x0)continue;h.push('<text class="ax" x="'+X(t)+'" y="'+(H-6)+'" text-anchor="middle">'+y+'</text>')}
S.forEach(function(s,i){var c=s.c||C3[i];h.push('<polyline fill="none" stroke="'+c+'" stroke-width="2" stroke-linejoin="round" points="'+s.p.map(function(q){return X(q[0]).toFixed(1)+','+Y(q[1]).toFixed(1)}).join(' ')+'"/>')});
h.push('<line class="cx" x1="0" x2="0" y1="'+mt+'" y2="'+(mt+ih)+'" stroke="rgba(255,255,255,.25)" style="display:none"/>');
S.forEach(function(s,i){h.push('<circle class="cd" r="4" fill="'+(s.c||C3[i])+'" stroke="#15172f" stroke-width="2" style="display:none"/>')});
h.push('<rect x="'+ml+'" y="'+mt+'" width="'+iw+'" height="'+ih+'" fill="transparent"/>');
var lg=S.length>1?'<div class="re-lgd">'+S.map(function(s,i){return'<span><i style="background:'+(s.c||C3[i])+'"></i>'+s.n+'</span>'}).join('')+'</div>':'';
el.innerHTML=lg+'<div style="position:relative;height:'+H+'px"><svg viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none">'+h.join('')+'</svg><div class="re-tip" style="display:none"></div></div>';
var sv=el.querySelector('svg'),tip=el.querySelector('.re-tip'),cx=sv.querySelector('.cx'),cd=sv.querySelectorAll('.cd');
function mv(e){var r=sv.getBoundingClientRect(),px=(e.touches?e.touches[0].clientX:e.clientX)-r.left,sx=px*W/r.width,t=x0+(sx-ml)/iw*(x1-x0),rows=[],bx=null;
S.forEach(function(s,i){var b=0,bd=1/0;s.p.forEach(function(q,j){var dd=Math.abs(q[0]-t);if(dd<bd){bd=dd;b=j}});var q=s.p[b];if(bx===null)bx=q[0];cd[i].setAttribute('cx',X(q[0]));cd[i].setAttribute('cy',Y(q[1]));cd[i].style.display='';rows.push('<div><i style="background:'+(s.c||C3[i])+'"></i>'+s.n+'<span>'+f(q[1])+'</span></div>')});
cx.setAttribute('x1',X(bx));cx.setAttribute('x2',X(bx));cx.style.display='';tip.innerHTML='<b>'+mlab(bx,o.q)+'</b>'+rows.join('');tip.style.display='';
var tw=tip.offsetWidth,lx=X(bx)*r.width/W;tip.style.left=(lx+14+tw>r.width?lx-tw-14:lx+14)+'px';tip.style.top='6px'}
function out(){tip.style.display='none';cx.style.display='none';for(var i=0;i<cd.length;i++)cd[i].style.display='none'}
sv.addEventListener('mousemove',mv);sv.addEventListener('touchmove',mv,{passive:true});sv.addEventListener('mouseleave',out)}
function P(a,from){if(a.length&&typeof a[0]==='string'){var s=a[0].split('-'),y=+s[0],m=+s[1]-1;a=a.slice(1).map(function(v,i){var k=y*12+m+i;return[Math.floor(k/12)+'-'+('0'+(k%12+1)).slice(-2),v]})}return a.filter(function(q){return !from||q[0]>=from}).map(function(q){return[tms(q[0]),q[1]]})}
function yoy(a){var o=[];for(var i=12;i<a.length;i++)o.push([a[i][0],(a[i][1]/a[i-12][1]-1)*100]);return o}
function since(y){if(!+y)return null;var d=new Date();return (d.getUTCFullYear()-y)+'-'+('0'+(d.getUTCMonth()+1)).slice(-2)}
function pctf(v){return Math.abs(v)<.05?'0.0%':(v>=0?'+':'')+v.toFixed(1)+'%'}
function segs(id,cb){var st={};document.querySelectorAll('.re-ctl[data-for="'+id+'"] .re-seg').forEach(function(g){var on=g.querySelector('.on');st[g.dataset.k]=on&&on.dataset.v;g.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;g.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});st[g.dataset.k]=b.dataset.v;cb(st)})});cb(st);var t;window.addEventListener('resize',function(){clearTimeout(t);t=setTimeout(function(){cb(st)},150)})}
function sortable(tb){tb.querySelectorAll('th').forEach(function(th){th.addEventListener('click',function(){var i=+th.dataset.i,dir=th.classList.contains('s1')?0:1,body=tb.querySelector('tbody'),rs=[].slice.call(body.rows);
tb.querySelectorAll('th').forEach(function(x){x.classList.remove('s0','s1')});th.classList.add('s'+dir);
rs.sort(function(a,b){var u=a.cells[i].dataset.v,v=b.cells[i].dataset.v;if(u===''||v==='')return u===v?0:u===''?1:-1;var nu=parseFloat(u),nv=parseFloat(v),c=isNaN(nu)||isNaN(nv)?String(u).localeCompare(v):nu-nv;return dir?-c:c});rs.forEach(function(r){body.appendChild(r)})})})}
