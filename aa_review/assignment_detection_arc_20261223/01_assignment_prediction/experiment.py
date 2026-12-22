"""Assignment-prediction blind test: can the PP1 background assignment
(which side gets which group, via Jacobi sign) be predicted from N alone?

Protocol: PROTOCOL.md (pre-registered 2026-12-22, before running).
Label = Legendre(D, designated side), D = P^2-4, P = first integer >=3
with Jacobi(D, N) = -1. Features are computed from N only; factors are
evaluation truth (training labels / scoring) and never enter features.
Primary model: L2 logistic regression (numpy/scipy L-BFGS-B; sklearn
unavailable in this environment), all 118 features, alpha=10 fixed.
"""
from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).parent
DIGITS = 13
N_TRAIN = 800
N_TEST = 800
SEED_TRAIN = 20261226
SEED_TEST = 20261227
SEED_SHUFFLE = 20261228
POP_OFFSET = {"R": 0, "A": 1, "B": 2}
ALPHA = 10.0  # L2 penalty: sum logloss + (ALPHA/2)||w||^2, intercept free


# ---------- basic number theory (self-contained, as in aa-findability-relation) ----------

def primes_upto(n: int) -> list[int]:
    sieve = bytearray(b"\x01") * (n + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i :: i] = b"\x00" * len(sieve[i * i :: i])
    return [i for i, v in enumerate(sieve) if v]


_SMALL_PRIMES = primes_upto(100)


def is_probable_prime(n: int, rng: random.Random) -> bool:
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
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


def smooth_shifted_prime(digits: int, shift: int, rng: random.Random) -> int:
    """Prime p with p+shift 2000-powersmooth (shift=-1 or +1).
    Same construction as aa-portfolio / aa-findability-relation."""
    lo, hi = 10 ** (digits - 1), 10 ** digits
    small = primes_upto(2000)
    while True:
        m, exps = 2, {2: 1}
        while m < lo:
            r = rng.choice(small)
            e = exps.get(r, 0) + 1
            if r ** e > 2000:
                continue
            if m * r >= hi:
                continue
            m *= r
            exps[r] = e
        p = m - shift  # p + shift = m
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


