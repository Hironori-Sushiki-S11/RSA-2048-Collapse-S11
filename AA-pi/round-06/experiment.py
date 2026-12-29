"""Rational enclosures of the Gaussian integral, without input digits of pi."""
from fractions import Fraction as F
from math import factorial
import json
from pathlib import Path


def bounds(r):
    n = 4*r*r + 1
    terms = [F(2*r*(-r*r)**k, factorial(k)*(2*k+1)) for k in range(n+1)]
    # Odd Taylor order below exp(-x^2), preceding even order above.
    return sum(terms), sum(terms[:-1]) + F(1, r*2**(r*r))


def finite_word(q):
    # For rational q > 0, transcendence forces the coefficient at beta^2.
    return "100" if q == 1 else None


def mixed(q):
    # Weights from right to left: 1, beta, beta^2, 10 beta^2, ...
    return str(q.numerator)+"00" if q.denominator == 1 else None


def interval(a, b):
    return [str(a), str(b)]


def main():
    runs = []
    for r in (3, 5, 7):
        lo, hi = bounds(r)
        runs.append(dict(radius=r, beta=interval(lo, hi), square=interval(lo**2, hi**2)))
        print(f"R={r} beta^2 in ({lo**2*10**8//1}, {-((-hi**2*10**8)//1)}) / 10^8")
    circles = []
    for d in (1, 2, 4, 14):
        c, s = F(d), F(d*d, 4)
        circles.append(dict(diameter=d, C_factor=str(c), S_factor=str(s),
                            C_mixed=mixed(c), S_mixed=mixed(s),
                            C_word=finite_word(c), S_word=finite_word(s),
                            C=interval(c*lo**2, c*hi**2), S=interval(s*lo**2, s*hi**2)))
        print(f"D={d} C={c}*beta^2 S={s}*beta^2 mixed={mixed(c)},{mixed(s)}")
    Path(__file__).with_name("results.json").write_text(
        json.dumps(dict(runs=runs, circles=circles), indent=2)+"\n")


if __name__ == "__main__":
    main()
