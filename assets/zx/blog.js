/* Blog: tag filter on the list, contents list that follows the reader on an article. */
(function(){
var bt=document.querySelector('.bt'),each=function(l,f){Array.prototype.forEach.call(l,f)};
if(bt)bt.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 each(bt.children,function(x){x.classList.toggle('on',x===b);x.setAttribute('aria-pressed',x===b)});
 each(document.querySelectorAll('.pcs .pc'),function(c){c.hidden=!!b.dataset.t&&('|'+c.dataset.tags+'|').indexOf('|'+b.dataset.t+'|')<0;c.style.display=c.hidden?'none':''})});
var as=document.querySelectorAll('.toc a');if(!as.length)return;
var hs=Array.prototype.map.call(as,function(a){return document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)))}),t=0;
function mark(){t=0;var i=-1;hs.forEach(function(h,j){if(h&&h.getBoundingClientRect().top<innerHeight*.3)i=j});each(as,function(a,j){a.classList.toggle('on',j===i)})}
addEventListener('scroll',function(){if(!t)t=requestAnimationFrame(mark)},{passive:true});mark()})();
