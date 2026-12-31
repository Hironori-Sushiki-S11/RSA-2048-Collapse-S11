"""Collision-to-observation Select prototype. Observed relations, not causal discovery or a general proof."""
import json
from fractions import Fraction as F
from hashlib import sha256
from aa_bg_sync_standalone import address_map, reconcile, valid

def identity(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def extract_relations(cells, incidents):
    """Generate relations from actual map signatures and incident data, not a hard-coded task sequence."""
    relations = []
    for incident in incidents:
        meta = incident['incident_meta']
        issue = meta['report_id']
        metric = incident['diff_address']['metric']
        if metric in ('points', 'intervals', 'cells'):
            kind = {'points':'point', 'intervals':'interval', 'cells':None}[metric]
            relevant = [c for c in cells if kind is None or c['kind'] == kind]
            relations.append({'incident':issue, 'observation':'recount:' + metric,
                              'relation':'metric-to-exact-map-cells', 'basis_count':len(relevant)})
        if metric == 'general-proof':
            relations.append({'incident':issue, 'observation':'proof-bridge:unbounded-domain',
                              'relation':'finite-evidence-vs-universal-claim',
                              'basis_count':0})
    return relations

def select_next(relations, completed):
    """Pick an uncovered observation by number of unresolved issue links; keep others pending."""
    unresolved = [r for r in relations if r['incident'] not in completed['incidents']]
    alternatives = sorted({r['observation'] for r in unresolved if r['observation'] not in completed['observations']})
    scores = {a:sum(r['observation']==a for r in unresolved) for a in alternatives}
    chosen = sorted(alternatives, key=lambda a:(-scores[a],a))[0] if alternatives else None
    return {'chosen':chosen,'pending':alternatives,'scores':scores}

def run():
    n=6; speeds=(1,9,10,11,12)
    cells=address_map(n,speeds)
    claims=[{'key':'cells','value':170}, {'key':'points','value':8},
            {'key':'intervals','value':4}, {'key':'points','value':9,'synthetic':True},
            {'key':'general-proof','value':True,'synthetic':True}]
    scope={'kind':'finite_sample','n_range':[4,7],'speed_bounds':[1,15],'count':9828}
    base=reconcile(cells,claims,scope)
    relations=extract_relations(cells,base['collisions'])
    held={'math_map_sha256':identity(cells),'original_claims_sha256':identity(claims),
          'general_proof':'open','records':base['collisions'],'relations':relations}
    completed={'incidents':set(),'observations':set()}
    history=[]
    # Do not drop pending work when the first observation is processed.
    choice=select_next(relations,completed)
    assert len(choice['pending'])==2
    while choice['chosen']:
        selected=choice['chosen']
        before=choice['pending'][:]
        if selected.startswith('recount:'):
            # Independent exact arithmetic: enumerate point coordinates rather than trust cached metrics.
            boundaries=sorted({F(0),F(1)}|{F(n*k+s,n*v) for v in speeds for k in range(v) for s in (1,n-1)})
            exact=sum(valid(n,speeds,t) for t in boundaries[:-1])
            assert exact == base['facts']['points'] == 8
            outcome='exact-recount-agrees-with-map; fabricated-9-claim-contradicted'
            completed['incidents'].add('REP-004')
        else:
            outcome='proof-bridge-still-unprovided; universal-status-kept-open'
            # This is a diagnostic observation, not resolution of the proof gap.
        completed['observations'].add(selected)
        next_choice=select_next(relations,completed)
        history.append({'selected':selected,'observed':outcome,'pending_before':before,
                        'pending_after':next_choice['pending'],
                        'general_proof':'open', 'completed_incidents':sorted(completed['incidents'])})
        choice=next_choice
    assert len(history)==2
    assert history[0]['pending_after']==[history[1]['selected']]
    assert held['general_proof']=='open'
    assert held['records'][0]['structural_cause']['established_cause'] is None
    assert held['records'][1]['structural_cause']['established_cause'] is None
    assert len(held['records'])==2 and len(held['relations'])==2
    unresolved=[r['incident_meta']['report_id'] for r in held['records'] if r['incident_meta']['report_id'] not in completed['incidents']]
    assert unresolved==['REP-005']
    return {'scope':'observed issue relation and scheduling only; NOT causal discovery, BG-Sync completion or general proof',
            'held':held,'select_history':history,'unresolved_incidents':unresolved,
            'deferred_research_tasks':['general proof for arbitrary runner count and speeds','independent execution provenance check','IKERU TABLE and second layer integration']}

if __name__=='__main__':
    result=run()
    with open('/mnt/data/aa_bg_sync_select_v01.json','w',encoding='utf-8') as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps({'status':'PASS','relation_count':len(result['held']['relations']),
        'selected':[e['selected'] for e in result['select_history']],
        'unresolved_incidents':result['unresolved_incidents'],
        'general_proof':result['held']['general_proof']},ensure_ascii=False,sort_keys=True))
