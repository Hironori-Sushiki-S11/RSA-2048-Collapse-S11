# AA Second-Layer Shared Observation — 2026-11-30

## Conclusion

The same AA Address (distance, direction) residue was retained once and reused to refute *two different predefined structural hypothesis families*: perfect powers Pp and constrained-gap products Dd. A dynamic q selector used each surviving hypothesis' exact rejection fraction under a uniform-residue model, **without peeking at N mod q** before selecting that new q.

The hypotheses themselves (five prime exponents and eight factor gaps) were fixed by a human. The experiment does **not** discover unknown factors or general product structure.

## Evidence

- **2,374 integers** in five input groups. All three selection policies compared cached-AA-decoded residues with direct N mod q; **0 output differences** and **0 independently known true constrained hypotheses falsely rejected**.
- Prime held axes: 3, 5, 7, 11, 13. New prime candidate axes: 17..251, maximum **3 new axes** per integer.
- Random 128-bit input (200): the average remaining predefined hypotheses after greedy Select was **0.135**, compared to **1.645** for ascending axes and **1.675** for fixed-seed random choice. Greedy removed 590 candidate hypotheses, ascending 288, random 282 after the same initial held-axis evaluation.
- All 1,999 integers 2..2000: greedy remaining **0.2396**, ascending **1.4657**, with positive-construction oracle truth verified by separate generation and not used in Select.
- Random 128-bit 200 cases: 1,477 unique residue computations fed 9,056 modular hypothesis checks, including 1,033 axis events applied to both hypothesis families.
- Constrained-gap positive 80: remaining after greedy **1.2375** vs ascending **2.6500**.
- Perfect-power positive 80: remaining after greedy **1.3000** vs ascending **2.2000**.
- 15 adversarial numbers constructed to equal 1 modulo all candidate odd prime axes: **0 extra exclusions** even though the selector's uniform-residue expected score remains positive.
- The deterministic aggregate SHA-256 is **bbb79a189a6e50cf8667efa6025cd1e0749a4d74ec0189087beb640754d1619e**, confirmed on an isolated rerun.

## Significant 1517 observation

For N=1517, greedy tries 211, 251, 241. The remaining gap hypothesis is **D4**, consistent with 1517=37×41. Yet D4 was among the **predeclared** choices; surviving a modular necessary-condition test cannot prove it is true, nor reveal the two factors. No classical factorization, primality claim, or RSA conclusion is made.

## Limits, comparison and future Blind Spot

The selection score assumes residues distributed uniformly modulo q. The adversarial examples show that predicted elimination is **not guaranteed**. It is used for target-blind ranking, not soundness. This is a *constrained hypothesis-elimination* metric, not a count of eliminated factor pairs.

The Python greedy scorer is slower than simpler selection baselines on the tested finite workloads. This packet does not establish end-to-end AA time or RAM advantage. The Address ledger is shared for tests within a target; long-lived reuse across genuinely different tasks and total memory are not demonstrated. Next question: whether stored background/Collision information can **create** an unknown structural hypothesis and provide a calibrated, cost-aware Select.
