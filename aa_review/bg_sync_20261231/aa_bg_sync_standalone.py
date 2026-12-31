"""Finite evidence/claim collision bridge. Not AA's autonomous BG-Sync or a general proof."""
import json
from fractions import Fraction as F
from hashlib import sha256

def digest(x):
    return sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()

def valid(n, speeds, t):
    return all(min((v*t)%1,(-v*t)%1) >= F(1,n) for v in speeds)

def address_map(n, speeds):
    endpoints=sorted({F(0),F(1)}|{F(n*k+s,n*v) for v in speeds for k in range(v) for s in (1,n-1)})
    cells=[]
    for left,right in zip(endpoints,endpoints[1:]):
        for kind,t in (('point',left),('interval',(left+right)/2)):
            cells.append({'kind':kind,'left':str(left),'right':str(left if kind=='point' else right),'valid':valid(n,speeds,t)})
    return cells

def reconcile(cells,reports,scope):
    assert scope['kind']=='finite_sample'
    counts={'cells':len(cells),'points':sum(c['valid'] and c['kind']=='point' for c in cells),'intervals':sum(c['valid'] and c['kind']=='interval' for c in cells)}
    map_sha=digest(cells)
    history=[{'event':'initial','general_proof':'open','scope':scope}]
    incidents=[]
    for i,r in enumerate(reports,1):
        actual=counts.get(r['key'])
        if r['key']=='general-proof':
            verdict='INSUFFICIENT_EVIDENCE';category='SCOPE_OR_EVALUATION_SLIDE';action='REQUIRE_GENERAL_PROOF_BRIDGE'
        elif actual is None:
            verdict='INSUFFICIENT_EVIDENCE';category='PROVENANCE_GAP';action='REQUIRE_EVIDENCE'
        elif actual != r['value']:
            verdict='CONTRADICTION';category='ARITHMETIC_OR_BOUNDARY_ERROR';action='RECHECK_EXACT_RATIONAL'
        else:
            verdict='MATCH';category=None;action=None
        h={'report_id':f'REP-{i:03d}','report_sha256':digest(r),'map_sha256':map_sha,'verdict':verdict,'actual':actual,'general_proof':'open'}
        history.append(h)
        if verdict!='MATCH':
            hypotheses={'CONTRADICTION':['BOUNDARY_STRICTNESS_ERROR','DUPLICATE_COUNT','FLOAT_PRECISION_DRIFT'],'INSUFFICIENT_EVIDENCE':['FINITE_TO_INFINITE_LEAP','UNEXECUTED_CODE_CLAIMED']}[verdict]
            incidents.append({'incident_meta':h,'structural_cause':{'category':category,'established_cause':None,'hypotheses':hypotheses,'status':'NOT_TESTED','synthetic':r.get('synthetic',False)},'diff_address':{'metric':r['key'],'claimed':r['value'],'observed':actual,'verified_scope':scope,'missing_proof_bridge':'arbitrary n and speeds' if r['key']=='general-proof' else None},'feedback_action':{'action':action,'status':'pending'}})
    return {'schema_version':'0.2.0','facts':counts,'map_sha256':map_sha,'reports':reports,'history':history,'collisions':incidents,'general_proof':'open'}

def test():
    n=6;v=(1,9,10,11,12)
    cells=address_map(n,v)
    reports=[{'key':'cells','value':170},{'key':'points','value':8},{'key':'intervals','value':4},{'key':'points','value':9,'synthetic':True},{'key':'general-proof','value':True,'synthetic':True}]
    scope={'kind':'finite_sample','n_range':[4,7],'speed_bounds':[1,15],'count':9828}
    result=reconcile(cells,reports,scope)
    assert result['facts']=={'cells':170,'points':8,'intervals':4}
    assert [c['incident_meta']['verdict'] for c in result['collisions']]==['CONTRADICTION','INSUFFICIENT_EVIDENCE']
    assert all(c['structural_cause']['established_cause'] is None for c in result['collisions'])
    assert all(h['general_proof']=='open' for h in result['history'])
    assert not valid(n,v,F(11,72))
    # A larger finite domain still does not yield a general proof.
    assert reconcile(cells,[reports[-1]],{'kind':'finite_sample','count':10**15})['general_proof']=='open'
    return result

if __name__=='__main__':
    outcome=test()
    print(json.dumps({'status':'PASS','facts':outcome['facts'],'verdicts':[c['incident_meta']['verdict'] for c in outcome['collisions']],'general_proof':outcome['general_proof']},ensure_ascii=False,sort_keys=True))
