#!/usr/bin/env python3
"""AA non-destructive finite corpus update test: identity and semantic certificates separated.

Built-in-only, deterministic, 8 finite bit-length stages.  The input stream is
*adversarially chosen from the current retained-axis LCM*; NOT an unbiased
benchmark or proof of novel observer discovery. Only exact pair differences
are used for collision-axis Select (same known AA first-layer law).
"""
import hashlib
import json
import math
import random
from pathlib import Path
from time import perf_counter

SEED=20261202
BITS=(1024,2048,4096,8192,16384,32768,65536,131072)
BASE_AXES=tuple(range(2,513))


def sieve(n):
    a=bytearray(b'\x01')*(n+1)
    a[:2]=b'\x00\x00'
    for p in range(2,math.isqrt(n)+1):
        if a[p]:
            a[p*p:n+1:p]=b'\x00'*((n-p*p)//p+1)
    return tuple(i for i in range(2,n+1) if a[i])

CANDIDATES=tuple(p for p in sieve(3001) if p>512)

def addr(n,q):
    r=n%q
    return (min(r,q-1-r), int(r>q-1-r))

def decode(pair,q):
    d,v=pair
    return q-1-d if v else d

def diff_collision_pairs(numbers, axes):
    groups={}
    L=math.lcm(*axes)
    for i,n in enumerate(numbers):
        groups.setdefault(n%L, []).append(i)
    return [(i,j) for group in groups.values() for pos,i in enumerate(group) for j in group[pos+1:]]

def best_axis(numbers,collisions,axes):
    """No target factor/truth labels or unobserved N mod q enter Select.

    Uses concrete *pair differences* to rank candidate q by guaranteed
    separation of currently colliding finite pairs, with smallest-axis tie.
    """
    diffs=[abs(numbers[j]-numbers[i]) for i,j in collisions]
    assert diffs and all(d>0 for d in diffs)
    candidates=(p for p in CANDIDATES if p not in axes)
    q=min(candidates,key=lambda p:(-sum(d%p != 0 for d in diffs),p))
    gain=sum(d%q != 0 for d in diffs)
    return q,gain


def generate_adversarial_batch(bits,L,axes,iteration):
    """Selection method is fully known to adversarial input CONSTRUCTOR.

    Each 6-item group has pairwise congruent values mod retained L; group
    labels are evaluation provenance, never given to selector.
    """
    unused=[p for p in CANDIDATES if p not in axes]
    p1,p2,p3=unused[:3]
    ks=(0,1,p1,p2,p1*p2,p1*p2*p3)
    rng=random.Random(SEED+bits*37)
    base=(5 << (bits-3)) + rng.getrandbits(bits-6)
    assert base.bit_length()==bits
    bases=[base, base+(1 << (bits-5))]
    nums=[b+L*k for b in bases for k in ks]
    assert len(nums)==len(set(nums))==12
    assert all(x.bit_length()==bits for x in nums)
    # All intended within-group collisions have the retained base Address.
    assert all((nums[j*6+i]-nums[j*6])%L==0 for j in range(2) for i in range(6))
    return nums, {'construction_factors': [p1,p2,p3], 'group_size':6,
                  'group_count':2, 'does_select_see_group_labels':False}


def is_D4(n):
    w=math.isqrt(n+4)
    return w>=4 and w*w==n+4


def main():
    t0=perf_counter()
    ledger=[]
    nums=[]
    axes=list(BASE_AXES)
    observations=[]
    mod_count=0
    fresh_recompute_mods=0
    selected=[]
    stages=[]
    for stage,bits in enumerate(BITS):
        retained_L=math.lcm(*axes)
        batch,provenance=generate_adversarial_batch(bits,retained_L,axes,stage)
        previously_distinct={(i,j) for i in range(len(nums)) for j in range(i+1,len(nums))
                            if any(observations[i][str(a)]!=observations[j][str(a)] for a in axes)}
        # Append observations on the currently saved axes, without modifying past observations.
        existing_digests=[hashlib.sha256(json.dumps(obs,sort_keys=True).encode()).hexdigest() for obs in observations]
        for n in batch:
            record={str(q):addr(n,q) for q in axes}
            assert all(decode(record[str(q)],q)==n%q for q in axes)
            nums.append(n)
            observations.append(record)
            mod_count+=len(axes)
        for i,digest in enumerate(existing_digests):
            assert hashlib.sha256(json.dumps(observations[i],sort_keys=True).encode()).hexdigest()==digest
        initial=diff_collision_pairs(nums,axes)
        stage_new=[]
        expanded=0
        while True:
            collisions=diff_collision_pairs(nums,axes)
            if not collisions:break
            assert expanded<8, (bits,'unexpected stalled EXPAND')
            q,gain=best_axis(nums,collisions,set(axes))
            assert gain>0
            before={tuple(pair) for pair in collisions}
            # Add one axis observation for all retained numbers, preserve old records.
            for i,n in enumerate(nums):
                old=dict(observations[i])
                observations[i][str(q)]=addr(n,q)
                assert all(observations[i][z]==v for z,v in old.items())
                mod_count+=1
            axes.append(q)
            selected.append(q)
            stage_new.append(q)
            expanded+=1
            after={tuple(pair) for pair in diff_collision_pairs(nums,axes)}
            assert after.issubset(before)
            assert len(before)-len(after)==gain
            assert all(any(observations[i][str(z)]!=observations[j][str(z)] for z in axes)
                       for i,j in previously_distinct)
        assert len(observations)==len(nums)
        # Recompute all observations for current finite cohort as baseline (not repeated selection).
        fresh_recompute_mods+=len(axes)*len(nums)
        assert all(all(addr(n,q)==observations[i][str(q)] for q in axes)
                   for i,n in enumerate(nums))
        assert len({tuple(observations[i][str(q)] for q in axes) for i in range(len(nums))})==len(nums)
        L=math.lcm(*axes)
        stages.append({'bits':bits,'cohort_size':len(nums),'new_items':len(batch),
                       'initial_colliding_pairs':len(initial),
                       'new_axes':stage_new, 'new_observations_per_axis':len(nums),
                       'remaining_collision_pairs':0,
                       'LCM_bit_length':L.bit_length(),
                       'unchanged_old_address_records':len(existing_digests),
                       'previous_distinctions_preserved':len(previously_distinct),
                       'adversarial_construction':provenance})

    L=math.lcm(*axes)
    alias_examples=[]
    for bits in BITS:
        a=3 << (bits//2-2)
        positive=a*(a+4)
        negative=positive+L
        assert positive.bit_length()==negative.bit_length()==bits
        assert positive%L==negative%L
        assert is_D4(positive)
        assert not is_D4(negative)
        # NO factoring of the negative target. Refutation by exact non-square root.
        k=math.isqrt(negative+4)
        assert k*k<negative+4<(k+1)*(k+1)
        alias_examples.append({'bits':bits,'same_complete_finite_A':True,
                              'same_bit_length':True,'true_D4':True,'false_D4':True,
                              'D4_label_leaked_to_axis_Select':False,
                              'positive_and_negative_difference_bits':L.bit_length(),
                              'original_integer_values_available':True})
    assert len(selected)==len(set(selected))
    assert all(stage['new_axes'] for stage in stages)
    record={'version':'1.0','seed':SEED,'initial_axes':'2..512','bits':BITS,
            'candidate_prime_axes':'prime q in 513..3001',
            'adversarial_stream_depends_on_current_axis_state':True,
            'first_layer_select_rule':'maximize count of currently colliding exact differences not divisible by q, then smallest q',
            'does_select_use_truth_labels_or_factors':False,
            'initial_LCM_bits':math.lcm(*BASE_AXES).bit_length(),
            'final_LCM_bits':L.bit_length(),
            'final_axis_count':len(axes),'selected_new_axes':selected,
            'total_integer_inputs':len(nums),
            'incremental_modulo_computations':mod_count,
            'full_replay_modulo_computations':fresh_recompute_mods,
            'all_stages_collision_free':True,
            'all_prior_address_components_preserved':True,
            'D4_semantic_alias_counterexamples':alias_examples,
            'D4_semantic_certifications_from_identity_only':0,
            'stages':stages}
    output=Path(__file__).resolve().parent/'AA_nondestructive_update_deterministic_20261202.json'
    data=json.dumps(record,indent=2,ensure_ascii=False,sort_keys=True)+'\n'
    output.write_text(data)
    print('deterministic_sha256:',hashlib.sha256(data.encode()).hexdigest())
    print('initial and final L bits', record['initial_LCM_bits'],record['final_LCM_bits'])
    print('total',len(nums),'axes',selected,'mods',mod_count,'full_replay_mods',fresh_recompute_mods)
    for row in stages:
        print('stage',row['bits'],'pairs',row['initial_colliding_pairs'], 'selected',row['new_axes'],'L_bits',row['LCM_bit_length'])
    print('semantic aliases',len(alias_examples),'elapsed_s',round(perf_counter()-t0,3))
    return record

if __name__=='__main__':main()
