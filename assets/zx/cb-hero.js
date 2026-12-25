/* First screen of the convertible-bond page: every bond by price and premium. HD.b: [name, price, premium, code, rating group, rating, double-low]. */
(function(Z){var s=document.getElementById('cbh');if(!s)return;var T=Z.T,B=HD.b,CO=['#7cd6f0','#a684e6','#f2b56b','#e08bc6'],on=-1;
function draw(pic){var w=pic?pic[0]:s.clientWidth,h=pic?pic[1]:s.clientHeight,small=w<700,x0=80,x1=small?200:240,y0=-20,y1=150,L=small?46:Math.max(60,w*.044+34),R=small?14:w*.044,Bm=46,o='';
 function x(v){return L+(Math.max(x0,Math.min(x1,v))-x0)/(x1-x0)*(w-L-R)}function y(v){return h-Bm-(Math.max(y0,Math.min(y1,v))-y0)/(y1-y0)*(h-Bm-16)}
 o+='<rect x="'+x(x0)+'" y="'+y(30)+'" width="'+(x(115)-x(x0))+'" height="'+(y(y0)-y(30))+'" fill="#a684e6" opacity=".1"/><text x="'+(x(x0)+12)+'" y="'+(y(y0)-12)+'" style="fill:#c3aef0">'+T(small?'双低区':'双低区：价格低于 115，溢价低于 30%',small?'Double-low':'Double-low zone: under 115, premium under 30%')+'</text>';
 for(var v=x0;v<=x1;v+=20)o+='<line x1="'+x(v)+'" x2="'+x(v)+'" y1="12" y2="'+(h-Bm)+'" stroke="'+(v===100?'#4a4e88':'#1d1f42')+'"/>'+(small&&v%40?'':'<text x="'+x(v)+'" y="'+(h-Bm+18)+'" text-anchor="middle">'+v+'</text>');
 for(v=0;v<=y1;v+=50)o+='<line x1="'+L+'" x2="'+(w-R)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="'+(v?'#1d1f42':'#4a4e88')+'"/><text x="'+(L-8)+'" y="'+(y(v)+4)+'" text-anchor="end">'+v+'%</text>';
 o+='<text x="'+(w-R)+'" y="'+(h-8)+'" text-anchor="end">'+T('价格（元）→','Price, yuan →')+'</text><text x="'+(L+8)+'" y="22">'+T('↑ 转股溢价率','↑ Premium over the shares')+'</text>';
 B.forEach(function(b){b.x=x(b[1]);b.y=y(b[2]);var out=b[1]>x1||b[2]>y1||b[2]<y0;o+='<circle cx="'+b.x.toFixed(1)+'" cy="'+b.y.toFixed(1)+'" r="'+(small?3.6:5.5)+'" fill="'+CO[b[4]]+'" opacity="'+(on>=0&&on!==b[4]?.1:out?.4:.85)+'"/>'});
 if(pic)return o;
 s.setAttribute('viewBox','0 0 '+w+' '+h);s.innerHTML=o+'<circle id="cbo" r="9" fill="none" stroke="#fff" stroke-width="2" style="display:none"/>'}
draw();
if(Z.share)document.querySelector('.fctl').appendChild(Z.share(T('可转债','Convertible bonds'),function(){var q=document.querySelector('.fpr b').textContent,k=[].slice.call(document.getElementById('cbg').children);
 return {file:T('可转债-价格和溢价率','convertible-bonds'),title:T(B.length+' 只可转债，价格和溢价率',B.length+' convertible bonds, price and premium'),num:[q,'','#b3b6da',T('元，全市场价格中位数','yuan, the median price')],sub:T('左下角又便宜、又跟得上正股；右上角价格高、溢价也高。','Bottom left is cheap and tracks the share; top right is dear on both counts.'),
  legend:k.map(function(b,i){return [b.textContent.trim(),CO[i]]}).filter(function(_,i){return on<0||on===i}),plot:function(w,wide){var h=wide?400:400,o=draw([w,h]);draw();return {h:h,html:o,cls:'sp'}}}}));
s.onpointermove=function(e){var r=s.getBoundingClientRect(),px=e.clientX-r.left,py=e.clientY-r.top,n=null,d=400;B.forEach(function(b){if(on>=0&&on!==b[4])return;var q=(b.x-px)*(b.x-px)+(b.y-py)*(b.y-py);if(q<d){d=q;n=b}});s.n=n;s.style.cursor=n?'pointer':'default';
 var o=document.getElementById('cbo');o.style.display=n?'':'none';if(n){o.setAttribute('cx',n.x);o.setAttribute('cy',n.y)}
 Z.tip(e,n&&'<b>'+n[0]+'</b> '+n[5]+'<br>'+T('价格 '+n[1]+' 元<br>溢价率 '+n[2]+'%<br>双低值 '+n[6],'Price '+n[1]+'<br>Premium '+n[2]+'%<br>Double-low '+n[6]))};
s.onpointerleave=function(){Z.tip();document.getElementById('cbo').style.display='none'};s.onclick=function(){if(s.n)location.href='/zh/cb/'+s.n[3]+'/'};
var g=document.getElementById('cbg');g.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;on=on===+b.dataset.v?-1:+b.dataset.v;[].forEach.call(g.children,function(x){x.classList.toggle('off',on>=0&&+x.dataset.v!==on);x.setAttribute('aria-pressed',+x.dataset.v===on)});draw()});
var rw=innerWidth,rz;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(function(){draw()},150)});
})(Z);
