/* The new-drug section (scripts/gen_industry_biotech.py): the map of diseases by technologies and the bars split by phase.
   D.a rows and D.k columns [key, name, short(, on a phone)]; D.cell['solid.adc'] = [phase 1, 2, 3, with a site in China]; 'solid.' a whole row, '.adc' a whole column. */
(function(P){var $=Z.$,T=Z.T;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return '&#'+c.charCodeAt(0)+';'})}
function rgb(h){return [1,3,5].map(function(i){return parseInt(h.substr(i,2),16)})}
function mix(a,b,t){a=rgb(a);b=rgb(b);return 'rgb('+a.map(function(v,i){return Math.round(v+(b[i]-v)*t)}).join(',')+')'}
if($('mx'))(function(){var el=$('mx'),f='all',sel='solid.adc',S=innerWidth<640,Q;
 function n(k){var c=D.cell[k];return !c?0:f==='p3'?c[2]:f==='cn'?c[3]:c[0]+c[1]+c[2]}
 function top(){var m=0;D.a.forEach(function(a){D.k.forEach(function(k){m=Math.max(m,n(a[0]+'.'+k[0]))})});return m}
 /* counts run from one to thousands, so the shade follows their logarithm */
 function tone(v){if(!v)return ['#15172f',0];var t=Math.log(v+1)/Math.log(top()+1);return [t<.55?mix('#20234f','#a34a8c',t/.55):mix('#a34a8c','#ffd08a',(t-.55)/.45),t>.74]}
 function fmt(v){return S&&v>=1000?(v/1000).toFixed(1)+'k':v>=1000&&!S?Z.fmt(v,0):v}
 function draw(){var H='<span></span>'+D.k.map(function(k){return '<button type="button" class="h" data-k=".'+k[0]+'" title="'+k[1]+'">'+k[2]+'</button>'}).join('');
  D.a.forEach(function(a){H+='<button type="button" class="r" data-k="'+a[0]+'." title="'+a[1]+'">'+(S?a[3]:Z.zh?a[2]:a[1])+'</button>';D.k.forEach(function(k){var v=n(a[0]+'.'+k[0]),c=tone(v);H+='<button type="button" class="c'+(c[1]?' l':'')+(v?'':' z')+'" style="background:'+c[0]+'" data-k="'+a[0]+'.'+k[0]+'" aria-label="'+a[1]+' '+k[1]+' '+v+'">'+(v?fmt(v):'')+'</button>'})});
  el.innerHTML=H;mark()}
 function nm(k){var p=k.split('.'),a=D.a.filter(function(x){return x[0]===p[0]})[0],b=D.k.filter(function(x){return x[0]===p[1]})[0];return (a?a[1]:'')+(a&&b?' × ':'')+(b?b[1]:'')}
 function mark(){[].forEach.call(el.children,function(b){b.classList.toggle('on',b.dataset.k===sel)});
  var c=D.cell[sel]||[0,0,0,0],d=D.det[sel],t=c[0]+c[1]+c[2],h='<h3>'+nm(sel)+'</h3><div class="big"><b>'+Z.fmt(t,0)+'</b><span>'+T('项试验，其中 ','trials, ')+(t?Math.round(c[3]/t*100):0)+T('% 在中国有试验点','% with a site in China')+'</span></div>';
  if(t)h+='<div class="bar">'+[0,1,2].map(function(i){return c[i]?'<i style="flex:'+c[i]+';background:'+D.pc[i]+'"></i>':''}).join('')+'</div><div class="ps">'+[0,1,2].map(function(i){return '<span><i style="background:'+D.pc[i]+'"></i>'+D.pn[i]+' '+Z.fmt(c[i],0)+'</span>'}).join('')+'</div>';
  if(d){h+='<dl><dt>'+T('做得最多的公司','Most active companies')+'</dt><dd>'+d[0].map(function(x){return '<span>'+esc(x[0])+' <small>'+x[1]+'</small></span>'}).join(T('、',', '))+'</dd>';if(d[1].length)h+='<dt>'+T('规模最大的三期','Largest in phase 3')+'</dt><dd>'+d[1].map(function(x){return '<span>'+esc(x[0])+' <small>'+esc(x[1])+'</small></span>'}).join(T('、',', '))+'</dd>';h+='</dl>'}
  $('dt').innerHTML=h}
 el.onclick=function(e){var b=e.target.closest('[data-k]');if(b){sel=b.dataset.k;mark()}};
 Z.seg($('mf'),function(v){f=v;draw()});draw();addEventListener('resize',function(){var s=innerWidth<640;if(s!==S){S=s;draw()}});
 P.SH.map=function(){var N={all:T('正在进行的全部公司试验','All company-run trials under way'),p3:T('只算三期','Phase 3 only'),cn:T('在中国有试验点的','Trials with a site in China')},i={all:0,p3:1,cn:2}[f];
  return {title:T('创新药版图：疾病 × 技术','The new-drug map: disease by technology'),num:[Z.fmt(D.n[i],0),T('项试验','trials'),'#b3b6da',D.day],sub:N[f],plot:function(w,wide){var L=wide?(Z.zh?110:140):(Z.zh?66:88),g=2,cw=(w-L)/D.k.length,ch=wide?27:30,h='',fs=wide?13:Z.zh?12:9.5;
   D.k.forEach(function(k,j){h+=ZShare.text(L+j*cw+cw/2,14,k[2],wide?12:Z.zh?11:8,500,'#b3b6da','middle')});
   D.a.forEach(function(a,r){var y=24+r*ch;h+=ZShare.text(0,y+ch/2+4,wide?a[1].length>16?a[2]:a[1]:a[2],fs,600,'#f0f1ff');D.k.forEach(function(k,j){var v=n(a[0]+'.'+k[0]),c=tone(v);h+=ZShare.rect(L+j*cw+g/2,y+g/2,cw-g,ch-g,c[0]);if(v)h+=ZShare.text(L+j*cw+cw/2,y+ch/2+4,v>=1000&&!wide?(v/1000).toFixed(1)+'k':String(v),wide?12:11,600,c[1]?'#15162f':'#e8e9ff','middle')})});
   return {h:24+D.a.length*ch,html:h}}}}})();
