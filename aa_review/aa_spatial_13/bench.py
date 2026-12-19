"""AA 13. One input per signal, one decision per 3x3 block. Linux, Python 3.12."""
import os, sys, time, hashlib, json, math, subprocess, statistics, resource, re
from pathlib import Path
from urllib.request import urlopen
for var in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[var]='1'
OUT=Path('out')
SOURCE='9079f60ba41869db6b497561047cf3b4530e13c1'
MODES=['fixed','uniform','adaptive']
LOOPS=[[0,1,4,3],[1,2,5,4],[3,4,7,6],[4,5,8,7],[0,1,2,5,8,7,6,3]]
EDGES=sorted({tuple(sorted((i,j))) for r in LOOPS for i,j in zip(r,r[1:]+r[:1])})
def sha(x):return hashlib.sha256(x).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def fetch():
    ref=os.getenv('INPUT_COMMIT','')
    if ref:
        repo=os.environ['GITHUB_REPOSITORY']
        if not re.fullmatch('[0-9a-fA-F]{40}',ref) or not re.fullmatch('[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+',repo):raise ValueError('commit or repo')
        url=f'https://raw.githubusercontent.com/{repo}/{ref}/aa_inputs/wave.txt'
        path=Path('wave.txt')
    else:
        url=f'https://raw.githubusercontent.com/obspy/obspy/{SOURCE}/obspy/core/data/example.npz'
        path=Path('example.npz')
    if '--offline' in sys.argv:
        data=path.read_bytes()
    else:
        with urlopen(url,timeout=45) as fp:data=fp.read(1000001)
        if len(data)>1000000:raise ValueError('input too large')
        path.write_bytes(data)
    return path,dict(source=url,sha256=sha(data),code=sha(Path(__file__).read_bytes()),
        plan=sha(Path('PLAN.md').read_bytes()),commit=os.getenv('GITHUB_SHA','local'),
        run=os.getenv('GITHUB_RUN_ID','local'),python=sys.version,offline='--offline' in sys.argv)
def decide(q,bits):
    # Real phases are in half-open sectors. Test both interval endpoints.
    level=max(bits)
    half=1<<(level-1)
    width=[1<<(level-b) for b in bits]
    lo=[v*w for v,w in zip(q,width)]
    saved={};pending=[]
    for i,j in EDGES:
        d=lo[j]-lo[i]
        low,high=d-width[i],d+width[j]
        if low>=half:saved[i,j]=-1
        elif high<=-half:saved[i,j]=1
        elif low>=-half and high<=half:saved[i,j]=0
        else:pending.append((i,j))
    return saved,pending
def observe(ph,mode,trace):
    q=[int(v*4) for v in ph]
    bits=[2]*9
    previous={}
    while True:
        saved,pending=decide(q,bits)
        if not previous.items()<=saved.items():raise RuntimeError('changed relation')
        previous=saved
        if not pending:pick=[]
        elif mode=='fixed':pick=[bits.index(2)] if sum(bits)<36 else []
        elif mode=='uniform':pick=list(range(9))
        else:pick=sorted({v for edge in pending for v in edge})
        step=6 if mode=='fixed' else 1
        if sum(bits)+len(pick)*step>36:pick=[]
        if trace is not None:
            trace.append(dict(bits=bits[:],held=q[:],unresolved=pending,selected=pick,
                fixed_edges=[[i,j,s] for (i,j),s in saved.items()],
                reason=('resolved' if not pending else 'budget' if not pick else
                   dict(fixed='row order +6',uniform='all +1',adaptive='endpoints of ambiguous edges +1')[mode])))
        if not pick:break
        for i in pick:
            bits[i]+=step
            unit=1<<step
            q[i]=q[i]*unit+int(ph[i]*(1<<bits[i]))%unit
    if pending:return None,sum(bits)
    def sign(i,j):return saved[i,j] if i<j else -saved[j,i]
    return [sum(sign(i,j) for i,j in zip(r,r[1:]+r[:1])) for r in LOOPS],sum(bits)
