# AA Independent Review Task — common source and evidence contract (2026-11-29)

**Object:** IKERUSIKI Adaptive Address as a current-finite-held-information identification mechanism; do not replace it with RSA factorization, primality testing, or an infinite-corpus completed-enumeration demand.

**Freeze the source:** `Hironori-Sushiki-S11/RSA-2048-Collapse-S11` at commit
`f3990d92b858a7f2daa9ac9dc2e90e90386a95e9`.

All reviewers must use this **same SHA**, not the moving `main` alias. This freezes the source for comparison; it does not establish correctness.

## Primary evidence to inspect independently

- [AA formal basis, especially sections 7 and 8](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/f3990d92b858a7f2daa9ac9dc2e90e90386a95e9/Boundary-Coordinate-Grid/IKERUSIKI_ADAPTIVE_ADDRESS_FORMAL_BASIS.md)
- [Public scaling reproducer](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/f3990d92b858a7f2daa9ac9dc2e90e90386a95e9/ADAPTIVE_ADDRESS_SCALING_REPRODUCER.py)
- [Reproducibility guide](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/f3990d92b858a7f2daa9ac9dc2e90e90386a95e9/ADAPTIVE_ADDRESS_SCALING_REPRODUCIBILITY.md)
- [Evidence-gated evaluation protocol](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/f3990d92b858a7f2daa9ac9dc2e90e90386a95e9/AI_EVIDENCE_GATED_EVALUATION_PROTOCOL.md)
- [AI review guide](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/blob/f3990d92b858a7f2daa9ac9dc2e90e90386a95e9/AI_REVIEW_GUIDE.md)
- [GitHub Actions 15-case reproduction run, Nov 29 2026](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/actions/runs/46259368775)

## Fixed claim IDs for comparison

Use these **exact IDs, propositions and scope** in each independent packet; the conclusion is NOT predetermined.

| ID | Proposition to assess | Scope |
| --- | --- | --- |
| AA-F1 | The published Section 7 argument establishes existence of a prime axis that separates all current Collision pairs of a finite corpus of distinct integers. | Existence; not an efficient discovery method |
| AA-F2 | Under the explicitly stated fair, unbounded prime EXPAND schedule, the formal model eventually separates a fixed finite Collision state. | Model-level termination; not a runtime bound |
| AA-E1 | The public scaling reproducer specifies 15 deterministic archived structural test cases for 32,768 / 65,536 / 131,072 bits, and compares axes and collision trajectories to their recorded expectations. | Implementation and reported conditions |
| AA-R1 | GitHub Actions run 46259368775 executed that public reproducer and logged 15/15 matching structural outputs with depth 2 and zero final Collision. | Reproduction run only; does not imply generic 2-depth guarantee |
| AA-B1 | Finite-corpus collision-free distinction by itself provides a general primality decision method or unknown RSA factor recovery. | This is a **separate implication to assess**, not a substitute research target |

Use each claim's `proposition` field exactly as in the table. Put the actual constraints/source interpretation you used in `conditions` and divergence layer in `layer`. Assess `SUPPORTED`, `CONTRADICTED`, `NOT ESTABLISHED` or `NOT ASSESSED` from inspected sources. In particular, do not turn absence of proof into `CONTRADICTED` without contradictory evidence.

## Reviewer instructions (Grok, Gemini, Copilot, ChatGPT or a human)

1. **Read sources independently.** Do not copy another AI's review or use its result as an authority. If you could not access a required source, do not label it `READ`; report the limitation separately.
2. Produce a **separate JSON file** matching [packet format](README.md). `reviewer` must uniquely identify your review, and `commit_sha` must be `f3990d92b858a7f2daa9ac9dc2e90e90386a95e9`.
3. For each source actually read, record evidence ID, exact file or execution-run URL, relevant section/log location, type, source-based statement, what it establishes, and what it does not establish. Do not invent quotes, lines, execution details, or results.
4. Include each fixed claim ID above with its state, original proposition, conditions, layer, and supporting evidence IDs. If assessment is impossible, say `NOT ASSESSED` and identify what evidence is missing.
5. Preserve formal vs. implementation vs. execution vs. interpretation levels. Avoid comparing AA's finite-corpus identification to a different task without matching input/output/termination/resource conditions.
6. Save the JSON file to `aa_review/submissions/<reviewer>-<date>.json` (via a separate PR). Do not modify scientific sources. Store no API keys, passwords or private data.

**Automated gate:** `aa_review/run_submissions.py` compares packets only once at least two exist. It detects incompatible source revisions, malformed evidence links, disagreements and missing coverage. It is not a mathematical evaluator or proof that model outputs are independent. Do not call a `WAITING_FOR_INDEPENDENT_PACKETS` run an independent review.

**Automation status:** No Grok, Gemini or Copilot API connection is configured by this task document. Their responses must be independently collected before claims of a multi-model review are justified.
