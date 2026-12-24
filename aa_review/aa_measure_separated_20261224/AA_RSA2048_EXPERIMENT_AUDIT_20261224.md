# AA RSA-2048 Experiment Audit

Audit date: 2026-12-24

## Revisions and result

- Arbitrary-precision experiment runs recorded below used repository revision `94d677445074d1af2a1e9d2287057310cffa6812`, before PR #42.
- Current `main` includes PR #42, merge commit `e371b00909e29911183400994a8ca7d20ae96a8e`.
- On the merged revision, `SHA256SUMS.txt` still lists the `results.json` digest as `d521d35e1557edcdb519281cb7548c4c768831e5e7e096078c257d58f1903861`; the `experiment.py` digest is now `9364f146b4ce1240a3fbc6f58c0a82cc7297ce12106ceae086868bd8b3325e3d`.

The original experiment was reproduced at its 18-digit and 24-digit scales using a temporary Python arbitrary-precision implementation of the pre-PR-42 candidate-window logic. All ten cases matched the pre-merge log's selected axes and candidate-count transitions; each ended with one candidate and `verified=True`.

Two separately generated 2048-bit public moduli were processed by that temporary implementation using a 3,000,000-candidate window. One run ended with zero candidates; the other ended with one candidate that failed the exact square-difference check. Neither run verified `pq = N` or factored RSA-2048. These trials did not run current `main`'s post-PR-42 implementation.

## Method and scope

- The committed `experiment.py` was not modified.
- The temporary runner preserved the pre-PR-42 source's axis pool (`primerange(3, 2000)`), modular-square-residue predicate, sampled greedy axis scoring, candidate filtering, and exact Fermat-form verification. Candidate values were Python arbitrary-precision integers rather than NumPy `int64`.
- For baseline comparison, the same deterministic `random.Random(20261224 + digits)` inputs and `nextprime` calls were used.
- For RSA trials, OpenSSL generated temporary key material in a pipe; only each public modulus was passed to the runner. Private keys and factors were not read or saved. No `factorint`, ECM, NFS, or OAEP operation was used.
- Timings are wall-clock measurements from this environment and are not portable performance guarantees.

## Baseline reproduction (pre-PR-42 logic)

`verified=True` means the sole remaining window candidate `a` satisfied the exact check: for integer `b = isqrt(a*a - N)`, `(a-b)*(a+b) == N`.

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

All ten cases had the same selected-axis sequences and per-axis remaining-count transitions as the previously recorded original NumPy run. Timings above are for the slower pure-Python arbitrary-precision implementation.

## RSA-2048 public-modulus trials (temporary pre-PR-42 runner)

Both inputs were 617 decimal digits (2048 bits), and used `W = 3,000,000` beginning at `ceil(sqrt(N))`. They were independently generated moduli; differing outcomes are not a repeatability discrepancy.

### Trial 1

- Selected axes (17): `[3, 13, 23, 17, 29, 43, 41, 47, 1579, 829, 1487, 1499, 1381, 761, 97, 241, 53]`
- Remaining-candidate transitions: `[3000000, 1000000, 461538, 220741, 103874, 50139, 24447, 11948, 5826, 2807, 1341, 616, 274, 114, 42, 13, 2, 0]`
- Remaining candidates: `0`; `verified=False`; `pq=N` was not verified.
- Runner time: `14.902 s`.
- Process peak RSS: `824.9 MiB`. This process had already run the ten baseline cases; this is not an isolated RSA-trial memory measurement.
- No modulus hash was recorded for this trial.

### Trial 2 (separate process)

- Modulus SHA-256: `c242750acb0e78601b0990add9600f4e95497b49637196d1e630db2ca5ed1e05`
- Selected axes (17): `[5, 17, 19, 23, 29, 31, 37, 73, 919, 307, 1747, 1487, 1129, 743, 1723, 269, 433]`
- Remaining-candidate transitions: `[3000000, 1800000, 847059, 401236, 191906, 92647, 44884, 21752, 10664, 5213, 2513, 1192, 556, 248, 107, 37, 11, 1]`
- Remaining candidates: `1`, but `verified=False`; it failed the exact-square/product check, so `pq=N` was not verified.
- Runner time: `36.234 s`.
- Isolated process peak RSS: `385.2 MiB`.

These runs only filtered a bounded 3,000,000-integer interval beginning at `ceil(sqrt(N))` (a 1024-bit-scale integer); they did not search the full factor space.

## PR #42 changes and current-main constraint

PR #42 replaced materialization of the full candidate window with a bitset, reducing memory for the window itself. The existing deterministic `results.json` digest was retained, while `experiment.py` and the recorded run log changed.

Current `main` still has a 2048-bit input obstacle in the axis-selection path: at line 25, sampled candidates are converted with `np.array(sub, dtype=np.int64)`. For candidates near `sqrt(N)` from a 2048-bit modulus, the Python integers are about 1024 bits and cannot be represented as `int64`. If only one candidate remains, line 40 also constructs the returned candidate as a NumPy `int64` array. Current `main`'s bitset storage therefore does not by itself make its full run path support RSA-2048-sized candidate values. This is a code-path constraint inferred from the current source; the post-PR-42 implementation was not run against an RSA modulus in this audit.

The current file also has no external-modulus input path; lines 43–47 generate its fixed 18-/24-digit test inputs internally. The RSA measurements above used neither this current script nor its bitset implementation.

## Reproducibility status and interpretation

The baseline is deterministic under the recorded seed and dependency versions. The temporary arbitrary-precision runner, exact environment lock, and Trial 1 modulus fingerprint were not retained. Thus this document records observed measurements and limitations but is not a complete artifact for independently replaying the RSA trials.

A baseline `verified=True` validates the generated small semiprime because its factors lie in the configured candidate window. A zero- or one-candidate result for an RSA modulus is not factorization unless the exact verification succeeds; neither RSA trial succeeded.
