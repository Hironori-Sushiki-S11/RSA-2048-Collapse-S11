"""Run with Python >=3.10. Exact symbolic output, no evaluation of pi."""
import csv, gc, platform, random, tracemalloc
from fractions import Fraction as F
from math import gcd,lcm
from pathlib import Path
from statistics import median
from time import perf_counter_ns
here=Path(__file__).resolve().parent
root=here.parent
if not __debug__:
    raise RuntimeError("Run without -O")

# The common constant is defined once per batch.
def header(kind):
    if kind=="pi":
        return "P=π"
    x,y=F(2,5),F(3,7)
    assert 0<x<y<1 and x+y+x*y==1
    assert x*x-4*x+1<0 and x*x+2*x<1
    return "P=110;weights(right-to-left)=1,4atan(2/5),4atan(3/7)"

def parse(word):
    terms=[]
    for term in word.split("+"):
        s,v=term.split(":")
        q=F(v)
        terms.append((int(s),q.numerator,q.denominator))
    return tuple(sorted(terms))

def pack(z):
    return "+".join(str(s)+":"+str(a)+("/"+str(b) if b!=1 else "") for s,a,b in z)

def reduce_terms(z,num,den):
    out=[]
    for s,t in z:
        a=t*num
        g=gcd(a,den)
        out.append((s,a//g,den//g))
    return tuple(out)

def multiply(z,w):
    result={}
    for s,a in z:
        for t,b in w:
            g=gcd(s,t)
            r=(s//g)*(t//g)
            result[r]=result.get(r,0)+a*b*g
    return tuple(sorted(result.items()))

def shape(d):
    if len(d)==1:
        s,a,b=d[0]
        return ((s,1),),a,b
    b=lcm(*(q for _,_,q in d))
    vals=[a*(b//q) for _,a,q in d]
    a=gcd(*vals)
    return tuple((t[0],v//a) for t,v in zip(d,vals)),a,b

def engine(mode):
    table={}
    def four(d):
        if mode=="answers":
            found=table.get(d)
            if found is not None:
                return found
        if len(d)==1 and mode!="all":
            s,a,b=d[0]
            sq,cube=((1,s),),((s,s),)
        else:
            z,a,b=shape(d)
            pair=table.get(z) if mode in ("multi","all") else None
            if pair is None:
                sq=multiply(z,z)
                cube=multiply(sq,z)
                if mode in ("multi","all"):
                    table[z]=(sq,cube)
            else:
                sq,cube=pair
        j,k=a*a,b*b
        result=(d,reduce_terms(sq,j,4*k),reduce_terms(sq,j,k),reduce_terms(cube,j*a,6*k*b))
        if mode=="answers":
            table[d]=result
        return result
    return four,table

with (root/"round-17/results.csv").open() as f:
    ref=[tuple(parse(r[k]) for k in "CASV") for r in csv.DictReader(f)]
assert len(ref)==3191
example=tuple(parse("1:"+v) for v in ("27/2","729/16","729/4","6561/16"))
assert example[0] not in {r[0] for r in ref}
ref.append(example)
inputs=[r[0] for r in ref]
assert len(set(inputs))==3192
again=[parse(pack(d)) for d in inputs]
print(platform.python_version(),platform.system(),platform.machine())
print("diameters",len(ref),"outputs",len(ref)*4)
print("13.5",*[pack(z) for z in example])
for kind in ("pi","110"):
    text=header(kind)+"\n"+"\n".join(",".join(map(pack,r)) for r in ref)+"\n"
    assert [tuple(map(parse,row.split(","))) for row in text.splitlines()[1:]]==ref
    print(kind,"UTF-8 bytes",len(text.encode()))
    if kind=="110":
        (here/"exact.txt").write_text(text,encoding="utf-8")

def run(kind,mode):
    start=perf_counter_ns()
    h=header(kind)
    four,table=engine(mode)
    first=(h,[four(d) for d in inputs])
    mid=perf_counter_ns()
    second=(h,[four(d) for d in again])
    end=perf_counter_ns()
    assert first[1]==ref and second[1]==ref
    return mid-start,end-mid,len(table)

def memory(kind,mode):
    gc.collect()
    tracemalloc.start()
    h=header(kind)
    four,table=engine(mode)
    output=[four(d) for d in inputs]
    current,peak=tracemalloc.get_traced_memory()
    del output
    gc.collect()
    retained=tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return peak,retained

options=[(k,m) for k in ("pi","110") for m in ("direct","answers","all","multi")]
rng=random.Random(2201)
samples={opt:[] for opt in options}
for opt in options:
    run(*opt)
with (here/"times.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow("trial position kind mode first_ns repeat_ns entries".split())
    for trial in range(31):
        for pos,opt in enumerate(rng.sample(options,len(options))):
            gc.collect()
            gc.disable()
            try:
                a,b,n=run(*opt)
            finally:
                gc.enable()
            samples[opt].append((a,b,a+b))
            w.writerow([trial,pos,*opt,a,b,n])
print("kind mode first_ms repeat_ms sum_ms peak_B kept_B entries")
for k,m in options:
    print(k,m,*[round(median(col)/1e6,4) for col in zip(*samples[k,m])],
          *[median(col) for col in zip(*(memory(k,m) for _ in range(3)))],run(k,m)[2])
for m,k2,m2 in (("direct","pi","direct"),("multi","pi","direct"),("multi","110","direct"),
                ("multi","pi","multi"),("multi","pi","answers"),("all","pi","direct")):
    for i,label in enumerate(("first","repeat","total")):
        ratios=[a[i]/b[i] for a,b in zip(samples["110",m],samples[k2,m2])]
        print("110",m,"/",k2,m2,label,round(median(ratios),4),sum(x<1 for x in ratios))
print("mismatches",0)

