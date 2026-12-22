"""B' generator-attribution experiment.

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
B: p+1 2000-powersmooth planted, uniform prime-factor generator
   (same construction as background-assignment experiment, fresh seed).
B': identical planted structure, generator prime factor r chosen
   with probability proportional to 1/r (small-prime-heavy).
G: general semiprimes, no planted smoothness (distribution reference).
Pre-declared rule: predict PP1 hits designated side iff P=3.
Terminology per adjudication sheet (no "structureless" framing).
results.json deterministic; timings in timings.json.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
B1 = 2000
DIGITS = 13


def primes_upto(n: int) -> list[int]:
    sieve = bytearray(b"\x01") * (n + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = b"\x00" * len(sieve[i * i :: i])
    return [i for i, v in enumerate(sieve) if v]


def prime_power_axes(B: int) -> list[tuple[int, int]]:
    axes = []
    for r in primes_upto(B):
        q = r
        while q * r <= B:
            q *= r
        axes.append((r, q))
    return axes


AXES = prime_power_axes(B1)
assert len(AXES) == 303
SMALL = primes_upto(B1)
_SMALL100 = primes_upto(100)


def is_probable_prime(n: int, rng: random.Random) -> bool:
    if n < 2:
        return False
    for p in _SMALL100:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(16):
        a = rng.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def random_prime(digits: int, rng: random.Random) -> int:
    lo, hi = 10 ** (digits - 1), 10 ** digits
    while True:
        n = rng.randrange(lo, hi) | 1
        if is_probable_prime(n, rng):
            return n


# weighted choice table for B' (probability proportional to 1/r)
_WEIGHTS = [1.0 / r for r in SMALL]
_WTOTAL = sum(_WEIGHTS)
_CUM = []
_acc = 0.0
for _w in _WEIGHTS:
    _acc += _w
    _CUM.append(_acc)


def choose_factor(rng: random.Random, weighted: bool) -> int:
    if not weighted:
        return rng.choice(SMALL)
    x = rng.random() * _WTOTAL
    lo, hi = 0, len(_CUM) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if _CUM[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return SMALL[lo]


def smooth_pp1_prime(rng: random.Random, weighted: bool):
    """Prime p with p+1 2000-powersmooth; returns (p, exps of p+1).
    Construction identical to background-assignment smooth_shifted_prime
    (shift=+1) except factor choice distribution when weighted."""
    lo, hi = 10 ** (DIGITS - 1), 10 ** DIGITS
    while True:
        m, exps = 2, {2: 1}
        while m < lo:
            r = choose_factor(rng, weighted)
            e = exps.get(r, 0) + 1
            if r ** e > B1:
                continue
            if m * r >= hi:
                continue
            m *= r
            exps[r] = e
        p = m - 1
        if lo <= p < hi and is_probable_prime(p, rng):
            return p, exps


def jacobi(a: int, n: int) -> int:
    a %= n
    result = 1
    while a:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                result = -result
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3:
            result = -result
        a %= n
    return result if n == 1 else 0


def lucas_V(n: int, P: int, N: int) -> int:
    if n == 0:
        return 2 % N
    vk, vk1 = P % N, (P * P - 2) % N
    for bit in bin(n)[3:]:
        v2k = (vk * vk - 2) % N
        v2k1 = (vk * vk1 - P) % N
        if bit == "0":
            vk, vk1 = v2k, v2k1
        else:
            vk, vk1 = v2k1, (vk1 * vk1 - 2) % N
    return vk


def first_P(N: int) -> int:
    P = 3
    while jacobi(P * P - 4, N) != -1:
        P += 1
    return P


def readout_pp1(N: int, P: int) -> dict:
    t0 = time.perf_counter()
    V = P % N
    for i, (_r, q) in enumerate(AXES, 1):
        V = lucas_V(q, V, N)
        g = math.gcd(V - 2, N)
        if g > 1:
            return {"step": i, "gcd": g, "seconds": time.perf_counter() - t0}
    return {"step": None, "gcd": 1, "seconds": time.perf_counter() - t0}


def wilson_ci(k: int, n: int, z: float = 1.959964) -> list:
    if n == 0:
        return [None, None]
    phat = k / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return [center - half, center + half]


def p_bucket(P: int) -> str:
    return str(P) if P <= 8 else ">=9"


BUCKETS = ["3", "4", "5", "6", "7", "8", ">=9"]


def gen_population(pop: str, seed: int, timings: dict) -> dict:
    rng = random.Random(seed)
    rows = []
    for i in range(1200):
        exps = None
        if pop == "B_uniform":
            p, exps = smooth_pp1_prime(rng, weighted=False)
            q = random_prime(DIGITS, rng)
        elif pop == "Bp_small_prime_heavy":
            p, exps = smooth_pp1_prime(rng, weighted=True)
            q = random_prime(DIGITS, rng)
        elif pop == "G_general":
            p = random_prime(DIGITS, rng)
            q = random_prime(DIGITS, rng)
        else:
            raise ValueError(pop)
        while q == p:
            q = random_prime(DIGITS, rng)
        N = p * q
        P = first_P(N)
        sign_p = jacobi(P * P - 4, p)   # evaluation-only label source
        sign_q = jacobi(P * P - 4, q)
        assert sign_p * sign_q == -1
        y = 1 if sign_p == -1 else 0
        res = readout_pp1(N, P)
        timings.setdefault(pop, []).append(res["seconds"])
        cls = [name for name, f in (("p", p), ("q", q))
               if res["gcd"] > 1 and res["gcd"] % f == 0]
        rows.append({
            "idx": i, "split": "train" if i < 800 else "test",
            "p": str(p), "q": str(q), "N": str(N), "P": P, "y": y,
            "sign_p": sign_p,
            "p_mod_5": p % 5,
            "jacobi5_p": jacobi(5, p),
            "jacobi12_p": jacobi(12, p),
            "pp1_max_prime_factor": max(exps) if exps else None,
            "pp1_n_prime_factors_with_mult": sum(exps.values()) if exps else None,
            "pp1_n_distinct_prime_factors": len(exps) if exps else None,
            "pp1_first_class": cls,
            "pp1_step": res["step"],
        })

    def rule_stats(split: str) -> dict:
        sel = [r for r in rows if r["split"] == split]
        correct = sum(1 for r in sel if (1 if r["P"] == 3 else 0) == r["y"])
        return {"correct": correct, "n": len(sel),
                "acc": correct / len(sel),
                "ci95": wilson_ci(correct, len(sel))}

    n = len(rows)
    summary = {
        "pop": pop, "seed": seed, "n": n,
        "p_mod_5_distribution": {str(k): Counter(r["p_mod_5"] for r in rows).get(k, 0)
                                 for k in range(5)},
        "five_divides_p_plus_1": {
            "count": sum(1 for r in rows if r["p_mod_5"] == 4),
            "rate": sum(1 for r in rows if r["p_mod_5"] == 4) / n},
        "jacobi5_p_minus1": {
            "count": sum(1 for r in rows if r["jacobi5_p"] == -1),
            "rate": sum(1 for r in rows if r["jacobi5_p"] == -1) / n},
        "jacobi12_p_minus1": {
            "count": sum(1 for r in rows if r["jacobi12_p"] == -1),
            "rate": sum(1 for r in rows if r["jacobi12_p"] == -1) / n},
        "P_distribution": dict(sorted(Counter(r["P"] for r in rows).items())),
        "P_conditional_label_rate": {},
        "rule_P3": {"train": rule_stats("train"), "test": rule_stats("test")},
        "label_rate": sum(r["y"] for r in rows) / n,
        "pp1_single_P_response": {
            "count": sum(1 for r in rows if r["pp1_first_class"]),
            "rate": sum(1 for r in rows if r["pp1_first_class"]) / n,
            "class_counts": dict(Counter(
                "+".join(r["pp1_first_class"]) or "none" for r in rows))},
    }
    for b in BUCKETS:
        sel = [r for r in rows if p_bucket(r["P"]) == b]
        summary["P_conditional_label_rate"][b] = {
            "n": len(sel),
            "label_rate": (sum(r["y"] for r in sel) / len(sel)) if sel else None}
    if pop != "G_general":
        for key in ("pp1_max_prime_factor", "pp1_n_prime_factors_with_mult",
                    "pp1_n_distinct_prime_factors"):
            vals = sorted(r[key] for r in rows)
            summary[key + "_stats"] = {
                "min": vals[0], "median": vals[n // 2], "max": vals[-1],
                "mean": sum(vals) / n}
    # secondary: per-P-bucket majority predictor (train -> test)
    majority = {}
    for b in BUCKETS:
        sel = [r for r in rows if r["split"] == "train" and p_bucket(r["P"]) == b]
        majority[b] = 1 if sel and sum(r["y"] for r in sel) * 2 >= len(sel) else 0
    test_rows = [r for r in rows if r["split"] == "test"]
    corr = sum(1 for r in test_rows if majority[p_bucket(r["P"])] == r["y"])
    summary["secondary_per_P_majority"] = {
        "train_majority_by_bucket": majority,
        "test_correct": corr, "test_n": len(test_rows),
        "test_acc": corr / len(test_rows),
        "test_ci95": wilson_ci(corr, len(test_rows))}
    return {"summary": summary, "rows": rows}


def verdict(summaries: dict) -> dict:
    B = summaries["B_uniform"]
    Bp = summaries["Bp_small_prime_heavy"]
    b_acc = B["rule_P3"]["test"]["acc"]
    b_ci = B["rule_P3"]["test"]["ci95"]
    b_jac = B["jacobi5_p_minus1"]["rate"]
    gate = (b_acc >= 0.60) or (b_ci[0] > 0.50 and b_jac >= 0.58)
    checks = {
        "B_replication_gate": gate,
        "B_rule_test_acc": b_acc, "B_rule_test_ci95": b_ci,
        "B_jacobi5_p_minus1_rate": b_jac,
        "Bp_five_divides_rate_minus_B":
            Bp["five_divides_p_plus_1"]["rate"] - B["five_divides_p_plus_1"]["rate"],
        "Bp_jacobi5_p_minus1_rate": Bp["jacobi5_p_minus1"]["rate"],
        "Bp_jacobi5_drop_vs_B": b_jac - Bp["jacobi5_p_minus1"]["rate"],
        "Bp_rule_test_acc": Bp["rule_P3"]["test"]["acc"],
        "Bp_rule_test_ci95": Bp["rule_P3"]["test"]["ci95"],
    }
    if not gate:
        v = "replication_failure"
    elif (checks["Bp_five_divides_rate_minus_B"] >= 0.20
          and Bp["jacobi5_p_minus1"]["rate"] <= 0.52
          and checks["Bp_jacobi5_drop_vs_B"] >= 0.08
          and Bp["rule_P3"]["test"]["acc"] < 0.55):
        v = "generator_attribution"
    elif (abs(Bp["jacobi5_p_minus1"]["rate"] - b_jac) <= 0.07
          and Bp["rule_P3"]["test"]["acc"] >= 0.56
          and Bp["rule_P3"]["test"]["ci95"][0] > 0.50):
        v = "planted_smoothness_attribution"
    else:
        v = "mixed_unseparated"
    return {"verdict": v, "checks": checks}


def self_test() -> None:
    assert jacobi(5, 11) == 1 and jacobi(5, 13) == -1
    seq = [2, 3]
    for _ in range(2, 30):
        seq.append(3 * seq[-1] - seq[-2])
    for n in range(30):
        assert lucas_V(n, 3, 10 ** 9 + 7) == seq[n] % (10 ** 9 + 7)
    # weighted chooser sanity: small primes dominate
    rng = random.Random(1)
    draws = Counter(choose_factor(rng, True) for _ in range(20000))
    assert draws[2] > draws[1999] * 100


def main() -> None:
    self_test()
    t0 = time.perf_counter()
    timings: dict = {}
    pops = {}
    for pop, seed in (("B_uniform", 20261230),
                      ("Bp_small_prime_heavy", 20261231),
                      ("G_general", 20261232)):
        pops[pop] = gen_population(pop, seed, timings)
        print(pop, json.dumps(pops[pop]["summary"], indent=2), flush=True)
    summaries = {pop: pops[pop]["summary"] for pop in pops}
    verd = verdict(summaries)
    print("verdict:", json.dumps(verd, indent=2))
    out = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "axes": "prime powers <=2000 ascending, 303 axes, B1=2000",
        "seeds": {"B_uniform": 20261230, "Bp_small_prime_heavy": 20261231,
                  "G_general": 20261232},
        "populations": pops,
        "verdict": verd,
    }
    text = json.dumps(out, indent=2, ensure_ascii=False)
    (HERE / "results.json").write_text(text, encoding="utf-8")
    print("wrote results.json sha256:",
          hashlib.sha256(text.encode("utf-8")).hexdigest())
    timing_summary = {
        key: {"n_readouts": len(secs), "total_seconds": sum(secs),
              "mean_seconds_per_readout": sum(secs) / len(secs)}
        for key, secs in sorted(timings.items())}
    timing_summary["wall_seconds_total"] = time.perf_counter() - t0
    (HERE / "timings.json").write_text(
        json.dumps(timing_summary, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print("timings:", json.dumps(timing_summary, indent=2))


if __name__ == "__main__":
    main()
