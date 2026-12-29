from fractions import Fraction as F
import platform

# Each pair gives the exact coefficients of pi for C and A.
pairs = [(F(d), F(d*d, 4)) for d in range(1, 1001)]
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

print(platform.python_implementation(), platform.python_version())
scores = []
for k in range(3):
    c = sum(fits(x, k) for x, y in pairs)
    a = sum(fits(y, k) for x, y in pairs)
    both = sum(fits(x, k) and fits(y, k) for x, y in pairs)
    scores.append(both)
    print(k, c, a, c+a, both)
best = max(range(3), key=lambda k: (scores[k], -k))
assert best == 2 and scores == [500, 500, 1000]
assert decode("100", 0) == decode("10000", best) == (0, 0, 1)
assert decode("2501", best) != (0, 0, F(1, 4))
assert decode("2510", best) != (0, 0, F(1, 4))
assert not fits(F(1, 3), best)
rows = ["D,C_pi,A_pi,M_C,M_A,k1_C,k1_A,k2_C,k2_A,k2_C_error_pi,k2_A_error_pi"]
for d, (x,y) in enumerate(pairs, 1):
    target = (F(d), F(d,2)**2)
    row = [d, x, y]
    for k in range(3):
        errors = []
        for value, ref in zip((x,y), target):
            s = encode(value,k)
            row.append(s)
            if s == "NA":
                assert ref == target[1] and d % 2 and k < 2
                errors.append("NA")
            else:
                u,v,w = decode(s,k)
                assert (u,v,w) == (0,0,ref)
                errors.append(w-ref)
    row.extend(errors)
    rows.append(",".join(map(str,row)))
assert len(rows) == 1001
with open("all.csv","w",encoding="utf-8") as f:
    f.write("\n".join(rows)+"\n")
print("selected", best, "rows", len(rows)-1, "mismatches", 0)
