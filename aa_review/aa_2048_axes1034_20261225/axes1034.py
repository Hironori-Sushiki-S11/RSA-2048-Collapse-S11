import json, math, random
from sympy import nextprime, primerange
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); axes=[int(p) for p in primerange(3,10000)][:1034]
rows=[]
for trial in range(5):
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q
    # 各軸で中心が満たす剰余類の割合
    frac=1.0
    for m in axes:
        # a^2-Nが平方剰余になる割合の近似
        frac*=0.5
    rows.append({"trial":trial,"axes":len(axes),"log10_survival":len(axes)*math.log10(0.5)})
    print(rows[-1])
json.dump(rows,open("axes1034.json","w"),indent=2)
