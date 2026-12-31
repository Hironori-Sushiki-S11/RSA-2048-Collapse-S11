"""Exact continuous orbit escape and finite obstruction; no general proof."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

N=6
BASE=(6,12,18)
ADDITIONS=(3,9)
T0=F(1,24)
Q=6

def distance(v,t):
    p=(v*t)%1
    return min(p,1-p)

def valid(speeds,t):
    return all(distance(v,t)>=F(1,N) for v in speeds)

def critical(speeds):
    return sorted({F(0),F(1)} | {F(N*k+a,N*v) for v in speeds for k in range(v) for a in (1,N-1)})

def component(speeds,t):
    b=critical(speeds)
    for a,c in zip(b,b[1:]):
        if a<t<c and valid(speeds,(a+c)/2):return (a,c)
    raise AssertionError('not interior of positive valid cell')

def valid_subcells(a,b,speeds):
    a,b=F(a),F(b)
    pts=[a]+[x for x in critical(speeds) if a<x<b]+[b]
    cells=[]
    for l,r in zip(pts,pts[1:]):
        if valid(speeds,(l+r)/2):cells.append((l,r))
    return cells

def f(x): return str(x)

base_interval=component(BASE,T0)
assert base_interval==(F(1,36),F(5,108)),base_interval
fixed=[{'j':j, 't':f((T0+F(j,Q))%1), 'valid':valid(BASE+ADDITIONS,(T0+F(j,Q))%1)} for j in range(Q)]
assert not any(x['valid'] for x in fixed)
translated=[]
for j in range(Q):
    lo,hi=(base_interval[0]+F(j,Q),base_interval[1]+F(j,Q))
    assert hi<=1
    cells=valid_subcells(lo,hi,BASE+ADDITIONS)
    translated.append({'j':j,'interval':[f(lo),f(hi)],'valid_subintervals':[[f(l),f(r)] for l,r in cells], 'valid_lengths':[f(r-l) for l,r in cells]})
witness=F(1,5)
assert valid(BASE+ADDITIONS,witness)
assert base_interval[0] < witness-F(1,6) < base_interval[1]
assert any(l<witness<r for x in translated for l,r in [[F(k) for k in p] for p in x['valid_subintervals']])

out={'status':'PASS','general_proof':'OPEN','base':BASE,'additions':ADDITIONS,'n':N,
     'q':Q,'base_time':f(T0),'base_valid_component':[f(z) for z in base_interval],
     'fixed_orbit':fixed,'translated_components':translated,'off_orbit_witness':f(witness),
     'escape_shift_j':1,'escape_base_time':f(witness-F(1,6)),
     'total_valid_subintervals':sum(len(x['valid_subintervals']) for x in translated)}
path=Path(__file__).with_suffix('.json');path.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'status':'PASS','base_valid_component':out['base_valid_component'],
  'fixed_orbit_successes':sum(x['valid'] for x in fixed),
  'continuous_valid_subintervals':out['total_valid_subintervals'],
  'escape_time':out['off_orbit_witness'],'general_proof':'OPEN'},ensure_ascii=False,sort_keys=True))
