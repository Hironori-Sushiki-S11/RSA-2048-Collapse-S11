"""AA centre: flat centre definition and closure.

Centre A_N is determined within N's linkage gradation.
F(N) = {a in Z | (a^2 - N | l) != -1 for every odd prime l}
For N = pq, positive elements are A_N and (N+1)/2; A_N is the smaller.
This module checks the flat-centre condition for a candidate a against
given witness primes, and closes only when a^2 - N = b^2 and pq = N.
It does not scan for the centre.
"""
from math import isqrt

def legendre(a, p):
    a %= p
    if a == 0:
        return 0
    return 1 if pow(a, (p - 1) // 2, p) == 1 else -1

def is_flat_candidate(a, N, witness_primes):
    """True if no given witness prime excludes a."""
    return all(legendre(a * a - N, l) != -1 for l in witness_primes)

def close_from_centre(a, N):
    """Return (p, q) if a is the centre, else None (hold)."""
    b2 = a * a - N
    if b2 < 0:
        return None
    b = isqrt(b2)
    if b * b != b2:
        return None
    p, q = a - b, a + b
    return (p, q) if p * q == N and p > 1 else None
