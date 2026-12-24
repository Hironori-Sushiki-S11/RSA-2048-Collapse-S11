# Post-Fix RSA-2048 Validation

Date: 2026-12-24
Source revision: `fc30996c72cc47ea923cfcb4fcd7f99ae0406f10` (`main`)
Source: `aa_review/aa_measure_separated_20261224/experiment.py`

## Baseline run

The full top-level experiment from the pinned source was executed in a temporary directory. All ten built-in 18-/24-digit cases completed with `remaining=1` and `verified=True`; selected axes and candidate transitions match the committed deterministic results. Generated `results.json` SHA-256:

`d521d35e1557edcdb519281cb7548c4c768831e5e7e096078c257d58f1903861`

This matches the current `SHA256SUMS.txt` digest for `results.json`.

## RSA-2048 public modulus run

A fresh RSA-2048 modulus was generated through an OpenSSL pipeline. Only N was provided to the current source's `run(N, W)` function. The top-level fixed-size benchmark loop was skipped for this isolated call; the repository file itself was not modified. Private key material and factors were not read or saved. No factoring library or OAEP operation was used.

- N size: 617 decimal digits, 2048 bits
- N SHA-256: `b8fc01f51ca9cf8a5e80df41980a5be4b0e4fec0cd3b6eae930b1207a61206e6`
- Window: `W = 3,000,000`, `[ceil(sqrt(N)), ceil(sqrt(N)) + W)`
- Runtime inside `run()`: `0.489750 seconds`
- Selected axes (16): `[3, 43, 5, 47, 1993, 71, 151, 941, 599, 881, 149, 1949, 1543, 23, 613, 619]`
- Remaining-candidate transitions: `[3000000, 1000000, 488373, 195350, 95595, 47760, 23446, 11507, 5626, 2722, 1295, 602, 269, 111, 38, 10, 1]`
- Remaining candidates: `1`
- Exact square-difference/product verification: `False`; `pq=N` was not verified
- Process peak RSS: `137.4 MiB` (includes interpreter, NumPy/SymPy imports, and precomputed residue lookup)
- Complete process wall time: `0.811 seconds`
- Error: none

The candidate-window bitset and sampled-offset axis scoring completed without the earlier `int64` overflow. The sole survivor was not an exact Fermat factor candidate. Thus this run demonstrated execution of the bounded filtering path on a 2048-bit N, not RSA-2048 factorization or recovery of p and q. The trial only covers the configured 3,000,000 values immediately above `sqrt(N)`.

## Reproducibility and limitations

The modulus was ephemeral; only its digest is recorded. The current entry point still generates its standard 18-/24-digit inputs at top level and does not expose an external-N CLI. This RSA measurement called `run()` directly using current-main source definitions. The command, dependency versions, exact source commit, digest, axes, transitions, timing, and peak RSS are recorded here; private material and the modulus itself are intentionally not included.
