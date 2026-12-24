#!/usr/bin/env python3
"""Determination stage: interval readout of center/ratio -> exact p,q.

The readout interval is simulated (counted as input information).
This verifies the determination procedure, its cost, and the
information the readout must supply. It does not demonstrate a readout.
"""
import json
import math
import random
from fractions import Fraction

from sympy import nextprime

SEED = 20261224
BUDGET = 200_000
WIDTHS = [0, 10, 1000, 100000]


def make_cases():
    rng = random.Random(SEED)
    cases = []
    # 256-bit p, ratio classes
    p = int(nextprime(rng.randrange(2**255, 2**256)))
    for label, ratio in [("ratio_1.01", Fraction(101, 100)),
                         ("ratio_2", Fraction(2, 1)),
                         ("ratio_10", Fraction(10, 1))]:
        target = p * ratio.numerator // ratio.denominator
        q = int(nextprime(target))
        cases.append({"label": label, "p": p, "q": q})
    # RSA-2048 scale: 1024-bit p,q
    p = int(nextprime(rng.randrange(2**1023, 2**1024)))
    q = int(nextprime(rng.randrange(2**1023, 2**1024)))
    if p > q:
        p, q = q, p
    cases.append({"label": "rsa2048_scale", "p": p, "q": q})
    # 4096-bit N scale: 2048-bit p,q
    p = int(nextprime(rng.randrange(2**2047, 2**2048)))
    q = int(nextprime(rng.randrange(2**2047, 2**2048)))
    if p > q:
        p, q = q, p
    cases.append({"label": "n4096_scale", "p": p, "q": q})
    return cases


def route_center(N, a_lo, a_hi, budget=BUDGET):
    """Enumerate integer a in [a_lo, a_hi]; check a^2-N is a square."""
    checks = 0
    for a in range(a_lo, a_hi + 1):
        if checks >= budget:
            return {"found": False, "checks": checks, "reason": "budget"}
        checks += 1
        d = a * a - N
        if d < 0:
            continue
        b = math.isqrt(d)
        if b * b == d:
            p, q = a - b, a + b
            if p > 1 and p * q == N:
                return {"found": True, "checks": checks, "p": p, "q": q}
    return {"found": False, "checks": checks, "reason": "no_candidate"}


def route_ratio(N, p_lo, p_hi, budget=BUDGET):
    """Enumerate odd candidates x in [p_lo, p_hi]; check N % x == 0."""
    checks = 0
    x = p_lo if p_lo % 2 == 1 else p_lo + 1
    while x <= p_hi:
        if checks >= budget:
            return {"found": False, "checks": checks, "reason": "budget"}
        checks += 1
        if x > 1 and N % x == 0:
            return {"found": True, "checks": checks, "p": x, "q": N // x}
        x += 2
    return {"found": False, "checks": checks, "reason": "no_candidate"}


def main():
    results = {"seed": SEED, "budget": BUDGET, "cases": []}
    wrong = 0
    for case in make_cases():
        p, q = case["p"], case["q"]
        N = p * q
        A = (p + q) // 2
        assert (p + q) % 2 == 0
        entry = {
            "label": case["label"],
            "n_bits": N.bit_length(),
            "p_bits": p.bit_length(),
            "q_bits": q.bit_length(),
            "ratio": q / p,
            "delta": 0.5 * math.log(q / p),
            "route_center": [],
            "route_ratio": [],
        }
        for W in WIDTHS:
            # interval of width W centered on true A (contains A)
            a_lo, a_hi = A - W // 2, A - W // 2 + W
            res = route_center(N, a_lo, a_hi)
            ok = res["found"] and res["p"] == p and res["q"] == q
            if res["found"] and not ok:
                wrong += 1
            entry["route_center"].append({
                "width": W, "contains_true": True,
                "found": res["found"], "exact": ok,
                "checks": res["checks"],
                "candidates": a_hi - a_lo + 1,
            })
            # control: interval shifted by W+10, excludes A
            shift = W + 10
            res_c = route_center(N, a_lo + shift, a_hi + shift)
            if res_c["found"]:
                wrong += 1
            entry["route_center"].append({
                "width": W, "contains_true": False,
                "found": res_c["found"], "exact": False,
                "checks": res_c["checks"],
                "candidates": a_hi - a_lo + 1,
            })
            # ratio route: p-interval of width W centered on true p
            p_lo, p_hi = p - W // 2, p - W // 2 + W
            res_r = route_ratio(N, p_lo, p_hi)
            ok_r = res_r["found"] and res_r["p"] == p and res_r["q"] == q
            if res_r["found"] and not ok_r:
                wrong += 1
            entry["route_ratio"].append({
                "p_interval_width": W, "contains_true": True,
                "found": res_r["found"], "exact": ok_r,
                "checks": res_r["checks"],
            })
        # information accounting, balanced prior p,q in [2^(k-1), 2^k)
        k = max(p.bit_length(), q.bit_length())
        prior_a_range_bits = k - 1  # A range width ~2^(k-1) under same-bit prior
        entry["info_accounting"] = {
            "prior_center_range_bits": prior_a_range_bits,
            "readout_bits_for_budget": {
                str(B): max(0.0, prior_a_range_bits - math.log2(B))
                for B in [1, 10**3, 10**6, 10**9]
            },
        }
        results["cases"].append(entry)
    results["wrong_determinations"] = wrong
    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
