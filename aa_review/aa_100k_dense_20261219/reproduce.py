"""Re-run the frozen program, verify input and compare all non-timing fields."""
import argparse, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
orig=root/'original'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(ok,msg):
 if not ok:raise SystemExit('FAIL: '+msg)
def compare(new):
 def load(path):
  data=[json.loads(line) for line in path.read_text().splitlines()]
  for row in data:
   for r in row['results']:
    r.pop('seconds');r.pop('with_replay',None)
  return data
 old=load(orig/'runs.jsonl')
 current=load(new)
 check(len(old)==len(current)==10,'case count')
 for a,b in zip(old,current):
  check(a==b,'non-timing mismatch '+str((a['name'],a['n'],a['k'])))
  check(len(b['results'])==4 and all(v['pass'] for v in b['results']),'result')
 print('PASS: 10 cases, 40 method records including exact, all non-timing fields match')
p=argparse.ArgumentParser()
p.add_argument('--compare',type=Path)
p.add_argument('--dataset',type=Path)
opts=p.parse_args()
for manifest in ['SHA256SUMS.txt','frozen.sha256']:
 for line in (orig/manifest).read_text().splitlines():
  digest,file=line.split()
  check(sha(orig/file)==digest,file)
if opts.compare:
 compare(opts.compare)
else:
 data=opts.dataset
 if data is None:
  from importlib.util import find_spec
  spec=find_spec('sklearn')
  check(spec is not None,'install scikit-learn==1.8.0 or pass --dataset FILE')
  data=Path(spec.origin).parent/'datasets/data/digits.csv.gz'
 check(sha(data)==(orig/'dataset.sha256').read_text().strip(),'dataset hash')
 with tempfile.TemporaryDirectory() as folder:
  new=Path(folder)/'new.jsonl'
  with new.open('wb') as output:
   subprocess.run([sys.executable,str(orig/'check.py'),(orig/'seed.txt').read_text().strip(),str(data.resolve())],stdout=output,check=True)
  compare(new)
