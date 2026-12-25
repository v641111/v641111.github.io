"""Styles and the small script for /zh/blog/."""

CSS = r"""
.bl .hub-h{padding:40px 0 18px}
.bl .meta{font-size:12.5px;color:#64748b;margin-top:10px}
.btags{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 22px;padding-bottom:18px;border-bottom:1px solid #161d2a}
.btags button{font:inherit;font-size:12.5px;color:#94a3b8;background:#0b0f16;border:1px solid #1c2433;border-radius:999px;padding:6px 13px;cursor:pointer}
.btags button:hover{color:#e2e8f0;border-color:#2a3446}
.btags button.on{background:#e2e8f0;border-color:#e2e8f0;color:#06080d;font-weight:600}
.bposts{display:grid;gap:14px;margin-bottom:40px}
.bcard{display:grid;grid-template-columns:120px 1fr;gap:22px;border:1px solid #161d2a;border-radius:16px;background:#0b0f16;padding:20px 22px;text-decoration:none;transition:border-color .2s,transform .2s}
.bcard:hover{border-color:#2a3a4c;transform:translateY(-1px)}
.bcard time{font-family:'Space Mono',monospace;font-size:12.5px;color:#64748b;padding-top:4px}
.bcard h2{font-size:19px;color:#f1f5f9;margin:0 0 8px;letter-spacing:-.01em;line-height:1.45}
.bcard p{font-size:14px;color:#94a3b8;line-height:1.8;margin:0 0 10px}
.bmeta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:12px;color:#64748b}
.bmeta span.t{color:#00dc82;background:rgba(0,220,130,.08);border-radius:6px;padding:2px 8px}
.bempty{border:1px dashed #1c2433;border-radius:16px;padding:40px 24px;text-align:center;color:#94a3b8;font-size:14.5px;line-height:1.9;margin-bottom:40px}
.bempty b{display:block;color:#e2e8f0;font-size:17px;margin-bottom:6px}
.bwrap{display:grid;grid-template-columns:minmax(0,760px) 220px;gap:48px;justify-content:center;margin:10px 0 30px}
.bart h1{font-size:clamp(28px,4vw,40px)!important;line-height:1.35;margin:14px 0 14px;letter-spacing:-.02em}
.bart .bmeta{margin-bottom:26px;padding-bottom:20px;border-bottom:1px solid #161d2a}
.prose{font-size:17px;line-height:1.95;color:#cbd5e1}
.prose>*+*{margin-top:1.05em}
.prose h2{font-size:23px;color:#f1f5f9;margin:1.9em 0 .4em;letter-spacing:-.01em;scroll-margin-top:84px;-webkit-text-fill-color:#f1f5f9;background:none}
.prose h3{font-size:19px;color:#e2e8f0;margin:1.5em 0 .3em;scroll-margin-top:84px}
.prose a{color:#00dc82;text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.prose strong{color:#f1f5f9}
.prose ul,.prose ol{padding-left:1.4em}.prose li+li{margin-top:.35em}
.prose blockquote{border-left:3px solid #00dc82;background:#0b0f16;border-radius:0 10px 10px 0;padding:12px 18px;color:#94a3b8}
.prose img{max-width:100%;height:auto;border-radius:12px;border:1px solid #161d2a;display:block;margin:1.4em auto}
.prose figure figcaption,.prose img+em{display:block;text-align:center;font-size:13px;color:#64748b}
.prose code{font-family:'Space Mono',monospace;font-size:.86em;background:#0e131b;border:1px solid #1c2433;border-radius:5px;padding:1px 5px}
.prose pre{background:#0b0f16;border:1px solid #161d2a;border-radius:12px;padding:14px 16px;overflow:auto;font-size:14px;line-height:1.7}
.prose pre code{background:none;border:0;padding:0}
.prose table{width:100%;border-collapse:collapse;font-size:14.5px}
.prose th{background:#0e131b;color:#94a3b8;font-weight:500;text-align:left;padding:9px 12px;border-bottom:1px solid #1c2433;white-space:nowrap;text-transform:none;letter-spacing:0}
.prose td{padding:9px 12px;border-bottom:1px solid #161d2a}
.prose hr{border:0;border-top:1px solid #161d2a;margin:2em 0}
.btoc{position:sticky;top:86px;align-self:start;font-size:13px;line-height:1.7;border-left:1px solid #161d2a;padding-left:16px}
.btoc b{display:block;font-size:11px;letter-spacing:.1em;color:#64748b;margin-bottom:8px;text-transform:uppercase}
.btoc a{display:block;color:#94a3b8;padding:3px 0;text-decoration:none}
.btoc a:hover,.btoc a.on{color:#00dc82}
.btoc a.l3{padding-left:12px;font-size:12.5px}
.bnext{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:36px 0 10px}
.bnext a{border:1px solid #161d2a;border-radius:14px;padding:14px 16px;background:#0b0f16;text-decoration:none}
.bnext a:hover{border-color:#2a3a4c}
.bnext small{display:block;font-size:12px;color:#64748b;margin-bottom:4px}
.bnext span{color:#e2e8f0;font-size:14.5px;line-height:1.5}
.bnext a.r{text-align:right}
.bfollow{display:flex;gap:16px;align-items:center;border:1px solid #161d2a;border-radius:16px;background:linear-gradient(180deg,#0d1219,#0a0d13);padding:16px 18px;margin:34px 0 0}
.bfollow img{width:84px;height:84px;border-radius:8px;background:#fff;flex:none}
.bfollow b{display:block;color:#f1f5f9;font-size:15px;margin-bottom:4px}
.bfollow p{margin:0;font-size:13.5px;color:#94a3b8;line-height:1.8}
.bfollow a{color:#00dc82}
@media(max-width:1000px){.bwrap{grid-template-columns:minmax(0,1fr)}.btoc{display:none}}
@media(max-width:640px){.prose table{display:block;overflow:auto}.bcard{grid-template-columns:1fr;gap:6px;padding:16px}.prose{font-size:16px}.bnext{grid-template-columns:1fr}}
"""

JS = r"""
(function(){
var bt=document.querySelector('.btags');
if(bt){bt.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 Array.prototype.forEach.call(bt.querySelectorAll('button'),function(x){x.classList.toggle('on',x===b)});
 var t=b.dataset.t;Array.prototype.forEach.call(document.querySelectorAll('.bcard'),function(c){
  c.style.display=!t||('|'+c.dataset.tags+'|').indexOf('|'+t+'|')>=0?'':'none'})})}
var toc=document.querySelectorAll('.btoc a');
if(toc.length&&'IntersectionObserver' in window){var m={};Array.prototype.forEach.call(toc,function(a){m[a.getAttribute('href').slice(1)]=a});
 var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){Array.prototype.forEach.call(toc,function(a){a.classList.remove('on')});
  var a=m[e.target.id];if(a)a.classList.add('on')}})},{rootMargin:'-80px 0px -70% 0px'});
 Object.keys(m).forEach(function(id){var h=document.getElementById(id);if(h)io.observe(h)})}
})();
"""
