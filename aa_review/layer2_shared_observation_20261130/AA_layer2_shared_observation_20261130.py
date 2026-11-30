#!/usr/bin/env python3
"""Deterministic AA second-layer shared-observation Select experiment.

Predeclared, *constrained* structural hypotheses only:
 P_p: N=a**p for integer a>=2, p in {2,3,5,7,11};
 D_d: N=u(u+d) for integer u>=2 and d in {2,4,6,8,10,12,14,16}.
All selected prime q observations use N mod q once and share the residue
across both families. Selection never queries N mod an unobserved axis.
No unknown factors, prime oracle, or generative witness is input to Select.
No generic N=u*v hypothesis is refuted; no primality certification.
"""
import hashlib
import json
import math
import random
import statistics
import time
from pathlib import Path
from collections import Counter

SEED=20261130
POWER_EXPONENTS=(2,3,5,7,11)
GAPS=(2,4,6,8,10,12,14,16)
HYPOTHESES=tuple(('P',p) for p in POWER_EXPONENTS)+tuple(('D',d) for d in GAPS)
BASE_AXES=(3,5,7,11,13)
BUDGET=3

def primes_upto(limit):
    s=bytearray(b'\x01')*(limit+1)
    s[:2]=b'\x00\x00'
    for x in range(2,math.isqrt(limit)+1):
        if s[x]:s[x*x:limit+1:x]=b'\x00'*((limit-x*x)//x+1)
    return tuple(i for i in range(2,limit+1) if s[i])

NEW_AXES=tuple(q for q in primes_upto(251) if q>13)

def address(n,q):
    r=n%q
    return (min(r,q-1-r),int(r>q-1-r))

def decode(a,q):
    d,direction=a
    return q-1-d if direction else d

def allowed(h,q,r):
    family,k=h
    if family=='P':
        # For q odd prime: image of x^p has index gcd(p,q-1).
        g=math.gcd(k,q-1)
        return r==0 or pow(r,(q-1)//g,q)==1
    # discriminant of u(u+d)=N is (2u+d)^2.
    s=(k*k+4*r)%q
    return s==0 or pow(s,(q-1)//2,q)==1

# Exact uniform-residue predicted rejection fraction for each hypothesis.
def predicted_rejection(h,q):
    family,k=h
    if family=='P':
        g=math.gcd(k,q-1)
        return ((q-1)*(g-1))/(q*g)
    return (q-1)/(2*q)

def score(survivors,q):
    return sum(predicted_rejection(h,q) for h in survivors)

def select(survivors, used, policy, rng_seed):
    remaining=(q for q in NEW_AXES if q not in used)
    if policy=='greedy':
        return min(remaining,key=lambda q:(-score(survivors,q),q))
    if policy=='ascending':
        return next(remaining)
    if policy=='random':
        options=[q for q in NEW_AXES if q not in used]
        return random.Random(rng_seed+len(used)*7919).choice(options)
    raise ValueError(policy)

def run_one(n,policy,kind='cached'):
    """kind cached encodes once per selected axis; direct uses same selected q.
       Selection ranks q without looking at n%q until after selection.
    """
    if n<2:raise ValueError('n>=2 required')
    # Hypotheses whose smallest generator a>=2 is possible by bit length.
    survivors=set(h for h in HYPOTHESES if h[0]=='D' or (1<<h[1])<=n)
    observed={}
    mod_calls=0
    family_reads=0
    reused_reads=0
    cross_family_shared_axes=0
    tested_hypotheses=0
    new_observations=[]
    verified_eliminations=[]
    # The complete first-layer AA corpus is independent; these are only
    # the pre-held prime axes exposed to the second-layer observation ledger.
    for q in BASE_AXES:
        if kind=='cached':observed[q]=address(n,q)
        else: observed[q]=n%q
        mod_calls+=1
    def get_r(q):
        nonlocal family_reads,reused_reads,mod_calls
        if q not in observed:
            observed[q]=(address(n,q) if kind=='cached' else n%q)
            mod_calls+=1
        else:
            reused_reads+=1
        family_reads+=1
        return decode(observed[q],q) if kind=='cached' else observed[q]
    def apply_axis(q):
        nonlocal cross_family_shared_axes,tested_hypotheses
        r=get_r(q)
        families={h[0] for h in survivors}
        if len(families)>1:cross_family_shared_axes+=1
        tested_hypotheses+=len(survivors)
        eliminated={h for h in survivors if not allowed(h,q,r)}
        survivors.difference_update(eliminated)
        # One residue is applied across both hypothesis families.
        return r,eliminated
    for q in BASE_AXES:
        r, elim=apply_axis(q)
    initial_survivors=len(survivors)
    for step in range(BUDGET):
        if not survivors:break
        q=select(survivors,set(observed),policy,n%(2**32)+SEED)
        forecast=score(survivors,q)
        before=dict(Counter(h[0] for h in survivors))
        r,elim=apply_axis(q)
        after=dict(Counter(h[0] for h in survivors))
        verified_eliminations.append({'axis':q,'predicted_eliminations_uniform_residue':round(forecast,8),
                    'actual_eliminations':len(elim), 'removed_power':before.get('P',0)-after.get('P',0),
                    'removed_gap':before.get('D',0)-after.get('D',0)})
        new_observations.append(q)
    power_surv=sum(h[0]=='P' for h in survivors)
    gap_surv=sum(h[0]=='D' for h in survivors)
    return {'survivors':sorted(f'{f}{k}' for f,k in survivors),'power_survivors':power_surv,
       'gap_survivors':gap_surv,'total_survivors':len(survivors),'initial_survivors':initial_survivors,
       'selected_axes':new_observations,'forecast_trace':verified_eliminations,
       'unique_modulo_computations':mod_calls,'ledger_entries':len(observed),
       'family_reuses_the_same_observed_residue':family_reads,
       'cached_address_hits':reused_reads,'cross_family_shared_axes':cross_family_shared_axes,
       'tested_hypotheses':tested_hypotheses}

def case_corpora():
    rng=random.Random(SEED)
    sets={}
    sets['random_128bit']=[rng.randrange(1<<127,1<<128) for _ in range(200)]
    sets['bounded_2_2000']=list(range(2,2001))
    nums=[]; witnesses=[]
    for i in range(80):
        d=GAPS[i%len(GAPS)]
        u=rng.randrange(1<<62,1<<63)
        nums.append(u*(u+d))
        witnesses.append(('D',d))
    sets['gap_constructed_128bit']=nums
    positive={'gap_constructed_128bit':witnesses}
    # Exact generation-family truth sets are oracle-only, never used by Select.
    bounded_truth={h:set() for h in HYPOTHESES}
    for p in POWER_EXPONENTS:
        a=2
        while a**p<=2000:
            bounded_truth[('P',p)].add(a**p)
            a+=1
    for d in GAPS:
        u=2
        while u*(u+d)<=2000:
            bounded_truth[('D',d)].add(u*(u+d))
            u+=1
    positive['bounded_2_2000']=[tuple(h for h in HYPOTHESES if n in bounded_truth[h]) for n in sets['bounded_2_2000']]
    nums=[];witnesses=[]
    for i in range(80):
        p=POWER_EXPONENTS[i%len(POWER_EXPONENTS)]
        approx=max(3,128//p)
        a=rng.randrange(1<<(approx-1),1<<approx)
        nums.append(a**p)
        witnesses.append(('P',p))
    sets['power_constructed']=nums
    positive['power_constructed']=witnesses
    # Deliberately makes ALL observed prime-power tests pass (N=1 mod q);
    # constrained gap hypotheses may fail at held axes.
    modulus=math.prod(primes_upto(251)[1:]) # all odd primes through 251
    sets['modular_alias_adversarial']=[1+modulus*rng.randrange(1<<16,1<<17) for _ in range(15)]
    return sets,positive

def self_test():
    for q in (*BASE_AXES,*NEW_AXES):
        for r in range(q):
            assert decode(address(r,q),q)==r
        for h in HYPOTHESES:
            allowed_count=sum(allowed(h,q,r) for r in range(q))
            expected=q*(1-predicted_rejection(h,q))
            assert abs(allowed_count-expected)<1e-8,(h,q,allowed_count,expected)
    # Known witness guarantee for our constrained positive families.
    for p in POWER_EXPONENTS:
        for a in (2,3,27):
            n=a**p
            for q in (*BASE_AXES,*NEW_AXES):assert allowed(('P',p),q,n%q)
    for d in GAPS:
        for u in (2,17,1234):
            n=u*(u+d)
            for q in (*BASE_AXES,*NEW_AXES):assert allowed(('D',d),q,n%q)

def run_all():
    start=time.perf_counter()
    self_test()
    corpora,positive=case_corpora()
    out={'metadata':{'seed':SEED,'hypotheses':[f'{f}{k}' for f,k in HYPOTHESES],
           'held_prime_axes':BASE_AXES,'new_axis_candidates':NEW_AXES,'new_axis_budget':BUDGET,
           'select_requires_unseen_residues':False,'generic_unconstrained_uv_refutable':False},'corpora':{}}
    for name,nums in corpora.items():
        comparisons=[]
        for policy in ('greedy','ascending','random'):
            t=time.perf_counter()
            runs=[run_one(n,policy,'cached') for n in nums]
            first_elapsed_ms=(time.perf_counter()-t)*1000
            repeats=[first_elapsed_ms]
            for _ in range(4):
                t2=time.perf_counter()
                for n in nums:run_one(n,policy,'cached')
                repeats.append((time.perf_counter()-t2)*1000)
            errors=[]
            for idx,n in enumerate(nums):
                direct=run_one(n,policy,'direct')
                for k in ('survivors','selected_axes','total_survivors','initial_survivors'):
                    if runs[idx][k]!=direct[k]:errors.append({'index':idx,'field':k})
                if name in positive:
                    witnesses=(positive[name][idx] if name=='bounded_2_2000' else [positive[name][idx]])
                    for f,k in witnesses:
                        if f'{f}{k}' not in runs[idx]['survivors']:
                            errors.append({'index':idx,'lost_true_hypothesis':f'{f}{k}'})
            assert not errors,(policy,name,errors[:3])
            actual=[w['actual_eliminations'] for r in runs for w in r['forecast_trace']]
            predicted=[w['predicted_eliminations_uniform_residue'] for r in runs for w in r['forecast_trace']]
            summary={'case_count':len(nums),'mean_held_survivors':round(statistics.mean(r['initial_survivors'] for r in runs),4),
              'mean_after_survivors':round(statistics.mean(r['total_survivors'] for r in runs),4),
              'mean_new_axes':round(statistics.mean(len(r['selected_axes']) for r in runs),4),
              'mean_power_survivors':round(statistics.mean(r['power_survivors'] for r in runs),4),
              'mean_gap_survivors':round(statistics.mean(r['gap_survivors'] for r in runs),4),
              'total_actual_eliminations':sum(actual),
              'total_predicted_eliminations':round(sum(predicted),3),
              'residue_computations':sum(r['unique_modulo_computations'] for r in runs),
              'ledger_entries':sum(r['ledger_entries'] for r in runs),
              'hypothesis_tests_from_shared_residues':sum(r['tested_hypotheses'] for r in runs),
              'cross_family_shared_axis_events':sum(r['cross_family_shared_axes'] for r in runs),
              'median_execution_ms':round(statistics.median(repeats),3),
              'matched_direct_errors':len(errors),
              'positive_hypothesis_losses':0,
              'first_three_selected_axes': [r['selected_axes'] for r in runs[:3]]}
            comparisons.append((policy,summary))
        out['corpora'][name]={k:v for k,v in comparisons}
    out['spot_cases']={str(n):{p:run_one(n,p) for p in ('greedy','ascending')} for n in [17,49,1517,1511,2047,100160063]}
    out['elapsed_ms']=round((time.perf_counter()-start)*1000,3)
    # Deterministic evidence excludes timings and examples of actual targets to reduce size.
    canonical={'metadata':out['metadata'],'corpora':{k:{pol:{x:v for x,v in stats.items() if x!='median_execution_ms'} for pol,stats in policies.items()} for k,policies in out['corpora'].items()}}
    root=Path(__file__).resolve().parent
    (root/'AA_layer2_shared_observation_results_20261130.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    det=json.dumps(canonical,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    (root/'AA_layer2_shared_observation_deterministic_20261130.json').write_text(det)
    digest=hashlib.sha256(det.encode()).hexdigest()
    print('deterministic_sha256',digest)
    for c,x in out['corpora'].items():
        print('corpus',c)
        for policy,s in x.items():
            print(' ',policy,'held',s['mean_held_survivors'],'after',s['mean_after_survivors'],
                  'axes',s['mean_new_axes'],'observed_elim',s['total_actual_eliminations'],
                  'predicted',s['total_predicted_eliminations'],'ms',s['median_execution_ms'])
    print('all matched direct; no positive constrained generation hypothesis lost')
    return out

if __name__=='__main__':run_all()
