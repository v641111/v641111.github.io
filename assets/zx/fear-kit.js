/* The fear index drawn: dial, lamp bars, the past year. Used by /us/fear-index/ and by the strip on /us/, on the page and
   in the picture to share. F is {now, asof, cols, words, lead, prev:[[label,value]], parts:[[name,reading,score,a week ago]], y:[a year of values]}. */
var ZFear=function(F){var T=Z.T,DIM='#8f92bd',MID='#b3b6da',OFF='#24264d',NUM="font-family:Archivo,'Noto Sans SC',sans-serif;";
function rgb(h){return [1,3,5].map(function(i){return parseInt(h.substr(i,2),16)})}
var C=F.cols.map(rgb);
/* the scale's colour at v, blended between the middles of its five steps */
function mix(v){var t=Math.max(0,Math.min(3.999,(v-10)/20)),i=Math.floor(t),f=t-i;return '#'+C[i].map(function(a,k){return ('0'+Math.round(a+(C[i+1][k]-a)*f).toString(16)).slice(-2)}).join('')}
function word(v){return F.words[Math.min(4,Math.floor(v/20))]}
function r1(x){return x.toFixed(1)}
function txt(x,y,s,z,b,c,a,extra){return '<text x="'+r1(x)+'" y="'+r1(y)+'" style="'+NUM+'font-size:'+z+'px;font-weight:'+b+';fill:'+c+';text-anchor:'+(a||'start')+(extra||'')+'">'+s+'</text>'}
/* half a circle of lamps round (cx,cy); those up to v are lit */
function dial(cx,cy,R,v){var N=50,w=R*.17,o='',i;function pt(x,r){var a=Math.PI*x/100;return r1(cx-r*Math.cos(a))+' '+r1(cy-r*Math.sin(a))}
 for(i=0;i<N;i++){var a=i*2+.28,b=i*2+1.72,on=i*2<v,k=on?mix(a+.7):OFF;o+='<path class="'+(on?'on':'')+'" d="M'+pt(a,R)+'A'+R+' '+R+' 0 0 1 '+pt(b,R)+'L'+pt(b,R-w)+'A'+(R-w)+' '+(R-w)+' 0 0 0 '+pt(a,R-w)+'Z" style="fill:'+k+'"/>'}
 [0,20,40,60,80,100].forEach(function(t){var p=pt(t,R+R*.095).split(' ');o+=txt(+p[0],+p[1]+(t===0||t===100?0:4),t,Math.max(10,R*.062),500,DIM,t<40?'end':t>60?'start':'middle')});
 o+='<path class="nd" d="M'+pt(v-1.7,R-w-R*.105)+'L'+pt(v,R-w-R*.025)+'L'+pt(v+1.7,R-w-R*.105)+'Z" style="fill:#fff"/>';
 o+=txt(cx,cy-R*.13,Math.round(v),r1(R*.52),800,'#f0f1ff','middle',';letter-spacing:-.03em')+txt(cx,cy+R*.09,word(v),r1(R*.15),900,mix(v),'middle');return o}
/* a row of lamps; the white tick is where it stood a week ago */
function lamps(x,y,w,h,v,was){var N=25,s=w/N,o='',i;for(i=0;i<N;i++)o+='<rect x="'+r1(x+i*s)+'" y="'+y+'" width="'+r1(s-Math.min(2.4,s*.26))+'" height="'+h+'" rx="1" style="fill:'+(i*4<v?mix(i*4+2):OFF)+'"/>';
 if(was!=null)o+='<rect x="'+r1(x+Math.min(99,was)/100*w-1)+'" y="'+(y-4)+'" width="2" height="'+(h+8)+'" style="fill:#f0f1ff"/>';return o}
/* a line that takes the scale's colour at each height, over a soft fill */
function wave(ys,X,Y,y0,z,fill){var o='',n=ys.length,i,k,run,last=null;
 function flush(){if(run&&run.length>1)o+='<polyline points="'+run.join(' ')+'" style="fill:none;stroke:'+last+';stroke-width:'+z+';stroke-linejoin:round;stroke-linecap:round"/>'}
 if(fill)for(i=0;i<n-1;i++){var m=(ys[i]+ys[i+1])/2;o+='<path d="M'+r1(X(i))+' '+r1(y0)+'L'+r1(X(i))+' '+r1(Y(ys[i]))+'L'+r1(X(i+1)+.4)+' '+r1(Y(ys[i+1]))+'L'+r1(X(i+1)+.4)+' '+r1(y0)+'Z" style="fill:'+mix(m)+';fill-opacity:'+(m>=80?.42:.17)+'"/>'}
 for(i=0;i<n-1;i++){k=mix(Math.round((ys[i]+ys[i+1])/10)*5);var a=r1(X(i))+','+r1(Y(ys[i])),b=r1(X(i+1))+','+r1(Y(ys[i+1]));if(k===last)run.push(b);else{flush();last=k;run=[a,b]}}flush();return o}
/* a year ago, a month ago, a week ago, the day before, now: circles on a line, each at its height */
function trail(x,y,w,h,z){var L=F.prev.concat([[T('现在','Now'),F.now]]),n=L.length,o='',P=L.map(function(q,i){return [x+w*(i+.5)/n,y+h*(1-q[1]/100)]});
 P.forEach(function(p,i){if(i)o+='<line x1="'+r1(P[i-1][0])+'" y1="'+r1(P[i-1][1])+'" x2="'+r1(p[0])+'" y2="'+r1(p[1])+'" style="stroke:#4a4d86;stroke-width:1.5"/>'});
 P.forEach(function(p,i){var v=L[i][1],c=mix(v),l=i===n-1;o+='<circle cx="'+r1(p[0])+'" cy="'+r1(p[1])+'" r="'+(l?z*.62:z*.42)+'" style="fill:'+c+(l?';stroke:#fff;stroke-width:2':'')+'"/>'+txt(p[0],p[1]-z*.95,Math.round(v),z*1.35,800,'#f0f1ff','middle')+txt(p[0],y+h+z*1.9,L[i][0],Math.max(10.5,z*.86),500,l?'#f0f1ff':DIM,'middle')});return o}
function year(w,h){var n=F.y.length;function Y(v){return 4+(1-v/100)*(h-8)}return '<line x1="0" x2="'+w+'" y1="'+r1(Y(80))+'" y2="'+r1(Y(80))+'" style="stroke:#ff6464;stroke-width:1;stroke-dasharray:3,4;opacity:.7"/>'+wave(F.y,function(i){return i/(n-1)*(w-6)},Y,h,2,true)+'<circle cx="'+(w-6)+'" cy="'+r1(Y(F.now))+'" r="4.5" style="fill:'+mix(F.now)+';stroke:#fff;stroke-width:1.5"/>'}
/* the whole reading as one picture */
function plot(w,wide){var o='',y;
 if(wide){var R=205;o+=dial(250,246,R,F.now)+trail(8,318,484,56,13);F.parts.forEach(function(p,i){var x=560,u=w-x;y=i*70+8;o+=txt(x,y+12,p[0],15,700,'#f0f1ff')+txt(w,y+13,p[2],17,800,'#f0f1ff','end')+txt(w-40,y+12,p[1],12,400,DIM,'end')+lamps(x,y+26,u,13,p[2],p[3])});return {h:418,html:o}}
 var r=w*.4;o+=dial(w/2,r*1.1+6,r,F.now);y=r*1.1+62;o+=trail(0,y,w,50,11);y+=108;F.parts.forEach(function(p,i){o+=txt(0,y,p[0],13,700,'#f0f1ff')+txt(w,y,p[2],14,800,'#f0f1ff','end')+lamps(0,y+9,w,9,p[2],p[3]);y+=39});return {h:y-14,html:o}}
function spec(){return {file:'zx-fear-index-'+F.asof,title:T('珍兴恐慌指数','ZX Fear Index'),sub:F.lead+T(F.asof+' 收盘。白线是一周前。',' Close of '+F.asof+'; the white ticks are a week ago.'),url:'zxcapitalgroup.com/'+T('zh/','')+'us/fear-index',plot:plot}}
/* fills the page's own boxes; the lamps come on one after another the first time */
function mount(e){var b=e.querySelector('.fk-d'),q=e.querySelector('.fk-t'),y=e.querySelector('.fk-y');
 if(b){b.innerHTML='<svg viewBox="0 0 440 236" aria-hidden="true">'+dial(220,206,180,F.now)+'</svg>';if(!Z.still)[].forEach.call(b.querySelectorAll('.on'),function(p,i){p.style.animationDelay=(i*18)+'ms'})}
 function fit(){if(q)q.innerHTML='<svg aria-hidden="true" style="height:104px">'+trail(0,20,q.clientWidth,46,q.clientWidth<420?11:13)+'</svg>';if(y)y.innerHTML='<svg aria-hidden="true">'+year(y.clientWidth,y.clientHeight)+'</svg>'}
 fit();var lw=innerWidth;addEventListener('resize',function(){if(innerWidth!==lw){lw=innerWidth;fit()}});
 [].forEach.call(e.querySelectorAll('.fk-l'),function(l){var w=300;l.innerHTML='<svg viewBox="0 0 300 20" preserveAspectRatio="none" aria-hidden="true">'+lamps(0,4,w,12,+l.dataset.v,+l.dataset.w)+'</svg>'})}
return {mix:mix,word:word,dial:dial,lamps:lamps,wave:wave,txt:txt,spec:spec,mount:mount}};
