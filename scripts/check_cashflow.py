"""Check the sums in assets/zx/cashflow.js: 4,000 random lives, worked out again on their own. Needs node.

    python scripts/check_cashflow.py

Here a withdrawal is found by bisection, where the page uses a formula. Run it after changing SIM.
"""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVES = r"""let sd=7;const R=()=>{sd=(sd*1103515245+12345)%2147483648;return sd/2147483648},ri=(a,b)=>Math.floor(a+R()*(b-a+1));
const out=[];for(let n=0;n<4000;n++){const age=ri(22,62),end=ri(age+5,100),P={age,end,a:ri(0,900)*1e3,t4:ri(0,900)*1e3,r4:ri(0,400)*1e3,inc:ri(0,300)*1e3,sv:ri(0,30)*1e3,svt:R()<.5?'T':'R',exp:ri(10,150)*1e3,bar:ri(0,60)*1e3,r:ri(0,80)/1e3,ssa:ri(62,70),ss:ri(0,50)*1e3,free:ri(0,100)*1e3,tax:ri(0,45)/100};
let st=[{age,k:'wbo'[ri(0,2)]}],g=age;while(R()<.6){g+=ri(1,15);if(g>=end)break;st.push({age:g,k:'wbo'[ri(0,2)]})}
const ev=[];while(R()<.6){const k=['gap','fired','baby','big','ill','crash','cheap','win','raise'][ri(0,8)];ev.push({k,age:ri(age,end-1),n:ri(1,12),v:k==='crash'?ri(5,50):ri(1,80)*1e3})}
out.push({P,st,ev,R:S.run(st,ev,P)})}
process.stdout.write(JSON.stringify(out));"""
src = open(os.path.join(ROOT, "assets", "zx", "cashflow.js"), encoding="utf-8").read()
src = src[:src.index("var ART=")]
D = json.loads(subprocess.run(["node", "-"], input=(src + "\nconst S=SIM;" + LIVES).encode(), capture_output=True, check=True).stdout)


def tx(x, P):
    return max(0, x - P["free"]) * P["tax"]


worst=0;bal=0;broke=0;early=0
for d in D:
    P,st,ev=d['P'],d['st'],d['ev'];a,t,r=P['a'],P['t4'],P['r4'];out=None
    for i,y in enumerate(d['R']['Y']):
        g=P['age']+i;k=[s['k'] for s in st if s['age']<=g][-1]
        on=[e for e in ev if e['age']<=g<e['age']+e['n']];S=lambda *q:sum(e['v'] for e in on if e['k'] in q)
        idle=any(e['k'] in('gap','fired') for e in on)
        w=P['inc']+S('raise') if k=='w' and not idle else 0;b=P['bar'] if k=='b' and not idle else 0
        s=P['ss'] if g>=P['ssa'] else 0;out_=max(0,P['exp']-S('cheap'))+S('baby','big','ill')
        for c in(min(P['sv'],w),0):
            base=w+b+.85*s-(c if P['svt']=='T' else 0);net=w+b+s+S('win')-c-out_-tx(base,P)
            if net>=0 or -net<=a:break
        pen=.1 if g<60 else 0
        after=lambda q:q-(tx(base+q,P)-tx(base,P))-pen*q      # what is left of q taken from the traditional account
        def need_t(n,cap):
            if after(cap)<=n:return cap
            lo,hi=0,cap
            for _ in range(200):
                m=(lo+hi)/2
                if after(m)<n:lo=m
                else:hi=m
            return hi
        n=max(0,-net);da=dt=dr=0
        if n>0:
            if g>=60:
                cap=min(t,max(0,P['free']-base));dt=need_t(n,cap);n-=after(dt)
                da=min(n,a);n-=da;dr=min(n,r);n-=dr
                got=after(dt);x=need_t(n+got,t) if n>.5 else dt;n-=after(x)-got;dt=x
            else:
                da=min(n,a);n-=da
                if n>.5:dt=need_t(n,t);n-=after(dt)
                if n>.5:dr=min(n/.9,r);n-=dr*.9
                early+=dt+dr>0
        G=1+P['r']
        cr=[e for e in on if e['k']=='crash']
        if cr:
            G=1
            for e in cr:G*=1-e['v']/100
        a=(a-da)*G+max(0,net);t=(t-dt)*G+(c if P['svt']=='T' else 0);r=(r-dr)*G+(c if P['svt']=='R' else 0)
        if n>.5 and out is None:out=g
        worst=max(worst,abs(a-y['a']),abs(t-y['t']),abs(r-y['r']),abs((n if n>.5 else 0)-y['short']))
        # every dollar in is a dollar out
        IN=y['w']+y['b']+y['s']+y['x']+y['da']+y['dt']+y['dr']+y['short'];OUT=y['spend']+y['extra']+y['tax']+y['pen']+y['s4']+y['sa']
        bal=max(bal,abs(IN-OUT))
    assert out==d['R']['out'],(out,d['R']['out']);broke+=out is not None
print(len(D),'lives, broke',broke,'years with early 401k use',early,'| largest difference $%.4f, in-out gap $%.4f'%(worst,bal))
