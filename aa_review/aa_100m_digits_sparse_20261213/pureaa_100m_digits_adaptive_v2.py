#!/usr/bin/env python3
"""
PureAA (Adaptive Address) - 100-Million-Digit Adaptive Loop Benchmark (v2)
---------------------------------------------------------------------------
Extends v1 by replacing fixed single-axis extension with a deterministic,
hypothesis-driven adaptive selection loop:
1. Detects residual collision groups automatically after each round.
2. Evaluates candidate prime axes to select the minimal axis that maximizes
   collision resolution among currently collided pairs.
3. Appends selected axes non-destructively until zero collisions remain,
   then runs a full prefix-immutability replay audit.

Scope & Boundaries:
- Uses Python standard library only (zero external dependencies).
- Evaluates Layer-1 finite-corpus structural identification and autonomous
  axis selection at >10^8 decimal digits (~3.32e8 bits).
- Does NOT claim general dense integer factorization or RSA cryptanalysis.
"""

import hashlib
import json
import math
import time
from typing import Dict, List, Tuple


def decimal_digits_of_power_of_two(exponent: int) -> int:
    return int(math.floor(exponent * math.log10(2))) + 1


def eval_sparse_mod(exponent: int, delta: int, modulus: int) -> int:
    return (pow(2, exponent, modulus) + delta) % modulus


def generate_primes_above(start: int, count: int) -> List[int]:
    primes = []
    candidate = start if start % 2 == 1 else start + 1
    while len(primes) < count:
        is_prime = True
        limit = int(math.isqrt(candidate))
        for d in range(3, limit + 1, 2):
            if candidate % d == 0:
                is_prime = False
                break
        if is_prime:
            primes.append(candidate)
        candidate += 2
    return primes


class SparseIntegerSpecimen:
    def __init__(self, label: str, exponent: int, delta: int):
        self.label = label
        self.exponent = exponent
        self.delta = delta
        self.bit_length = exponent + (1 if delta > 0 else 0)
        self.decimal_digits = decimal_digits_of_power_of_two(exponent)


def find_collided_pairs(
    pairs: List[Tuple[SparseIntegerSpecimen, SparseIntegerSpecimen]],
    address_ledger: Dict[str, List[int]],
) -> List[Tuple[SparseIntegerSpecimen, SparseIntegerSpecimen]]:
    return [
        (a, b)
        for (a, b) in pairs
        if address_ledger[a.label] == address_ledger[b.label]
    ]


def run_adaptive_v2_benchmark() -> Dict:
    t_start = time.perf_counter()

    # 1. Construct the exact same >10^8-digit adversarial cohort as v1
    base_exp = 332_192_810
    initial_axes = [3, 5, 7, 11, 13, 17, 19, 23]

    period = 1
    for q in initial_axes:
        period = math.lcm(period, q - 1)  # 7920

    pairs: List[Tuple[SparseIntegerSpecimen, SparseIntegerSpecimen]] = []
    corpus: List[SparseIntegerSpecimen] = []

    for i in range(12):
        exp_a = base_exp + (i * 10_007)
        exp_b = exp_a + period * (i + 1)
        delta = (2 * i) + 1
        spec_a = SparseIntegerSpecimen(f"C{i:02d}_A", exp_a, delta)
        spec_b = SparseIntegerSpecimen(f"C{i:02d}_B", exp_b, delta)
        pairs.append((spec_a, spec_b))
        corpus.extend([spec_a, spec_b])

    # 2. Initial 8-axis observation
    t_init_start = time.perf_counter()
    address_ledger: Dict[str, List[int]] = {
        item.label: [eval_sparse_mod(item.exponent, item.delta, q) for q in initial_axes]
        for item in corpus
    }
    t_init_end = time.perf_counter()

    # 3. Autonomous Adaptive Loop
    t_loop_start = time.perf_counter()
    active_axes = list(initial_axes)
    candidate_pool = generate_primes_above(29, 50)
    used_axes = set(active_axes)
    adaptive_rounds = []

    while True:
        collided = find_collided_pairs(pairs, address_ledger)
        if not collided:
            break

        best_axis = None
        best_resolved_count = -1

        for q in candidate_pool:
            if q in used_axes:
                continue
            resolved_now = 0
            for spec_a, spec_b in collided:
                if eval_sparse_mod(spec_a.exponent, spec_a.delta, q) != eval_sparse_mod(
                    spec_b.exponent, spec_b.delta, q
                ):
                    resolved_now += 1
            if resolved_now > best_resolved_count:
                best_resolved_count = resolved_now
                best_axis = q
            if resolved_now == len(collided):
                break

        if best_axis is None or best_resolved_count <= 0:
            raise RuntimeError("No candidate axis resolved remaining collisions.")

        for item in corpus:
            address_ledger[item.label].append(
                eval_sparse_mod(item.exponent, item.delta, best_axis)
            )
        active_axes.append(best_axis)
        used_axes.add(best_axis)

        remaining_after = find_collided_pairs(pairs, address_ledger)
        adaptive_rounds.append(
            {
                "round": len(adaptive_rounds) + 1,
                "collided_pairs_before": [f"{a.label[:-2]}" for a, _ in collided],
                "selected_axis": best_axis,
                "pairs_resolved_in_round": best_resolved_count,
                "remaining_collided_pairs": [
                    f"{a.label[:-2]}" for a, _ in remaining_after
                ],
            }
        )

    t_loop_end = time.perf_counter()

    # 4. Full non-destructive replay audit
    audit_mismatches = 0
    for item in corpus:
        replayed = [eval_sparse_mod(item.exponent, item.delta, q) for q in active_axes]
        if replayed != address_ledger[item.label]:
            audit_mismatches += 1

    unique_addresses = len({tuple(addr) for addr in address_ledger.values()})
    t_end = time.perf_counter()

    deterministic_core = {
        "benchmark_id": "PureAA-100M-Digits-Adaptive-Loop-v2",
        "min_decimal_digits": min(x.decimal_digits for x in corpus),
        "max_decimal_digits": max(x.decimal_digits for x in corpus),
        "min_bit_length": min(x.bit_length for x in corpus),
        "max_bit_length": max(x.bit_length for x in corpus),
        "corpus_size": len(corpus),
        "pair_count": len(pairs),
        "initial_axes": initial_axes,
        "selected_adaptive_axes": [r["selected_axis"] for r in adaptive_rounds],
        "final_axes": active_axes,
        "adaptive_rounds": adaptive_rounds,
        "final_remaining_collisions": len(find_collided_pairs(pairs, address_ledger)),
        "unique_addresses_final": unique_addresses,
        "nondestructive_replay_mismatches": audit_mismatches,
        "c06_final_resolution": {
            "A": address_ledger["C06_A"],
            "B": address_ledger["C06_B"],
        },
    }

    canonical_json = json.dumps(deterministic_core, sort_keys=True, separators=(",", ":"))
    deterministic_sha256 = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    return {
        "deterministic_sha256": deterministic_sha256,
        "timing_ms": {
            "initial_8_axis_observation_ms": round((t_init_end - t_init_start) * 1000, 3),
            "adaptive_selection_loop_ms": round((t_loop_end - t_loop_start) * 1000, 3),
            "total_elapsed_ms": round((t_end - t_start) * 1000, 3),
        },
        "core": deterministic_core,
    }


if __name__ == "__main__":
    output = run_adaptive_v2_benchmark()
    print(json.dumps(output, indent=2, ensure_ascii=False))
