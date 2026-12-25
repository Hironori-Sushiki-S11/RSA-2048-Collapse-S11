# 大きさで音が違う：Nの大きさに対する軸応答の変化
import json, math, random
from sympy import nextprime
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]
for bits in [256,512,1024,2048]:
    vals=[]
    for _ in range(5):
        p=randprime(bits//2,rng); q=randprime(bits//2,rng); N=p*q
        vals.append(len(str((p+q)//2-math.isqrt(N))))
    rows.append({"bits":bits,"center_offset_digits":vals})
    print(rows[-1])
json.dump(rows,open("size_sound.json","w"),indent=2)
