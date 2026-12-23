"""AA mainline scale experiment: autonomous axis selection + non-destructive update.
Corpus 131072 random 4096-bit odd integers; axes m=2..64 (x mod m).
Observation cost = one residue computation on one not-yet-identified object.
"""
import json, math, random
import numpy as np

N = 131072
N_NEW = 10000
BITS = 4096
AXES = list(range(2, 65))

def gen_objects(n, seed):
    rng = random.Random(seed)
    objs = []
    for _ in range(n):
        x = rng.getrandbits(BITS) | (1 << (BITS - 1)) | 1
        objs.append(x)
    return objs

def residue_matrix(objs):
    """residues[i, m-2] = objs[i] % m for m in 2..64."""
    res = np.zeros((len(objs), len(AXES)), dtype=np.int64)
    for j, m in enumerate(AXES):
        res[:, j] = [x % m for x in objs]
    return res

def run_strategy(res, order):
    """Apply axes in given order only to objects still in collision groups.
    Returns dict with axes used, cost, collision trajectory, final group ids."""
    n = res.shape[0]
    gid = np.zeros(n, dtype=np.int64)  # group id per object
    cost = 0
    axes_used = []
    trajectory = []
    for m in order:
        sizes = np.bincount(gid)
        unresolved = sizes[gid] > 1
        n_un = int(unresolved.sum())
        trajectory.append({"axis": m, "unresolved_before": n_un})
        if n_un == 0:
            break
        cost += n_un
        axes_used.append(m)
        # split groups by residue on this axis (only unresolved matter,
        # but applying to all keeps ids consistent; cost counted above)
        key = gid * 64 + res[:, m - 2]
        _, gid = np.unique(key, return_inverse=True)
    sizes = np.bincount(gid)
    unresolved_final = int((sizes[gid] > 1).sum())
    return {"axes_used": axes_used, "n_axes": len(axes_used), "cost": cost,
            "unresolved_final": unresolved_final, "trajectory": trajectory,
            "gid": gid}

def autonomous_order():
    """Greedy by quotient m/gcd(m, L), L = lcm of chosen axes. Prediction only."""
    chosen, L, remaining = [], 1, list(AXES)
    while remaining:
        m = max(remaining, key=lambda m: (m // math.gcd(m, L), m))
        chosen.append(m)
        L = L * m // math.gcd(L, m)
        remaining.remove(m)
    return chosen

def held_bits(res, axes_used, gid):
    """Total bits of stored residue coordinates for identified objects:
    per object, sum of bit-lengths of residues on axes actually applied
    (axes applied until its group became singleton). Approximated by
    applying axes in order and stopping per object."""
    n = res.shape[0]
    g = np.zeros(n, dtype=np.int64)
    bits = np.zeros(n, dtype=np.int64)
    for m in axes_used:
        sizes = np.bincount(g)
        unresolved = sizes[g] > 1
        if not unresolved.any():
            break
        r = res[unresolved, m - 2]
        bits[unresolved] += np.maximum(1, np.floor(np.log2(np.maximum(r, 1))) + 1).astype(np.int64)
        key = g * 64 + res[:, m - 2]
        _, g = np.unique(key, return_inverse=True)
    return int(bits.sum()), float(bits.mean())

def main():
    objs = gen_objects(N, 20261223)
    assert len(set(objs)) == N
    res = residue_matrix(objs)
    # sanity: spot-check residues against Python %
    for i in (0, 1, 12345, N - 1):
        for m in (2, 7, 64):
            assert res[i, m - 2] == objs[i] % m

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

    auto_bits_total, auto_bits_mean = held_bits(res, auto["axes_used"], auto["gid"])

    # --- non-destructive update ---
    new_objs = gen_objects(N_NEW, 20261224)
    assert not (set(new_objs) & set(objs))
    res_new = residue_matrix(new_objs)
    used = auto["axes_used"]
    # addresses of existing objects on used axes (snapshot before update)
    addr_before = res[:, [m - 2 for m in used]].copy()
    # combined identification with existing axes first
    res_all = np.vstack([res, res_new])
    gid = np.zeros(N + N_NEW, dtype=np.int64)
    update_cost = 0
    for m in used:
        # cost: residue computation for new objects only (existing stored)
        update_cost += N_NEW
        key = gid * 64 + res_all[:, m - 2]
        _, gid = np.unique(key, return_inverse=True)
    sizes = np.bincount(gid)
    unresolved = sizes[gid] > 1
    existing_extended = int(unresolved[:N].sum())  # existing needing extra axis
    extra_axes = []
    for m in auto_order:
        if m in used:
            continue
        if not unresolved.any():
            break
        update_cost += int(unresolved.sum())  # apply to colliding objects only
        extra_axes.append(m)
        key = gid * 64 + res_all[:, m - 2]
        _, gid = np.unique(key, return_inverse=True)
        sizes = np.bincount(gid)
        unresolved = sizes[gid] > 1
    addr_after = res[:, [m - 2 for m in used]]
    address_changed = int((addr_before != addr_after).any(axis=1).sum())
    new_identified = int((sizes[gid[N:]] == 1).sum())
    existing_identified = int((sizes[gid[:N]] == 1).sum())

    # rebuild-from-scratch control: autonomous strategy on all objects
    rebuild = run_strategy(res_all, auto_order)

    results = {
        "corpus": {"n": N, "bits": BITS, "axes_candidates": [2, 64]},
        "autonomous": {"order_head": auto_order[:15], "axes_used": auto["axes_used"],
                       "n_axes": auto["n_axes"], "cost": auto["cost"],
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
                   "update_cost": update_cost,
                   "update_cost_per_new": update_cost / N_NEW,
                   "rebuild_cost": rebuild["cost"],
                   "rebuild_cost_per_object": rebuild["cost"] / (N + N_NEW),
                   "rebuild_n_axes": rebuild["n_axes"]},
        "criteria": {
            "1_auto_cost_le_70pct_fixed": auto["cost"] <= 0.70 * fixed["cost"],
            "2_auto_cost_le_85pct_random_median": auto["cost"] <= 0.85 * rand_median_cost,
            "3_update_nondestructive": address_changed == 0 and existing_identified == N and new_identified == N_NEW,
            "4_update_per_new_le_rebuild_per_object": update_cost / N_NEW <= rebuild["cost"] / (N + N_NEW),
        },
    }
    with open("results.json", "w") as f:
        json.dump(results, f, indent=1)
    print(json.dumps({k: results[k] for k in ("ratios", "criteria")}, indent=1))
    print("auto axes", auto["n_axes"], "cost", auto["cost"],
          "| fixed axes", fixed["n_axes"], "cost", fixed["cost"],
          "| random median cost", rand_median_cost)
    print("update cost/new", update_cost / N_NEW,
          "rebuild/object", rebuild["cost"] / (N + N_NEW),
          "extended existing", existing_extended, "extra axes", extra_axes)

if __name__ == "__main__":
    main()
