#!/usr/bin/env python3
"""Supplementary uncensoring run: same 15-digit blind cases from
results.json, re-run with a 20,000,000 node limit so the median node
count is not censored by the 2,000,000 cap.  Only N is passed to the
binary; true factors verify the output."""
import json
import statistics
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
results = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
cases = [c for c in results["blind_cases"] if c["digits"] == 15]
rows = []
for c in cases:
    proc = subprocess.run(
        [str(HERE / "AA_reconstructor128"), str(c["N"]),
         "--node-limit", "20000000"],
        capture_output=True, text=True, timeout=60)
    f = dict(t.split("=", 1) for t in proc.stdout.split() if "=" in t)
    verified = None
    if proc.returncode == 0:
        verified = {int(f["p"]), int(f["q"])} == {c["p"], c["q"]}
    row = {"N": c["N"], "exit": proc.returncode, "result": f.get("result"),
           "nodes": int(f["nodes"]), "elapsed_ms": float(f["elapsed_ms"]),
           "verified": verified}
    rows.append(row)
    print(row)
succ = [r for r in rows if r["exit"] == 0]
summary = {
    "digits": 15,
    "node_limit": 20000000,
    "samples": len(rows),
    "success": len(succ),
    "aborted": len(rows) - len(succ),
    "median_nodes_all": statistics.median(r["nodes"] for r in rows),
    "median_nodes_success": (
        statistics.median(r["nodes"] for r in succ) if succ else None),
    "max_nodes_success": max((r["nodes"] for r in succ), default=None),
    "all_successes_verified": all(r["verified"] for r in succ),
}
print(summary)
(HERE / "scaling_extra.json").write_text(
    json.dumps({"summary": summary, "cases": rows}, indent=2) + "\n",
    encoding="utf-8")