/* the chain of contractors: a company lights up under every step it works in. D.cx.co[ticker] = [name, what it does], st = its steps, pic = the columns for the picture */
if($('cn7'))(function(){function V(k){return getComputedStyle(el).getPropertyValue('--'+k).trim()}var el=$('cn7'),X=D.cx,B=[].slice.call(el.querySelectorAll('button')),on='';
 function show(t){on=on===t?'':t;el.classList.toggle('pk',!!on);B.forEach(function(b){b.classList.toggle('on',b.dataset.c===on);b.setAttribute('aria-pressed',b.dataset.c===on)});
  var c=X.co[on];$('cnm').textContent=c?c[0]+T('：',': ')+c[1]+T('。做这几步：','. Works in: ')+X.st[on].split('').map(function(k){return X.nm[k]}).join(T('、',', ')):T('点公司名，看它还做哪几步。','Select a company to see its other steps.')}
 el.onclick=function(e){var b=e.target.closest('[data-c]');if(b)show(b.dataset.c)};show('');
 P.SH.cn7=function(){return {sub:T('亮的是主业，暗的是也在做。数字是最近一期收入同比','Bright: main business. Dim: also active. Figures: latest revenue growth'),plot:function(w,wide){var n=wide?7:2,g=wide?16:26,cw=(w-g*(n-1))/n,H='',y=[],st=wide?19:21,fs=wide?10.5:12.5,i;for(i=0;i<n;i++)y.push(0);
  X.pic.forEach(function(c,k){var j=wide?k:y.indexOf(Math.min.apply(0,y)),x=j*(cw+g),t=y[j];H+=ZShare.text(x,t+14,c[0],wide?(Z.zh?13:10.5):15,700,'#f2b56b')+ZShare.rect(x,t+22,cw,1,'#3a3d6b');t+=26;
   c[1].forEach(function(r){var nm=r[0],m=/[^\x00-\x7f]/.test(r[0])?8:wide?14:17;if(nm.length>m)nm=nm.slice(0,m-1)+'…';t+=st;H+=ZShare.text(x,t-5,nm,fs,r[1]?600:400,r[1]?'#f0f1ff':'#8487b3')+(r[2]?ZShare.text(x+cw,t-5,r[2],fs,600,r[3]?V(r[3]):'#b3b6da','end'):'')});y[j]=t+18});
  return {h:Math.max.apply(0,y),html:H}}}}})();
/* pictures of the bars split by phase */
Object.keys(D.stk||{}).forEach(function(id){P.SH[id]=function(){return {sub:T('正在进行的公司试验，按阶段','Company-run trials under way, by phase'),legend:D.pn.map(function(n,i){return [n,D.pc[i]]}),plot:function(w,wide){var R=D.stk[id].slice(0,wide?14:20),m=Math.max.apply(0,R.map(function(r){return r[1][0]+r[1][1]+r[1][2]})),L=wide?190:Z.zh?120:150,V=54,st=wide?27:30,h='';
  R.forEach(function(r,i){var x=L,y=i*st;h+=ZShare.text(0,y+15,r[0],wide?14:12.5,600,'#f0f1ff')+ZShare.text(w,y+15,r[2],13,700,'#f0f1ff','end');r[1].forEach(function(v,j){var z=(w-L-V)*v/m;if(z<.5)return;h+=ZShare.rect(x,y+3,Math.max(.5,z-1),16,D.pc[j]);x+=z})});return {h:R.length*st,html:h}}}}});
P.wire()})(Z.P);
