"""Projection layers: components needed to match widening observation sets.

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Layers L0 (previous bucket projection) -> L1 (+step distribution)
-> L2 (+bucket-conditional log10N) -> L3 (+Jacobi vector rates),
plus each layer added separately to L0. For each layer: solve
out-of-candidate component weights matching candidate pi=0.5 moments,
exhaustive subset search for minimal component count at max residual
<=2 SE (n=1600 scale), validation-half residuals, and detection by
max standardized distance to candidate segment {pi mu_B+(1-pi) mu_Bp}.
Generation/readout reused from aa-assignment-calibration-bucket.
results.json deterministic; timings in timings.json.
"""
from __future__ import annotations

import bisect
import hashlib
import itertools
import json
import math
import multiprocessing as mp
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear
from scipy.stats import norm

HERE = Path(__file__).parent
B1 = 2000
DIGITS = 13
N_EVAL = 1600
REPS = 200
TOL_SE = 2.0
# pool -> (sign, alpha, n, seed)
POOLS = {
    "B": (+1, 0.0, 6000, 20262400),
    "Bp": (+1, -1.0, 6000, 20262401),
}
for i, a in enumerate([-2.0, -1.5, -0.5, 0.5, 1.0, 1.5, 2.0]):
    POOLS[f"Pp_a{a:+.1f}"] = (+1, a, 3000, 20262410 + i)
for i, a in enumerate([-2.0, -1.0, 0.0, 0.5, 1.0]):
    POOLS[f"Pm_a{a:+.1f}"] = (-1, a, 3000, 20262420 + i)
COMPONENTS = [g for g in POOLS if g not in ("B", "Bp")]
assert len(COMPONENTS) == 12
BUCKETS = ["3", "4", "5", "6", "7", "8", ">=9"]
STEP_BINS = [(1, 10), (11, 25), (26, 50), (51, 100), (101, 200),
             (201, 303), (None, None)]
JACOBI_A = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
SEED_REP_BASE = 20262500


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


_CUM_CACHE: dict = {}


def choose_factor(rng: random.Random, alpha: float) -> int:
    if alpha == 0.0:
        return rng.choice(SMALL)
    if alpha not in _CUM_CACHE:
        cum, acc = [], 0.0
        for r in SMALL:
            acc += r ** alpha
            cum.append(acc)
        _CUM_CACHE[alpha] = (cum, acc)
    cum, total = _CUM_CACHE[alpha]
    return SMALL[bisect.bisect_left(cum, rng.random() * total)]


def choose_factor_allowed(rng, alpha, exps, m, hi):
    allowed = [r for r in SMALL
               if r ** (exps.get(r, 0) + 1) <= B1 and m * r < hi]
    weights = [r ** alpha for r in allowed]
    x = rng.random() * sum(weights)
    acc = 0.0
    for r, wgt in zip(allowed, weights):
        acc += wgt
        if x <= acc:
            return r
    return allowed[-1]


def smooth_prime(rng: random.Random, sign: int, alpha: float):
    lo, hi = 10 ** (DIGITS - 1), 10 ** DIGITS
    while True:
        m, exps = 2, {2: 1}
        while m < lo:
            if alpha >= 1.5:
                r = choose_factor_allowed(rng, alpha, exps, m, hi)
                e = exps.get(r, 0) + 1
            else:
                r = choose_factor(rng, alpha)
                e = exps.get(r, 0) + 1
                if r ** e > B1:
                    continue
                if m * r >= hi:
                    continue
            m *= r
            exps[r] = e
        p = m - sign
        if lo <= p < hi and is_probable_prime(p, rng):
            return p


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


def readout_pp1(N: int, P: int):
    V = P % N
    for i, (_r, q) in enumerate(AXES, 1):
        V = lucas_V(q, V, N)
        g = math.gcd(V - 2, N)
        if g > 1:
            return i, g
    return None, 1


def p_bucket(P: int) -> str:
    return str(P) if P <= 8 else ">=9"


