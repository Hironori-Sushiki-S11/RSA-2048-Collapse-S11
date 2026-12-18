"""Finite record identification only. Python 3.12, no external packages."""
import sys,math,random,time,hashlib,json,tracemalloc,platform,statistics
from pathlib import Path
from collections import defaultdict,Counter
start=time.perf_counter_ns
def ms(t):return (start()-t)/1e6
A=[3,5,7,11,13,17,19,23]
def generate(kind,n,seed):
    r=random.Random(seed)
    xs=[]
    while len(xs)<n:
        if kind.startswith('dense'):
            x=r.randrange(10**999,10**1000-10**20)
            xs.append(str(x))
            if kind.endswith('paired'):xs.append(str(x+math.prod(A)*r.randint(1,100000)))
        else:
            e=r.randrange(332192810,432192810)
            d=r.randrange(1,10**10)
            xs.append((e,d))
            if kind.endswith('paired'):xs.append((e+7920*r.randint(1,100000),d))
    assert len(set(xs))==n
    r.shuffle(xs)
    return xs
def run(xs,mode):
    t=start()
    dense=isinstance(xs[0],str)
    data=list(map(int,xs)) if dense else xs
    pool=[q for q in range(29,300,2) if all(q%d for d in range(3,math.isqrt(q)+1,2))][:50]
    calls=0
    def obs(i,q):
        nonlocal calls
        calls+=1
        if dense:return data[i]%q
        e,d=data[i]
        return (pow(2,e,q)+d)%q
    prep=ms(t)
    axes=A.copy()
    ids=range(len(xs))
    rows=[tuple(obs(i,q) for q in axes) for i in ids]
    original=rows.copy()
    initial=len(set(rows))
    while True:
        groups=defaultdict(list)
        for i,row in enumerate(rows):groups[row].append(i)
        multi=[g for g in groups.values() if len(g)>1]
        if not multi or not pool:break
        best=pool[-1] if mode=='desc' else pool[0]
        if mode=='adaptive':
            least=math.inf
            for q in pool:
                left=sum(c*(c-1)//2 for g in multi for c in Counter(obs(i,q) for i in g).values())
                if left<least:least,best=left,q
                if not left:break
        axes.append(best)
        pool.remove(best)
        rows=[row+(obs(i,best),) for i,row in enumerate(rows)]
    before_replay=calls
    mismatch=sum(row[:8]!=original[i] or row!=tuple(obs(i,q) for q in axes) for i,row in enumerate(rows))
    unique=len(set(rows))
    return dict(prep_ms=prep,total_ms=ms(t),initial_unique=initial,added=axes[8:],unique=unique,mismatch=mismatch,calls= calls,before_replay=before_replay)
def main():
    seed=int(sys.argv[1])
    out=[]
    for k in ['sparse','sparse_paired','dense','dense_paired']:
        for n in [24,240,2400]:
            for j in range(5):
                t=start()
                xs=generate(k,n,seed+10000*j+n)
                gen=ms(t)
                h=hashlib.sha256(repr(xs).encode()).hexdigest()
                modes=['asc','desc','adaptive']
                times={m:[] for m in modes}
                for z in range(3):
                    for m in modes[z:]+modes[:z]:times[m].append(run(xs,m))
                for m in modes:
                    tracemalloc.start()
                    v=run(xs,m)
                    peak=tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    for key in ['total_ms','prep_ms']:
                        v[key]=statistics.median(u[key] for u in times[m])
                    assert all(all(u[a]==v[a] for a in ['added','unique','mismatch','calls']) for u in times[m])
                    out.append(dict(kind=k,n=n,rep=j,mode=m,input_sha=h,gen_ms=gen,peak_bytes=peak,**v))
    print(json.dumps(dict(seed=seed,python=sys.version,platform=platform.platform(),rows=out),indent=2))
if __name__=='__main__':main()