def worker(mode,path,log):
    import numpy as np
    start=time.perf_counter()
    if path.suffix=='.txt':
        samples=np.array([float(x) for x in path.read_text('ascii').splitlines()])
        signals={'wave':samples}
    else:
        with np.load(path,allow_pickle=False) as f:
            signals={k:f[k].astype(float) for k in ('EHZ','EHN','EHE')}
    totals={}; records=[]; core=0
    for name,x in signals.items():
        if x.ndim!=1 or not 512<=len(x)<=12000 or not np.isfinite(x).all() or max(abs(x))>1e12:raise ValueError(name)
        F=np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x,256)[::64]*np.hanning(256))[:,1:128]
        t,b=np.meshgrid(np.arange(0,len(F)-2,2),np.arange(0,125,2),indexing='ij')
        t=t.ravel();b=b.ravel()
        Z=np.stack([F[t+j,b+i] for i in range(3) for j in range(3)],axis=1)
        phase=((np.angle(Z)/math.tau)%1).tolist()
        histories=[[] if log else None for _ in phase]
        before=time.perf_counter()
        predictions=[observe(p,mode,h) for p,h in zip(phase,histories)]
        core+=time.perf_counter()-before
        ref=np.column_stack([np.rint(np.angle(Z[:,r[1:]+r[:1]]*Z[:,r].conj()).sum(1)/math.tau).astype(int) for r in LOOPS]).tolist()
        L,R=zip(*EDGES)
        invalid=(abs(Z).min(1)<=1e-12)|((math.pi-abs(np.angle(Z[:,R]*Z[:,L].conj()))).min(1)<=1e-12)
        s=dict(n=len(t),correct=0,hold=0,wrong=0,undefined=0,bits=0)
        for i,(ans,used) in enumerate(predictions):
            state='undefined' if invalid[i] else 'hold' if ans is None else 'correct' if ans==ref[i] and sum(ans[:4])==ans[4] else 'wrong'
            if used>36:raise RuntimeError('budget exceeded')
            s[state]+=1;s['bits']+=used
            records.append([name,int(t[i]),int(b[i]+1),state,used,ans,ref[i]])
        totals[name]=s
        if log:
            with (OUT/(mode+'.jsonl')).open('a') as out:
                for rec,history in zip(records[-len(t):],histories):
                    print(json.dumps([rec,history],separators=(',',':')),file=out)
    elapsed=time.perf_counter()-start
    print(json.dumps(dict(mode=mode,summary=totals,seconds=elapsed,decision_s=core,
           rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
           digest=sha(json.dumps(records).encode()),numpy=np.__version__)))
def main():
    OUT.mkdir(exist_ok=True)
    for row in Path('frozen.sha256').read_text().splitlines():
        h,f=row.split()
        if sha(Path(f).read_bytes())!=h:raise ValueError(f)
    p,info=fetch()
    save(OUT/'input.json',info)
    timings=[]
    def run(m,log):
        if log:(OUT/(m+'.jsonl')).write_text('')
        return json.loads(subprocess.check_output([sys.executable,__file__,'worker',m,str(p),str(int(log))]))
    for i in range(3):
        for m in MODES[i:]+MODES[:i]:
            timings.append(run(m,False))
            save(OUT/'timings.json',timings)
    report=['# AA spatial 13','',info['source'],'','Input SHA-256 `'+info['sha256']+'`','',
            '|method|signal|blocks|correct|hold|wrong|undefined|mean bits|','|---|---|---:|---:|---:|---:|---:|---:|']
    costs=[];ok=True
    for m in MODES:
        audit=run(m,True)
        runs=[r for r in timings if r['mode']==m]
        if any(r['digest']!=audit['digest'] for r in runs):raise RuntimeError('replay mismatch')
        for name,s in audit['summary'].items():
            report.append('|'+m+'|'+name+'|'+'|'.join(str(s[k]) for k in ['n','correct','hold','wrong','undefined'])+'|%.3f|'%(s['bits']/s['n']))
            ok &= not s['wrong'] and s['undefined']<s['n']
        costs.append('|'+m+'|'+'|'.join('%.4f'%statistics.median(r[k] for r in runs) for k in ['seconds','decision_s','rss_KiB'])+'|')
    report+=['','|method|median s|decision s|peak RSS KiB (median)|','|---|---:|---:|---:|',*costs]
    text='\n'.join(report)+'\n'
    print(text);(OUT/'report.md').write_text(text)
    files=[OUT/n for n in ['input.json','timings.json','report.md']+[m+'.jsonl' for m in MODES]]
    (OUT/'SHA256SUMS.txt').write_text(''.join(sha(f.read_bytes())+'  '+f.name+'\n' for f in files))
    if not ok:raise SystemExit('audit failed')
if __name__=='__main__':
    if sys.argv[1:2]==['worker']:
        resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
        worker(sys.argv[2],Path(sys.argv[3]),bool(int(sys.argv[4])))
    else:main()
