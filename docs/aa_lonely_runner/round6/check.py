"""Reconstruct every required finite branch from rational length inequalities."""
from pathlib import Path
from fractions import Fraction
from hashlib import sha256
from collections import Counter

def require(ok):
    if not ok:
        raise ValueError("invalid proof record")

denoms=[384,512,640,768,1024,2048]
def need(m,d):
    bound=Fraction(5,4) if m==5 else Fraction(m,8)
    v=1
    while Fraction(v,d)<bound or (m!=1 and Fraction(v,d)==bound):
        v+=1
    return v

threshold={(m,d):need(m,d) for m in range(1,6) for d in denoms}
total=Counter({(0,0):1})
digest=sha256()
def visit(data,k,x):
    i=next(data)-48
    require(0<=i<len(denoms))
    total[k,i]+=1
    end=threshold[5-k,denoms[i]]
    if k==4:
        total[5,6]+=max(0,end-x-1)
    else:
        for v in range(x+1,end):
            visit(data,k+1,v)
for x in range(32,threshold[5,384]):
    raw=Path(f"prefix-{x}.txt").read_bytes()
    digest.update(x.to_bytes(2,'big')+len(raw).to_bytes(8,'big')+raw)
    data=iter(raw)
    visit(data,1,x)
    require(next(data,None) is None)
for name in ["proof.log","audit.log"]:
    lines=Path(name).read_text().splitlines()
    for k in range(6):
        row=" ".join(map(str,[k]+[total[k,i] for i in range(7)]))
        require(row in lines)
print("verified",sum(total.values()),"including",total[5,6],"terminal tuples")
print("sha256",digest.hexdigest())
