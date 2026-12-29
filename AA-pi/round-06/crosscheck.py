"""Check the enclosures against independent polygon bounds from round 4."""
import csv
from fractions import Fraction as F
import json
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root/'results.json').read_text())
with (root.parent/'round-04'/'trace.csv').open() as f:
    last = list(csv.DictReader(f))[-1]
a, b = (F(int(last[k]), 10**100) for k in ('inner_lo', 'outer_hi'))


def require(ok, context):
    if not ok:
        raise ValueError(context)


require([row['radius'] for row in data['runs']] == [3,5,7], 'radii')
prev = (F(1), F(2))
for row in data['runs']:
    x, y = map(F, row['beta'])
    lo, hi = map(F, row['square'])
    require(prev[0] < x < y < prev[1], 'nested beta')
    require(x*x == lo < a < b < hi == y*y, 'polygon containment')
    prev = x, y
expected = {1: ('100', None), 2: (None, '100'), 4: (None, None), 14: (None, None)}
require([row['diameter'] for row in data['circles']] == list(expected), 'diameters')
for row in data['circles']:
    d = row['diameter']
    require((row['C_word'], row['S_word']) == expected[d], d)
    for key, factor in [('C', F(d)), ('S', F(d,2)**2)]:
        word = row[key+'_mixed']
        if word is None:
            require(factor.denominator != 1, 'mixed eligibility')
        else:
            # Decode as a polynomial in beta using the mixed place weights.
            digits = list(map(int, reversed(word)))
            coeff = sum(t*10**i for i,t in enumerate(digits[2:]))
            require(digits[:2] == [0,0] and coeff == factor, 'mixed decode')
        l, h = map(F, row[key])
        require(F(row[key+'_factor']) == factor, key)
        require(l == factor*lo < factor*a < factor*b < factor*hi == h, key)
print('Round 6: all 3 squared Gaussian intervals contain Round 4 bounds; 4 circles checked')
