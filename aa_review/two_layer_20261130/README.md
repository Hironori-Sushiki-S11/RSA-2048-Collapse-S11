# AA 二層完了判定 — 独立レビュー用再現資料 (2026-11-30)

This is a **separate task** from [the 2026-11-29 fixed-SHA review](../REVIEW_TASK_20261129.md). It must not alter those original claim IDs, source freeze, or existing independent-review verdicts.

## Purpose / 目的

Keep **finite-corpus Identity Complete** (Collision Potential Phi = 0) distinct from **multiplicative-generation certification** (PRIME / COMPOSITE / UNRESOLVED). This is a task-relative evidence-status gate; it does **not** claim novel primality, factorization, or factor-blind adaptive axis discovery.

## Files

- [Audit/reproducer](AA_two_layer_observation_audit_20261130.py)
- [Archived output](AA_two_layer_observation_results_20261130.json)
- [Japanese mathematical report](AA_two_layer_observation_report_20261130.md)
- [Independent reviewer task](REVIEW_TASK.md)
- [SHA-256 manifest](SHA256SUMS.txt)

## Reproduction

Use Python 3 with `sympy` 1.14.x for the **validation-only** independent prime oracle. The decision path does not import or call sympy or enumerate factors.

```sh
python -m pip install 'sympy>=1.14,<1.15'
python AA_two_layer_observation_audit_20261130.py
sha256sum -c SHA256SUMS.txt
```

The audit regenerates the JSON in the same folder. Compare the resulting JSON exactly with the archived SHA-256, rather than relying on a narrative summary.

Previously observed in the author/ChatGPT environment: integers 2..20,000 (19,999 inputs), 251 PRIME_CERTIFIED_BY_FINITE_COVERAGE, 15,246 COMPOSITE_CERTIFIED, 4,502 UNRESOLVED, zero false certificates among the 15,497 certified results; 20,006 paired AA-coordinate vs direct-residue checks with zero mismatches. These are **reproduction targets**, not independent-review conclusions.

## Relevant definitions

With selected axes B and M=lcm(B), current (distance,direction) Address equality is congruence modulo M. Identity complete means Phi=0 for the current finite corpus. Independently for any N>=2:

1. `g=gcd(N,M)` and `1<g<N` certifies composite;
2. `g=1` with coverage of every integer 2..floor(sqrt(N)) as a divisor of M certifies prime;
3. otherwise: unresolved.

The GCD signal is fully determined by existing residues: `gcd(N,M)=gcd(N mod M,M)`. Neither rule supplies a new AA-specific observable or a method of choosing the next axis from unknown factors. Diagnostic axis 521 in the large alias case is planted **after the fact**, not discovered by Select.

## Review boundaries

Use the fixed claim wording in [REVIEW_TASK.md](REVIEW_TASK.md). Record an exact commit SHA after this review branch is frozen, the environment, full command/stdout, case counts, counterexamples, and any disagreement. Compare mathematical soundness, implementation fidelity, reproducibility and the limits of interpretation **separately**. A report of `UNRESOLVED` is not proof of primality nor proof of compositeness.

This folder does not create a real external AI API call, human peer review, or an independent packet merely by being committed. Existing finite-corpus AA proofs and applications remain unchanged.
