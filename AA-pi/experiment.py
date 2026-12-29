"""AA-pi pilot. Run with Python 3.12, no packages required."""
from fractions import Fraction as F
from random import Random
from bisect import bisect_left, bisect_right
from collections import Counter
import json, csv
from pathlib import Path
out=Path(__file__).resolve().parent

# Machin identity and two successive partial sums, bounding atan(1/q).
def bounds(q):
    s=sum(F((-1)**k,(2*k+1)*q**(2*k+1)) for k in range(24))
    return s,s+F(1,49*q**49)
a,b=bounds(5)
c,d=bounds(239)
LO,HI=16*a-4*d,16*b-4*c
def sensor(scale):
    n=int(LO*scale)
    assert n==int(HI*scale)
    return n
rng=Random(20261229)
cases={'random':[[F(rng.randrange(6000000),10**6) for _ in range(12)] for i in range(2400)],
       'boundary':[[F(3141593+i,10**6)*k/11 for k in [0,*range(11,0,-1)]] for i in range(-120,121) if i]}
def deltas(x):
    return [b-a for a,b in zip(x,x[1:]+x[:1])]
def certify(ds,l,h):
    # pi lies strictly between rational endpoints. Group equal absolute gaps.
    jumps=Counter()
    for z in ds:
        jumps[abs(z)] += (z<0)-(z>0)
    if any(l<t<h and v for t,v in jumps.items()): return None
    return sum(v for t,v in jumps.items() if t>=h)
def score(ds):
    # Independent principal-difference wrapping with a certified rational enclosure.
    assert all(abs(z)<LO or abs(z)>HI for z in ds)
    p=(LO+HI)/2
    return sum((z+p)%(2*p)-p for z in ds)/(2*p)
def run(mode,cap,targets):
    l,h=F(3),F(4)
    cost=0
    scales=Counter()
    history=[]
    def count(x,y):
        return max(0,bisect_left(targets,y)-bisect_right(targets,x))
    while cost<cap:
        if mode=='select':
            def utility(base):
                size=(base-1).bit_length()
                scale=(scales[base] or 1)*base
                expected=F(0)
                width=F(0)
                for k in range(int(l*scale),int(h*scale)+1):
                    x,y=max(l,F(k,scale)),min(h,F(k+1,scale))
                    if y>x:
                        expected+=(y-x)*count(x,y)/(h-l)
                        width+=(y-x)**2/(h-l)
                return (count(l,h)-expected)/size, (h-l-width)/size,-base
            base=max((b for b in range(2,17) if (b-1).bit_length()<=cap-cost),key=utility)
        elif mode=='mix':
            base=[10,10,7][len(history)%3]
        else: base=int(mode)
        bits=(base-1).bit_length()
        if cost+bits>cap: break
        scale=(scales[base] or 1)*base
        scales[base]=scale
        n=sensor(scale)
        l,h=max(l,F(n,scale)),min(h,F(n+1,scale))
        cost+=bits
        assert l<LO<HI<h
        history.append([base,n%base,cost,str(l),str(h)])
    return l,h,cost,history

results=[]
with open(out/'cases.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['group','id',*['angle_'+str(k) for k in range(12)],'winding'])
    for group,angles in cases.items():
        edges=list(map(deltas,angles))
        truth=list(map(score,edges))
        assert all(q.denominator==1 for q in truth)
        for i,(x,q) in enumerate(zip(angles,truth)): w.writerow([group,i,*x,int(q)])
        targets=sorted(abs(z) for ds in edges for z in ds if 3<abs(z)<4)
        for cap in [0,8,11,12,16,20,24]:
            for mode in ['10','7','2','mix','select']:
                l,h,cost,history=run(mode,cap,targets)
                pred=[certify(ds,l,h) for ds in edges]
                errors=sum(v!=q for v,q in zip(pred,truth) if v is not None)
                unknown=[i for i,v in enumerate(pred) if v is None]
                assert not errors
                results.append(dict(group=group,cap=cap,mode=mode,bits_used=cost,lower=str(l),upper=str(h),
                                    width=str(h-l),confirmed=len(edges)-len(unknown),errors=errors,unknown_ids=unknown,history=history))
                if cap in [0,8,11,12,16,20,24] and (mode in ['10','2','select'] or cap in [11,12]):
                    print(group,cap,mode,cost,len(edges)-len(unknown),str(h-l),''.join('0123456789ABCDEFG'[row[0]] for row in history))
(out/'results.json').write_text(json.dumps(results,indent=1)+'\n')

# Two gaps on opposite sides of pi, with the same orientation.
# The other ten steps share the return path.
x=[F(0),F(313,100)]+[F(6275,1000)*k/10 for k in range(10,0,-1)]
ds=deltas(x)
checks={}
for mode,bits in [('10',8),('7',3),('mix',11),('2',11)]:
    l,h,cost,_=run(mode,bits,[])
    checks[mode]=dict(lower=str(l),upper=str(h),bits=cost,winding=certify(ds,l,h))
assert [v['winding'] for v in checks.values()]==[None,None,-1,-1]
assert score(ds)==-1
print(checks)
(out/'example.json').write_text(json.dumps(dict(angles=list(map(str,x)),checks=checks),indent=1)+'\n')
