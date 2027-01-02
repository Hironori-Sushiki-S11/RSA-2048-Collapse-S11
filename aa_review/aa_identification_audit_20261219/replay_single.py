import random,sys,json,subprocess,hashlib,statistics
from pathlib import Path
r=random.Random(int(Path('audit_seed.txt').read_text()))
data=''.join(str(r.randrange(10**(d-1),10**d))+'\n' for d in (12,16,1000) for _ in range(12))
p=subprocess.run([sys.executable,'single_audit.py'],input=data,text=True,capture_output=True,check=True)
rows=json.loads(p.stdout)['rows']
print("input SHA256", hashlib.sha256(data.encode()).hexdigest())
for row in rows:
    b=row['published']
    print(row['line'],row['sha256'],b['added'],*[str(m)+':'+','.join(str(u['axis']) for u in row['audit'][m]['trace']['steps'])+'='+str(row['audit'][m]['trace']['remaining']) if row['digits']<100 else m+':sha256='+hashlib.sha256(str(row['audit'][m]['trace']['remaining']).encode()).hexdigest() for m in ('asc','desc','adaptive')])
    for k in ('prep_ms','total_ms'):b.pop(k)
    for v in row['audit'].values():
        v.pop('trace_check_ns');v.pop('python_peak')
print("complete deterministic rows SHA256",hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())
if len(sys.argv)>1:Path(sys.argv[1]).write_text(p.stdout)
