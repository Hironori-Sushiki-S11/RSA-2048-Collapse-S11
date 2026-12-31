"""Exact tests of a proved orbit obstruction bound; not a general lonely runner proof."""
from fractions import Fraction as F
from math import gcd
from itertools import combinations
import json

def dist(x):
    r=x%1
    return min(r,1-r)

def valid(n, speeds,t):
    return all(dist(v*t)>=F(1,n) for v in speeds)

def bound(n,q,w):
    d=gcd(w,q);m=q//d
    # Open bad arc of length 2/n; at most ceil(2m/n) points of an m-point grid
    return d*((2*m+n-1)//n)

def orbit(n,q,base,additions,t):
    assert all(v%q==0 for v in base) and valid(n,base,t)
    shifts=[(t+F(j,q))%1 for j in range(q)]
    masks=[[dist(w*s)<F(1,n) for s in shifts] for w in additions]
    actual=[sum(bits) for bits in masks]
    bounds=[bound(n,q,w) for w in additions]
    assert all(a<=b for a,b in zip(actual,bounds)),(n,q,base,additions,t,actual,bounds)
    survivors=sum(all(dist(w*s)>=F(1,n) for w in additions) for s in shifts)
    assert survivors >= max(0,q-sum(bounds)), (n,q,additions,t,survivors,bounds)
    return {'bad_counts':actual,'upper_bounds':bounds,'survivors':survivors,'guaranteed':max(0,q-sum(bounds))}

def main():
    checks=0;guaranteed=0;zero_cases=0
    # Base one speed q; t=a/(n*q) is tested only if base condition passes.
    for n in range(4,11):
        for q in range(2, min(n,8)+1):
            base=(q,)
            for a in range(1,15):
                t=F(a,n*q)
                if not valid(n,base,t):continue
                candidates=[w for w in range(1,13) if w!=q]
                for ws in combinations(candidates,2):
                    out=orbit(n,q,base,ws,t)
                    checks+=1
                    guaranteed+=int(out['guaranteed']>0)
                    zero_cases+=int(out['survivors']==0)
    n=6;q=6;base=(6,12,18);ws=(3,9);t=F(1,24)
    example=orbit(n,q,base,ws,t)
    assert example['survivors']==0 and example['upper_bounds']==[3,3]
    outside=F(1,5)
    assert valid(n,base+ws,outside)
    assert outside not in {(t+F(j,q))%1 for j in range(q)}
    report={'status':'PASS','tests':checks,'sufficient_bound_guarantees':guaranteed,
            'zero_survivor_fibers':zero_cases,'example':example,
            'outside_witness':str(outside),'general_proof':'OPEN'}
    print(json.dumps(report,sort_keys=True,ensure_ascii=False))
    return report

if __name__=='__main__':main()
