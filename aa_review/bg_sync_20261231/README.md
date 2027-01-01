# Collision → observation Select: execution ledger (2026-12-31)

## Actual local test
The exact Python source is `aa_bg_sync_select_v01.py`, depending on `aa_bg_sync_standalone.py` in the same directory. Command:

```sh
python aa_review/bg_sync_20261231/aa_bg_sync_select_v01.py
```

Observed local stdout (Python container, current working directory /mnt/data):

```json
{"general_proof": "open", "relation_count": 2, "selected": ["proof-bridge:unbounded-domain", "recount:points"], "status": "PASS", "unresolved_incidents": ["REP-005"]}
```

SHA-256 for the **local Python script** after using a portable relative output path: `2b05e76636caf23e9ed8ffa0a7a221b273fe2166fdffbd5b8437129af402dd5b`. Local JSON: `62745355a332b60a8bd85f8a46ae784ab65fa0470db30ffdf384284d3efef983`; local stdout log: `37f8f2c4c979b19f1168bf4a6ac206c4a69c73ea209682ea144427cc94a424cf`. These are reported local hashes, not an independently audited GitHub Actions run.

## Mechanism and limitations

1. Construct exact rational map for n=6 with relative speeds (1,9,10,11,12). Dataset: 170 map cells, 8 valid point cells, 4 valid interval cells.
2. Compare five synthetic claims; 3 matches and 2 intentionally injected anomalies: nine valid point cells and universal proof established.
3. Extract **observed dependencies** from collision metadata and the actual map structure: point metric → exact rational recount; universal claim → finite-vs-general domain bridge. This is not discovery of the underlying cause. Arithmetic/boundary causes remain explicitly unverified hypotheses.
4. Select the next uncovered observation according to how many unresolved issues it touches, tie-break lexicographically. Preserve the unselected alternatives and record before/after in an append-only *in-memory* history. Local file output is serialized history, but there is not yet an externally append-only persistent log.
5. Exact rational recounting gave 8 points and contradicted the injected count of 9. The run left the simulated report REP-005 unresolved.
6. The prototype used a hand-programmed selection rule. Its deferred tasks included formalizing the general argument, independent CI reproduction, and autonomous second-layer integration with IKERU TABLE and BG-Sync.

[Section 3.10](../../AA-pi/runner-phase-transfer-20261231/CHATGPT_PROOF_DETOUR_REPORT_20270101_JA.md#phase-relations) connects phase reversal, overlapping obstructions (Collision), and the shared odd-integer sequence for all velocity pairs to the [declaration](../../AA-pi/runner-phase-transfer-20261231/RESEARCHER_DECLARATION_20270101_JA.md).
