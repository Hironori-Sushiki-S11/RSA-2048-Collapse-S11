import math, random, json
random.seed(20261226)
def prime(bits):
    while True:
        n=random.getrandbits(bits)|1|(1<<(bits-1))
        if all(n%p for p in [3,5,7,11,13,17,19,23,29,31]):
            return n
rows=[]
for _ in range(5):
    p=prime(1024); q=prime(1024); N=p*q; A=(p+q)/2
    delta=0.5*math.log(q/p)
    rows.append({"offset_digits":len(str(A-math.isqrt(N))),"delta":delta})
print(json.dumps(rows))
