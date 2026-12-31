"""Exact rational proof-condition demonstration. Not an LRC general proof."""
from fractions import Fraction as F
from math import gcd
import json

def norm(x):
    r=x%1
    return min(r,1-r)

def valid(n, speeds, t):
    return all(norm(v*t)>=F(1,n) for v in speeds)

def extend(n, speeds, t0, w):
    assert speeds and all(v>0 for v in speeds) and w>0
    e=min(norm(v*t0)-F(1,n) for v in speeds)
    m=max(speeds)
    assert e>0 and w*e*n>=m
    a=w*t0
    r=a%1
    if norm(a)>=F(1,n): return t0,e,F(0)
    # Move to the nearest permitted boundary of the new speed's bad arc.
    step=(F(1,n)-r)/w if r<F(1,n) else -(F(1,n)-(1-r))/w
    t=t0+step
    assert abs(step)<=F(1,n*w)<=e/m
    assert valid(n,speeds,t) and norm(w*t)>=F(1,n)
    return t,e,step

def main():
    n=6; base=(1,9,10,11); t0=F(13,25); w=100
    assert gcd(*base)==1
    assert valid(n,base,t0)
    t,e,delta=extend(n,base,t0,w)
    assert t==F(313,600) and e==F(1,30) and delta==F(1,600)
    assert valid(n,base+(w,),t)
    checks=0
    for n in range(4,11):
      for a in range(1,13):
        for b in range(a+1,15):
          base=(a,b)
          for denom in (19,23,31):
            for numer in range(1,denom):
              t0=F(numer,denom)
              e=min(norm(v*t0)-F(1,n) for v in base)
              if e<=0: continue
              M=max(base)
              w=(M/(n*e)).__ceil__()
              for extra in (w,w+1):
                t,_,_=extend(n,base,t0,extra)
                assert valid(n,base+(extra,),t)
                checks+=1
    out={'result':'PASS','illustrative_case':{'n':6,'base':[1,9,10,11],'t0':'13/25','margin':'1/30','added_speed':100,'t':'313/600','delta':'1/600'},'exact_checks':checks,'general_lrc_proof':'NOT_ESTABLISHED'}
    print(json.dumps(out,ensure_ascii=False,sort_keys=True))
if __name__=='__main__':main()
