"""Round 14. Python >=3.10 and SymPy. All timings use identical input order."""
import csv, gc, platform, random, runpy, shutil, tempfile, tracemalloc
from fractions import Fraction as F
from itertools import combinations
from math import gcd
from pathlib import Path
from statistics import median
from time import perf_counter_ns

if not __debug__:
    raise RuntimeError("Use python3 without -O")
here = Path(__file__).resolve().parent
root = here.parent
with tempfile.TemporaryDirectory() as tmp:
    for file in ("11/all.csv","12/new.csv","12/verify.py","13/verify.py"):
        rel = "round-"+file
        dst = Path(tmp)/rel
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(root/rel,dst)
    prev = runpy.run_path(str(dst))
    assert dst.with_name("trace.csv").read_text()==(root/"round-13/trace.csv").read_text()

def read(path):
    with (root/path).open() as f:
        return list(csv.DictReader(f))

trace = read("round-13/trace.csv")
pairs = [(int(r["s"]),int(r["t"])) for r in trace]
truth = [(int(r["g"]),int(r["r"])) for r in trace]
data = []
for r in read("round-11/all.csv")+read("round-12/new.csv")+trace[84:]:
    b = int(r["b"])
    data.append((prev["fields"](r["C"],b),prev["fields"](r["A"],b)))
assert len(data)==2883 and len(pairs)==154
assert [(s,t) for d,_ in data for s,t in combinations(sorted(d),2) if s>1]==pairs

def direct(s,t):
    g = gcd(s,t)
    return g,(s//g)*(t//g)

def make(mode):
    if mode=="direct":
        return direct,None
    table = {}
    def get(s,t):
        key = (s,t)
        found = table.get(key)
        if found is not None:
            return found
        g,r = direct(s,t)
        table[key] = result = (g,r)
        if mode=="linked":
            for x,y in ((s,t),(t,s)):
                table[min(x,r),max(x,r)] = (x//g,y)
        return result
    return get,table

def area(d,get):
    out = {1:sum(s*x*x/4 for s,x in d.items())}
    for s,t in combinations(sorted(d),2):
        g,r = (1,t) if s==1 else get(s,t)
        out[r] = out.get(r,F(0))+g*d[s]*d[t]/2
    return out

modes = ["direct","pair","linked"]
for mode in modes:
    get,table = make(mode)
    assert [get(*key) for key in pairs]==truth
    assert all(direct(*key)==v for key,v in (table or {}).items())
    get,table = make(mode)
    assert all(area(d,get)==expected for d,expected in data)
    assert len(table or {})==dict(direct=0,pair=70,linked=84)[mode]

def run(mode,n):
    get,table = make(mode)
    if n==0:
        for d,_ in data:
            area(d,get)
    else:
        for _ in range(n):
            for s,t in pairs:
                get(s,t)
    return get,table

def memory(mode,n):
    gc.collect()
    tracemalloc.start()
    held = run(mode,n)
    current,peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return current,peak

rng = random.Random(1401)
timings = []
print("round 14",platform.system(),platform.machine(),platform.python_version())
print("areas identical per mode",len(data))
for n,batch in [(1,300),(10,40),(100,4),(0,1)]:
    name = "area" if n==0 else "pairs"+str(n)
    for m in modes:
        run(m,n)
    samples = {m:[] for m in modes}
    for trial in range(21):
        order = rng.sample(modes,3)
        for pos,m in enumerate(order):
            start = perf_counter_ns()
            for _ in range(batch):
                run(m,n)
            elapsed = perf_counter_ns()-start
            samples[m].append(elapsed/batch)
            timings.append([name,trial,pos,m,batch,elapsed])
    for m in modes:
        times = samples[m]
        print(name,m,"us",round(median(times)/1000,3),"wins_vs_direct",
              sum(a<b for a,b in zip(times,samples["direct"])))
with (here/"times.csv").open("w",newline="") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow("task trial position mode batch elapsed_ns".split())
    w.writerows(timings)
for n in (1,0):
    for m in modes:
        measurements = [memory(m,n) for _ in range(5)]
        print("pairs1" if n else "area",m,"retained peak bytes",
              *[median(col) for col in zip(*measurements)])
