# PureAA architectural evaluation and guide to independent verification (v1 → v2)

[日本語](EVALUATION_JA.md) · [Overview](../README.md) · [Review guide](../AI_REVIEW_GUIDE.md)

**Both versions retain nine coordinates per integer. Changing how the ninth axis is chosen increases the number of distinct Addresses from 23 to 24.** This experiment lets us separate the work of choosing an axis from the information retained afterward.

This project evaluation draws on public code and reruns. It does not certify completion of an external audit.

## 1. Two experiments with the same starting point

The corpus contains 24 integers with 100,000,001 to 100,061,747 decimal digits. Each is supplied as $N=2^E+\delta$. The code uses `(pow(2, E, q) + delta) % q` to compute a coordinate directly. The initial axes are `3, 5, 7, 11, 13, 17, 19, 23`. The two integers in each pair share an offset and have an exponent gap of $7920k$ for $k=1,\ldots,12$, deliberately creating collisions.

| Stage | Ninth axis | Designated pairs separated | Distinct Addresses | Replay mismatches |
|---|---|---:|---:|---:|
| Initial eight axes | None | 0/12 | 12 | N/A |
| v1 · PR #13 | Fixed 29 | 11/12 | 23 | 0 |
| v2 · PR #14 | Selected 47 | 12/12 | 24 | 0 |

Each version starts from the same eight axes. The two members of C06 both yield 8 modulo 29. Modulo 47 they yield 29 and 41. The two runs use alternative ninth axes.

## 2. What the algorithm evaluates and retains

The loop checks which of the 12 designated pairs still collide. It considers a pool of 50 primes starting at 29 in ascending order, maximizing the number of pairs separated and breaking ties in favor of the smallest prime. It stopped at the sixth candidate because that candidate separated every pair.

| q | 29 | 31 | 37 | 41 | 43 | **47** |
|---|---:|---:|---:|---:|---:|---:|
| $\mathrm{ord}_q(2)$ | 28 | 5 | 36 | 20 | 14 | 23 |
| Pairs separated | 11 | 0 | 0 | 0 | 11 | **12** |

The multiplicative order of 2 modulo each candidate explains the scores. A pair collides exactly when that order divides its exponent gap. For 29 and 43, only C06 ($k=7$) survives. For 47, the order is 23, which divides none of the gaps. The implementation scores actual residues. The order calculation provides a separate check.

**One round evaluated six axes and retained one.** Scoring took $6\times12\times2=144$ residue evaluations. The loop computed the selected coordinate again for all 24 inputs before appending it. Initial observations and full replay also cost work. One extra axis is minimal for this corpus. Minimum total computation remains unproven.

## 3. IKERU TABLE and resource use

IKERU TABLE asks how the parts support one another. The stored Addresses reveal collisions, the collisions guide selection, and replay checks the resulting update.

| Dimension | What to check |
|---|---|
| Computation | Generate coordinates from sparse inputs and count the cost of candidate scoring. |
| Preservation | Append a coordinate while keeping the first eight intact. |
| Autonomy | Select from a predefined pool using a predefined rule and the current collisions. |
| Expansion | Stop when all designated pairs separate. This run required one round. |
| Accuracy | Check uniqueness across all 24 inputs separately from replay using the same formula. |
| Continuity | Reuse coordinates within a run. Long-term operating costs remain unmeasured. |

**How much additional work can we avoid by using relationships among observations we already hold?** A fair comparison would measure time, memory and unresolved pairs under identical inputs and final checks. These Layer-1 runs establish no universal identification guarantee, general factorization method, RSA break, runtime advantage or energy saving.

## 4. Reproduction and evidence

Verify the manifest at the pinned revision below, then follow the review instructions for both runs. The hashes below cover the deterministic `core` and exclude timing. An additional check across all 276 unordered pairs gives 12 collisions initially, one in v1 and zero in v2.

[PR #13](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/13) · [PR #14](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/14) · [SHA256SUMS.txt](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/SHA256SUMS.txt) · [REVIEW_TASK.md](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/REVIEW_TASK.md)

- v1 · [Python](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_nondestructive_bench.py) · [JSON](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_results.json)  
  `783e7ac5360bae45a1e3c988010113a36e85fe200321c8a85d26e81440882134`
- v2 · [Python](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_adaptive_v2.py) · [JSON](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/a74ab60d45eeaff7cc71bb1b7e7c31b06a540d2a/aa_review/aa_100m_digits_sparse_20261213/pureaa_100m_digits_adaptive_v2_results.json)  
  `931fdb6e328e3c84b9dca036805e4c8ac0cc6b244f054398e0bc8be5dbd3eb4b`
