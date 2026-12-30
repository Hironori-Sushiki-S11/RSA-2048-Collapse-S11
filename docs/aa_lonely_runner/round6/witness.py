"""Exact certificate construction. Pass ten integers from 1..31 and five positive integers."""
from fractions import Fraction as Q
from sys import argv


def grids(base,extras):
    # The first failing cardinality is not a counterexample. Try all certified scales.
    if len(extras)==5:
        for k in range(5):
            m=5-k
            for h in (384,512,640,768,1024,2048):
                v=extras[k]
                if (4*v>5*h if m==5 else (8*v>=h if m==1 else 8*v>m*h)):
                    yield 8*h,4,base+extras[:k],extras[k:]
        yield 2048,0,base+extras,[]
    else:
        # Round 5
        for k in range(4):
            m=4-k
            for d,r in [(4096,4),(4096,2),(8192,2)]:
                if 16*r*extras[k]>=m*d+int(m>1):
                    yield d,r,base+extras[:k],extras[k:]
        yield 2048,0,base+extras,[]


def witness(base,extras):
    if len(base)!=10 or len(extras)!=5 or min(base+extras)<1 or max(base)>31:
        raise ValueError("expected ten integers in 1..31 and five positive integers")
    original=base+extras
    extras=sorted(set(extras))
    if extras[0]<=31 or len(extras)<5:
        if len(extras)==5:
            base=base+[extras.pop(0)]
        else:
            base=base+[1]
            fresh=32
            while len(extras)<4:
                if fresh not in extras:
                    extras.append(fresh)
                fresh+=1
        # Bring small extras or repeated speeds under the round-4 construction directly
        # by additionally testing its three-free-speed grids if needed.
    attempts=[]
    def candidates():
        yield from grids(base,sorted(extras))
        if len(extras)==4 and min(extras)<=31:
            v=sorted(extras)
            fixed=base+[v[0]]
            for k,(d,r) in enumerate([(2048,1),(4096,1),(4096,1),(2048,0)]):
                if k==3 or v[k+1]>=[385,513,256][k]:
                    yield d,r,fixed+v[1:k+1],v[k+1:]
    for d,r,fixed,remaining in candidates():
        def margin(a):
            return min(min(a*v%d,-a*v%d)-d//16-r*v for v in fixed)
        best,a=max((margin(i),i) for i in range(d//2+1))
        attempts.append((d,r,len(remaining),best>=0))
        if best>=0:
            break
    else:
        raise ArithmeticError("all scales exhausted")
    t,stop=Q(a-r,d),Q(a+r,d)
    jumps=[]
    while True:
        blocked=[v for v in remaining if abs(t*v-round(t*v))<Q(1,16)]
        if not blocked:
            break
        nxt,v=max((Q(16*round(t*u)+1,16*u),u) for u in blocked)
        if not t<nxt<=stop:
            raise ArithmeticError("jump outside interval")
        jumps.append((v,str(t),str(nxt)))
        t=nxt
    if any(abs(t*v-round(t*v))<Q(1,16) for v in original):
        raise ArithmeticError("invalid witness")
    return t,attempts,jumps


if __name__=="__main__":
    a=list(map(int,argv[1:]))
    print(witness(a[:10],a[10:]))
