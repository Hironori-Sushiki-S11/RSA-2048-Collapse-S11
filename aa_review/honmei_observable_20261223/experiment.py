#!/usr/bin/env python3
"""Cross-base phase-relation observable: direct C-population test.
Pre-registered in PROTOCOL.md (2026-12-23). Input is N only for features;
p, q are held by the evaluation side only."""
import json, math, random
from math import gcd

def is_prime(n):
    if n < 2:
        return False
    for p in [2,3,5,7,11,13,17,19,23,29,31,37]:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2; r += 1
    for a in [2,325,9375,28178,450775,9780504,1795265022]:
        if a % n == 0:
            continue
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True

def rand_prime(rng, digits):
    while True:
        n = rng.randrange(10**(digits-1), 10**digits) | 1
        if is_prime(n):
            return n

def primes_upto(B):
    sieve = [True]*(B+1)
    out = []
    for i in range(2, B+1):
        if sieve[i]:
            out.append(i)
            for j in range(i*i, B+1, i):
                sieve[j] = False
    return out

def stage_exponent(B):
    L = 1
    for p in primes_upto(B):
        pe = p
        while pe * p <= B:
            pe *= p
        L *= pe
    return L

L50 = stage_exponent(50)
L500 = stage_exponent(500)
BASES = [2, 3, 5]

def features(N):
    """N-only features. Returns (S, M, responded_B1, thetas)."""
    thetas = []
    responded = False
    for a in BASES:
        x = pow(a, L50, N)
        if 1 < gcd(x - 1, N) < N:
            responded = True
        thetas.append(x / N)
    S = sum(math.cos(2*math.pi*(thetas[i]-thetas[j]))
            for i in range(3) for j in range(i+1, 3)) / 3
    M = sum(abs(t - 0.5) for t in thetas) / 3
    return S, M, responded, thetas

def future_response(N):
    for a in (2, 3):
        if 1 < gcd(pow(a, L500, N) - 1, N) < N:
            return 1
    return 0

def auc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return None
    order = sorted(zip(scores, labels))
    ranks = {}
    i = 0
    rank_sum_pos = 0.0
    # average ranks for ties
    vals = [s for s, _ in order]
    avg_rank = [0.0]*len(order)
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[j+1] == vals[i]:
            j += 1
        r = (i + j) / 2 + 1
        for k in range(i, j+1):
            avg_rank[k] = r
        i = j + 1
    rank_sum_pos = sum(r for r, (_, y) in zip(avg_rank, order) if y == 1)
    return (rank_sum_pos - len(pos)*(len(pos)+1)/2) / (len(pos)*len(neg))

def smooth_part(m, B):
    x = m
    for p in primes_upto(B):
        while x % p == 0:
            x //= p
    return x

def planted_prime(rng):
    """8-digit prime p with p-1 500-smooth but not 50-smooth."""
    small = primes_upto(500)
    while True:
        # build smooth cofactor with at least one prime factor in (50, 500]
        m = rng.choice([p for p in small if 50 < p <= 500])
        while m < 10**6:
            m *= rng.choice(small)
            if m > 10**8:
                break
        p = m + 1
        if 10**7 <= p < 10**8 and is_prime(p) and smooth_part(p-1, 500) == 1 \
                and smooth_part(p-1, 50) != 1:
            return p

def main():
    rng = random.Random(20261223)
    rows, excluded = [], 0
    while len(rows) < 4000:
        p, q = rand_prime(rng, 8), rand_prime(rng, 8)
        if p == q:
            continue
        N = p * q
        S, M, responded, thetas = features(N)
        if responded:
            excluded += 1
            continue
        rows.append({"N": N, "S": S, "M": M, "thetas": thetas,
                     "Y": future_response(N)})
    labels = [r["Y"] for r in rows]
    S_vals = [r["S"] for r in rows]
    M_vals = [r["M"] for r in rows]
    auc_S = auc(S_vals, labels)
    auc_M = auc(M_vals, labels)

    # label permutation test
    prng = random.Random(20261225)
    obs = abs(auc_S - 0.5)
    exceed = 0
    for _ in range(2000):
        perm = labels[:]
        prng.shuffle(perm)
        if abs(auc(S_vals, perm) - 0.5) >= obs:
            exceed += 1
    perm_p = (exceed + 1) / 2001

    # relation shuffle: thetas from different subjects
    n = len(rows)
    S_shuf = []
    for i in range(n):
        th = [rows[i]["thetas"][0], rows[(i+1) % n]["thetas"][1],
              rows[(i+2) % n]["thetas"][2]]
        S_shuf.append(sum(math.cos(2*math.pi*(th[a]-th[b]))
                          for a in range(3) for b in range(a+1, 3)) / 3)
    auc_shuf = auc(S_shuf, labels)

    # planted control
    rng2 = random.Random(20261224)
    planted_S, planted_excluded = [], 0
    while len(planted_S) < 1000:
        p, q = planted_prime(rng2), rand_prime(rng2, 8)
        if p == q:
            continue
        N = p * q
        S, M, responded, _ = features(N)
        if responded:
            planted_excluded += 1
            continue
        planted_S.append(S)
    neg_S = [r["S"] for r in rows if r["Y"] == 0]
    auc_planted = auc(planted_S + neg_S,
                      [1]*len(planted_S) + [0]*len(neg_S))

    if abs(auc_S - 0.5) >= 0.05 and perm_p < 0.01:
        verdict = "新しい関係の観測量候補"
    elif auc_planted is not None and auc_planted >= 0.55:
        verdict = "既知構造からの漏れ"
    else:
        verdict = "この観測では未顕在化"

    results = {
        "seed_C": 20261223, "seed_planted": 20261224,
        "n_C": len(rows), "excluded_responded_B1": excluded,
        "positives_Y": sum(labels), "positive_rate": sum(labels)/len(labels),
        "auc_S_relation": auc_S, "auc_M_individual_baseline": auc_M,
        "auc_S_minus_M": auc_S - auc_M,
        "permutation_p_two_sided": perm_p,
        "auc_relation_shuffle_control": auc_shuf,
        "n_planted": len(planted_S), "planted_excluded": planted_excluded,
        "auc_planted_vs_C_negative": auc_planted,
        "verdict": verdict,
        "rows": [{"N": r["N"], "S": r["S"], "M": r["M"], "Y": r["Y"]}
                 for r in rows],
        "planted_S": planted_S,
    }
    with open("results.json", "w") as f:
        json.dump(results, f)
    summary = {k: v for k, v in results.items()
               if k not in ("rows", "planted_S")}
    print(json.dumps(summary, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
