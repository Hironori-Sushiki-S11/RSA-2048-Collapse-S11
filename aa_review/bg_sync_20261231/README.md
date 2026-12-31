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
5. Recount points with exact rational operations separately from the original cached map count: 8; deliberately false report of 9 contradicted. Proof-bridge observation does not supply the missing general theorem, so the general-proof incident remains unresolved and general-proof status remains `open`.
6. Deferred issues: original general proof; independent CI reproduction; full IKERU TABLE/BG-Sync and autonomous second-layer integration. The choice is still a hand-programmed selection rule, not AA's independently established autonomy.

**No new theorem or general proof is asserted.** The test code's earlier claims of provenance are not replaced by a fabricated independent audit; this record reports only what was locally executed.
