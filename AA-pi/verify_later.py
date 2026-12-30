"""Round 7 onward. Run via verify.py; each round gets a disposable workspace."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EARLY = {"round-02", "round-03", "round-04", "round-05-geometry", "round-06"}
# Each output is removed before running. A stale saved result cannot pass.
OUTPUTS = {
    7: ["all.csv"], 8: ["all.csv"], 9: ["all.csv"], 10: ["all.csv"],
    11: ["all.csv"], 12: ["new.csv"], 13: ["trace.csv"], 14: ["times.csv"],
    15: ["new.csv", "times.csv"], 16: ["axes.csv"], 17: ["results.csv", "base30.csv"],
    18: ["run.log"], 19: ["times.csv", "history.csv"], 20: ["times.csv"],
    21: ["times.csv"], 22: ["exact.txt", "times.csv", "transfer.csv"],
    23: ["trace.csv", "times.csv", "results.json"],
}
EXTRA = {17: "base30.py", 22: "transfer.py", 23: "audit.py"}
CLOCKS = {"init", "first2554", "new637", "repeat1", "repeat2", "repeat3",
          "elapsed_ns", "first_ns", "repeat_ns", "new_ns", "ns"}


def coverage():
    expected = EARLY | {f"round-{n:02}" for n in OUTPUTS}
    actual = {p.name for p in ROOT.glob("round-*") if p.is_dir()}
    if actual != expected:
        raise ValueError(f"Unregistered rounds {actual-expected}, missing {expected-actual}")
    if sorted(OUTPUTS) != list(range(7, max(OUTPUTS)+1)):
        raise ValueError("Non-contiguous round list")


def timed(path):
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        times = CLOCKS.intersection(reader.fieldnames)
        fixed = [k for k in reader.fieldnames if k not in times]
        rows = []
        for row in reader:
            if not times or None in row or any(int(row[k]) <= 0 for k in times):
                raise ValueError(f"Invalid timing in {path}")
            rows.append(tuple(row[k] for k in fixed))
        if not rows or len(set(rows)) != len(rows):
            raise ValueError(f"Empty or repeated measurements: {path}")
        return reader.fieldnames, rows


def invoke(folder, script):
    return subprocess.run([sys.executable, "-I", script], cwd=folder,
                          stdout=subprocess.PIPE, check=True, timeout=360).stdout


def verify(n):
    name = f"round-{n:02}"
    saved = ROOT/name
    if n == 23:
        invoke(saved, "audit.py")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)/"AA-pi"
        for dep in range(7, n+1):
            d = f"round-{dep:02}"
            shutil.copytree(ROOT/d, base/d)
        work = base/name
        for file in OUTPUTS[n]:
            (work/file).unlink()
        log = invoke(work, "experiment.py" if n == 23 else "verify.py")
        if n == 18:
            (work/"run.log").write_bytes(log)
        if n in EXTRA:
            invoke(work, EXTRA[n])
        for file in OUTPUTS[n]:
            a, b = saved/file, work/file
            if file in {"times.csv", "history.csv", "transfer.csv"}:
                same = timed(a) == timed(b)
            elif file == "results.json":
                def counts(p):
                    return {k: {x: v[x] for x in ("inputs","mismatch","added","hits","switches")}
                            for k,v in json.loads(p.read_text())["tasks"].items()}
                same = counts(a) == counts(b)
            else:
                same = a.read_bytes() == b.read_bytes()
            if not same:
                raise ValueError(f"Mismatch: {name}/{file}")
    print(f"PASS {name}: {', '.join(OUTPUTS[n])}", flush=True)


def main():
    coverage()
    for n in sorted(OUTPUTS):
        verify(n)


if __name__ == "__main__":
    main()
