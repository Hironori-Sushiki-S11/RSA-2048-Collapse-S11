import sys, gzip, hashlib, random, statistics, json, time, math, pathlib, os
from collections import Counter, defaultdict
from pathlib import Path
def distinct(xs): return len(set(xs))
def pairs(addr):return sum(n*(n-1)//2 for n in Counter(addr).values())
def run(raw,k,mode):
 t=time.perf_counter()
 if mode=='exact':
  u=distinct(raw)
  return dict(mode=mode,unique=u,seconds=time.perf_counter()-t)
 xs=list(map(int,raw))
 axes=[3,5,7,11,13,17,19,23][:k]
 pool=[q for q in range(29,300,2) if all(q%d for d in range(3,math.isqrt(q)+1,2))][:50]
 addr=[tuple(x%q for q in axes) for x in xs]
 steps=[]; first=pairs(addr);before=first
 target=None;broken=0;probes=0
 while pool:
  buckets=defaultdict(list)
  for i,key in enumerate(addr):buckets[key].append(i)
  active=[g for g in buckets.values() if len(g)>1]
  if not active:break
  if target is None:target=active[0][0]
  scores=[];best=pool[-1] if mode=='desc' else pool[0]
  if mode=='adaptive':
   least=math.inf
   for q in pool:
    score=sum(pairs(xs[i]%q for i in g) for g in active)
    probes+=sum(len(g) for g in active)
    scores.append([q,score])
    if score<least:best=q;least=score
    if not score:break
   if least==before:break
  cnt=len(buckets[addr[target]])
  pool.remove(best);axes.append(best)
  new=[a+(x%best,) for a,x in zip(addr,xs)]
  broken+=sum(a!=b[:-1] for a,b in zip(addr,new))
  left=pairs(new)
  steps.append(dict(before=before,selected=best,after=left,scores=scores,record=target,prior=addr[target],new_value=new[target][-1],group_before=cnt,group_after=new.count(new[target])))
  addr=new;before=left
 u=distinct(addr)
 core=time.perf_counter()-t
 mismatch=sum(a!=tuple(x%q for q in axes) for a,x in zip(addr,xs))
 return dict(mode=mode,initial=first,final=before,axes=axes,unique=u,history=steps,extra_probes=probes,broken=broken,mismatch=mismatch,seconds=core,with_replay=time.perf_counter()-t)
def test(label,raw,k):
 u=distinct(raw);results=[]
 for mode in ['exact','asc','desc','adaptive']:
  r=run(raw,k,mode)
  r['pass']=r['unique']==u and not r.get('broken') and not r.get('mismatch') and all(s['after']<=s['before'] for s in r.get('history',[]))
  results.append(r)
 print(json.dumps(dict(name=label,n=len(raw),k=k,input_hash=hashlib.sha256(''.join(raw).encode()).hexdigest(),results=results)),flush=True)
seed=int(sys.argv[1]);rng=random.Random(seed)
with gzip.open(sys.argv[2],'rt') as f:
 ext=[''.join('%02d'%int(x) for x in line.strip().split(',')[:-1]) for line in f]
assert all(len(x)==128 and x.isdigit() for x in ext)
for k in (8,3):test('pixels',ext,k)
low=10**999
raw=[str(rng.randrange(low,10*low)) for i in range(100000)]
for n in [1,2400,24000,100000]:
 for k in (8,3):test('decimal',raw[:n],k)
