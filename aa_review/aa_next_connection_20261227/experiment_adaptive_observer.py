import math, json, random
from typing import Dict, List, Set, Tuple, Any

class AdaptiveObserver:
    def __init__(self, N: int):
        self.N = N
        self.axis_log: List[int] = []
        self.used_axes: Set[int] = set()
        self.constraints: Dict[int, Set[int]] = {}
        self.entropy_history: List[float] = []
        self.collisions: List[Tuple[int, str]] = []
    def _allowed_x_residues(self, m: int) -> Set[int]:
        qr = {(b * b) % m for b in range(m)}
        n_mod = self.N % m
        return {x for x in range(m) if (x * x - n_mod) % m in qr}
    def _marginal_reduction_score(self, m: int) -> float:
        allowed = self._allowed_x_residues(m)
        ratio = len(allowed) / m
        if ratio >= 1.0:
            return 0.0
        return -math.log2(ratio)
    def select_next_axis(self, candidate_axes: List[int]) -> int:
        best_axis = -1; best_score = -1.0
        for m in candidate_axes:
            if m in self.used_axes: continue
            score = self._marginal_reduction_score(m)
            if score > best_score:
                best_score = score; best_axis = m
            else:
                if score == 0.0:
                    self.collisions.append((m, "no_reduction"))
        return best_axis
    def observe_and_update(self, m: int) -> Dict[str, Any]:
        allowed = self._allowed_x_residues(m)
        self.used_axes.add(m); self.axis_log.append(m); self.constraints[m] = allowed
        total_ratio = 1.0
        for ax, aset in self.constraints.items():
            total_ratio *= (len(aset) / ax)
        ent_drop = -math.log2(max(total_ratio, 1e-300))
        self.entropy_history.append(ent_drop)
        return {"axis": m, "allowed_count": len(allowed), "ratio": len(allowed)/m,
                "cumulative_bits_reduced": ent_drop}
    def run(self, candidate_axes: List[int], max_steps: int = 20) -> Dict[str, Any]:
        steps = []
        for t in range(max_steps):
            m = self.select_next_axis(candidate_axes)
            if m == -1: break
            info = self.observe_and_update(m); info["t"] = t; steps.append(info)
        return {"status": "held", "steps": steps, "selected_order": self.axis_log,
                "skipped_or_collisions": self.collisions,
                "total_bits_reduced": self.entropy_history[-1] if self.entropy_history else 0.0}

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

# candidate axes: first 50 odd primes (coprime, so density product is exact)
axes=[]; n=3
while len(axes)<50:
    if is_probable_prime(n): axes.append(n)
    n+=2

cases=[]
p=next_prime(10**9); q=next_prime(p+2_000_000); cases.append(("balanced_wider",p,q))
p=next_prime(1009); q=next_prime(100003); cases.append(("skewed_mid",p,q))
rng=random.Random(20261227)
p=rand_prime(1024,rng); q=rand_prime(1024,rng)
if p>q: p,q=q,p
cases.append(("random_balanced_2048bit",p,q))

results=[]
for name,p,q in cases:
    N=p*q; A=(p+q)//2; x0=math.isqrt(N-1)+1
    obs=AdaptiveObserver(N)
    # static-sort check: scores computed before any observation
    static_order=sorted(axes, key=lambda m:-obs._marginal_reduction_score(m))
    res=obs.run(axes, max_steps=20)
    # centre must satisfy every accumulated constraint (no false exclusion)
    centre_ok=all((A % m) in s for m,s in obs.constraints.items())
    entry={"case":name,"N_bits":N.bit_length(),"centre_distance_bits":(A-x0).bit_length(),
           "selected_order":res["selected_order"],
           "equals_static_presort_top20":res["selected_order"]==static_order[:20],
           "total_bits_reduced_20_axes":res["total_bits_reduced"],
           "bits_per_axis":[round(s["cumulative_bits_reduced"]-(res["steps"][i-1]["cumulative_bits_reduced"] if i else 0),4) for i,s in enumerate(res["steps"])],
           "collisions_recorded":len(res["skipped_or_collisions"]),
           "centre_satisfies_all_constraints":centre_ok,
           "status":res["status"]}
    results.append(entry); print(entry)

# mixed candidate set including composites: score is not cost-normalised
N=cases[0][1]*cases[0][2]
obs=AdaptiveObserver(N)
mixed=[16,9,5,7,11,13,720720,101,1009]
print("mixed_scores",{m:round(obs._marginal_reduction_score(m),3) for m in mixed},
      "first_selected",obs.select_next_axis(mixed))

with open("results3.json","w") as f:
    json.dump({"input_provenance":"p,q generated for case construction and scoring only; observer receives N only",
               "candidate_axes_first50_odd_primes":axes,"results":results},f,indent=2,ensure_ascii=False)
