#!/usr/bin/env python3
"""Read-only evidence-gated comparison of independent AA review packets.
This tool compares reviewer-declared evidence links. It does NOT validate
primary-source truth, mathematical validity, or reviewer independence.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

STATES = {"SUPPORTED", "CONTRADICTED", "NOT ESTABLISHED", "NOT ASSESSED"}
TYPES = {"FORMAL", "IMPLEMENTATION", "EMPIRICAL", "REPRODUCIBILITY", "PROTOCOL", "PROCEDURE"}


def validate(packet):
    errors = []
    if not isinstance(packet, dict):
        return ["packet must be a JSON object"]
    for key in ("reviewer", "repository", "commit_sha"):
        if not isinstance(packet.get(key), str) or not packet[key].strip():
            errors.append(f"{key} must be a nonempty string")
    evidence, claims = packet.get("evidence"), packet.get("claims")
    if not isinstance(evidence, list) or not evidence:
        errors.append("evidence must be a nonempty list")
        evidence = []
    if not isinstance(claims, list) or not claims:
        errors.append("claims must be a nonempty list")
        claims = []
    refs = set()
    for i, e in enumerate(evidence):
        if not isinstance(e, dict):
            errors.append(f"evidence[{i}] must be an object")
            continue
        eid = e.get("id")
        if not isinstance(eid, str) or not eid or eid in refs:
            errors.append(f"evidence[{i}].id missing or duplicate")
        else:
            refs.add(eid)
        for field in ("source", "location", "statement", "establishes", "does_not_establish"):
            if not isinstance(e.get(field), str) or not e[field].strip():
                errors.append(f"evidence[{i}].{field} missing")
        if e.get("status") != "READ":
            errors.append(f"evidence[{i}] not READ")
        if e.get("type") not in TYPES:
            errors.append(f"evidence[{i}].type invalid")
    claim_ids = set()
    for i, c in enumerate(claims):
        if not isinstance(c, dict):
            errors.append(f"claims[{i}] must be an object")
            continue
        cid = c.get("id")
        if not isinstance(cid, str) or not cid or cid in claim_ids:
            errors.append(f"claims[{i}].id missing or duplicate")
        else:
            claim_ids.add(cid)
        if c.get("state") not in STATES:
            errors.append(f"claims[{i}].state invalid")
        for field in ("proposition", "conditions", "layer"):
            if not isinstance(c.get(field), str) or not c[field].strip():
                errors.append(f"claims[{i}].{field} missing")
        cited = c.get("evidence_ids")
        if not isinstance(cited, list) or not cited or any(x not in refs for x in cited):
            errors.append(f"claims[{i}].evidence_ids missing or unknown")
    return errors


def compare(packets):
    failures = []
    for p in packets:
        issues = validate(p)
        if issues:
            failures.append({"reviewer": p.get("reviewer") if isinstance(p, dict) else None, "errors": issues})
    if failures:
        return {"gate": "BLOCKED", "validation_errors": failures, "comparisons": []}
    revisions = {(p["repository"], p["commit_sha"]) for p in packets}
    if len(revisions) != 1:
        return {"gate": "BLOCKED", "reason": "different repository or exact commit_sha", "comparisons": []}
    names = [p["reviewer"] for p in packets]
    if len(set(names)) != len(names):
        return {"gate": "BLOCKED", "reason": "reviewer names must be distinct", "comparisons": []}
    grouped = defaultdict(dict)
    for p in packets:
        for c in p["claims"]:
            grouped[c["id"]][p["reviewer"]] = c
    results = []
    for cid, by in sorted(grouped.items()):
        states = {c["state"] for c in by.values()}
        signatures = {(c["proposition"], c["conditions"], c["layer"]) for c in by.values()}
        status = ("INCOMPLETE_COVERAGE" if len(by) != len(packets)
                  else "DISAGREEMENT" if len(states) > 1 or len(signatures) > 1
                  else "AGREEMENT")
        results.append({
            "claim_id": cid, "result": status,
            "source_divergence": len(signatures) > 1,
            "assessments": {
                name: {
                    "state": c["state"], "proposition": c["proposition"],
                    "conditions": c["conditions"], "layer": c["layer"],
                    "evidence_ids": c["evidence_ids"]
                } for name, c in sorted(by.items())
            }
        })
    return {
        "gate": "VALIDATED_PACKET_SHAPE_ONLY",
        "repository": packets[0]["repository"],
        "commit_sha": packets[0]["commit_sha"],
        "reviewers": names, "comparisons": results,
        "boundary": "Only declared schema and evidence links are checked; truth and independence are not verified."
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("packets", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        packets = [json.loads(path.read_text(encoding="utf-8")) for path in args.packets]
        result = compare(packets)
    except (ValueError, OSError) as error:
        print(json.dumps({"gate": "BLOCKED", "error": str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 2 if result["gate"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
