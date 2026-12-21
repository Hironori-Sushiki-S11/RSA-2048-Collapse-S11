import random, math, json, statistics
random.seed(20261221)
def is_prime(n):
    if n<2: return False
    i=2
    while i*i<=n:
        if n%i==0: return False
        i+=1 if i==2 else 2
    return True
primes=[n for n in range(500_000,2_000_000) if is_prime(n)]
axes=[2,3,5,7,11,13,17,19]
rows=[]
trials=200
pairs=[tuple(random.sample(primes,2)) for _ in range(trials)]
X=[random.randrange(10**12) for _ in range(trials)]
for k in range(len(axes)+1):
    M=1
    for a in axes[:k]: M*=a
    phi=M
    for a in axes[:k]: phi=phi//a*(a-1)
    # A: series sensor gives X mod M, X in [0,1e12): remaining candidates
    cand_series=[ (10**12-1-(x%M))//M+1 if M>1 else 10**12 for x in X]
    # C: p-sensor gives p mod M, p known balanced in [5e5,2e6): candidates in AP, scan position of true p
    cand_p=[]; scan_pos=[]
    for p,q in pairs:
        r=p%M
        first=r
        while first<500_000: first+=M
        cands=list(range(first,2_000_000,M))
        cand_p.append(len(cands))
        scan_pos.append(cands.index(p)+1)
    rows.append(dict(k=k,axes=axes[:k],M=M,bits=round(math.log2(M),2),
        series_candidates_median=statistics.median(cand_series),
        n_address_compatible_pairs=phi if k else 1,
        p_sensor_candidates_median=statistics.median(cand_p),
        p_sensor_scan_median=statistics.median(scan_pos),
        p_sensor_unique_rate=sum(c==1 for c in cand_p)/trials))
    print(rows[-1])
json.dump(rows,open('/home/hatch/workspace/proactivity/observer-budget-bridge/results.json','w'),indent=2)
