from witness import witness
from fractions import Fraction as F

old = [2,7,9,10,12,16,17,19,22,26,28,29,31]
def margin(a, d):
    return min(F(min(a*v%d, d-a*v%d)-d//16, v) for v in old)
for d in [1024,2048]:
    b = max(margin(a,d) for a in range(d//2+1))
    assert (b>=1)==(d==2048)
    print("13-speed control",d,b)
S = old[:-1]
for extra in [(1,1,1),(253,254,255),(255,255,256),(384,512,512),
              (384,513,513),(385,385,385),(385,386,387),
              (2048,4096,8192),(10**50,10**50+1,10**50+2)]:
    t, grid, history=witness(S,*extra)
    smallest=min(abs(t*v-round(t*v)) for v in S+list(extra))
    assert smallest >= F(1,16)
    print(extra, t, grid, history, "minimum", smallest)
