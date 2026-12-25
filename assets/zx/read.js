/* Reports: the chapter bar marks the chapter being read and keeps its name in sight on phones. */
[].forEach.call(document.querySelectorAll('.lm-sc'),function(e){e.scrollLeft=1e4});  /* phones: the newest models first */
(function(){var bar=document.querySelector('.rnav');if(!bar)return;var as=[].slice.call(bar.children),on=null,tick=0;
var secs=as.map(function(a){return document.querySelector(a.getAttribute('href'))});
function mark(){tick=0;var i=-1;secs.forEach(function(s,j){if(s&&s.getBoundingClientRect().top<innerHeight*.35)i=j});if(i===on)return;on=i;
 as.forEach(function(a,j){a.classList.toggle('on',j===i)});if(i>=0){var a=as[i];bar.scrollTo({left:a.offsetLeft-bar.clientWidth/2+a.offsetWidth/2,behavior:'smooth'})}}
addEventListener('scroll',function(){if(!tick)tick=requestAnimationFrame(mark)},{passive:true});mark()})();
