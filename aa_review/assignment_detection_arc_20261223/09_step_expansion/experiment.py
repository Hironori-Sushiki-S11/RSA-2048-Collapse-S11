"""Step-layer component-family expansion.

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Stages E0 (previous 12 components, replication gate vs previous
results.json moments) -> E1 (alpha grid 0.25) -> E2 (smoothness
caps 500/8000) -> E3 (structure on q side / both sides), cumulative,
components only outside candidate set. Layers L1 (L0+step, primary),
L3 (all, secondary), L1b (L1+bucket3 x step joint, descriptive).
Step = readout axis sweep order position, not physical time.
Generation/readout reused from aa-assignment-projection-layers;
cap=2000 p-planted path identical so E0/candidate pools reproduce.
"""
from __future__ import annotations

import bisect
import hashlib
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
PREV_RESULTS = (HERE.parent / "aa-assignment-projection-layers"
                / "results.json")
B1 = 2000
DIGITS = 13
N_EVAL = 1600
REPS = 200
TOL_SE = 2.0
BUCKETS = ["3", "4", "5", "6", "7", "8", ">=9"]
STEP_BINS = [(1, 10), (11, 25), (26, 50), (51, 100), (101, 200),
             (201, 303), (None, None)]
JACOBI_A = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
SEED_REP_BASE = 20263300

# pool spec: dict(kind, sign, alpha, cap, alpha_q, n, seed, stage)
POOLS: dict[str, dict] = {}


def add(name, stage, n, seed, kind="p", sign=+1, alpha=0.0,
        cap=2000, alpha_q=None):
    POOLS[name] = dict(stage=stage, n=n, seed=seed, kind=kind,
                       sign=sign, alpha=alpha, cap=cap,
                       alpha_q=alpha_q)


add("B", "cand", 6000, 20262400, alpha=0.0)
add("Bp", "cand", 6000, 20262401, alpha=-1.0)
for i, a in enumerate([-2.0, -1.5, -0.5, 0.5, 1.0, 1.5, 2.0]):
    add(f"Pp_a{a:+.2f}", "E0", 3000, 20262410 + i, alpha=a)
for i, a in enumerate([-2.0, -1.0, 0.0, 0.5, 1.0]):
    add(f"Pm_a{a:+.2f}", "E0", 3000, 20262420 + i, sign=-1, alpha=a)
# E1 finer alpha grid (new pools only)
_e1 = []
for a in [-1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75]:
    _e1.append((f"Pp_a{a:+.2f}", +1, a))
for a in [-1.75, -1.5, -1.25, -0.75, -0.5, -0.25, 0.25, 0.75]:
    _e1.append((f"Pm_a{a:+.2f}", -1, a))
for i, (name, s, a) in enumerate(_e1):
    add(name, "E1", 2400, 20263000 + i, sign=s, alpha=a)
# E2 smoothness caps
_i = 0
for cap in (500, 8000):
    for s, sname in ((+1, "Pp"), (-1, "Pm")):
        for a in (-1.5, 0.5, 1.5):
            add(f"{sname}_a{a:+.2f}_cap{cap}", "E2", 2400,
                20263100 + _i, sign=s, alpha=a, cap=cap)
            _i += 1
# E3 structure location
for i, a in enumerate([-1.5, 0.0, 1.5]):
    add(f"Qp_a{a:+.2f}", "E3", 2400, 20263200 + i, kind="q", alpha=a)
for i, (ap, aq) in enumerate([(-1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)]):
    add(f"Both_p{ap:+.2f}_q{aq:+.2f}", "E3", 2400, 20263203 + i,
        kind="both", alpha=ap, alpha_q=aq)

STAGES = ["E0", "E1", "E2", "E3"]


def stage_components(stage):
    upto = STAGES[:STAGES.index(stage) + 1]
    return [g for g, sp in POOLS.items() if sp["stage"] in upto]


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
PRIMES_CAP = {c: primes_upto(c) for c in (500, 2000, 8000)}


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


