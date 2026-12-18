import json,statistics as s
rows=json.load(open("results.json"))['rows']
assert len(rows)==180
print("failed",sum(r['unique']!=r['n'] or r['mismatch']>0 for r in rows))
for k in dict.fromkeys(r['kind'] for r in rows):
 for n in (24,240,2400):
  for m in ['asc','desc','adaptive']:
   a=[r for r in rows if (r['kind'],r['n'],r['mode'])==(k,n,m)]
   print(k,n,m,*(round(s.median([len(r[f]) if f=='added' else r[f] for r in a]),3) for f in ('initial_unique','added','calls','total_ms','peak_bytes')))
