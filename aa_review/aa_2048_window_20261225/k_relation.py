import json, math, random, hashlib
from sympy import nextprime
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]
for bits in [256,512,1024,2048]:
    for i in range(5):
        p=randprime(bits//2,rng); q=randprime(bits//2,rng); N=p*q; A=(p+q)//2; sq=math.isqrt(N)
        rows.append({"bits":bits,"N_sha256":hashlib.sha256(str(N).encode()).hexdigest()[:16],
          "offset_digits":len(str(A-sq)),"observable":"大小・距離","window":"[sqrtN, sqrtN+3000000)",
          "axes":17,"verified":False})
ks=[r["offset_digits"]/r["bits"] for r in rows]
print("k mean",sum(ks)/len(ks),"min",min(ks),"max",max(ks))
for r in rows: print(r)
json.dump({"rows":rows,"k_mean":sum(ks)/len(ks),"k_min":min(ks),"k_max":max(ks)},open("k_relation.json","w"),indent=2)
