#!/usr/bin/env python3
"""Auditable one-way classical strong modular compositeness observer (AA layer 2).

The input is N and current finite axes. No factors, factor candidates, or
primality oracle are supplied to the decision process. 2 then 3 are fixed
human-chosen observation bases, NOT autonomous AA Select. The old observer is
an exact, frozen file copied from PR #8; first-layer AA results are unchanged.
"""
from __future__ import annotations
import json, math, random, time
from collections import Counter
from pathlib import Path
import AA_layer2_power_extension_20261130 as core

HERE=Path(__file__).resolve().parent

def strong_witness(n,a):
    """A witness certifies composite. A non-witness never certifies prime."""
    if n<5 or n%2==0 or not(2<=a<n): return None
    g=math.gcd(n,a)
    if 1<g<n:
        return {'kind':'base_gcd','a':a,'g':g}
    d=n-1
    s=0
    while d%2==0:
        s+=1;d//=2
    x=pow(a,d,n)
    seq=[x]
    if x==1 or x==n-1:return None
    for _ in range(s-1):
        x=x*x%n
        seq.append(x)
        if x==n-1:return None
    assert seq[0]!=1 and n-1 not in seq
    return {'kind':'strong_modular','a':a,'d':d,'s':s,'seq':seq}

def gate(n,g,T,bases,with_power):
    if 1<g<n:
        return 'COMPOSITE_CERTIFIED',{'kind':'existing_gcd','g':g},0
    if g==1 and T>=math.isqrt(n):
        return 'PRIME_CERTIFIED',{'kind':'complete_coverage','T':T},0
    if with_power:
        power=core.power_witness(n)
        if power:
            a,e=power
            assert a>=2 and e>=2 and a**e==n and a<n
            return 'COMPOSITE_CERTIFIED',{'kind':'perfect_power','a':a,'e':e},0
    used=0
    for a in bases:
        if a>=n or n<5 or n%2==0:continue
        used+=1
        witness=strong_witness(n,a)
        if witness:
            return 'COMPOSITE_CERTIFIED',witness,used
    return 'UNRESOLVED',None,used

def group(label,values,axes):
    import sympy   # oracle for validation only; after the decision
    M=core.lcm_axes(axes);T=core.covered_integer_horizon(M)
    counts={k:Counter() for k in ('old','power','strong2','strong23')}
    mismatch=0;incorrect=0;examples=[];probes=Counter()
    for n in values:
        direct_r=(n-1)%M
        direct_g=math.gcd((direct_r+1)%M,M)
        methods=(((),False,'old'),((),True,'power'),
                 ((2,),True,'strong2'),((2,3),True,'strong23'))
        decisions={}
        for bases,enable_power,k in methods:
            decisions[k]=gate(n,direct_g,T,bases,enable_power)
            counts[k][decisions[k][0]]+=1
        aa_r,aa_m=core.reconstruct_address_from_components(n,axes)
        if aa_m!=M or aa_r!=direct_r:
            mismatch+=1
        else:
            aa_g=math.gcd((aa_r+1)%M,M)
            for bases,enable_power,k in methods:
                if gate(n,aa_g,T,bases,enable_power)!=decisions[k]:
                    mismatch+=1
        truth=bool(sympy.isprime(n))
        for k,(status,_,_) in decisions.items():
            if (status=='PRIME_CERTIFIED' and not truth) or (status=='COMPOSITE_CERTIFIED' and truth):
                incorrect+=1
        probes[decisions['strong23'][2]]+=1
        if decisions['power'][0]=='UNRESOLVED' and decisions['strong23'][0]=='COMPOSITE_CERTIFIED' and len(examples)<15:
            examples.append({'N':str(n),'proof':decisions['strong23'][1]})
    return {'label':label,'cases':len(values),'axis_count':len(axes),'coverage_horizon':T,
            'outcomes':{k:dict(v) for k,v in counts.items()},
            'AA_vs_direct_comparisons':4*len(values),'AA_vs_direct_mismatches':mismatch,
            'false_certificates_over_four_methods':incorrect,
            'strong23_probes':dict(probes),'new_witness_examples':examples}

