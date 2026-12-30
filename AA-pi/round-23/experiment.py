"""AA-pi 23. Python 3.10+, standard library. Run without -O."""
from pathlib import Path
import csv, gc, json, random, tracemalloc, platform, hashlib
from statistics import median
from time import perf_counter_ns
from fractions import Fraction

if not __debug__:
    raise RuntimeError('Assertions required')
here = Path(__file__).resolve().parent
base = here.parent / 'round-22'
# Import only arithmetic definitions from the verified round 22 snapshot.
src = (base/'verify.py').read_bytes()
assert hashlib.sha1(b'blob %d\0'%len(src)+src).hexdigest() == '7f5ba84acf64597603b523eb053026b592e1db8e'
api = {'__file__':str(base/'verify.py')}
exec(compile(src.decode().split('with (root/')[0], 'round-22/verify.py', 'exec'), api)
engine, header, shape, parse = (api[k] for k in ('engine','header','shape','parse'))
lines = (base/'exact.txt').read_text().splitlines()
assert lines[0] == header('110')
ref = [tuple(map(parse,l.split(','))) for l in lines[1:]]
with (here.parent/'round-17/results.csv').open() as f:
    assert ref[:-1] == [tuple(parse(r[k]) for k in 'CASV') for r in csv.DictReader(f)]
assert ref[-1] == tuple(parse('1:'+v) for v in ('27/2','729/16','729/4','6561/16'))
multi = [r for r in ref if len(r[0])>1]
assert (len(ref),len(multi)) == (3192,637)

def scaled(rows,k):
    def term(s,a,b,p):
        v = Fraction(a*k**p,b)
        return s,v.numerator,v.denominator
    return [tuple(tuple(term(*x,p) for x in z) for z,p in zip(row,(1,2,2,3))) for row in rows]

novel = [scaled(ref[:1],i)[0] for i in range(1,3201)]
repeat = ref[:16]*200
tasks = dict(prior=ref,transfer=ref+scaled(multi,101),repeat=repeat,novel=novel,
             mixed=novel+sum((scaled(multi,k) for k in (1,101,103,107)),[])+repeat+scaled(multi,109))
modes = ('direct','answers','multi','once','adaptive')

def select(block):
    if 2*len(set(block)) <= len(block):
        return 'answers'
    return 'multi' if 2*sum(len(d)>1 for d in block)>=len(block) else 'direct'

def run(ds,mode,trace=None):
    start = perf_counter_ns()
    h = header('110')
    engines = {}
    out = []
    policy = 'direct' if mode in ('once','adaptive') else mode
    for i in range(0,len(ds),64):
        block = ds[i:i+64]
        if policy not in engines:
            engines[policy] = engine(policy)
        fn,table = engines[policy]
        if trace is not None:
            before = {k:t.copy() for k,(_,t) in engines.items()}
        out.extend(map(fn,block))
        nxt = select(block) if i+64<len(ds) and (mode=='adaptive' or (i==0 and mode=='once')) else policy
        if trace is not None:
            assert all(engines[k][1].get(x)==v for k,t in before.items() for x,v in t.items())
            added = len(table)-len(before[policy])
            eligible = len(block) if policy=='answers' else sum(len(d)>1 for d in block) if policy=='multi' else 0
            trace.append([i,len(block),policy,len(set(block)),sum(len(d)>1 for d in block),
                          nxt,added,eligible-added,sum(len(t) for _,t in engines.values())])
        policy = nxt
    return perf_counter_ns()-start,out,engines

def memory(ds,m):
    gc.collect()
    tracemalloc.start()
    _,out,state = run(ds,m)
    peak = tracemalloc.get_traced_memory()[1]
    del out
    gc.collect()
    kept = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return peak,kept

rng = random.Random(2301)
report = dict(python=platform.python_version(),system=platform.system(),arch=platform.machine(),tasks={})
with (here/'times.csv').open('w') as f,(here/'trace.csv').open('w') as g:
    w,t = csv.writer(f),csv.writer(g)
    w.writerow('task trial position mode ns'.split())
    t.writerow('task offset count policy distinct multiple next added hits entries'.split())
    for name,rows in tasks.items():
        ds = [tuple(tuple(list(x)) for x in row[0]) for row in rows]
        times = {m:[] for m in modes}
        trace = []
        for m in modes:
            assert run(ds,m,trace if m=='adaptive' else None)[1]==rows
        for line in trace:
            t.writerow([name]+line)
        if name=='mixed':
            assert {l[2] for l in trace}==set(modes[:3]) and sum(l[6] for l in trace)>0 and sum(l[7] for l in trace)>0
        for trial in range(31):
            for pos,m in enumerate(rng.sample(modes,len(modes))):
                gc.collect()
                gc.disable()
                try:
                    ns,out,state = run(ds,m)
                finally:
                    gc.enable()
                assert out==rows
                del out,state
                times[m].append(ns)
                w.writerow([name,trial,pos,m,ns])
        summary = dict(inputs=len(ds),mismatch=0,added=sum(l[6] for l in trace),hits=sum(l[7] for l in trace),
                       switches=sum(l[2]!=l[5] for l in trace),modes={})
        for m in modes:
            peak,kept = map(median,zip(*(memory(ds,m) for _ in range(3))))
            ratios = [a/b for a,b in zip(times['adaptive'],times[m])]
            summary['modes'][m]=dict(ms=median(times[m])/1e6,peak_B=peak,kept_B=kept,
                                     adaptive_ratio=median(ratios),wins=sum(x<1 for x in ratios))
        report['tasks'][name]=summary
        print(name,summary,flush=True)
(here/'results.json').write_text(json.dumps(report,indent=2)+'\n')
