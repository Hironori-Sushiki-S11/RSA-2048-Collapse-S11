import random, json, math
from math import gcd
rng=random.Random(20261223)
def primes(lo,hi):
    sieve=bytearray(b'\1')*hi
    sieve[0:2]=b'\0\0'
    for i in range(2,int(hi**0.5)+1):
        if sieve[i]: sieve[i*i::i]=b'\0'*len(sieve[i*i::i])
    return [i for i in range(lo,hi) if sieve[i]]
P=primes(10**7,2*10**7)
def jacobi(a,n):
    a%=n; r=1
    while a:
        while a%2==0:
            a//=2
            if n%8 in (3,5): r=-r
        a,n=n,a
        if a%4==3 and n%4==3: r=-r
        a%=n
    return r if n==1 else 0
L=1
for i in range(1,21): L=L*i//gcd(L,i)
rows=[]
while len(rows)<6000:
    p,q=rng.choice(P),rng.choice(P)
    if p==q: continue
    if p>q: p,q=q,p
    N=p*q
    f1=jacobi(5,N)
    f2=min(pow(a,L,N) for a in range(2,102))/N
    rows.append({"N":N,"f1":f1,"f2":f2,"p_qr5":1 if p%5 in (1,4) else 0,
                 "rel_eq":1 if (p%5 in (1,4))==(q%5 in (1,4)) else 0})
def auc(scores,labels):
    pos=[s for s,l in zip(scores,labels) if l]; neg=[s for s,l in zip(scores,labels) if not l]
    # rank method
    pairs=sorted(zip(scores,labels)); ranks={}; i=0; rank_sum=0.0
    # Mann-Whitney via sorted ranks with ties
    sorted_scores=sorted(scores)
    # use pairwise for n=6000 too big; rank computation
    order=sorted(range(len(scores)),key=lambda i:scores[i])
    r=[0]*len(scores); i=0
    while i<len(order):
        j=i
        while j+1<len(order) and scores[order[j+1]]==scores[order[i]]: j+=1
        avg=(i+j)/2+1
        for k in range(i,j+1): r[order[k]]=avg
        i=j+1
    rp=sum(ri for ri,l in zip(r,labels) if l); np_=len(pos); nn=len(neg)
    return (rp-np_*(np_+1)/2)/(np_*nn)
res={
 "n":len(rows),
 "auc_f1_p_qr5":auc([r["f1"] for r in rows],[r["p_qr5"] for r in rows]),
 "auc_f2_p_qr5":auc([r["f2"] for r in rows],[r["p_qr5"] for r in rows]),
 "auc_f1_rel_eq":auc([r["f1"] for r in rows],[r["rel_eq"] for r in rows]),
 "p_qr5_rate":sum(r["p_qr5"] for r in rows)/len(rows),
 "rel_eq_rate":sum(r["rel_eq"] for r in rows)/len(rows),
}
print(json.dumps(res,indent=1))
json.dump({"summary":res,"rows":rows},open("results.json","w"))
