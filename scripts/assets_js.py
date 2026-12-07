"""Charts for /gold/ and /btc/ (uses ZT from tools_ui.JS). Data in window.AD."""

JS = r"""
(function(){var Z=ZT.Z,$=ZT.$,D=window.AD,P=ZT.pct;
function fd(s){return Z?s.slice(0,4)+'年'+(+s.slice(5,7))+'月'+(+s.slice(8,10))+'日':s}
function money(sym,d){return function(v){return sym+ZT.grp(v,d||0)}}
function yr(ds){return function(i){return ds[i].slice(0,4)}}
function mo(ds){return function(i){return ds[i].slice(2,7)}}
function tabs(id,fn){var el=$(id);if(!el)return;el.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(el.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});fn(b.dataset.v)});}
function cut(set,years){if(!years)return set;var last=set[0][set[0].length-1],y=+last.slice(0,4)-years,lim=y+last.slice(4),i=0;
 while(i<set[0].length&&set[0][i]<lim)i++;return [set[0].slice(i),set[1].slice(i),i]}
var R=[],draw=function(){R.forEach(function(f){f()})};
var w=window.innerWidth;window.addEventListener('resize',function(){if(Math.abs(window.innerWidth-w)>30){w=window.innerWidth;draw()}});
/* main price chart: range tabs (1y daily, else weekly), optional currency tabs, optional overlay (sma) */
if($('pc')){var on=function(id,d){var b=document.querySelector('#'+id+' button.on');return b?b.dataset.v:d},st={r:on('pc_r','5'),c:on('pc_c','usd')};
 function pc(){var M=D.main[st.c],set=st.r==='1'?M.d:cut(M.w,st.r==='all'?0:+st.r),ds=set[0],sym=M.sym,
  ser=[{ys:set[1],cls:'s1'}],ov=M.ov&&st.r!=='1'?M.ov.slice(set[2]||0):null;if(ov)ser.push({ys:ov,cls:'s3'});
  ZT.line($('pc'),{n:ds.length,log:D.log&&st.r!=='1',zero:false,xfmt:(st.r==='1'||st.r==='5')?mo(ds):yr(ds),yfmt:function(v){return ZT.short(v,sym)},series:ser,
   tip:function(i){return fd(ds[i])+'<br><i class="c1"></i><b>'+sym+ZT.grp(set[1][i],M.dp||0)+'</b>'+(ov&&ov[i]?'<br><i class="c3"></i>'+(Z?'200 周均线 ':'200-week avg ')+'<b>'+sym+ZT.grp(ov[i])+'</b>':'')}})}
 tabs('pc_r',function(v){st.r=v;pc()});tabs('pc_c',function(v){st.c=v;pc()});R.push(pc)}
if($('dd')){R.push(function(){var s=D.dd;ZT.line($('dd'),{n:s[0].length,h:190,xfmt:yr(s[0]),yfmt:function(v){return P(v,0)},
 series:[{ys:s[1],cls:'a3',area:true,nodot:true},{ys:s[1],cls:'s4'}],tip:function(i){return fd(s[0][i])+'<br>'+(Z?'距前高 ':'From peak ')+'<b>'+P(s[1][i],1)+'</b>'}})})}
if($('yr')){R.push(function(){var y=D.years,v=y.map(function(k){return D.cal[k]});ZT.bars($('yr'),{n:y.length,h:210,ys:v,xfmt:function(i){return ''+y[i]},
 yfmt:function(x){return P(x,0)},cls:function(i){return v[i]>=0?'up':'dn'},tip:function(i){return y[i]+'<br><b>'+P(v[i],1,1)+'</b>'}})})}
if($('ratio')){R.push(function(){var s=D.ratio;ZT.line($('ratio'),{n:s[0].length,h:200,zero:false,xfmt:yr(s[0]),yfmt:function(v){return v.toFixed(0)},
 series:[{ys:s[1],cls:'s2'}],refs:[{y:D.ratio_med,t:(Z?'中位数 ':'Median ')+D.ratio_med.toFixed(0)}],tip:function(i){return fd(s[0][i])+'<br>'+(Z?'金银比 ':'Gold/silver ')+'<b>'+s[1][i].toFixed(1)+'</b>'}})})}
if($('real')){R.push(function(){var s=D.real,ds=s[0];
 ZT.line($('real'),{n:ds.length,h:200,log:true,xfmt:yr(ds),yfmt:function(v){return '$'+ZT.grp(v)},series:[{ys:s[1],cls:'s1'}],tip:function(i){return fd(ds[i])+'<br>'+(Z?'金价 ':'Gold ')+'<b>$'+ZT.grp(s[1][i])+'</b><br>'+(Z?'实际利率 ':'Real yield ')+'<b>'+s[2][i].toFixed(2)+'%</b>'}});
 ZT.line($('real2'),{n:ds.length,h:170,xfmt:yr(ds),yfmt:function(v){return v.toFixed(1)+'%'},series:[{ys:s[2],cls:'s2'}],tip:function(i){return fd(ds[i])+'<br>'+(Z?'10 年期实际利率 ':'10y real yield ')+'<b>'+s[2][i].toFixed(2)+'%</b>'}})})}
if($('cyc')){R.push(function(){var C=D.cycles,n=0,cls=['s5','s2','s1'];C.forEach(function(c){n=Math.max(n,c.pts.length)});
 var ser=C.map(function(c,k){var a=[];for(var i=0;i<n;i++)a.push(i<c.pts.length?c.pts[i][1]:NaN);return {ys:a,cls:cls[k]}}),day=function(i){return i*3};
 ZT.line($('cyc'),{n:n,log:true,xfmt:function(i){return (Z?'第':'d')+day(i)+(Z?'天':'')},yfmt:function(v){return v>=10?v.toFixed(0)+'×':v.toFixed(1)+'×'},series:ser,refs:[{y:1,t:Z?'减半当天':'Halving day'}],
  tip:function(i){return (Z?'减半后第 ':'Day ')+day(i)+(Z?' 天':' after halving')+C.map(function(c,k){var v=ser[k].ys[i];return isFinite(v)?'<br><i class="c'+(k===0?5:k===1?2:1)+'"></i>'+c.h.slice(0,4)+' <b>'+v.toFixed(2)+'×</b>':''}).join('')}})})}
if($('etfc')){var E=D.etfc,keys=Object.keys(E.s),cl=['s1','s2','s3','s4','s5'];R.push(function(){ZT.line($('etfc'),{n:E.dates.length,h:240,zero:false,log:!!E.log,xfmt:mo(E.dates),yfmt:function(v){return v.toFixed(0)},
 series:keys.map(function(k,j){return {ys:E.s[k].map(function(v){return v===null?NaN:v}),cls:cl[j%5]}}),refs:[{y:100,t:''}],
 tip:function(i){return fd(E.dates[i])+keys.map(function(k,j){var v=E.s[k][i];return v===null?'':'<br><i class="c'+(j%5+1)+'"></i>'+E.n[k]+' <b>'+(v-100>=0?'+':'')+(v-100).toFixed(1)+'%</b>'}).join('')}})})}
draw();
})();
"""
