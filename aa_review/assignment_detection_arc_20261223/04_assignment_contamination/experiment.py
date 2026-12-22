"""Third-generator contamination experiment: how does mixture-ratio
estimation break when the generator candidate set itself is unknown?

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Candidate set assumed by estimators: {B uniform, B' prob ~ 1/r}, both
p+1 2000-powersmooth planted. Contaminants outside the candidate set:
B'' (same planted structure, prob ~ r) and A (p-1 planted, uniform).
Estimators use ONLY B/B' reference calibration, as in the mixture
experiment: pi_hat_resp (PP1 response-rate inversion), pi_hat_mag
(mean log10 N inversion), plug-in weighted per-P-bucket majority.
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
REPLICATES = 12
N_EST = 400
N_TEST = 400
N_REF = 2000
SEEDS_REF = {"B": 20261440, "Bp": 20261441, "Bpp": 20261442, "A": 20261443}
GAMMA_BPP = [0.0, 0.25, 0.5, 0.75, 1.0]
GAMMA_A = [0.5, 1.0]
SEED_BPP_BASE = 20261500  # + 100*level_idx + rep
SEED_A_BASE = 20261600    # + 100*level_idx + rep
D_THRESHOLD = 0.20

# gen -> (sign, weight mode); sign +1: m = p+1 planted; -1: m = p-1 planted
GENS = {
    "B": (+1, "uniform"),
    "Bp": (+1, "inv"),
    "Bpp": (+1, "linear"),
    "A": (-1, "uniform"),
}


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


def _cumulative(weights):
    cum, acc = [], 0.0
    for w in weights:
        acc += w
        cum.append(acc)
    return cum, acc


_CUM = {
    "inv": _cumulative([1.0 / r for r in SMALL]),
    "linear": _cumulative([float(r) for r in SMALL]),
}


def choose_factor(rng: random.Random, mode: str) -> int:
    if mode == "uniform":
        return rng.choice(SMALL)
    cum, total = _CUM[mode]
    x = rng.random() * total
    lo, hi = 0, len(cum) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if cum[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return SMALL[lo]


def smooth_prime(rng: random.Random, sign: int, mode: str):
    lo, hi = 10 ** (DIGITS - 1), 10 ** DIGITS
    while True:
        m, exps = 2, {2: 1}
        while m < lo:
            r = choose_factor(rng, mode)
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


def gen_item(rng: random.Random, gen: str, timings: list) -> dict:
    sign, mode = GENS[gen]
    p, _exps = smooth_prime(rng, sign, mode)
    q = random_prime(DIGITS, rng)
    while q == p:
        q = random_prime(DIGITS, rng)
    N = p * q
    P = first_P(N)
    sign_p = jacobi(P * P - 4, p)
    sign_q = jacobi(P * P - 4, q)
    assert sign_p * sign_q == -1
    y = 1 if sign_p == -1 else 0
    res = readout_pp1(N, P)
    timings.append(res["seconds"])
    cls = [name for name, f in (("p", p), ("q", q))
           if res["gcd"] > 1 and res["gcd"] % f == 0]
    return {
        # evaluation-only truth
        "gen": gen, "p": str(p), "q": str(q), "y": y,
        "jacobi5_p": jacobi(5, p),
        "jacobi12_p": jacobi(12, p),
        "five_divides_p_plus_1": int((p + 1) % 5 == 0),
        "five_divides_p_minus_1": int((p - 1) % 5 == 0),
        "pp1_first_class": cls, "pp1_step": res["step"],
        # N-only observables (estimator/predictor inputs)
        "N": str(N), "P": P, "bucket": p_bucket(P),
        "log10_N": math.log10(N),
        "pp1_response": int(res["gcd"] > 1),
    }


def gen_reference(gen: str, seed: int, timings: list) -> list:
    rng = random.Random(seed)
    return [gen_item(rng, gen, timings) for _ in range(N_REF)]


def gen_contaminated(contaminant: str, gamma: float, seed: int,
                     timings: list):
    """Composition B=(1-gamma)/2, Bp=(1-gamma)/2, contaminant=gamma."""
    rng = random.Random(seed)
    est, test = [], []
    for target, n in ((est, N_EST), (test, N_TEST)):
        for _ in range(n):
            u = rng.random()
            if u < gamma:
                gen = contaminant
            elif u < gamma + (1 - gamma) / 2:
                gen = "B"
            else:
                gen = "Bp"
            target.append(gen_item(rng, gen, timings))
    return est, test


# ---------- calibration ----------
def calibrate_one(rows: list) -> dict:
    n = len(rows)
    cal = {
        "n": n,
        "mean_log10_N": sum(r["log10_N"] for r in rows) / n,
        "pp1_response_rate": sum(r["pp1_response"] for r in rows) / n,
        "bucket_freq": {b: sum(1 for r in rows if r["bucket"] == b) / n
                        for b in BUCKETS},
        "bucket_label_rate": {},
        "label_rate": sum(r["y"] for r in rows) / n,
        "P3_rate": sum(1 for r in rows if r["P"] == 3) / n,
        "P_distribution": {b: sum(1 for r in rows if r["bucket"] == b)
                           for b in BUCKETS},
        "jacobi5_p_minus1_rate":
            sum(1 for r in rows if r["jacobi5_p"] == -1) / n,
        "jacobi12_p_minus1_rate":
            sum(1 for r in rows if r["jacobi12_p"] == -1) / n,
        "five_divides_p_plus_1_rate":
            sum(r["five_divides_p_plus_1"] for r in rows) / n,
        "five_divides_p_minus_1_rate":
            sum(r["five_divides_p_minus_1"] for r in rows) / n,
        "pp1_first_class_counts": dict(Counter(
            ",".join(r["pp1_first_class"]) or "none" for r in rows)),
    }
    for b in BUCKETS:
        sel = [r for r in rows if r["bucket"] == b]
        cal["bucket_label_rate"][b] = (
            sum(r["y"] for r in sel) / len(sel)) if sel else 0.5
    return cal


# ---------- estimators (B/B' calibration only) ----------
def clip01(x: float) -> float:
    return min(1.0, max(0.0, x))


def estimate(est: list, cal: dict) -> dict:
    rate = sum(r["pp1_response"] for r in est) / len(est)
    mean = sum(r["log10_N"] for r in est) / len(est)
    pi_resp = (rate - cal["Bp"]["pp1_response_rate"]) / (
        cal["B"]["pp1_response_rate"] - cal["Bp"]["pp1_response_rate"])
    pi_mag = (mean - cal["Bp"]["mean_log10_N"]) / (
        cal["B"]["mean_log10_N"] - cal["Bp"]["mean_log10_N"])
    return {
        "pi_hat_resp": pi_resp,
        "pi_hat_mag": pi_mag,
        "pi_hat_resp_clipped": clip01(pi_resp),
        "pi_hat_mag_clipped": clip01(pi_mag),
        "discrepancy_D": abs(pi_resp - pi_mag),
        "discrepancy_D_clipped": abs(clip01(pi_resp) - clip01(pi_mag)),
        "est_pp1_response_rate": rate,
        "est_mean_log10_N": mean,
    }


# ---------- prediction ----------
def bucket_predictions(weights: dict, cal: dict) -> dict:
    pred = {}
    for b in BUCKETS:
        num = sum(w * cal[g]["bucket_freq"][b]
                  * cal[g]["bucket_label_rate"][b]
                  for g, w in weights.items())
        den = sum(w * cal[g]["bucket_freq"][b] for g, w in weights.items())
        pred[b] = 1 if (num / den if den > 0 else 0.0) > 0.5 else 0
    return pred


def mixed_label_rate(weights: dict, cal: dict) -> float:
    return sum(w * cal[g]["label_rate"] for g, w in weights.items())


def score(test: list, pred_fn) -> dict:
    correct = sum(1 for r in test if pred_fn(r) == r["y"])
    tp = sum(1 for r in test if pred_fn(r) == 1 and r["y"] == 1)
    fn = sum(1 for r in test if pred_fn(r) == 0 and r["y"] == 1)
    tn = sum(1 for r in test if pred_fn(r) == 0 and r["y"] == 0)
    fp = sum(1 for r in test if pred_fn(r) == 1 and r["y"] == 0)
    bal = 0.5 * ((tp / (tp + fn) if tp + fn else 0.0)
                 + (tn / (tn + fp) if tn + fp else 0.0))
    return {"correct": correct, "n": len(test),
            "acc": correct / len(test), "balanced_acc": bal}


def auc(pos: list, neg: list) -> float:
    """Mann-Whitney AUC with ties counted 0.5."""
    wins = 0.0
    for x in pos:
        for y in neg:
            wins += 1.0 if x > y else (0.5 if x == y else 0.0)
    return wins / (len(pos) * len(neg))


def self_test() -> None:
    assert jacobi(5, 11) == 1 and jacobi(5, 13) == -1
    rng = random.Random(1)
    draws_inv = Counter(choose_factor(rng, "inv") for _ in range(20000))
    assert draws_inv[2] > draws_inv[1999] * 100
    rng = random.Random(2)
    draws_lin = Counter(choose_factor(rng, "linear") for _ in range(20000))
    assert draws_lin[1999] > draws_lin[2] * 100


def run_levels(contaminant: str, gammas: list, seed_base: int,
               cal: dict, timings: list) -> list:
    levels = []
    for idx, gamma in enumerate(gammas):
        true_B_share = (1 - gamma) / 2
        reps = []
        for rep in range(REPLICATES):
            seed = seed_base + 100 * idx + rep
            est, test = gen_contaminated(contaminant, gamma, seed, timings)
            est_out = estimate(est, cal)
            plugin_w = {"B": est_out["pi_hat_resp_clipped"],
                        "Bp": 1 - est_out["pi_hat_resp_clipped"]}
            oracle_w = {"B": (1 - gamma) / 2, "Bp": (1 - gamma) / 2,
                        contaminant: gamma}
            predictors = {}
            for name, w in (("plugin", plugin_w), ("oracle", oracle_w)):
                bp = bucket_predictions(w, cal)
                predictors[name] = score(
                    test, lambda r, bp=bp: bp[r["bucket"]])
            c = 1 if mixed_label_rate(oracle_w, cal) > 0.5 else 0
            predictors["constant_oracle"] = score(test, lambda r, c=c: c)
            predictors["naive_B_rule_P3"] = score(
                test, lambda r: 1 if r["P"] == 3 else 0)
            reps.append({
                "rep": rep, "seed": seed,
                "est_realized_fractions": {
                    g: sum(1 for r in est if r["gen"] == g) / len(est)
                    for g in ("B", "Bp", contaminant)},
                "test_realized_fractions": {
                    g: sum(1 for r in test if r["gen"] == g) / len(test)
                    for g in ("B", "Bp", contaminant)},
                "estimate": est_out,
                "predictors": predictors,
                "est_rows": est, "test_rows": test,
            })
            print(f"{contaminant} gamma={gamma} rep={rep} "
                  f"pi_resp={est_out['pi_hat_resp']:.3f} "
                  f"pi_mag={est_out['pi_hat_mag']:.3f} "
                  f"D={est_out['discrepancy_D']:.3f}", flush=True)
        levels.append({"contaminant": contaminant, "gamma": gamma,
                       "true_B_share": true_B_share, "replicates": reps})
    return levels


def level_summary(levels: list) -> list:
    out = []
    for lv in levels:
        reps = lv["replicates"]
        true_share = lv["true_B_share"]
        entry = {"contaminant": lv["contaminant"], "gamma": lv["gamma"],
                 "true_B_share": true_share}
        for key in ("pi_hat_resp", "pi_hat_mag",
                    "pi_hat_resp_clipped", "pi_hat_mag_clipped"):
            vals = [r["estimate"][key] for r in reps]
            entry[key] = {
                "mean": sum(vals) / len(vals),
                "bias_vs_true_B_share": sum(vals) / len(vals) - true_share,
                "mae_vs_true_B_share":
                    sum(abs(v - true_share) for v in vals) / len(vals),
            }
        ds = [r["estimate"]["discrepancy_D"] for r in reps]
        entry["discrepancy_D"] = {
            "mean": sum(ds) / len(ds),
            "values": ds,
            "detection_rate_D_gt_0.20":
                sum(1 for d in ds if d > D_THRESHOLD) / len(ds),
        }
        entry["pooled_predictors"] = {}
        for name in ("plugin", "oracle", "constant_oracle",
                     "naive_B_rule_P3"):
            k = sum(r["predictors"][name]["correct"] for r in reps)
            n = sum(r["predictors"][name]["n"] for r in reps)
            entry["pooled_predictors"][name] = {
                "correct": k, "n": n, "acc": k / n,
                "ci95": wilson_ci(k, n)}
        out.append(entry)
    return out


def main() -> None:
    self_test()
    t0 = time.perf_counter()
    timings: list = []
    refs = {}
    for gen in ("B", "Bp", "Bpp", "A"):
        refs[gen] = gen_reference(gen, SEEDS_REF[gen], timings)
        print(f"ref {gen} done", flush=True)
    cal = {gen: calibrate_one(rows) for gen, rows in refs.items()}

    # contaminant localization in implied-pi space (B/B' calibration only)
    localization = {}
    for gen in ("B", "Bp", "Bpp", "A"):
        pi_r = (cal[gen]["pp1_response_rate"]
                - cal["Bp"]["pp1_response_rate"]) / (
                    cal["B"]["pp1_response_rate"]
                    - cal["Bp"]["pp1_response_rate"])
        pi_m = (cal[gen]["mean_log10_N"] - cal["Bp"]["mean_log10_N"]) / (
            cal["B"]["mean_log10_N"] - cal["Bp"]["mean_log10_N"])
        proj = (pi_r + pi_m) / 2
        diff = abs(pi_r - pi_m)
        if diff > D_THRESHOLD:
            cls = "off_line"
        elif 0.0 <= proj <= 1.0:
            cls = "on_segment_mimic"
        else:
            cls = "on_line_extension_mimic"
        localization[gen] = {
            "implied_pi_resp": pi_r, "implied_pi_mag": pi_m,
            "projection": proj, "abs_diff": diff, "classification": cls}

    levels_bpp = run_levels("Bpp", GAMMA_BPP, SEED_BPP_BASE, cal, timings)
    levels_a = run_levels("A", GAMMA_A, SEED_A_BASE, cal, timings)
    summary_bpp = level_summary(levels_bpp)
    summary_a = level_summary(levels_a)

    # ---------- verdict per pre-registered criteria ----------
    def by_gamma(summary, gamma):
        return next(s for s in summary if s["gamma"] == gamma)

    gamma0 = by_gamma(summary_bpp, 0.0)
    control_ok = (abs(gamma0["pi_hat_resp"]["bias_vs_true_B_share"]) <= 0.10
                  and abs(gamma0["pi_hat_mag"]["bias_vs_true_B_share"]) <= 0.10)
    crit1_resp = any(
        abs(by_gamma(summary_bpp, g)["pi_hat_resp"]["bias_vs_true_B_share"])
        > 0.15 for g in (0.5, 1.0))
    crit1_mag = any(
        abs(by_gamma(summary_bpp, g)["pi_hat_mag"]["bias_vs_true_B_share"])
        > 0.15 for g in (0.5, 1.0))

    d_neg = gamma0["discrepancy_D"]["values"]
    d_pos_bpp = [d for g in (0.5, 0.75, 1.0)
                  for d in by_gamma(summary_bpp, g)["discrepancy_D"]["values"]]
    d_pos_a = [d for s in summary_a
               for d in s["discrepancy_D"]["values"]]
    auc_bpp = auc(d_pos_bpp, d_neg)
    auc_a = auc(d_pos_a, d_neg)
    fp_rate = gamma0["discrepancy_D"]["detection_rate_D_gt_0.20"]
    det05_bpp = by_gamma(summary_bpp, 0.5)["discrepancy_D"][
        "detection_rate_D_gt_0.20"]
    crit2_bpp = auc_bpp >= 0.80 and det05_bpp >= 0.5 and fp_rate <= 0.25
    det05_a = by_gamma(summary_a, 0.5)["discrepancy_D"][
        "detection_rate_D_gt_0.20"]
    crit2_a = auc_a >= 0.80 and det05_a >= 0.5 and fp_rate <= 0.25

    def breakage(summary, gammas):
        plugin_k = sum(by_gamma(summary, g)["pooled_predictors"]["plugin"]
                       ["correct"] for g in gammas)
        oracle_k = sum(by_gamma(summary, g)["pooled_predictors"]["oracle"]
                       ["correct"] for g in gammas)
        const_k = sum(by_gamma(summary, g)["pooled_predictors"]
                      ["constant_oracle"]["correct"] for g in gammas)
        n = sum(by_gamma(summary, g)["pooled_predictors"]["plugin"]["n"]
                for g in gammas)
        plugin_acc, oracle_acc, const_acc = plugin_k / n, oracle_k / n, \
            const_k / n
        return {
            "gammas": gammas, "n": n,
            "plugin_acc": plugin_acc, "oracle_acc": oracle_acc,
            "constant_acc": const_acc,
            "oracle_minus_plugin": oracle_acc - plugin_acc,
            "broken": bool(plugin_acc < const_acc or plugin_acc < 0.55
                           or (oracle_acc - plugin_acc) > 0.05),
        }

    break_bpp = breakage(summary_bpp, [0.5, 0.75, 1.0])
    break_a = breakage(summary_a, [0.5, 1.0])

    verdict = {
        "control_gamma0_bias_within_0.10": control_ok,
        "criterion1_estimation_breaks_Bpp": {
            "resp": crit1_resp, "mag": crit1_mag,
            "bias_resp_by_gamma": {
                str(s["gamma"]): s["pi_hat_resp"]["bias_vs_true_B_share"]
                for s in summary_bpp},
            "bias_mag_by_gamma": {
                str(s["gamma"]): s["pi_hat_mag"]["bias_vs_true_B_share"]
                for s in summary_bpp},
            "bias_resp_A_by_gamma": {
                str(s["gamma"]): s["pi_hat_resp"]["bias_vs_true_B_share"]
                for s in summary_a},
            "bias_mag_A_by_gamma": {
                str(s["gamma"]): s["pi_hat_mag"]["bias_vs_true_B_share"]
                for s in summary_a},
        },
        "criterion2_discrepancy_detection": {
            "threshold_D": D_THRESHOLD,
            "false_positive_rate_gamma0": fp_rate,
            "Bpp": {"auc_gamma_ge_0.5_vs_0": auc_bpp,
                    "detection_rate_gamma_0.5": det05_bpp,
                    "detectable": crit2_bpp},
            "A_secondary": {"auc_gamma_ge_0.5_vs_0": auc_a,
                            "detection_rate_gamma_0.5": det05_a,
                            "detectable": crit2_a},
        },
        "criterion3_prediction_breakage": {
            "Bpp": break_bpp, "A_secondary": break_a},
        "criterion4_localization": localization,
    }
    print("verdict:", json.dumps(verdict, indent=2))

    out = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "seeds": {"reference": SEEDS_REF,
                  "Bpp_mixture_base": SEED_BPP_BASE,
                  "A_mixture_base": SEED_A_BASE,
                  "mixture_rule": "base + 100*level_idx + rep"},
        "design": {"gamma_Bpp": GAMMA_BPP, "gamma_A": GAMMA_A,
                   "replicates": REPLICATES, "n_est": N_EST,
                   "n_test": N_TEST, "n_ref": N_REF,
                   "candidate_internal_pi": 0.5},
        "calibration": cal,
        "localization": localization,
        "reference_rows": refs,
        "levels_Bpp": levels_bpp,
        "levels_A": levels_a,
        "summary_Bpp": summary_bpp,
        "summary_A": summary_a,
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
