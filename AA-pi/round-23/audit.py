"""Recompute statistics from saved trials and inspect the decisions."""
import csv, json
from statistics import median
from pathlib import Path
p=Path(__file__).parent
data=json.loads((p/'results.json').read_text())['tasks']
def load(n):
    with (p/n).open() as f:
        return list(csv.DictReader(f))
times,trace=load('times.csv'),load('trace.csv')
assert len(times)==775
for name,d in data.items():
    samples={m:[] for m in d['modes']}
    for i in range(31):
        rows=[r for r in times if r['task']==name and int(r['trial'])==i]
        assert sorted(int(r['position']) for r in rows)==list(range(5))
        assert {r['mode'] for r in rows}==set(samples)
        for r in rows:
            samples[r['mode']].append(int(r['ns']))
    for m,s in samples.items():
        ratios=[x/y for x,y in zip(samples['adaptive'],s)]
        a=d['modes'][m]
        assert median(s)/1e6==a['ms'] and median(ratios)==a['adaptive_ratio']
        assert sum(r<1 for r in ratios)==a['wins']
    entries=offset=hits=switches=0
    mode='direct'
    for r in trace:
        if r['task']!=name: continue
        assert int(r['offset'])==offset and mode==r['policy']
        n=int(r['count'])
        offset+=n
        entries+=int(r['added'])
        hits+=int(r['hits'])
        assert int(r['entries'])==entries
        nxt=mode
        if offset<d['inputs']:
            nxt='answers' if 2*int(r['distinct'])<=n else 'multi' if 2*int(r['multiple'])>=n else 'direct'
        assert r['next']==nxt
        switches+=nxt!=mode
        mode=nxt
    assert (entries,hits,switches,offset)==tuple(d[k] for k in ('added','hits','switches','inputs'))
    print(name,offset,entries,hits,switches,[(k,round(a['ms'],3),round(100*(1-a['adaptive_ratio']),1),a['wins'],a['kept_B']) for k,a in d['modes'].items()])
print('PASS',len(times),len(trace))
