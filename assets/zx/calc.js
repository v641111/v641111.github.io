/* Shared by the calculators: number formats, controls kept in the address, sliders, and shapes drawn as plain strings so
   the shared picture (share.js) can use the same ones. */
var K=(function(Z){var $=Z.$,T=Z.T,zh=Z.zh,o={TX:'#f0f1ff',MID:'#b3b6da',DIM:'#8487b3',RULE:'#2b2e58',INK:'#0c0d20',SKY:'#7cd6f0',AMB:'#f2b56b',VIO:'#9b72e8',BLU:'#2b9fc4',UP:zh?'#ff5f6e':'#2ecf90',DN:zh?'#2ecf90':'#ff5f6e'};
o.num=function(i){return parseFloat($(i).value.replace(/[^\d.\-]/g,''))||0};
o.sym=function(){return $('cur')?$('cur').value:'$'};
/* a fraction as a percentage */
o.P=function(v,d,s){d=d==null?1:d;if(!isFinite(v))return '—';var x=(v*100).toFixed(d);if(+x===0)x=(0).toFixed(d);return (v<0&&+x?'−':s&&+x>0?'+':'')+x.replace('-','')+'%'};
/* money, short: 628 万, 6.28M */
o.M=function(v,s){s=s==null?o.sym():s;var a=Math.abs(v),t;if(zh)t=a>=1e12?(a/1e12).toFixed(2)+' 万亿':a>=1e8?(a/1e8).toFixed(2)+' 亿':a>=1e4?(a/1e4).toFixed(a>=1e6?0:1)+' 万':Z.fmt(a,0);else t=a>=1e12?(a/1e12).toFixed(2)+'T':a>=1e9?(a/1e9).toFixed(2)+'B':a>=1e6?(a/1e6).toFixed(2)+'M':a>=1e4?Z.fmt(a/1e3,0)+'K':Z.fmt(a,0);
 return (v<0?'−':'')+s+t.replace(/(\.\d*?)0+(?=\D*$)/,'$1').replace(/\.(?=\D*$)/,'')};
o.F=function(v,s){return (v<0?'−':'')+(s==null?o.sym():s)+Z.fmt(Math.abs(v),0)};
o.tx=function(x,y,s,z,b,col,a){return '<text x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'"'+(a?' text-anchor="'+a+'"':'')+' style="font:'+b+' '+z+'px var(--num);fill:'+col+'">'+String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</text>'};
o.ln=function(x,y,X,Y,col,w,d){return '<line x1="'+x.toFixed(1)+'" y1="'+y.toFixed(1)+'" x2="'+X.toFixed(1)+'" y2="'+Y.toFixed(1)+'" style="stroke:'+col+';stroke-width:'+(w||1)+(d?';stroke-dasharray:'+d:'')+'"/>'};
o.bx=function(x,y,w,h,col,r,st){return '<rect x="'+x.toFixed(1)+'" y="'+y.toFixed(1)+'" width="'+Math.max(0,w).toFixed(1)+'" height="'+Math.max(0,h).toFixed(1)+'" rx="'+(r||0)+'" style="fill:'+col+(st||'')+'"/>'};
o.pts=function(a){return a.map(function(p){return p[0].toFixed(1)+' '+p[1].toFixed(1)}).join('L')};
o.path=function(a,col,w,st){return '<path d="M'+o.pts(a)+'" style="fill:none;stroke:'+col+';stroke-width:'+w+';stroke-linejoin:round'+(st||'')+'"/>'};
/* between an upper line and a lower one */
o.area=function(a,b,col,st){return '<path d="M'+o.pts(a)+'L'+o.pts(b.slice().reverse())+'Z" style="fill:'+col+(st||'')+'"/>'};
/* a round step that gives about k steps up to m */
o.nice=function(m,k){var p=Math.pow(10,Math.floor(Math.log(m/k)/Math.LN10)),q=m/k/p;return p*(q>5?10:q>2?5:q>1?2:1)};
o.wide=function(s,z){return String(s).replace(/[^\x00-\x7f]/g,'aa').length*z*.55};
/* labels that must not run into each other: free(box) keeps the box when nothing is there yet */
/* a long answer gets smaller instead of running under the button beside it */
o.fit=function(e){e.style.fontSize='';var k=e.clientWidth/e.scrollWidth;if(k&&k<1)e.style.fontSize=(parseFloat(getComputedStyle(e).fontSize)*k*.98).toFixed(1)+'px';if(!o.ok&&document.fonts){o.ok=1;document.fonts.ready.then(function(){o.fit(e)})}};
o.room=function(w,h){var B=[];return {put:function(b){B.push(b)},free:function(b){var ok=b[0]>=0&&b[2]<=w&&b[1]>=0&&b[3]<=h&&!B.some(function(c){return b[0]<c[2]&&b[2]>c[0]&&b[1]<c[3]&&b[3]>c[1]});if(ok)B.push(b);return ok}}};
o.put=function(i,q,w){var s=$(i);s.setAttribute('viewBox','0 0 '+w+' '+q.h);s.style.height=q.h+'px';s.innerHTML=q.html};
o.wd=function(i){return $(i).parentNode.clientWidth};
/* a chart that is drawn from left to right when its question changes */
o.sweep=function(e,fresh){if(!fresh)return;e.classList.remove('go2');void e.getBoundingClientRect();e.classList.add('go2')};
/* only the last call in a frame counts */
o.soon=function(fn){var t=0;return function(){if(!t)t=requestAnimationFrame(function(){t=0;fn()})}};
o.onwidth=function(fn){var w=innerWidth;addEventListener('resize',function(){if(innerWidth!==w){w=innerWidth;fn()}})};
o.pic=function(k,label,file,spec){$('b_'+k).appendChild(Z.share(label,function(){var s=spec();if(typeof s!=='string')s.file=file+'-'+k;return s}))};

/* Controls by id. A money field shows commas; a field with data-s moves by that much with the arrow keys; #r_<id> is its slider.
   fn(fresh) runs on every change; what differs from the page's own values goes into the address, except ids skip() names. */
var MS=[1,1.5,2,2.5,3,4,5,6,8];
function steps(lo,hi){var a=[0];for(var e=lo;e<=hi;e*=10)MS.forEach(function(m){if(m*e<=hi)a.push(m*e)});return a}
o.state=function(ids,fn,skip){var def={},kt=0,last=null,run=o.soon(function(){fn();after()});
 function isM(e){return e.dataset.m}
 function val(i){var e=$(i);return e.tagName==='SELECT'?e.value:String(o.num(i))}
 function show(e,v){e.value=isM(e)?Z.fmt(v,0):v}
 function fit(e){if(e.tagName==='INPUT')e.style.width=Math.max(isM(e)?3:1.4,e.value.length)+(isM(e)?.6:.4)+'ch'}
 function slider(i){var r=$('r_'+i);if(!r)return;var v=o.num(i),A=r.A,x=v;if(A){x=0;A.forEach(function(q,j){if(Math.abs(q-v)<Math.abs(A[x]-v))x=j})}r.value=x;r.style.setProperty('--v',((r.value-r.min)/(r.max-r.min)*100).toFixed(1)+'%')}
 function after(){ids.forEach(function(i){fit($(i));slider(i)});var s=document.querySelectorAll('.cy');if($('cur'))[].forEach.call(s,function(e){e.textContent=o.sym()});clearTimeout(kt);kt=setTimeout(keep,350)}
 function keep(){var q=new URLSearchParams(location.search);ids.forEach(function(i){var v=val(i);if(v===def[i]||skip&&skip(i))q.delete(i);else q.set(i,v)});var s=q.toString();if(s!==last){last=s;history.replaceState(null,'',location.pathname+(s?'?'+s:''))}}
 var q=new URLSearchParams(location.search);
 ids.forEach(function(i){var e=$(i),v=q.get(i);def[i]=val(i);
  if(e.tagName==='SELECT'){if(v&&[].some.call(e.options,function(x){return x.value===v}))e.value=v;e.addEventListener('change',function(){fn(true);after()});return}
  if(v!==null&&isFinite(parseFloat(v)))show(e,parseFloat(v));
  e.addEventListener('input',function(){fit(e);run()});e.addEventListener('blur',function(){if(!e.readOnly)show(e,o.num(i));fit(e)});
  e.addEventListener('keydown',function(k){var d=k.key==='ArrowUp'?1:k.key==='ArrowDown'?-1:0;if(!d||e.readOnly)return;k.preventDefault();var s=+e.dataset.s||Math.max(100,Math.pow(10,Math.floor(Math.log(Math.max(1,o.num(i)))/Math.LN10)-1));show(e,Math.max(0,+(o.num(i)+d*s).toFixed(4)));run()});
  var r=$('r_'+i);if(r){if(r.dataset.m){var d=+def[i]||1000,u=Math.pow(10,Math.floor(Math.log(d)/Math.LN10));r.A=steps(u/10,u*100);r.min=0;r.max=r.A.length-1;r.step=1}r.addEventListener('input',function(){show(e,r.A?r.A[+r.value]:+r.value);run()})}});
 fn(true);after();
 return {set:function(i,v){var e=$(i);if(e.tagName==='SELECT')e.value=v;else show(e,v)},go:function(){fn(true);after()}}};
return o})(Z);
