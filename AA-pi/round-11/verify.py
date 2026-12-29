"""Run from an AA-pi checkout. Output is written next to this script."""
from pathlib import Path
import csv
from fractions import Fraction as F
from math import isqrt,gcd,lcm
from collections import Counter
import platform

if not __debug__:
    raise RuntimeError("Run without -O")
here = Path(__file__).resolve().parent
def cases():
    for d in (1,2,4,14):
        yield 6,F(d*d)
    for r in (7,8,9,10):
        path = here.parent / f"round-{r:02d}" / "all.csv"
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                yield r,F(row["n"]) if r==10 else F(row["D"])**2

def select(x):
    # x = D^2. No round or domain tag.
    u,v = x.numerator,x.denominator
    z = u*v
    def rootpart(n):
        i = isqrt(n)
        while n%(i*i):
            i -= 1
        return i
    t = rootpart(u)*rootpart(v)
    s = z//(t*t)
    h = F(t,2*v)
    b = max(2,h.denominator)
    assert (b*h).denominator==1
    j = int(b*h)
    return s,b,j

def encode(x):
    s,b,j = select(x)
    # Each field is axis number and upper base-b integer, k=2.
    return b, [(1,b*b),(s,2*j*b),(1,j*j*s)]

def digits(m,b):
    out = []
    while m:
        m,d = divmod(m,b)
        out.append(str(d))
    return ".".join(out[::-1])

def read(word,b):
    a,w = word.split(":")
    m = 0
    for digit in w.split("."):
        assert 0<=int(digit)<b
        m = m*b+int(digit)
    assert int(a)>0 and m>0
    # Square of the positive output divided by pi.
    return F(m,b*b)**2*int(a)

def test(x):
    b,pairs = encode(x)
    words = [str(a)+":"+digits(m,b) for a,m in pairs]
    decoded = [read(w,b) for w in words]
    assert decoded == [1,x,(x/4)**2]
    return b,words

def decimal(q):
    while (g:=gcd(q,10))>1:
        q//=g
    return int(q==1)

seen = {}
counts = Counter()
for r,x in cases():
    assert x>0
    b,words = test(x)
    counts[r]+=1
    if x in seen:
        assert seen[x][:2] == (b,words)
    else:
        seen[x] = (b,words,[])
    seen[x][2].append(str(r))
assert counts == {6:4,7:1000,8:1000,9:324,10:256}
rows = []
for x,(b,words,groups) in seen.items():
    rational = int(isqrt(x.numerator)**2==x.numerator and isqrt(x.denominator)**2==x.denominator)
    dec = decimal(x.denominator)
    rows.append(["|".join(groups),x,b,*words,rational*dec,rational,dec,1])
print(platform.python_implementation(),platform.python_version())
print("rounds",dict(counts),"total",sum(counts.values()),"distinct",len(rows))
print("fixed10 fixed_beta fixed10_multi combined",*[sum(r[i] for r in rows) for i in range(-4,0)])
print("axes",len({w[1][1].split(":")[0] for w in seen.values()}),"max_base",max(r[2] for r in rows))
print("distinct outputs",3*len(rows),"mismatches",0)
common = lcm(*(r[2] for r in rows))
for x,(b,words,groups) in seen.items():
    scaled = []
    for word in words:
        a,w = word.split(":")
        n = 0
        for digit in w.split("."):
            n = n*b+int(digit)
        scaled.append(a+":"+digits(n*(common//b)**2,common))
    assert [read(w,common) for w in scaled] == [1,x,(x/4)**2]
print("common base",common,"passed",len(rows))
extra = 0
for s in (2,3,5,7,11,13,257):
    for q in (3,5,7,11,37):
        x = F(s,q*q)
        assert x not in seen
        b,words = test(x)
        rows.append(["new",x,b,*words,0,0,decimal(x.denominator),1])
        extra+=1
print("new",extra,"outputs",3*extra,"mismatches",0)
with (here/"all.csv").open("w",encoding="utf-8",newline="") as f:
    out = csv.writer(f,lineterminator="\n")
    out.writerow("rounds D_squared b pi C A fixed10 fixed_beta fixed10_multi combined".split())
    out.writerows(rows)
