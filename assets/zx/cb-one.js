/* One bond's price, conversion value and premium as a picture to save or share. The chart itself is in the HTML
   (gen_cb_bonds.py), which also leaves the weekly history in #hd. */
(function(Z){var e=document.getElementById('hd'),svg=document.querySelector('.bc-svg');if(!Z.share||!e||!svg)return;
var H=JSON.parse(e.textContent),n=H.d.length,h2=svg.closest('section').querySelector('h2'),h1=document.querySelector('main h1'),px=document.querySelector('.bd-px'),CO={p:'#f0f1ff',v:'#a684e6',b:'#8f92bd',r:'#f2b56b'};
function ok(v){return v!==null&&isFinite(v)}
function step(r,k){var p=Math.pow(10,Math.floor(Math.log(r/k)/Math.LN10));return [1,2,5,10].map(function(m){return m*p}).filter(function(x){return r/x<=k})[0]}
function plot(w,wide){var MR=46,h1=wide?230:200,h2=wide?90:80,gap=34,o='';var t=H.d.map(function(s){return Date.parse(s)});function X(i){return (t[i]-t[0])/(t[n-1]-t[0])*(w-MR)}/* weekly at first, daily in the last year */
 /* one panel: its keys, its top and height, the unit of its scale */
 function panel(ks,top,h,u){var a=[],lo,hi,g,v;ks.forEach(function(k){H[k].forEach(function(x){if(ok(x))a.push(x)})});if(!a.length)return;lo=Math.min.apply(0,a);hi=Math.max.apply(0,a);g=(hi-lo)*.05||1;lo-=g;hi+=g;
  function Y(x){return top+(hi-x)/(hi-lo)*h}var st=step(hi-lo,h>150?5:3);
  for(v=Math.ceil(lo/st)*st;v<=hi;v+=st)o+='<line x1="0" x2="'+(w-MR)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="'+(v?'#23264e':'#4a4e88')+'"/><text x="'+(w-MR+8)+'" y="'+(Y(v)+4)+'">'+ +v.toFixed(2)+u+'</text>';
  ks.forEach(function(k){var d='',on=0;H[k].forEach(function(x,i){if(!ok(x)){on=0;return}d+=(on?'L':'M')+X(i).toFixed(1)+' '+Y(x).toFixed(1);on=1});o+='<path d="'+d+'" fill="none" stroke="'+CO[k]+'" stroke-width="'+(k==='p'?2.2:1.6)+'" stroke-linejoin="round"'+(k==='b'?' stroke-dasharray="4 3"':'')+'/>'})}
 panel(['b','v','p'],0,h1,'');o+='<text x="0" y="'+(h1+gap-10)+'">转股溢价率</text>';panel(['r'],h1+gap,h2,'%');
 var T=h1+gap+h2+18,last=H.d[0].slice(0,4),x0=-99,long=Date.parse(H.d[n-1])-Date.parse(H.d[0])>6e10;if(!long)last=H.d[0].slice(0,7);
 H.d.forEach(function(s,i){var k=s.slice(0,long?4:7),x=X(i);if(k!==last&&x>24&&x<w-MR-10&&x-x0>44){x0=x;o+='<text x="'+x+'" y="'+T+'" text-anchor="middle">'+k+'</text>'}last=k});
 return {h:T+4,html:o,cls:'sp'}}
Z.row(h2,Z.share(h2.textContent,function(){var c=px&&px.querySelector('span'),nm=h1.textContent.trim(),r=null;H.r.forEach(function(v){if(ok(v))r=v});
 return {file:nm.replace(/\s+/g,'-'),title:nm+'，溢价率 '+(ok(r)?r.toFixed(1)+'%':'-'),num:px?[px.firstChild.textContent.trim(),c?c.textContent.trim():'',c?getComputedStyle(c).color:'#b3b6da','元，'+H.d[n-1]]:null,
  legend:[['转债价格',CO.p],['转股价值',CO.v],['纯债价值',CO.b,1],['转股溢价率（下图）',CO.r]],plot:plot}}));
})(Z);
