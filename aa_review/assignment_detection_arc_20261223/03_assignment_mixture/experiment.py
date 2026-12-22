"""Mixture-population experiment: can the generator prior be read
from an unlabeled sample of N, and does plug-in weighted assignment
prediction beat chance across mixture ratios?

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Generation reuses aa-assignment-generator/experiment.py construction
(13-digit factors, p+1 2000-powersmooth planted, B uniform factor
choice vs B' probability proportional to 1/r, q unplanted prime).
Estimators use only N-derived observables + reference calibration:
  E_local: MLE over pi grid from (P bucket, Jacobi(12,N)) categories
  E_mag:   linear inversion of mean log10(N)
  E_pp1:   linear inversion of PP1 single-P response rate (primary)
Prediction: per-P-bucket majority under mixture pi (oracle / plug-in).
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
PI_LEVELS = [0.0, 0.25, 0.5, 0.75, 1.0]
REPLICATES = 12
N_EST = 400
N_TEST = 400
N_REF = 2000
SEED_REF_B = 20261240
SEED_REF_BP = 20261241
SEED_MIX_BASE = 20261300  # + 100*level_idx + rep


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


def gen_item(rng: random.Random, gen: str, timings: list) -> dict:
    """gen in {'B','Bp'}. Returns row with N-observables + eval-only truth."""
    p, exps = smooth_pp1_prime(rng, weighted=(gen == "Bp"))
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
        "p_mod_12": p % 12,
        "three_divides_p_plus_1": int(p % 3 == 2),
        "four_divides_p_plus_1": int(p % 4 == 3),
        "jacobi12_p": jacobi(12, p),
        "jacobi5_p": jacobi(5, p),
        "pp1_first_class": cls, "pp1_step": res["step"],
        # N-only observables (estimator/predictor inputs)
        "N": str(N), "P": P, "bucket": p_bucket(P),
        "jacobi12_N": jacobi(12, N),
        "jacobi5_N": jacobi(5, N),
        "log10_N": math.log10(N),
        "pp1_response": int(res["gcd"] > 1),
    }


def gen_reference(gen: str, seed: int, timings: list) -> list:
    rng = random.Random(seed)
    return [gen_item(rng, gen, timings) for _ in range(N_REF)]


def gen_mixture(pi: float, seed: int, timings: list):
    rng = random.Random(seed)
    est, test = [], []
    for target, n in ((est, N_EST), (test, N_TEST)):
        for _ in range(n):
            gen = "B" if rng.random() < pi else "Bp"
            target.append(gen_item(rng, gen, timings))
    return est, test


# ---------- calibration from reference populations ----------
def calibrate(refB: list, refBp: list) -> dict:
    cal = {}
    for name, rows in (("B", refB), ("Bp", refBp)):
        n = len(rows)
        cells = Counter((r["bucket"], r["jacobi12_N"]) for r in rows)
        cal[name] = {
            "n": n,
            "local_cell_prob": {
                f"{b}|{s}": (cells.get((b, s), 0) + 1) / (n + 14)
                for b in BUCKETS for s in (-1, 1)},
            "mean_log10_N": sum(r["log10_N"] for r in rows) / n,
            "pp1_response_rate": sum(r["pp1_response"] for r in rows) / n,
            "bucket_freq": {b: sum(1 for r in rows if r["bucket"] == b) / n
                            for b in BUCKETS},
            "bucket_label_rate": {},
            "label_rate": sum(r["y"] for r in rows) / n,
            "P3_rate": sum(1 for r in rows if r["P"] == 3) / n,
            "jacobi12_N_minus1_rate":
                sum(1 for r in rows if r["jacobi12_N"] == -1) / n,
        }
        for b in BUCKETS:
            sel = [r for r in rows if r["bucket"] == b]
            # buckets 7,8 are unreachable (Jacobi identities, see PROTOCOL
            # addendum): freq 0, placeholder rate 0.5 contributes nothing.
            cal[name]["bucket_label_rate"][b] = (
                sum(r["y"] for r in sel) / len(sel)) if sel else 0.5
    return cal


# ---------- estimators (inputs: N-observables of est sample only) ----------
def clip01(x: float) -> float:
    return min(1.0, max(0.0, x))


def est_local(est: list, cal: dict) -> float:
    cells = Counter((r["bucket"], r["jacobi12_N"]) for r in est)
    best_pi, best_ll = 0.0, None
    for i in range(101):
        pi = i / 100
        ll = 0.0
        for (b, s), c in cells.items():
            key = f"{b}|{s}"
            prob = pi * cal["B"]["local_cell_prob"][key] \
                + (1 - pi) * cal["Bp"]["local_cell_prob"][key]
            ll += c * math.log(prob)
        if best_ll is None or ll > best_ll:
            best_ll, best_pi = ll, pi
    return best_pi


def est_mag(est: list, cal: dict) -> float:
    mean = sum(r["log10_N"] for r in est) / len(est)
    return clip01((mean - cal["Bp"]["mean_log10_N"])
                  / (cal["B"]["mean_log10_N"] - cal["Bp"]["mean_log10_N"]))


def est_pp1(est: list, cal: dict) -> float:
    rate = sum(r["pp1_response"] for r in est) / len(est)
    return clip01((rate - cal["Bp"]["pp1_response_rate"])
                  / (cal["B"]["pp1_response_rate"]
                     - cal["Bp"]["pp1_response_rate"]))


# ---------- prediction ----------
def bucket_predictions(pi: float, cal: dict) -> dict:
    pred = {}
    for b in BUCKETS:
        num = pi * cal["B"]["bucket_freq"][b] \
            * cal["B"]["bucket_label_rate"][b] \
            + (1 - pi) * cal["Bp"]["bucket_freq"][b] \
            * cal["Bp"]["bucket_label_rate"][b]
        den = pi * cal["B"]["bucket_freq"][b] \
            + (1 - pi) * cal["Bp"]["bucket_freq"][b]
        pred[b] = 1 if (num / den if den > 0 else 0.0) > 0.5 else 0
    return pred


def mixed_label_rate(pi: float, cal: dict) -> float:
    return pi * cal["B"]["label_rate"] + (1 - pi) * cal["Bp"]["label_rate"]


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


def jacobi12_decomp(rows: list) -> dict:
    n = len(rows)
    joint = Counter((r["three_divides_p_plus_1"],
                     r["four_divides_p_plus_1"]) for r in rows)
    xor_match = sum(
        1 for r in rows
        if (r["jacobi12_p"] == -1)
        == bool(r["three_divides_p_plus_1"]
                ^ r["four_divides_p_plus_1"]))
    return {
        "n": n,
        "p_mod_12_distribution": {
            str(k): Counter(r["p_mod_12"] for r in rows).get(k, 0)
            for k in (1, 5, 7, 11)},
        "three_divides_p_plus_1_rate":
            sum(r["three_divides_p_plus_1"] for r in rows) / n,
        "four_divides_p_plus_1_rate":
            sum(r["four_divides_p_plus_1"] for r in rows) / n,
        "joint_neither_3only_4only_both": [
            joint.get((0, 0), 0), joint.get((1, 0), 0),
            joint.get((0, 1), 0), joint.get((1, 1), 0)],
        "jacobi12_p_minus1_rate":
            sum(1 for r in rows if r["jacobi12_p"] == -1) / n,
        "xor_identity_match": xor_match,
    }


def self_test() -> None:
    assert jacobi(5, 11) == 1 and jacobi(5, 13) == -1
    # Jacobi(12,p) XOR identity on small primes > 3
    for p in primes_upto(500):
        if p > 3:
            assert (jacobi(12, p) == -1) == bool((p % 3 == 2) ^ (p % 4 == 3))
    rng = random.Random(1)
    draws = Counter(choose_factor(rng, True) for _ in range(20000))
    assert draws[2] > draws[1999] * 100


def main() -> None:
    self_test()
    t0 = time.perf_counter()
    timings: list = []
    refB = gen_reference("B", SEED_REF_B, timings)
    print("ref B done", flush=True)
    refBp = gen_reference("Bp", SEED_REF_BP, timings)
    print("ref Bp done", flush=True)
    cal = calibrate(refB, refBp)

    levels = []
    for idx, pi in enumerate(PI_LEVELS):
        reps = []
        for rep in range(REPLICATES):
            seed = SEED_MIX_BASE + 100 * idx + rep
            est, test = gen_mixture(pi, seed, timings)
            pi_hat = {"E_local": est_local(est, cal),
                      "E_mag": est_mag(est, cal),
                      "E_pp1": est_pp1(est, cal)}
            predictors = {}
            for name, pi_used in (("oracle", pi),
                                  ("plugin_E_pp1", pi_hat["E_pp1"]),
                                  ("plugin_E_local", pi_hat["E_local"]),
                                  ("plugin_E_mag", pi_hat["E_mag"]),
                                  ("B_majority_pi1", 1.0),
                                  ("Bp_majority_pi0", 0.0)):
                bp = bucket_predictions(pi_used, cal)
                predictors[name] = score(test, lambda r, bp=bp: bp[r["bucket"]])
            for name, pi_used in (("constant_oracle", pi),
                                  ("constant_E_pp1", pi_hat["E_pp1"])):
                c = 1 if mixed_label_rate(pi_used, cal) > 0.5 else 0
                predictors[name] = score(test, lambda r, c=c: c)
            predictors["naive_B_rule_P3"] = score(
                test, lambda r: 1 if r["P"] == 3 else 0)
            reps.append({
                "rep": rep, "seed": seed,
                "est_realized_B_fraction":
                    sum(1 for r in est if r["gen"] == "B") / len(est),
                "test_realized_B_fraction":
                    sum(1 for r in test if r["gen"] == "B") / len(test),
                "pi_hat": pi_hat,
                "est_observables": {
                    "pp1_response_rate":
                        sum(r["pp1_response"] for r in est) / len(est),
                    "mean_log10_N":
                        sum(r["log10_N"] for r in est) / len(est),
                    "P3_rate": sum(1 for r in est if r["P"] == 3) / len(est),
                    "jacobi12_N_minus1_rate":
                        sum(1 for r in est if r["jacobi12_N"] == -1) / len(est),
                },
                "predictors": predictors,
                "est_rows": est, "test_rows": test,
            })
            print(f"pi={pi} rep={rep} pi_hat={pi_hat}", flush=True)
        levels.append({"pi": pi, "replicates": reps})

    # ---------- aggregate + verdict per pre-registered criteria ----------
    def mae(est_name):
        errs = [abs(rep["pi_hat"][est_name] - lv["pi"])
                for lv in levels for rep in lv["replicates"]]
        return sum(errs) / len(errs)

    def level_bias(est_name, lv):
        return sum(rep["pi_hat"][est_name] for rep in lv["replicates"]) \
            / len(lv["replicates"]) - lv["pi"]

    def pooled_acc(pred_name, lv):
        k = sum(rep["predictors"][pred_name]["correct"]
                for rep in lv["replicates"])
        n = sum(rep["predictors"][pred_name]["n"] for rep in lv["replicates"])
        return {"correct": k, "n": n, "acc": k / n, "ci95": wilson_ci(k, n)}

    pred_names = ["oracle", "plugin_E_pp1", "plugin_E_local", "plugin_E_mag",
                  "constant_oracle", "constant_E_pp1", "naive_B_rule_P3",
                  "B_majority_pi1", "Bp_majority_pi0"]
    level_summary = []
    for lv in levels:
        level_summary.append({
            "pi": lv["pi"],
            "pi_hat_mean": {e: sum(rep["pi_hat"][e]
                                   for rep in lv["replicates"]) / REPLICATES
                            for e in ("E_local", "E_mag", "E_pp1")},
            "pi_hat_mae": {e: sum(abs(rep["pi_hat"][e] - lv["pi"])
                                  for rep in lv["replicates"]) / REPLICATES
                           for e in ("E_local", "E_mag", "E_pp1")},
            "pooled_predictors": {p: pooled_acc(p, lv) for p in pred_names},
        })

    mae_pp1, mae_local, mae_mag = mae("E_pp1"), mae("E_local"), mae("E_mag")
    crit1 = mae_pp1 <= 0.15 and all(
        abs(level_bias("E_pp1", lv)) <= 0.10 for lv in levels)
    crit2 = mae_local >= 0.20 and (mae_local - mae_pp1) >= 0.10
    oracle_accs = [ls["pooled_predictors"]["oracle"]["acc"]
                   for ls in level_summary]
    plugin_accs = [ls["pooled_predictors"]["plugin_E_pp1"]["acc"]
                   for ls in level_summary]
    # pooled degradation oracle - plugin across all levels
    tot_o = sum(ls["pooled_predictors"]["oracle"]["correct"]
                for ls in level_summary)
    tot_p = sum(ls["pooled_predictors"]["plugin_E_pp1"]["correct"]
                for ls in level_summary)
    tot_n = sum(ls["pooled_predictors"]["oracle"]["n"]
                for ls in level_summary)
    degradation = (tot_o - tot_p) / tot_n
    naive_gap = [ls["pooled_predictors"]["plugin_E_pp1"]["acc"]
                 - ls["pooled_predictors"]["naive_B_rule_P3"]["acc"]
                 for ls in level_summary if ls["pi"] <= 0.5]
    crit3 = (all(a > 0.55 for a in oracle_accs)
             and all(a > 0.55 for a in plugin_accs)
             and degradation <= 0.02
             and all(g >= 0.05 for g in naive_gap))

    verdict = {
        "criterion1_pp1_estimation": {
            "met": crit1, "mae_E_pp1": mae_pp1,
            "level_bias_E_pp1": [level_bias("E_pp1", lv) for lv in levels]},
        "criterion2_local_unmanifested": {
            "met": crit2, "mae_E_local": mae_local,
            "mae_local_minus_pp1": mae_local - mae_pp1},
        "criterion3_weighted_prediction": {
            "met": crit3, "oracle_acc_by_level": oracle_accs,
            "plugin_E_pp1_acc_by_level": plugin_accs,
            "pooled_degradation_oracle_minus_plugin": degradation,
            "plugin_minus_naive_at_pi_le_0.5": naive_gap},
        "mae_E_mag_secondary": mae_mag,
    }
    print("verdict:", json.dumps(verdict, indent=2))

    out = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-22",
        "seeds": {"ref_B": SEED_REF_B, "ref_Bp": SEED_REF_BP,
                  "mixture_base": SEED_MIX_BASE,
                  "mixture_rule": "20261300 + 100*level_idx + rep"},
        "design": {"pi_levels": PI_LEVELS, "replicates": REPLICATES,
                   "n_est": N_EST, "n_test": N_TEST, "n_ref": N_REF},
        "calibration": cal,
        "reference_rows": {"B": refB, "Bp": refBp},
        "jacobi12_decomposition": {"B": jacobi12_decomp(refB),
                                   "Bp": jacobi12_decomp(refBp)},
        "levels": levels,
        "level_summary": level_summary,
        "verdict": verdict,
    }
    text = json.dumps(out, indent=2, ensure_ascii=False)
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
