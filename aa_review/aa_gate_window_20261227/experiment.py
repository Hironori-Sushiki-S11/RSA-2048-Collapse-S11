"""Gate structure in supplied-window scope.

Input provenance: p,q generated for case construction and scoring only.
Code receives N and a supplied window [lo,hi) only. For centre-containing
cases the window was placed around the generated centre A_N; that placement
is supplied input, not extracted from N. General N-only recovery is not
claimed and remains unachieved.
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
def next_prime(n):
    if n%2==0: n+=1
    while not is_probable_prime(n): n+=2
    return n
def rand_prime(bits,rng):
    while True:
        n=rng.getrandbits(bits)|(1<<(bits-1))|1
        if is_probable_prime(n): return n

POOL=[]
n=3
while n<500:
    if is_probable_prime(n): POOL.append(n)
    n+=2

def allowed_pattern(N, lo, m):
    qr=np.zeros(m,dtype=bool)
    qr[list({(b*b)%m for b in range(m)})]=True
    residues=np.arange(m)
    return qr[(((lo % m)+residues)**2 - (N%m))%m]

def run_window(N, lo, hi, max_axes=40):
    """Candidates are a-values in [lo,hi), held non-destructively as offsets.
    Each axis response is the allowed-residue set from N mod m; it eliminates
    colliding candidates. Select scores every unused axis by the fraction of
    currently remaining (subsampled) candidates it would keep, so the score
    is conditional on the held candidate state. Closure only via pq=N."""
    W=hi-lo
    cand=np.arange(W,dtype=np.int64)  # offsets from lo
    pool=list(POOL); used=[]; steps=[]
    initial_ranking=None
    status="held"; a_found=None
    for t in range(max_axes):
        if len(cand)==0:
            break
        if len(cand)==1:
            a=lo+int(cand[0]); r=a*a-N
            if r>=0:
                b=math.isqrt(r)
                if b*b==r and (a-b)*(a+b)==N and a-b>1:
                    status="closed"; a_found=a
            break
        # scoring subsample: evenly spaced remaining candidates
        if len(cand)>20000:
            idx=np.linspace(0,len(cand)-1,20000).astype(np.int64)
            sub=cand[idx]
        else:
            sub=cand
        scores={}
        for m in pool:
            pat=allowed_pattern(N,lo,m)
            scores[m]=float(pat[sub % m].mean())  # fraction kept; lower splits more
        ranking=sorted(scores, key=lambda m: scores[m])
        if initial_ranking is None:
            initial_ranking=list(ranking)
        m=ranking[0]
        pool.remove(m); used.append(m)
        before=len(cand)
        pat=allowed_pattern(N,lo,m)
        cand=cand[pat[cand % m]]
        steps.append({
            "t":t,"axis":m,"selected_initial_rank":initial_ranking.index(m),
            "top5_ranking":[int(x) for x in ranking[:5]],
            "top5_scores":[round(scores[x],4) for x in ranking[:5]],
            "remaining_before":int(before),"remaining_after":int(len(cand)),
            "collision_pairs_after":int(len(cand)*(len(cand)-1)//2),
            "entropy_bits_after":round(math.log2(len(cand)),3) if len(cand)>0 else 0.0,
        })
    else:
        pass
    # final closure judgement if exactly one candidate remains after loop
    if status!="closed" and len(cand)==1:
        a=lo+int(cand[0]); r=a*a-N
        if r>=0:
            b=math.isqrt(r)
            if b*b==r and (a-b)*(a+b)==N and a-b>1:
                status="closed"; a_found=a
    return {"status":status,"a":a_found,"axes_used":used,"steps":steps,
            "remaining":int(len(cand)),
            "initial_top10":[int(x) for x in initial_ranking[:10]] if initial_ranking else []}

cases=[]
p=next_prime(10**9); q=next_prime(p+2_000_000); cases.append(("balanced_window_300k",p,q,300_000,"centre"))
p=next_prime(1009); q=next_prime(100003); cases.append(("skewed_window_60k",p,q,60_000,"centre"))
rng=random.Random(20261227)
p=rand_prime(1024,rng); q=rand_prime(1024,rng)
if p>q: p,q=q,p
cases.append(("random_balanced_2048bit_window_3M",p,q,3_000_000,"centre"))
cases.append(("random_balanced_2048bit_window_3M_at_sqrtN",p,q,3_000_000,"sqrt"))

results=[]
for name,p,q,W,where in cases:
    N=p*q; A=(p+q)//2
    lo=(A-W//2) if where=="centre" else (math.isqrt(N-1)+1)
    hi=lo+W
    t0=time.time(); res=run_window(N,lo,hi); sec=time.time()-t0
    ranks=[s["selected_initial_rank"] for s in res["steps"]]
    entry={"case":name,"N_bits":N.bit_length(),"window_width":W,"window_placement":where,
           "status":res["status"],"axes_used":res["axes_used"],"n_axes":len(res["axes_used"]),
           "remaining":res["remaining"],
           "verified_pq_eq_N":bool(res["a"] is not None and (lambda a: (a-math.isqrt(a*a-N))*(a+math.isqrt(a*a-N))==N)(res["a"])),
           "recovered_centre_matches_generated":bool(res["a"]==A),
           "initial_top10":res["initial_top10"],
           "selected_initial_ranks":ranks,
           "ranking_changed_selections":int(sum(1 for r in ranks if r!=ranks.index(r) if False)),
           "steps":res["steps"],"seconds":round(sec,3)}
    # ranking change: selections whose initial rank differs from step index
    entry["ranking_changed_selections"]=int(sum(1 for i,r in enumerate(ranks) if r!=i))
    results.append(entry)
    print({k:v for k,v in entry.items() if k!="steps"})

with open("results.json","w") as f:
    json.dump({"input_provenance":"p,q generated for case construction and scoring only; code receives N and supplied window [lo,hi) only; centre-containing windows placed around generated A_N, supplied input not extracted from N",
               "results":results},f,indent=2,ensure_ascii=False)
