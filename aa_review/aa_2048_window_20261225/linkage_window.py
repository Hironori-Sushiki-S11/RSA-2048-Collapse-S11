import json, math, random
import numpy as np
from sympy import nextprime, primerange
primes=[int(p) for p in primerange(3,200)]
lut={}
for m in primes:
    a=np.zeros(m,dtype=bool); a[list({pow(x,2,m) for x in range(m)})]=True; lut[m]=a
def survival(N,a0,W,axes):
    # 窓[a0,a0+W)で軸応答を満たす候補の残存率
    idx=np.arange(W)
    keep=np.ones(W,dtype=bool)
    for m in axes:
        keep &= lut[m][(((a0% m+idx)%m)**2-(N%m))%m]
    return float(keep.mean())
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]
for trial in range(5):
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q; A=(p+q)//2; sq=math.isqrt(N)
    axes=primes[:17]; W=300000
    # 連関の尺度：sqrt(N)から中心方向へ対数尺度で窓を置き、残存率を見る
    scales=[0,10,50,100,150,200,250,300]
    vals=[]
    for s in scales:
        a0=sq+(10**s if s else 0)
        vals.append(survival(N,a0,W,axes))
    center_val=survival(N,A-150000,W,axes)
    rows.append({"trial":trial,"scales":scales,"survival":vals,"center_survival":center_val})
    print(rows[-1])
json.dump(rows,open("linkage_window.json","w"),indent=2)
