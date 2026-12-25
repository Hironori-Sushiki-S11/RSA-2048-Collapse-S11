import json, math, random, time
import numpy as np
from sympy import nextprime, primerange
primes=[int(p) for p in primerange(3,2000)]
lut={}
for m in primes:
    a=np.zeros(m,dtype=bool); a[list({pow(x,2,m) for x in range(m)})]=True; lut[m]=a
def run(N,W,a0=None):
    """候補窓の整数を並べず、窓に対するビット集合（住所）だけを保持する。
    残候補はビットで表し、軸の応答は周期mのビット列として重ねる。"""
    if a0 is None:
        a0=math.isqrt(N)
        if a0*a0<N: a0+=1
    bits=np.ones((W+7)//8,dtype=np.uint8)*0xFF
    if W%8: bits[-1]=np.uint8((0xFF << (8-W%8)) & 0xFF)
    pool=list(primes); used=[]; transitions=[W]; remaining=W
    while remaining>1 and pool:
        step=max(1,remaining//20000)
        # 部分標本: ビット集合を塊ごとに開き、等間隔の残候補だけ取る
        sub=[]; seen=0
        for start in range(0,W,8000000):
            chunk=np.unpackbits(bits[start//8:(min(start+8000000,W)+7)//8])[:min(8000000,W-start)]
            idx=np.flatnonzero(chunk)
            take=idx[(np.arange(seen,seen+len(idx)) % step)==0]
            sub.extend((start+take).tolist()); seen+=len(idx)
        sub=np.array(sub,dtype=np.int64)
        best=None; best_frac=2
        for m in pool:
            frac=lut[m][(((a0 % m + sub) % m)**2 - (N % m)) % m].mean()
            if frac<best_frac: best_frac=frac; best=m
        m=best; pool.remove(m); used.append(m)
        # 軸mの応答を周期mのビット列として重ねる
        pat=np.array([lut[m][(((a0+i) % m)**2 - (N % m)) % m] for i in range(m)],dtype=bool)
        reps=(W+m-1)//m
        keep=np.tile(pat,reps)[:W]
        bits &= np.packbits(keep)
        remaining=int(np.unpackbits(bits)[:W].sum())
        transitions.append(remaining)
    cand=[]
    if remaining==1:
        cand=[a0+int(np.flatnonzero(np.unpackbits(bits)[:W])[0])]
    return cand,used,transitions
def run_range(N,lo,hi):
    """人間が指定した観測範囲 [lo,hi) の中で復元する。"""
    return run(N,hi-lo,a0=lo)
rows=[]
for digits,ratio,W in [(18,1.1,3000000),(24,1.01,30000000)]:
    rng=random.Random(20261224+digits)
    for i in range(5):
        p=int(nextprime(rng.randrange(10**(digits//2-1),10**(digits//2))))
        q=int(nextprime(int(p*ratio))); N=p*q
        t=time.time(); cand,used,transitions=run(N,W); sec=time.time()-t
        ok=False
        if len(cand)==1:
            a=int(cand[0]); b=math.isqrt(a*a-N); ok=(a-b)*(a+b)==N
        rows.append({"digits":digits,"ratio":ratio,"window":W,"N":N,"axes":len(used),
                     "remaining":int(len(cand)),"axis_list":used,"remaining_transitions":transitions,"verified":bool(ok)})
        print({**rows[-1],"seconds":sec})
json.dump(rows,open("results.json","w"),indent=2)
