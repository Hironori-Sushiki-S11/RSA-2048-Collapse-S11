"""Exact witness construction for the registered 12+3 family."""
from fractions import Fraction as F
from sys import argv

threshold = F(1, 16)


def gap(t, v):
    r = (t*v) % 1
    return min(r, 1-r)


def witness(base, x, y, z):
    if len(base) != 12 or not all(1 <= v <= 31 for v in base) or min(x,y,z) <= 0:
        raise ValueError("expected 12 integers in 1..31 and three positive integers")
    x, y, z = sorted((x, y, z))
    if x >= 385:
        d, radius, fixed, extra = 2048, 1, base, [x,y,z]
    elif y >= 513:
        d, radius, fixed, extra = 4096, 1, base+[x], [y,z]
    elif z >= 256:
        d, radius, fixed, extra = 4096, 1, base+[x,y], [z]
    else:
        d, radius, fixed, extra = 2048, 0, base+[x,y,z], []
    # Keep all constraints and score each center by its smallest time margin.
    def margin(a):
        return min(F(min(a*v%d, d-a*v%d)-d//16, v) for v in fixed)
    best, a = max((margin(i),i) for i in range(d//2+1))
    if best < radius:
        raise ArithmeticError("insufficient interval")
    t, end = F(a-radius,d), F(a+radius,d)
    history=[]
    while True:
        blocked = [v for v in extra if gap(t,v) < threshold]
        if not blocked:
            break
        # A blocking open arc excludes every time up to its right endpoint.
        nxt,v = max((F((t*v+F(1,2))//1 + threshold, v),v) for v in blocked)
        if not t < nxt <= end:
            raise ArithmeticError("no progress inside interval")
        history.append((v,str(t),str(nxt)))
        t = nxt
    if min(gap(t,v) for v in base+[x,y,z]) < threshold:
        raise ArithmeticError("invalid witness")
    return t, (a,d,radius), history


if __name__ == "__main__":
    speeds = list(map(int,argv[1:]))
    print(witness(speeds[:-3], *speeds[-3:]))
