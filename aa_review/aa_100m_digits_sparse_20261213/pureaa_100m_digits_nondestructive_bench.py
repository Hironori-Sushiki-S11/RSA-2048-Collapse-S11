#!/usr/bin/env python3
"""
PureAA (Adaptive Address) - 100-Million-Digit Sparse Structural Benchmark
-------------------------------------------------------------------------
Demonstrates finite-corpus collision construction and non-destructive
address extension at >10^8 decimal digits (~3.32e8 bits) using sparse
exponential representations N = 2^E + delta and modular exponentiation.

Scope & Boundaries:
- Uses Python standard library only (deterministic, zero external dependencies).
- Evaluates Layer-1 finite-corpus structural identification and non-destructive
  address preservation under sparse algebraic representation.
- Does NOT claim general dense integer factorization or RSA cryptanalysis.
"""

import hashlib
import json
import math
import time
from typing import Dict, List, Tuple


def decimal_digits_of_power_of_two(exponent: int) -> int:
    """Exact decimal digit count of 2^E for E >= 1 (since 2^E is never a power of 10)."""
    return int(math.floor(exponent * math.log10(2))) + 1


def eval_sparse_mod(exponent: int, delta: int, modulus: int) -> int:
    """Compute (2^E + delta) mod q without materializing the 10^8-digit integer."""
    return (pow(2, exponent, modulus) + delta) % modulus


class SparseIntegerSpecimen:
    """Represents a massive integer N = 2^E + delta (> 10^8 decimal digits)."""

    def __init__(self, label: str, exponent: int, delta: int):
        self.label = label
        self.exponent = exponent
        self.delta = delta
        self.bit_length = exponent + (1 if delta > 0 else 0)
        self.decimal_digits = decimal_digits_of_power_of_two(exponent)

    def to_dict(self) -> Dict:
        return {
            "label": self.label,
            "expression": f"2^{self.exponent} + ({self.delta})",
            "bit_length": self.bit_length,
            "decimal_digits": self.decimal_digits,
        }


def run_100m_digit_benchmark() -> Dict:
    t_start = time.perf_counter()

    # 1. Base exponent strictly exceeding 100,000,000 decimal digits
    # floor(332192810 * log10(2)) + 1 = 100,000,001 digits
    base_exp = 332_192_810

    # Initial Layer-1 observational axes (small prime moduli)
    initial_axes = [3, 5, 7, 11, 13, 17, 19, 23]

    # Carmichael function / period for 2^E mod q across initial_axes:
    # lcm(2, 4, 6, 10, 12, 16, 18, 22) = 7920
    period = 1
    for q in initial_axes:
        period = math.lcm(period, q - 1)

    # 2. Construct 12 adversarial >100M-digit pairs (24 distinct integers)
    pairs: List[Tuple[SparseIntegerSpecimen, SparseIntegerSpecimen]] = []
    corpus: List[SparseIntegerSpecimen] = []

    for i in range(12):
        exp_a = base_exp + (i * 10_007)
        exp_b = exp_a + period * (i + 1)
        delta = (2 * i) + 1  # Odd offset

        spec_a = SparseIntegerSpecimen(f"C{i:02d}_A", exp_a, delta)
        spec_b = SparseIntegerSpecimen(f"C{i:02d}_B", exp_b, delta)
        pairs.append((spec_a, spec_b))
        corpus.extend([spec_a, spec_b])

    # 3. Phase 1: Observe initial addresses across 8 axes
    t_obs1_start = time.perf_counter()
    address_ledger: Dict[str, List[int]] = {}
    for item in corpus:
        address_ledger[item.label] = [
            eval_sparse_mod(item.exponent, item.delta, q) for q in initial_axes
        ]
    t_obs1_end = time.perf_counter()

    initial_collisions = 0
    for spec_a, spec_b in pairs:
        if address_ledger[spec_a.label] == address_ledger[spec_b.label]:
            initial_collisions += 1

    # 4. Phase 2: Non-destructive axis selection & extension
    new_axis = 29
    t_ext_start = time.perf_counter()
    for item in corpus:
        new_coord = eval_sparse_mod(item.exponent, item.delta, new_axis)
        address_ledger[item.label].append(new_coord)
    t_ext_end = time.perf_counter()

    # 5. Audit: Verify collision resolution & prefix immutability
    all_axes = initial_axes + [new_axis]
    resolved_pairs = 0
    for spec_a, spec_b in pairs:
        if address_ledger[spec_a.label] != address_ledger[spec_b.label]:
            resolved_pairs += 1

    audit_mismatches = 0
    for item in corpus:
        replayed = [eval_sparse_mod(item.exponent, item.delta, q) for q in all_axes]
        if replayed != address_ledger[item.label]:
            audit_mismatches += 1

    unique_addresses = len({tuple(addr) for addr in address_ledger.values()})
    t_end = time.perf_counter()

    deterministic_core = {
        "benchmark_id": "PureAA-100M-Digits-Sparse-Nondestructive-v1",
        "min_decimal_digits": min(x.decimal_digits for x in corpus),
        "max_decimal_digits": max(x.decimal_digits for x in corpus),
        "min_bit_length": min(x.bit_length for x in corpus),
        "max_bit_length": max(x.bit_length for x in corpus),
        "corpus_size": len(corpus),
        "pair_count": len(pairs),
        "initial_axes": initial_axes,
        "added_axis": new_axis,
        "initial_collisions_verified": initial_collisions,
        "resolved_pairs_after_extension": resolved_pairs,
        "unique_addresses_final": unique_addresses,
        "nondestructive_replay_mismatches": audit_mismatches,
        "sample_pair_0": {
            "A": pairs[0][0].to_dict(),
            "B": pairs[0][1].to_dict(),
            "address_A": address_ledger[pairs[0][0].label],
            "address_B": address_ledger[pairs[0][1].label],
        },
    }

    canonical_json = json.dumps(deterministic_core, sort_keys=True, separators=(",", ":"))
    deterministic_sha256 = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    result = {
        "deterministic_sha256": deterministic_sha256,
        "timing_ms": {
            "initial_8_axis_observation_ms": round((t_obs1_end - t_obs1_start) * 1000, 3),
            "non_destructive_axis_append_ms": round((t_ext_end - t_ext_start) * 1000, 3),
            "total_elapsed_ms": round((t_end - t_start) * 1000, 3),
        },
        "core": deterministic_core,
    }
    return result


if __name__ == "__main__":
    output = run_100m_digit_benchmark()
    print(json.dumps(output, indent=2, ensure_ascii=False))
