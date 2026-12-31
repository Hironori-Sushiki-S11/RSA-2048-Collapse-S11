"""Exact quotient-fiber address map for fixed integer-speed runner instances.

All times and endpoints use fractions.Fraction; this is an exact finite
method for fixed inputs, not a universal lonely-runner existence proof.
"""
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
import json


def distance(x):
    a = x % 1
    return min(a, 1-a)


def valid(n, velocities, t):
    return all(distance(v*t) >= F(1,n) for v in velocities)


def all_critical_points(n, velocities):
    """All boundaries where some ||v*t|| crosses 1/n in [0,1)."""
    return sorted({F(0), F(1)} | {
        F(n*k+s,n*v)
        for v in velocities for k in range(v) for s in (1,n-1)
    })


def quotient_map(n, velocities, q):
    """For beta in [0,1/q), track all q lifts beta+j/q.

    A fixed q-fiber need not contain a witness, but every t belongs to
    exactly one of these fibers. Include boundary points as separate cells.
    """
    h = F(1,q)
    cut = sorted({F(0), h} | {x % h for x in all_critical_points(n,velocities)})
    cells = []
    for i in range(len(cut)-1):
        a,b = cut[i],cut[i+1]
        for kind,beta in (('point',a),('interval',(a+b)/2)):
            good = [j for j in range(q) if valid(n,velocities,(beta+F(j,q)) % 1)]
            cells.append({'kind':kind,'beta':str(beta),
                          'right':str(a if kind=='point' else b),
                          'valid_lifts':good,'count':len(good)})
    return cells


def direct_valid(n, velocities):
    edges = all_critical_points(n,velocities)
    return (any(valid(n,velocities,t) for t in edges[:-1]) or
            any(valid(n,velocities,(a+b)/2) for a,b in zip(edges,edges[1:])))


def certify(n, velocities, q):
    cells = quotient_map(n, velocities, q)
    inside = [(c['beta'],c['valid_lifts']) for c in cells if c['count']]
    assert bool(inside) == direct_valid(n, velocities)
    return {'n':n,'velocities':list(velocities),'q':q,'cells':len(cells),
            'nonempty_cells':len(inside),'witness':
            (str((F(inside[0][0])+F(inside[0][1][0],q))%1) if inside else None)}


def orbit_sets(n, q, velocities, t):
    phases = [(t+F(j,q))%1 for j in range(q)]
    bad = [{j for j,phase in enumerate(phases) if distance(v*phase) < F(1,n)}
           for v in velocities]
    union=set().union(*bad)
    overlaps=set.intersection(*bad) if bad else set()
    return {'bad':[sorted(s) for s in bad], 'overlap':sorted(overlaps),
            'good':[j for j in range(q) if j not in union]}


def run():
    n=4;q=3;velocities=(3,1,2);t=F(1,12)
    o=orbit_sets(n,q,velocities[1:],t)
    assert o=={'bad':[[0],[0,1]],'overlap':[0],'good':[2]},o
    assert valid(n,velocities,F(3,4))

    n=6;q=6;velocities=(6,12,18,3,9);initial=F(1,24)
    o2=orbit_sets(n,q,(3,9),initial)
    assert not o2['good']
    cells=quotient_map(n,velocities,q)
    points=[c for c in cells if c['count'] and c['kind']=='point']
    intervals=[c for c in cells if c['count'] and c['kind']=='interval']
    assert valid(n,velocities,F(1,5))
    assert any(c['count'] and F(c['beta']) < F(1,5)%F(1,q) < F(c['right']) for c in cells if c['kind']=='interval')

    survey=[]
    for n in range(4,7):
        for v in combinations(range(1,10),n-1):
            for q in (2,3,4):
                survey.append(certify(n,v,q))
    assert len(survey)==(84+126+126)*3
    report={'status':'PASS','cross_checks':len(survey),
            'pair_overlap_case':o,
            'failed_fiber_case':o2,
            'rescued_case':{'q':6,'n':6,'velocities':[6,12,18,3,9],
                            'initial_fiber_t':'1/24','outside_witness':'1/5',
                            'quotient_cells':len(cells),'nonempty_points':len(points),
                            'nonempty_intervals':len(intervals)},
            'sample':[survey[0], survey[-1]],
            'general_proof':'OPEN'}
    with open('/mnt/data/aa_fiber_global_20261231.json','w') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,sort_keys=True)
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))

if __name__=='__main__':
    run()
