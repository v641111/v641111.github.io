/* Creators: the switch, the kinds, sorting and search of the ranking. The rows are all in the page; this only orders and hides them.
   The address remembers the choice: #biz, #zh, #zh-biz. */
(function(){
var T=Z.T,tb=Z.$('rk'),B=tb.tBodies[0],R=[].slice.call(B.rows),by=Z.$('by'),kd=Z.$('kd'),zn=Z.$('zone'),q=Z.$('q'),more=Z.$('more'),zone='',kind='',N=50,top=N;
function val(r,k){var v=r.dataset[k];return v===undefined?-1e12:+v}   /* no figure: last */
function draw(){
 var k=by.value,s=q.value.trim().toLowerCase(),n=0,has={};
 var L=R.filter(function(r){var d=r.dataset;if(zone&&d.z!==zone||s&&d.q.indexOf(s)<0)return false;has[d.t]=(has[d.t]||0)+1;return !kind||d.t===kind});
 L.sort(function(a,b){return val(b,k)-val(a,k)||b.dataset.s-a.dataset.s});
 R.forEach(function(r){r.hidden=true});
 L.forEach(function(r){n++;r.cells[0].textContent=n;r.hidden=n>top;B.appendChild(r)});
 tb.classList.toggle('nom',!L.some(function(r){return +r.dataset.m}));   /* no one here has the figure: no empty column */
 more.hidden=L.length<=top;more.textContent=T('再显示 '+Math.min(100,L.length-top)+' 个（共 '+L.length+' 个）','Show '+Math.min(100,L.length-top)+' more of '+L.length);
 Z.$('cnt').textContent=L.length<R.length?(L.length?T(L.length+' 个',L.length+' shown'):T('没有找到','Nothing found')):'';
 [].forEach.call(kd.children,function(b){var v=b.dataset.v,i=b.querySelector('i');b.classList.toggle('on',v===kind);b.setAttribute('aria-pressed',v===kind);if(i){i.textContent=has[v]||0;b.classList.toggle('no',!has[v])}});
 [].forEach.call(zn.children,function(b){b.classList.toggle('on',b.dataset.v===zone)});
 tb.dataset.by=k==='i'?'s':k;
 [].forEach.call(tb.tHead.rows[0].cells,function(c){var on=c.dataset.k===k;c.classList.toggle('on',on);if(on)c.setAttribute('aria-sort','descending');else c.removeAttribute('aria-sort')});
}
function go(z,k){zone=z;kind=k;top=N;draw();var h=[z,k].filter(Boolean).join('-');try{history.replaceState(null,'',h?'#'+h:location.pathname+location.search)}catch(e){}}
function hash(){var p=location.hash.slice(1).split('-'),z=p[0]==='zh'?p.shift():'',k=p[0]||'';if(k&&!kd.querySelector('[data-v="'+k.replace(/\W/g,'')+'"]'))k='';return [z,k]}
zn.addEventListener('click',function(e){var b=e.target.closest('button');if(b)go(b.dataset.v,kind)});
kd.addEventListener('click',function(e){var b=e.target.closest('button');if(b)go(zone,b.dataset.v)});
document.addEventListener('click',function(e){var a=e.target.closest('a[data-kind]');if(!a)return;e.preventDefault();q.value='';go('',a.dataset.kind);kd.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})});
by.addEventListener('change',function(){top=N;draw()});q.addEventListener('input',function(){top=N;draw()});
more.addEventListener('click',function(){top+=100;draw()});
tb.tHead.addEventListener('click',function(e){var c=e.target.closest('th[data-k]');if(c){by.value=c.dataset.k;top=N;draw()}});
addEventListener('hashchange',function(){var h=hash();go(h[0],h[1])});
var h0=hash();if(h0[0]||h0[1])go(h0[0],h0[1]);else draw();
})();
