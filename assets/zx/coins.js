/* sort the coin table by the clicked column */
(function(){var t=Z.$('ct'),b=t.tBodies[0];t.tHead.addEventListener('click',function(e){var k=e.target.closest('button');if(!k)return;var h=k.parentNode,c=h.cellIndex,up=h.getAttribute('aria-sort')==='descending';
 [].forEach.call(h.parentNode.cells,function(z){z.removeAttribute('aria-sort')});h.setAttribute('aria-sort',up?'ascending':'descending');
 [].slice.call(b.rows).sort(function(p,q){var u=p.cells[c].dataset.v,v=q.cells[c].dataset.v;if(!u||!v)return u===v?0:!u?1:-1;return (up?1:-1)*(u-v)}).forEach(function(r){b.appendChild(r)})})})();
