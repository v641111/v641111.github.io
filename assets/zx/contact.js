/* Contact form: checks the three required fields, posts to /api/contact, says what happened. */
(function(){
var T=Z.T,$=Z.$,f=$('cf'),st=$('st'),sb=$('sb'),t0=Date.now(),from='';
try{var r=new URL(document.referrer);if(r.host===location.host&&r.pathname!==location.pathname)from=r.pathname}catch(e){}
/* /contact.html?t=license opens with that subject picked */
var t=new URLSearchParams(location.search).get('t');if(t)[].forEach.call(f.topic,function(x){if(x.value===t)x.checked=true});
var MSG={name:T('请填一个称呼','Please enter a name'),contact:T('请留一个联系方式，不然没法回复你','Please leave a way to reach you'),message:T('请写一下想说什么','Please write a message')};
function mark(k,on){f[k].setAttribute('aria-invalid',on?'true':'false');$('e-'+k).textContent=on?MSG[k]:''}
['name','contact','message'].forEach(function(k){f[k].addEventListener('input',function(){if(f[k].value.trim())mark(k,false)})});
f.addEventListener('submit',function(e){e.preventDefault();st.textContent='';
 var bad=['name','contact','message'].filter(function(k){var x=!f[k].value.trim();mark(k,x);return x});
 if(bad.length){f[bad[0]].focus();return}
 sb.disabled=true;sb.textContent=T('正在发送','Sending');
 var v={took:Date.now()-t0,page:from,lang:Z.zh?'zh':'en',topic:f.topic.value};['name','company','contact','message','website'].forEach(function(k){v[k]=f[k].value});
 fetch('/api/contact',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(v)})
 .then(function(r){return r.json().catch(function(){return {}}).then(function(j){return {s:r.status,j:j}})},function(){return {s:0,j:{}}})
 .then(function(x){sb.disabled=false;sb.textContent=T('发送留言','Send message');
  if(x.s===200&&x.j.ok){if(window.gtag)gtag('event','contact_submit',{control:f.topic.value,area:'content'});f.hidden=true;$('ok').hidden=false;$('ok').focus();return}
  if(x.s===400&&x.j.fields){x.j.fields.forEach(function(k){mark(k,true)});f[x.j.fields[0]].focus();return}
  /* what was typed stays in the form */
  st.textContent=x.s===429?T('留言太频繁了，请过一会儿再试。内容还在，没有丢。','Too many messages just now. Please try again later; your text is still here.')
   :T('没有发出去，请检查网络后再试一次。内容还在，没有丢。','It was not sent. Please check your connection and try again; your text is still here.')})});
/* copy the address; where the clipboard is refused, select it so it can be copied by hand */
var mc=$('mc'),ml=$('ml'),hit=function(k){if(window.gtag)gtag('event',k,{area:'content'})};
mc.onclick=function(){var done=function(){mc.textContent=T('已复制','Copied');setTimeout(function(){mc.textContent=T('复制邮箱','Copy address')},2000)},
 pick=function(){var r=document.createRange(),s=getSelection();r.selectNodeContents(ml);s.removeAllRanges();s.addRange(r)};
 hit('contact_email_copy');if(navigator.clipboard)navigator.clipboard.writeText(mc.dataset.m).then(done,pick);else pick()};
ml.addEventListener('click',function(){hit('contact_email_open')});
$('again').onclick=function(){f.message.value='';t0=Date.now();$('ok').hidden=true;f.hidden=false;f.message.focus()};
})();
