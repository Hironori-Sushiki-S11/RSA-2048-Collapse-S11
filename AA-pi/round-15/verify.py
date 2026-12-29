"""Round 15: online selection, frozen calibration and held-out circles."""
from pathlib import Path
import csv, runpy, tempfile, shutil, random, platform
from math import isqrt
from statistics import median
from time import perf_counter_ns
from fractions import Fraction as F
from collections import Counter
import sympy as sp

if not __debug__:
    raise RuntimeError("Use python3 without -O")
here = Path(__file__).resolve().parent
root = here.parent
def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

# Use archived measurements only; do not fit to the new timing results.
train = read(root/"round-14/times.csv")
policies = {}
for n in (1,10,100):
    scores = {}
    for mode in ("direct","pair","linked"):
        t = {r["trial"]:int(r["elapsed_ns"])/int(r["batch"]) for r in train
             if r["task"]=="pairs"+str(n) and r["mode"]==mode}
        assert len(t)==21
        if mode=="direct":
            ref = t
        scores[mode] = median(t[i]/ref[i] for i in t)
    policies[n] = min(scores,key=scores.get)
assert policies=={1:"direct",10:"direct",100:"pair"}
threshold = isqrt(10*100)+1

with tempfile.TemporaryDirectory() as tmp:
    for file in ("11/all.csv","12/verify.py","12/new.csv","13/verify.py",
                 "13/trace.csv","14/verify.py"):
        dst = Path(tmp)/("round-"+file)
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(root/("round-"+file),dst)
    old = runpy.run_path(str(dst))
make = old["make"]
verify = old["prev"]["old"]["verify"]
area = old["area"]
fields = old["prev"]["fields"]
print("round 15",platform.python_version(),policies,"switch",threshold)
trace = old["trace"]
blocks,truth,rows = [],[],[]
seen = set(old["prev"]["seen"])
for label,primes in enumerate(((19,23,29,31,37,41,43,47),(53,59,61,67,71,73,79,83))):
    sub = dict(zip((2,3,5,7,11,13,17,257),primes))
    def replace(x):
        out = 1
        for p,v in sub.items():
            if x%p==0:
                out *= v
                x //= p
        assert x==1
        return out
    block,expected = [],[]
    for row in trace:
        d = {replace(k):v for k,v in fields(row["C"],int(row["b"])).items()}
        key = tuple(sorted(d.items()))
        assert key not in seen
        seen.add(key)
        D = old["prev"]["exact"](d)
        b,words = verify(d,D)
        s,t = sorted(k for k in d if k!=1)
        block.append((s,t))
        expected.append((replace(int(row["g"])),replace(int(row["r"]))))
        rows.append([label,row["id"],str(D),b,*words])
        for mode in ("direct","pair","linked"):
            assert area(d,make(mode)[0])==fields(words[2],b)
    blocks.append(tuple(block))
    truth.append(expected)
assert len(seen)==3191
with (here/"new.csv").open("w",newline="") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow("block source_id D b pi C A".split())
    w.writerows(rows)

def execute(mode,sequence,audit=False):
    current = "direct" if mode=="select" else mode
    get,table = make(current)
    last,streak = None,0
    decisions = []
    for block in sequence:
        if mode=="select":
            streak = streak+1 if block==last else 1
            last = block
            chosen = policies[100] if streak>=threshold else policies[10] if streak>=4 else policies[1]
            if chosen!=current:
                current = chosen
                get,table = make(current)
        if audit:
            decisions.append(current)
            assert [get(s,t) for s,t in block]==truth[blocks.index(block)]
        else:
            for s,t in block:
                get(s,t)
    return decisions

tests = {"short":[0]*5,"long":[0]*80,"alternate":[0,1]*40,
         "change":[0]*40+[1]*20+[0]*40}
modes = ["direct","pair","linked","select"]
rng = random.Random(1501)
times = []
for name,ids in tests.items():
    # Distinct containers force comparison by value, even on repeated inputs.
    seq = [tuple((s,t) for s,t in blocks[i]) for i in ids]
    for m in modes:
        audit = execute(m,seq,True)
        execute(m,seq)
    print(name,"decisions",dict(Counter(audit)))
    batch = 4 if name=="short" else 1
    samples = {m:[] for m in modes}
    for trial in range(31):
        for pos,m in enumerate(rng.sample(modes,len(modes))):
            start = perf_counter_ns()
            for _ in range(batch):
                execute(m,seq)
            elapsed = perf_counter_ns()-start
            samples[m].append(elapsed/batch)
            times.append([name,trial,pos,m,batch,elapsed])
    for m in modes:
        ratios = [a/b for a,b in zip(samples[m],samples["direct"])]
        print(name,m,round(median(samples[m])/1000,3),round(median(ratios),4),
              sum(r<1 for r in ratios))
with (here/"times.csv").open("w",newline="") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow("task trial position mode batch elapsed_ns".split())
    w.writerows(times)
print("prior 2883 new",len(rows),"total",len(seen),"outputs",3*len(seen),"mismatches",0)
