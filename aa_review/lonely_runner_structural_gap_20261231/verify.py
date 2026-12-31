"""Verify the whole-gap theorem on finite inputs; see README for the proof."""
from fractions import Fraction as F
from math import gcd

def dist(x):
    r=x%1
    return min(r, 1-r)

def valid(n,speeds,t):
    return all(dist(v*t)>=F(1,n) for v in speeds)

def points(n,speeds):
    boundaries=sorted({F(0),F(1)}|{F(n*k+s,n*v)
        for v in speeds for k in range(v) for s in (1,n-1)})
    witnesses=[t for t in boundaries[:-1] if valid(n,speeds,t)]
    open_intervals=[(a,b) for a,b in zip(boundaries,boundaries[1:])
                    if valid(n,speeds,(a+b)/2)]
    total=sum((b-a for a,b in open_intervals),F(0))
    return witnesses, total

def run():
    for n in range(3,17):
        speeds=tuple(range(1,n))
        got,length=points(n,speeds)
        expected=[F(a,n) for a in range(1,n) if gcd(a,n)==1]
        assert got==expected,(n,got,expected)
        assert length==0
        print(n,len(got),length)
    for n in (4,6,9):
        for d in (2,5,11):
            speeds=[d*v for v in range(1,n)]
            for a in range(1,n):
                assert valid(n,speeds,F(a,n*d))==(gcd(a,n)==1)
    _, length=points(4,(1,2,4))
    assert length==F(1,8),length
    print('PASS: exact finite checks, theorem remains special-family only')

if __name__=='__main__':
    run()
