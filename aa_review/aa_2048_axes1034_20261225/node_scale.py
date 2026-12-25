import json, random
from sympy import nextprime, primerange
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); nodes=[int(p) for p in primerange(3,5000)]
rows=[]
for trial in range(20):
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q
    resp=[N%m for m in nodes]
    rows.append({"trial":trial,"nodes":len(nodes),"responses":len(resp)})
print(rows[0],"total",len(rows))
json.dump(rows,open("node_scale.json","w"),indent=2)
