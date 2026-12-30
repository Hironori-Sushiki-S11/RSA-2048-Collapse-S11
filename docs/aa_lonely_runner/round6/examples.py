from witness import witness
from fractions import Fraction as F

base=[2,4,6,8,16,18,20,22,24,26]
big=10**50
for xs in [[1]*5,[31,32,33,34,35],[32,32,101,102,103],[32,33,34,35,36],
           [220,221,222,223,224],list(range(480,485)),list(range(481,486)),
           [3072,6144,9216,12288,15360],list(range(big,big+5))]:
    t,steps,jumps=witness(base,xs)
    d=t.denominator
    num=min(min(t.numerator*v%d,-t.numerator*v%d) for v in base+xs)
    assert 16*num>=d
    print(xs,t,steps,jumps,F(num,d))
