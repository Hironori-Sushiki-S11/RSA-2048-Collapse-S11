import json, math, random, time
import numpy as np
from sympy import nextprime, primerange
primes=[int(p) for p in primerange(3,2000)]
lut={}
for m in primes:
    a=np.zeros(m,dtype=bool); a[list({pow(x,2,m) for x in range(m)})]=True; lut[m]=a
def run(N,W):
    a0=math.isqrt(N)
    if a0*a0<N: a0+=1
    cand=np.arange(a0,a0+W,dtype=np.int64)
    pool=list(primes); used=[]; transitions=[int(len(cand))]
    while len(cand)>1 and pool:
        sub=cand[::max(1,len(cand)//20000)]
        best=None; best_frac=2
        for m in pool:
            frac=lut[m][((sub % m)**2 - (N % m)) % m].mean()
            if frac<best_frac: best_frac=frac; best=m
        m=best; pool.remove(m); used.append(m)
        cand=cand[lut[m][((cand % m)**2 - (N % m)) % m]]; transitions.append(int(len(cand)))
    return cand,used,transitions
rows=[]
for digits,ratio,W in [(18,1.1,3000000),(24,1.01,30000000)]:
    rng=random.Random(20261224+digits)
    for i in range(5):
        p=int(nextprime(rng.randrange(10**(digits//2-1),10**(digits//2))))
        q=int(nextprime(int(p*ratio))); N=p*q
        t=time.time(); cand,used,transitions=run(N,W); sec=time.time()-t
        ok=False
        if len(cand)==1:
            a=int(cand[0]); b=math.isqrt(a*a-N); ok=(a-b)*(a+b)==N
        rows.append({"digits":digits,"ratio":ratio,"window":W,"N":N,"axes":len(used),
                     "remaining":int(len(cand)),"axis_list":used,"remaining_transitions":transitions,"verified":bool(ok),"seconds":sec})
        print(rows[-1])
json.dump(rows,open("scale_results.json","w"),indent=2)
