"""Round 16: search exact axes, bound independently, replay coefficients."""
import csv, re, platform
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path
from math import factorial
import sympy as sp

if not __debug__:
    raise RuntimeError("Run without -O")
here = Path(__file__).resolve().parent
def axis(q,n=100):
    # n even: lower sum, next term is an upper bound on the tail.
    assert n%2==0 and 0<q<1
    lo = 4*sum((-1)**j*q**(2*j+1)/(2*j+1) for j in range(n))
    return lo,lo+4*q**(2*n+1)/(2*n+1)

def cos_bounds(z):
    assert 1<z<2
    lo = sum((-1)**j*z**(2*j)/factorial(2*j) for j in range(24))
    return lo,lo+z**48/factorial(48)

def decode(word,u,v):
    assert len(word)==3 and set(word)<={"0","1"}
    return sum(int(a)*w for a,w in zip(word,(v,u,1)))

xs = sorted({F(m,n) for n in range(2,13) for m in range(1,n)})
accepted = []
matches = 0
scale = 10**32
for x,y in combinations(xs,2):
    if x+y != 1-x*y:
        continue
    matches += 1
    u,U = axis(x)
    v,V = axis(y)
    if U<=1:
        continue
    assert 1<u<U<v<V<2*u and U<2
    lo,hi = u+v,U+V
    k = int(lo*scale)
    assert k==int(hi*scale)
    assert cos_bounds(F(k,2*scale))[0]>0
    assert cos_bounds(F(k+1,2*scale))[1]<0
    for bits in product("01",repeat=3):
        w = "".join(bits)
        if w=="110":
            assert (decode(w,u,v),decode(w,U,V))==(lo,hi)
        else:
            assert decode(w,U,V)<lo or decode(w,u,v)>hi
    accepted.append((str(x),str(y),"110",str(k),str(lo),str(hi)))
with (here/"axes.csv").open("w",newline="") as f:
    w = csv.writer(f,lineterminator="\n")
    w.writerow("x y word floor_1e32 lower upper".split())
    w.writerows(accepted)
assert len(accepted)==5
print(platform.python_version(),sp.__version__)
print("axes",len(xs),"pairs",len(xs)*(len(xs)-1)//2,"identity",matches,"accepted",len(accepted))
print("floor",accepted[0][3])

def diameter(row):
    if "D_squared" in row:
        return sp.sqrt(sp.Rational(row["D_squared"]))
    z = 0
    for term in row["D"].split(" + "):
        m = re.fullmatch(r"(?:(\d+)\*)?sqrt\((\d+)\)(?:/(\d+))?",term)
        if m:
            a,s,b = m.groups()
            z += sp.Rational(int(a or 1),int(b or 1))*sp.sqrt(int(s))
        else:
            z += sp.Rational(F(term))
    return z

def coeff(word,b):
    total = 0
    for term in word.split("+"):
        r,ds = term.split(":")
        n = 0
        for digit in ds.split("."):
            assert 0<=int(digit)<b
            n = n*b+int(digit)
        total += sp.Rational(n,b*b)*sp.sqrt(int(r))
    return total

# Check prior coefficients separately from the shared pi identity.
seen = set()
for file,skip in (("11/all.csv",0),("12/new.csv",0),("13/trace.csv",84),("15/new.csv",0)):
    with (here.parent/("round-"+file)).open() as f:
        rows = list(csv.DictReader(f))[skip:]
    for row in rows:
        D = diameter(row)
        assert D not in seen
        seen.add(D)
        for key,expected in zip(("pi","C","A"),(1,D,(D/2)**2)):
            assert sp.expand(coeff(row[key],int(row["b"]))-expected)==0
    print(file,len(rows))
assert len(seen)==3191
print("circles",len(seen),"coefficient checks",3*len(seen),"mismatches",0)
