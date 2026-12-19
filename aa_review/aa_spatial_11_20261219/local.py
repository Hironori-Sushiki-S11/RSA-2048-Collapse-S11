"""Post-hoc selective refinement. Counts new per-node bits on demand."""
import math,json,collections,hashlib
from pathlib import Path
if not __debug__:raise RuntimeError()
def calc(a,o):
 u=[(v/math.tau+o)%1 for v in a]
 q=[int(4*v) for v in u]
 b=4
 # Keep unwrapped sector differences: +3 across the cut means one negative turn correction.
 todo=set(range(12)); saved={}; bits=24; sizes=[]
 while todo:
  for i in sorted(todo):
   d=q[(i+1)%12]-q[i]
   if abs(d)*2==b:continue
   saved[i]=int(2*d < -b)-int(2*d > b)
   todo.remove(i)
  if not todo:break
  if b>=65536:raise ValueError('ambiguous')
  nodes=sorted(todo|{(i+1)%12 for i in todo})
  old=saved.copy()
  b*=2
  for i in nodes:
   q[i]=2*q[i]+(int(b*u[i])%2)
   assert q[i]==int(b*u[i])
  assert saved==old
  bits+=len(nodes);sizes.append(len(nodes))
 return sum(saved.values()),bits,12*(b.bit_length()-1),sizes
rows=[json.loads(x) for x in open("ring.jsonl")]
out={}
with open('selective.jsonl','w') as f:
 for col in (2,3):
  n=cost=full=peak=0
  for g,i,x,y,w,*_ in rows:
   a=x if col==2 else y
   t=round(sum(math.atan2(math.sin(v-u),math.cos(v-u)) for u,v in zip(a,a[1:]+a[:1]))/math.tau)
   for j in range(64):
    val,b,c,s=calc(a,j/64)
    assert val==t and b<=c
    n+=1;cost+=b;full+=c;peak=max(peak,b)
    print(json.dumps([col,g,i,j,val,b,c,s],separators=(',',':')),file=f)
  out[str(col)]=dict(n=n,selective_bits=cost,all_bits=full,max_selective_bits=peak,mean_bits=cost/n,saved_pct=100*(1-cost/full))
Path('selective.json').write_text(json.dumps(out,indent=2))
