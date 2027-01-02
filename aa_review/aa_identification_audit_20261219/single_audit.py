"""Finite ambiguity audit only. Run from aa_identification_audit_20261219.
Python 3.11+. One positive canonical ASCII decimal per line, max 2000 digits.
No archive, other input, label or source value is passed to choose().
"""
import sys, math, hashlib, json, platform, time, tracemalloc
from pathlib import Path
from collections import Counter
import bench

POOL=tuple(q for q in range(29,300,2) if all(q%d for d in range(3,math.isqrt(q)+1,2)))[:50]
MODES=('asc','desc','adaptive')
def check(ok):
    if not ok: raise ValueError('audit invariant failed')
def choose(count,pool,mode):
    # A consecutive arithmetic progression with stride coprime to each unused q.
    # Its bucket sizes are floor(count/q) and ceil(count/q).
    scores={}
    for q in pool:
        a,b=divmod(count,q)
        scores[q]=q*a*(a-1)//2+b*a
    q=min(pool) if mode=='asc' else max(pool) if mode=='desc' else min(pool,key=lambda k:(scores[k],k))
    return q,scores
def step(first,stride,count,q,r):
    offset=((r-first)*pow(stride,-1,q))%q
    check(offset<count)
    return first+offset*stride,stride*q,1+(count-1-offset)//q
def trace(s,mode):
    lo=10**(len(s)-1);hi=10*lo
    f,p,n=lo,1,hi-lo; observed=[];pool=list(POOL);log=[]
    def read(q):
        r=0
        for c in s:r=(10*r+int(c))%q
        observed.append([q,r])
        return r
    for q in bench.A:f,p,n=step(f,p,n,q,read(q))
    initial=dict(address=observed.copy(),first=f,stride=p,count=n)
    for _ in range(3):
        if n==1: break
        q,score=choose(n,pool,mode)
        pool.remove(q)
        before=n
        r=read(q)
        f,p,n=step(f,p,n,q,r)
        log.append(dict(before=before,axis=q,remaining_pair_scores=score,residue=r,
                        removed=before-n,count=n,first=f,stride=p))
    # Independent verifier sees the full input after selection.
    x=int(s)
    for j,row in enumerate([initial]+log):
        prefix=observed[:len(bench.A)+j]
        m=math.prod(q for q,r in prefix)
        check(all(x%q==r for q,r in prefix))
        check(row['stride']==m and row['first']==lo+(x-lo)%m)
        check(row['count']==1+(x-lo)//m+(hi-1-x)//m)
    witness=None if n==1 else f if f!=x else f+p
    if witness is not None:check(witness!=x and lo<=witness<hi and all(witness%q==r for q,r in observed))
    return dict(initial=initial,steps=log,remaining=n,alternative=witness,
                verdict='unique_in_digit_range' if n==1 else 'unresolved',reads=len(observed))
def test():
    for n in range(1,121):
        for q in POOL:
            bins=Counter((11+15*i)%q for i in range(n))
            check(choose(n,[q],'adaptive')[1][q]==sum(v*(v-1)//2 for v in bins.values()))
            for r,v in bins.items():
                a,b,c=step(11,15,n,q,r)
                check(list(range(a,a+b*c,b))==[11+15*i for i in range(n) if (11+15*i)%q==r])
    for x in ['1','9','100000000000','999999999999','1'+'0'*999,'9'*1000]:
        for m in MODES:trace(x,m)
def main():
    test()
    check(hashlib.sha256(Path(bench.__file__).read_bytes()).hexdigest()=='b4a5fa840c38a28f4ecb561149efb5af23874a298526ca8cfecad407855ea5a1')
    rows=[]
    for i,s in enumerate(sys.stdin.read().splitlines()):
        row=dict(line=i+1,sha256=hashlib.sha256(s.encode()).hexdigest(),digits=len(s))
        rows.append(row)
        if not(1<=len(s)<=2000 and s.isascii() and s.isdigit() and s[0]!='0'):
            row['error']='invalid decimal';continue
        row['published']=bench.run([s],'adaptive')
        check(row['published']['added']==[] and row['published']['mismatch']==0)
        row['audit']={}
        for m in MODES[i%3:]+MODES[:i%3]:
            start=time.perf_counter_ns()
            t=trace(s,m)
            dt=time.perf_counter_ns()-start
            tracemalloc.start()
            replay=trace(s,m)
            peak=tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            check(t==replay)
            row['audit'][m]=dict(trace=t,trace_check_ns=dt,python_peak=peak)
    print(json.dumps(dict(python=sys.version,host=platform.platform(),rows=rows),separators=(',',':')))
    if not rows or any('error' in r for r in rows):sys.exit(2)
if __name__=='__main__':main()
