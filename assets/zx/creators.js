/* Creators: the switch, sorting, kind and search of the ranking. The rows are all in the page; this only orders and hides them. */
(function(){
var T=Z.T,tb=Z.$('rk'),B=tb.tBodies[0],R=[].slice.call(B.rows),by=Z.$('by'),ty=Z.$('ty'),q=Z.$('q'),more=Z.$('more'),zone='',all=false,N=50;
function draw(){
 var k=by.value,s=q.value.trim().toLowerCase(),n=0;
 var L=R.filter(function(r){var d=r.dataset;return (!zone||d.z===zone)&&(!ty.value||d.t===ty.value)&&(!s||d.q.indexOf(s)>=0)});
 L.sort(function(a,b){return b.dataset[k]-a.dataset[k]||b.dataset.s-a.dataset.s});
 R.forEach(function(r){r.hidden=true});
 L.forEach(function(r){n++;r.cells[0].textContent=n;r.hidden=!all&&n>N;B.appendChild(r)});
 tb.classList.toggle('nom',!L.some(function(r){return +r.dataset.m}));   /* no one here has the figure: no empty column */
 more.hidden=all||L.length<=N;more.textContent=T('显示全部 ','Show all ')+L.length+T(' 个','');
 Z.$('cnt').textContent=L.length<R.length?(L.length?T(L.length+' 个',L.length+' shown'):T('没有找到','Nothing found')):'';
 tb.dataset.by=k==='i'?'s':k;
 [].forEach.call(tb.tHead.rows[0].cells,function(c){var on=c.dataset.k===k;c.classList.toggle('on',on);if(on)c.setAttribute('aria-sort','descending');else c.removeAttribute('aria-sort')});
}
function pick(v){zone=v;all=false;draw();try{history.replaceState(null,'',v?'#zh':location.pathname+location.search)}catch(e){}}
Z.seg(Z.$('zone'),pick);
[by,ty].forEach(function(e){e.addEventListener('change',function(){all=false;draw()})});q.addEventListener('input',draw);
more.addEventListener('click',function(){all=true;draw()});
tb.tHead.addEventListener('click',function(e){var c=e.target.closest('th[data-k]');if(c){by.value=c.dataset.k;draw()}});
if(location.hash==='#zh')Z.$('zone').querySelector('[data-v=zh]').click();else draw();
})();
