"""AA-pi 12. Positive rational sums of square roots, with exact replay."""
import csv, platform, sympy as sp
from fractions import Fraction as F
from itertools import combinations
from math import gcd, isqrt, lcm
from pathlib import Path
from collections import Counter

if not __debug__:
    raise RuntimeError("Run without -O")
here = Path(__file__).resolve().parent

def prior(x):
    # Recover D = sqrt(x) from the input only.
    u,v = x.numerator,x.denominator
    def part(m):
        j = isqrt(m)
        while m%(j*j):
            j -= 1
        return j
    t = part(u)*part(v)
    return {u*v//(t*t):F(t,v)}

def square(d):
    area = {}
    for s,x in d.items():
        for t,y in d.items():
            g = gcd(s,t)
            r = (s//g)*(t//g)
            area[r] = area.get(r,F(0))+x*y*g/4
    return area

def digits(n,b):
    out = []
    while n:
        n,k = divmod(n,b)
        out.append(str(k))
    return ".".join(reversed(out))

def encode(d):
    b = max(2,lcm(*[(c/2).denominator for c in d.values()]))
    def word(z):
        terms = []
        for r,c in sorted(z.items()):
            n = c*b*b
            assert n>0 and n.denominator==1
            terms.append(str(r)+":"+digits(int(n),b))
        return "+".join(terms)
    return b,[word({1:F(1)}),word(d),word(square(d))]

def decode(w,b):
    z = 0
    for term in w.split("+"):
        r,ds = term.split(":")
        n = 0
        for v in ds.split("."):
            assert 0<=int(v)<b
            n = n*b+int(v)
        assert int(r)>0 and n>0
        z += sp.Rational(n,b*b)*sp.sqrt(int(r))
    return z

def verify(d,D):
    b,words = encode(d)
    for word,ref in zip(words,(1,D,(D/2)**2),strict=True):
        assert sp.expand(decode(word,b)-ref)==0
    return b,words

stats = Counter()
with (here.parent/"round-11"/"all.csv").open(encoding="utf-8") as f:
    for row in csv.DictReader(f):
        x = F(row["D_squared"])
        b,words = verify(prior(x),sp.sqrt(sp.Rational(x)))
        assert [str(b),*words]==[row[k] for k in ("b","pi","C","A")]
        stats["extra11" if row["rounds"]=="new" else "past"]+=1
assert stats=={"past":2519,"extra11":35}

roots = (2,3,5,7,11,13,257)
coefs = (F(1),F(1,2),F(2,3),F(3,5),F(1,37))
rows = []
def add(group,d,D):
    b,words = verify(d,D)
    sizes = [w.count("+")+1 for w in words]
    assert sizes==([1,2,2] if group=="A" else [1,3,4])
    rows.append([group,str(D),b,*words,*sizes])
    stats[group]+=1

for s in roots:
    for a in coefs:
        for c in coefs:
            add("A",{1:a,s:c},sp.Rational(a)+sp.Rational(c)*sp.sqrt(s))
for s,t in combinations(roots,2):
    for a in coefs[:4]:
        add("B",{1:a,s:F(1),t:F(1)},sp.Rational(a)+sp.sqrt(s)+sp.sqrt(t))
assert len({r[1] for r in rows})==len(rows)==259
assert decode("1:1",2)!=sp.expand((1+sp.sqrt(2))**2/4)
with (here/"new.csv").open("w",encoding="utf-8",newline="") as f:
    writer = csv.writer(f,lineterminator="\n")
    writer.writerow("group D b pi C A terms_pi terms_C terms_A".split())
    writer.writerows(rows)
print(platform.python_implementation(),platform.python_version(),"SymPy",sp.__version__)
print(dict(stats))
print("prior identical",stats["past"]+stats["extra11"])
for cap in (1,2,3,4):
    print("term limit",cap,"new passed",sum(max(r[-3:])<=cap for r in rows))
print("total",sum(stats.values()),"outputs",3*sum(stats.values()),"mismatches",0)
