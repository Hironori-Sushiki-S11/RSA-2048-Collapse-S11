#!/usr/bin/env python3
# Derived from PR #7 two-layer audit; full upstream functions retained.
"""AA task-relative completion audit: finite-address identification versus
certified multiplicative structure.

The audit takes only N and the currently held finite axes. It never asks for
factors, scans divisors of N, or uses primality oracle in the decision path.

Important: gcd(N, M) is a standard arithmetic function of the current address
residue and M, not a novel AA observable or a factorization method. Coverage
by LCM is merely a sufficient condition, not an efficient primality procedure.
"""
from __future__ import annotations
import json
import math
import pathlib
from collections import Counter
from hashlib import sha256
from typing import Iterable

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'AA_two_layer_observation_results_20261130.json'


def lcm_axes(axes: Iterable[int]) -> int:
    value = 1
    for b in axes:
        assert b >= 2
        value = math.lcm(value, b)
    return value


def address_residue(n: int, M: int) -> int:
    # Exact representation of the current AA (distance,direction) component
    # at the LCM of all selected axes.
    return (n - 1) % M


def covered_integer_horizon(M: int) -> int:
    """largest T for which all 2<=k<=T divide M.

    This suffices for complete prime coverage up to T but is not necessary.
    If T >= floor(sqrt(N)), gcd(N,M)=1 certifies N prime.
    """
    t = 1
    while M % (t + 1) == 0:
        t += 1
    return t


def audit_one(n: int, axes: tuple[int, ...], M: int | None = None) -> dict:
    assert n >= 2
    if M is None:
        M = lcm_axes(axes)
    r = address_residue(n, M)
    g = math.gcd(n, M)
    # This is *deducible* from the current residue, not an extra observation.
    assert math.gcd((r + 1) % M, M) == g
    horizon = covered_integer_horizon(M)
    root = math.isqrt(n)
    if 1 < g < n:
        status = 'COMPOSITE_CERTIFIED'
        witness = str(g)
    elif g == 1 and horizon >= root:
        status = 'PRIME_CERTIFIED_BY_FINITE_COVERAGE'
        witness = None
    else:
        status = 'UNRESOLVED_GENERATIVE_STRUCTURE'
        witness = None
    return {
        'N': str(n), 'N_bits':n.bit_length(),
        'M_bits': M.bit_length(), 'coverage_horizon': horizon,
        'isqrt_N': root, 'gcd_N_M': str(g), 'status': status,
        'witness_nontrivial_divisor': witness,
        'status_proven_without_factoring': True,
        'address_residue_r': str(r),
        'gcd_is_function_of_existing_address': True,
    }



