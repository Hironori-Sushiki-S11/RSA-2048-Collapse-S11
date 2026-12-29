"""Python 3.10+, standard library only. All runs produce 12-place floors."""
import csv,gc,platform,random,tracemalloc
from math import isqrt
from fractions import Fraction as F
from time import perf_counter_ns
from pathlib import Path
from statistics import median

if not __debug__:
    raise RuntimeError("Run without -O")
here=Path(__file__).resolve().parent
Q=10**32
scale=10**12
def parse(word):
    result=[]
    for term in word.split("+"):
        r,v=term.split(":")
        x=F(v)
        result.append((int(r),x.numerator,x.denominator))
    return tuple(result)

with (here.parent/"round-17/results.csv").open() as f:
    rows=list(csv.DictReader(f))
inputs=[parse(row["C"]) for row in rows]
assert len(set(inputs))==len(inputs)==3191
expected=[tuple(int(row[k+"_floor12"]) for k in "CASV") for row in rows]
def atan(q,n):
    a=sum((-1)**i*q**(2*i+1)/(2*i+1) for i in range(n))
    b=a+(-1)**n*q**(2*n+1)/(2*n+1)
    return min(a,b),max(a,b)

def constant(kind):
    if kind=="110":
        x,y=F(2,5),F(3,7)
        assert x+y+x*y==1
        a,b=atan(x,39)
        c,d=atan(y,42)
        lo,hi=4*(a+c),4*(b+d)
    else:
        a,b=atan(F(1,5),23)
        c,d=atan(F(1,239),7)
        lo,hi=16*a-4*d,16*b-4*c
    p=int(lo*Q)
    assert p==int(hi*Q)
    return p

assert constant("110")==constant("Machin")
den=(Q**2,4*Q**3,Q**3,6*Q**4)
def four(p,d):
    a=p*d*scale
    b=a*d
    return a//den[0],b//den[1],b//den[2],(b*d)//den[3]

class Engine:
    def __init__(self,kind,mode):
        self.p=constant(kind)
        self.roots={} if mode!="plain" else None
        self.answers={} if mode=="full" else None
    def calc(self,key):
        if self.answers is not None:
            found=self.answers.get(key)
            if found is not None:
                return found
        low=high=0
        for r,a,b in key:
            if r==1:
                t=Q
            elif self.roots is None:
                t=isqrt(r*Q*Q)
            else:
                t=self.roots.get(r)
                if t is None:
                    t=isqrt(r*Q*Q)
                    self.roots[r]=t
            low+=a*t//b
            high+=(a*(t+(r!=1))+b-1)//b
        out=four(self.p,low)
        if out!=four(self.p+1,high):
            raise ArithmeticError("precision insufficient")
        if self.answers is not None:
            self.answers[key]=out
        return out

# Equal input values in distinct tuples, to charge equality checks.
repeats=[[parse(row["C"]) for row in rows] for _ in range(3)]
phases=[("first2554",inputs[:2554],expected[:2554]),("new637",inputs[2554:],expected[2554:])]
phases.extend(("repeat"+str(i+1),seq,expected) for i,seq in enumerate(repeats))
modes=["plain","roots","full"]
kinds=["110","Machin"]
def run(kind,mode):
    t=perf_counter_ns()
    eng=Engine(kind,mode)
    durations=[perf_counter_ns()-t]
    for name,seq,ref in phases:
        t=perf_counter_ns()
        values=[eng.calc(k) for k in seq]
        durations.append(perf_counter_ns()-t)
        assert values==ref
        del values
    return durations

def memory(kind,mode):
    gc.collect()
    tracemalloc.start()
    eng=Engine(kind,mode)
    for key in inputs:
        eng.calc(key)
    retained,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return retained,peak

print(platform.python_version(),platform.system(),platform.machine())
known=set()
for name,seq,_ in phases[:2]:
    ids=[r for key in seq for r,a,b in key if r!=1]
    before=len(known)
    prior=sum(r in known for r in ids)
    known.update(ids)
    print(name,"root calls",len(ids),"previously known",prior,"new ids",len(known)-before)
rng=random.Random(1919)
options=[(k,m) for k in kinds for m in modes]
for opt in options:
    run(*opt)
stats={opt:[] for opt in options}
with (here/"times.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["trial","position","kind","mode","init"]+[p[0] for p in phases])
    for trial in range(31):
        for pos,opt in enumerate(rng.sample(options,len(options))):
            v=run(*opt)
            w.writerow([trial,pos,*opt,*v])
            stats[opt].append(v+[sum(v[:3]),sum(v)])
for k,m in options:
    series=stats[k,m]
    print(k,m,"ms",*[round(median(col)/1e6,4) for col in zip(*series)])
    print("ratios",*[round(median(a[i]/b[i] for a,b in zip(series,stats[k,"plain"])),4)
                    for i in (2,3,6,7)])
    print("bytes",*[median(col) for col in zip(*(memory(k,m) for _ in range(3)))])
print("distinct diameters",len(inputs),"outputs",4*len(inputs),"mismatches",0)

# Isolate reuse of pre-existing roots. Both arms keep newly computed roots.
seq=inputs[2554:]
ref=expected[2554:]
seed=Engine("110","roots")
for key in inputs[:2554]:
    seed.calc(key)
assert len(seed.roots)==157
arms=["empty","prior"]
extra={a:[] for a in arms}
with (here/"history.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["trial","position","arm","ns","added"])
    for trial in range(51):
        for pos,arm in enumerate(rng.sample(arms,2)):
            e=Engine("110","roots")
            if arm=="prior":
                e.roots.update(seed.roots)
            before=len(e.roots)
            t=perf_counter_ns()
            v=[e.calc(key) for key in seq]
            dt=perf_counter_ns()-t
            assert v==ref
            del v
            extra[arm].append(dt)
            w.writerow([trial,pos,arm,dt,len(e.roots)-before])
print("new637 only ms",*[round(median(extra[a])/1e6,4) for a in arms])
ratios=[a/b for a,b in zip(extra["prior"],extra["empty"])]
print("prior/empty",round(median(ratios),4),"wins",sum(x<1 for x in ratios),len(ratios))
