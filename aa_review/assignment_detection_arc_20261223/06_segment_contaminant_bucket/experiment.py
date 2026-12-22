"""Segment contaminant + bucket-conditional response detection.

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Q1: segment contaminant S(s*) = s* Am2(alpha=-2) + (1-s*) A, s* solved
    from calibration-half moments (same procedure as previous t*),
    validated on resampling halves; detector = |z_delta|>2.58 OR
    level flag (pi_hat outside [0,1] by >2.58 SE).
Q2: bucket-conditional response rate as detector: primary z_4
    (bucket 4, |z_4|>2.58), secondary max_b |z_b| > 3.29, against
    candidate-mixture predictions from B/B' calibration halves.
Generation / readout / estimator code reused from
~/workspace/aa-assignment-detection/experiment.py.
Estimators use ONLY B/B' calibration-half moments.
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

HERE = Path(__file__).parent
B1 = 2000
DIGITS = 13
N_POOL = 8000
REPS = 200
NS = [400, 1600]
Z_THRESHOLD = 2.58
BUCKET_MAX_THRESHOLD = 3.29
USE_BUCKETS = ["3", "4", "5", "6", ">=9"]
SEEDS_POOL = {"B": 20262000, "Bp": 20262001, "Bpp": 20262002,
              "A": 20262003, "Am2": 20262004}
SEED_REP_BASE = 20262100

# pool -> (sign, alpha); sign +1: m = p+1 planted; -1: m = p-1 planted.
# prime factor choice prob ~ r^alpha (alpha=0 is uniform).
POOLS = {"B": (+1, 0.0), "Bp": (+1, -1.0), "Bpp": (+1, 1.0),
         "A": (-1, 0.0), "Am2": (+1, -2.0)}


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




# ---------- resampling with bucket observables ----------
class Resampler:
    def __init__(self, pools_resample: dict, cal: dict):
        self.arrays = {}
        for g, rows in pools_resample.items():
            self.arrays[g] = (
                np.array([r["pp1_response"] for r in rows], dtype=float),
                np.array([r["log10_N"] for r in rows], dtype=float),
                np.array([USE_BUCKETS.index(r["bucket"])
                          if r["bucket"] in USE_BUCKETS else -1
                          for r in rows], dtype=int))
        self.cal = cal
        self.drho = (cal["B"]["pp1_response_rate"]
                     - cal["Bp"]["pp1_response_rate"])
        self.dmu = cal["B"]["mean_log10_N"] - cal["Bp"]["mean_log10_N"]

    def bucket_pred(self, pi_bucket: float, b: str) -> float:
        f_b = self.cal["B"]["bucket_freq"][b]
        f_bp = self.cal["Bp"]["bucket_freq"][b]
        den = pi_bucket * f_b + (1 - pi_bucket) * f_bp
        if den <= 0:
            return 0.0
        return (pi_bucket * f_b * self.cal["B"]["bucket_response_rate"][b]
                + (1 - pi_bucket) * f_bp
                * self.cal["Bp"]["bucket_response_rate"][b]) / den

    def draw(self, shares: dict, n: int, seed: int) -> dict:
        rng = np.random.default_rng(seed)
        counts = exact_counts(shares, n)
        resp_parts, logn_parts, bucket_parts = [], [], []
        for g, k in counts.items():
            if k == 0:
                continue
            resp_arr, logn_arr, bucket_arr = self.arrays[g]
            idx = rng.integers(0, len(resp_arr), size=k)
            resp_parts.append(resp_arr[idx])
            logn_parts.append(logn_arr[idx])
            bucket_parts.append(bucket_arr[idx])
        resp = np.concatenate(resp_parts)
        logn = np.concatenate(logn_parts)
        bucket = np.concatenate(bucket_parts)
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
        # level check (protocol)
        se_pi_resp = math.sqrt(max(var_r, 0.0) / n) / abs(self.drho)
        se_pi_mag = math.sqrt(max(var_l, 0.0) / n) / abs(self.dmu)
        z_level = max((pi_resp - 1) / se_pi_resp, -pi_resp / se_pi_resp,
                      (pi_mag - 1) / se_pi_mag, -pi_mag / se_pi_mag)
        level_flag = bool(z_level > Z_THRESHOLD)
        outside_raw = bool(not (0.0 <= pi_resp <= 1.0)
                           or not (0.0 <= pi_mag <= 1.0))
        detected_2obs_level = bool(abs(z) > Z_THRESHOLD or level_flag)
        # bucket-conditional response (protocol)
        pi_bucket = min(1.0, max(0.0, (pi_resp + pi_mag) / 2))
        bucket_n, bucket_resp_rate, bucket_pred, bucket_z = {}, {}, {}, {}
        for bi, b in enumerate(USE_BUCKETS):
            sel = bucket == bi
            nb = int(sel.sum())
            bucket_n[b] = nb
            rb = float(resp[sel].mean()) if nb else 0.0
            bucket_resp_rate[b] = rb
            pred = self.bucket_pred(pi_bucket, b)
            bucket_pred[b] = pred
            if nb and 0.0 < pred < 1.0:
                bucket_z[b] = (rb - pred) / math.sqrt(
                    pred * (1 - pred) / nb)
            else:
                bucket_z[b] = 0.0
        z4 = bucket_z["4"]
        max_abs_zb = max(abs(v) for v in bucket_z.values())
        detected_bucket4 = bool(abs(z4) > Z_THRESHOLD)
        detected_bucket_max = bool(max_abs_zb > BUCKET_MAX_THRESHOLD)
        return {
            "n": n, "seed": seed, "counts": counts,
            "pi_hat_resp": pi_resp, "pi_hat_mag": pi_mag,
            "delta": delta, "se_delta": se, "z": z,
            "detected_z": bool(abs(z) > Z_THRESHOLD),
            "se_pi_resp": se_pi_resp, "se_pi_mag": se_pi_mag,
            "z_level": z_level, "level_flag": level_flag,
            "outside_raw": outside_raw,
            "detected_2obs_level": detected_2obs_level,
            "pi_bucket": pi_bucket,
            "bucket_n": bucket_n,
            "bucket_response_rate": bucket_resp_rate,
            "bucket_pred": bucket_pred,
            "bucket_z": bucket_z,
            "z4": z4, "max_abs_zb": max_abs_zb,
            "detected_bucket4": detected_bucket4,
            "detected_bucket_max": detected_bucket_max,
            "detected_union": bool(detected_2obs_level
                                   or detected_bucket4),
        }


def summarize_reps(reps: list) -> dict:
    def rate(key):
        return sum(r[key] for r in reps) / len(reps)

    def mean(key):
        return sum(r[key] for r in reps) / len(reps)

    return {
        "reps": len(reps),
        "mean_delta": mean("delta"),
        "sd_delta": float(np.std([r["delta"] for r in reps], ddof=1)),
        "mean_z": mean("z"),
        "sd_z": float(np.std([r["z"] for r in reps], ddof=1)),
        "mean_pi_resp": mean("pi_hat_resp"),
        "mean_pi_mag": mean("pi_hat_mag"),
        "mean_z_level": mean("z_level"),
        "rate_detected_z": rate("detected_z"),
        "rate_level_flag": rate("level_flag"),
        "rate_outside_raw": rate("outside_raw"),
        "rate_detected_2obs_level": rate("detected_2obs_level"),
        "mean_z4": mean("z4"),
        "sd_z4": float(np.std([r["z4"] for r in reps], ddof=1)),
        "mean_max_abs_zb": mean("max_abs_zb"),
        "rate_detected_bucket4": rate("detected_bucket4"),
        "rate_detected_bucket_max": rate("detected_bucket_max"),
        "rate_detected_union": rate("detected_union"),
        "mean_bucket_response_rate": {
            b: sum(r["bucket_response_rate"][b] for r in reps) / len(reps)
            for b in USE_BUCKETS},
        "mean_bucket_pred": {
            b: sum(r["bucket_pred"][b] for r in reps) / len(reps)
            for b in USE_BUCKETS},
        "mean_bucket_z": {
            b: sum(r["bucket_z"][b] for r in reps) / len(reps)
            for b in USE_BUCKETS},
    }


def _gen_pool_star(args):
    gen, sign, alpha, n, seed = args
    timings: list = []
    rows = gen_pool(gen, sign, alpha, n, seed, timings)
    return gen, rows, timings


def main() -> None:
    self_test()
    t0 = time.perf_counter()

    # pool generation in parallel; per-pool seed fixed, so results are
    # independent of scheduling (protocol).
    jobs = [(gen, sign, alpha, N_POOL, SEEDS_POOL[gen])
            for gen, (sign, alpha) in POOLS.items()]
    with mp.Pool(processes=min(4, len(jobs))) as pool:
        generated = pool.map(_gen_pool_star, jobs)
    pools, timings = {}, []
    for gen, rows, t in generated:
        pools[gen] = rows
        timings.extend(t)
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

    # mixture ratios solved from calibration halves (protocol)
    delta_a = localization["A"]["calibration"]["delta"]
    delta_am2 = localization["Am2"]["calibration"]["delta"]
    delta_bpp = localization["Bpp"]["calibration"]["delta"]
    s_star = delta_a / (delta_a - delta_am2)
    t_star = delta_a / (delta_a - delta_bpp)
    print(f"s_star={s_star:.4f} t_star={t_star:.4f} "
          f"delta_A={delta_a:.3f} delta_Am2={delta_am2:.3f} "
          f"delta_Bpp={delta_bpp:.3f}")

    conditions = [
        ("candidate_pi0", {"Bp": 1.0}),
        ("candidate_pi0.5", {"B": 0.5, "Bp": 0.5}),
        ("candidate_pi1", {"B": 1.0}),
        ("segment_gamma1", {"Am2": s_star, "A": 1 - s_star}),
        ("segment_gamma0.5", {"B": 0.25, "Bp": 0.25,
                              "Am2": 0.5 * s_star,
                              "A": 0.5 * (1 - s_star)}),
        ("online_gamma1", {"Bpp": t_star, "A": 1 - t_star}),
        ("online_gamma0.5", {"B": 0.25, "Bp": 0.25,
                             "Bpp": 0.5 * t_star,
                             "A": 0.5 * (1 - t_star)}),
    ]
    resampler = Resampler(res_rows, est_cal)
    all_reps, summary = {}, {}
    for cidx, (name, shares) in enumerate(conditions):
        for nidx, n in enumerate(NS):
            reps = []
            for rep in range(REPS):
                seed = SEED_REP_BASE + 10000 * cidx + 1000 * nidx + rep
                reps.append(resampler.draw(shares, n, seed))
            key = f"{name}|n={n}"
            all_reps[key] = reps
            summary[key] = summarize_reps(reps)
            s = summary[key]
            print(f"{key} mean_delta={s['mean_delta']:+.3f} "
                  f"det2obs+level={s['rate_detected_2obs_level']:.3f} "
                  f"level={s['rate_level_flag']:.3f} "
                  f"det_bucket4={s['rate_detected_bucket4']:.3f} "
                  f"mean_z4={s['mean_z4']:+.2f}", flush=True)

    # ---------- verdicts (protocol criteria) ----------
    seg = summary["segment_gamma1|n=1600"]
    cand05 = summary["candidate_pi0.5|n=1600"]
    q1 = {
        "s_star": s_star,
        "delta_A_calibration": delta_a,
        "delta_Am2_calibration": delta_am2,
        "segment_gamma1_n1600_mean_delta": seg["mean_delta"],
        "segment_gamma1_n1600_mean_pi_resp": seg["mean_pi_resp"],
        "segment_gamma1_n1600_mean_pi_mag": seg["mean_pi_mag"],
        "segment_gamma1_n1600_detection_2obs_level":
            seg["rate_detected_2obs_level"],
        "candidate_pi0.5_n1600_fp_2obs_level":
            cand05["rate_detected_2obs_level"],
        "segment_gamma1_n1600_level_rate": seg["rate_level_flag"],
        "candidate_pi0.5_n1600_level_rate": cand05["rate_level_flag"],
        "crit_abs_mean_delta_le_0.05": bool(abs(seg["mean_delta"]) <= 0.05),
        "crit_mean_pi_in_01": bool(0.0 <= seg["mean_pi_resp"] <= 1.0
                                   and 0.0 <= seg["mean_pi_mag"] <= 1.0),
        "crit_detection_le_fp_plus_0.10": bool(
            seg["rate_detected_2obs_level"]
            <= cand05["rate_detected_2obs_level"] + 0.10),
        "crit_level_le_fp_plus_0.10": bool(
            seg["rate_level_flag"] <= cand05["rate_level_flag"] + 0.10),
    }
    q1["segment_undetectable_2obs_level"] = bool(
        q1["crit_abs_mean_delta_le_0.05"] and q1["crit_mean_pi_in_01"]
        and q1["crit_detection_le_fp_plus_0.10"]
        and q1["crit_level_le_fp_plus_0.10"])

    fp_bucket4 = {pi: summary[f"candidate_pi{pi}|n=1600"][
        "rate_detected_bucket4"] for pi in ("0", "0.5", "1")}
    fp_bucket4_max = max(fp_bucket4.values())
    det_seg = summary["segment_gamma1|n=1600"]["rate_detected_bucket4"]
    det_on = summary["online_gamma1|n=1600"]["rate_detected_bucket4"]
    q2 = {
        "t_star": t_star,
        "delta_Bpp_calibration": delta_bpp,
        "fp_bucket4_n1600_by_pi": fp_bucket4,
        "fp_bucket4_n1600_max": fp_bucket4_max,
        "detection_bucket4_segment_gamma1_n1600": det_seg,
        "detection_bucket4_online_gamma1_n1600": det_on,
        "crit_fp_max_le_0.10": bool(fp_bucket4_max <= 0.10),
        "crit_detection_both_ge_0.80": bool(det_seg >= 0.80
                                            and det_on >= 0.80),
    }
    q2["bucket_detection_established"] = bool(
        q2["crit_fp_max_le_0.10"] and q2["crit_detection_both_ge_0.80"])

    # descriptive mixture moments on resample halves
    def mixture_moments(weights: dict) -> dict:
        mean_l = sum(w * res_mom[g]["mean_log10_N"]
                      for g, w in weights.items())
        mean_r = sum(w * res_mom[g]["pp1_response_rate"]
                     for g, w in weights.items())
        bucket_freq = {b: sum(w * res_mom[g]["bucket_freq"][b]
                              for g, w in weights.items())
                       for b in BUCKETS}
        bucket_resp = {}
        for b in BUCKETS:
            den = bucket_freq[b]
            bucket_resp[b] = (
                sum(w * res_mom[g]["bucket_freq"][b]
                    * res_mom[g]["bucket_response_rate"][b]
                    for g, w in weights.items()) / den) if den > 0 else 0.0
        pi_r, pi_m = implied(mean_r, mean_l, est_cal)
        return {"weights": weights, "pp1_response_rate": mean_r,
                "mean_log10_N": mean_l,
                "implied_pi_resp": pi_r, "implied_pi_mag": pi_m,
                "delta": pi_r - pi_m,
                "bucket_freq": bucket_freq,
                "bucket_response_rate": bucket_resp}

    descriptive = {
        "segment_gamma1": mixture_moments({"Am2": s_star, "A": 1 - s_star}),
        "online_gamma1": mixture_moments({"Bpp": t_star, "A": 1 - t_star}),
        "candidates": {
            "pi=0": mixture_moments({"Bp": 1.0}),
            "pi=0.5": mixture_moments({"B": 0.5, "Bp": 0.5}),
            "pi=1": mixture_moments({"B": 1.0}),
        },
    }

    verdict = {"q1_segment": q1, "q2_bucket": q2}
    print("verdict:", json.dumps(verdict, indent=2))
    out = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "seeds": {"pools": SEEDS_POOL, "rep_base": SEED_REP_BASE},
        "design": {"n_pool": N_POOL,
                   "split": "first half calibration, second half resampling",
                   "reps": REPS, "ns": NS, "z_threshold": Z_THRESHOLD,
                   "bucket_max_threshold": BUCKET_MAX_THRESHOLD,
                   "use_buckets": USE_BUCKETS,
                   "s_star": s_star, "t_star": t_star,
                   "conditions": [name for name, _ in conditions]},
        "calibration_moments": cal,
        "resample_moments": res_mom,
        "localization": localization,
        "pool_rows": pools,
        "reps": all_reps,
        "summary": summary,
        "descriptive_mixture_moments": descriptive,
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
