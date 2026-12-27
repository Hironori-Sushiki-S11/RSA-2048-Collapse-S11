"""Collision-driven Select inside supplied window.
Scope first: supplied centre-containing window (placement from generated
centre, p,q scoring only); responses computed, structure is collision->Select.
Collision = remaining candidates indistinguishable under responses so far,
grouped by signature of residues mod used axes. Select = axis maximising
collision pairs split among survivors, not survival proportion product.
"""
import math, json, random, time
import numpy as np
def is_probable_prime(n):
    if n<2: return False
    small=[2,3,5,7,11,13,17,19,23,29,31,37]
    for p in small:
        if n%p==0: return n==p
    d=n-1;s=0
    while d%2==0: d//=2;s+=1
    for a in small:
        x=pow(a,d,n)
        if x in (1,n-1): continue
        for _ in range(s-1):
            x=x*x%n
            if x==n-1: break
        else: return False
    return True
def rand_prime(bits,rng):
    while True:
        n=rng.getrandbits(bits)|(1<<(bits-1))|1
        if is_probable_prime(n): return n
POOL=[l for l in range(3,500) if is_probable_prime(l)]
def allowed(N,lo,m):
    qr=np.zeros(m,dtype=bool); qr[list({(b*b)%m for b in range(m)})]=True
    return qr[(((lo%m)+np.arange(m))**2-(N%m))%m]
def run(N,lo,hi,mode):
    cand=np.arange(hi-lo,dtype=np.int64); pool=list(POOL); used=[]; steps=[]
    # collision groups: signature id per candidate, initially all one group
    sig=np.zeros(len(cand),dtype=np.int64)
    initial_ranking=None
    for t in range(60):
        if len(cand)<=1: break
        sub_idx=np.linspace(0,len(cand)-1,20000).astype(np.int64) if len(cand)>20000 else np.arange(len(cand))
        sub=cand[sub_idx]; sub_sig=sig[sub_idx]
        # collision pairs in subsample
        _,counts=np.unique(sub_sig,return_counts=True)
        pairs_before=float((counts*(counts-1)//2).sum())
        scores={}
        for m in pool:
            pat=allowed(N,lo,m); surv=pat[sub % m]
            if mode=="proportion":
                scores[m]=float(surv.mean())
            elif mode=="combined":
                key=sub_sig.astype(np.int64)*m+(sub % m)
                k=key[surv]
                _,c=np.unique(k,return_counts=True)
                pairs_after=float((c*(c-1)//2).sum())
                # multi-axis retained: survival + mean collision group size
                scores[m]=float(surv.mean()) + (pairs_after/max(1,int(surv.sum())))/max(1,len(sub))
            else:
                # pairs still colliding after: same sig, same residue mod m, both survive
                key=sub_sig.astype(np.int64)*m+(sub % m)
                k=key[surv]
                _,c=np.unique(k,return_counts=True)
                pairs_after=float((c*(c-1)//2).sum())
                scores[m]=pairs_after  # minimise
        ranking=sorted(scores,key=lambda m:scores[m])
        if initial_ranking is None: initial_ranking=list(ranking)
        m=ranking[0]; pool.remove(m); used.append(m)
        pat=allowed(N,lo,m); mask=pat[cand % m]
        cand=cand[mask]; sig=sig[mask]
        # update signature with residue mod m (collision state retained)
        sig=sig*m+(cand % m)
        # compress sig to ids to avoid overflow
        _,sig=np.unique(sig,return_inverse=True)
        _,counts=np.unique(sig,return_counts=True)
        steps.append({"t":t,"axis":m,"selected_initial_rank":initial_ranking.index(m),
                      "remaining":int(len(cand)),"collision_groups":int(len(counts)),
                      "max_collision_group":int(counts.max()) if len(counts) else 0,
                      "collision_pairs_subsample_before":pairs_before})
    status="held"; a_found=None
    if len(cand)==1:
        a=lo+int(cand[0]); r=a*a-N
        if r>=0:
            b=math.isqrt(r)
            if b*b==r and (a-b)*(a+b)==N and a-b>1: status="closed"; a_found=a
    return {"status":status,"a":a_found,"axes":used,"steps":steps,"remaining":int(len(cand))}
rng=random.Random(20261227)
cases=[]
for name,bp,bq,W in [("balanced_60bit",30,30,300000),("skewed_ratio99",24,31,60000),("balanced_2048bit",1024,1024,3000000)]:
    p=rand_prime(bp,rng); q=rand_prime(bq,rng)
    if p>q: p,q=q,p
    N=p*q; A=(p+q)//2; lo=A-W//2
    for mode in ["proportion","collision","combined"]:
        t0=time.time(); r=run(N,lo,lo+W,mode); sec=time.time()-t0
        ranks=[s["selected_initial_rank"] for s in r["steps"]]
        e={"case":name,"mode":mode,"status":r["status"],"n_axes":len(r["axes"]),
           "centre_matched":bool(r["a"]==A),"seconds":round(sec,3),
           "selected_initial_ranks":ranks,"steps":r["steps"]}
        cases.append(e); print({k:v for k,v in e.items() if k!="steps"})
json.dump({"scope":"supplied centre-containing window; p,q construction/scoring only; responses computed, Select collision-driven vs proportion","results":cases},open("results.json","w"),indent=2)
