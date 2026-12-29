"""AA-pi 04. Construct bounds geometrically. No pi oracle or trigonometric calls."""
import csv
import json
from math import isqrt
from pathlib import Path

OUT = Path(__file__).resolve().parent
BASES = (2, 7, 10, 16)
STEPS = 100
S = 10**100


def ceil_sqrt(n):
    x = isqrt(n)
    return x + int(x*x < n)


def initial():
    # Diameter one: hexagon perimeters 3 and sqrt(12).
    return 3*S, 3*S, isqrt(12*S*S), ceil_sqrt(12*S*S)


def advance(state):
    # x (inscribed), y (circumscribed), both interval-valued and scaled by S.
    a, b, c, d = state
    lo = 2*a*c // (a+c)
    hi = -((-2*b*d) // (b+d))
    return isqrt(a*lo), ceil_sqrt(b*hi), lo, hi


def direct(k):
    s = initial()
    for _ in range(k):
        s = advance(s)
    return s


def extend(interval, base, old=(0, 1, 3)):
    # Cell = (digit count, denominator, lower numerator). Use open endpoints.
    l, u, den = interval
    k, q, m = old
    assert m*den <= l*q < u*q <= (m+1)*den
    while True:
        left = (l*q*base)//den
        right = (u*q*base-1)//den
        if left != right:
            return k, q, m
        assert left//base == m
        k, q, m = k+1, q*base, left


def intersection(a, b):
    _, q, m = a
    _, r, n = b
    return max(m*r, n*q), min((m+1)*r, (n+1)*q), q*r


def decode(a):
    _, q, m = a
    return extend((m, m+1, q), 10)[0]


def numeral(cell, base):
    k, _, m = cell
    digits = []
    for _ in range(k):
        m, digit = divmod(m, base)
        digits.append("0123456789ABCDEF"[digit])
    return ("11" if base == 2 else "3") + "." + "".join(reversed(digits))


def main():
    state = initial()
    held = {base:(0,1,3) for base in BASES}
    rows = []
    for k in range(STEPS+1):
        if k:
            previous = state
            state = advance(state)
            assert previous[0] < state[0] < state[3] < previous[3]
        reference = direct(k)
        assert state == reference
        interval = (state[0], state[3], S)
        for base in BASES:
            old = held[base]
            new = extend(interval, base, old)
            assert new == extend((reference[0], reference[3], S), base)
            assert new[2] // base**(new[0]-old[0]) == old[2]
            held[base] = new
        # Hold out base 10. Only the cells (no geometric bounds) enter the decoder.
        bit, seven, hexcell = (held[b] for b in (2,7,16))
        assert hexcell[0] == bit[0]//4
        assert bit[2]//(bit[1]//hexcell[1]) == hexcell[2]
        assert extend(intersection(bit,hexcell),10)[0] == decode(bit)
        single = max(decode(bit),decode(seven),decode(hexcell))
        joint = extend(intersection(bit,seven),10)
        assert single <= joint[0] <= held[10][0]
        assert joint[2] == held[10][2]//(held[10][1]//joint[1])
        rows.append([k,6*2**k,*state,*(held[b][0] for b in BASES),
                     decode(bit),decode(seven),decode(hexcell),joint[0],joint[0]-single])
    with (OUT/"trace.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow("step sides inner_lo inner_hi outer_lo outer_hi k2 k7 k10 k16 dec2 dec7 dec16 dec_joint gain".split())
        w.writerows(rows)
    wins = [row[0] for row in rows if row[-1]]
    report = dict(steps=STEPS, states=len(rows), scale=str(S), bases=BASES,
                  prefixes={str(b):numeral(held[b],b) for b in BASES},
                  held_comparisons=len(BASES)*len(rows), polygon_updates=STEPS,
                  restart_updates=STEPS*(STEPS+1)//2, gain_steps=wins,
                  max_gain=max(r[-1] for r in rows), sum_gain=sum(r[-1] for r in rows))
    (OUT/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    print("states, cached updates, restart updates:",len(rows),STEPS,report["restart_updates"])
    print("base, fractional digits:",[(b,held[b][0]) for b in BASES])
    print("decimal:",report["prefixes"]["10"])
    print("joint gain steps:",wins)
    print("max gain:",report["max_gain"])


if __name__ == "__main__":
    main()
