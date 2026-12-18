"""Precommit: 100 independent draws each at 11 and 12 digits after commit.
Use secrets.randbits(128) once. Report all, including unresolved and losses.
First eight published axes. Budget two further scalar observations:
digit sum mod 10 then ONE axis from POOL, or two descending ordinary axes.
Compare all 50 fixed alternatives, minimize remaining pairs, tie by smaller axis.
Scores before target observation. Same-count/different-choice witness required.
No timing claim. The planner sees only candidate values computed from the Address.
"""
import sys,random,json,math,hashlib
from collections import Counter
from single_audit import POOL,bench,step,check
def digit(x):return sum(map(int,str(x)))%10
def plan(xs):
    scores={q:sum(v*(v-1)//2 for v in Counter(x%q for x in xs).values()) for q in POOL}
    return min(POOL,key=lambda q:(scores[q],q)),scores
def single(x):
    d=len(str(x));lo=10**(d-1);hi=lo*10
    check(d in (11,12))
    f,p,n=lo,1,hi-lo
    address=[]
    for q in bench.A:
        r=x%q;address.append(r)
        f,p,n=step(f,p,n,q,r)
    initial=list(range(f,hi,p))
    check(n==len(initial) and x in initial)
    h=digit(x)
    xs=[v for v in initial if digit(v)==h]
    q,scores=plan(xs)
    def verify(pool,axes):
        kept=[v for v in pool if all(v%m==x%m for m in axes)]
        check(x in kept and len(set(kept))==len(kept))
        return kept
    adaptive=verify(xs,[q])
    fixed={m:len(verify(xs,[m])) for m in POOL}
    direct=verify(initial,POOL[-2:])
    check(fixed[q]==len(adaptive))
    # Alternative enumeration from a known witness, used only by verifier.
    ref=[v for v in range(x-((x-lo)//p)*p,hi,p) if digit(v)==h and (v-x)%q==0]
    check(adaptive==ref)
    return dict(x=x,d=d,address=address,before=n,digit=h,held=len(xs),axis=q,
                scores=scores,residue=x%q,remaining=adaptive,fixed=fixed,direct=len(direct))
def summary(rows):
    def stats(ns):return [sum(v==1 for v in ns),sum(ns)/len(ns)]
    const={m:stats([r['fixed'][m] for r in rows]) for m in POOL}
    witness=next(([a['x'],b['x']] for a in rows for b in rows if a['held']==b['held'] and a['axis']!=b['axis']),None)
    return dict(axes=dict(Counter(r['axis'] for r in rows)),same_count_witness=witness,
                adaptive=stats([len(r['remaining']) for r in rows]),fixed=const,
                best_fixed_by_mean=min(const,key=lambda m:const[m][1]),
                direct=stats([r['direct'] for r in rows]),
                beats_ties_loses_277=[sum(sign==(len(r['remaining'])>r['fixed'][277])-(len(r['remaining'])<r['fixed'][277]) for r in rows) for sign in [-1,0,1]])
if __name__=='__main__':
    if sys.argv[1]=='one':
        print(json.dumps(single(int(sys.argv[2]))));sys.exit()
    seed=int(sys.argv[1]);rng=random.Random(seed)
    rows=[single(rng.randrange(10**(d-1),10**d)) for d in (11,12) for _ in range(100)]
    print(json.dumps(dict(seed=seed,summary={d:summary([r for r in rows if r['d']==d]) for d in (11,12)},rows=rows),separators=(',',':')))
