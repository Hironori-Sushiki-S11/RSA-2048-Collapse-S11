import json
a=list(map(json.loads,open("runs.jsonl")))
assert len(a)==10
count=0
for case in a:
 u=case["results"][0]["unique"]
 for r in case["results"][1:]:
  assert r["pass"] and r["unique"]==u and r["broken"]==r["mismatch"]==0
  left=r["initial"]
  for s in r['history']:
   assert s['before']==left and s['after']<=left
   if r['mode']=='adaptive':
    assert min((z,q) for q,z in s['scores'])==(s['after'],s['selected'])
    count+=1
   left=s['after']
  assert left==r['final']==0
print("10 cases, 30 address runs, all checks passed, adaptive selections:",count)
