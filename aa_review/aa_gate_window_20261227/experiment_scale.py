"""Window-width scaling of the gate structure.
Input provenance: p,q generated for case construction and scoring only.
Code receives N and supplied window [lo,hi) only; centre-containing windows
placed around generated A_N, supplied input not extracted from N.
"""
import math, json, random, time
import numpy as np

def is_probable_prime(n):
    if n < 2: return False
    small=[2,3,5,7,11,13,17,19,23,29,31,37]
    for p in small:
        if n%p==0: return n==p
    d=n-1; s=0
    while d%2==0: d//=2; s+=1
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
POOL=[]; n=3
while n<500:
    if is_probable_prime(n): POOL.append(n)
    n+=2
def allowed_pattern(N,lo,m):
    qr=np.zeros(m,dtype=bool); qr[list({(b*b)%m for b in range(m)})]=True
    residues=np.arange(m)
    return qr[(((lo % m)+residues)**2 - (N%m))%m]
def run_window(N,lo,hi,max_axes=60):
    W=hi-lo
    cand=np.arange(W,dtype=np.int64)
    pool=list(POOL); used=[]; steps=[]; initial_ranking=None
    status="held"; a_found=None
    for t in range(max_axes):
        if len(cand)<=1: break
        sub=cand[np.linspace(0,len(cand)-1,20000).astype(np.int64)] if len(cand)>20000 else cand
        scores={m:float(allowed_pattern(N,lo,m)[sub % m].mean()) for m in pool}
        ranking=sorted(scores,key=lambda m:scores[m])
        if initial_ranking is None: initial_ranking=list(ranking)
        m=ranking[0]; pool.remove(m); used.append(m)
        before=len(cand)
        cand=cand[allowed_pattern(N,lo,m)[cand % m]]
        steps.append({"t":t,"axis":m,"selected_initial_rank":initial_ranking.index(m),
                      "remaining_before":int(before),"remaining_after":int(len(cand)),
                      "entropy_bits_after":round(math.log2(len(cand)),3) if len(cand)>0 else 0.0})
    if len(cand)==1:
        a=lo+int(cand[0]); r=a*a-N
        if r>=0:
            b=math.isqrt(r)
            if b*b==r and (a-b)*(a+b)==N and a-b>1:
                status="closed"; a_found=a
    return {"status":status,"a":a_found,"axes_used":used,"steps":steps,"remaining":int(len(cand))}

rng=random.Random(20261227)
p=rand_prime(1024,rng); q=rand_prime(1024,rng)
if p>q: p,q=q,p
N=p*q; A=(p+q)//2
results=[]
for W in [3_000_000,30_000_000,100_000_000]:
    lo=A-W//2; hi=lo+W
    t0=time.time(); res=run_window(N,lo,hi); sec=time.time()-t0
    ranks=[s["selected_initial_rank"] for s in res["steps"]]
    entry={"case":f"random_balanced_2048bit_window_{W}","window_width":W,
           "status":res["status"],"n_axes":len(res["axes_used"]),"axes_used":res["axes_used"],
           "remaining":res["remaining"],"centre_matched":bool(res["a"]==A),
           "selected_initial_ranks":ranks,
           "ranking_changed_selections":int(sum(1 for i,r in enumerate(ranks) if r!=i)),
           "seconds":round(sec,3),"steps":res["steps"]}
    results.append(entry); print({k:v for k,v in entry.items() if k!="steps"})
with open("results.json","w") as f:
    json.dump({"input_provenance":"p,q generated for case construction and scoring only; code receives N and supplied centre-containing window only, placement supplied not extracted from N","results":results},f,indent=2)