def gen_item(rng, gen, sign, alpha):
    p = smooth_prime(rng, sign, alpha)
    q = random_prime(DIGITS, rng)
    while q == p:
        q = random_prime(DIGITS, rng)
    N = p * q
    P = first_P(N)
    step, g = readout_pp1(N, P)
    return {
        "gen": gen, "alpha": alpha, "p": str(p), "q": str(q),
        "y": 1 if jacobi(P * P - 4, p) == -1 else 0,
        "N": str(N), "P": P, "bucket": p_bucket(P),
        "log10_N": math.log10(N),
        "pp1_response": int(g > 1), "pp1_step": step,
        "jacobi_vec": [jacobi(a, N) for a in JACOBI_A],
    }


def _gen_pool_star(args):
    gen, sign, alpha, n, seed = args
    rng = random.Random(seed)
    return gen, [gen_item(rng, gen, sign, alpha) for _ in range(n)]


# ---------- feature vector (all layers, fixed order) ----------
def feature_names():
    names = ["E_R", "E_L"]
    names += [f"freq_{b}" for b in BUCKETS]
    names += [f"jointR_{b}" for b in BUCKETS]
    names += [f"step_{lo}-{hi}" if lo else "step_none"
              for lo, hi in STEP_BINS]
    names += [f"condL_{b}" for b in BUCKETS]
    names += [f"jac_{a}" for a in JACOBI_A]
    return names


NAMES = feature_names()
IDX = {n: i for i, n in enumerate(NAMES)}
L0 = list(range(0, 16))
STEP = list(range(16, 23))
CONDL = list(range(23, 30))
JAC = list(range(30, 40))
LAYERS = {
    "L0": L0,
    "L1_L0+step": L0 + STEP,
    "L2_L1+condL": L0 + STEP + CONDL,
    "L3_L2+jacobi": L0 + STEP + CONDL + JAC,
    "L0+condL": L0 + CONDL,
    "L0+jacobi": L0 + JAC,
}


def feature_matrix(rows) -> np.ndarray:
    n = len(rows)
    F = np.zeros((n, len(NAMES)))
    for i, r in enumerate(rows):
        R, L = r["pp1_response"], r["log10_N"]
        bi = BUCKETS.index(r["bucket"])
        F[i, 0] = R
        F[i, 1] = L
        F[i, 2 + bi] = 1.0
        F[i, 9 + bi] = R
        t = r["pp1_step"]
        for si, (lo, hi) in enumerate(STEP_BINS):
            if lo is None:
                F[i, 16 + si] = 1.0 if t is None else 0.0
            else:
                F[i, 16 + si] = 1.0 if (t is not None
                                        and lo <= t <= hi) else 0.0
        F[i, 23 + bi] = L - 25.0
        F[i, 30:40] = r["jacobi_vec"]
    return F


def solve_weights(A_se, subset):
    """min ||A_se[:,subset] w||^2, w>=0, sum w=1 (heavy row)."""
    sub = A_se[:, list(subset)]
    a_aug = np.vstack([sub, 1000.0 * np.ones(len(subset))])
    b_aug = np.concatenate([np.zeros(A_se.shape[0]), [1000.0]])
    sol = lsq_linear(a_aug, b_aug, bounds=(0, np.inf), method="bvls")
    w = sol.x
    if w.sum() <= 0:
        w = np.ones(len(subset)) / len(subset)
    else:
        w = w / w.sum()
    resid = sub @ w
    return w, resid, float(resid @ resid)


def exact_counts(shares, n):
    raw = {g: s * n for g, s in shares.items()}
    counts = {g: int(math.floor(v)) for g, v in raw.items()}
    rem = n - sum(counts.values())
    order = sorted(shares, key=lambda g: -(raw[g] - counts[g]))
    for g in order[:rem]:
        counts[g] += 1
    return counts


def self_test():
    assert jacobi(5, 11) == 1 and jacobi(5, 13) == -1
    assert len(NAMES) == 40 and len(COMPONENTS) == 12
    rng = random.Random(1)
    draws = Counter(choose_factor(rng, -2.0) for _ in range(20000))
    assert draws[2] > draws[1999] * 100


