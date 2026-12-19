"""Linux, Python 3.12. From followup/, run python3 compare.py 'PUBLIC_SEED' > new.jsonl"""
import hashlib, sys, random, resource, subprocess, time, json, tempfile, os, platform
from pathlib import Path
from importlib.util import find_spec
from itertools import groupby
if not __debug__: raise RuntimeError("Run without -O")
def digest(b): return hashlib.sha256(b).hexdigest()
def emit(**row): print(json.dumps(row,sort_keys=True),flush=True)
def sorted_count(lines): return sum(1 for _ in groupby(sorted(lines)))
if sys.argv[1]=='worker':
    method,path=sys.argv[2:]
    # Only definitions from the pinned original code, without running its tests.
    src=Path('../original/check.py').read_bytes()
    assert digest(src)==next(line.split()[0] for line in Path('../original/frozen.sha256').read_text().splitlines() if line.endswith('check.py'))
    ns={}
    exec(src.split(b'seed=int(sys.argv[1])')[0],ns)
    t=time.perf_counter()
    lines=Path(path).read_text(encoding='ascii').splitlines()
    start=time.perf_counter()
    extra={}
    if method=='set': u=len(set(lines))
    elif method=='sort': u=sorted_count(lines)
    else:
        r=ns['run'](lines,8,'adaptive')
        u=r['unique']
        extra=dict(axes=r['axes'],initial=r['initial'],final=r['final'],broken=r['broken'],mismatch=r['mismatch'],probes=r['extra_probes'],core_s=r['seconds'])
        extra['monotone']=all(h['before']>=h['after'] for h in r['history'])
    end=time.perf_counter()
    emit(method=method,unique=u,read_s=start-t,process_s=end-start,total_s=end-t,rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,**extra)
    sys.exit()
seed=sys.argv[1]
env=dict(os.environ,PYTHONHASHSEED='42')
emit(seed=seed,python=sys.version,platform=platform.platform(),code=digest(Path(__file__).read_bytes()))
def datasets():
    rng=random.Random(int(digest(seed.encode()),16))
    lo=10**999
    yield 'fresh', (str(rng.randrange(lo,10*lo)) for _ in range(100000))
    # Two distinct records per pair sharing the initial eight coordinates.
    from math import prod
    step=prod([3,5,7,11,13,17,19,23])
    yield 'paired',(str(x+j) for x in (rng.randrange(lo,10*lo-step) for _ in range(1000)) for j in (0,step))
    data=(Path(find_spec('sklearn').origin).parent/'datasets/images/china.jpg').read_bytes()
    emit(source='scikit-learn 1.8.0 china.jpg',sha256=digest(data),tail_bytes=len(data)%32)
    yield 'public', (str(int.from_bytes(data[i:i+32],'big')).zfill(78) for i in range(0,len(data)-31,32))
    yield 'single',[str(rng.randrange(lo,10*lo))]
    yield 'duplicates',['1234','1234','5678','5678','5678']
    if len(sys.argv)==3: yield 'provided',Path(sys.argv[2]).read_text('ascii').splitlines()
methods=['aa','set','sort']
def prepare(path,lines):
    with path.open('w',encoding='ascii') as f:
        for v in lines: f.write(v+'\n')
    # Compute the reference count in a separate process before timing.
    code="""import sys,hashlib
raw=open(sys.argv[1],'rb').read()
a=raw.splitlines()
assert a and all(x.isdigit() and len(x)==len(a[0]) for x in a)
print(len(a),len(set(a)),hashlib.sha256(raw).hexdigest())"""
    n,ref,sha=subprocess.check_output([sys.executable,'-c',code,str(path)],text=True).split()
    return int(n),int(ref),sha
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'input.txt'
    for name,lines in datasets():
        t=time.perf_counter()
        n,ref,sha=prepare(path,lines)
        emit(case=name,n=n,reference=ref,input_sha256=sha,prepare_and_reference_s=time.perf_counter()-t)
        for j in range(3):
            for m in methods[j:]+methods[:j]:
                a=json.loads(subprocess.check_output([sys.executable,__file__,'worker',m,str(path)],env=env))
                ok=a['unique']==ref and not a.get('broken') and not a.get('mismatch') and a.get('monotone',True)
                emit(case=name,trial=j+1,ok=ok,**a)
