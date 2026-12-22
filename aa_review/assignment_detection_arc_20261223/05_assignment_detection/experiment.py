"""Detection design + on-line contaminant: self-diagnosis boundary.

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Stage 1: noise-normalized discrepancy z = delta/SE(delta), threshold
|z| > 2.58 pre-declared, sample sizes n in {400, 1600}, resampling
from finite reference pools (calibration half / resampling half split).
Stage 2: alpha sweep of generator family prob ~ r^alpha, and a
constructed on-line contaminant M(t*) = t* B'' + (1-t*) A whose
expected delta is 0 by construction (t* solved from calibration
halves, validated on resampling halves).
Estimators use ONLY B/B' calibration-half moments.
results.json deterministic; timings in timings.json.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
B1 = 2000
DIGITS = 13
N_POOL = 6000
N_ALPHA = 1000
REPS = 200
NS = [400, 1600]
Z_THRESHOLD = 2.58
D_THRESHOLD = 0.20
SEEDS_POOL = {"B": 20261700, "Bp": 20261701, "Bpp": 20261702, "A": 20261703}
ALPHAS = [-2.0, -1.5, -0.5, 0.5, 1.5, 2.0]
SEED_ALPHA_BASE = 20261710
SEED_STAGE1_BASE = 20261800
SEED_STAGE2_BASE = 20261900
GAMMAS_BPP = [0.0, 0.25, 0.5, 0.75, 1.0]
GAMMAS_A = [0.25, 0.5, 0.75, 1.0]

# pool -> (sign, alpha); sign +1: m = p+1 planted; -1: m = p-1 planted.
# prime factor choice prob ~ r^alpha (alpha=0 is uniform).
POOLS = {"B": (+1, 0.0), "Bp": (+1, -1.0), "Bpp": (+1, 1.0), "A": (-1, 0.0)}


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


def smooth_prime(rng: random.Random, sign: int, alpha: float):
    lo, hi = 10 ** (DIGITS - 1), 10 ** DIGITS
    while True:
        m, exps = 2, {2: 1}
        while m < lo:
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


# ---------- resampling ----------
def exact_counts(shares: dict, n: int) -> dict:
    """Largest-remainder rounding, tie break by dict order (protocol)."""
    raw = {g: s * n for g, s in shares.items()}
    counts = {g: int(math.floor(v)) for g, v in raw.items()}
    rem = n - sum(counts.values())
    order = sorted(shares, key=lambda g: -(raw[g] - counts[g]))
    for g in order[:rem]:
        counts[g] += 1
    return counts


class Resampler:
    def __init__(self, pools_resample: dict, cal: dict):
        self.arrays = {
            g: (np.array([r["pp1_response"] for r in rows], dtype=float),
                np.array([r["log10_N"] for r in rows], dtype=float))
            for g, rows in pools_resample.items()}
        self.cal = cal
        self.drho = (cal["B"]["pp1_response_rate"]
                     - cal["Bp"]["pp1_response_rate"])
        self.dmu = cal["B"]["mean_log10_N"] - cal["Bp"]["mean_log10_N"]

    def draw(self, shares: dict, n: int, seed: int) -> dict:
        rng = np.random.default_rng(seed)
        counts = exact_counts(shares, n)
        resp_parts, logn_parts = [], []
        for g, k in counts.items():
            if k == 0:
                continue
            resp_arr, logn_arr = self.arrays[g]
            idx = rng.integers(0, len(resp_arr), size=k)
            resp_parts.append(resp_arr[idx])
            logn_parts.append(logn_arr[idx])
        resp = np.concatenate(resp_parts)
        logn = np.concatenate(logn_parts)
        rbar, lbar = float(resp.mean()), float(logn.mean())
        pi_resp = (rbar - self.cal["Bp"]["pp1_response_rate"]) / self.drho
        pi_mag = (lbar - self.cal["Bp"]["mean_log10_N"]) / self.dmu
        delta = pi_resp - pi_mag
        var_r = rbar * (1 - rbar)
        var_l = float(logn.var(ddof=1))
        cov = float(np.cov(resp, logn, ddof=1)[0, 1])
        var_delta = (var_r / self.drho ** 2 + var_l / self.dmu ** 2
                     - 2 * cov / (self.drho * self.dmu)) / n
        se = math.sqrt(max(var_delta, 0.0))
        z = delta / se if se > 0 else 0.0
        return {
            "n": n, "seed": seed, "counts": counts,
            "pi_hat_resp": pi_resp, "pi_hat_mag": pi_mag,
            "delta": delta, "se_delta": se, "z": z,
            "D": abs(delta),
            "detected_z": bool(abs(z) > Z_THRESHOLD),
            "detected_D020": bool(abs(delta) > D_THRESHOLD),
        }


def auc(pos: list, neg: list) -> float:
    wins = 0.0
    neg_sorted = sorted(neg)
    import bisect as _b
    for x in pos:
        lo = _b.bisect_left(neg_sorted, x)
        hi = _b.bisect_right(neg_sorted, x)
        wins += lo + 0.5 * (hi - lo)
    return wins / (len(pos) * len(neg))


def summarize_reps(reps: list) -> dict:
    zs = [r["z"] for r in reps]
    deltas = [r["delta"] for r in reps]
    return {
        "reps": len(reps),
        "detection_rate_z": sum(r["detected_z"] for r in reps) / len(reps),
        "detection_rate_D020":
            sum(r["detected_D020"] for r in reps) / len(reps),
        "mean_delta": sum(deltas) / len(deltas),
        "mean_z": sum(zs) / len(zs),
        "sd_z": float(np.std(zs, ddof=1)),
        "mean_abs_z": sum(abs(z) for z in zs) / len(zs),
        "mean_D": sum(r["D"] for r in reps) / len(reps),
        "mean_pi_resp": sum(r["pi_hat_resp"] for r in reps) / len(reps),
        "mean_pi_mag": sum(r["pi_hat_mag"] for r in reps) / len(reps),
    }


def self_test() -> None:
    assert jacobi(5, 11) == 1 and jacobi(5, 13) == -1
    rng = random.Random(1)
    draws = Counter(choose_factor(rng, -2.0) for _ in range(20000))
    assert draws[2] > draws[1999] * 100
    rng = random.Random(2)
    draws = Counter(choose_factor(rng, 2.0) for _ in range(20000))
    assert draws[1999] > draws[2] * 100
    assert exact_counts({"a": 0.5, "b": 0.5}, 401) == {"a": 201, "b": 200}


def main() -> None:
    self_test()
    t0 = time.perf_counter()
    timings: list = []

    pools = {}
    for gen, (sign, alpha) in POOLS.items():
        pools[gen] = gen_pool(gen, sign, alpha, N_POOL,
                              SEEDS_POOL[gen], timings)
        print(f"pool {gen} done", flush=True)
    half = N_POOL // 2
    cal_rows = {g: rows[:half] for g, rows in pools.items()}
    res_rows = {g: rows[half:] for g, rows in pools.items()}
    cal = {g: moments(rows) for g, rows in cal_rows.items()}
    res_mom = {g: moments(rows) for g, rows in res_rows.items()}
    # estimator calibration uses ONLY B/Bp calibration halves
    est_cal = {"B": cal["B"], "Bp": cal["Bp"]}

    localization = {}
    for gen in POOLS:
        for half_name, mom in (("calibration", cal[gen]),
                               ("resample", res_mom[gen])):
            pi_r, pi_m = implied(mom["pp1_response_rate"],
                                 mom["mean_log10_N"], est_cal)
            localization.setdefault(gen, {})[half_name] = {
                "implied_pi_resp": pi_r, "implied_pi_mag": pi_m,
                "delta": pi_r - pi_m}
    print("localization:", json.dumps(localization, indent=2))

    resampler = Resampler(res_rows, est_cal)

    # ---------- Stage 1 ----------
    stage1 = {}   # (contaminant, gamma, n) -> reps
    series = [("Bpp", GAMMAS_BPP), ("A", GAMMAS_A)]
    for cidx, (contaminant, gammas) in enumerate(series):
        for gidx, gamma in enumerate(gammas):
            shares = {"B": (1 - gamma) / 2, "Bp": (1 - gamma) / 2,
                      contaminant: gamma}
            for nidx, n in enumerate(NS):
                reps = []
                for rep in range(REPS):
                    seed = (SEED_STAGE1_BASE + 100000 * cidx
                            + 10000 * gidx + 1000 * nidx + rep)
                    # gamma=0 common control: Bpp series gidx=0 only
                    reps.append(resampler.draw(shares, n, seed))
                stage1[(contaminant, gamma, n)] = reps
                s = summarize_reps(reps)
                print(f"stage1 {contaminant} gamma={gamma} n={n} "
                      f"det_z={s['detection_rate_z']:.3f} "
                      f"mean_z={s['mean_z']:.2f}", flush=True)
    # gamma=0 reps are the Bpp-series gamma=0 reps (common control)
    stage1_summary = {}
    for (contaminant, gamma, n), reps in stage1.items():
        stage1_summary[f"{contaminant}|gamma={gamma}|n={n}"] = \
            summarize_reps(reps)

    def reps_of(contaminant, gamma, n):
        if gamma == 0.0:
            return stage1[("Bpp", 0.0, n)]
        return stage1[(contaminant, gamma, n)]

    stage1_verdict = {}
    for contaminant in ("Bpp", "A"):
        stage1_verdict[contaminant] = {}
        for n in NS:
            fp = summarize_reps(reps_of(contaminant, 0.0, n))[
                "detection_rate_z"]
            det05 = summarize_reps(reps_of(contaminant, 0.5, n))[
                "detection_rate_z"]
            pos = [abs(r["z"]) for g in (0.5, 0.75, 1.0)
                   for r in reps_of(contaminant, g, n)]
            neg = [abs(r["z"]) for r in reps_of(contaminant, 0.0, n)]
            pos_d = [r["D"] for g in (0.5, 0.75, 1.0)
                     for r in reps_of(contaminant, g, n)]
            neg_d = [r["D"] for r in reps_of(contaminant, 0.0, n)]
            stage1_verdict[contaminant][str(n)] = {
                "false_positive_rate": fp,
                "detection_rate_gamma_0.5": det05,
                "detection_rate_gamma_0.25": summarize_reps(
                    reps_of(contaminant, 0.25, n))["detection_rate_z"],
                "auc_abs_z_gamma_ge_0.5_vs_0": auc(pos, neg),
                "auc_D_gamma_ge_0.5_vs_0": auc(pos_d, neg_d),
                "established": bool(fp <= 0.10 and det05 >= 0.80),
            }
    z_calibration = {str(n): summarize_reps(reps_of("Bpp", 0.0, n))
                     for n in NS}
    print("stage1 verdict:", json.dumps(stage1_verdict, indent=2))

    # ---------- Stage 2a: alpha sweep ----------
    alpha_rows = {}
    alpha_summary = []
    for idx, alpha in enumerate(ALPHAS):
        rows = gen_pool(f"alpha{alpha}", +1, alpha, N_ALPHA,
                        SEED_ALPHA_BASE + idx, timings)
        alpha_rows[str(alpha)] = rows
        mom = moments(rows)
        pi_r, pi_m = implied(mom["pp1_response_rate"],
                             mom["mean_log10_N"], est_cal)
        alpha_summary.append({
            "alpha": alpha, "n": N_ALPHA,
            "pp1_response_rate": mom["pp1_response_rate"],
            "mean_log10_N": mom["mean_log10_N"],
            "label_rate": mom["label_rate"],
            "jacobi5_p_minus1_rate": mom["jacobi5_p_minus1_rate"],
            "implied_pi_resp": pi_r, "implied_pi_mag": pi_m,
            "delta": pi_r - pi_m})
        print(f"alpha {alpha} delta={pi_r - pi_m:.3f}", flush=True)
    # reference deltas at alpha=-1,0,1 from calibration halves
    ref_deltas = {str(a): localization[g]["calibration"]["delta"]
                  for a, g in ((-1.0, "Bp"), (0.0, "B"), (1.0, "Bpp"))}

    # ---------- Stage 2b: constructed on-line mixture ----------
    delta_bpp = localization["Bpp"]["calibration"]["delta"]
    delta_a = localization["A"]["calibration"]["delta"]
    t_star = delta_a / (delta_a - delta_bpp)
    print(f"t_star={t_star:.4f} delta_Bpp={delta_bpp:.3f} "
          f"delta_A={delta_a:.3f}")
    stage2 = {}
    for gidx, gamma in enumerate([1.0, 0.5]):
        shares = {"B": (1 - gamma) / 2, "Bp": (1 - gamma) / 2,
                  "Bpp": gamma * t_star, "A": gamma * (1 - t_star)}
        for nidx, n in enumerate(NS):
            reps = []
            for rep in range(REPS):
                seed = (SEED_STAGE2_BASE + 10000 * gidx
                        + 1000 * nidx + rep)
                reps.append(resampler.draw(shares, n, seed))
            stage2[(gamma, n)] = reps
            s = summarize_reps(reps)
            print(f"stage2 online gamma={gamma} n={n} "
                  f"mean_delta={s['mean_delta']:.3f} "
                  f"det_z={s['detection_rate_z']:.3f}", flush=True)
    stage2_summary = {f"gamma={g}|n={n}": summarize_reps(reps)
                      for (g, n), reps in stage2.items()}
    fp_1600 = stage1_verdict["Bpp"]["1600"]["false_positive_rate"]
    s2_1600 = stage2_summary["gamma=1.0|n=1600"]
    stage2_verdict = {
        "t_star": t_star,
        "delta_Bpp_calibration": delta_bpp,
        "delta_A_calibration": delta_a,
        "gamma1_n1600_mean_delta": s2_1600["mean_delta"],
        "gamma1_n1600_detection_rate": s2_1600["detection_rate_z"],
        "false_positive_rate_n1600": fp_1600,
        "online_limit_demonstrated": bool(
            abs(s2_1600["mean_delta"]) <= 0.05
            and s2_1600["detection_rate_z"] <= fp_1600 + 0.10),
    }
    print("stage2 verdict:", json.dumps(stage2_verdict, indent=2))

    # ---------- Stage 2c: other observables (descriptive) ----------
    def mixture_moments(weights: dict) -> dict:
        # weights over resample-half moments
        mean_l = sum(w * res_mom[g]["mean_log10_N"]
                      for g, w in weights.items())
        var_l = sum(w * (res_mom[g]["var_log10_N"]
                         + res_mom[g]["mean_log10_N"] ** 2)
                    for g, w in weights.items()) - mean_l ** 2
        mean_r = sum(w * res_mom[g]["pp1_response_rate"]
                     for g, w in weights.items())
        e_rl = sum(w * (res_mom[g]["cov_resp_log10"]
                        + res_mom[g]["pp1_response_rate"]
                        * res_mom[g]["mean_log10_N"])
                   for g, w in weights.items())
        cov = e_rl - mean_r * mean_l
        corr = cov / math.sqrt(max(mean_r * (1 - mean_r), 1e-12)
                               * max(var_l, 1e-12))
        bucket_freq = {b: sum(w * res_mom[g]["bucket_freq"][b]
                              for g, w in weights.items())
                       for b in BUCKETS}
        bucket_label = {}
        bucket_resp = {}
        for b in BUCKETS:
            den = bucket_freq[b]
            bucket_label[b] = (
                sum(w * res_mom[g]["bucket_freq"][b]
                    * res_mom[g]["bucket_label_rate"][b]
                    for g, w in weights.items()) / den) if den > 0 else 0.5
            bucket_resp[b] = (
                sum(w * res_mom[g]["bucket_freq"][b]
                    * res_mom[g]["bucket_response_rate"][b]
                    for g, w in weights.items()) / den) if den > 0 else 0.0
        return {
            "weights": weights,
            "pp1_response_rate": mean_r, "mean_log10_N": mean_l,
            "var_log10_N": var_l, "corr_resp_log10": corr,
            "bucket_freq": bucket_freq,
            "bucket_label_rate": bucket_label,
            "bucket_response_rate": bucket_resp,
            "jacobi_minus1_rate": [
                sum(w * res_mom[g]["jacobi_minus1_rate"][i]
                    for g, w in weights.items())
                for i in range(len(JACOBI_A))],
            "label_rate": sum(w * res_mom[g]["label_rate"]
                              for g, w in weights.items()),
        }

    online_mom = mixture_moments({"Bpp": t_star, "A": 1 - t_star})
    candidate_moms = {
        "pi=0": mixture_moments({"Bp": 1.0}),
        "pi=0.5": mixture_moments({"B": 0.5, "Bp": 0.5}),
        "pi=1": mixture_moments({"B": 1.0}),
    }
    descriptive = {"online_gamma1": online_mom, "candidates": candidate_moms,
                   "distances": {}}
    for name, cm in candidate_moms.items():
        descriptive["distances"][name] = {
            "bucket_freq_L1": sum(
                abs(online_mom["bucket_freq"][b] - cm["bucket_freq"][b])
                for b in BUCKETS),
            "jacobi_max_abs_diff": max(
                abs(x - y) for x, y in zip(
                    online_mom["jacobi_minus1_rate"],
                    cm["jacobi_minus1_rate"])),
            "bucket_label_max_abs_diff": max(
                abs(online_mom["bucket_label_rate"][b]
                    - cm["bucket_label_rate"][b]) for b in BUCKETS),
            "var_log10_diff": online_mom["var_log10_N"] - cm["var_log10_N"],
            "corr_diff": online_mom["corr_resp_log10"]
            - cm["corr_resp_log10"],
            "bucket_response_max_abs_diff": max(
                abs(online_mom["bucket_response_rate"][b]
                    - cm["bucket_response_rate"][b]) for b in BUCKETS),
        }

    verdict = {
        "stage1_detection": stage1_verdict,
        "stage1_z_calibration_gamma0": z_calibration,
        "stage2_online": stage2_verdict,
        "alpha_reference_deltas_calibration": ref_deltas,
    }
    out = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "seeds": {"pools": SEEDS_POOL, "alpha_base": SEED_ALPHA_BASE,
                  "stage1_base": SEED_STAGE1_BASE,
                  "stage2_base": SEED_STAGE2_BASE},
        "design": {"n_pool": N_POOL, "split": "first half calibration, "
                   "second half resampling", "n_alpha": N_ALPHA,
                   "alphas": ALPHAS, "reps": REPS, "ns": NS,
                   "z_threshold": Z_THRESHOLD, "D_threshold": D_THRESHOLD,
                   "gammas_Bpp": GAMMAS_BPP, "gammas_A": GAMMAS_A},
        "calibration_moments": cal,
        "resample_moments": res_mom,
        "localization": localization,
        "pool_rows": pools,
        "alpha_rows": alpha_rows,
        "alpha_summary": alpha_summary,
        "stage1_reps": {f"{c}|gamma={g}|n={n}": reps
                        for (c, g, n), reps in stage1.items()},
        "stage1_summary": stage1_summary,
        "stage2_reps": {f"gamma={g}|n={n}": reps
                        for (g, n), reps in stage2.items()},
        "stage2_summary": stage2_summary,
        "descriptive_other_observables": descriptive,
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
