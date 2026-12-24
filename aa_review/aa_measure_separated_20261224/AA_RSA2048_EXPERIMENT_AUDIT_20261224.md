# AA RSA-2048 Experiment Audit

Audit date: 2026-12-24  
Repository revision examined: `94d677445074d1af2a1e9d2287057310cffa6812` (`main`)  
Experiment source: `experiment.py`

## Executive result

The repository experiment was reproduced at its original 18-digit and 24-digit scales using a temporary Python arbitrary-precision implementation of the candidate-window logic. All ten cases matched the original log's selected axes and candidate-count transitions; each ended with one candidate and `verified=True`.

Two separately generated 2048-bit public moduli were also processed by that temporary implementation using a 3,000,000-candidate window. One run ended with zero candidates; the other ended with one candidate that failed the exact square-difference check. Neither run verified `pq = N` or factored RSA-2048.

The RSA tests did not execute the committed `experiment.py` unchanged: it does not accept an external `N`, and line 11 stores candidates in a NumPy `int64` array. The arbitrary-precision runner was transient and was not committed, so the RSA measurements below are an execution record, not a checked-in reproducible test.

## Method and scope

- The checked-in `experiment.py` was read but not modified.
- The temporary runner preserved its axis pool (`primerange(3, 2000)`), modular-square-residue predicate, sampled greedy axis scoring, candidate filtering, and exact Fermat-form verification. Candidate values were Python arbitrary-precision integers rather than NumPy `int64`.
- For the baseline comparison, the same deterministic `random.Random(20261224 + digits)` inputs and `nextprime` calls were used.
- For the RSA trials, OpenSSL generated temporary key material in a pipe; only each public modulus was passed to the runner. Private keys and factors were not read or saved. No `factorint`, ECM, NFS, or OAEP operation was used.
- Timings are wall-clock measurements from this environment and are not portable performance guarantees.

## Baseline reproduction

`verified=True` here means the sole remaining window candidate `a` satisfied the code's exact check: for integer `b = isqrt(a*a - N)`, `(a-b)*(a+b) == N`.

| N decimal digits | N bits | Window | Axes reached | Remaining | Verified | Runner time |
|---:|---:|---:|---:|---:|:---:|---:|
| 18 | 60 | 3,000,000 | 17 | 1 | True | 5.915 s |
| 17 | 56 | 3,000,000 | 18 | 1 | True | 6.261 s |
| 18 | 59 | 3,000,000 | 18 | 1 | True | 6.584 s |
| 18 | 58 | 3,000,000 | 17 | 1 | True | 6.421 s |
| 18 | 59 | 3,000,000 | 17 | 1 | True | 5.571 s |
| 24 | 80 | 30,000,000 | 20 | 1 | True | 12.183 s |
| 23 | 75 | 30,000,000 | 20 | 1 | True | 12.693 s |
| 24 | 80 | 30,000,000 | 20 | 1 | True | 12.038 s |
| 23 | 76 | 30,000,000 | 21 | 1 | True | 13.839 s |
| 24 | 80 | 30,000,000 | 21 | 1 | True | 14.579 s |

All ten cases had the same selected-axis sequences and per-axis remaining-count transitions as the previously recorded original NumPy run. The pure-Python arbitrary-precision implementation was slower; the timings above are for that implementation.

## RSA-2048 public-modulus trials

Both inputs were 617 decimal digits (2048 bits), and both used the original experiment's smaller configured window, `W = 3,000,000`, beginning at `ceil(sqrt(N))`. They were independent, newly generated moduli; different results are not a repeatability discrepancy.

### Trial 1

- Selected axes (17): `[3, 13, 23, 17, 29, 43, 41, 47, 1579, 829, 1487, 1499, 1381, 761, 97, 241, 53]`
- Remaining-candidate transitions: `[3000000, 1000000, 461538, 220741, 103874, 50139, 24447, 11948, 5826, 2807, 1341, 616, 274, 114, 42, 13, 2, 0]`
- Remaining candidates: `0`; `verified=False`; `pq=N` was not verified.
- Runner time: `14.902 s`.
- Reported process peak RSS: `824.9 MiB`. This was measured in the process that had already run the ten baseline cases, so it is **not** an isolated RSA-trial memory measurement.
- No modulus hash was recorded for this trial.

### Trial 2 (separate process)

- Modulus SHA-256: `c242750acb0e78601b0990add9600f4e95497b49637196d1e630db2ca5ed1e05`
- Selected axes (17): `[5, 17, 19, 23, 29, 31, 37, 73, 919, 307, 1747, 1487, 1129, 743, 1723, 269, 433]`
- Remaining-candidate transitions: `[3000000, 1800000, 847059, 401236, 191906, 92647, 44884, 21752, 10664, 5213, 2513, 1192, 556, 248, 107, 37, 11, 1]`
- Remaining candidates: `1`, but `verified=False`; the candidate failed the exact-square/product check, so `pq=N` was not verified.
- Runner time: `36.234 s`.
- Isolated process peak RSS: `385.2 MiB`.

The candidate interval in each trial had 3,000,000 consecutive integers starting at `ceil(sqrt(N))` (a 1024-bit-scale integer). The trials only filtered that bounded interval; they did not search the full possible factor space.

## Implementation constraints and interpretation

- The committed file generates its own fixed 18-/24-digit test values at lines 23–30 and has no external-modulus input path.
- At line 11, `np.arange(..., dtype=np.int64)` cannot represent the 1024-bit candidate values needed for a 2048-bit modulus. The arbitrary-precision trials avoided this by using Python integers, so they do not demonstrate that the committed file itself accepts RSA-2048 inputs.
- The candidate window is a fixed experimental bound, not an RSA-2048-sized search guarantee. No explicit runtime or memory cap is encoded in the temporary runner; the measured 385.2 MiB peak and 36.234-second runtime apply only to Trial 2 and this environment.
- A `verified=True` baseline result validates the generated small semiprime because its factors are close enough to be represented by the configured window. A zero- or one-candidate result for an RSA modulus is not factorization unless the exact verification succeeds. Neither RSA trial succeeded.

## Reproducibility status

The baseline is deterministic under the recorded seed and dependency versions. The temporary arbitrary-precision runner, exact environment lock, and Trial 1 modulus fingerprint were not retained. Therefore, this report records the observed measurements and their limitations but is not, by itself, a complete artifact from which the RSA trials can be independently replayed.
