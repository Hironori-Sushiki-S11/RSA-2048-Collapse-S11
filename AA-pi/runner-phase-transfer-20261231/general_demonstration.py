from fractions import Fraction
import random, json, hashlib
random.seed(20270102)
def find_holding(V,n):
    # candidate interval endpoints from each speed: t where ||vt||=1/n
    pts=set()
    for v in V:
        for k in range(v+1):
            for s in (-1,1):
                t=Fraction(k, v)+Fraction(s, n*v)
                if 0<=t<1: pts.add(t)
    pts=sorted(pts)
    cand=[]
    for a,b in zip(pts,pts[1:]+[pts[0]+1]):
        cand.append((a+b)/2 if b<1 else (a+1)/2)
    cand+=pts
    for t in cand:
        t=t%1
        if all(min((v*t)%1,1-(v*t)%1)>=Fraction(1,n) for v in V):
            return t
    return None
def odd_seq(V,t):
    zs=[]
    for v in V:
        # z odd nearest 2vt
        x=2*v*t
        z=int(x)
        if z%2==0: z+=1
        # adjust
        for zz in [z-2,z,z+2]:
            if abs(x-zz)<=1: z=zz;break
        zs.append(z)
    return zs
results=[]
for trial in range(200):
    n=random.randint(2,12)
    V=random.sample(range(1,500),n-1)
    t=find_holding(V,n)
    ok=t is not None
    rel=False
    if ok:
        z=odd_seq(V,t)
        a=Fraction(n-2,n)
        rel=all(abs(V[j]*z[i]-V[i]*z[j])<=a*(V[i]+V[j]) for i in range(len(V)) for j in range(len(V)))
    results.append({"n":n,"V":V,"holding":ok,"relation":rel})
print(json.dumps({"trials":len(results),"holding":sum(r["holding"] for r in results),"relation":sum(r["relation"] for r in results)},ensure_ascii=False))
open("/tmp/results.json","w").write(json.dumps(results,ensure_ascii=False,indent=1))
print(hashlib.sha256(open("/tmp/results.json","rb").read()).hexdigest())
