"""Pool enlargement: decompose validation residual into shadow vs pool difference.

Protocol: PROTOCOL.md (pre-registered 2026-12-23, before running).
Focus set = E3 L1-active 10 components + 2 near alternatives declared
in protocol, enlarged to n=12000 each, candidate B/Bp n=12000.
Generation/readout/feature code reused from aa-assignment-step-expansion
(conditional sampling for all pools here). Step = axis sweep order.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import multiprocessing as mp
import random
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location(
    "step_expansion", HERE.parent / "aa-assignment-step-expansion" / "experiment.py")
SE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SE)

N_POOL = 12000
N_EVAL = 1600
TOL_SE = 2.0

# name -> spec overrides (kind, sign, alpha, cap, alpha_q)
FOCUS = [
    ("Pp_a-1.50_cap8000", dict(sign=+1, alpha=-1.5, cap=8000)),
    ("Pp_a+0.50", dict(sign=+1, alpha=0.5)),
    ("Pp_a-0.50", dict(sign=+1, alpha=-0.5)),
    ("Pm_a-0.75", dict(sign=-1, alpha=-0.75)),
    ("Pp_a+1.50", dict(sign=+1, alpha=1.5)),
    ("Pp_a-0.75", dict(sign=+1, alpha=-0.75)),
    ("Pp_a+0.50_cap8000", dict(sign=+1, alpha=0.5, cap=8000)),
    ("Both_p+1.50_q+1.50", dict(kind="both", alpha=1.5, alpha_q=1.5)),
    ("Pm_a-1.00", dict(sign=-1, alpha=-1.0)),
    ("Pp_a+0.50_cap500", dict(sign=+1, alpha=0.5, cap=500)),
    ("Pp_a-0.25", dict(sign=+1, alpha=-0.25)),
    ("Pp_a-1.25", dict(sign=+1, alpha=-1.25)),
]
POOLS: dict[str, dict] = {}


def add(name, seed, **kw):
    spec = dict(stage="focus", n=N_POOL, seed=seed, kind="p", sign=+1,
                alpha=0.0, cap=2000, alpha_q=None)
    spec.update(kw)
    POOLS[name] = spec


add("B", 20264000, alpha=0.0)
add("Bp", 20264001, alpha=-1.0)
for i, (name, kw) in enumerate(FOCUS):
    add(name, 20264010 + i, **kw)
COMPONENTS = [name for name, _ in FOCUS]
NAMES = SE.NAMES
LAYERS = {"L1_L0+step": SE.LAYERS["L1_L0+step"],
          "L3_all": SE.LAYERS["L3_all"]}


CACHE = HERE / "pools_cache"


def _gen_pool_star(args):
    gen, spec = args
    cache_file = CACHE / f"{gen}.npy"
    if cache_file.exists():
        mat = np.load(cache_file)
        if mat.shape == (spec["n"], len(NAMES)):
            return gen, mat
    rng = random.Random(spec["seed"])
    rows = [SE.gen_item(rng, gen, spec) for _ in range(spec["n"])]
    mat = SE.feature_matrix(rows)
    CACHE.mkdir(exist_ok=True)
    np.save(cache_file, mat)
    return gen, mat


def solve_on(mu_solve, target, se, cols, comps):
    A = np.column_stack([(mu_solve[g][cols] - target[cols]) / se[cols]
                         for g in comps])
    w, resid, _ = SE.solve_weights(A, range(len(comps)))
    return {comps[i]: float(w[i]) for i in range(len(comps))}, resid


def main():
    t0 = time.perf_counter()
    jobs = list(POOLS.items())
    F = {}
    with mp.Pool(processes=4) as pool:
        for gen, mat in pool.imap_unordered(_gen_pool_star, jobs):
            F[gen] = mat
            print(f"pool {gen} done ({len(F)}/{len(jobs)})", flush=True)
    gen_seconds = time.perf_counter() - t0
    print(f"generated {sum(len(v) for v in F.values())} in {gen_seconds:.1f}s",
          flush=True)

    half = N_POOL // 2
    mu_solve = {g: F[g][:half].mean(0) for g in F}
    mu_val = {g: F[g][half:].mean(0) for g in F}
    mu_full = {g: F[g].mean(0) for g in F}
    target_solve = 0.5 * (mu_solve["B"] + mu_solve["Bp"])
    target_val = 0.5 * (mu_val["B"] + mu_val["Bp"])
    target_full = 0.5 * (mu_full["B"] + mu_full["Bp"])
    var_mix = (0.5 * (F["B"][:half].var(0, ddof=1)
                      + F["Bp"][:half].var(0, ddof=1))
               + 0.25 * (mu_solve["B"] - mu_solve["Bp"]) ** 2)
    se = np.sqrt(var_mix / N_EVAL)

    results = {
        "protocol": "PROTOCOL.md pre-registered 2026-12-23",
        "pools": POOLS, "components": COMPONENTS,
        "feature_names": NAMES, "n_pool": N_POOL,
        "se_n1600": se.tolist(),
        "pool_moments_solve": {g: mu_solve[g].tolist() for g in F},
        "pool_moments_val": {g: mu_val[g].tolist() for g in F},
        "pool_moments_full": {g: mu_full[g].tolist() for g in F},
        "layers": {},
    }

    for layer, cols_all in LAYERS.items():
        cols = [c for c in cols_all if var_mix[c] > 0]
        names = [NAMES[c] for c in cols]
        weights, resid_solve = solve_on(mu_solve, target_solve, se, cols,
                                        COMPONENTS)
        mix_val = sum(weights[g] * mu_val[g][cols] for g in COMPONENTS)
        mix_full = sum(weights[g] * mu_full[g][cols] for g in COMPONENTS)
        resid_val = (mix_val - target_solve[cols]) / se[cols]
        delta_hat = (mix_full - target_full[cols]) / se[cols]

        # pool-noise covariance of delta_hat (SE1600 units)
        cov_delta = np.zeros((len(cols), len(cols)))
        for g in COMPONENTS:
            if weights[g] > 0:
                X = F[g][:, cols]
                cov_delta += weights[g] ** 2 * np.cov(X.T) / len(X)
        for g in ("B", "Bp"):
            X = F[g][:, cols]
            cov_delta += 0.25 * np.cov(X.T) / len(X)
        cov_delta = cov_delta / np.outer(se[cols], se[cols])
        pool_sd = np.sqrt(np.diag(cov_delta))

        # Gaussian parametric bootstrap, weights fixed
        rng = np.random.default_rng(20264100)
        noise = rng.multivariate_normal(np.zeros(len(cols)), cov_delta,
                                        size=2000)
        max_noise = np.max(np.abs(noise), axis=1)
        max_delta = float(np.max(np.abs(delta_hat)))
        p_max = float(np.mean(max_noise >= max_delta))
        boot_max = np.max(np.abs(delta_hat[None, :] + noise), axis=1)

        # exact decomposition of validation residual per moment:
        # resid_val = delta_hat + val_noise_term + solve_target_term
        # val_noise: (mix_val-mix_full) - (target_val-target_full), /se
        # solve_target_term: (target_full-target_solve)/se ... check:
        # resid_val=(mix_val-target_solve)/se
        # = delta_hat + [(mix_val-mix_full)-(target_val-target_full)]/se
        #   + [(target_val-target_solve)]/se ... use direct terms below
        mix_solve = sum(weights[g] * mu_solve[g][cols] for g in COMPONENTS)
        term_delta = delta_hat
        term_val = ((mix_val - mix_full)
                    - (target_val[cols] - target_full[cols])) / se[cols]
        term_solve = ((target_full[cols] - target_solve[cols])
                      + (target_val[cols] - target_full[cols])) / se[cols]
        # term_delta+term_val+term_solve = (mix_val-target_solve)/se ✓
        assert np.allclose(term_delta + term_val + term_solve, resid_val)

        binding_i = int(np.argmax(np.abs(resid_val)))
        delta_binding_i = int(np.argmax(np.abs(delta_hat)))
        rec = {
            "effective_constraints": len(cols), "moments": names,
            "weights": weights,
            "active_k": int(sum(1 for w in weights.values() if w > 1e-3)),
            "max_resid_solve_se": float(np.max(np.abs(resid_solve))),
            "max_resid_val_se": float(np.max(np.abs(resid_val))),
            "binding_moment_val": names[binding_i],
            "resid_solve_se": {names[i]: float(resid_solve[i])
                               for i in range(len(cols))},
            "resid_val_se": {names[i]: float(resid_val[i])
                             for i in range(len(cols))},
            "delta_hat_se1600": {names[i]: float(delta_hat[i])
                                 for i in range(len(cols))},
            "pool_noise_sd_se1600": {names[i]: float(pool_sd[i])
                                     for i in range(len(cols))},
            "z_pool": {names[i]: float(delta_hat[i] / pool_sd[i])
                       for i in range(len(cols))},
            "max_abs_delta_hat_se": max_delta,
            "delta_binding_moment": names[delta_binding_i],
            "p_max_bootstrap": p_max,
            "bootstrap_max_noise_quantiles": {
                str(q): float(np.quantile(max_noise, q))
                for q in (0.5, 0.9, 0.95, 0.99)},
            "bootstrap_max_delta_quantiles": {
                str(q): float(np.quantile(boot_max, q))
                for q in (0.05, 0.5, 0.95)},
            "decomposition_binding": {
                "moment": names[binding_i],
                "resid_val": float(resid_val[binding_i]),
                "term_delta": float(term_delta[binding_i]),
                "term_val_noise": float(term_val[binding_i]),
                "term_solve_target": float(term_solve[binding_i]),
                "pool_noise_var": float(cov_delta[binding_i, binding_i]),
            },
            "candidate_val_max_resid_se": float(np.max(np.abs(
                (target_val[cols] - target_solve[cols]) / se[cols]))),
        }
        # step-bin table for L1
        rec["step_residuals"] = {
            n: {"resid_val": rec["resid_val_se"][n],
                "delta_hat": rec["delta_hat_se1600"][n],
                "pool_sd": rec["pool_noise_sd_se1600"][n],
                "z_pool": rec["z_pool"][n]}
            for n in names if n.startswith("step_")}
        results["layers"][layer] = rec
        print(f"{layer}: eff={len(cols)} active={rec['active_k']} "
              f"solve/val={rec['max_resid_solve_se']:.2f}/"
              f"{rec['max_resid_val_se']:.2f} binding={names[binding_i]} "
              f"max|delta|={max_delta:.2f} ({names[delta_binding_i]}) "
              f"p_max={p_max:.4f} cand_val={rec['candidate_val_max_resid_se']:.2f}",
              flush=True)

    # secondary: re-solve bootstrap (L1), Gaussian moment resampling
    layer = "L1_L0+step"
    cols = [c for c in LAYERS[layer] if var_mix[c] > 0]
    rng = np.random.default_rng(20264101)
    pool_cov_solve = {}
    for g in F:
        X = F[g][:half][:, cols]
        pool_cov_solve[g] = np.cov(X.T) / len(X)
    target_val_cols = target_val[cols]
    val_resids = []
    for _ in range(500):
        mu_boot = {}
        for g in F:
            mu_boot[g] = rng.multivariate_normal(
                mu_solve[g][cols], pool_cov_solve[g])
        tgt = 0.5 * (mu_boot["B"] + mu_boot["Bp"])
        A = np.column_stack([(mu_boot[g] - tgt) / se[cols]
                             for g in COMPONENTS])
        w, _, _ = SE.solve_weights(A, range(len(COMPONENTS)))
        mix_val = sum(w[i] * mu_val[COMPONENTS[i]][cols]
                      for i in range(len(COMPONENTS)))
        # validation residual vs boot solve target (as in protocol design)
        val_resids.append(float(np.max(np.abs(
            (mix_val - tgt) / se[cols]))))
    val_resids = np.array(val_resids)
    results["resolve_bootstrap_L1"] = {
        "reps": 500,
        "val_max_resid_quantiles": {
            str(q): float(np.quantile(val_resids, q))
            for q in (0.05, 0.5, 0.95)},
        "frac_gt_tol": float(np.mean(val_resids > TOL_SE)),
    }
    print("resolve bootstrap val resid median "
          f"{np.median(val_resids):.2f} frac>2 {np.mean(val_resids > 2):.3f}",
          flush=True)

    # candidate self-drift: repeated random splits, enlarged and old size
    def self_drift(n_each, reps, seed):
        rng = np.random.default_rng(seed)
        stats = []
        XB, XBp = F["B"][:, cols], F["Bp"][:, cols]
        for _ in range(reps):
            means = []
            for X in (XB, XBp):
                idx = rng.permutation(len(X))[:n_each]
                s, v = idx[:n_each // 2], idx[n_each // 2:]
                means.append((X[s].mean(0), X[v].mean(0)))
            tgt_s = 0.5 * (means[0][0] + means[1][0])
            tgt_v = 0.5 * (means[0][1] + means[1][1])
            stats.append(float(np.max(np.abs(
                (tgt_v - tgt_s) / se[cols]))))
        arr = np.array(stats)
        return {"n_each_candidate": n_each, "reps": reps,
                "quantiles": {str(q): float(np.quantile(arr, q))
                              for q in (0.05, 0.5, 0.95, 0.99)},
                "frac_gt_tol": float(np.mean(arr > TOL_SE)),
                "stats": [float(x) for x in arr]}

    results["candidate_self_drift_L1"] = {
        "enlarged_12000": self_drift(12000, 200, 20264102),
        "old_3000": self_drift(3000, 200, 20264112),
    }
    for k, v in results["candidate_self_drift_L1"].items():
        print(f"self-drift {k}: median {v['quantiles']['0.5']:.2f} "
              f"q95 {v['quantiles']['0.95']:.2f} frac>2 {v['frac_gt_tol']:.3f}",
              flush=True)

    # pool-size trajectory: subsample enlarged pools, re-solve each rep
    rng = np.random.default_rng(20264103)
    traj = {}
    for m in (1200, 2400, 6000, 12000):
        stats = []
        for _ in range(200):
            mu_s, mu_v = {}, {}
            for g in F:
                idx = rng.permutation(N_POOL)[:m]
                X = F[g][idx][:, cols]
                mu_s[g] = X[:m // 2].mean(0)
                mu_v[g] = X[m // 2:].mean(0)
            tgt = 0.5 * (mu_s["B"] + mu_s["Bp"])
            A = np.column_stack([(mu_s[g] - tgt) / se[cols]
                                 for g in COMPONENTS])
            w, _, _ = SE.solve_weights(A, range(len(COMPONENTS)))
            mix_v = sum(w[i] * mu_v[COMPONENTS[i]]
                        for i in range(len(COMPONENTS)))
            stats.append(float(np.max(np.abs((mix_v - tgt) / se[cols]))))
        arr = np.array(stats)
        traj[str(m)] = {
            "reps": 200,
            "val_max_resid_quantiles": {
                str(q): float(np.quantile(arr, q))
                for q in (0.25, 0.5, 0.75, 0.95)},
            "frac_gt_tol": float(np.mean(arr > TOL_SE)),
        }
        print(f"trajectory m={m}: median {np.median(arr):.2f} "
              f"frac>2 {np.mean(arr > 2):.3f}", flush=True)
    results["pool_size_trajectory_L1"] = traj

    out = HERE / "results.json"
    out.write_text(json.dumps(results, indent=1))
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    (HERE / "timings.json").write_text(json.dumps(
        {"generation_seconds": gen_seconds,
         "total_seconds": time.perf_counter() - t0}, indent=1))
    print(f"results.json sha256={sha}")


if __name__ == "__main__":
    main()