def sample_cases():
    examples=[]
    for n,axes in ((1517,tuple(range(2,31))),(1511,tuple(range(2,31))),
                   (2047,tuple(range(2,21))),(1517,(2,3)),(1511,(2,3))):
        M=core.lcm_axes(axes);T=core.covered_integer_horizon(M)
        old=gate(n,math.gcd(n,M),T,(),True)
        first=gate(n,math.gcd(n,M),T,(2,),True)
        second=gate(n,math.gcd(n,M),T,(2,3),True)
        examples.append({'N':str(n),'axes_count':len(axes),
                         'old':old[0],'base2':first[0],'base23':second[0],
                         'certificate':second[1]})
    assert examples[0]['old']=='UNRESOLVED'
    assert examples[0]['base2']=='COMPOSITE_CERTIFIED'
    assert examples[1]['base23']=='UNRESOLVED'
    assert examples[2]['base2']=='UNRESOLVED'
    assert examples[2]['base23']=='COMPOSITE_CERTIFIED'
    assert core.address_residue(1517,6)==core.address_residue(1511,6)
    return examples

def adversarial():
    import sympy # independent oracle, after observing witness
    rng=random.Random(20261130)
    cases=list(range(5,20001,2))
    cases += [rng.randrange(10**8,10**11)|1 for _ in range(1200)]
    cases += [int(sympy.nextprime(rng.randrange(10**10,10**12))) for _ in range(120)]
    cases += [2047,3277,4033,4681,8321,15841,561,1105,1729,1517,1511]
    witnesses=0;nonwitnesses=0;incorrect=0
    for n in cases:
        for a in (2,3,5,7):
            if a>=n:continue
            w=strong_witness(n,a)
            if w:
                witnesses+=1
                if sympy.isprime(n): incorrect+=1
                if w['kind']=='strong_modular':
                    x=pow(a,w['d'],n)
                    replay=[x]
                    for _ in range(w['s']-1):
                        x=x*x%n;replay.append(x)
                    if replay!=w['seq'] or replay[0]==1 or n-1 in replay:
                        incorrect+=1
            else:
                nonwitnesses+=1
    assert incorrect==0
    return {'odd_instances':len(cases),'checks':witnesses+nonwitnesses,
            'certified_composite_witnesses':witnesses,'nonwitnesses':nonwitnesses,
            'incorrect_certificates':incorrect}

def main():
    g1=group('integers_2_to_20000_axes_2_to_40',list(range(2,20001)),tuple(range(2,41)))
    g2=group('integers_2_to_20000_axes_2_and_3',list(range(2,20001)),(2,3))
    rng=random.Random(20261130)
    g3=group('seeded_1100_holdout_axes_2_to_40',
             sorted(set(rng.randrange(10**8,10**12) for _ in range(1100))),
             tuple(range(2,41)))
    tests=sample_cases()
    hard=adversarial()
    expected=(
      (g1,251,16517,3231),
      (g2,4,17736,2259),
      (g3,0,1061,39)
    )
    for item,p,c,u in expected:
        final=item['outcomes']['strong23']
        assert (final.get('PRIME_CERTIFIED',0),
                final.get('COMPOSITE_CERTIFIED',0),
                final.get('UNRESOLVED',0))==(p,c,u),(item['label'],final)
        assert item['AA_vs_direct_mismatches']==0
        assert item['false_certificates_over_four_methods']==0
    assert hard['incorrect_certificates']==0
    result={
      'source_baseline':'exact PR8 source copy, Git blob 11cf968c94eac72320a6a66b214b7323ddb2e7e4',
      'scope':'classical one-way compositeness certificate; no factor scan and no novel AA-native Select',
      'groups':[g1,g2,g3],
      'examples':tests,'adversarial':hard,
      'validated_without_prime_oracle_in_decision_path':True
    }
    path=HERE/'AA_layer2_modular_results_20261130.json'
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('LAYER2_MODULAR_WITNESS_PASS',len(result['groups']))
    for x in result['groups']:
        print(x['label'],x['outcomes']['strong23'],
              'AA_DIRECT_MISMATCHES',x['AA_vs_direct_mismatches'],
              'FALSE_CERTIFICATES',x['false_certificates_over_four_methods'])
    print('WITNESS_AUDIT',hard)
    print('RESULT_JSON',path.name)

if __name__=='__main__':main()
