#!/usr/bin/env python3
"""Blind tests for the audit-fixed AA_reconstructor128.

The harness generates semiprimes and edge cases, but passes only N (and a
node limit) to the binary.  True factors are used solely to verify output.
Results are written to results.json next to this script.
"""
import json
import math
import random
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE / "AA_reconstructor128"
NODE_LIMIT = 2_000_000
SAMPLES_PER_DIGITS = 20
SEED = 20261221


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    # Deterministic for n < 3.3e24 with these bases; our factors are < 1e9.
    for a in (2, 3, 5, 7, 11, 13):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def random_prime(rng: random.Random, lo: int, hi: int) -> int:
    while True:
        cand = rng.randrange(lo, hi) | 1
        if is_prime(cand):
            return cand


def run_bin(args, stdin_text=None, timeout=15):
    proc = subprocess.run(
        [str(BIN)] + args,
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    fields = {}
    for token in proc.stdout.split():
        if "=" in token:
            k, v = token.split("=", 1)
            fields[k] = v
    return proc.returncode, fields, proc.stdout.strip(), proc.stderr.strip()


def blind_semiprimes():
    rng = random.Random(SEED)
    summary = {}
    rows = []
    for digits in (11, 13, 15, 17):
        lo = math.isqrt(10 ** (digits - 1))
        hi = math.isqrt(10 ** digits - 1) + 1
        cases = []
        for _ in range(SAMPLES_PER_DIGITS):
            while True:
                p = random_prime(rng, lo, hi)
                q = random_prime(rng, lo, hi)
                if p != q and len(str(p * q)) == digits:
                    break
            n = p * q
            code, f, out, err = run_bin([str(n), "--node-limit", str(NODE_LIMIT)])
            nodes = int(f.get("nodes", -1))
            ok = False
            if code == 0:
                rp, rq = int(f["p"]), int(f["q"])
                ok = rp * rq == n and {rp, rq} == {p, q}
            cases.append({
                "digits": digits, "p": p, "q": q, "N": n,
                "exit": code, "result": f.get("result"),
                "nodes": nodes, "elapsed_ms": float(f.get("elapsed_ms", -1)),
                "verified": ok,
            })
        rows.extend(cases)
        succ = [c for c in cases if c["exit"] == 0]
        aborted = [c for c in cases if c["exit"] == 2]
        summary[str(digits)] = {
            "samples": len(cases),
            "success": len(succ),
            "aborted": len(aborted),
            "not_found": len(cases) - len(succ) - len(aborted),
            "success_rate": len(succ) / len(cases),
            "abort_rate": len(aborted) / len(cases),
            "median_nodes_all": statistics.median(c["nodes"] for c in cases),
            "median_nodes_success": (
                statistics.median(c["nodes"] for c in succ) if succ else None
            ),
            "max_nodes_success": max((c["nodes"] for c in succ), default=None),
            "median_elapsed_ms": statistics.median(
                c["elapsed_ms"] for c in cases),
            "all_successes_verified": all(c["verified"] for c in succ),
        }
        print(digits, summary[str(digits)])
    return summary, rows


def edge_cases():
    cases = [
        # label, args, stdin, expected exit
        ("prime_N_1000003", ["1000003"], None, 1),
        ("prime_N_2", ["2"], None, 1),
        ("composite_pair_441", ["441"], None, 0),
        ("even_2x1000003", ["2000006"], None, 0),
        ("multiple_of_10_product_10x1000003", ["10000030"], None, 0),
        ("multiple_of_10_product_1010", ["1010"], None, 0),
        ("N_zero", ["0"], None, 1),
        ("N_one", ["1"], None, 1),
        ("N_four", ["4"], None, 0),
        ("square_1000003^2", ["1000006000009"], None, 0),
        ("u128_max_small_limit",
         ["340282366920938463463374607431768211455", "--node-limit", "1000"],
         None, 2),
        ("ten_to_38_small_limit",
         [str(10 ** 38), "--node-limit", "1000"], None, 2),
        ("stdin_balanced_fixture", ["-"], "1000036000099\n", 0),
        ("input_alpha", ["abc"], None, 3),
        ("input_negative", ["-5"], None, 3),
        ("input_above_u128_max",
         ["340282366920938463463374607431768211456"], None, 3),
        ("input_empty_stdin", ["-"], "", 3),
        ("input_bad_node_limit", ["1000036000099", "--node-limit", "xyz"],
         None, 3),
        ("input_multiple_N", ["100", "200"], None, 3),
        ("input_unknown_option", ["--bogus"], None, 3),
    ]
    rows = []
    for label, args, stdin_text, expected in cases:
        code, f, out, err = run_bin(args, stdin_text=stdin_text)
        verified = None
        if code == 0 and "p" in f:
            verified = int(f["p"]) * int(f["q"]) == int(f["N"])
        row = {
            "label": label, "args": args, "stdin": stdin_text,
            "expected_exit": expected, "exit": code,
            "pass": code == expected, "result": f.get("result"),
            "p": f.get("p"), "q": f.get("q"),
            "nodes": int(f["nodes"]) if "nodes" in f else None,
            "product_verified": verified,
            "stdout": out, "stderr": err,
        }
        rows.append(row)
        print(label, "exit", code, "expected", expected,
              f.get("result"), f.get("p"), f.get("q"),
              "nodes", row["nodes"])
    return rows


def main():
    code, _, out, _ = run_bin(["--self-test"])
    print("self-test exit", code, out)
    code_f, _, out_f, _ = run_bin(["--fixtures"], timeout=30)
    print("fixtures exit", code_f)
    print(out_f)
    summary, blind_rows = blind_semiprimes()
    edges = edge_cases()
    results = {
        "seed": SEED,
        "node_limit": NODE_LIMIT,
        "samples_per_digits": SAMPLES_PER_DIGITS,
        "self_test_exit": code,
        "fixtures_exit": code_f,
        "fixtures_stdout": out_f,
        "blind_summary": summary,
        "blind_cases": blind_rows,
        "edge_cases": edges,
    }
    (HERE / "results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8")
    ok = (code == 0 and code_f == 0
          and all(r["pass"] for r in edges)
          and all(s["all_successes_verified"] for s in summary.values()))
    print("OVERALL", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
