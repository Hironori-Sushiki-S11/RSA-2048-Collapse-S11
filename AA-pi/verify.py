"""Reproduce AA-pi in isolated directories without changing records."""
import csv
from fractions import Fraction as F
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
    if source.name in {"round-04", "round-05-geometry", "round-06"}:
        expected.add("crosscheck.py")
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


    third = reproduce(ROOT / "round-03", ["trace.csv", "results.json"])
    require([r["base"] for r in third] == [2, 7, 10, 16], "Round 3 bases")
    with (ROOT / "round-03/trace.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 160, "Round 3 row count")
    # Separate decimal reference for checking all prefixes, not used by experiment.py.
    pi_lo = F("3.141592653589793238462643383279502884197169399375105820974944")
    pi_hi = pi_lo + F(1, 10**60)
    for result in third:
        base = result["base"]
        block = [r for r in rows if int(r["base"]) == base]
        require(len(block) == 40, "Round 3 base coverage")
        prev = F(3)
        total = 0
        for n, r in enumerate(block, 1):
            width = F(1, base**n)
            p = F(r["prefix"])
            require(int(r["n"]) == n and p <= pi_lo < pi_hi <= p+width, "prefix")
            require(F(r["width"]) == width and F(r["pitch"]) == p-prev
                    and p-prev == int(r["digit"])*width, "pitch")
            require(F(r["turns_per_s_uniform"]) == 1
                    and F(r["turns_per_s_slow"]) == F(1,2*n-1), "clock")
            total += p
            for key, mult, value in [("step_gap",1,p), ("cumulative_gap",n,total),
                                     ("revised",n,n*p)]:
                low = F(r[key+"_low"])
                high = F(r[key+"_high"])
                require(0 < low <= 2*(mult*pi_hi-value) and
                        high >= 2*(mult*pi_lo-value) and
                        0 < high-low <= F(2,10**55), key)
            prev = p
    require(third[2]["zero_steps"] == [32] and
            third[2]["rising_pitch_steps"] == [33], "Decimal control")
    print("Round 3: 4 bases x 40 digits, clocks, prefixes and phase bounds OK")
    for folder in ("round-04", "round-05-geometry", "round-06"):
        outputs = ["results.json"] if folder == "round-06" else ["trace.csv", "results.json"]
        reproduce(ROOT / folder, outputs)
        sys.stdout.flush()
        subprocess.run([sys.executable, "-I", str(ROOT / folder / "crosscheck.py")],
                       check=True, timeout=60)


if __name__ == "__main__":
    import runpy
    require(__debug__, "Run without -O")
    later = runpy.run_path(str(ROOT / "verify_later.py"))
    later["coverage"]()
    main()
    later["main"]()
    print(f"PASS rounds 1-{max(later['OUTPUTS'])}")
