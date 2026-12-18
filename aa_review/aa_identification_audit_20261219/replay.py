import json,bench,hashlib
v=json.load(open('results.json'))
for r in v['rows']:
    n=r['n']
    xs=bench.generate(r['kind'],n,v['seed']+10000*r['rep']+n)
    assert hashlib.sha256(repr(xs).encode()).hexdigest()==r['input_sha']
    u=bench.run(xs,r['mode'])
    assert all(r[a]==u[a] for a in ['initial_unique','added','unique','mismatch','calls','before_replay'])
print('matched',len(v['rows']))
