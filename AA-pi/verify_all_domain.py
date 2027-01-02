"""AA-pi all-domain verification."""
import mpmath as mp

mp.mp.dps = 50

def phi(n):
    return (2 - mp.sqrt(3)) + (mp.sqrt(2) + mp.sqrt(3) - 3) / (n + 1)

def partner(x):
    return (1 - x) / (1 + x)

def W(q):
    return 4 * mp.atan(q)

for n in [1, 2, 3, 10, 10**100]:
    x = phi(n)
    y = partner(x)
    print(n, W(x) + W(y) - mp.pi)
