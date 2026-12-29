from fractions import Fraction as F
from math import isqrt
from pathlib import Path
import csv

if not __debug__:
    raise RuntimeError("Run without -O")

def bounds(q,m):
    s=0
    for n in range(230):
        t=s+m*(-1)**n*q**(2*n+1)/(2*n+1)
        yield min(s,t),max(s,t)
        s=t

def calc(x,y,a=4,b=4):
    A,B=list(bounds(x,a)),list(bounds(y,b))
    lo,hi=A[-1][0]+B[-1][0],A[-1][1]+B[-1][1]
    for digits in (32,100):
        scale=10**digits
        assert int(lo*scale)==int(hi*scale)
        k=int(lo*scale)
        j=len(B)-1
        best=999
        for i,(l,h) in enumerate(A):
            def fits(j):
                return (l+B[j][0])*scale>=k and (h+B[j][1])*scale<k+1
            if not fits(j):
                continue
            while j>0 and fits(j-1):
                j-=1
            if i+j<best:
                best=i+j
                pair=i,j
        print(x,y,digits,best,*pair)
    return lo,hi

with (Path(__file__).resolve().parent.parent/"round-16/axes.csv").open() as f:
    intervals=[calc(F(r["x"]),F(r["y"])) for r in csv.DictReader(f)]
intervals.append(calc(F(1,5),F(1,239),16,-4))
lo=max(l for l,h in intervals)
hi=min(h for l,h in intervals)
assert lo<hi and len(intervals)==6
print("floor100",int(lo*10**100))
for r in (100,1000,10000,1000000):
    N=1+4*sum(isqrt(r*r-i*i) for i in range(r))
    def show(q):
        l,h=(lo-q)*r*r,(hi-q)*r*r
        assert float(l)==float(h)
        return format(float(l),".12g")
    print(r,N,show(F(N,r*r)),show(F("3.14")),show(F("3.141592653589793")))
