import json, math, random
import numpy as np
from sympy import nextprime, primerange
primes=[int(p) for p in primerange(3,200)]
lut={}
for m in primes:
    a=np.zeros(m,dtype=bool); a[list({pow(x,2,m) for x in range(m)})]=True; lut[m]=a
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]
for trial in range(5):
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q; A=(p+q)//2; sq=math.isqrt(N)
    # 自律：残存率が最大の尺度へ窓を寄せる
    best=None
    for s in range(0,308,10):
        a0=sq+(10**s if s else 0); W=100000; idx=np.arange(W)
        keep=np.ones(W,dtype=bool)
        for m in primes[:17]:
            keep &= lut[m][(((a0%m+idx)%m)**2-(N%m))%m]
        score=int(keep.sum())
        if best is None or score>best[1]: best=(s,score)
    rows.append({"trial":trial,"chosen_scale_digits":best[0],"survivors":best[1],
                 "center_offset_digits":len(str(A-sq))})
    print(rows[-1])
json.dump(rows,open("autonomous_window.json","w"),indent=2)