def choose_factor(rng: random.Random, alpha: float, cap: int = 2000):
    primes = PRIMES_CAP[cap]
    if alpha == 0.0:
        return rng.choice(primes)
    key = (alpha, cap)
    if key not in _CUM_CACHE:
        cum, acc = [], 0.0
        for r in primes:
            acc += r ** alpha
            cum.append(acc)
        _CUM_CACHE[key] = (cum, acc)
    cum, total = _CUM_CACHE[key]
    return primes[bisect.bisect_left(cum, rng.random() * total)]


def choose_factor_allowed(rng, alpha, exps, m, hi, cap=2000):
    allowed = [r for r in PRIMES_CAP[cap]
               if r ** (exps.get(r, 0) + 1) <= cap and m * r < hi]
    weights = [r ** alpha for r in allowed]
    x = rng.random() * sum(weights)
    acc = 0.0
    for r, wgt in zip(allowed, weights):
        acc += wgt
        if x <= acc:
            return r
    return allowed[-1]


def smooth_prime(rng: random.Random, sign: int, alpha: float,
                 cap: int = 2000, legacy: bool = True):
    lo, hi = 10 ** (DIGITS - 1), 10 ** DIGITS
    while True:
        m, exps = 2, {2: 1}
        trapped = False
        while m < lo:
            if not legacy:
                # conditional sampling from allowed set (same
                # distribution as rejection); restart if trapped
                allowed = [r for r in PRIMES_CAP[cap]
                           if r ** (exps.get(r, 0) + 1) <= cap
                           and m * r < hi]
                if not allowed:
                    trapped = True
                    break
                weights = [r ** alpha for r in allowed]
                x = rng.random() * sum(weights)
                acc = 0.0
                r = allowed[-1]
                for rr, wgt in zip(allowed, weights):
                    acc += wgt
                    if x <= acc:
                        r = rr
                        break
                e = exps.get(r, 0) + 1
            elif alpha >= 1.5:
                r = choose_factor_allowed(rng, alpha, exps, m, hi, cap)
                e = exps.get(r, 0) + 1
            else:
                r = choose_factor(rng, alpha, cap)
                e = exps.get(r, 0) + 1
                if r ** e > cap:
                    continue
                if m * r >= hi:
                    continue
            m *= r
            exps[r] = e
        if trapped:
            continue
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


def gen_item(rng, gen, spec):
    kind = spec["kind"]
    if kind == "p":
        p = smooth_prime(rng, spec["sign"], spec["alpha"], spec["cap"], legacy=spec["stage"] in ("cand", "E0"))
        q = random_prime(DIGITS, rng)
        while q == p:
            q = random_prime(DIGITS, rng)
    elif kind == "q":
        p = random_prime(DIGITS, rng)
        q = smooth_prime(rng, +1, spec["alpha"], spec["cap"], legacy=False)
        while q == p:
            q = smooth_prime(rng, +1, spec["alpha"], spec["cap"], legacy=False)
    else:  # both
        p = smooth_prime(rng, +1, spec["alpha"], spec["cap"], legacy=False)
        q = smooth_prime(rng, +1, spec["alpha_q"], spec["cap"], legacy=False)
        while q == p:
            q = smooth_prime(rng, +1, spec["alpha_q"], spec["cap"], legacy=False)
    N = p * q
    P = first_P(N)
    step, g = readout_pp1(N, P)
    return {
        "gen": gen, "p": str(p), "q": str(q),
        "y": 1 if jacobi(P * P - 4, p) == -1 else 0,
        "N": str(N), "P": P, "bucket": p_bucket(P),
        "log10_N": math.log10(N),
        "pp1_response": int(g > 1), "pp1_step": step,
        "jacobi_vec": [jacobi(a, N) for a in JACOBI_A],
    }


def _gen_pool_star(args):
    gen, spec = args
    rng = random.Random(spec["seed"])
    return gen, [gen_item(rng, gen, spec) for _ in range(spec["n"])]


