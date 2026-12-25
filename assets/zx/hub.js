/* The US and China market pages beside mkt.js: the fear index and how fresh each tool is. */
(function(){var T=Z.T,$=Z.$;
/* ---------- the fear index (US) ---------- */
if(D.f&&window.ZFear){var fk=ZFear(D.f);fk.mount($('fk'));if(Z.share)$('fk').querySelector('.fxh').appendChild(Z.share(T('珍兴恐慌指数','ZX fear index'),fk.spec))}
/* ---------- freshness ---------- */
var C={};function ago(ms){var m=Math.max(1,Math.round(ms/6e4)),h=Math.round(m/60),d=Math.round(h/24);return m<60?m+T(' 分钟前',' min ago'):h<48?h+T(' 小时前',' h ago'):d+T(' 天前',' days ago')}
function put(e,s){var t=Date.parse(s);if(!t)throw 0;var a=Date.now()-t;e.textContent=T('更新于 ','Updated ')+ago(a);e.classList.toggle('old',a>e.dataset.stale*36e5)}
[].forEach.call(document.querySelectorAll('.fr'),function(e){if(e.dataset.t)return put(e,e.dataset.t);var u=e.dataset.fresh;if(!u)return;
 (C[u]=C[u]||fetch(u,{cache:'no-cache'}).then(function(r){if(!r.ok)throw 0;return r.json()})).then(function(j){put(e,e.dataset.ts.split('.').reduce(function(a,k){return a&&a[k]},j));
  var v=$('ahv');if(v&&u.indexOf('afterhours')>0){var x=j.rows.filter(function(r){return r.t==='VOO'})[0];if(x){v.firstChild.textContent=Z.pc(x.chg);v.firstChild.className='n '+Z.cl(x.chg)}}}).catch(function(){e.textContent=''})})
})();
