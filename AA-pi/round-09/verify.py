from fractions import Fraction as F
from math import gcd
from collections import Counter
import platform

if not __debug__:
    raise RuntimeError("Use python3 without -O")

def places(q, b):
    k = 0
    while q > 1:
        g = gcd(q, b)
        if g == 1:
            return None
        q //= g
        k += 1
    return k

def expand(q):
    b, p = 1, 2
    while q > 1:
        if q % p == 0:
            b *= p
            while q % p == 0:
                q //= p
        p += 1
    return max(2,b)

def select(d):
    q = (d/2).denominator
    opts = [(t,b) for b in range(2,11) if (t:=places(q*q,b)) is not None]
    if opts:
        k,b = min(opts)
        return "S", b,k
    b = expand(q)
    return "E",b,places(q*q,b)

def encode(x,b,k):
    n = x*b**k
    assert n.denominator == 1
    n = int(n)
    digits = []
    while n:
        n,v = divmod(n,b)
        digits.append(str(v))
    return ".".join(digits[::-1]+["0","0"])

def decode(w,b,k):
    *digits,u,v = map(int,w.split("."))
    assert digits and u in (0,1) and v in (0,1)
    n = 0
    for a in digits:
        assert 0 <= a < b
        n = n*b+a
    return v,u,F(n,b**k)

# Independent divisibility check. All denominators are <= 64**2.
def brute(x,y,b):
    return next((k for k in range(13) if b**k % x.denominator == 0
                 and b**k % y.denominator == 0), None)

rows = ["D,decimal_C,decimal_A,small_bases,stage,b,k,C_word,A_word,C_frac,A_frac,C_error_pi,A_error_pi"]
count = Counter()
fixed = Counter()
for den in range(1,33):
    for num in range(1,den+1):
        if gcd(num,den)!=1:
            continue
        d = F(num,den)
        stage,b,k = select(d)
        x,y = d,d*d/4
        ref = (2*(d/2),(d/2)**2)
        opts = [(j,t) for t in range(2,11) if (j:=brute(x,y,t)) is not None]
        if opts:
            assert stage=="S" and (k,b)==min(opts)
        else:
            assert stage=="E" and b>10
            assert all(brute(x,y,t) is None for t in range(2,b))
        assert k == brute(x,y,b)
        fixed.update(t for j,t in opts)
        count[stage]+=1
        dec = [int(places(z.denominator,10) is not None) for z in (x,y)]
        count["C"]+=dec[0]
        count["A"]+=dec[1]
        assert all(dec)==any(t==10 for j,t in opts)
        words = [encode(z,b,k) for z in (x,y)]
        errors = []
        for w,z in zip(words,ref):
            u,v,c = decode(w,b,k)
            assert (u,v,c)==(0,0,z)
            errors.append(c-z)
        fractions = [str(z) for z in (x,y)]
        assert tuple(map(F,fractions))==ref
        bases = "|".join(str(t) for j,t in opts) or "NA"
        rows.append(",".join(map(str,[d,*dec,bases,stage,b,k,*words,*fractions,*errors])))
assert len(rows)==325
assert decode("1.0.1",6,2)!=(0,0,F(1,36))
assert decode("1.1.0",6,2)!=(0,0,F(1,36))
with open("all.csv","w",encoding="utf-8") as f:
    f.write("\n".join(rows)+"\n")
print(platform.python_implementation(),platform.python_version())
print("N",len(rows)-1,"decimal C A",count["C"],count["A"])
print("fixed",sorted(fixed.items()))
print("Select",count["S"],"Expand added",count["E"])
print("combined and fraction each",2*(len(rows)-1),"outputs, mismatches",0)
