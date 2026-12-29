"""Independent rational checks, run only after polygon generation."""
import csv
import json
from fractions import Fraction as F
from math import isqrt, floor, ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, context):
    if not ok:
        raise ValueError(context)


def atan(q):
    # Alternating series for atan(1/q), even number of terms.
    lower = sum(F((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(140))
    return lower, lower + F(1, 281*q**281)


def rows(path):
    with path.open() as file:
        return [{key: int(value) for key, value in r.items()} for r in csv.DictReader(file)]


def check_digits(low, high, k):
    for j in (k, k+1):
        same = floor(low*10**j) == ceil(high*10**j)-1
        require(same == (j == k), (k, j))


# Machin's identity.
u, v = atan(5)
w, z = atan(239)
left, right = 16*u-4*z, 16*v-4*w
old = rows(ROOT.parent/'round-04'/'trace.csv')
trace = rows(ROOT/'trace.csv')
summary = json.loads((ROOT/'results.json').read_text())
require((len(old), len(trace), len(summary)) == (101, 202, 2), 'lengths')
for idx, p in enumerate((100, 160)):
    scale = 10**p
    a = b = F(3)
    c = F(isqrt(12*scale**2), scale)
    d = c + F(1, scale)
    group = trace[101*idx:101*(idx+1)]
    for k, r in enumerate(group):
        require((r['places'], r['step'], r['sides']) == (p, k, 6*2**k), k)
        if p == 100:
            require([old[k][key] for key in ('inner_lo','inner_hi','outer_lo','outer_hi','k10')]
                    == [a*scale,b*scale,c*scale,d*scale,r['raw']], k)
        low, high = F(r['lo'], scale), F(r['hi'], scale)
        require(a < low < left < right < high < d, (p,k))
        require(r['lo'] == floor(3*scale/(2/a+1/c)) and
                r['hi'] == ceil((b+(d-b)/3)*scale), k)
        require((d-a)*scale == r['raw_width'] and (high-low)*scale == r['paired_width'], k)
        check_digits(a, d, r['raw'])
        check_digits(low, high, r['paired'])
        if k < 100:
            c = F(floor(2*scale/(1/a+1/c)), scale)
            d = F(ceil(2*scale/(1/b+1/d)), scale)
            m, n = int(a*c*scale**2), int(b*d*scale**2)
            a = F(isqrt(m), scale)
            b = F(isqrt(n) + (isqrt(n)**2 != n), scale)
    hits = {key: min(row['step'] for row in group if row[key]>=60)
            for key in ('raw','paired')}
    prefix = str(floor(left*10**r['paired']))
    require(summary[idx] == dict(places=p, first_60=hits, raw_digits=r['raw'],
            paired_digits=r['paired'], prefix=prefix[0]+'.'+prefix[1:]), p)
print('Round 5: 202 enclosures and prefix lengths verified with Machin bounds; 101 Round 4 states matched')
