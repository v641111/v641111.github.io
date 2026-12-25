/* The industry reports' charts as pictures. Every "save / share" button (zx_read.py, the generators) sits beside
   its chart; what it draws is read off the page: a ZT chart is drawn again at the picture's width, a drawing
   written by the generator is refitted to it, and rows of bars are drawn afresh. */
(function(){
var T=Z.T,Q=function(k,e){return [].slice.call((e||document).querySelectorAll(k))},one=function(k,e){return (e||document).querySelector(k)},
 css=getComputedStyle(document.documentElement),v=function(n){return css.getPropertyValue(n).trim()},
 TX='#f0f1ff',MID='#b3b6da',DIM='#8f92bd',VIO='#a684e6',page=location.pathname.replace(/(index\.html|\.html)?\/?$/,''),slug=page.split('/').pop();
function say(e){return e?e.textContent.replace(/\s+/g,' ').trim():''}
/* whole sentences of a note, as many as fit under a headline; those about where the numbers come from stay on the page */
function brief(t,max){max=max||T(88,190);t=t.replace(/，悬停查看名称|; hover for names/,'');var a=t.match(Z.zh?/[^。]+。?/g:/.+?[.!?](?=\s|$)|.+$/g)||[],s='';a=a.filter(function(x){return !/自动更新|FRED|ACEA|refreshed|updated automatically/.test(x)});a.every(function(x){if(s&&(s+x).length>max)return false;s+=x;return true});return s.trim()}
function legend(e){var a=Q('.lg span',e).map(function(s){var i=one('i',s),k=getComputedStyle(i),none=/, 0\)$|transparent/.test(k.backgroundColor);return [say(s),none?k.borderTopColor:k.backgroundColor,none]});return a.length?a:null}
/* the newest reading, taken from the chart's own tooltip */
function newest(o){var a=o.ys||o.series.filter(function(s){return s.cls==='s1'}).concat(o.series)[0].ys,i=a.length-1;while(i>0&&!(isFinite(a[i])&&a[i]!==null))i--;
 var d=document.createElement('div'),L=o.tip(i).split(/<br\s*\/?>/).map(function(h){d.innerHTML=h;var b=one('b',d);return [b?b.textContent.trim():'',b?d.textContent.replace(b.textContent,'').trim():d.textContent.trim()]}),
  head=L[0][0]||L[0][1],r=L[1],lab=r[1],y=L.filter(function(x){return /^(同比|y\/y)$/.test(x[1])})[0];
 if(!r[0]){r=/^(\S+)\s*\/?\s*([^（(]*)(.*)$/.exec(lab);return [r[1],/\//.test(lab)&&!/\//.test(r[2])?T('每','per ')+r[2].trim():r[2].trim(),MID,head+(r[3]&&!Z.zh?' ':'')+r[3]]}
 return [r[0],y?y[0]:'',y?v(/^[-−]/.test(y[0])?'--dn':'--up'):MID,/^\d{4}$/.test(lab)?T(lab+' 年 '+head,head+' '+lab):head+(lab?T('，',', ')+lab:'')]}
/* what the heading leaves to the page around it; on a page about one fund, stock or metal, its name */
var WHO={tesla:T('特斯拉','Tesla: ')},ONE=/\/(etf|stock|gold|btc)(\/|$)/.exec(page),OF={'ai-capex':T('五大云厂商','Five cloud companies: ')};
if(ONE){var nm=one('h1').firstChild.textContent.trim().split(' · ');WHO[slug]=(ONE[1]==='etf'?nm[0]:nm.join(' '))+T('：',': ')}
function live(e){var c=one('.ct',e),o=c.z[1],t=say(one('h4',e)),num=newest(o),s=brief(say(one('.tcap',e)));if(s.length<T(24,40)&&s.indexOf(num[0])>=0)s='';
 return {title:(OF[c.id]||(WHO[slug]&&!/特斯拉|Tesla|TSLA/.test(t)&&!(ONE&&t.indexOf(nm[0])>=0)?WHO[slug]:''))+t,sub:s,num:num,legend:legend(e),file:c.id,
 plot:function(w,wide){var d=document.createElement('div');d.style.cssText='position:absolute;left:-9999px;top:0;width:'+w+'px';(one('main')||document.body).appendChild(d);
  try{c.z[0](d,Object.assign({},o,{h:wide?360:270}));var s=one('svg',d);return {h:+s.getAttribute('height'),html:s.innerHTML,cls:'sv'}}finally{d.remove()}}}}
/* a finished drawing at another width: b is its left, right, top and bottom margin, m the new ones */
function refit(svg,b,m,w,h,z){var s=svg.cloneNode(true),V=svg.viewBox.baseVal,W=V.width,H=V.height,n=function(e,k){return +e.getAttribute(k)},
  X=function(x){return x<b[0]?x-b[0]+m[0]:x>W-b[1]?w-m[1]+x-W+b[1]:m[0]+(x-b[0])/(W-b[0]-b[1])*(w-m[0]-m[1])},Y=function(y){return y>H-b[3]+2?h-H+y:y<b[2]?y:b[2]+(y-b[2])/(H-b[2]-b[3])*(h-b[2]-b[3])};
 var put=[];Q('line,circle,polyline,text',s).forEach(function(e){
  if(e.tagName==='polyline'){e.setAttribute('points',e.getAttribute('points').trim().split(/\s+/).map(function(p){p=p.split(',');return X(+p[0]).toFixed(1)+','+Y(+p[1]).toFixed(1)}).join(' '));return}
  if(e.tagName==='text'){e.style.fontSize=z+'px';
   if(e.classList.contains('l')){/* a name beside its dot turns inwards near the edge and gives way to a larger model's */
    var end=e.getAttribute('text-anchor')==='end',x=X(n(e,'x')+(end?7:-7)),y=Y(n(e,'y')-3.5),l=e.textContent.length*z*.58;end=x+l+10>w;x+=end?-8:8;
    var B=[end?x-l:x,y-7,end?x:x+l,y+7];if(B[0]<m[0]||put.some(function(p){return B[0]<p[2]&&p[0]<B[2]&&B[1]<p[3]&&p[1]<B[3]})){e.remove();return}put.push(B);
    e.setAttribute('x',x);e.setAttribute('y',y+3.5);e.setAttribute('text-anchor',end?'end':'start');return}}
  ['x','x1','x2','cx'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,X(n(e,k)))});['y','y1','y2','cy'].forEach(function(k){if(e.hasAttribute(k))e.setAttribute(k,Y(n(e,k)))})});
 return {h:h,html:s.innerHTML}}
function drawn(e){var b=one('h4 b',e),bm=!!b,s=one('svg[role=img]',e),cap=say(one('.c',e)),p=cap.split(/\s*·\s*/);
 return {title:bm?say(one('h4',e)).replace(say(b),'').trim():say(one('h4',e)),sub:bm?T('大模型在这项测试上的历来最高分，','Best score any model has reached, ')+T('Epoch AI 统一重测','as rerun by Epoch AI'):brief(cap),legend:legend(e),file:bm?say(one('h4',e)).split(' ')[0]:'models',
  num:bm?[say(b),'',MID,p[1].replace(/^最新纪录 |^latest record /,'')]:null,
  plot:function(w,wide){var r=bm?refit(s,[32,12,16,24],[34,8,16,24],w,wide?340:270,wide?13:11):refit(s,[58,16,14,26],[wide?62:50,8,14,26],w,wide?420:340,wide?12.5:11);r.box='lm-ch';return r}}}
function bill(){var c=one('.lm-cost .lm-card'),R=Q('.lm-bar',c),tot=R.pop();return {title:say(one('.lm-hd h3')),sub:say(one('.tcap',c)),num:[say(tot.lastElementChild).split(' · ')[1],'',MID,say(tot.lastElementChild).split(' · ')[0]],file:'deepseek-v3',
 plot:function(w,wide){return ZShare.rows(w,R.map(function(r){return {n:say(r.children[0]),v:parseFloat(one('i',r).style.width)/100,t:say(one('b',r)),c:getComputedStyle(one('i',r)).backgroundColor}}),wide,{val:220})}}}

/* ---- the cancer page */
var DISC=T('仅供研究参考，不是医疗建议，也不构成投资建议','For research only: not medical or investment advice');
/* "Breast" in the tabs is "Breast cancer" on its own */
function cancer(e){var h=one('.oc-ph h3',e.closest('.oc-pn'));h=h.firstChild.textContent.trim();return Z.zh||/oma$|aemia$/.test(h)?h:h+' cancer'}
function trend(e){var s=one('svg[role=img]',e),t=Q('text',s),two=[say(t[0]),say(t[1])],pc=/%/.test(two[0]),col=one('polyline',s).getAttribute('stroke');
 return {title:cancer(e)+T('：',': ')+say(one('.uhd span',e)),sub:say(one('small',e)),num:[two[1],'',MID,say(t[3])+T(' 年，',', ')+T(say(t[2])+' 年是 '+two[0],'against '+two[0]+' in '+say(t[2]))],file:e.closest('.oc-pn').id.slice(2)+(pc?'-survival':'-deaths'),
  plot:function(w,wide){var r=refit(s,[6,6,18,20],[4,6,18,22],w,wide?330:230,wide?14:12);r.box='oc-ln';return r}}}
function stages(e){var g=e.nextElementSibling,t=/^(.*?)\s*[（(](.*)[)）]$/.exec(say(one('span',e)));return {title:cancer(e)+T('：',': ')+t[1],sub:t[2],file:e.closest('.oc-pn').id.slice(2)+'-stage',
 plot:function(w,wide){return ZShare.rows(w,Q(':scope>div',g).map(function(d){var i=one('i',d);return {n:d.firstChild.textContent.trim(),v:parseFloat(i.style.width)/100,t:say(one('b',d)),c:getComputedStyle(i).backgroundColor}}),wide,{val:90})}}}
function trial(e){var p=e.parentNode;return {title:cancer(e)+T('：',': ')+one('h5 span',p).firstChild.textContent.trim()+T('和化疗对比',' against chemotherapy'),sub:brief(say(one('p',p)),T(130,260)),file:'drug-trial',
 plot:function(w,wide){var R=[];Q('.oc-bars>div',p).forEach(function(d){R.push({head:say(one('h6',d))});Q('.oc-b',d).forEach(function(b){var t=one('.t',b);R.push({n:say(b.firstElementChild),v:parseFloat(t.style.width)/80,t:say(t),c:getComputedStyle(t).backgroundColor})})});return ZShare.rows(w,R,wide,{val:70})}}}
/* the ranking, in the order the reader chose; sideways it runs in two columns */
function ranking(){var by=one('.oc-sort .on').dataset.s,surv=by==='surv',X=ZShare.text,B=ZShare.rect,lg=Q('.oc-leg span').map(say),
  R=Q('.oc-rk tbody tr').filter(function(r){return surv?one('.d2',r):+r.dataset[by]>=0});
 var at=function(r,k){var d=one(k,r);return d?parseFloat(d.style.left):null};
 return {title:surv?T('各种癌症的五年生存率，从低到高','Five-year survival by cancer, lowest first'):by==='deaths'?T('全球每年死于各种癌症的人数','Deaths a year worldwide, by cancer'):T('各种癌症的死亡人数与新发病例之比','Deaths per new case, by cancer'),
  sub:surv?lg[3].replace(/^[（(]|[)）]$/g,''):by==='deaths'?T('按死亡人数从多到少','Most deaths first'):T('死亡人数除以新发病例，粗略反映一种癌症有多难治','Deaths divided by new cases, a rough gauge of how hard a cancer is to treat'),
  legend:surv?[[lg[0],DIM],[lg[1],'#5d61a0'],[lg[2],VIO]]:null,file:'ranking-'+by,
  plot:function(w,wide){var cols=wide?2:1,g=56,cw=(w-g*(cols-1))/cols,n=Math.ceil(R.length/cols),L=T(112,150),E=surv?92:64,H=27,h='';
   R.forEach(function(r,i){var x=Math.floor(i/n)*(cw+g),y=(i%n)*H,tw=cw-L-E,q=function(p){return x+L+p/100*tw},cy=y+13,nm=say(one('td.c b',r)).replace(/（.*?）|\s*\(.*?\)/g,'');
    h+=X(x,y+17.5,nm.length>T(9,22)?nm.slice(0,T(8,21))+'…':nm,T(13,12),700,TX);
    if(surv){var a=at(r,'.d0'),b=at(r,'.d1'),c=at(r,'.d2');h+=B(q(0),cy-1,tw,2,'#2f3264');if(a!==null)h+=B(q(Math.min(a,c)),cy-1.5,Math.abs(q(c)-q(a)),3,'#5d61a0')+'<circle cx="'+q(a)+'" cy="'+cy+'" r="3.6" style="fill:#0c0d20;stroke:'+DIM+';stroke-width:1.8"/>';
     if(b!==null)h+='<circle cx="'+q(b)+'" cy="'+cy+'" r="2.6" style="fill:#5d61a0;stroke:none"/>';h+='<circle cx="'+q(c)+'" cy="'+cy+'" r="5" style="fill:'+VIO+';stroke:none"/>';
     h+=X(x+cw,y+17.5,c+'%',14,700,TX,'end')+(a===null?'':X(x+cw-40,y+17.5,a+'% →',12,400,DIM,'end'))}
    else{var p=by==='mi'?+r.dataset.mi:parseFloat(one('.oc-bar',r).style.width);h+=B(q(0),cy-5,tw*p/100,10,by==='mi'?VIO:'#ff5f6e',2)+X(x+cw,y+17.5,by==='mi'?Math.round(p)+'%':say(one('.oc-num',r)),13,700,TX,'end')}});
   return {h:n*H,html:h}}}}
var KIND={live:function(b){return live(b.closest('.uch'))},drawn:function(b){return drawn(b.closest('.lm-ch'))},bill:bill,trend:function(b){return trend(b.closest('.oc-ln'))},stages:function(b){return stages(b.parentNode)},trial:trial,ranking:ranking};
Q('.shr[data-s]').forEach(function(b){ZShare(b,function(){var s=KIND[b.dataset.s](b);s.file='zx-'+slug+'-'+s.file.replace(/[^\w-]/g,'');s.url='zxcapitalgroup.com'+page;if(one('.oc-warn'))s.disc=DISC;return s})});
})();
