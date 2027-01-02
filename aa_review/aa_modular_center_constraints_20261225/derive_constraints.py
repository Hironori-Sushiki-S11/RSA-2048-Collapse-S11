#!/usr/bin/env python3
"""Derive modular constraints on a Fermat center without scanning center values."""

from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import time

DEFAULT_N_FILE = Path(__file__).with_name("public_modulus.txt")
AXIS_LIMIT = 97


def prime_axes(limit: int) -> tuple[int, ...]:
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[:2] = b"\x00\x00"
    for value in range(2, math.isqrt(limit) + 1):
        if sieve[value]:
            start = value * value
            sieve[start : limit + 1 : value] = b"\x00" * (
                (limit - start) // value + 1
            )
    return tuple(value for value in range(3, limit + 1) if sieve[value])


def square_residue_count(n: int, modulus: int) -> int:
    squares = {pow(value, 2, modulus) for value in range(modulus)}
    return sum(
        (pow(residue, 2, modulus) - n) % modulus in squares
        for residue in range(modulus)
    )


def derive(n: int, axes_to_use: int) -> dict:
    started = time.perf_counter()
    axes = prime_axes(AXIS_LIMIT)
    ranked = sorted(
        (
            (Fraction(square_residue_count(n, modulus), modulus), modulus)
            for modulus in axes
        ),
        key=lambda item: (item[0], item[1]),
    )
    selected = ranked[:axes_to_use]

    combined_modulus = math.prod(modulus for _, modulus in selected)
    compatible_class_count = math.prod(
        square_residue_count(n, modulus) for _, modulus in selected
    )
    lower_center_bound = math.isqrt(n)
    lower_center_bound += lower_center_bound * lower_center_bound < n
    upper_center_bound = (n + 1) // 2
    center_interval_size = upper_center_bound - lower_center_bound + 1
    minimum_lifts_per_crt_class = center_interval_size // combined_modulus

    constraints = [
        {
            "modulus": modulus,
            "admissible_center_residues": square_residue_count(n, modulus),
            "residue_classes_total": modulus,
            "retention_ratio": str(retention),
            "constraint": "(a^2 - N) mod modulus is a quadratic residue",
        }
        for retention, modulus in selected
    ]
    return {
        "axes_available": len(axes),
        "axes_applied": [modulus for _, modulus in selected],
        "axis_constraints": constraints,
        "combined_modulus": str(combined_modulus),
        "combined_modulus_bits": combined_modulus.bit_length(),
        "compatible_crt_classes_mod_combined_modulus": str(
            compatible_class_count
        ),
        "center_interval_from_pq_ge_2": [
            str(lower_center_bound),
            str(upper_center_bound),
        ],
        "center_interval_bits": [
            lower_center_bound.bit_length(),
            upper_center_bound.bit_length(),
        ],
        "center_interval_size": str(center_interval_size),
        "minimum_lifts_per_compatible_crt_class_in_interval": str(
            minimum_lifts_per_crt_class
        ),
        "modularly_compatible_center_values_lower_bound_in_interval": str(
            compatible_class_count * minimum_lifts_per_crt_class
        ),
        "distance_scale_constraint": (
            "none; the axes only require a^2-N to be a square residue "
            "modulo each selected prime"
        ),
        "direction_constraint": (
            "none; modular square-residue observations are invariant under "
            "the sign of (p-q)/2"
        ),
        "candidate_centers_enumerated": 0,
        "candidate_center_list_materialized": False,
        "finite_window_used": False,
        "sequential_center_scan_used": False,
        "center_recovered": False,
        "verified": False,
        "stop_reason": (
            "The finite modular observations specify residue classes, not a "
            "unique integer center; no distance-scale constraint or "
            "factor-verifying center was derived."
        ),
        "elapsed_seconds": time.perf_counter() - started,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-file", type=Path, default=DEFAULT_N_FILE)
    parser.add_argument("--axes", type=int, default=12)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args()

    raw = args.n_file.read_bytes().strip()
    digest = hashlib.sha256(raw).hexdigest()
    if args.expected_sha256 and digest != args.expected_sha256.lower():
        raise SystemExit(
            f"SHA-256 mismatch: expected {args.expected_sha256}, got {digest}"
        )
    try:
        n = int(raw)
    except ValueError as error:
        raise SystemExit(f"Invalid decimal N in {args.n_file}") from error
    if n < 3 or n % 2 == 0:
        raise SystemExit("N must be an odd integer >= 3")
    if not 1 <= args.axes <= len(prime_axes(AXIS_LIMIT)):
        raise SystemExit(
            f"--axes must be between 1 and {len(prime_axes(AXIS_LIMIT))}"
        )

    result = derive(n, args.axes)
    result["n_digits"] = len(str(n))
    result["n_bits"] = n.bit_length()
    result["n_sha256_canonical_decimal"] = digest
    result["axes_requested"] = args.axes
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