def reconstruct_address_from_components(n: int, axes: tuple[int, ...]) -> tuple[int,int]:
    """Decode each AA distance/direction component, then combine using generalized CRT.

    This deliberately DOES NOT read n mod M directly.  It exercises the
    existing AA coordinate definition independently of the direct-residue
    AA-removed control.  n is only used to generate the observed components.
    """
    a=0; m=1
    for b in axes:
        r=(n-1)%b
        D=min(r,b-1-r)
        direction=0 if 2*r<=b-1 else 1
        decoded=D if direction==0 else b-1-D
        assert decoded==r
        g=math.gcd(m,b)
        assert (decoded-a)%g==0
        step=b//g
        t=(((decoded-a)//g)*pow(m//g,-1,step))%step if step>1 else 0
        a=(a+m*t)%(m*step)
        m*=step
    return a,m


def matched_AA_vs_residue_audit():
    """Same objects / same M / same generation-structure decision.

    No speed advantage claim; sole purpose is to show signal is not AA-specific.
    """
    cases=0; mismatches=[]
    for axes,values in [
        ((2,3),[7,25,47,49]),
        (tuple(range(2,41)),range(2,20001)),
        (tuple(range(2,513)),[(1<<1279)-1,construct_alias()[1],100160063]),
    ]:
        M=lcm_axes(axes)
        for n in values:
            aa_r,aa_M=reconstruct_address_from_components(n,axes)
            control_r=(n-1)%M
            assert aa_M==M
            z=audit_one(n,axes,M)
            aa_g=math.gcd((aa_r+1)%M,M)
            bare_g=math.gcd((control_r+1)%M,M)
            if aa_r!=control_r or aa_g!=bare_g or str(aa_g)!=z['gcd_N_M']:
                mismatches.append(str(n))
            cases+=1
    assert not mismatches
    return {'same_input_decision_comparisons':cases,
            'AA_component_decoding':'distance + direction followed by generalized CRT',
            'AA_removed_control':'direct original integer modulo same LCM',
            'mismatches':len(mismatches),
            'specific_improvement_due_to_AA':False}


def corpus_audit(label: str, numbers: list[int], axes: tuple[int, ...]) -> dict:
    M = lcm_axes(axes)
    cc = Counter(address_residue(n,M) for n in numbers)
    phi = sum(k*(k-1)//2 for k in cc.values())
    members = [audit_one(n, axes, M) for n in numbers]
    return {'name': label, 'axes_count':len(axes), 'axis_first':axes[0], 'axis_last':axes[-1],
            'M_bits': M.bit_length(), 'corpus_count':len(numbers),
            'identity_collision_phi':phi, 'identity_complete':phi==0,
            'generative_all_certified':all(m['status']!='UNRESOLVED_GENERATIVE_STRUCTURE' for m in members),
            'members':members}


def construct_alias() -> tuple[int,int,int,int]:
    P=(1<<1279)-1  # historically known Mersenne prime; external fact, NOT re-proven
    M=lcm_axes(range(2,513))
    s=521 # diagnostic fixture only; never passed to audit_one, never auto-selected
    k=(P*pow(M,-1,s))%s
    if k==0:k=s
    C=P-k*M
    assert C>s and C%s==0 and (C-P)%M==0
    assert P.bit_length()==C.bit_length()
    return P,C,M,s


def demo() -> dict:
    samples = [
       corpus_audit('identity_done_but_generative_unresolved', [47,49], (2,3)),
       corpus_audit('identity_done_but_window_M_larger_than_N', [47,49], (128,)),
       corpus_audit('same_address_prime_composite_pair', [7,25], (2,3)),
       corpus_audit('identity_done_for_pair_but_structure_partial', [7,25], (2,3,4)),
       corpus_audit('1511_1517_at_coverage_30', [1511,1517], tuple(range(2,31))),
       corpus_audit('1511_1517_at_coverage_40', [1511,1517], tuple(range(2,41))),
       corpus_audit('221_223_at_coverage_15', [221,223], tuple(range(2,16))),
       corpus_audit('large_semiprime_at_coverage_512', [100160063], tuple(range(2,513))),
    ]
    P,C,M,s=construct_alias()
    axes512=tuple(range(2,513))
    a=audit_one(P,axes512,M)
    c=audit_one(C,axes512,M)
    assert a['address_residue_r']==c['address_residue_r']
    assert a['status']==c['status']=='UNRESOLVED_GENERATIVE_STRUCTURE'
    # This is a planted post-hoc *control*, not autonomous Select.
    axes_expanded=axes512+(s,)
    ce=audit_one(C,axes_expanded)
    pe=audit_one(P,axes_expanded)
    assert ce['status']=='COMPOSITE_CERTIFIED' and int(ce['gcd_N_M'])%s==0
    assert pe['status']=='UNRESOLVED_GENERATIVE_STRUCTURE'
    alias={'fixture':'historically known prime P and deliberately constructed composite C',
        'P_digits':len(str(P)), 'C_digits':len(str(C)),
        'M_bits':M.bit_length(), 'construction_k':(P-C)//M,
        'P_mod_521':P%s, 'C_mod_521':C%s,
        'same_address_for_every_axis_2_through_512':True,
        'audit_2_to_512':{'P':a, 'C':c},
        'audit_after_posthoc_axis_521':{'P':pe,'C':ce},
        'posthoc_521_is_NOT_factor_blind_axis_selection':True,
        'external_ground_truth':'P is historically certified prime (Mersenne 2^1279-1); C has planted divisor 521',
    }
    # A primary-audit theorem test (counterchecks against independent oracle).
    # The oracle is called ONLY here, outside the audit function. No oracle
    # information enters status, window creation, Select or observed features.
    import sympy
    checked=0; false_certificates=[]; count_status=Counter()
    B=40; aa=tuple(range(2,B+1)); MM=lcm_axes(aa)
    for n in range(2,20001):
        z=audit_one(n,aa,MM)
        st=z['status']; count_status[st]+=1
        if st=='UNRESOLVED_GENERATIVE_STRUCTURE':
            continue
        independent=bool(sympy.isprime(n))
        verified=(independent if st=='PRIME_CERTIFIED_BY_FINITE_COVERAGE' else not independent)
        if not verified: false_certificates.append(str(n))
        checked+=1
    assert not false_certificates
    # State assertions that document task separation explicitly.
    assert samples[0]['identity_complete'] and not samples[0]['generative_all_certified']
    assert samples[1]['M_bits']>(49).bit_length() and not samples[1]['generative_all_certified']
    assert samples[2]['identity_collision_phi']==1
    assert samples[3]['identity_complete'] and not samples[3]['generative_all_certified']
    pair30=samples[4]['members']; pair40=samples[5]['members']
    assert all(v['status']=='UNRESOLVED_GENERATIVE_STRUCTURE' for v in pair30)
    assert pair40[0]['status']=='PRIME_CERTIFIED_BY_FINITE_COVERAGE'
    assert pair40[1]['status']=='COMPOSITE_CERTIFIED'
    matched=matched_AA_vs_residue_audit()
    result={
      'matched_controls': matched,
      'experiment':'Task-relative AA two-layer completion gate',
      'date':'2026-11-30',
      'research_scope':'Identity completion versus independent certificate for multiplicative status',
      'original_address_axiom':'A_B(x)=A_B(y) iff lcm(B) divides x-y',
      'new_mathematical_lemmas':[
          'gcd(N,M) = gcd(N mod M,M) so the GCD signal is already implicit in the present Address',
          'If 1<gcd(N,M)<N, a nontrivial divisor is certified without knowing factor before the GCD',
          'If gcd(N,M)=1 and every integer 2..floor(sqrt(N)) divides M, N is prime',
          'If neither certificate is present, identity collision-free does not license a compositeness/primality verdict',
          'A large numerical M alone does not guarantee factor-prime coverage: N=49,M=128 is a counterexample'
      ],
      'case_studies': samples,
      'alias_adversary':alias,
      'independent_oracle_validation':{'source':'sympy.isprime used ONLY after audit for validation',
          'range':'2..20000','precompute_axes':'2..40',
          'certified_count':checked,'false_certificates':false_certificates,
          'status_counts':dict(count_status)},
      'evaluation':{'independent_generating_observable_discovered':False,
          'new_automatically_chosen_axis_from_unknown_factor_structure':False,
          'second_layer_missing_certificate_status_implemented':True,
          'claim_of_new_primality_algorithm':False,
          'suggested_next_stage':'publication and external review; require independently-derived non-periodic generative observable before reopening'},
    }
    return result



# --- Separate second-layer observation extension (2026-11-30) --------------
# This observer is a CLASSICAL exact perfect-power witness, not a novel
# AA-only operation. It is triggered by the unresolved task-relative state.
# Original integer N is retained; hidden factors or labels are NOT input.

def power_witness(n):
    if n<4: return None
    root=math.isqrt(n)
    if root*root==n: return (root,2)
    for e in range(3,n.bit_length(),2):
        # A non-square power has at least one odd prime exponent.
        if any(e%d==0 for d in range(3,math.isqrt(e)+1,2)):continue
        lo,hi=1,1<<((n.bit_length()+e-1)//e)
        while lo+1<hi:
            mid=(lo+hi)//2
            if mid**e<=n:lo=mid
            else:hi=mid
        if lo>1 and lo**e==n:return (lo,e)
    return None


def extension_scan(axes):
    import sympy  # validation oracle ONLY, used after the observer decision
    M=lcm_axes(axes)
    base=Counter()
    enhanced=Counter()
    witnesses=[]
    mismatches=0
    incorrect=0
    for n in range(2,20001):
        old=audit_one(n,axes,M)['status']
        new=old
        witness=None
        if old=='UNRESOLVED_GENERATIVE_STRUCTURE':
            witness=power_witness(n)
            if witness:
                assert witness[0]>=2 and witness[1]>=2
                assert witness[0]**witness[1]==n
                new='COMPOSITE_CERTIFIED'
                witnesses.append((n,witness[0],witness[1]))
        base[old]+=1
        enhanced[new]+=1
        aa_r,aa_M=reconstruct_address_from_components(n,axes)
        if aa_M!=M or aa_r!=(n-1)%M or math.gcd((aa_r+1)%M,M)!=math.gcd(n,M):
            mismatches+=1
        truth=bool(sympy.isprime(n))
        if (new=='COMPOSITE_CERTIFIED' and truth) or (
            new=='PRIME_CERTIFIED_BY_FINITE_COVERAGE' and not truth):
            incorrect+=1
    assert not mismatches and not incorrect
    return {
      'axes':list(axes),'inputs':19999,
      'existing_gate':dict(base),'power_observer_added':dict(enhanced),
      'new_composite_witnesses':len(witnesses),
      'new_square_witnesses':sum(e==2 for _,a,e in witnesses),
      'new_odd_exponent_witnesses':sum(e!=2 for _,a,e in witnesses),
      'witness_samples':[{'N':n,'base':a,'exponent':e} for n,a,e in witnesses[:10]],
      'AA_decoded_vs_direct_residue_mismatches':mismatches,
      'false_certificates_by_validation_oracle':incorrect
    }


def extension_verify_power():
    import random
    import sympy # VALIDATION ONLY
    rng=random.Random(20261130)
    xs=list(range(2,20001))
    xs.extend(rng.randrange(10**8,10**12) for _ in range(100))
    for _ in range(100):
        a=rng.randint(2,1<<15)
        e=rng.choice((2,3,4,5,7,11,13))
        n=a**e
        xs.extend((n,n+1))
    errs=[]
    for n in xs:
        w=power_witness(n)
        ground=sympy.perfect_power(n)
        if (w is not None)!=(ground is not False):
            errs.append(str(n))
        if w and w[0]**w[1]!=n:
            errs.append('incorrect witness '+str(n))
    assert not errs
    return {'count':len(xs),'seed':20261130,'mismatches':0}


def second_layer_extension_main():
    # Certified alias demonstrates the new observer is not a function of
    # the FIXED Address's modular information.
    assert address_residue(7,6)==address_residue(25,6)
    assert power_witness(7) is None and power_witness(25)==(5,2)
    # First layer Phi=0 already for 47,49 but old layer two cannot certify 49.
    assert corpus_audit('test',[47,49],(2,3))['identity_complete']
    assert audit_one(49,(2,3))['status']=='UNRESOLVED_GENERATIVE_STRUCTURE'
    assert power_witness(49)==(7,2)
    assert power_witness(1000003**2)==(1000003,2)
    assert power_witness(1000003**3)==(1000003,3)
    result={
      'title':'AA second-layer known perfect-power observation',
      'date':'2026-11-30',
      'evidence_class':'Known exact integer power test connected to a task-relative unresolved gate',
      'not_a_new_AA_exclusive_observable':True,
      'autonomous_discovery_of_unknown_observer':False,
      'mixed_semiprimes_not_solved':True,
      'axes_2_to_40':extension_scan(tuple(range(2,41))),
      'axes_128_only':extension_scan((128,)),
      'independent_power_validation':extension_verify_power()
    }
    assert result['axes_2_to_40']['new_composite_witnesses']==37
    assert result['axes_128_only']['new_composite_witnesses']==91
    assert result['independent_power_validation']['count']==20299
    target=ROOT/'AA_layer2_power_extension_results_20261130.json'
    target.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print('AA_LAYER2_OBSERVATION_PASS',37,91,'oracle',20299)
    print('RESULT_JSON',target)


if __name__=='__main__':second_layer_extension_main()
