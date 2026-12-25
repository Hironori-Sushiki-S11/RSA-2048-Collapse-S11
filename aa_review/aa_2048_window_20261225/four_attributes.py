# 4属性を同時に：大小(尺度)・剰余(軸応答)・乗法(約数構造)・境界(窓)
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
    # 大小：対数尺度、剰余：軸応答残存率、乗法：gcd構造、境界：窓幅
    scales=[0,50,100,150,200,250,300]
    vals=[]
    for s in scales:
        a0=sq+(10**s if s else 0); W=100000; idx=np.arange(W)
        keep=np.ones(W,dtype=bool)
        for m in primes[:17]:
            keep &= lut[m][(((a0%m+idx)%m)**2-(N%m))%m]
        vals.append(int(keep.sum()))
    rows.append({"trial":trial,"scales":scales,"survivors":vals})
    print(rows[-1])
json.dump(rows,open("four_attributes.json","w"),indent=2)
