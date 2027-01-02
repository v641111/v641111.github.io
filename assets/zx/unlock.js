/* company tables of the lock-up calendars: sort by any column, filter, search, show all */
document.querySelectorAll('.ulk[id]').forEach(function(u){
var t=u.querySelector('table'),b=t.tBodies[0],R=[].slice.call(b.rows),S=[].slice.call(u.querySelectorAll('select')),q=u.querySelector('input'),m=u.querySelector('.umore'),n=u.querySelector('.uct span b'),all=false,LIM=30;
function val(r,c){var e=r.cells[c],v=e.dataset.v;if(v===undefined)v=e.textContent;return v===''?null:isNaN(v)?v:+v}
function show(){var k=0,s=q?q.value.trim().toLowerCase():'';R.forEach(function(r){var f=r.dataset.f.split('|'),ok=S.every(function(e,i){return !e.value||f[i]===e.value})&&(!s||r.cells[0].textContent.toLowerCase().indexOf(s)>=0);if(ok)k++;r.className=ok&&(all||k<=LIM)?'':'x'});
 if(n)n.textContent=k;m.hidden=all||k<=LIM;m.textContent=Z.T('显示全部 '+k+' 条','Show all '+k)}
m.onclick=function(){all=true;show()};S.forEach(function(e){e.onchange=show});if(q)q.oninput=show;
t.tHead.addEventListener('click',function(e){var h=e.target.closest('th');if(!h)return;var c=h.cellIndex,up=h.getAttribute('aria-sort')==='descending';
 [].forEach.call(h.parentNode.cells,function(z){z.removeAttribute('aria-sort')});h.setAttribute('aria-sort',up?'ascending':'descending');
 R.sort(function(x,y){var a=val(x,c),d=val(y,c);if(a===null||d===null)return a===d?0:a===null?1:-1;return (up?1:-1)*(typeof a==='string'||typeof d==='string'?String(a).localeCompare(String(d)):a-d)});
 R.forEach(function(r){b.appendChild(r)});show()});
show()});
