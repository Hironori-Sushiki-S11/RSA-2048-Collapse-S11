from fractions import Fraction as F
from collections import Counter
import platform

if not __debug__:
    raise RuntimeError("Run without -O")
def fits(x, k):
    return (x * 10**k).denominator == 1

def encode(x, k):
    if not fits(x, k):
        return "NA"
    return str(int(x * 10**k)) + "00"

def decode(s, k):
    # Return coefficients in the order 1, beta, pi.
    if len(s) < 3 or not s.isascii() or not s.isdigit() or any(c not in "01" for c in s[-2:]):
        raise ValueError(s)
    n = 0
    for digit in s[:-2]:
        n = 10*n + int(digit)
    return int(s[-1]), int(s[-2]), F(n, 10**k)


def select(d):
    # Only the input diameter is needed.
    q = (d / 2).denominator
    counts = []
    for p in (2, 5):
        e = 0
        while q % p == 0:
            q //= p
            e += 1
        counts.append(e)
    if q != 1:
        return None
    return 2 * max(counts)

def test(d, k):
    words = [encode(d,k), encode(d*d/4,k)]
    errors = []
    for word, expected in zip(words, (2*(d/2), (d/2)**2)):
        if word == "NA":
            assert 10**k % expected.denominator
            errors.append("NA")
        else:
            a,b,c = decode(word,k)
            assert (a,b,c) == (0,0,expected)
            errors.append(c-expected)
    return words, errors

assert select(F(1,3)) is None
assert decode("2501",2) != (0,0,F(1,4))
assert decode("2510",2) != (0,0,F(1,4))
rows = ["D,M2_C,M2_A,k,C,A,C_error_pi,A_error_pi"]
hist = Counter()
scores = Counter()
for i in range(1,1001):
    label = f"{i//1000}.{i%1000:03}"
    d = F(label)
    assert d == F(i,1000)
    k = select(d)
    hist[k] += 1
    # Independent exhaustive search over all scales up to the common bound.
    valid = [j for j in range(9) if fits(d,j) and fits(d*d/4,j)]
    assert valid == list(range(k,9))
    old,_ = test(d,2)
    words,err = test(d,k)
    common,_ = test(d,8)
    assert "NA" not in words+common
    for name,pair in (("M2",old),("M8",common),("Select",words)):
        c,a = (s != "NA" for s in pair)
        scores[name,"C"] += c
        scores[name,"A"] += a
        scores[name,"both"] += c and a
    rows.append(",".join(map(str,[label,*old,k,*words,*err])))
assert len(rows)==1001
with open("all.csv","w",encoding="utf-8") as f:
    f.write("\n".join(rows)+"\n")
print(platform.python_implementation(),platform.python_version())
for name in ("M2","M8","Select"):
    print(name, *(scores[name,t] for t in ("C","A","both")))
print("k",sorted(hist.items()))
print("sum_k",sum(k*n for k,n in hist.items()))
print("rows",len(rows)-1,"Select mismatches",0)
