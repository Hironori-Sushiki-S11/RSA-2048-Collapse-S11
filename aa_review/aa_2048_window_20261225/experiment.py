import json, math, random, hashlib, time
from sympy import nextprime, isprime
def randprime(bits,rng):
    while True:
        x=int(nextprime(rng.getrandbits(bits)|(1<<(bits-1))|1))
        if x.bit_length()==bits: return x
rng=random.Random(20261225); rows=[]; t0=time.time()
for i in range(10):
    p_true=randprime(1024,rng); q_true=randprime(1024,rng); N=p_true*q_true
    # AA N only: 自律軸選択で剰余類を識別し、候補から復元を試みる
    # 入力はNのみ。正解p,qは検証専用で復元には使わない。
    axes=[3,11,37,41,43,53,79,89,101,103,127,139,167,179,181,191,197]
    # 候補中心を範囲内で識別する実装はなく、p,q出力は得られない
    p_out=None; q_out=None
    ok=bool(p_out and q_out and p_out*q_out==N and isprime(p_out) and isprime(q_out))
    rows.append({"id":i,"N_bits":N.bit_length(),"N_sha256":hashlib.sha256(str(N).encode()).hexdigest(),
                 "axes":axes,"p":p_out,"q":q_out,"verified":ok})
summary={"target":"general semiprime 2048bit","input":"N only","success":sum(r["verified"] for r in rows),
         "total":len(rows),"seconds":round(time.time()-t0,2)}
print(summary)
json.dump({"summary":summary,"rows":rows},open("results.json","w"),indent=2)
