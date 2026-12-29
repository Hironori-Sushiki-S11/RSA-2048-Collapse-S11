"""Round 21. Python 3.10+ and mpmath. Shared arithmetic from round 19."""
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

# For D = a/b * sqrt(r), cache the three unit coefficients times pi.
G=10**12
T=scale*G
class Relation(Engine):
    def __init__(self,kind,adaptive):
        super().__init__(kind,"roots")
        self.units={}
        self.saved={}
        self.adaptive=adaptive
        self.policy="scale"
        self.misses=0
        self.keep=True
    def unit(self,r):
        t=isqrt(r*Q*Q)
        c=self.p*t*T//(Q*Q)
        s=self.p*r*T//Q
        v=self.p*t*r*T//(6*Q*Q)
        # Enclose in two grid units even when a grid boundary is crossed.
        assert (self.p+1)*(t+1)*T<=(c+2)*Q*Q
        assert (self.p+1)*r*T<=(s+2)*Q
        assert (self.p+1)*(t+1)*r*T<=(v+2)*6*Q*Q
        if self.keep:
            self.units[r]=c,s,v
        return c,s,v
    def calc(self,key):
        if len(key)!=1 or self.policy=="direct":
            return super().calc(key)
        r,a,b=key[0]
        u=self.units.get(r)
        if u is None:
            u=self.unit(r)
        c,s,v=u
        d=b*G
        e=d*b
        f=e*b
        j=a*a
        k=j*a
        C=c*a//d
        S=s*j//e
        V=v*k//f
        if (c+2)*a//d!=C or (s+2)*j//e!=S or (v+2)*k//f!=V:
            self.misses+=1
            return super().calc(key)
        return C,S//4,S,V

def run(mode,seq):
    if mode in ("full","roots","AAfull"):
        e=Engine("110","full") if mode=="AAfull" else Engine("stored",mode)
        return [e.calc(key) for key in seq],"-",0
    e=Relation("110" if mode=="AA110" else "stored",mode not in ("scale","fresh"))
    e.keep=mode!="fresh"
    if not e.adaptive:
        return [e.calc(key) for key in seq],"scale",e.misses
    # Observe first 64 actual requests. Future keys are not inspected.
    out=[]
    for key in seq[:64]:
        z=e.calc(key)
        e.saved[key]=z
        out.append(z)
    if len(e.saved)<=32:
        e.policy="exact"
        e.answers=e.saved
        fn=lambda key: Engine.calc(e,key)
    elif len(e.units)>=48:
        e.policy="direct"
        fn=lambda key: Engine.calc(e,key)
    else:
        fn=e.calc
    out.extend(fn(key) for key in seq[64:])
    return out,e.policy,e.misses

def primes(n):
    out=[]
    i=2
    while len(out)<n:
        if all(i%j for j in range(2,isqrt(i)+1)):
            out.append(i)
        i+=1
    return out
P=primes(1024)
scaled=[((r,a,1),) for a in range(1,33) for r in P[:32]]
unique=[((r,1,1),) for r in P]
repeat=[((P[i%16],1,1),) for i in range(1024)]
tests={"prior":inputs,"scale":scaled,"unique":unique,"repeat":repeat}
shuffled=inputs.copy()
random.Random(2177).shuffle(shuffled)
tests["shuffled"]=shuffled
modes=["roots","full","fresh","scale","select","AAfull","AA110"]
print(platform.python_version(),platform.system(),platform.machine())
rng=random.Random(2101)
with (here/"times.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow("task trial position mode policy ns fallback".split())
    for name,seq in tests.items():
        reference=Engine("Machin","plain")
        ref=[reference.calc(key) for key in seq]
        if name=="prior":
            assert ref==expected
        for mode in modes:
            assert run(mode,seq)[0]==ref
        samples={m:[] for m in modes}
        for trial in range(31):
            for pos,m in enumerate(rng.sample(modes,len(modes))):
                start=perf_counter_ns()
                values,policy,misses=run(m,seq)
                dt=perf_counter_ns()-start
                assert values==ref
                del values
                samples[m].append(dt)
                w.writerow([name,trial,pos,m,policy,dt,misses])
        for m in modes:
            ratios=[x/y for x,y in zip(samples[m],samples["full"])]
            print(name,m,round(median(samples[m])/1e6,4),round(median(ratios),4),sum(x<1 for x in ratios))
        for a,b in [("scale","fresh"),("AA110","AAfull"),("select","scale")]:
            ratios=[x/y for x,y in zip(samples[a],samples[b])]
            print(name,a+"/"+b,round(median(ratios),4),sum(r<1 for r in ratios))
print("requests",sum(map(len,tests.values())),"mismatches",0)