def main():
    self_test()
    t0 = time.perf_counter()
    jobs = [(g, s, a, n, seed) for g, (s, a, n, seed) in POOLS.items()]
    with mp.Pool(processes=4) as pool:
        generated = pool.map(_gen_pool_star, jobs)
    pools = dict(generated)
    gen_seconds = time.perf_counter() - t0
    print(f"generated {sum(len(v) for v in pools.values())} subjects "
          f"in {gen_seconds:.1f}s", flush=True)

    F_solve, F_val = {}, {}
    for g, rows in pools.items():
        half = len(rows) // 2
        F_solve[g] = feature_matrix(rows[:half])
        F_val[g] = feature_matrix(rows[half:])
    muB_s, muBp_s = F_solve["B"].mean(0), F_solve["Bp"].mean(0)
    target = 0.5 * (muB_s + muBp_s)
    var_mix = (0.5 * (F_solve["B"].var(0, ddof=1)
                      + F_solve["Bp"].var(0, ddof=1))
               + 0.25 * (muB_s - muBp_s) ** 2)
    se = np.sqrt(var_mix / N_EVAL)
    mu_solve = {g: F_solve[g].mean(0) for g in pools}
    mu_val = {g: F_val[g].mean(0) for g in pools}
    cand_val = 0.5 * (mu_val["B"] + mu_val["Bp"])

    results = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "pools": {g: {"sign": s, "alpha": a, "n": n, "seed": seed}
                  for g, (s, a, n, seed) in POOLS.items()},
        "components": COMPONENTS,
        "feature_names": NAMES,
        "target_pi05_solve": target.tolist(),
        "se_n1600": se.tolist(),
        "pool_moments_solve": {g: mu_solve[g].tolist() for g in pools},
        "pool_moments_val": {g: mu_val[g].tolist() for g in pools},
        "layers": {},
        "detection": {},
    }

    seed_counter = SEED_REP_BASE
    for layer, cols_all in LAYERS.items():
        cols = [c for c in cols_all if var_mix[c] > 0]
        m_eff = len(cols)
        A_se = np.column_stack(
            [(mu_solve[g][cols] - target[cols]) / se[cols]
             for g in COMPONENTS])
        # all-component solve
        w_all, resid_all, sse_all = solve_weights(
            A_se, range(len(COMPONENTS)))
        weights_all = {COMPONENTS[i]: float(w_all[i])
                       for i in range(len(COMPONENTS))}
        resid_val_all = ((sum(weights_all[g] * mu_val[g][cols]
                               for g in COMPONENTS) - target[cols])
                         / se[cols])
        # exhaustive minimal-k search, increasing k
        minimal = None
        subsets_checked = 0
        for k in range(1, len(COMPONENTS) + 1):
            best = None
            for subset in itertools.combinations(
                    range(len(COMPONENTS)), k):
                subsets_checked += 1
                w, resid, sse = solve_weights(A_se, subset)
                if np.max(np.abs(resid)) <= TOL_SE:
                    if best is None or sse < best[2]:
                        best = (subset, w, sse, resid)
            if best is not None:
                subset, w, sse, resid = best
                minimal = {
                    "k": k,
                    "components": [COMPONENTS[i] for i in subset],
                    "weights": {COMPONENTS[subset[i]]: float(w[i])
                                for i in range(k)},
                    "max_resid_solve_se": float(np.max(np.abs(resid))),
                    "sse_solve": sse,
                }
                break
        if minimal is not None:
            mw = minimal["weights"]
            resid_val_min = ((sum(mw[g] * mu_val[g][cols] for g in mw)
                              - target[cols]) / se[cols])
            minimal["max_resid_val_se"] = float(
                np.max(np.abs(resid_val_min)))
            minimal["resid_val_se"] = {
                NAMES[cols[i]]: float(resid_val_min[i])
                for i in range(m_eff)}
        resid_cand_val = (cand_val[cols] - target[cols]) / se[cols]
        layer_rec = {
            "nominal_constraints": len(cols_all),
            "effective_constraints": m_eff,
            "moments": [NAMES[c] for c in cols],
            "all_component": {
                "weights": weights_all,
                "active_k_w_gt_1e-3": int(np.sum(w_all > 1e-3)),
                "max_resid_solve_se": float(np.max(np.abs(resid_all))),
                "max_resid_val_se": float(
                    np.max(np.abs(resid_val_all))),
                "resid_solve_se": {NAMES[cols[i]]: float(resid_all[i])
                                   for i in range(m_eff)},
                "resid_val_se": {NAMES[cols[i]]: float(resid_val_all[i])
                                 for i in range(m_eff)},
            },
            "minimal": minimal,
            "subsets_checked": subsets_checked,
            "candidate_val_max_resid_se": float(
                np.max(np.abs(resid_cand_val))),
            "exhausted_solve": minimal is None,
            "exhausted_validation": bool(
                np.max(np.abs(resid_val_all)) > TOL_SE),
        }
        results["layers"][layer] = layer_rec
        print(f"{layer}: nominal={len(cols_all)} eff={m_eff} "
              f"all_active={layer_rec['all_component']['active_k_w_gt_1e-3']} "
              f"maxres_solve={layer_rec['all_component']['max_resid_solve_se']:.2f} "
              f"maxres_val={layer_rec['all_component']['max_resid_val_se']:.2f} "
              f"minimal_k={minimal['k'] if minimal else None} "
              f"min_val={minimal['max_resid_val_se']:.2f}" if minimal
              else f"{layer}: EXHAUSTED solve", flush=True)

        # ---- detection validation ----
        threshold = float(norm.ppf(1 - 0.005 / m_eff))
        pi_grid = np.linspace(0, 1, 1001)
        seg = (pi_grid[:, None] * muB_s[cols][None, :]
               + (1 - pi_grid[:, None]) * muBp_s[cols][None, :])

        def detection(shares, seed0):
            stats = []
            for rep in range(REPS):
                rng = np.random.default_rng(seed0 + rep)
                counts = exact_counts(shares, N_EVAL)
                parts = []
                for g, kk in counts.items():
                    if kk:
                        idx = rng.integers(0, len(F_val[g]), size=kk)
                        parts.append(F_val[g][idx][:, cols])
                sample_mean = np.vstack(parts).mean(0)
                dist = np.max(np.abs(sample_mean[None, :] - seg)
                              / se[cols][None, :], axis=1)
                stats.append(float(dist.min()))
            arr = np.array(stats)
            return {"reps": REPS, "threshold": threshold,
                    "detection_rate": float(np.mean(arr > threshold)),
                    "mean_stat": float(arr.mean()),
                    "sd_stat": float(arr.std(ddof=1)),
                    "stats": stats}

        det = {}
        for name, shares in [
                ("candidate_pi0", {"Bp": 1.0}),
                ("candidate_pi0.5", {"B": 0.5, "Bp": 0.5}),
                ("candidate_pi1", {"B": 1.0}),
                ("all_component_gamma1",
                 {g: w for g, w in weights_all.items() if w > 0})]:
            det[name] = detection(shares, seed_counter)
            seed_counter += 100000
        if minimal is not None:
            det["minimal_k_gamma1"] = detection(
                minimal["weights"], seed_counter)
            seed_counter += 100000
        fp_max = max(det[f"candidate_pi{pi}"]["detection_rate"]
                     for pi in ("0", "0.5", "1"))
        det["fp_max"] = fp_max
        results["detection"][layer] = det
        print(f"  detection thr={threshold:.2f} fp_max={fp_max:.3f} "
              f"all={det['all_component_gamma1']['detection_rate']:.3f} "
              + (f"min={det['minimal_k_gamma1']['detection_rate']:.3f}"
                 if minimal else ""), flush=True)

    out = HERE / "results.json"
    out.write_text(json.dumps(results, indent=1))
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    (HERE / "timings.json").write_text(json.dumps(
        {"generation_seconds": gen_seconds,
         "total_seconds": time.perf_counter() - t0}, indent=1))
    print(f"results.json sha256={sha}")


if __name__ == "__main__":
    main()