# ---------- features: previous 40 + bucket3 x step 21 ----------
def feature_names():
    names = ["E_R", "E_L"]
    names += [f"freq_{b}" for b in BUCKETS]
    names += [f"jointR_{b}" for b in BUCKETS]
    names += [f"step_{lo}-{hi}" if lo else "step_none"
              for lo, hi in STEP_BINS]
    names += [f"condL_{b}" for b in BUCKETS]
    names += [f"jac_{a}" for a in JACOBI_A]
    names += [f"b3step_{b3}_{lo}-{hi}" if lo else f"b3step_{b3}_none"
              for b3 in ("3", "4", ">=5") for lo, hi in STEP_BINS]
    return names


NAMES = feature_names()
L0 = list(range(0, 16))
STEP = list(range(16, 23))
CONDL = list(range(23, 30))
JAC = list(range(30, 40))
B3STEP = list(range(40, 61))
LAYERS = {
    "L1_L0+step": L0 + STEP,
    "L3_all": L0 + STEP + CONDL + JAC,
    "L1b_L1+b3step": L0 + STEP + B3STEP,
}


def step_bin(t):
    for si, (lo, hi) in enumerate(STEP_BINS):
        if lo is None:
            if t is None:
                return si
        elif t is not None and lo <= t <= hi:
            return si
    raise ValueError(t)


def feature_matrix(rows) -> np.ndarray:
    n = len(rows)
    F = np.zeros((n, len(NAMES)))
    for i, r in enumerate(rows):
        R, L = r["pp1_response"], r["log10_N"]
        bi = BUCKETS.index(r["bucket"])
        si = step_bin(r["pp1_step"])
        F[i, 0] = R
        F[i, 1] = L
        F[i, 2 + bi] = 1.0
        F[i, 9 + bi] = R
        F[i, 16 + si] = 1.0
        F[i, 23 + bi] = L - 25.0
        F[i, 30:40] = r["jacobi_vec"]
        b3 = 0 if r["P"] == 3 else (1 if r["P"] == 4 else 2)
        F[i, 40 + b3 * 7 + si] = 1.0
    return F


def solve_weights(A_se, subset):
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


def greedy_minimal(A_se, n_comp):
    """Forward selection by max|resid| (tie SSE), then swap polish.
    Returns (trajectory, subset, weights, resid) where trajectory
    lists (k, max_resid_solve) at each greedy step until tolerance
    met or components exhausted."""
    subset: list[int] = []
    trajectory = []
    best_w = best_resid = None
    while len(subset) < n_comp:
        cand_best = None
        for c in range(n_comp):
            if c in subset:
                continue
            trial = subset + [c]
            w, resid, sse = solve_weights(A_se, trial)
            score = (float(np.max(np.abs(resid))), sse)
            if cand_best is None or score < cand_best[0]:
                cand_best = (score, c, w, resid)
        _, c, best_w, best_resid = cand_best
        subset.append(c)
        trajectory.append(
            {"k": len(subset),
             "max_resid_solve_se": float(np.max(np.abs(best_resid)))})
        if trajectory[-1]["max_resid_solve_se"] <= TOL_SE:
            break
    # swap polish at fixed k (only if tolerance met or k<n_comp)
    improved = True
    rounds = 0
    cur_score = float(np.max(np.abs(best_resid)))
    while improved and rounds < 10 and len(subset) < n_comp:
        improved = False
        rounds += 1
        for i in range(len(subset)):
            for c in range(n_comp):
                if c in subset:
                    continue
                trial = subset.copy()
                trial[i] = c
                w, resid, sse = solve_weights(A_se, trial)
                score = float(np.max(np.abs(resid)))
                if score < cur_score - 1e-9:
                    subset, best_w, best_resid = trial, w, resid
                    cur_score = score
                    improved = True
    return trajectory, subset, best_w, best_resid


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
    assert len(NAMES) == 61
    assert len(stage_components("E0")) == 12
    assert len(stage_components("E3")) == 46
    rng = random.Random(1)
    draws = Counter(choose_factor(rng, -2.0) for _ in range(20000))
    assert draws[2] > draws[1999] * 100


