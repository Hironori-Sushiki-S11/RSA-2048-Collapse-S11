"""Check exact base-30 coefficients for every terminating-decimal diameter."""
import csv
from fractions import Fraction as F
from pathlib import Path
from math import gcd

if not __debug__:
    raise RuntimeError("Use python3 without -O")
def places(x,b):
    q = x.denominator
    k = 0
    while q>1:
        g = gcd(q,b)
        if g==1:
            return None
        q //= g
        k += 1
    return k

def word(x,k):
    n = x*30**k
    assert n.denominator==1
    m = int(n)
    ds = []
    while m:
        m,r = divmod(m,30)
        ds.append(str(r))
    return ".".join(ds[::-1])

def read(w,k):
    n = 0
    for t in w.split("."):
        assert 0<=int(t)<30
        n = 30*n+int(t)
    return F(n,30**k)

here = Path(__file__).resolve().parent
out = []
with (here/"results.csv").open() as f:
    for row in csv.DictReader(f):
        if not row["C"].startswith("1:") or "+" in row["C"]:
            continue
        d = F(row["C"][2:])
        if places(d,10) is None:
            continue
        targets = [d,d*d/4,d*d,d**3/6]
        assert ["1:"+str(x) for x in targets]==[row[k] for k in ("C","A","S","V")]
        k = max(places(x,30) for x in targets)
        words = [word(x,k) for x in targets]
        assert [read(w,k) for w in words]==targets
        out.append([row["round"],row["record"],k,*words])
assert len(out)==2023
with (here/"base30.csv").open("w",newline="") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow("round record k C A S V".split())
    w.writerows(out)
print("base30",len(out),"outputs",len(out)*4,"max k",max(r[2] for r in out),"mismatches",0)
