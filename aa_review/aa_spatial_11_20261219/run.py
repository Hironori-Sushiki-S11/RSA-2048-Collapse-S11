from pathlib import Path
from math import tau, floor, remainder, hypot, sin, cos
import json, collections
def diffs(a):
 return [y-x for x,y in zip(a,a[1:]+a[:1])]
def ref(a):return round(sum(remainder(d,tau) for d in diffs(a))/tau)
def addr(a,b,o):return [floor(t*b/tau+o*b)%b for t in a]
def read(d,b):
 if b%2==0 and b//2 in d:return None
 s=sum(i if 2*i<b else i-b for i in d)
 assert s%b==0
 return s//b
def observe(a,b,o):
 q=addr(a,b,o)
 d=[v%b for v in diffs(q)]
 return d,read(d,b)
def expand(a,o):
 b=4; past=None
 while b<=65536:
  q=addr(a,b,o)
  if past is not None:assert [v//2 for v in q]==past
  d,w=observe(a,b,o)
  if w is not None:return b,w
  past=q
  b*=2
 return None,None
if not __debug__:raise RuntimeError()
def R(a):return hypot(sum(map(cos,a)),sum(map(sin,a)))/len(a)
rows=[json.loads(x) for x in Path("ring.jsonl").read_text().splitlines()]
assert len(rows)==len({(x[0],x[1]) for x in rows})==240
out={}
with open("data.jsonl","w") as f:
 for name,col in [('end',3),('start',2)]:
  scores=collections.defaultdict(collections.Counter)
  maxgap=0; maxrd=0
  for row in rows:
   a=row[col]; t=ref(a)
   if col==3:assert t==row[4]
   maxgap=max(maxgap,max(abs(remainder(v,tau)) for v in diffs(a)))
   rev=a[::-1];maxrd=max(maxrd,abs(R(a)-R(rev)))
   d,w=observe(a,4,0)
   assert observe(rev,4,0)[1]==(None if w is None else -w)
   assert all(observe(a[i:]+a[:i],4,0)[1]==w for i in range(12))
   # 2-bit cyclic differences stored in a 24-bit word
   packed=sum(v<<(2*i) for i,v in enumerate(d))
   assert read([(packed>>(2*i))&3 for i in range(12)],4)==w
   scores['four_at_zero']['hold' if w is None else 'correct' if t==w else 'wrong']+=1
   scores['by_winding'][str(t)]+=1
   tests=[]
   for j in range(64):
    o=j/64
    counts=[]
    for b in [3,4,8,16]:
     val=observe(a,b,o)[1]
     scores[str(b)]['hold' if val is None else 'correct' if val==t else 'wrong']+=1
     counts.append(val)
    size,res=expand(a,o)
    scores['adaptive']['hold' if res is None else 'correct' if res==t else 'wrong']+=1
    scores['resolution'][str(size)]+=1
    tests.append(counts+[size,res])
   print(json.dumps([name,row[0],row[1],t,R(a),format(packed,'06x'),w,tests],separators=(',',':')),file=f)
  out[name]=dict(counts=scores,max_gap_degrees=maxgap*360/tau,max_R_change_reversal=maxrd)
Path("results.json").write_text(json.dumps(out,indent=2))
