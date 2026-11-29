#!/usr/bin/env python3
"""AA second-layer structural hypothesis refutation via selected modular axes.

The target's factors and independent primality oracle never enter Select or decision.
Power-exponent hypotheses p are prime; each witness axis q is prime with p|(q-1).
An observation N mod q outside the pth power subgroup refutes hypothesis N=a**p.
This is established elementary group arithmetic; not a novel factoring/AA observation.
"""
from math import isqrt
from pathlib import Path
import tracemalloc
from random import Random
from time import perf_counter
import json, hashlib, statistics, gc
from time import perf_counter as monotonic_clock

MAX_BITLEN=1024
BASE_AXES=tuple(range(2,41))
AXIS_POOL_LIMIT=100000
SETUP_START=monotonic_clock()
def sieve_axes(limit):
    """Precompute candidate axes once; this NEVER enumerates target N's factors."""
    s=bytearray(b'\x01')*(limit+1)
    s[0:2]=b'\x00\x00'
    for x in range(2,isqrt(limit)+1):
        if s[x]:s[x*x:limit+1:x]=b'\x00'*((limit-x*x)//x+1)
    return tuple(i for i in range(2,limit+1) if s[i])
AXIS_PRIMES=sieve_axes(AXIS_POOL_LIMIT)
PRIMES=tuple(x for x in AXIS_PRIMES if x<=MAX_BITLEN)
CANDIDATES={p:tuple(q for q in AXIS_PRIMES if (q-1)%p==0)[:3] for p in PRIMES}
SETUP_MS=(monotonic_clock()-SETUP_START)*1000
# axis selection cannot use target factors or target primality

def exact_root(n,e):
    if e==2:
        root=isqrt(n)
        return root if root**2==n else None
    lo,hi=1,1<<((n.bit_length()+e-1)//e)
    while hi-lo>1:
        mid=(lo+hi)//2
        if mid**e<=n:lo=mid
        else:hi=mid
    if lo**e==n:return lo
    if hi**e==n:return hi
    return None

def address(n,q):
    r=n%q
    return (min(r,q-1-r),int(r>(q-1-r)))

def residue_from_address(n,q):
    d,v=address(n,q)
    return q-1-d if v else d

def prime_exponents(n):
    return (p for p in PRIMES if p<=n.bit_length()-1)

def run(n,mode):
    # total cost includes any extra selected axes. Fixed q candidates generated without N knowledge.
    if not isinstance(n,int) or n<2 or n.bit_length()>MAX_BITLEN:
        raise ValueError("N must be integer >= 2 with bit_length <= MAX_BITLEN")
    counts=dict(hypotheses=0,filtered_by_modular=0,root_calls=0,modular_observations=0,
                new_axis_observations=0,retained_axis_observations=0,selected_unique_axes=0)
    if n<4:return {'power':None,'exclusions':[]},counts
    covered=set(BASE_AXES)
    used=set()
    exclusions=[]
    for p in prime_exponents(n):
        counts['hypotheses']+=1
        rejected=False
        if mode!='naive':
            for q in CANDIDATES[p]:
                if mode=='fixed_axes' and q not in BASE_AXES:continue
                used.add(q)
                if q in covered: counts['retained_axis_observations']+=1
                else:
                    counts['new_axis_observations']+=1
                    covered.add(q)
                counts['modular_observations']+=1
                r=(residue_from_address(n,q) if mode=='AA_decoded' else n%q)
                if r and pow(r,(q-1)//p,q)!=1:
                    counts['filtered_by_modular']+=1
                    exclusions.append([p,q,r])
                    rejected=True
                    break
        if rejected:continue
        counts['root_calls']+=1
        r=exact_root(n,p)
        if r is not None and r>=2:
            counts['selected_unique_axes']=len(used)
            return {'power':[r,p], 'exclusions':exclusions},counts
        exclusions.append([p,'exact_root_rejection'])
    counts['selected_unique_axes']=len(used)
    return {'power':None,'exclusions':exclusions},counts

def aggregate_cases(inputs):
    acc={mode:dict(hypotheses=0,filtered_by_modular=0,root_calls=0,modular_observations=0,
                   new_axis_observations=0,retained_axis_observations=0,selected_unique_axes=0,power_found=0)
         for mode in ('naive','fixed_axes','direct','AA_decoded')}
    mismatches=[];oracle_errors=[];sample_examples={}
    import sympy # independent validation ONLY, not reachable from Select run()
    for n in inputs:
        variants={}
        for mode in acc:
            result,counts=run(n,mode)
            variants[mode]=result['power']
            for k,v in counts.items():acc[mode][k]+=v
            if result['power']:acc[mode]['power_found']+=1
        if len({str(v) for v in variants.values()})!=1:
            if len(mismatches)<12:mismatches.append({'n':str(n),'results':variants})
        true_power=sympy.perfect_power(n) # only independent validation, never policy
        gold=list(map(int,true_power)) if true_power else None
        if bool(gold)!=bool(variants['naive']) or (variants['naive'] and variants['naive'][0]**variants['naive'][1]!=n):
            if len(oracle_errors)<12:oracle_errors.append({'n':str(n),'oracle':gold,'observed':variants})
        if n in (7,25,47,49,1511,1517,2047,1373653,100160063):
            r,c=run(n,'direct');sample_examples[str(n)]={'power':r['power'],'refuted_hypotheses':r['exclusions'],'counts':c}
    timings={}
    for mode in acc:
        samples=[]
        for _ in range(3):
            t=perf_counter()
            for n in inputs:run(n,mode)
            samples.append(round((perf_counter()-t)*1000,3))
        timings[mode]={'samples_ms':samples,'median_ms':statistics.median(samples)}
    # Python allocation sample: policy stage only, not dataset storage, precomputation or sympy.
    memory={}
    for mode in acc:
        gc.collect()
        tracemalloc.start()
        for n in inputs[:min(100,len(inputs))]:run(n,mode)
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        memory[mode]={'sample_count':min(100,len(inputs)), 'peak_traced_bytes':peak}
    return {'input_count':len(inputs),'aggregate':acc,'mismatches':mismatches,'oracle_errors':oracle_errors,'timings':timings,'memory':memory,'sample_examples':sample_examples}

rng=Random(20261130)
# One established bounded range, plus deterministic holdout input including large unseen values
corpora={
 'bounded_2_20000':list(range(2,20001)),
 'holdout_random_256bit':[rng.randrange(1<<255,1<<256) for _ in range(500)],
 'holdout_random_512bit':[rng.randrange(1<<511,1<<512) for _ in range(200)],
 'holdout_random_1024bit':[rng.randrange(1<<1023,1<<1024) for _ in range(100)],
 'holdout_perfect_power_256bit':[rng.randrange(1<<60,1<<64)**4 for _ in range(35)]+[rng.randrange(1<<81,1<<85)**3 for _ in range(35)],
}
# Input bit lengths are at most 1024, and prime exponent p is at most bit_length-1.
report={'version':'v1-1-reviewed','date':'2026-11-30','selection_policy':'q is one of 3 smallest primes satisfying q == 1 (mod p), for each prime power hypothesis p','construction_uses_target_factors':False,
        'source_code_basis':'independent structural Select proof-of-concept, PR9 is a separate comparison milestone, not imported','fixed_axes':list(BASE_AXES),'axis_pool_limit':AXIS_POOL_LIMIT,'setup_ms':round(SETUP_MS,3),'corpora':{}}
for name,inputs in corpora.items():
    print('start',name, len(inputs),flush=True)
    report['corpora'][name]=aggregate_cases(inputs)
    case=report['corpora'][name]
    for mode in ('naive','fixed_axes','direct','AA_decoded'):
        a=case['aggregate'][mode]
        print(mode,'roots',a['root_calls'],'mod',a['modular_observations'],'power',a['power_found'],'time',case['timings'][mode]['median_ms'],flush=True)
    print('mismatches',len(case['mismatches']),'oracle errors',len(case['oracle_errors']),flush=True)

path=str(Path(__file__).resolve().parent / 'AA_layer2_structural_select_results_20261130.json')
raw=json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
open(path,'w').write(raw)
print('SAMPLE_JSON_SHA256',hashlib.sha256(raw.encode()).hexdigest(),flush=True)
stable={'version':report['version'],'selection_policy':report['selection_policy'],
        'fixed_axes':report['fixed_axes'],'axis_pool_limit':report['axis_pool_limit'],
        'corpora':{name:{'input_count':c['input_count'],'aggregate':c['aggregate'],
                         'mismatches':c['mismatches'],'oracle_errors':c['oracle_errors'],
                         'sample_examples':c['sample_examples']}
                  for name,c in report['corpora'].items()}}
stable_raw=json.dumps(stable,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
stable_path=Path(__file__).resolve().parent / 'AA_layer2_structural_select_deterministic_20261130.json'
stable_path.write_text(stable_raw)
print('DETERMINISTIC_SHA256',hashlib.sha256(stable_raw.encode()).hexdigest(),flush=True)

# Fail on any observed mismatch after result is archived (also exercised in CI).
assert all(not c['mismatches'] and not c['oracle_errors'] for c in report['corpora'].values())
