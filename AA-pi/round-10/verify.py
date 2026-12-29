"""AA-pi round 10. Run with Python 3 and SymPy in an output directory."""
import csv
import platform
from collections import Counter
from math import isqrt
import sympy as sp

if not __debug__:
    raise RuntimeError("Run without -O")

def split(n):
    a = max(j for j in range(1, isqrt(n)+1) if n % (j*j) == 0)
    return a, n//(a*a)

# Each word r:m denotes m/4 times the square of beta_r.
def decode(word):
    r,m = map(int,word.split(":"))
    assert r >= 1 and m >= 1
    beta_r = sp.sqrt(sp.pi)*sp.root(r,4)
    return sp.Rational(m,4)*beta_r**2

def encode(targets, axes):
    return [f"{r}:{m}" if r in axes else "NA" for r,m in targets]

def check(words, truth):
    result = []
    for w,z in zip(words,truth,strict=True):
        if w == "NA":
            result.append(0)
        else:
            assert sp.simplify(decode(w)-z) == 0
            result.append(1)
    return (*result, int(all(result)))

modes = ["fixed","replace","pair","coeff"]
scores = {name:Counter() for name in modes}
held = {1}
rows = []
for n in range(1,257):
    d = sp.sqrt(n)
    truth = (sp.pi,sp.pi*d,sp.pi*(d/2)**2)
    a,s = split(n)
    assert (s == 1) == (isqrt(n)**2 == n)
    targets = [(1,4),(s,4*a),(1,n)]
    action = "fixed" if s==1 else "reuse" if s in held else "add"
    held.add(s)
    row = [n,a,s,action]
    for mode,axes in zip(modes[:3],({1},{s},{1,s}),strict=True):
        words = encode(targets,axes)
        result = check(words,truth)
        # Independently test membership of each exact value in allowed axes.
        flags = [int(any((4*z/(sp.pi*sp.sqrt(r))).is_integer is True
                         for r in axes)) for z in truth]
        expected = (*flags,int(all(flags)))
        assert result == expected
        scores[mode].update(dict(enumerate(result)))
        row.extend(words)
    # Control with a fixed beta and symbolic radical in its coefficient.
    coeff = [sp.Integer(1),a*sp.sqrt(s),sp.Rational(n,4)]
    for c,z in zip(coeff,truth,strict=True):
        assert sp.simplify(c*sp.sqrt(sp.pi)**2-z)==0
    scores["coeff"].update(range(4))
    row.extend(coeff)
    rows.append(row)

assert len(rows)==256
assert decode("1:4") != decode("2:4")
assert decode("2:5") != sp.pi*sp.sqrt(2)
with open("all.csv","w",encoding="utf-8",newline="") as f:
    out = csv.writer(f,lineterminator="\n")
    out.writerow(["n","a","s","action"]+[m+"_"+v for m in modes for v in ("pi","C","A")])
    out.writerows(rows)
print(platform.python_implementation(),platform.python_version(),"SymPy",sp.__version__)
print("mode pi C A all")
for mode in modes:
    print(mode,*(scores[mode][i] for i in range(4)))
print(dict(Counter(row[3] for row in rows)))
print("pair outputs",len(rows)*3,"mismatches",0)
