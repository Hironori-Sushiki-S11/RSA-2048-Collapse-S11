import json, math, random, sys, time
sys.path.insert(0,"/home/hatch/workspace/aa-measure-separated-20261224")
# experiment.pyはimport時に実行されるため、run関数だけを切り出して使う
src=open("/home/hatch/workspace/aa-measure-separated-20261224/experiment.py").read()
exec(src.split("rows=[]")[0])
from sympy import nextprime
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]
for trial in range(5):
    p=randprime(1024,rng); q=randprime(1024,rng); N=p*q; A=(p+q)//2; sq=math.isqrt(N)
    if sq*sq<N: sq+=1
    for W in [3000000,30000000]:
        t=time.time(); cand,used,trans=run(N,W); sec=time.time()-t
        ok=False
        if len(cand)==1:
            a=int(cand[0]); b=math.isqrt(a*a-N); ok=(a-b)*(a+b)==N
        rows.append({"trial":trial,"window":W,"center_offset_digits":len(str(A-sq)),
                     "axes":len(used),"remaining":len(cand),"verified":bool(ok),"seconds":round(sec,2)})
        print(rows[-1])
json.dump(rows,open("window2048.json","w"),indent=2)
