"""AA14 external trial. Run on a reviewer's own Linux host, outside the upstream repository."""
import hashlib, json, os, re, secrets, shutil, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

REPO = 'Hironori-Sushiki-S11/RSA-2048-Collapse-S11'
BASE = '55e0166f267c393632bc4ad900b78089fc872f80'
FILES = {
    'aa_spatial_14/run.py': 'eba407339f283bcc8481633bf2709fe0d81d3d7e841de1d2e8a8940f9b0b5bcb',
    'aa_spatial_13/bench.py': 'd4ed0d01a971e77d920d392055fe0be8026a13827b1de730c4a26951c3b9bb68',
}
HERE = Path(__file__).resolve()
def sha(b):
    return hashlib.sha256(b).hexdigest()

def parse(value):
    if not re.fullmatch(r'10[0-9]:(?:0|[1-9][0-9]{0,5})(?:,10[0-9]:(?:0|[1-9][0-9]{0,5})){2}', value):
        raise ValueError('Use three record:start pairs without spaces')
    pairs = [list(map(int, part.split(':'))) for part in value.split(',')]
    if len({n for n,_ in pairs}) != 3 or any(s > 650000-3072 for _,s in pairs):
        raise ValueError('Require distinct records and valid starts')
    return pairs

def commitment(value,salt):
    parse(value)
    if not re.fullmatch('[0-9a-f]{64}',salt):
        raise ValueError('Invalid nonce')
    line = '|'.join(['AA14-v1',BASE,sha(HERE.read_bytes()),value,salt])
    return sha(line.encode('ascii'))

def check(value,salt,expected):
    if commitment(value,salt) != expected:
        raise ValueError('Selection or code differs from commitment')

def prepare(value):
    salt = secrets.token_hex(32)
    digest = commitment(value,salt)
    with open('private.json','x') as f:
        json.dump([value,salt,digest],f)
    public = 'AA14-v1\ntrial.py SHA256 '+sha(HERE.read_bytes())+'\ncommitment '+digest
    Path('register.txt').write_text(public+'\n')
    print(public)
    print('https://github.com/'+REPO+'/issues/new?'+urlencode(dict(title='[AA14] External registration '+digest[:12],body=public)))

def measure(value,salt,expected):
    check(value,salt,expected)
    dest = Path('evidence')
    dest.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, wanted in FILES.items():
            local = HERE.parent.parent / name
            if local.exists():
                data = local.read_bytes()
            else:
                with urlopen(f'https://raw.githubusercontent.com/{REPO}/{BASE}/aa_review/{name}',timeout=45) as r:
                    data = r.read(100000)
            if sha(data) != wanted:
                raise ValueError('Frozen code mismatch: '+name)
            (root/name).parent.mkdir(exist_ok=True)
            (root/name).write_bytes(data)
        work = root/'aa_spatial_14'
        env = dict(os.environ, GITHUB_SHA=BASE, GITHUB_RUN_ID='external', REPLAY_ID='',
                   OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
        command = 'import run; run.select=lambda _: '+repr(parse(value))+'; run.main()'
        result = subprocess.run([sys.executable,'-u','-c',command],cwd=work,env=env)
        out = work/'results'
        if out.exists():
            shutil.copytree(out,dest,dirs_exist_ok=True)
        result.check_returncode()
    for line in (dest/'SHA256SUMS.txt').read_text().splitlines():
        h, name = line.split()
        if sha((dest/name).read_bytes()) != h:
            raise ValueError(name)
    rows = json.loads((dest/'summary.json').read_text())
    summary = {}
    for n,start in parse(value):
        meta = json.loads((dest/str(n)/'source.json').read_text())
        if (meta['record'],meta['start']) != (n,start):
            raise ValueError('Wrong input')
        modes = rows[str(n)]
        if set(modes) != {'fixed','uniform','adaptive'} or any(s['n']!=1386 for s in modes.values()):
            raise ValueError('Incomplete results')
        summary[str(n)] = [meta['wave'],{m:s['digest'] for m,s in modes.items()}]
    fingerprint = sha(json.dumps(summary,sort_keys=True,separators=(',',':')).encode())
    report = f'AA14-v1\nselection {value}\nnonce {salt}\ncommitment {expected}\nresult {fingerprint}\n'
    report += (dest/'report.md').read_text()
    (dest/'reveal.md').write_text(report)
    (dest/'digests.json').write_text(json.dumps(summary,indent=2)+'\n')
    shutil.make_archive('aa14-evidence','zip',dest)
    print(report)

if __name__ == '__main__':
    mode,*args = sys.argv[1:]
    if mode=='prepare':
        prepare(*args)
    elif mode=='run':
        measure(*json.loads(Path('private.json').read_text()))
    elif mode=='verify':
        check(*args)
        print('Commitment matches')
    elif mode=='replay':
        measure(*args)
    else:
        raise SystemExit('prepare, run, verify or replay')
