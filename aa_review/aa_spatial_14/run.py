"""Select three PhysioNet waveforms before fetching any data. Linux, Python 3.12."""
import hashlib, json, os, re, statistics, subprocess, sys, time
from pathlib import Path
from urllib.request import urlopen

BASE = 'https://physionet.org/files/mitdb/1.0.0/'
ENGINE = Path('../aa_spatial_13/bench.py').resolve()
MODES = ['fixed','uniform','adaptive']
SIZE = 3072
OUT = Path('results')

def sha(b):
    return hashlib.sha256(b).hexdigest()

def select(seed):
    if not re.fullmatch('[1-9][0-9]{0,19}', seed):
        raise ValueError('invalid run ID')
    def value(tag, n):
        return int(sha(f'AA14/{tag}/{seed}/{n}'.encode()),16)
    order = sorted(range(100,110), key=lambda n:value('record',n))
    return [(n,value('start',n) % (650000-SIZE+1)) for n in order[:3]]

def fetch(name):
    for attempt in range(3):
        try:
            with urlopen(BASE+name,timeout=30) as f:
                data = f.read(2000001)
            if len(data)>2000000:
                raise ValueError('oversized file')
            return data
        except OSError:
            if attempt==2:
                raise
            time.sleep(2**attempt)

def decode(n, header, data):
    import numpy as np
    rows = [x.split() for x in header.decode('latin1').splitlines() if x and not x.startswith('#')]
    if rows[0][:4]!=[str(n),'2','360','650000'] or len(data)!=1950000:
        raise ValueError('unexpected dimensions')
    a,b,c = np.frombuffer(data,dtype=np.uint8).reshape(-1,3).astype(np.int32).T
    signals = [a+((b&15)<<8), c+((b>>4)<<8)]
    for i,x in enumerate(signals):
        h = rows[i+1]
        if h[:2]!=[str(n)+'.dat','212']:
            raise ValueError('unexpected format')
        x[x>=2048]-=4096
        if x[0]!=int(h[5]) or (int(x.sum())-int(h[6])) % 65536:
            raise ValueError('invalid WFDB checksum')
    return signals[0]-int(rows[1][4])

def save(p,obj):
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')

def benchmark(folder):
    def run(m,log=False):
        cmd=[sys.executable,str(ENGINE),'worker',m,'wave.txt',str(int(log))]
        return json.loads(subprocess.check_output(cmd,cwd=folder))
    samples=[run(m) for i in range(3) for m in MODES[i:]+MODES[:i]]
    save(folder/'timings.json',samples)
    rows={}
    for m in MODES:
        audit=run(m,True)
        trials=[r for r in samples if r['mode']==m]
        if any(r['digest']!=audit['digest'] for r in trials):
            raise ValueError('inconsistent runs')
        s=audit['summary']['wave']
        with (folder/'out'/(m+'.jsonl')).open() as fp:
            save(folder/(m+'-first.json'),json.loads(next(fp)))
        rows[m]=dict(s,seconds=statistics.median(r['seconds'] for r in trials),
                     rss=max(r['rss_KiB'] for r in trials),digest=audit['digest'])
    return rows

def main():
    seed=os.getenv('REPLAY_ID') or os.environ['GITHUB_RUN_ID']
    plan=dict(seed=seed,records=select(seed),base=BASE,run=os.environ['GITHUB_RUN_ID'],
              commit=os.environ['GITHUB_SHA'],replay=bool(os.getenv('REPLAY_ID')),
              engine=sha(ENGINE.read_bytes()),script=sha(Path(__file__).read_bytes()))
    OUT.mkdir()
    save(OUT/'selection.json',plan)
    print(json.dumps(plan),flush=True)
    results={}
    for n,start in plan['records']:
        folder=OUT/str(n)
        (folder/'out').mkdir(parents=True)
        h=fetch(f'{n}.hea')
        d=fetch(f'{n}.dat')
        x=decode(n,h,d)[start:start+SIZE]
        wave=''.join(f'{v}\n' for v in x).encode()
        (folder/'wave.txt').write_bytes(wave)
        meta=dict(record=n,start=start,header=sha(h),data=sha(d),wave=sha(wave))
        save(folder/'source.json',meta)
        print(json.dumps(meta),flush=True)
        results[n]=benchmark(folder)
        save(OUT/'summary.json',results)
    lines=['# AA spatial 14',f'Run {plan["run"]}, seed {seed}, replay={plan["replay"]}','',
           '|record|method|blocks|correct|hold|wrong|undefined|mean bits|ms|peak KiB|',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    ok=True
    for n in [*results,'total']:
        for m in MODES:
            rs=[rows[m] for k,rows in results.items() if n in (k,'total')]
            count,hit,hold,err,undef,bits,sec=[sum(r[key] for r in rs) for key in
                 ('n','correct','hold','wrong','undefined','bits','seconds')]
            ok &= err==0 and undef<count and hit+hold+err+undef==count
            rss=max(r['rss'] for r in rs)
            lines.append(f'|{n}|{m}|{count}|{hit}|{hold}|{err}|{undef}|{bits/count:.3f}|{sec*1000:.2f}|{rss}|')
    report='\n'.join(lines)+'\n'
    print(report)
    (OUT/'report.md').write_text(report)
    (OUT/'SHA256SUMS.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.relative_to(OUT)}\n'
                for p in sorted(OUT.rglob('*')) if p.is_file()))
    if not ok:
        raise SystemExit('audit failed')

if __name__=='__main__':
    main()
