from witness import witness
from fractions import Fraction
base=[2,7,9,10,12,16,17,19,22,26,28]
big=10**50
for extra in ([1]*4,[31,32,33,34],[512,512,513,514],[32,33,34,35],
              [32,33,34,64],[32,33,129,130],[220,221,222,223],
              [257,258,259,260],[4096,8192,16384,32768],
              [big,big+1,big+2,big+3]):
    t,steps,history=witness(base,extra)
    d=t.denominator
    minimum=min(min(t.numerator*v%d,(-t.numerator*v)%d) for v in base+extra)
    assert 16*minimum>=d
    print(extra,t,steps,history,Fraction(minimum,d))

# Exact intersection of all safe intervals for the failed prefix, no grid.
hard=[2,4,6,8,16,18,20,22,24,26,28]
intervals=[(Fraction(0),Fraction(1))]
for v in hard+[220]:
    arcs=[(Fraction(16*k+1,16*v),Fraction(16*k+15,16*v)) for k in range(v)]
    intervals=[(max(a,c),min(b,d)) for a,b in intervals for c,d in arcs if max(a,c)<=min(b,d)]
longest=max(b-a for a,b in intervals)
print("prefix 220",len(intervals),"longest",longest)
for extra in ([220,385,386,387],[220,221,222,223]):
    print("hard",extra,witness(hard,list(extra)))
