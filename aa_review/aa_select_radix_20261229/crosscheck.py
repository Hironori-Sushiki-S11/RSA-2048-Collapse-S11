"""Recheck the saved trace using a second formula and rational grid cuts."""
import csv
import json
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASES = [b for b in range(3,17) if b != 10]


def arc(q):
    lo = sum(F((-1)**k,(2*k+1)*q**(2*k+1)) for k in range(440))
    return lo,lo+F(1,881*q**881)


def grid(x,q):
    i = int(x*q)
    return F(i,q),F(i+1,q)


def depth(l,h):
    # Read the common leading decimal string of the extreme admissible cells.
    size = 10**260
    left = str(int(size*l))
    right = str((h.numerator*size-1)//h.denominator)
    return next(i-1 for i,(a,b) in enumerate(zip(left,right)) if a!=b)


def recheck():
    a,b = arc(2)
    c,d = arc(3)
    scale = 10**260
    lower = int(4*(a+c)*scale)
    assert lower == int(4*(b+d)*scale)
    lo,hi = F(lower,scale),F(lower+1,scale)
    with (ROOT/"trace.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==401
    for n,row in enumerate(rows,1):
        assert int(row["n"]) == n
        q = 1<<n
        for col,r in [("held",q),("plus_one",2*q),("binary_budget",2*q*q)]:
            assert grid(lo,r)==grid(hi,r)
            assert depth(*grid(lo,r))==int(row[col])
        l,h = grid(lo,q)
        held = int(row["held"])
        ranks = []
        for base in BASES:
            r = 1
            while (r*base-1).bit_length() <= n+1:
                r *= base
            # Break the known interval at all internal grid lines.
            cuts = [l]+[F(i,r) for i in range(int(l*r)+1,int(h*r)+1) if F(i,r)<h]+[h]
            probability = expected = F(0)
            actual = None
            for x,y in zip(cuts,cuts[1:]):
                solo = depth(*grid((x+y)/2,r))
                joint = depth(x,y)
                weight = (y-x)/(h-l)
                probability += weight*(joint>max(held,solo))
                expected += weight*joint
                if x<=lo<hi<=y:
                    actual = solo,joint
            assert actual == (int(row[f"solo_{base}"]),int(row[f"joint_{base}"]))
            ranks.append((probability,expected,-base))
        prob,_,neg = max(ranks)
        assert -neg == int(row["selected"]) and prob == F(row["probability"])
    report=json.loads((ROOT/"results.json").read_text())
    for label,block in [("known",rows[:201]),("new",rows[201:])]:
        s=report[label]
        def gain(row,key):
            axis = row["selected"] if key=="select" else key
            total=int(row[f"joint_{axis}"])
            return int(total>max(int(row['held']),int(row[f"solo_{axis}"]))),total-int(row["held"])
        for key in ["select",*BASES]:
            hits,added=map(sum,zip(*(gain(row,key) for row in block)))
            assert (s['selected'] if key=='select' else s['fixed'][str(key)]) == dict(hits=hits,added=added)
        assert s["possible_hits"]==sum(any(gain(row,k)[0] for k in BASES) for row in block)
        for field in ("plus_one","binary_budget"):
            assert s[field+"_added"]==sum(int(r[field])-int(r["held"]) for r in block)
        best=max(BASES,key=lambda k:(s["fixed"][str(k)]["hits"],s["fixed"][str(k)]["added"],-k))
        assert best==s["best_fixed"]
    assert report['passed']==(report['new']['selected']['hits'] >
                               report['new']['fixed'][str(report['known']['best_fixed'])]['hits'])
    print("Round 5: second arctan identity, 401 selections and 5213 axis outcomes match")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    recheck()