def legendre(a: int, p: int) -> int:
    a %= p
    if a == 0:
        return 0
    return 1 if pow(a, (p - 1) // 2, p) == 1 else -1


# ---------- populations ----------

def generate(pop: str, n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        if pop == "R":
            p = random_prime(DIGITS, rng)
            q = random_prime(DIGITS, rng)
            while q == p:
                q = random_prime(DIGITS, rng)
            designated, other = min(p, q), max(p, q)
        elif pop == "A":
            designated = smooth_shifted_prime(DIGITS, -1, rng)
            other = random_prime(DIGITS, rng)
            while other == designated:
                other = random_prime(DIGITS, rng)
        elif pop == "B":
            designated = smooth_shifted_prime(DIGITS, +1, rng)
            other = random_prime(DIGITS, rng)
            while other == designated:
                other = random_prime(DIGITS, rng)
        else:
            raise ValueError(pop)
        N = designated * other
        P = 3
        while jacobi(P * P - 4, N) != -1:
            P += 1
        D = P * P - 4
        label = legendre(D, designated)
        assert label in (1, -1)
        assert legendre(D, other) == -label  # Jacobi(D,N)=-1 => opposite signs
        out.append({"pop": pop, "N": N, "P": P, "D": D, "label": label,
                    "designated_eval_only": designated, "other_eval_only": other})
    return out


# ---------- features (N only) ----------

JACOBI_A = primes_upto(50)          # 15 primes
RESIDUE_L = primes_upto(97)         # 25 primes
assert len(JACOBI_A) == 15 and len(RESIDUE_L) == 25


def features(N: int, P: int, D: int) -> dict[str, list[float]]:
    base = [float(P), math.log(D), math.log(N)]
    jac = [float(jacobi(a, N)) for a in JACOBI_A]
    res: list[float] = []
    for l in RESIDUE_L:
        r = N % l
        res += [r / l, 1.0 if r == 1 else 0.0,
                1.0 if r == l - 1 else 0.0, float(legendre(r, l))]
    return {"jacobi_only": base + jac, "residues_only": base + res,
            "all": base + jac + res}


# ---------- primary model: L2 logistic regression ----------

def fit_logistic(X: np.ndarray, y: np.ndarray) -> dict:
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd = np.where(sd == 0.0, 1.0, sd)
    Xs = (X - mu) / sd
    n, d = Xs.shape
    y01 = (y > 0).astype(float)

    def objective(wb: np.ndarray):
        w, b = wb[:d], wb[d]
        z = Xs @ w + b
        # sum logloss, numerically stable
        ll = np.sum(np.logaddexp(0.0, z) - y01 * z)
        pen = 0.5 * ALPHA * float(w @ w)
        p = 1.0 / (1.0 + np.exp(-z))
        grad_w = Xs.T @ (p - y01) + ALPHA * w
        grad_b = np.sum(p - y01)
        return ll + pen, np.concatenate([grad_w, [grad_b]])

    res = minimize(objective, np.zeros(d + 1), jac=True, method="L-BFGS-B",
                   options={"maxiter": 1000})
    assert res.success, res.message
    return {"w": res.x[:d], "b": float(res.x[d]), "mu": mu, "sd": sd}


def predict(model: dict, X: np.ndarray) -> np.ndarray:
    z = ((X - model["mu"]) / model["sd"]) @ model["w"] + model["b"]
    return np.where(z >= 0.0, 1, -1)


def wilson(k: int, n: int) -> tuple[float, float]:
    z = 1.959964
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return center - half, center + half


def accuracy_block(pred: np.ndarray, y: np.ndarray) -> dict:
    k = int(np.sum(pred == y))
    n = len(y)
    lo, hi = wilson(k, n)
    return {"correct": k, "n": n, "accuracy": k / n,
            "wilson95": [lo, hi]}


def verdict(acc: dict) -> str:
    lo, _hi = acc["wilson95"]
    if acc["accuracy"] >= 0.56 and lo > 0.50:
        return "signal"
    if lo > 0.50:  # accuracy > 0.50 implied, but < 0.56
        return "weak_inconclusive"
    return "chance_consistent"


def main() -> None:
    summary: dict = {}
    rows: list[dict] = []
    t_gen_total = 0.0
    t_feat_total = 0.0
    n_subjects = 0

    for pop in ("R", "A", "B"):
        t0 = time.perf_counter()
        train = generate(pop, N_TRAIN, SEED_TRAIN * 10 + POP_OFFSET[pop])
        test = generate(pop, N_TEST, SEED_TEST * 10 + POP_OFFSET[pop])
        t_gen = time.perf_counter() - t0
        t_gen_total += t_gen

        t0 = time.perf_counter()
        for split in (train, test):
            for s in split:
                s["features"] = features(s["N"], s["P"], s["D"])
        t_feat = time.perf_counter() - t0
        t_feat_total += t_feat
        n_subjects += len(train) + len(test)

        y_train = np.array([s["label"] for s in train])
        y_test = np.array([s["label"] for s in test])

        pop_summary: dict = {
            "label_balance_train": {"plus": int(np.sum(y_train > 0)),
                                    "minus": int(np.sum(y_train < 0))},
            "label_balance_test": {"plus": int(np.sum(y_test > 0)),
                                   "minus": int(np.sum(y_test < 0))},
            "P_median_train": float(np.median([s["P"] for s in train])),
            "P_median_test": float(np.median([s["P"] for s in test])),
            "P_max_test": int(max(s["P"] for s in test)),
            "generation_seconds": round(t_gen, 3),
            "feature_seconds": round(t_feat, 3),
            "feature_sets": {},
        }

        # majority baseline (train majority applied to test)
        majority = 1 if np.sum(y_train > 0) >= np.sum(y_train < 0) else -1
        pop_summary["majority_baseline"] = {
            "train_majority_label": int(majority),
            "test": accuracy_block(np.full(len(y_test), majority), y_test),
        }

        preds_by_set: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for fset in ("jacobi_only", "residues_only", "all"):
            X_train = np.array([s["features"][fset] for s in train], dtype=float)
            X_test = np.array([s["features"][fset] for s in test], dtype=float)
            model = fit_logistic(X_train, y_train)
            pred_train = predict(model, X_train)
            pred_test = predict(model, X_test)
            preds_by_set[fset] = (pred_train, pred_test)
            pop_summary["feature_sets"][fset] = {
                "n_features": int(X_train.shape[1]),
                "train": accuracy_block(pred_train, y_train),
                "test": accuracy_block(pred_test, y_test),
            }

        pop_summary["verdict_primary_all"] = verdict(
            pop_summary["feature_sets"]["all"]["test"])

        # label-shuffle control (primary model, all features)
        rng_shuffle = random.Random(SEED_SHUFFLE + POP_OFFSET[pop])
        y_shuffled = list(y_train)
        rng_shuffle.shuffle(y_shuffled)
        X_train_all = np.array([s["features"]["all"] for s in train], dtype=float)
        X_test_all = np.array([s["features"]["all"] for s in test], dtype=float)
        shuffle_model = fit_logistic(X_train_all, np.array(y_shuffled))
        shuffle_pred = predict(shuffle_model, X_test_all)
        pop_summary["label_shuffle_control"] = {
            "test": accuracy_block(shuffle_pred, y_test)}

        summary[pop] = pop_summary

        for split_name, split, idx in (("train", train, 0), ("test", test, 1)):
            for i, s in enumerate(split):
                rows.append({
                    "pop": pop, "split": split_name,
                    "N": str(s["N"]), "P": s["P"], "D": s["D"],
                    "label": s["label"],
                    "designated_eval_only": str(s["designated_eval_only"]),
                    "other_eval_only": str(s["other_eval_only"]),
                    "pred_jacobi_only": int(preds_by_set["jacobi_only"][idx][i]),
                    "pred_residues_only": int(preds_by_set["residues_only"][idx][i]),
                    "pred_all": int(preds_by_set["all"][idx][i]),
                })
        print(pop, json.dumps(pop_summary, indent=2), flush=True)

    out = {
        "protocol": "PROTOCOL.md (pre-registered 2026-12-22)",
        "seeds": {"train_base": SEED_TRAIN, "test_base": SEED_TEST,
                  "shuffle_base": SEED_SHUFFLE,
                  "stream_rule": "base*10 + {R:0,A:1,B:2}; shuffle base + offset"},
        "n_train_per_pop": N_TRAIN, "n_test_per_pop": N_TEST,
        "digits": DIGITS,
        "model": {"type": "L2 logistic regression (numpy/scipy L-BFGS-B; "
                          "sklearn unavailable)",
                  "alpha": ALPHA, "standardized_on_train": True},
        "features": {"base": ["P", "ln D", "ln N"],
                     "jacobi_a": JACOBI_A, "residue_l": RESIDUE_L,
                     "counts": {"jacobi_only": 18, "residues_only": 103,
                                "all": 118}},
        "criteria": {"signal": "test accuracy >= 0.56 and Wilson95 lower > 0.50",
                     "chance_consistent": "Wilson95 includes 0.50",
                     "weak_inconclusive": "Wilson95 lower > 0.50 but accuracy < 0.56"},
        "timing": {"generation_seconds_total": round(t_gen_total, 3),
                   "feature_seconds_total": round(t_feat_total, 3),
                   "feature_ms_per_subject": round(
                       1000.0 * t_feat_total / n_subjects, 3),
                   "n_subjects": n_subjects},
        "summary": summary,
        "rows": rows,
    }
    (HERE / "results.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("timing:", out["timing"])
    for pop in ("R", "A", "B"):
        s = summary[pop]
        print(pop, "verdict:", s["verdict_primary_all"],
              "| all test:", s["feature_sets"]["all"]["test"],
              "| jacobi test acc:", s["feature_sets"]["jacobi_only"]["test"]["accuracy"],
              "| residues test acc:", s["feature_sets"]["residues_only"]["test"]["accuracy"],
              "| shuffle acc:", s["label_shuffle_control"]["test"]["accuracy"])


if __name__ == "__main__":
    main()
