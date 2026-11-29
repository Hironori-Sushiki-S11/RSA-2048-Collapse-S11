#!/usr/bin/env python3
"""Read-only AA review submission gate: compare real reviewer packets when present.

No models are called. A WAITING result must never be reported as an AI review.
"""
import argparse
import json
import os
from pathlib import Path

from aa_review_compare import compare


def run(input_dir, output_path):
    paths = sorted(Path(input_dir).glob("*.json"))
    if len(paths) < 2:
        report = {
            "status": "WAITING_FOR_INDEPENDENT_PACKETS",
            "received": len(paths),
            "required_minimum": 2,
            "sources": [p.name for p in paths],
            "message": "No cross-review comparison occurred. Add two or more independently produced review packets."
        }
        exit_code = 0
    else:
        try:
            packets = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            result = compare(packets)
            is_blocked = result["gate"] == "BLOCKED"
            report = {
                "status": "BLOCKED" if is_blocked else "PACKET_COMPARISON_COMPLETE",
                "sources": [p.name for p in paths],
                "comparison": result,
                "boundary": "This does not prove source accuracy, mathematical correctness or independence of reviewers."
            }
            exit_code = 1 if is_blocked else 0
        except (ValueError, OSError) as exc:
            report = {"status": "BLOCKED", "error": str(exc), "sources": [p.name for p in paths]}
            exit_code = 1

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fp:
            fp.write(
                "## AA independent reviewer packet gate\n"
                f"**Status:** {report['status']}  \\n"
                f"**Packet files:** {len(paths)}  \\n"
                "No mathematical or external-AI validation is implied by the CI status.\n"
            )
    return exit_code, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, default=Path("aa_review/submissions"))
    parser.add_argument("--output", type=Path, default=Path("aa_review/output/review-comparison.json"))
    args = parser.parse_args()
    code, report = run(args.input_dir, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
