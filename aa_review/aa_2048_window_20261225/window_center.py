import json, math, random, sys, time
src=open("/home/hatch/workspace/aa-measure-separated-20261224/experiment.py").read()
exec(src.split("rows=[]")[0])
from sympy import nextprime
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]
for trial in range(5):
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q; A=(p+q)//2
    # 中心を含む窓を取る（人間指定範囲）
    lo=A-1500000; hi=A+1500000
    t=time.time(); cand,used,trans=run_range(N,lo,hi); sec=time.time()-t
    ok=False
    if len(cand)==1:
        a=int(cand[0]); b=math.isqrt(a*a-N); ok=(a-b)*(a+b)==N
    rows.append({"trial":trial,"axes":len(used),"remaining":len(cand),"verified":bool(ok),"seconds":round(sec,2)})
    print(rows[-1])
json.dump(rows,open("window_center.json","w"),indent=2)
