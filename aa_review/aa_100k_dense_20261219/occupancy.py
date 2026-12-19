"""Expected counts for fixed axes under iid uniform sampling. Post-hoc diagnostic."""
from math import comb,prod,exp,log1p,fsum
import json,pathlib
rows=[json.loads(x) for x in (pathlib.Path(__file__).parent/'original/runs.jsonl').read_text().splitlines()]
for k in (8,3):
 r=next(a for a in rows if a['name']=='decimal' and a['n']==100000 and a['k']==k)
 asc=next(s for s in r['results'] if s['mode']=='asc')
 for step in range(len(asc['axes'])-k+1):
  M=prod(asc['axes'][:k+step]);n=r['n']
  # n independent uniform values on 9*10^999 consecutive integers
  N=9*10**999
  q,t=divmod(N,M)
  expectation=comb(n,2)*(t*(q+1)**2+(M-t)*q*q)/(N*N)
  observed=asc['initial'] if not step else asc['history'][step-1]['after']
  no_collision=0 if n>M else exp(fsum(log1p(-i/M) for i in range(n)))
  print(k,step,M,observed,round(expectation,6),round(no_collision,6))
