"""Round 20. Python 3.10+ and mpmath. Shared arithmetic from round 19."""
import mpmath as mp
mp.iv.dps=45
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
    if kind=="mpmath":
        z=mp.iv.pi*Q
        p=int(z.a)
        assert p==int(z.b)
        return p
    if kind=="stored":
        return 314159265358979323846264338327950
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
kinds=["110","Machin","mpmath","stored"]

assert len({constant(k) for k in kinds})==1
print(platform.python_version(),platform.system(),platform.machine(),"mpmath",mp.__version__)
rng=random.Random(2001)
def run(kind,mode):
    start=perf_counter_ns()
    eng=Engine(kind,mode)
    times=[perf_counter_ns()-start]
    for name,seq,ref in phases:
        t=perf_counter_ns()
        out=[eng.calc(key) for key in seq]
        times.append(perf_counter_ns()-t)
        assert out==ref
        del out
    return times

options=[(k,m) for k in kinds for m in modes]
for opt in options:
    run(*opt)
records={opt:[] for opt in options}
with (here/"times.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["trial","pos","kind","mode","init"]+[p[0] for p in phases])
    for trial in range(31):
        for pos,opt in enumerate(rng.sample(options,len(options))):
            v=run(*opt)
            w.writerow([trial,pos,*opt,*v])
            records[opt].append([v[0],sum(v[1:3]),sum(v[:3]),sum(v)])
print("medians ms: init compute1 total1 total4, AA/other paired median total4, AA wins")
for m in modes:
    for k in kinds:
        seq=records[k,m]
        ratios=[a[-1]/b[-1] for a,b in zip(records["110",m],seq)]
        print(m,k,*[round(median(col)/1e6,5) for col in zip(*seq)],
              round(median(ratios),4),sum(r<1 for r in ratios))
print("distinct diameters",len(inputs),"outputs",4*len(inputs),"mismatches",0)
