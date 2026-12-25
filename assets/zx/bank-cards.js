/* /zh/hk/bank-cards/: the filter over the list, and the table as a picture */
(function(Z){var $=Z.$,rows=[].slice.call(document.querySelectorAll('.bk')),pick='';
function has(t){return !pick||t.split(' ').indexOf(pick)>=0}
Z.seg($('pk'),function(v){pick=v;rows.forEach(function(r){r.hidden=!has(r.dataset.t)});$('wy').textContent=D.why[v]});
if(location.hash){var h=document.getElementById(location.hash.slice(1));if(h&&h.tagName==='DETAILS')h.open=true}
$('cb').appendChild(Z.share('香港银行卡',function(){var R=D.rows.filter(function(r){return has(r.t)}),k={'':'','app':'手机就能开','free':'不收月费','cash':'内地取现免费','fx':'消费免外币费'}[pick];
 return {file:'香港银行卡-'+D.day,title:k?'香港银行卡：'+k:'香港银行卡怎么选',sub:'内地身份证开户，最普通的户口。取现是在内地每次的手续费，「免 / 」指用指定银行的取款机免费。'+D.day.replace(/-/g,'.')+' 核对。',disc:'收费以银行公布为准',
 plot:function(w,wide){var x=ZShare.text,q=ZShare.rect,C=[0,.36,.55,.76],H=['银行','开户','月费','内地取现'],z=wide?15:12.5,rh=wide?36:40,o='';if(wide){C=[0,.24,.41,.57,.8];H.push('内地消费')}
  H.forEach(function(t,i){o+=x(C[i]*w,12,t,z-1.5,500,'#8f92bd')});
  R.forEach(function(r,j){var s=24,y=22+j*rh,t=y+rh/2+5,has=function(k){return r.t.split(' ').indexOf(k)>=0?'#7cd6f0':'#f0f1ff'};o+=q(0,y,w,1,'#2b2e58',0)+'<image data-from="#'+r.i+' img" x="0" y="'+(y+rh/2-s/2)+'" width="'+s+'" height="'+s+'" rx="5"/>'+x(s+8,t,r.n,z+1,800,'#f0f1ff')+x(C[1]*w,t,r.a,z,600,has('app'))+x(C[2]*w,t,r.f,z,600,has('free'))+x(C[3]*w,t,r.c,z,600,has('cash'));if(wide)o+=x(C[4]*w,t,r.p,z,600,has('fx'))});
  return {h:24+R.length*rh,html:o}}}}));
})(Z);
