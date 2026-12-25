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
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q; sq=math.isqrt(N)
    vals=[]
    for s in [300,301,302,303,304,305,306,307,308]:
        a0=sq+10**s; W=100000; idx=np.arange(W); keep=np.ones(W,dtype=bool)
        for m in primes[:17]:
            keep &= lut[m][(((a0%m+idx)%m)**2-(N%m))%m]
        vals.append(int(keep.sum()))
    rows.append({"trial":trial,"scales":[300,301,302,303,304,305,306,307,308],"survivors":vals})
    print(rows[-1])
json.dump(rows,open("scale305.json","w"),indent=2)
