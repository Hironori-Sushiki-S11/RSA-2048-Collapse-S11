# Independent Review Task — AA Two-Layer Completion Gate (2026-11-30)

**Separate review track.** Do not replace or mix the frozen claims `AA-F1` ... `AA-B1` in [REVIEW_TASK_20261129](../REVIEW_TASK_20261129.md). Review **this directory** at an explicitly recorded **exact PR head commit SHA**; do not cite a moving `main` ref. The verdict is not predetermined.

## Fixed claims for this track

| ID | Exact proposition | Evidence layer |
|---|---|---|
| AA-TL1 | A finite corpus can have zero Address Collision while the current multiplicative-generation evidence for one or more members remains unresolved. | Formal distinction + implementation case |
| AA-TL2 | The implemented GCD and complete finite coverage conditions are sound sufficient certificates for compositeness and primality, respectively, and do not classify an unsupported case as certain. | Mathematical proof + code |
| AA-TL3 | The archived run on integers 2 through 20000 using axes 2 through 40 reports 251 prime certificates, 15246 composite certificates, 4502 unresolved cases, and zero incorrect certificates under the independent validation oracle. | Execution/reproduction only |
| AA-TL4 | The archived matched comparison on 20006 integer/axis cases produces no difference between decoded AA-residue decisions and direct-residue control decisions; no AA-exclusive generative observable is established by this gate. | Matched implementation/control; scope-limited |
| AA-TL5 | The constructed pair from known prime 2^1279-1 and a planted composite has identical Address for every axis 2 through 512; the added axis 521 is a post-hoc diagnostic control, not an autonomous Select result. | Constructed counterexample + explicit boundaries |

**Scope:** AA finite-corpus identification is an existing separate research result. This packet tests *task-relative completion evidence for multiplicative structure*, not general RSA factor recovery, novel primality, nor a completed infinite corpus. Unresolved `AA-TL` claims are not grounds to downgrade an unrelated verified result.

## Independent review procedure

1. Read the [published formal basis](../../Boundary-Coordinate-Grid/IKERUSIKI_ADAPTIVE_ADDRESS_FORMAL_BASIS.md), the [audit](AA_two_layer_observation_audit_20261130.py), [report](AA_two_layer_observation_report_20261130.md) and [archived results](AA_two_layer_observation_results_20261130.json) independently. Do not claim READ for inaccessible sources.
2. Freeze the actual full PR head commit SHA, source file SHAs, Python and sympy versions. Rerun from that checkout; record stdout, JSON SHA-256, CPU/wall time and peak memory if measured.
3. Check GCD/coverage proofs without trusting the program assertions. Audit the implementation on (N=4), (7), (25), (47), (49), (1511), (1517), and on at least one fresh adversarial corpus.
4. Verify both first-layer Phi and second-layer certificates. Explicitly test M>N yet insufficient factor coverage, and a case with Phi=0 but UNRESOLVED. Confirm no factor/prime oracle enters the **decision** path.
5. Audit the same-axis AA vs AA-removed comparison. Distinguish **output equivalence** from runtime/memory superiority; no performance ratio is claimed.
6. Review the 1279-bit alias pair and verify the 521 axis is planted post-hoc. Check whether the conclusion is limited to the existing finite Address, not all possible future observations.
7. Provide one independent JSON assessment with each exact proposition above, `state` in `SUPPORTED | CONTRADICTED | NOT ESTABLISHED | NOT ASSESSED`, `conditions`, `layer`, direct evidence URL/location, and what the evidence does not establish. Include all anomalies and environment details.

Do **not** submit a synthetic copy of this task as an external review. Do not create artificial multiple reviewers or preassign positive states. Any actual independent reviewer can add a separate report through a future PR.

## Main decision to report

Does the implementation **correctly detect missing certification** after finite identification, while **not** itself supplying a factor-blind `Pick Up -> Select` for unknown generative structures? Give a separate evaluation for the mathematical premise, the code, the archived execution, and the overall AA interpretation.
