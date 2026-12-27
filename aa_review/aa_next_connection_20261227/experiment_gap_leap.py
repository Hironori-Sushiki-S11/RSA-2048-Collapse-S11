import math, json, hashlib, random

def ikeru_sequential_leap(N: int, max_steps: int = 100000):
    x = math.isqrt(N - 1) + 1
    r = x * x - N
    kappa = 0
    deltas = []
    x0 = x
    for t in range(max_steps):
        s = math.isqrt(r)
        if s * s == r:
            p, q = x - s, x + s
            if p * q == N and p > 1:
                return {"status": "closed", "t": t, "p": p, "q": q, "kappa": kappa,
                        "x0": x0, "x": x, "delta_min": min(deltas) if deltas else None,
                        "delta_max": max(deltas) if deltas else None,
                        "delta_gt1": sum(1 for d in deltas if d > 1)}
        gap = (s + 1) * (s + 1) - r
        delta = max(1, (gap + 2 * x - 1) // (2 * x))
        deltas.append(delta)
        r = r + 2 * x * delta + delta * delta
        x += delta
        new_s = math.isqrt(r)
        kappa += (new_s - s)
    return {"status": "held", "t": max_steps, "x": x, "r": r, "kappa": kappa,
            "x0": x0, "delta_min": min(deltas) if deltas else None,
            "delta_max": max(deltas) if deltas else None,
            "delta_gt1": sum(1 for d in deltas if d > 1)}

def is_probable_prime(n):
    if n < 2: return False
    small = [2,3,5,7,11,13,17,19,23,29,31,37]
    for p in small:
        if n % p == 0: return n == p
    d = n - 1; s = 0
    while d % 2 == 0: d //= 2; s += 1
    for a in small:
        x = pow(a, d, n)
        if x in (1, n-1): continue
        for _ in range(s-1):
            x = x*x % n
            if x == n-1: break
        else:
            return False
    return True

def next_prime(n):
    if n % 2 == 0: n += 1
    while not is_probable_prime(n): n += 2
    return n

def rand_prime(bits, rng):
    while True:
        n = rng.getrandbits(bits) | (1 << (bits-1)) | 1
        if is_probable_prime(n): return n

cases = []
# balanced, controlled separation
for name, base, sep in [("balanced_close", 10**9, 200_000),
                        ("balanced_wider", 10**9, 2_000_000),
                        ("balanced_wide", 10**12, 20_000_000)]:
    p = next_prime(base); q = next_prime(p + sep)
    cases.append((name, p, q, 200000))
# skewed, closing within budget (small N)
for name, pb, qb in [("skewed_small", 101, 10007), ("skewed_mid", 1009, 100003)]:
    p = next_prime(pb); q = next_prime(qb)
    cases.append((name, p, q, 200000))
# skewed large, held
p = next_prime(10**6); q = next_prime(10**12)
cases.append(("skewed_large", p, q, 100000))
# random balanced 2048-bit: p,q generation/scoring only, code sees N only
rng = random.Random(20261227)
p = rand_prime(1024, rng); q = rand_prime(1024, rng)
if p > q: p, q = q, p
cases.append(("random_balanced_2048bit", p, q, 100000))

results = []
for name, p, q, max_steps in cases:
    N = p * q
    A = (p + q)//2
    x0 = math.isqrt(N-1)+1
    fermat_steps = A - x0  # +1 steps to reach centre; t in code counts checks before move
    res = ikeru_sequential_leap(N, max_steps=max_steps)
    entry = {
        "case": name, "N_bits": N.bit_length(), "ratio_q_over_p": q/p,
        "centre_distance_A_minus_ceil_sqrtN": str(fermat_steps),
        "max_steps": max_steps,
        "status": res["status"], "t": res["t"], "kappa": res["kappa"],
        "delta_min": res["delta_min"], "delta_max": res["delta_max"],
        "delta_gt1_count": res["delta_gt1"],
        "verified_pq_eq_N": (res.get("p",0)*res.get("q",0) == N) if res["status"]=="closed" else False,
        "recovered_matches_generated": (res.get("p")==p and res.get("q")==q) if res["status"]=="closed" else False,
    }
    results.append(entry)
    print(entry)

with open("results.json","w") as f:
    json.dump({"input_provenance":"p,q generated for case construction and scoring only; transition code receives N only",
               "results":results}, f, indent=2, ensure_ascii=False)
