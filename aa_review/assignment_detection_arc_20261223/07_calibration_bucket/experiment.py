"""Calibration-error-inclusive SE + bucket-matching contaminant.

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Part A: delta-method total variance for delta = pi_resp - pi_mag
  (sampling variance + calibration variance), validated unconditionally
  (bootstrap calibration + sample), split design, and conditional.
Part B: contaminant from out-of-candidate components only, weights solved
  to match candidate pi=0.5 moments (E[R], E[L], bucket frequencies,
  bucket joint response moments), validated on held-out halves.
Generation / readout code reused from
~/workspace/proactivity/segment-contaminant-bucket-20261222/experiment.py.
Estimators use ONLY B/Bp calibration-half moments.
results.json deterministic; timings in timings.json.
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

HERE = Path(__file__).parent
B1 = 2000
DIGITS = 13
NS = [400, 1600]
Z_THRESHOLD = 2.58
BUCKET_MAX_THRESHOLD = 3.29
USE_BUCKETS = ["3", "4", "5", "6", ">=9"]
# pool -> (sign, alpha, n, seed); sign +1: p+1 planted; -1: p-1 planted.
POOLS = {
    "B": (+1, 0.0, 8000, 20262200),
    "Bp": (+1, -1.0, 8000, 20262201),
    "Bpp": (+1, 1.0, 4000, 20262202),
    "A": (-1, 0.0, 4000, 20262203),
    "Am2": (+1, -2.0, 4000, 20262204),
    "Am15": (+1, -1.5, 4000, 20262205),
    "Ap05": (+1, 0.5, 4000, 20262206),
    "Ap15": (+1, 1.5, 4000, 20262207),
    "Ap2": (+1, 2.0, 4000, 20262208),
    "A_m1": (-1, -1.0, 4000, 20262209),
    "A_p1": (-1, 1.0, 4000, 20262210),
}
COMPONENTS = ["Am2", "Am15", "Ap05", "Bpp", "Ap15", "Ap2",
              "A", "A_m1", "A_p1"]
SEED_REP_BASE = 20262300
REPS_A1 = 1000
REPS_A2 = 500
REPS_B = 200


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
JACOBI_A = primes_upto(50)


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


def choose_factor_allowed(rng: random.Random, alpha: float,
                          exps: dict, m: int, hi: int) -> int:
    """Draw r with prob ~ r^alpha conditional on admissibility
    (r^(e+1) <= B1 and m*r < hi). Identical distribution to the
    rejection loop in smooth_prime; used for alpha >= 1.5 where
    rejection is extremely slow (protocol addendum, pre-results)."""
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
        p = m - sign  # sign +1: p+1=m ; sign -1: p-1=m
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


def p_bucket(P: int) -> str:
    return str(P) if P <= 8 else ">=9"


BUCKETS = ["3", "4", "5", "6", "7", "8", ">=9"]


def gen_item(rng: random.Random, gen: str, sign: int, alpha: float,
             timings: list) -> dict:
    p, _exps = smooth_prime(rng, sign, alpha)
    q = random_prime(DIGITS, rng)
    while q == p:
        q = random_prime(DIGITS, rng)
    N = p * q
    P = first_P(N)
    sign_p = jacobi(P * P - 4, p)
    assert sign_p * jacobi(P * P - 4, q) == -1
    res = readout_pp1(N, P)
    timings.append(res["seconds"])
    return {
        "gen": gen, "alpha": alpha,
        # evaluation-only truth
        "p": str(p), "q": str(q), "y": 1 if sign_p == -1 else 0,
        "jacobi5_p": jacobi(5, p), "jacobi12_p": jacobi(12, p),
        "pp1_step": res["step"],
        # N-only observables
        "N": str(N), "P": P, "bucket": p_bucket(P),
        "log10_N": math.log10(N),
        "pp1_response": int(res["gcd"] > 1),
        "jacobi_vec": [jacobi(a, N) for a in JACOBI_A],
    }


def gen_pool(gen: str, sign: int, alpha: float, n: int, seed: int,
             timings: list) -> list:
    rng = random.Random(seed)
    return [gen_item(rng, gen, sign, alpha, timings) for _ in range(n)]


# ---------- moments ----------
def moments(rows: list) -> dict:
    n = len(rows)
    resp = np.array([r["pp1_response"] for r in rows], dtype=float)
    logn = np.array([r["log10_N"] for r in rows], dtype=float)
    out = {
        "n": n,
        "pp1_response_rate": float(resp.mean()),
        "mean_log10_N": float(logn.mean()),
        "var_log10_N": float(logn.var(ddof=1)),
        "cov_resp_log10": float(np.cov(resp, logn, ddof=1)[0, 1]),
        "label_rate": sum(r["y"] for r in rows) / n,
        "jacobi5_p_minus1_rate":
            sum(1 for r in rows if r["jacobi5_p"] == -1) / n,
        "jacobi12_p_minus1_rate":
            sum(1 for r in rows if r["jacobi12_p"] == -1) / n,
        "bucket_freq": {b: sum(1 for r in rows if r["bucket"] == b) / n
                        for b in BUCKETS},
        "bucket_label_rate": {},
        "bucket_response_rate": {},
        "jacobi_minus1_rate": [
            sum(1 for r in rows if r["jacobi_vec"][i] == -1) / n
            for i in range(len(JACOBI_A))],
    }
    for b in BUCKETS:
        sel = [r for r in rows if r["bucket"] == b]
        out["bucket_label_rate"][b] = (
            sum(r["y"] for r in sel) / len(sel)) if sel else 0.5
        out["bucket_response_rate"][b] = (
            sum(r["pp1_response"] for r in sel) / len(sel)) if sel else 0.0
    return out


def implied(resp_rate: float, mean_logn: float, cal: dict):
    drho = cal["B"]["pp1_response_rate"] - cal["Bp"]["pp1_response_rate"]
    dmu = cal["B"]["mean_log10_N"] - cal["Bp"]["mean_log10_N"]
    pi_resp = (resp_rate - cal["Bp"]["pp1_response_rate"]) / drho
    pi_mag = (mean_logn - cal["Bp"]["mean_log10_N"]) / dmu
    return pi_resp, pi_mag


def exact_counts(shares: dict, n: int) -> dict:
    """Largest-remainder rounding, tie break by dict order (protocol)."""
    raw = {g: s * n for g, s in shares.items()}
    counts = {g: int(math.floor(v)) for g, v in raw.items()}
    rem = n - sum(counts.values())
    order = sorted(shares, key=lambda g: -(raw[g] - counts[g]))
    for g in order[:rem]:
        counts[g] += 1
    return counts


def auc(pos: list, neg: list) -> float:
    wins = 0.0
    neg_sorted = sorted(neg)
    import bisect as _b
    for x in pos:
        lo = _b.bisect_left(neg_sorted, x)
        hi = _b.bisect_right(neg_sorted, x)
        wins += lo + 0.5 * (hi - lo)
    return wins / (len(pos) * len(neg))


def self_test() -> None:
    assert jacobi(5, 11) == 1 and jacobi(5, 13) == -1
    rng = random.Random(1)
    draws = Counter(choose_factor(rng, -2.0) for _ in range(20000))
    assert draws[2] > draws[1999] * 100
    rng = random.Random(2)
    draws = Counter(choose_factor(rng, 2.0) for _ in range(20000))
    assert draws[1999] > draws[2] * 100
    assert exact_counts({"a": 0.5, "b": 0.5}, 401) == {"a": 201, "b": 200}





# ---------- arrays / delta statistics ----------
def pool_arrays(rows: list) -> dict:
    return {
        "R": np.array([r["pp1_response"] for r in rows], dtype=float),
        "L": np.array([r["log10_N"] for r in rows], dtype=float),
        "bucket7": np.array([BUCKETS.index(r["bucket"]) for r in rows],
                            dtype=int),
        "bucket_use": np.array(
            [USE_BUCKETS.index(r["bucket"]) if r["bucket"] in USE_BUCKETS
             else -1 for r in rows], dtype=int),
    }


def cov_matrix(arr: dict, n_cal: int) -> np.ndarray:
    """Covariance of (mean R, mean L) plug-in: sample cov / n_cal."""
    return np.cov(arr["R"], arr["L"], ddof=1) / n_cal


def delta_stats(rbar, lbar, var_r, var_l, cov_rl, n, theta,
                sigma_b, sigma_bp) -> dict:
    r_b, r_bp, mu_b, mu_bp = theta
    dr, dm = r_b - r_bp, mu_b - mu_bp
    a = (rbar - r_bp) / dr
    b = (lbar - mu_bp) / dm
    delta = a - b
    var_samp = (var_r / dr ** 2 + var_l / dm ** 2
                - 2 * cov_rl / (dr * dm)) / n
    g_b = np.array([-a / dr, b / dm])
    g_bp = np.array([(a - 1) / dr, (1 - b) / dm])
    var_cal = float(g_b @ sigma_b @ g_b + g_bp @ sigma_bp @ g_bp)
    se_old = math.sqrt(max(var_samp, 0.0))
    se_new = math.sqrt(max(var_samp + var_cal, 0.0))
    return {
        "pi_resp": a, "pi_mag": b, "delta": delta,
        "var_samp": var_samp, "var_cal": var_cal,
        "se_old": se_old, "se_new": se_new,
        "se_cal": math.sqrt(max(var_cal, 0.0)),
        "z_old": delta / se_old if se_old > 0 else 0.0,
        "z_new": delta / se_new if se_new > 0 else 0.0,
    }


def draw_sample(shares: dict, arrays: dict, n: int, rng) -> dict:
    counts = exact_counts(shares, n)
    resp_parts, logn_parts, bucket_parts = [], [], []
    for g, k in counts.items():
        if k == 0:
            continue
        arr = arrays[g]
        idx = rng.integers(0, len(arr["R"]), size=k)
        resp_parts.append(arr["R"][idx])
        logn_parts.append(arr["L"][idx])
        bucket_parts.append(arr["bucket_use"][idx])
    resp = np.concatenate(resp_parts)
    logn = np.concatenate(logn_parts)
    bucket = np.concatenate(bucket_parts)
    return {"resp": resp, "logn": logn, "bucket_use": bucket,
            "counts": counts}


def sample_moments(s: dict):
    resp, logn = s["resp"], s["logn"]
    return (float(resp.mean()), float(logn.mean()),
            float(resp.var(ddof=1)), float(logn.var(ddof=1)),
            float(np.cov(resp, logn, ddof=1)[0, 1]))


def bootstrap_theta(arrays: dict, n_cal: int, rng):
    out = []
    for g in ("B", "Bp"):
        arr = arrays[g]
        idx = rng.integers(0, len(arr["R"]), size=n_cal)
        out.append((float(arr["R"][idx].mean()),
                    float(arr["L"][idx].mean())))
    (r_b, mu_b), (r_bp, mu_bp) = out
    return (r_b, r_bp, mu_b, mu_bp)


def summarize_z(reps: list) -> dict:
    def arr(key):
        return np.array([r[key] for r in reps], dtype=float)
    out = {"reps": len(reps)}
    for key in ("delta", "z_old", "z_new", "se_old", "se_new", "se_cal",
                "pi_resp", "pi_mag"):
        v = arr(key)
        out[f"mean_{key}"] = float(v.mean())
        out[f"sd_{key}"] = float(v.std(ddof=1))
    out["rate_abs_z_old_gt"] = float(
        np.mean(np.abs(arr("z_old")) > Z_THRESHOLD))
    out["rate_abs_z_new_gt"] = float(
        np.mean(np.abs(arr("z_new")) > Z_THRESHOLD))
    return out


def bucket_pred(cal: dict, pi_bucket: float, b: str) -> float:
    f_b = cal["B"]["bucket_freq"][b]
    f_bp = cal["Bp"]["bucket_freq"][b]
    den = pi_bucket * f_b + (1 - pi_bucket) * f_bp
    if den <= 0:
        return 0.0
    return (pi_bucket * f_b * cal["B"]["bucket_response_rate"][b]
            + (1 - pi_bucket) * f_bp
            * cal["Bp"]["bucket_response_rate"][b]) / den


def draw_full(shares, arrays, n, seed, theta, sigma_b, sigma_bp, cal):
    rng = np.random.default_rng(seed)
    s = draw_sample(shares, arrays, n, rng)
    rbar, lbar, var_r, var_l, cov_rl = sample_moments(s)
    st = delta_stats(rbar, lbar, var_r, var_l, cov_rl, n, theta,
                     sigma_b, sigma_bp)
    pi_bucket = min(1.0, max(0.0, (st["pi_resp"] + st["pi_mag"]) / 2))
    bucket_z, bucket_rate, bucket_pred_d, bucket_n = {}, {}, {}, {}
    for bi, b in enumerate(USE_BUCKETS):
        sel = s["bucket_use"] == bi
        nb = int(sel.sum())
        rb = float(s["resp"][sel].mean()) if nb else 0.0
        pred = bucket_pred(cal, pi_bucket, b)
        bucket_n[b], bucket_rate[b], bucket_pred_d[b] = nb, rb, pred
        bucket_z[b] = ((rb - pred) / math.sqrt(pred * (1 - pred) / nb)
                       if nb and 0.0 < pred < 1.0 else 0.0)
    st.update({
        "n": n, "seed": seed, "counts": s["counts"],
        "pi_bucket": pi_bucket, "bucket_n": bucket_n,
        "bucket_response_rate": bucket_rate, "bucket_pred": bucket_pred_d,
        "bucket_z": bucket_z, "z4": bucket_z["4"],
        "max_abs_zb": max(abs(v) for v in bucket_z.values()),
        "detected_z_new": bool(abs(st["z_new"]) > Z_THRESHOLD),
        "detected_z_old": bool(abs(st["z_old"]) > Z_THRESHOLD),
        "detected_bucket4": bool(abs(bucket_z["4"]) > Z_THRESHOLD),
        "detected_bucket_max": bool(
            max(abs(v) for v in bucket_z.values())
            > BUCKET_MAX_THRESHOLD),
    })
    return st


def summarize_full(reps: list) -> dict:
    out = summarize_z(reps)
    for key in ("detected_z_new", "detected_z_old", "detected_bucket4",
                "detected_bucket_max"):
        out[f"rate_{key}"] = float(np.mean([r[key] for r in reps]))
    out["mean_z4"] = float(np.mean([r["z4"] for r in reps]))
    out["sd_z4"] = float(np.std([r["z4"] for r in reps], ddof=1))
    out["mean_max_abs_zb"] = float(
        np.mean([r["max_abs_zb"] for r in reps]))
    out["mean_bucket_response_rate"] = {
        b: float(np.mean([r["bucket_response_rate"][b] for r in reps]))
        for b in USE_BUCKETS}
    out["mean_bucket_z"] = {
        b: float(np.mean([r["bucket_z"][b] for r in reps]))
        for b in USE_BUCKETS}
    return out


def moment_vector(arr: dict) -> np.ndarray:
    """[E R, E L, bucket freq (7), bucket joint response (7)]."""
    freq = np.array([np.mean(arr["bucket7"] == i) for i in range(7)])
    joint = np.array([np.mean((arr["bucket7"] == i) * arr["R"])
                      for i in range(7)])
    return np.concatenate([[arr["R"].mean(), arr["L"].mean()],
                           freq, joint])


MOMENT_NAMES = (["E_R", "E_L"]
                + [f"freq_{b}" for b in BUCKETS]
                + [f"joint_{b}" for b in BUCKETS])


def _gen_pool_star(args):
    gen, sign, alpha, n, seed = args
    timings: list = []
    rows = gen_pool(gen, sign, alpha, n, seed, timings)
    return gen, rows, timings



def main() -> None:
    self_test()
    t0 = time.perf_counter()
    jobs = [(gen, sign, alpha, n, seed)
            for gen, (sign, alpha, n, seed) in POOLS.items()]
    with mp.Pool(processes=4) as pool:
        generated = pool.map(_gen_pool_star, jobs)
    pools, timings = {}, []
    for gen, rows, t in generated:
        pools[gen] = rows
        timings.extend(t)
        print(f"pool {gen} done", flush=True)

    full_arr = {g: pool_arrays(rows) for g, rows in pools.items()}
    solve_arr, val_arr = {}, {}
    for g, rows in pools.items():
        half = len(rows) // 2
        solve_arr[g] = pool_arrays(rows[:half])
        val_arr[g] = pool_arrays(rows[half:])
    cal = {g: moments(rows[:len(rows) // 2]) for g, rows in pools.items()}
    val_mom = {g: moments(rows[len(rows) // 2:])
               for g, rows in pools.items()}
    est_cal = {"B": cal["B"], "Bp": cal["Bp"]}
    theta_solve = (cal["B"]["pp1_response_rate"],
                   cal["Bp"]["pp1_response_rate"],
                   cal["B"]["mean_log10_N"], cal["Bp"]["mean_log10_N"])
    n_cal = 4000
    sigma_solve = {g: cov_matrix(solve_arr[g], n_cal) for g in ("B", "Bp")}
    sigma_full = {g: cov_matrix(full_arr[g], n_cal) for g in ("B", "Bp")}
    print("theta_solve", theta_solve)

    localization = {}
    for gen in POOLS:
        localization[gen] = {}
        for half_name, mom in (("solve", cal[gen]),
                               ("validation", val_mom[gen])):
            pi_r, pi_m = implied(mom["pp1_response_rate"],
                                 mom["mean_log10_N"], est_cal)
            localization[gen][half_name] = {
                "implied_pi_resp": pi_r, "implied_pi_mag": pi_m,
                "delta": pi_r - pi_m}
    print("localization:", json.dumps(localization, indent=2))

    # ---------------- Part A ----------------
    pi_shares = {0.0: {"Bp": 1.0}, 0.5: {"B": 0.5, "Bp": 0.5},
                 1.0: {"B": 1.0}}
    part_a, part_a_reps = {}, {}

    def run_part_a(design, shares, n, reps, seed0):
        reps_list = []
        for rep in range(reps):
            rng = np.random.default_rng(seed0 + rep)
            if design == "A1_unconditional":
                theta = bootstrap_theta(full_arr, n_cal, rng)
                s = draw_sample(shares, full_arr, n, rng)
                sigma = sigma_full
            elif design == "A2_split":
                theta = bootstrap_theta(solve_arr, n_cal, rng)
                s = draw_sample(shares, val_arr, n, rng)
                sigma = sigma_solve
            else:  # A3 conditional
                theta = theta_solve
                s = draw_sample(shares, val_arr, n, rng)
                sigma = sigma_solve
            rbar, lbar, var_r, var_l, cov_rl = sample_moments(s)
            reps_list.append(delta_stats(
                rbar, lbar, var_r, var_l, cov_rl, n, theta,
                sigma["B"], sigma["Bp"]))
        return reps_list

    seed_counter = SEED_REP_BASE
    for design, reps in (("A1_unconditional", REPS_A1),
                         ("A2_split", REPS_A2),
                         ("A3_conditional", REPS_A2)):
        for pi, shares in pi_shares.items():
            for n in NS:
                key = f"{design}|pi={pi}|n={n}"
                reps_list = run_part_a(design, shares, n, reps,
                                       seed_counter)
                seed_counter += 100000
                part_a[key] = summarize_z(reps_list)
                part_a_reps[key] = [
                    {k: r[k] for k in ("delta", "z_old", "z_new",
                                       "pi_resp", "pi_mag", "se_cal")}
                    for r in reps_list]
                s = part_a[key]
                print(f"{key} mean_z_new={s['mean_z_new']:+.3f} "
                      f"sd_z_new={s['sd_z_new']:.3f} "
                      f"fp_new={s['rate_abs_z_new_gt']:.3f} "
                      f"sd_z_old={s['sd_z_old']:.3f} "
                      f"fp_old={s['rate_abs_z_old_gt']:.3f}", flush=True)

    # power cost: Bpp gamma=0.5, n=1600, A2 and A3
    power = {}
    for design in ("A2_split", "A3_conditional"):
        key = f"Bpp_gamma0.5|{design}|n=1600"
        reps_list = run_part_a(
            design, {"B": 0.25, "Bp": 0.25, "Bpp": 0.5}, 1600, REPS_A2,
            seed_counter)
        seed_counter += 100000
        power[key] = summarize_z(reps_list)
        part_a_reps[key] = [
            {k: r[k] for k in ("delta", "z_old", "z_new",
                               "pi_resp", "pi_mag", "se_cal")}
            for r in reps_list]
        print(key, "det_old", power[key]["rate_abs_z_old_gt"],
              "det_new", power[key]["rate_abs_z_new_gt"], flush=True)

    # segment contaminant + reformulated mean-delta criterion
    delta_a = localization["A"]["solve"]["delta"]
    delta_am2 = localization["Am2"]["solve"]["delta"]
    s_star = delta_a / (delta_a - delta_am2)
    seg_shares = {"Am2": s_star, "A": 1 - s_star}
    seg_reps = [draw_full(seg_shares, val_arr, 1600, seed_counter + rep,
                          theta_solve, sigma_solve["B"],
                          sigma_solve["Bp"], est_cal)
                for rep in range(REPS_B)]
    seed_counter += 100000
    seg_summary = summarize_full(seg_reps)
    dr = theta_solve[0] - theta_solve[1]
    dm = theta_solve[2] - theta_solve[3]
    var_valpool = 0.0
    for g, w in seg_shares.items():
        arr = val_arr[g]
        if_vals = arr["R"] / dr - arr["L"] / dm
        var_valpool += w ** 2 / len(arr["R"]) * float(
            if_vals.var(ddof=1))
    mean_se_cal = float(np.mean([r["se_cal"] for r in seg_reps]))
    var_cal_seg = mean_se_cal ** 2
    reform_bound = 2 * math.sqrt(var_cal_seg + var_valpool)
    segment = {
        "s_star": s_star, "delta_A_solve": delta_a,
        "delta_Am2_solve": delta_am2,
        "summary_gamma1_n1600": seg_summary,
        "mean_delta": seg_summary["mean_delta"],
        "old_criterion_abs_mean_delta_le_0.05": bool(
            abs(seg_summary["mean_delta"]) <= 0.05),
        "var_cal": var_cal_seg, "se_cal": mean_se_cal,
        "var_valpool": var_valpool,
        "se_valpool": math.sqrt(var_valpool),
        "reformulated_bound_2se": reform_bound,
        "reformulated_criterion_met": bool(
            abs(seg_summary["mean_delta"]) <= reform_bound),
    }
    print("segment:", json.dumps(
        {k: v for k, v in segment.items()
         if k != "summary_gamma1_n1600"}, indent=2), flush=True)

    # ---------------- Part B ----------------
    target = 0.5 * moment_vector(solve_arr["B"]) \
        + 0.5 * moment_vector(solve_arr["Bp"])
    # sd(L) under candidate pi=0.5 mixture, solve halves
    mu_mix = target[1]
    var_l_mix = 0.5 * (cal["B"]["var_log10_N"]
                       + cal["B"]["mean_log10_N"] ** 2) \
        + 0.5 * (cal["Bp"]["var_log10_N"]
                 + cal["Bp"]["mean_log10_N"] ** 2) - mu_mix ** 2
    se_vec = np.array([
        math.sqrt(max(target[0] * (1 - target[0]), 1e-6) / 1600),
        math.sqrt(var_l_mix / 1600),
    ] + [math.sqrt(max(m * (1 - m), 1e-6) / 1600) for m in target[2:]])
    m_solve = np.column_stack([moment_vector(solve_arr[g])
                               for g in COMPONENTS])
    m_val = np.column_stack([moment_vector(val_arr[g])
                             for g in COMPONENTS])
    a_mat = (m_solve - target[:, None]) / se_vec[:, None]
    # minimize ||a_mat w||^2 s.t. sum w = 1 (heavy row), w >= 0
    a_aug = np.vstack([a_mat, 1000.0 * np.ones(len(COMPONENTS))])
    b_aug = np.concatenate([np.zeros(len(MOMENT_NAMES)), [1000.0]])
    sol = lsq_linear(a_aug, b_aug, bounds=(0, np.inf))
    w = sol.x / sol.x.sum()
    weights = {g: float(w[i]) for i, g in enumerate(COMPONENTS)}
    resid_solve = (m_solve @ w - target) / se_vec
    resid_val = (m_val @ w - target) / se_vec
    cand_val_mom = 0.5 * moment_vector(val_arr["B"]) \
        + 0.5 * moment_vector(val_arr["Bp"])
    resid_cand_val = (cand_val_mom - target) / se_vec
    print("weights:", json.dumps(weights, indent=2))
    print("resid_solve(SE):", dict(zip(MOMENT_NAMES,
                                       np.round(resid_solve, 3))))
    print("resid_val(SE):", dict(zip(MOMENT_NAMES,
                                     np.round(resid_val, 3))))

    contaminant_shares = {g: weights[g] for g in COMPONENTS
                          if weights[g] > 0}
    conditions_b = [
        ("candidate_pi0", {"Bp": 1.0}),
        ("candidate_pi0.5", {"B": 0.5, "Bp": 0.5}),
        ("candidate_pi1", {"B": 1.0}),
        ("bucketmatch_gamma1", contaminant_shares),
        ("bucketmatch_gamma0.5",
         {**{g: 0.5 * s for g, s in contaminant_shares.items()},
          "B": 0.25, "Bp": 0.25}),
    ]
    part_b, part_b_reps = {}, {}
    for name, shares in conditions_b:
        for n in NS:
            reps_list = [draw_full(shares, val_arr, n,
                                   seed_counter + rep, theta_solve,
                                   sigma_solve["B"], sigma_solve["Bp"],
                                   est_cal)
                         for rep in range(REPS_B)]
            seed_counter += 100000
            key = f"{name}|n={n}"
            part_b[key] = summarize_full(reps_list)
            part_b_reps[key] = reps_list
            s = part_b[key]
            print(f"{key} det_znew={s['rate_detected_z_new']:.3f} "
                  f"det_bucket4={s['rate_detected_bucket4']:.3f} "
                  f"det_max={s['rate_detected_bucket_max']:.3f} "
                  f"mean_delta={s['mean_delta']:+.3f} "
                  f"mean_z4={s['mean_z4']:+.2f}", flush=True)

    # ---------------- verdicts ----------------
    a1_checks = {}
    for pi in (0.0, 0.5, 1.0):
        s = part_a[f"A1_unconditional|pi={pi}|n=1600"]
        a1_checks[str(pi)] = {
            "sd_z_new": s["sd_z_new"], "fp_z_new": s["rate_abs_z_new_gt"],
            "sd_z_old": s["sd_z_old"], "fp_z_old": s["rate_abs_z_old_gt"],
            "mean_z_new": s["mean_z_new"],
            "crit_sd_in_0.9_1.1": bool(0.9 <= s["sd_z_new"] <= 1.1),
            "crit_fp_le_0.02": bool(s["rate_abs_z_new_gt"] <= 0.02),
        }
    verdict_a = {
        "a1_checks_n1600": a1_checks,
        "calibration_closed": bool(all(
            v["crit_sd_in_0.9_1.1"] and v["crit_fp_le_0.02"]
            for v in a1_checks.values())),
        "power_Bpp_gamma0.5": power,
        "segment_mean_delta": segment,
    }
    fp_max = {}
    for stat in ("detected_z_new", "detected_bucket4",
                 "detected_bucket_max"):
        fp_max[stat] = max(
            part_b[f"candidate_pi{pi}|n=1600"][f"rate_{stat}"]
            for pi in ("0", "0.5", "1"))
    det_gamma1 = {
        stat: part_b["bucketmatch_gamma1|n=1600"][f"rate_{stat}"]
        for stat in fp_max}
    verdict_b = {
        "weights": weights,
        "n_components_used": int(sum(1 for v in weights.values()
                                     if v > 1e-6)),
        "n_moment_constraints": len(MOMENT_NAMES),
        "resid_solve_se": dict(zip(MOMENT_NAMES,
                                   [float(x) for x in resid_solve])),
        "resid_val_se": dict(zip(MOMENT_NAMES,
                                 [float(x) for x in resid_val])),
        "resid_candidate_val_se": dict(
            zip(MOMENT_NAMES, [float(x) for x in resid_cand_val])),
        "max_abs_resid_solve_se": float(np.max(np.abs(resid_solve))),
        "max_abs_resid_val_se": float(np.max(np.abs(resid_val))),
        "fp_max_n1600": fp_max,
        "detection_gamma1_n1600": det_gamma1,
        "crit_detection_le_fp_plus_0.10": {
            stat: bool(det_gamma1[stat] <= fp_max[stat] + 0.10)
            for stat in fp_max},
        "crit_resid_val_le_2se": bool(
            np.max(np.abs(resid_val)) <= 2.0),
    }
    verdict_b["bucket_matching_demonstrated"] = bool(
        all(verdict_b["crit_detection_le_fp_plus_0.10"].values())
        and verdict_b["crit_resid_val_le_2se"])
    verdict = {"part_a": verdict_a, "part_b": verdict_b}
    print("verdict_a calibration_closed:",
          verdict_a["calibration_closed"])
    print("verdict_b bucket_matching_demonstrated:",
          verdict_b["bucket_matching_demonstrated"])

    out = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "seeds": {"pools": {g: POOLS[g][3] for g in POOLS},
                  "rep_base": SEED_REP_BASE},
        "design": {"pools": {g: {"sign": POOLS[g][0],
                                 "alpha": POOLS[g][1], "n": POOLS[g][2]}
                             for g in POOLS},
                   "components": COMPONENTS, "ns": NS,
                   "z_threshold": Z_THRESHOLD,
                   "bucket_max_threshold": BUCKET_MAX_THRESHOLD,
                   "use_buckets": USE_BUCKETS,
                   "theta_solve": theta_solve, "s_star": s_star,
                   "weights": weights},
        "calibration_moments": cal,
        "validation_moments": val_mom,
        "localization": localization,
        "pool_rows": pools,
        "part_a_summary": part_a,
        "part_a_reps": part_a_reps,
        "power": power,
        "segment": segment,
        "segment_reps": seg_reps,
        "part_b_target_moments": dict(zip(MOMENT_NAMES,
                                          [float(x) for x in target])),
        "part_b_se_vec": dict(zip(MOMENT_NAMES,
                                  [float(x) for x in se_vec])),
        "part_b_summary": part_b,
        "part_b_reps": part_b_reps,
        "verdict": verdict,
    }
    text = json.dumps(out, ensure_ascii=False)
    (HERE / "results.json").write_text(text, encoding="utf-8")
    print("wrote results.json sha256:",
          hashlib.sha256(text.encode("utf-8")).hexdigest())
    timing_summary = {
        "n_readouts": len(timings),
        "total_readout_seconds": sum(timings),
        "mean_seconds_per_readout": sum(timings) / len(timings),
        "wall_seconds_total": time.perf_counter() - t0,
    }
    (HERE / "timings.json").write_text(
        json.dumps(timing_summary, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print("timings:", json.dumps(timing_summary, indent=2))


if __name__ == "__main__":
    main()
