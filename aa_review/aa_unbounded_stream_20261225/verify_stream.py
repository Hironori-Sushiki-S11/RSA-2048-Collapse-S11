#!/usr/bin/env python3
"""Unbounded, streaming Fermat-residue experiment using Python integers only."""

from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import itertools
import json
import math
import time
from collections import Counter
from pathlib import Path


DEFAULT_N = Path(__file__).with_name("public_modulus.txt")
AXIS_LIMIT = 1999


def primes_up_to(limit: int) -> list[int]:
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[:2] = b"\x00\x00"
    for value in range(2, math.isqrt(limit) + 1):
        if sieve[value]:
            start = value * value
            sieve[start : limit + 1 : value] = b"\x00" * (
                (limit - start) // value + 1
            )
    return [value for value in range(3, limit + 1) if sieve[value]]


def selected_axes(n: int) -> list[int]:
    """Rank axes by exact residue retention rate, then by smaller modulus."""
    scored = []
    for modulus in primes_up_to(AXIS_LIMIT):
        square_residues = {pow(value, 2, modulus) for value in range(modulus)}
        retained = sum(
            ((value * value - n) % modulus) in square_residues
            for value in range(modulus)
        )
        scored.append((Fraction(retained, modulus), modulus))
    return [modulus for _, modulus in sorted(scored)]


def ceil_sqrt(n: int) -> int:
    root = math.isqrt(n)
    return root + (root * root < n)


def exact_factor_check(a: int, n: int) -> bool:
    difference = a * a - n
    if difference < 0:
        return False
    b = math.isqrt(difference)
    return b * b == difference and (a - b) * (a + b) == n


def stream_search(n: int, max_seconds: float) -> dict:
    """Scan a0, a0+1, ... lazily; memory does not scale with search distance."""
    started = time.perf_counter()
    deadline = started + max_seconds
    axes = selected_axes(n)
    residue_sets = {
        modulus: {pow(value, 2, modulus) for value in range(modulus)}
        for modulus in axes
    }
    a0 = ceil_sqrt(n)
    scanned = 0
    axis_observations = 0
    axis_counts = Counter()
    survivors = 0
    found = None
    for a in itertools.count(a0):
        if scanned % 4096 == 0 and time.perf_counter() >= deadline:
            break
        scanned += 1
        for modulus in axes:
            axis_observations += 1
            axis_counts[modulus] += 1
            if ((a * a - n) % modulus) not in residue_sets[modulus]:
                break
        else:
            survivors += 1
            if exact_factor_check(a, n):
                found = a
                break

    elapsed = time.perf_counter() - started
    return {
        "status": "verified" if found is not None else "time_limit",
        "n_digits": len(str(n)),
        "n_bits": n.bit_length(),
        "window": None,
        "search_start": str(a0),
        "candidates_scanned": scanned,
        "candidate_axis_observations": axis_observations,
        "axes_available": len(axes),
        "distinct_axes_reached": len(axis_counts),
        "axes_reached_in_order": list(axis_counts),
        "axis_observation_counts": dict(axis_counts),
        "full_axis_survivors_in_scanned_prefix": survivors,
        "verified": found is not None,
        "factor_candidate_a": str(found) if found is not None else None,
        "elapsed_seconds": elapsed,
        "memory_model": "streaming scalar candidates; no candidate list or finite candidate window",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-file", type=Path, default=DEFAULT_N)
    parser.add_argument("--max-seconds", type=float, default=10.0)
    parser.add_argument("--expected-sha256")
    args = parser.parse_args()

    raw = args.n_file.read_bytes().strip()
    canonical_n = raw.strip()
    digest = hashlib.sha256(canonical_n).hexdigest()
    if args.expected_sha256 and digest != args.expected_sha256.lower():
        raise SystemExit(
            f"SHA-256 mismatch: expected {args.expected_sha256}, got {digest}"
        )
    try:
        n = int(canonical_n)
    except ValueError as error:
        raise SystemExit(f"Invalid decimal modulus in {args.n_file}") from error
    if n < 2:
        raise SystemExit("N must be an integer >= 2")
    if args.max_seconds <= 0:
        raise SystemExit("--max-seconds must be positive")

    result = stream_search(n, args.max_seconds)
    result["n_sha256"] = digest
    result["max_seconds"] = args.max_seconds
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
