"""Construct a simultaneous time using integer comparisons and rational jumps."""
from fractions import Fraction as Q
from sys import argv

def choose(base, extras):
    # A repeated speed imposes the same constraint. A bounded extra can join base.
    extra = sorted(set(extras))
    if len(extra)<4 or extra[0]<=31:
        if len(extra)==4:
            base = base+[extra.pop(0)]
        extra = sorted(extra+[1]*(3-len(extra)))
        # Round 4; the base has at most 12 members.
        x,y,z = extra
        if x>=385:
            yield 2048,1,base,extra
        elif y>=513:
            yield 4096,1,base+[x],[y,z]
        elif z>=256:
            yield 4096,1,base+[x,y],[z]
        else:
            yield 2048,0,base+extra,[]
        return
    for k in range(4):
        q=4-k
        for d,r in [(4096,4),(4096,2),(8192,2)]:
            # L=2r/d. For q=1 equality suffices.
            if 16*r*extra[k] >= q*d + int(q>1):
                yield d,r,base+extra[:k],extra[k:]
    yield 2048,0,base+extra,[]

def gap(t,v):
    return abs(t*v-round(t*v))

def witness(base, extras):
    if len(base)!=11 or len(extras)!=4 or min(base+extras)<1 or max(base)>31:
        raise ValueError("11 speeds in 1..31 followed by four positive integer speeds")
    attempts=[]
    for d,r,fixed,tail in choose(base,extras):
        best=-1
        for a in range(d//2+1):
            slack=min(min(a*v%d,d-a*v%d)-d//16-r*v for v in fixed)
            if slack>best:
                best,center=slack,a
        attempts.append((d,r,len(tail),best>=0))
        if best>=0:
            break
    else:
        raise ArithmeticError("grid exhausted")
    t=Q(center-r,d)
    stop=Q(center+r,d)
    history=[]
    while True:
        blocked=[v for v in tail if gap(t,v)<Q(1,16)]
        if not blocked:
            break
        right,v=max((Q(16*round(t*w)+1,16*w),w) for w in blocked)
        if not t<right<=stop:
            raise ArithmeticError("outside certified interval")
        history.append((v,str(t),str(right)))
        t=right
    if min(gap(t,v) for v in base+extras)<Q(1,16):
        raise ArithmeticError("incorrect time")
    return t,attempts,history

if __name__=="__main__":
    vs=list(map(int,argv[1:]))
    print(witness(vs[:11],vs[11:]))
