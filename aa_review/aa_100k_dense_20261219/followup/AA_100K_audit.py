"""Run in the published aa_100k_dense_20261219 directory with Python 3.12 and scikit-learn 1.8.0.
Read-only Layer 1 audit of PR 17. Reconstruct partitions as integer codes,
check logged decisions, and compare raw records with the replay except time.
"""
import gzip, hashlib, json, random
from collections import Counter
from pathlib import Path
from importlib.util import find_spec
if not __debug__: raise RuntimeError("Run without -O")
orig=Path("original")
sha=lambda b: hashlib.sha256(b).hexdigest()
for base,manifest in [(Path("."),"SHA256SUMS.txt"),(orig,"SHA256SUMS.txt"),(orig,"frozen.sha256")]:
 for line in (base/manifest).read_text().splitlines():
  expected,name=line.split()
  assert sha((base/name).read_bytes())==expected
def load(p):
 rows=list(map(json.loads,Path(p).read_text().splitlines()))
 for row in rows:
  for r in row["results"]:
   r.pop("seconds")
   r.pop("with_replay",None)
 return rows
rows=load(orig/"runs.jsonl")
assert rows==load("replay.jsonl")
data=Path(find_spec("sklearn").origin).parent/"datasets/data/digits.csv.gz"
assert sha(data.read_bytes())==(orig/"dataset.sha256").read_text().strip()
with gzip.open(data,"rt") as f:
 pixels=[''.join(v.zfill(2) for v in line.split(',')[:64]) for line in f]
assert len(pixels)==1797
rng=random.Random(int((orig/"seed.txt").read_text()))
nums=[rng.randint(10**999,10**1000-1) for _ in range(100000)]
assert [(d['name'],d['n'],d['k']) for d in rows]==[(s,n,k) for s,n in [('pixels',1797),*[( 'decimal',n) for n in [1,2400,24000,100000]]] for k in (8,3)]
def collisions(c): return sum(v*(v-1)//2 for v in c.values())
updates=choices=scores=prefix=coords=0
for d in rows:
 n,k=d["n"],d["k"]
 xs=nums[:n] if d["name"]=="decimal" else list(map(int,pixels))
 raw=map(str,xs) if d["name"]=="decimal" else pixels
 assert sha(''.join(raw).encode())==d["input_hash"]
 distinct=len(set(xs))
 assert [r["mode"] for r in d["results"]]==["exact","asc","desc","adaptive"]
 for r in d["results"]:
  mode=r["mode"]
  assert r["pass"] and r["unique"]==distinct
  if mode=="exact":continue
  axes=[3,5,7,11,13,17,19,23][:k]
  pool=[q for q in range(29,278) if all(q%i for i in range(2,q))]
  assert len(pool)==50
  a=[0]*n
  for q in axes:a=[v*q+x%q for v,x in zip(a,xs)]
  c=Counter(a)
  assert collisions(c)==r["initial"]
  probes=0
  t=next((i for i,v in enumerate(a) if c[v]>1),None)
  for h in r["history"]:
   assert h["before"]==collisions(c)>0 and h["record"]==t
   assert h["prior"]==[xs[t]%q for q in axes] and c[a[t]]==h["group_before"]
   if mode=="adaptive":
    choices+=1
    active=[i for i,v in enumerate(a) if c[v]>1]
    expected=[]
    for q in pool:
     count=collisions(Counter(a[i]*q+xs[i]%q for i in active))
     expected.append([q,count])
     probes+=len(active)
     scores+=1
     if count==0:break
    assert expected==h["scores"]
    assert min((v,q) for q,v in expected)==(h["after"],h["selected"])
   else:assert h["selected"]==pool[-1 if mode=="desc" else 0] and not h["scores"]
   q=h["selected"]
   axes.append(q)
   pool.remove(q)
   b=[v*q+x%q for v,x in zip(a,xs)]
   assert all(w//q==v for v,w in zip(a,b))
   prefix+=n
   updates+=1
   a=b
   c=Counter(a)
   assert h["new_value"]==a[t]%q and h["group_after"]==c[a[t]]
   assert collisions(c)==h["after"]<=h["before"]
  assert probes==r["extra_probes"] and axes==r["axes"]
  assert len(c)==distinct and collisions(c)==r["final"]==0
  assert r["broken"]==r["mismatch"]==0
  for q in reversed(axes):
   assert all(v%q==x%q for v,x in zip(a,xs))
   a=[v//q for v in a]
   coords+=n
 print("PASS",d["name"],n,k,distinct,flush=True)
print("PASS updates, adaptive choices, scores, prefix checks, coordinates:",updates,choices,scores,prefix,coords)
