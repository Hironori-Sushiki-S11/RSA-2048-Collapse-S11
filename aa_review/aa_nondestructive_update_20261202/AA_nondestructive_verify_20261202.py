#!/usr/bin/env python3
"""Independent arithmetic auditor: no imports from trial implementation."""
import hashlib, json, math, random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
obj=json.loads((ROOT/'AA_nondestructive_update_deterministic_20261202.json').read_text())
assert obj['version']=='1.0'
assert obj['bits']==[1024,2048,4096,8192,16384,32768,65536,131072]
base=list(range(2,513))
initial_lcm=math.lcm(*base)
assert initial_lcm.bit_length()==743

def isprime(n):
    if n<2:return False
    return all(n%d!=0 for d in range(2,math.isqrt(n)+1))
primes=[p for p in range(513,3002) if isprime(p)]
axes=base[:]; entries=[]; memo={}; selected=[]; incremental=0; replay=0
for step in obj['stages']:
    bits=step['bits']; old_size=len(entries); L=math.lcm(*axes)
    assert step['new_items']==12
    p,q,r=[x for x in primes if x not in axes][:3]
    rng=random.Random(20261202+bits*37)
    x=(5 << (bits-3))+rng.getrandbits(bits-6)
    offsets=[0,1,p,q,p*q,p*q*r]
    batch=[root+L*k for root in (x,x+(1<<(bits-5))) for k in offsets]
    assert len(set(batch))==12 and all(n.bit_length()==bits for n in batch)
    entries.extend(batch)
    for n in batch:
        vals={j:n%j for j in axes}
        memo[n]=vals
        incremental+=len(axes)
    # Frozen stream must be deliberately colliding at its current axes.
    groups={}
    for i,n in enumerate(entries):groups.setdefault(n%L,[]).append(i)
    collisions=[(i,j) for g in groups.values() for k,i in enumerate(g) for j in g[k+1:]]
    assert len(collisions)==step['initial_colliding_pairs']==30
    for chosen in step['new_axes']:
        scored={z:sum((entries[i]-entries[j])%z != 0 for i,j in collisions)
                for z in primes if z not in axes}
        best=max(scored.values())
        assert chosen==min(z for z,v in scored.items() if v==best)
        prev={n:dict(memo[n]) for n in entries}
        for n in entries:
            memo[n][chosen]=n%chosen
            incremental+=1
            assert all(memo[n][a]==v for a,v in prev[n].items())
        axes.append(chosen)
        selected.append(chosen)
        L=math.lcm(*axes)
        collisions=[(i,j) for i,j in collisions if (entries[j]-entries[i])%chosen==0]
    assert len(collisions)==0
    assert L.bit_length()==step['LCM_bit_length']
    assert len(entries)==step['cohort_size']
    assert all(all(memo[n][q]==n%q for q in axes) for n in entries)
    replay+=len(axes)*len(entries)
assert obj['selected_new_axes']==selected==[547,557,563,569,571,577,587,593]
assert len(entries)==96 and len(axes)==519
assert obj['incremental_modulo_computations']==incremental==49824
assert obj['full_replay_modulo_computations']==replay==223200
assert obj['final_LCM_bits']==math.lcm(*axes).bit_length()==816
# Semantic alias audit for exactly the final complete Address and the same bit-length.
L=math.lcm(*axes)
for bits in obj['bits']:
    a=3<<(bits//2-2)
    true=a*(a+4)
    false=true+L
    assert true.bit_length()==false.bit_length()==bits
    assert all(true%q==false%q for q in axes)
    assert math.isqrt(true+4)**2==true+4
    s=math.isqrt(false+4)
    assert s*s<false+4<(s+1)**2
assert all(row['remaining_collision_pairs']==0 for row in obj['stages'])
print('Independent auditor PASS: 8 adaptive stages, 96 integers, 240 initially colliding pairs, all retained identities, full 519-axis residues, 8 semantic aliases.')
print('Deterministic JSON SHA-256:',hashlib.sha256((ROOT/'AA_nondestructive_update_deterministic_20261202.json').read_bytes()).hexdigest())
