"""AA mainline scale experiment 2: autonomous axis selection at 1,048,576 objects
+ symmetric non-destructive update.

Objects: random 1024-bit odd integers (16 uint64 limbs). Residues mod m (2..64)
computed exactly by limb Horner. Observation cost = one residue computation on
one not-yet-identified object. Update uses the same early-stopping rule as
rebuild: a new object stops receiving axes once its partial address is unique.
"""
import json, math, random
import numpy as np

N = 1048576
N_NEW = 100000
BITS = 1024
LIMBS = BITS // 64
AXES = list(range(2, 65))


def gen_limbs(n, seed):
    rng = np.random.default_rng(seed)
    limbs = rng.integers(0, 2**64, size=(n, LIMBS), dtype=np.uint64)
    limbs[:, -1] |= np.uint64(1) << np.uint64(63)   # top bit: exactly BITS bits
    limbs[:, 0] |= np.uint64(1)                    # odd
    return limbs


def residue_matrix(limbs):
    """res[i, m-2] = object_i mod m, exact via Horner over limbs (little-endian)."""
    n = limbs.shape[0]
    res = np.zeros((n, len(AXES)), dtype=np.int16)
    for j, m in enumerate(AXES):
        base = (2**64) % m
        r = np.zeros(n, dtype=np.uint64)
        for k in range(LIMBS - 1, -1, -1):
            r = (r * np.uint64(base) + limbs[:, k] % np.uint64(m)) % np.uint64(m)
        res[:, j] = r.astype(np.int16)
    return res


def split_groups(gid, residues_col):
    key = gid * np.int64(64) + residues_col.astype(np.int64)
    _, gid = np.unique(key, return_inverse=True)
    return gid


def run_strategy(res, order):
    n = res.shape[0]
    gid = np.zeros(n, dtype=np.int64)
    cost = 0
    axes_used = []
    trajectory = []
    for m in order:
        sizes = np.bincount(gid)
        n_un = int((sizes[gid] > 1).sum())
        trajectory.append({"axis": m, "unresolved_before": n_un})
        if n_un == 0:
            break
        cost += n_un
        axes_used.append(m)
        gid = split_groups(gid, res[:, m - 2])
    sizes = np.bincount(gid)
    unresolved_final = int((sizes[gid] > 1).sum())
    return {"axes_used": axes_used, "n_axes": len(axes_used), "cost": cost,
            "unresolved_final": unresolved_final, "trajectory": trajectory,
            "gid": gid}