def main():
    self_test()
    t0 = time.perf_counter()
    jobs = [(g, sp) for g, sp in POOLS.items()]
    pools = {}
    with mp.Pool(processes=4) as pool:
        for gen, rows in pool.imap_unordered(_gen_pool_star, jobs):
            pools[gen] = rows
            print(f"pool {gen} done ({len(pools)}/{len(jobs)})",
                  flush=True)
    gen_seconds = time.perf_counter() - t0
    print(f"generated {sum(len(v) for v in pools.values())} subjects "
          f"in {gen_seconds:.1f}s", flush=True)

    F_solve, F_val = {}, {}
    for g, rows in pools.items():
        half = len(rows) // 2
        F_solve[g] = feature_matrix(rows[:half])
        F_val[g] = feature_matrix(rows[half:])
    mu_solve = {g: F_solve[g].mean(0) for g in pools}
    mu_val = {g: F_val[g].mean(0) for g in pools}

    # replication gate vs previous experiment moments (first 40 feats)
    prev = json.loads(PREV_RESULTS.read_text())
    prev_names = {"B": "B", "Bp": "Bp"}
    for g in stage_components("E0"):
        # previous names: Pp_a-2.0 style
        sign, alpha = POOLS[g]["sign"], POOLS[g]["alpha"]
        prev_names[g] = f"{'Pp' if sign > 0 else 'Pm'}_a{alpha:+.1f}"
    gate_max_diff = 0.0
    for g, pg in prev_names.items():
        for half, mu in (("solve", mu_solve), ("val", mu_val)):
            prev_mu = np.array(
                prev[f"pool_moments_{half}"][pg][:40])
            diff = float(np.max(np.abs(mu[g][:40] - prev_mu)))
            gate_max_diff = max(gate_max_diff, diff)
    print(f"replication gate max moment diff = {gate_max_diff:.3e}",
          flush=True)
    assert gate_max_diff < 1e-9, "E0/candidate pools did not reproduce"

    muB_s, muBp_s = mu_solve["B"], mu_solve["Bp"]
    target = 0.5 * (muB_s + muBp_s)
    var_mix = (0.5 * (F_solve["B"].var(0, ddof=1)
                      + F_solve["Bp"].var(0, ddof=1))
               + 0.25 * (muB_s - muBp_s) ** 2)
    se = np.sqrt(var_mix / N_EVAL)
    cand_val = 0.5 * (mu_val["B"] + mu_val["Bp"])

    results = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "pools": POOLS,
        "feature_names": NAMES,
        "replication_gate_max_moment_diff": gate_max_diff,
        "target_pi05_solve": target.tolist(),
        "se_n1600": se.tolist(),
        "pool_moments_solve": {g: mu_solve[g].tolist() for g in pools},
        "pool_moments_val": {g: mu_val[g].tolist() for g in pools},
        "stages": {},
        "detection": {},
    }

    for stage in STAGES:
        comps = stage_components(stage)
        results["stages"][stage] = {"components": comps, "layers": {}}
        for layer, cols_all in LAYERS.items():
            cols = [c for c in cols_all if var_mix[c] > 0]
            m_eff = len(cols)
            A_se = np.column_stack(
                [(mu_solve[g][cols] - target[cols]) / se[cols]
                 for g in comps])
            w_all, resid_all, _ = solve_weights(
                A_se, range(len(comps)))
            weights_all = {comps[i]: float(w_all[i])
                           for i in range(len(comps))}
            resid_val_all = ((sum(weights_all[g] * mu_val[g][cols]
                                   for g in comps) - target[cols])
                             / se[cols])
            traj, subset, w_g, resid_g = greedy_minimal(
                A_se, len(comps))
            greedy_weights = {comps[subset[i]]: float(w_g[i])
                              for i in range(len(subset))}
            resid_val_g = ((sum(greedy_weights[g] * mu_val[g][cols]
                                 for g in greedy_weights)
                            - target[cols]) / se[cols])
            binding = NAMES[cols[int(np.argmax(np.abs(resid_val_all)))]]
            rec = {
                "nominal_constraints": len(cols_all),
                "effective_constraints": m_eff,
                "moments": [NAMES[c] for c in cols],
                "n_components": len(comps),
                "all_component": {
                    "weights": weights_all,
                    "active_k_w_gt_1e-3": int(np.sum(w_all > 1e-3)),
                    "max_resid_solve_se": float(
                        np.max(np.abs(resid_all))),
                    "max_resid_val_se": float(
                        np.max(np.abs(resid_val_all))),
                    "binding_moment_val": binding,
                    "resid_solve_se": {
                        NAMES[cols[i]]: float(resid_all[i])
                        for i in range(m_eff)},
                    "resid_val_se": {
                        NAMES[cols[i]]: float(resid_val_all[i])
                        for i in range(m_eff)},
                },
                "greedy": {
                    "trajectory": traj,
                    "k": len(subset),
                    "reached_tol_solve": bool(
                        np.max(np.abs(resid_g)) <= TOL_SE),
                    "components": [comps[i] for i in subset],
                    "weights": greedy_weights,
                    "max_resid_solve_se": float(
                        np.max(np.abs(resid_g))),
                    "max_resid_val_se": float(
                        np.max(np.abs(resid_val_g))),
                },
                "candidate_val_max_resid_se": float(np.max(np.abs(
                    (cand_val[cols] - target[cols]) / se[cols]))),
            }
            results["stages"][stage]["layers"][layer] = rec
            print(f"{stage} {layer}: eff={m_eff} comps={len(comps)} "
                  f"active={rec['all_component']['active_k_w_gt_1e-3']} "
                  f"maxres solve/val="
                  f"{rec['all_component']['max_resid_solve_se']:.2f}/"
                  f"{rec['all_component']['max_resid_val_se']:.2f} "
                  f"binding={binding} greedy_k={len(subset)} "
                  f"greedy_val={rec['greedy']['max_resid_val_se']:.2f}",
                  flush=True)

    # detection: first stage matching L1 on validation, else E3;
    # L1 layer, gamma=1, candidate FP (previous statistic/threshold)
    layer = "L1_L0+step"
    cols = [c for c in LAYERS[layer] if var_mix[c] > 0]
    m_eff = len(cols)
    chosen = None
    for stage in STAGES:
        rec = results["stages"][stage]["layers"][layer]
        if rec["all_component"]["max_resid_val_se"] <= TOL_SE:
            chosen = stage
            break
    det_stage = chosen or "E3"
    weights = results["stages"][det_stage]["layers"][layer][
        "all_component"]["weights"]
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
                "sd_stat": float(arr.std(ddof=1)), "stats": stats}

    det = {"stage": det_stage, "matched_L1_validation": chosen}
    seed_counter = SEED_REP_BASE
    for name, shares in [
            ("candidate_pi0", {"Bp": 1.0}),
            ("candidate_pi0.5", {"B": 0.5, "Bp": 0.5}),
            ("candidate_pi1", {"B": 1.0}),
            ("mixture_gamma1",
             {g: w for g, w in weights.items() if w > 0})]:
        det[name] = detection(shares, seed_counter)
        seed_counter += 100000
    det["fp_max"] = max(det[f"candidate_pi{pi}"]["detection_rate"]
                        for pi in ("0", "0.5", "1"))
    results["detection"][layer] = det
    print(f"detection stage={det_stage} thr={threshold:.2f} "
          f"fp_max={det['fp_max']:.3f} "
          f"mixture={det['mixture_gamma1']['detection_rate']:.3f}",
          flush=True)

    out = HERE / "results.json"
    out.write_text(json.dumps(results, indent=1))
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    (HERE / "timings.json").write_text(json.dumps(
        {"generation_seconds": gen_seconds,
         "total_seconds": time.perf_counter() - t0}, indent=1))
    print(f"results.json sha256={sha}")


if __name__ == "__main__":
    main()
