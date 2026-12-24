import json, math, random, time
import numpy as np
from sympy import nextprime, primerange
W=200000
primes=[int(p) for p in primerange(3,500)]
qr={m:np.array([pow(x,2,m) for x in range(m)]) for m in primes}
qrset={}
for m in primes:
    lut=np.zeros(m,dtype=bool); lut[list(set(int(v) for v in qr[m]))]=True; qrset[m]=lut
def run(N,mode):
    a0=math.isqrt(N)
    if a0*a0<N: a0+=1
    cand=np.arange(a0,a0+W,dtype=np.int64)
    vals=cand*cand-N
    used=[]; pool=list(primes)
    while len(cand)>1 and pool:
        if mode=="aa":
            best=None; best_keep=None
            for m in pool:
                sub=vals[::max(1,len(vals)//20000)]; keep=qrset[m][sub % m]
                frac=keep.mean()
                if best_keep is None or frac<best_keep:
                    best_keep=frac; best=m
            m=best
        else:
            m=pool[0]
        pool.remove(m); used.append(m)
        mask=qrset[m][vals % m]
        cand=cand[mask]; vals=vals[mask]
    return cand,used
rng=random.Random(20261224); rows=[]
for i in range(20):
    p=int(nextprime(rng.randrange(900000,1000000)))
    q=int(nextprime(int(p*1.1)))
    N=p*q; A=(p+q)//2
    t=time.time(); cand_aa,axes_aa=run(N,"aa"); t_aa=time.time()-t
    t=time.time(); cand_fx,axes_fx=run(N,"fixed"); t_fx=time.time()-t
    def check(cand):
        if len(cand)!=1: return False
        a=int(cand[0]); b=math.isqrt(a*a-N)
        return (a-b)*(a+b)==N
    rows.append({"N":N,"p":p,"q":q,"A_true":A,"window":W,
      "aa_axes":len(axes_aa),"aa_axis_list":axes_aa,"aa_remaining":int(len(cand_aa)),
      "aa_verified":bool(check(cand_aa)),"aa_seconds":t_aa,
      "fixed_axes":len(axes_fx),"fixed_remaining":int(len(cand_fx)),
      "fixed_verified":bool(check(cand_fx)),"fixed_seconds":t_fx})
summary={"aa_mean_axes":float(np.mean([r["aa_axes"] for r in rows])),
 "fixed_mean_axes":float(np.mean([r["fixed_axes"] for r in rows])),
 "aa_verified":sum(r["aa_verified"] for r in rows),
 "fixed_verified":sum(r["fixed_verified"] for r in rows),
 "aa_mean_seconds":float(np.mean([r["aa_seconds"] for r in rows])),
 "fixed_mean_seconds":float(np.mean([r["fixed_seconds"] for r in rows]))}
print(summary)
json.dump({"summary":summary,"rows":rows},open("results.json","w"),indent=2)
