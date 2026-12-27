"""Second-layer Select on full gradation bins.
Input N only; p,q generation/scoring. First layer: 20 nodes distinguish
200 bins. Second layer: pending-edge displacement between neighbouring
bins retained; Select next node by added pending-edge variation;
record ranking vs initial static ranking. No exclusion criterion.
"""
import math, json, random
from decimal import Decimal, getcontext
from fractions import Fraction
getcontext().prec = 80
def isp(n):
    if n < 2: return False
    for p in [2,3,5,7,11,13,17,19,23,29,31,37]:
        if n % p == 0: return n == p
    d = n-1; s = 0
    while d % 2 == 0: d //= 2; s += 1
    for a in [2,3,5,7,11,13,17,19,23,29,31,37]:
        x = pow(a, d, n)
        if x in (1, n-1): continue
        for _ in range(s-1):
            x = x*x % n
            if x == n-1: break
        else: return False
    return True
def rp(b, r):
    while True:
        n = r.getrandbits(b) | (1 << (b-1)) | 1
        if isp(n): return n
POOL = [l for l in range(3, 300) if isp(l)]
def densities(N, edges, m):
    qr = {b*b % m for b in range(m)}
    pat = [1 if ((a*a-N) % m) in qr else 0 for a in range(m)]
    S = sum(pat)
    def pref(x):
        q, r = divmod(x, m); return q*S + sum(pat[:r])
    return [Fraction(pref(edges[i+1])-pref(edges[i]), max(1, edges[i+1]-edges[i]))
            for i in range(len(edges)-1)]
rng = random.Random(20261227); out = []
for bits in [60, 256]:
    for case in range(5):
        p = rp(bits//2, rng); q = rp(bits//2, rng)
        if p > q: p, q = q, p
        N = p*q; delta = 0.5*math.log(q/p); dmax = 0.5*math.log(N)
        nb = 200; edges = []; sqrtN = Decimal(N).sqrt()
        for i in range(nb+1):
            d = Decimal(str(dmax*i/nb))
            edges.append(int(sqrtN*(d.exp()+(-d).exp())/2))
        edges[0] = math.isqrt(N)
        dens = {m: densities(N, edges, m) for m in POOL}
        def edge_score(m):
            d = dens[m]
            return sum(abs(d[i]-d[i+1]) for i in range(nb-1))
        static = sorted(POOL, key=lambda m: -edge_score(m))
        static_rank = {m: i for i, m in enumerate(static)}
        # first layer: greedy collision splitting, 20 nodes (as before)
        sig = [() for _ in range(nb)]; pool = list(POOL); first = []
        for t in range(20):
            best = None
            for m in pool:
                nsig = [sig[i] + (dens[m][i],) for i in range(nb)]
                g = {}
                for i, s in enumerate(nsig): g.setdefault(s, []).append(i)
                pairs = sum(len(v)*(len(v)-1)//2 for v in g.values())
                if best is None or pairs < best[0]: best = (pairs, m, nsig, len(g))
            pairs, m, sig, ng = best; pool.remove(m); first.append(m)
        groups = len(set(sig))
        # second layer: pending-edge displacement retained as vector;
        # Select by added variation, ranking recorded each step
        pending = [0.0]*(nb-1); steps = []
        def gain(m):
            d = dens[m]
            return sum(math.sqrt(pending[i]+float(abs(d[i]-d[i+1])))
                       - math.sqrt(pending[i]) for i in range(nb-1))
        for t in range(10):
            ranked = sorted(pool, key=lambda m: -gain(m))
            m = ranked[0]; pool.remove(m)
            d = dens[m]
            pending = [pending[i] + float(abs(d[i]-d[i+1])) for i in range(nb-1)]
            steps.append({"t": t, "axis": m, "static_rank": static_rank[m],
                          "top5": ranked[:5]})
        out.append({"bits": bits, "case": case, "delta": delta,
                    "first_layer_groups": groups, "first_axes": first,
                    "second_steps": steps})
        print(bits, case, "groups", groups,
              "second axes", [s["axis"] for s in steps],
              "static ranks", [s["static_rank"] for s in steps])
json.dump({"scope": "full gradation bins, N only, p,q scoring; first layer distinction; second layer pending-edge Select",
           "results": out}, open("results.json", "w"), indent=2)
