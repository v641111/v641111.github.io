/* data pages: tooltip on anything that carries data-tip */
document.querySelectorAll('.dch').forEach(function(c){c.addEventListener('pointermove',function(e){var b=e.target.closest('[data-tip]');Z.tip(e,b&&b.dataset.tip.replace(/\n/g,'<br>'))});c.addEventListener('pointerleave',function(){Z.tip()})});
/* on a phone the example chart opens at its right end, where the signal is */
document.querySelectorAll('.exf').forEach(function(e){e.scrollLeft=e.scrollWidth});
