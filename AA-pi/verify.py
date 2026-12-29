"""Reproduce two AA-pi experiments in isolated directories, without changing records."""
import csv
import hashlib
import itertools
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def reproduce(source, outputs):
    start = time.monotonic()
    manifest = dict(line.split("  ")[::-1] for line in
                    (source / "SHA256SUMS").read_text().splitlines())
    expected = {"experiment.py", "run.log", *outputs}
    if source == ROOT:
        expected.add("REPORT.md")
    require(set(manifest) == expected, "Manifest entries changed")
    for name, digest in manifest.items():
        require(hashlib.sha256((source / name).read_bytes()).hexdigest() == digest, name)
    with tempfile.TemporaryDirectory() as tmp:
        sandbox = Path(tmp)
        shutil.copyfile(source / "experiment.py", sandbox / "experiment.py")
        run = subprocess.run([sys.executable, "-I", "experiment.py"], cwd=tmp,
                             stdout=subprocess.PIPE, check=True, timeout=180)
        (sandbox / "run.log").write_bytes(run.stdout)
        for name in [*outputs, "run.log"]:
            require((sandbox / name).read_bytes() == (source / name).read_bytes(),
                    f"Reproduction mismatch: {source.name}/{name}")
        data = json.loads((sandbox / "results.json").read_text())
    print(f"{source.name}: {len(manifest)} hashes OK, outputs identical, "
          f"elapsed {time.monotonic() - start:.3f} s")
    return data


def main():
    print(platform.platform(), sys.version, flush=True)
    first = reproduce(ROOT, ["cases.csv", "example.json", "results.json"])
    sizes = {"random": 2400, "boundary": 240}
    with (ROOT / "cases.csv").open(newline="") as f:
        ids = [(row["group"], int(row["id"])) for row in csv.DictReader(f)]
    require(ids == [(g, i) for g, n in sizes.items() for i in range(n)], "case IDs")
    keys = set(itertools.product(sizes, (0, 8, 11, 12, 16, 20, 24),
                                 ("2", "7", "10", "mix", "select")))
    for row in first:
        keys.remove((row["group"], row["cap"], row["mode"]))
        n = sizes[row["group"]]
        unknown = row["unknown_ids"]
        require(unknown == sorted(set(unknown)) and all(0 <= x < n for x in unknown)
                and row["confirmed"] + len(unknown) == n and row["errors"] == 0,
                "Round 1 count or error mismatch")
    require(not keys, "Missing first-round conditions")
    print("Round 1: 2640 inputs, 70 conditions, zero incorrect certifications")
    second = reproduce(ROOT / "round-02", ["trace.csv", "results.json"])
    require([second[k] for k in ("samples", "spatial_states", "timestamped_states",
            "history_states", "returns", "signed_crossings")] == [61, 12, 61, 61, 5, 5],
            "Trace invariants")
    require(second["alias"] == dict(samples=21, turns=[5, -15], identical=True), "alias")
    keys = set(itertools.product((1, 2, 3, 4, 6, 12, 24),
                                 ("exact", "2", "3", "4", "6", "12", "24", "48", "refine")))
    for row in second["grid"]:
        key = (row["samples_per_turn"], row["precision"])
        keys.remove(key)
        counts = [row[k] for k in ("correct", "abstained", "wrong")]
        require(min(counts) >= 0 and sum(counts) == 240, "Round 2 counts")
        if key in [(3, "3"), (3, "4"), (1, "exact")]:
            require(counts == {(3,"3"):[240,0,0], (3,"4"):[0,240,0],
                               (1,"exact"):[0,0,240]}[key], "Round 2 controls")
    require(not keys, "Missing second-round conditions")
    print("Round 2: 63 conditions x 240 trajectories; expected failures retained")


if __name__ == "__main__":
    main()
