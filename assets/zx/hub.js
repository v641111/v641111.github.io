/* The US and China market pages beside mkt.js: the fear index and how fresh each tool is. */
(function(){var T=Z.T,$=Z.$;
/* ---------- the fear index (US) ---------- */
if(D.f&&window.ZFear){var fk=ZFear(D.f);fk.mount($('fk'));if(Z.share)$('fk').querySelector('.fxh').appendChild(Z.share(T('珍兴恐慌指数','ZX fear index'),fk.spec))}
/* ---------- the year of lock-up expiries (A-shares) ---------- */
(function(){var c=document.querySelector('.ulk .cols');if(!c||!Z.share)return;var h=c.closest('.ulk').querySelector('h2'),s=c.closest('.ulk').querySelector('.sub');
 Z.row(h,Z.share(h.textContent,function(){return {file:T('A股解禁','a-share-unlocks'),title:T('A股：','A-shares: ')+h.textContent,sub:s.textContent.trim(),url:'zxcapitalgroup.com/zh/a-share/unlock',
  plot:function(w,wide){var A=[].slice.call(c.children),k=w/A.length,H=wide?360:280,o='';A.forEach(function(a,i){var u=parseFloat(a.querySelector('i').style.height)/100*(H-56),pk=a.classList.contains('pk'),b=a.querySelector('b').textContent.trim(),x=i*k+k/2;
   o+=ZShare.rect(i*k+k*.12,H-26-u,k*.76,u,pk?'#a684e6':'#4a4390',3)+(wide||pk?ZShare.text(x,H-34-u,b,pk?15:12.5,700,pk?'#f0f1ff':'#b3b6da',!wide&&i>8?'end':'middle'):'')+(wide||i%2===0?ZShare.text(x,H-6,a.querySelector('small').textContent.trim(),11.5,400,'#8f92bd','middle'):'')});return {h:H,html:o}}}}))})();
/* ---------- freshness ---------- */
var C={};function ago(ms){var m=Math.max(1,Math.round(ms/6e4)),h=Math.round(m/60),d=Math.round(h/24);return m<60?m+T(' 分钟前',' min ago'):h<48?h+T(' 小时前',' h ago'):d+T(' 天前',' days ago')}
function put(e,s){var t=Date.parse(s);if(!t)throw 0;var a=Date.now()-t;e.textContent=T('更新于 ','Updated ')+ago(a);e.classList.toggle('old',a>e.dataset.stale*36e5)}
[].forEach.call(document.querySelectorAll('.fr'),function(e){if(e.dataset.t)return put(e,e.dataset.t);var u=e.dataset.fresh;if(!u)return;
 (C[u]=C[u]||fetch(u,{cache:'no-cache'}).then(function(r){if(!r.ok)throw 0;return r.json()})).then(function(j){put(e,e.dataset.ts.split('.').reduce(function(a,k){return a&&a[k]},j));
  var v=$('ahv');if(v&&u.indexOf('afterhours')>0){var x=j.rows.filter(function(r){return r.t==='VOO'})[0];if(x){v.firstChild.textContent=Z.pc(x.chg);v.firstChild.className='n '+Z.cl(x.chg)}}}).catch(function(){e.textContent=''})})
})();
