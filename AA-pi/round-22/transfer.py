"""Supplement: new diameters, same shapes. Run after verify.py."""
from pathlib import Path
# Reuse the definitions only, without repeating the main timing experiment.
here = Path(__file__).resolve().parent
source = (here/"verify.py").read_text()
exec(compile(source.split("def run(kind,mode):")[0],str(here/"verify.py"),"exec"))
def times(z,k):
    result=[]
    for r,a,b in z:
        v=F(a*k,b)
        result.append((r,v.numerator,v.denominator))
    return tuple(result)
prior=set(inputs)
new=[tuple(times(z,101**p) for z,p in zip(row,(1,2,2,3))) for row in ref if len(row[0])>1]
seq=[row[0] for row in new]
assert len(seq)==len(set(seq))==637 and not prior.intersection(seq)
def measure(kind,mode):
    start=perf_counter_ns()
    h=header(kind)
    four,table=engine(mode)
    a=[four(d) for d in inputs]
    mid=perf_counter_ns()
    before=len(table)
    start2=perf_counter_ns()
    b=[four(d) for d in seq]
    end=perf_counter_ns()
    assert a==ref and b==new
    return mid-start,end-start2,before,len(table)
opts=[(k,m) for k in ("pi","110") for m in ("direct","multi","answers")]
for opt in opts:
    measure(*opt)
rng=random.Random(2202)
results={opt:[] for opt in opts}
with (here/"transfer.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow("trial position kind mode first_ns new_ns before after".split())
    for trial in range(31):
        for pos,opt in enumerate(rng.sample(opts,len(opts))):
            gc.collect()
            gc.disable()
            try:
                a,b,n,t=measure(*opt)
            finally:
                gc.enable()
            w.writerow([trial,pos,*opt,a,b,n,t])
            results[opt].append((a,b,a+b))
for k,m in opts:
    print(k,m,*[round(median(col)/1e6,4) for col in zip(*results[k,m])],measure(k,m)[2:])
    for i in (1,2):
        ratios=[a[i]/b[i] for a,b in zip(results["110","multi"],results[k,m])]
        print("110 multi ratio",i,round(median(ratios),4),sum(x<1 for x in ratios))
print("new",len(seq),"outputs",4*len(seq),"mismatches",0)

