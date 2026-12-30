"""AA recovery code.

Input provenance:
- N is the material.
- [lo, hi) is a human-specified observation range.
- Inside that range, prime-node responses are retained as a bitset address,
  the next axis is selected from the current remaining candidates, and
  closure is declared only when a^2-N=b^2 and p*q=N verify.
"""
import math

def _primes(limit=2000):
    sieve=[True]*(limit+1); sieve[0:2]=[False,False]
    for i in range(2,int(limit**0.5)+1):
        if sieve[i]:
            sieve[i*i:limit+1:i]=[False]*len(range(i*i,limit+1,i))
    return [i for i,v in enumerate(sieve) if v and i>=3]

PRIMES=_primes()
QR={m:{(x*x)%m for x in range(m)} for m in PRIMES}

def recover_in_range(N, lo, hi):
    """Recover p,q when the centre A_N lies in human-specified [lo,hi)."""
    if hi<=lo: raise ValueError("empty range")
    width=hi-lo
    alive=bytearray(b"\x01")*width
    remaining=width; pool=list(PRIMES); used=[]; transitions=[remaining]
    while remaining>1 and pool:
        step=max(1,remaining//20000)
        sample=[]; seen=0
        for i,v in enumerate(alive):
            if v:
                if seen%step==0: sample.append(i)
                seen+=1
        best=None; best_frac=2.0
        for m in pool:
            qr=QR[m]; nm=N%m
            frac=sum((((lo+i)%m)**2-nm)%m in qr for i in sample)/len(sample)
            if frac<best_frac: best_frac=frac; best=m
        m=best; pool.remove(m); used.append(m)
        qr=QR[m]; nm=N%m
        pat=[((((lo+i)%m)**2-nm)%m in qr) for i in range(m)]
        for i in range(width):
            if alive[i] and not pat[i%m]: alive[i]=0
        remaining=sum(alive); transitions.append(remaining)
    candidates=[lo+i for i,v in enumerate(alive) if v]
    for a in candidates:
        b2=a*a-N
        if b2<0: continue
        b=math.isqrt(b2)
        if b*b==b2:
            p,q=a-b,a+b
            if p*q==N:
                return {"status":"closed","centre":a,"p":p,"q":q,
                        "verified":True,"axes":used,"transitions":transitions}
    return {"status":"hold","candidates":candidates,"verified":False,
            "axes":used,"transitions":transitions}

if __name__=="__main__":
    # Demonstration input: generated p,q are used only to place the
    # human-specified range and to score the result.
    p,q=1000003,1000033; N=p*q; centre=(p+q)//2
    print(recover_in_range(N,centre-100000,centre+100000))
