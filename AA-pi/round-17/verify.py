"""Run from the AA-pi checkout with Python 3.10+ and SymPy."""
from fractions import Fraction as F
from math import gcd, isqrt
from pathlib import Path
from collections import Counter
import csv, runpy, shutil, tempfile
import sympy as sp

if not __debug__:
    raise RuntimeError("Run without -O")
here = Path(__file__).resolve().parent
root = here.parent
files = (("11/all.csv",0),("12/new.csv",0),("13/trace.csv",84),("15/new.csv",0))
with tempfile.TemporaryDirectory() as tmp:
    for name in [f for f,_ in files]+["16/verify.py"]:
        p = Path(tmp)/("round-"+name)
        p.parent.mkdir(exist_ok=True)
        shutil.copyfile(root/("round-"+name),p)
    old = runpy.run_path(str(p))
    assert p.with_name("axes.csv").read_text()==(root/"round-16/axes.csv").read_text()

def terms(word,b):
    out = {}
    for part in word.split("+"):
        r,digits = part.split(":")
        n = 0
        for digit in digits.split("."):
            assert 0<=int(digit)<b
            n = n*b+int(digit)
        assert n>0 and int(r) not in out
        out[int(r)] = F(n,b*b)
    return out

def product(a,b,factor):
    out = {}
    for s,x in a.items():
        for t,y in b.items():
            g = gcd(s,t)
            k = (s//g)*(t//g)
            out[k] = out.get(k,F(0))+factor*g*x*y
    return out

def pack(z):
    return "+".join(f"{k}:{v}" for k,v in sorted(z.items()))

def unpack(word):
    return {int(k):F(v) for k,v in (p.split(":") for p in word.split("+"))}

def exact(z):
    return sum(sp.Rational(c)*sp.sqrt(k) for k,c in z.items())

def finite(q):
    while (g:=gcd(q.denominator,10))>1:
        q *= g
    return q.denominator==1

# Positive coefficients. Enclose sqrt(k) by consecutive grid points.
grid = 10**45
def bounds(z):
    low = high = F(0)
    for k,c in z.items():
        n = isqrt(k*grid**2)
        low += c*n/grid
        high += c*(n+1)/grid
    return low,high

axes = []
for x,y,w,_,lo,hi in old["accepted"]:
    x,y = F(x),F(y)
    assert w=="110" and x+y+x*y==1 and 0<x<y<1
    axes.append((F(lo),F(hi)))
def floor12(z):
    a,b = bounds(z)
    results = set()
    for lo,hi in axes:
        lower = int(a*lo*10**12)
        upper = int(b*hi*10**12)
        assert lower==upper
        results.add(lower)
    assert len(results)==1
    return results.pop()

rows = []
counts = Counter()
for file,skip in files:
    with (root/("round-"+file)).open() as f:
        data = list(csv.DictReader(f))
    for i,row in enumerate(data[skip:],skip+1):
        D = old["diameter"](row)
        b = int(row["b"])
        C,A = [terms(row[key],b) for key in ("C","A")]
        S = {k:4*v for k,v in A.items()}
        V = product(C,A,F(2,3))
        z = [C,A,S,V]
        words = list(map(pack,z))
        decoded = list(map(unpack,words))
        assert decoded==z
        R = D/2
        for v,ref in zip(decoded,(2*R,R**2,4*R**2,sp.Rational(4,3)*R**3)):
            assert sp.expand(exact(v)-ref)==0
        floors = [floor12(v) for v in decoded]
        if D.is_Rational:
            assert all(set(v)=={1} for v in decoded)
            counts["rational"]+=1
            if finite(F(D)):
                counts["finite_D"]+=1
                counts["finite_V"]+=int(finite(V[1]))
                assert finite(V[1])==(int(D.p)%3==0)
        else:
            counts["radical"]+=1
        rows.append([file[:2],i,*words,*floors])
assert len(rows)==3191
with (here/"results.csv").open("w",newline="") as f:
    out = csv.writer(f,lineterminator="\n")
    out.writerow("round record C A S V C_floor12 A_floor12 S_floor12 V_floor12".split())
    out.writerows(rows)
print("round 17",dict(counts))
print("axes",len(axes),"diameters",len(rows),"exact coefficients",4*len(rows))
print("12-place floor checks",len(axes)*4*len(rows),"mismatches",0)
