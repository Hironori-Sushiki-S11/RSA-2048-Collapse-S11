"""Enclose the circumference of a unit-diameter circle using integers only."""
import csv
import json
from math import isqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def double(a, b, c, d):
    # Harmonic mean for the outer perimeter, then geometric mean for inner.
    lo = 2*a*c // (a+c)
    hi = -((-2*b*d) // (b+d))
    return isqrt(a*lo), isqrt(b*hi - 1)+1, lo, hi


def digits(lo, hi, places):
    # The last grid cell touching the open interval is hi-1.
    left, right = str(lo), str(hi-1)
    for i, (u, v) in enumerate(zip(left, right)):
        if u != v:
            return i-1
    return places


def measure(places, writer):
    scale = 10**places
    start = isqrt(12*scale**2)
    state = 3*scale, 3*scale, start, start+1
    hits = {}
    for k in range(101):
        a, b, c, d = state
        lo = 3*a*c // (a+2*c)
        hi = (2*b+d+2) // 3
        raw, paired = digits(a, d, places), digits(lo, hi, places)
        writer.writerow([places, k, 6 << k, raw, paired, d-a, hi-lo, lo, hi])
        for mode, count in [('raw', raw), ('paired', paired)]:
            if count >= 60:
                hits.setdefault(mode, k)
        if k < 100:
            state = double(*state)
    prefix = str(lo)
    return dict(places=places, first_60=hits, raw_digits=raw, paired_digits=paired,
                prefix=prefix[0]+'.'+prefix[1:paired+1])


if __name__ == '__main__':
    with (ROOT / 'trace.csv').open('w', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow('places step sides raw paired raw_width paired_width lo hi'.split())
        results = [measure(p, writer) for p in (100, 160)]
    (ROOT / 'results.json').write_text(json.dumps(results, indent=2)+'\n')
    for item in results:
        print(item)
