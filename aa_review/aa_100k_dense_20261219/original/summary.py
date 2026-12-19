import json
for line in open('runs.jsonl'):
 a=json.loads(line)
 print(a['name'],a['n'],a['k'],a['results'][1]['initial'],[(r['mode'],r['unique'],r['pass'],r.get('axes',[])[a['k']:],round(r['seconds'],4),r.get('extra_probes')) for r in a['results']])
 if a['n']==100000 and a['k']==8:print(a['results'][-1]['history'][0])
