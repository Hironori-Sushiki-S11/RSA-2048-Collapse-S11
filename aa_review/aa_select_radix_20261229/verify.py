"""Reproduce the AA Select benchmark without modifying the published record."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
OUTPUTS = ("trace.csv", "results.json", "run.log")


def main():
    expected = {"experiment.py", "crosscheck.py", *OUTPUTS}
    manifest = (ROOT / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    for line in manifest:
        digest, name = line.split("  ")
        expected.remove(name)
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch: {name}")
    if expected:
        raise ValueError(f"Missing manifest entries: {expected}")

    with TemporaryDirectory() as dirname:
        work = Path(dirname)
        for script in ("experiment.py", "crosscheck.py"):
            shutil.copyfile(ROOT / script, work / script)
        cmd = [sys.executable, "-I"]
        result = subprocess.run(cmd + ["experiment.py"], cwd=work, check=True,
                                stdout=subprocess.PIPE, timeout=120)
        (work / "run.log").write_bytes(result.stdout)
        for name in OUTPUTS:
            if (work / name).read_bytes() != (ROOT / name).read_bytes():
                raise ValueError(f"Reproduction mismatch: {name}")
        subprocess.run(cmd + ["crosscheck.py"], cwd=work, check=True, timeout=120)
    print("AA Select: 5 SHA-256 checks and 3 regenerated outputs match.")


if __name__ == "__main__":
    main()
