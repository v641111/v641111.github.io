/* The latest session on the feature pages of gen_picks.py: a button before the others of the price chart, and the price in
   the header once it is newer than the page. The other stock pages do this in stock.js. */
(function(){var T=Z.T,m=location.pathname.match(/\/stock\/([A-Z.]+)\.html$/),sg=document.getElementById('pc_r'),box=document.getElementById('pc'),s;if(!m||!sg||!box)return;
var h4=box.closest('.uch').querySelector('h4'),was=h4.textContent,px=document.querySelector('.phero .px'),q=null,on=0,b=document.createElement('button');
b.type='button';b.dataset.v='1d';b.textContent=T('当天','1D');b.hidden=true;sg.insertBefore(b,sg.firstChild);
function usd(v){return '$'+ZT.grp(v,2)}function hm(t){return (t/60|0)+':'+('0'+t%60).slice(-2)}
function draw(){var w=ZDay.when(q);h4.textContent=T('当天走势，'+w.d,'Intraday, '+w.d);
 ZT.line(box,{n:q.t.length,zero:false,xfmt:function(i){return hm(q.t[i])},yfmt:function(v){return '$'+ZT.grp(v,q.hi-q.lo<4?2:0)},series:[{ys:q.a,cls:'s1'}],refs:[{y:q.pc,t:T('前一天收盘','Previous close')}],
  tip:function(i){return w.d+T(' 美东 ',', New York ')+hm(q.t[i])+'<br><b>'+usd(q.a[i])+'</b> '+Z.pc((q.a[i]/q.pc-1)*100)}})}
function pick(){on=1;[].forEach.call(sg.children,function(x){x.classList.toggle('on',x===b)});draw()}
/* before the page's own listener, which does not know this button */
sg.addEventListener('click',function(e){var x=e.target.closest('button');if(!x)return;if(x===b){e.stopImmediatePropagation();pick()}else{on=0;h4.textContent=was}},true);
addEventListener('resize',function(){if(on)setTimeout(draw,60)});
s=document.createElement('script');s.src='/assets/zx/day.js?n=1';s.onload=function(){ZDay('us'+m[1],function(v){if(!v)return;q=v;b.hidden=false;if(on)draw();
 var k=px&&px.querySelector('small'),old=k&&(k.textContent.match(/\d{4}-\d\d-\d\d/)||[])[0];if(!k)return;
 if(old&&(v.d>old||v.d===old&&!v.end)){px.querySelector('b').textContent=usd(v.v);px.querySelector('em').innerHTML='<span class="'+(v.chg>0?'up':v.chg<0?'dn':'')+'">'+Z.pc(v.chg)+'</span>';k.textContent=ZDay.when(v).s}
 if(!px.querySelector('a')){var a=document.createElement('a');a.href='#bt';a.textContent=T('看当天走势','See the day');a.style.cssText='display:inline-block;margin-top:6px;font-size:13px';a.onclick=pick;px.appendChild(a)}})};document.head.appendChild(s)})();
