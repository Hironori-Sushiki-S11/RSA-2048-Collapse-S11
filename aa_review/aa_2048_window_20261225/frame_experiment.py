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
    # 元素ルール媒質：大小・距離、窓 [sqrtN, sqrtN+3000000)
    # 数論媒質：剰余・周期、軸応答
    # 空間媒質：境界・制約、残候補
    W=3000000; idx=np.arange(W); keep=np.ones(W,dtype=bool)
    for m in primes[:17]:
        keep &= lut[m][(((sq%m+idx)%m)**2-(N%m))%m]
    cand=np.flatnonzero(keep); ok=False
    for c in cand:
        a=sq+int(c); b=math.isqrt(a*a-N)
        if (a-b)*(a+b)==N: ok=True
    rows.append({"trial":trial,
      "元素ルール媒質":"大小・距離 / [sqrtN, sqrtN+3000000)",
      "数論媒質":"剰余・周期 / 軸17本",
      "空間媒質":"境界・制約 / 残候補",
      "remaining":int(len(cand)),"verified":bool(ok)})
    print(rows[-1])
json.dump(rows,open("frame_experiment.json","w"),indent=2,ensure_ascii=False)