def autonomous_order():
    chosen, L, remaining = [], 1, list(AXES)
    while remaining:
        m = max(remaining, key=lambda m: (m // math.gcd(m, L), m))
        chosen.append(m)
        L = L * m // math.gcd(L, m)
        remaining.remove(m)
    return chosen


def held_bits(res, axes_used):
    """Also returns per-object count of axes actually applied during build
    (early stopping), used for exact update extension accounting."""
    n = res.shape[0]
    g = np.zeros(n, dtype=np.int64)
    bits = np.zeros(n, dtype=np.int64)
    received = np.zeros(n, dtype=np.int64)
    for m in axes_used:
        sizes = np.bincount(g)
        unresolved = sizes[g] > 1
        if not unresolved.any():
            break
        r = res[unresolved, m - 2].astype(np.int64)
        bits[unresolved] += np.maximum(1, np.floor(np.log2(np.maximum(r, 1))) + 1).astype(np.int64)
        received[unresolved] += 1
        g = split_groups(g, res[:, m - 2])
    return int(bits.sum()), float(bits.mean()), received


def main():
    limbs = gen_limbs(N, 20261223)
    # objects distinct (full limb rows unique)
    assert np.unique(limbs, axis=0).shape[0] == N
    res = residue_matrix(limbs)
    # sanity: spot-check residues against Python big-int %
    for i in (0, 1, 12345, N - 1):
        x = sum(int(limbs[i, k]) << (64 * k) for k in range(LIMBS))
        for m in (2, 7, 63, 64):
            assert int(res[i, m - 2]) == x % m
    del limbs

    auto_order = autonomous_order()
    auto = run_strategy(res, auto_order)
    fixed = run_strategy(res, list(AXES))
    rand_runs = []
    for t in range(10):
        order = list(AXES)
        random.Random(20261225 + t).shuffle(order)
        r = run_strategy(res, order)
        rand_runs.append({"trial": t, "n_axes": r["n_axes"], "cost": r["cost"],
                          "unresolved_final": r["unresolved_final"]})
    rand_costs = sorted(r["cost"] for r in rand_runs)
    rand_median_cost = (rand_costs[4] + rand_costs[5]) / 2
    rand_axes = sorted(r["n_axes"] for r in rand_runs)
    rand_median_axes = (rand_axes[4] + rand_axes[5]) / 2

    auto_bits_total, auto_bits_mean, received = held_bits(res, auto["axes_used"])

    # --- symmetric non-destructive update ---
    new_limbs = gen_limbs(N_NEW, 20261224)
    assert np.unique(new_limbs, axis=0).shape[0] == N_NEW
    res_new = residue_matrix(new_limbs)
    del new_limbs
    used = auto["axes_used"]
    addr_before = res[:, [m - 2 for m in used]].copy()

    res_all = np.vstack([res, res_new])
    total = N + N_NEW
    gid = np.zeros(total, dtype=np.int64)
    cost_new = 0          # axis applications to new objects
    cost_existing_ext = 0  # axis applications to existing objects (extension)
    # Existing objects' residues on used axes are already held (no cost).
    # New objects receive axes one at a time, stopping when their partial
    # address is unique among all partial addresses (same rule as rebuild).
    new_active = np.ones(N_NEW, dtype=bool)
    existing_extended_mask = np.zeros(N, dtype=bool)
    for p, m in enumerate(used):
        sizes = np.bincount(gid)
        colliding = sizes[gid] > 1
        apply_new = colliding[N:] & new_active
        cost_new += int(apply_new.sum())
        # existing objects colliding at this prefix but never received this
        # axis during build (early stopping) must compute it now: extension
        ext = colliding[:N] & (received <= p)
        cost_existing_ext += int(ext.sum())
        existing_extended_mask |= ext
        received[ext] += 1
        # split everyone by this axis (existing residues already stored;
        # new objects that stopped keep their partial address: they were
        # unique at a shorter prefix, so no other object shares that prefix
        # and splitting cannot merge them -- group ids stay singleton)
        gid = split_groups(gid, res_all[:, m - 2])
        sizes = np.bincount(gid)
        new_active = sizes[gid[N:]] > 1
        if not new_active.any():
            break
    sizes = np.bincount(gid)
    unresolved = sizes[gid] > 1
    extra_axes = []
    for m in auto_order:
        if m in used:
            continue
        if not unresolved.any():
            break
        cost_new += int(unresolved[N:].sum())
        cost_existing_ext += int(unresolved[:N].sum())
        existing_extended_mask |= unresolved[:N]
        extra_axes.append(m)
        gid = split_groups(gid, res_all[:, m - 2])
        sizes = np.bincount(gid)
        unresolved = sizes[gid] > 1
    existing_extended = int(existing_extended_mask.sum())
    addr_after = res[:, [m - 2 for m in used]]
    address_changed = int((addr_before != addr_after).any(axis=1).sum())
    new_identified = int((sizes[gid[N:]] == 1).sum())
    existing_identified = int((sizes[gid[:N]] == 1).sum())
    update_cost = cost_new + cost_existing_ext

    rebuild = run_strategy(res_all, auto_order)

    results = {
        "corpus": {"n": N, "bits": BITS, "axes_candidates": [2, 64]},
        "autonomous": {"order_head": auto_order[:15], "axes_used": auto["axes_used"],
                       "n_axes": auto["n_axes"], "cost": auto["cost"],
                       "cost_per_object": auto["cost"] / N,
                       "unresolved_final": auto["unresolved_final"],
                       "trajectory": auto["trajectory"],
                       "held_bits_total": auto_bits_total,
                       "held_bits_mean_per_object": auto_bits_mean},
        "fixed": {"axes_used": fixed["axes_used"], "n_axes": fixed["n_axes"],
                  "cost": fixed["cost"], "unresolved_final": fixed["unresolved_final"]},
        "random": {"trials": rand_runs, "median_cost": rand_median_cost,
                   "median_n_axes": rand_median_axes},
        "ratios": {"auto_over_fixed_cost": auto["cost"] / fixed["cost"],
                   "auto_over_random_median_cost": auto["cost"] / rand_median_cost},
        "update": {"n_new": N_NEW, "extra_axes": extra_axes,
                   "existing_address_changed": address_changed,
                   "existing_extended_need_extra_axis": existing_extended,
                   "existing_identified_final": existing_identified,
                   "new_identified_final": new_identified,
                   "cost_applications_to_new": cost_new,
                   "cost_applications_to_existing_extension": cost_existing_ext,
                   "update_cost": update_cost,
                   "update_cost_per_new": update_cost / N_NEW,
                   "rebuild_cost": rebuild["cost"],
                   "rebuild_cost_per_object": rebuild["cost"] / total,
                   "rebuild_n_axes": rebuild["n_axes"]},
        "criteria": {
            "1_auto_cost_le_70pct_fixed": auto["cost"] <= 0.70 * fixed["cost"],
            "2_auto_cost_le_85pct_random_median": auto["cost"] <= 0.85 * rand_median_cost,
            "3_update_nondestructive": address_changed == 0 and existing_identified == N and new_identified == N_NEW,
            "4_update_per_new_le_rebuild_per_object": update_cost / N_NEW <= rebuild["cost"] / total,
        },
    }
    with open("results.json", "w") as f:
        json.dump(results, f, indent=1)
    print(json.dumps({k: results[k] for k in ("ratios", "criteria")}, indent=1))
    print("auto axes", auto["n_axes"], auto["axes_used"], "cost", auto["cost"],
          "| fixed axes", fixed["n_axes"], "cost", fixed["cost"],
          "| random median axes", rand_median_axes, "cost", rand_median_cost)
    print("held bits/object", auto_bits_mean)
    print("update cost/new", update_cost / N_NEW,
          "(to new", cost_new / N_NEW, "existing ext", cost_existing_ext, ")",
          "rebuild/object", rebuild["cost"] / total,
          "extended existing", existing_extended, "extra axes", extra_axes)


if __name__ == "__main__":
    main()
