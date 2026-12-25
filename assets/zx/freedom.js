/* /calculator/freedom.html. A year's spending is taken out at the start of the year, the rest grows; spending rises
   every year. scripts/gen_freedom.py holds the same sums for the questions below the table. */
(function(Z){var $=Z.$,T=Z.T,zh=Z.zh,S={w:D.w,s:D.s,g:D.g,i:D.i};
function years(w,s,g,i){var r=(1+g/100)/(1+i/100);if(r>1&&(w-s)*r>=w-1e-9)return Infinity;for(var n=0;n<100;n++){if(w<s-1e-9)return n;w=(w-s)*r}return 100}
/* money needed for n years, and for ever, when spending s */
function need(n,s,g,i){var r=(1+g/100)/(1+i/100),t=0,f=1;for(var k=0;k<n;k++){t+=s*f;f/=r}return t}
function ever(s,g,i){var r=(1+g/100)/(1+i/100);return r>1?s*r/(r-1):null}
/* zh counts in 万, en in dollars */
function three(v){return +v.toPrecision(3)}
function money(v){if(zh){v=three(v);return v>=1e4?+(v/1e4).toFixed(2)+' 亿':v.toLocaleString('en-US')+' 万'}return '$'+three(v).toLocaleString('en-US')}
function tick(v){if(zh)return v>=1e4?+(v/1e4).toFixed(2)+'亿':+v.toFixed(1)+'万';return '$'+(v>=1e6?+(v/1e6).toFixed(2)+'M':+(v/1e3).toFixed(1)+'K')}
function cell(n){return n===Infinity?T('永远','∞'):n>=100?'99+':n<1?'<1':String(n)}
function full(n){return n===Infinity?T('花不完','never runs out'):n>=100?T('99 年以上','over 99 years'):n<1?T('不到 1 年','under a year'):n+T(' 年',n===1?' year':' years')}
/* one hue from dark to light over the years; money that never runs out gets the sky blue */
function hue(n){if(n===Infinity)return ['#7cd6f0','#0c0d20'];var t=Math.pow(Math.min(n,60)/60,.75),a=[32,35,74],b=[190,164,244];return ['rgb('+a.map(function(v,k){return Math.round(v+(b[k]-v)*t)}).join(',')+')',t>.68?'#0c0d20':'#f0f1ff']}
function mine(L,v){return L.indexOf(v)>=0||!(v>0)?L:L.concat(v).sort(function(a,b){return a-b})}
function table(){var W=mine(D.W,S.w),C=mine(D.S,S.s);
 $('tb').innerHTML='<thead><tr><th></th>'+C.map(function(c){return '<th'+(c===S.s?' class="me"':'')+'>'+tick(c).replace(/[$万]/,'<i>$&</i>')+'</th>'}).join('')+'</tr></thead><tbody>'+W.map(function(w){return '<tr><th'+(w===S.w?' class="me"':'')+'>'+tick(w)+'</th>'+C.map(function(c){var n=years(w,c,S.g,S.i),h=hue(n);
  return '<td'+(w===S.w&&c===S.s?' class="me"':'')+'><button type="button" data-w="'+w+'" data-s="'+c+'" style="background:'+h[0]+';color:'+h[1]+'" aria-label="'+T('有 '+money(w)+'，每年花 '+money(c)+'：'+full(n),money(w)+', spending '+money(c)+' a year: '+full(n))+'">'+cell(n)+'</button></td>'}).join('')+'</tr>'}).join('')+'</tbody>'}
function answer(){$('go').textContent=S.g+'%';$('io').textContent=S.i+'%';if(!(S.w>0&&S.s>0)){$('a1').textContent=T('填上两个数字，看能用多少年。','Fill in both amounts to see how long it lasts.');$('an').textContent='–';$('a2').textContent='';$('nd').innerHTML='';return}
 var n=years(S.w,S.s,S.g,S.i),e=ever(S.s,S.g,S.i),r=(1+S.g/100)/(1+S.i/100);
 $('a1').textContent=T('有 '+money(S.w)+'，每年花 '+money(S.s)+'，可以用',money(S.w)+', spending '+money(S.s)+' a year, lasts');
 $('an').innerHTML=n===Infinity?T('一辈子','For ever'):(n<1?T('<small>不到 </small>1','<1'):n>=100?'99+':n)+'<small>'+T('年',n===1?'year':'years')+'</small>';
 $('a2').textContent=n===Infinity?T('每年的收益够花，本金不会变少。','Each year the returns cover the spending, and the savings hold their value.'):e?T('想一直花不完，每年最多花 '+money(S.w*(r-1)/r)+'。','To never run out, spend at most '+money(S.w*(r-1)/r)+' a year.'):T('收益跑不过花费上涨，多少钱都会花完。','Returns do not keep up with rising spending, so any amount runs out in the end.');
 $('nd').innerHTML=[[30,T('用 30 年要有','For 30 years')],[50,T('用 50 年要有','For 50 years')]].map(function(k){return '<span>'+k[1]+'<b>'+money(need(k[0],S.s,S.g,S.i))+'</b></span>'}).join('')+(e?'<span>'+T('永远花不完要有','To last for ever')+'<b>'+money(e)+'</b></span>':'')}
function draw(){answer();table()}
function num(t){var v=parseFloat(String(t).replace(/[^\d.]/g,''));return v>0?Math.min(v,1e12):0}
function show(k){$(k).value=S[k]?S[k].toLocaleString('en-US',{maximumFractionDigits:2}):''}
['w','s'].forEach(function(k){$(k).oninput=function(){S[k]=num(this.value);draw()};$(k).onblur=function(){show(k)}});
['g','i'].forEach(function(k){$(k).oninput=function(){S[k]=+this.value;draw()}});
$('tb').onclick=function(e){var b=e.target.closest('button');if(!b)return;S.w=+b.dataset.w;S.s=+b.dataset.s;show('w');show('s');draw();var m=$('tb').querySelector('.me button');if(m)m.focus({preventScroll:true})};
/* the picture carries the standard table only, never the amounts typed in */
Z.row($('th'),Z.share(T('能用多少年','How long money lasts'),function(){return {file:T('你的钱够用多少年','how-long-will-your-money-last'),title:T('你的钱够用多少年？','How long will your money last?'),sub:T('竖着看有多少钱，横着看每年花多少，格子里是能用几年。按年收益 '+S.g+'%、花费每年涨 '+S.i+'% 算。','Down: what you have. Across: what you spend a year. In the box: years it lasts. Returns '+S.g+'% a year, spending up '+S.i+'% a year.'),
 plot:function(w,wide){var x=ZShare.text,q=ZShare.rect,o='',l=wide?92:zh?50:46,g=wide?4:2,c=(w-l)/D.S.length,h=wide?33:38,z=wide?14:11.5;
  D.S.forEach(function(s,j){o+=x(l+c*(j+.5),14,tick(s),z,600,'#b3b6da','middle')});
  D.W.forEach(function(a,k){var y=24+k*(h+g);o+=x(0,y+h/2+4.5,tick(a),z+.5,700,'#f0f1ff');D.S.forEach(function(s,j){var n=years(a,s,S.g,S.i),u=hue(n);o+=q(l+c*j+g/2,y,c-g,h,u[0],3)+x(l+c*(j+.5),y+h/2+5,cell(n),wide?15:13,700,u[1],'middle')})});
  return {h:24+D.W.length*(h+g),html:o}}}}));
show('w');show('s');draw();
})(Z);
