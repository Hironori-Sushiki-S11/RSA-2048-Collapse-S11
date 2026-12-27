import math, json, random
from typing import List, Dict, Any

def build_qr_wheel(N: int, moduli: List[int] = [16, 9, 5, 7, 11, 13]):
    allowed_by_mod = {}
    for m in moduli:
        qr = {(b * b) % m for b in range(m)}
        n_mod = N % m
        allowed = {x for x in range(m) if (x * x - n_mod) % m in qr}
        allowed_by_mod[m] = sorted(allowed)
    return allowed_by_mod

def ikeru_certified_leap(N: int, max_steps: int = 100000, moduli: List[int] = [16, 9, 5, 7, 11, 13]) -> Dict[str, Any]:
    x_start = math.isqrt(N - 1) + 1
    x = x_start
    allowed_by_mod = build_qr_wheel(N, moduli)
    allowed_sets = {m: set(v) for m, v in allowed_by_mod.items()}
    def next_certified_x(curr_x: int) -> int:
        cand = curr_x
        while True:
            jump = 0
            for m in moduli:
                rem = cand % m
                if rem not in allowed_sets[m]:
                    lst = allowed_by_mod[m]
                    nxt = None
                    for a in lst:
                        if a > rem:
                            nxt = a; break
                    dist = (nxt - rem) if nxt is not None else (lst[0] + m - rem)
                    if dist > jump: jump = dist
            if jump == 0: return cand
            cand += jump
    x = next_certified_x(x)
    initial_jump = x - x_start
    r = x * x - N
    deltas = []
    for t in range(max_steps):
        s = math.isqrt(r)
        if s * s == r:
            p, q = x - s, x + s
            if p * q == N and p > 1:
                return {"status":"closed","t":t,"p":p,"q":q,
                        "avg_delta":sum(deltas)/len(deltas) if deltas else 0.0,
                        "max_delta":max(deltas) if deltas else 0,
                        "delta_gt1_count":sum(1 for d in deltas if d>1),
                        "initial_jump":initial_jump,"x":x}
        nxt_x = next_certified_x(x + 1)
        delta = nxt_x - x
        deltas.append(delta)
        r = r + 2 * x * delta + delta * delta
        x = nxt_x
    return {"status":"held","t":max_steps,"x":x,
            "avg_delta":sum(deltas)/len(deltas) if deltas else 0.0,
            "max_delta":max(deltas) if deltas else 0,
            "delta_gt1_count":sum(1 for d in deltas if d>1),
            "initial_jump":initial_jump}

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

cases=[]
for name,base,sep in [("balanced_close",10**9,200_000),("balanced_wider",10**9,2_000_000),("balanced_wide",10**12,20_000_000)]:
    p=next_prime(base); q=next_prime(p+sep); cases.append((name,p,q,200000))
for name,pb,qb in [("skewed_small",101,10007),("skewed_mid",1009,100003)]:
    p=next_prime(pb); q=next_prime(qb); cases.append((name,p,q,200000))
p=next_prime(10**6); q=next_prime(10**12); cases.append(("skewed_large",p,q,100000))
rng=random.Random(20261227)
p=rand_prime(1024,rng); q=rand_prime(1024,rng)
if p>q: p,q=q,p
cases.append(("random_balanced_2048bit",p,q,100000))

MODULI=[16,9,5,7,11,13]; M=1
for m in MODULI: M*=m
results=[]
for name,p,q,max_steps in cases:
    N=p*q; A=(p+q)//2; x0=math.isqrt(N-1)+1
    wheel=build_qr_wheel(N,MODULI)
    density=1.0
    for m in MODULI: density*=len(wheel[m])/m
    res=ikeru_certified_leap(N,max_steps=max_steps)
    entry={"case":name,"N_bits":N.bit_length(),"ratio_q_over_p":q/p,
           "centre_distance":str(A-x0),"allowed_density":density,
           "expected_avg_delta":1.0/density,
           "allowed_counts":{str(m):len(wheel[m]) for m in MODULI},
           "status":res["status"],"t_steps_checked":res["t"],
           "initial_jump":res["initial_jump"],"avg_delta":res["avg_delta"],
           "max_delta":res["max_delta"],"delta_gt1_count":res["delta_gt1_count"],
           "x_advanced":str(res["x"]-x0),
           "verified_pq_eq_N":(res.get("p",0)*res.get("q",0)==N) if res["status"]=="closed" else False,
           "recovered_matches_generated":(res.get("p")==p and res.get("q")==q) if res["status"]=="closed" else False}
    results.append(entry); print(entry)

with open("results2.json","w") as f:
    json.dump({"input_provenance":"p,q generated for case construction and scoring only; transition code receives N only",
               "moduli":MODULI,"wheel_period":M,"results":results},f,indent=2,ensure_ascii=False)
