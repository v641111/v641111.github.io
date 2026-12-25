/* First screen of the US house-price page: every dot is a patch of the country, coloured by its median asking price.
   Dots come from home-data.js (HS.home: [lat, lon, price in $1000] on a 0.3 degree grid). */
(function(Z){var c=document.getElementById('rmap');if(!c||typeof HS==='undefined')return;var T=Z.T,rad=Math.PI/180,pts,hs=[[58,58,120],[138,111,220],[124,214,240],[255,255,255]];
function al(lo,la){var n=.6029,C=1.3488,r=Math.sqrt(C-2*n*Math.sin(la*rad))/n,r0=Math.sqrt(C-2*n*Math.sin(37.5*rad))/n,t=n*(lo+96)*rad;return[r*Math.sin(t),r0-r*Math.cos(t)]}
function draw(hot){var k=Math.min(2,devicePixelRatio||1),w=c.clientWidth,h=c.clientHeight,g=c.getContext('2d'),small=w<900,sc=small?Math.min(w/.84,h/.53):Math.min(w*.62/.84,h/.55),cx=small?w/2:w-sc*.45,cy=h/2;
 c.width=w*k;c.height=h*k;g.scale(k,k);pts=[];
 HS.home.slice().sort(function(a,b){return a[2]-b[2]}).forEach(function(p){var q=al(p[1]*.3,p[0]*.3),t=Math.max(0,Math.min(1,Math.log(p[2]/200)/Math.log(5)))*3,i=Math.min(2,Math.floor(t)),f=t-i,a=hs[i],b=hs[i+1],x=cx+q[0]*sc,y=cy-q[1]*sc+6;pts.push([x,y,p]);
  g.fillStyle='rgb('+[0,1,2].map(function(z){return Math.round(Z.mix(a[z],b[z],f))}).join(',')+')';g.beginPath();g.arc(x,y,sc*.0021*(1+t*.16),0,7);g.fill()});
 if(hot){g.strokeStyle='#fff';g.lineWidth=2;g.beginPath();g.arc(hot[0],hot[1],sc*.0021*2.6,0,7);g.stroke()}}
draw();var last;
c.onpointermove=function(e){var r=c.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,n=null,d=196;pts.forEach(function(p){var q=(p[0]-x)*(p[0]-x)+(p[1]-y)*(p[1]-y);if(q<d){d=q;n=p}});
 if(n&&last!==n[2]){last=n[2];draw(n)}else if(!n&&last){last=null;draw()}
 c.style.cursor=n?'pointer':'';Z.tip(e,n&&T('这一小片的挂牌中位价 ','Median asking price here ')+'<b>$'+Z.fmt(n[2]*1000,0)+'</b>'+(Z.zh?'<br>点一下看可缩放的地图':'<br>Click for the zoomable map'))};
c.onpointerleave=function(){Z.tip();if(last){last=null;draw()}};c.onclick=function(){if(last)location.href=HD.map};
var rw=innerWidth,rz;addEventListener('resize',function(){if(innerWidth===rw)return;rw=innerWidth;clearTimeout(rz);rz=setTimeout(draw,150)});
})(Z);
