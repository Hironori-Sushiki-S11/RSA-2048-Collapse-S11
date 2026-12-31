"""Exact modular Address lemma and finite survey. NOT a general LRC proof."""
from fractions import Fraction as F
from itertools import combinations
import json

def valid(n, speeds, time):
    return all(min((v*time)%1,(-v*time)%1)>=F(1,n) for v in speeds)

def unblocked(n, speeds):
    return [q for q in range(2,n+1) if all(v%q for v in speeds)]

def brute(n, speeds):
    return [(a,q) for q in range(2,n+1) for a in range(1,q)
            if valid(n,speeds,F(a,q))]

def run():
    rows=[]
    for n in range(4,8):
        vectors=list(combinations(range(1,16),n-1))
        good=0
        for v in vectors:
            qs=unblocked(n,v)
            times=brute(n,v)
            assert bool(qs)==bool(times), (n,v)
            for q in qs:
                assert valid(n,v,F(1,q))
            good+=bool(qs)
        rows.append({'n':n,'vectors':len(vectors),
                     'low_denominator_witness':good,
                     'low_denominator_obstructed':len(vectors)-good})
    assert sum(x['vectors'] for x in rows)==9828
    assert sum(x['low_denominator_witness'] for x in rows)==7108
    v=(1,9,10,11,12);n=6;t=F(31,60)
    cover={str(q):[s for s in v if s%q==0] for q in range(2,n+1)}
    assert all(cover.values()) and valid(n,v,t)
    distances={str(s):str(min((s*t)%1,(-s*t)%1)) for s in v}
    assert min(map(F,distances.values()))==F(1,6)
    return {'status':'PASS','survey':rows,'total_witness':7108,
            'total_obstructed':2720,'example_witness':str(t),
            'example_distances':distances,'general_proof':'OPEN'}

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,ensure_ascii=False))
