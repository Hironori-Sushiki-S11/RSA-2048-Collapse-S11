import json
from pathlib import Path
import trial

value='100:0,103:0,105:0'
for bad in ['100:0,100:0,105:0','100:0,103:0,105:646929','100:0,103:0,110:0',value+';','']:
    try:
        trial.parse(bad)
    except ValueError:
        continue
    raise AssertionError(bad)
trial.prepare(value)
v,s,h=json.loads(Path('private.json').read_text())
trial.check(v,s,h)
for bad in [(v+'0',s,h),('100:1,103:0,105:0',s,h),(v,'0'*64,h),(v,s,'0'*64)]:
    try:
        trial.check(*bad)
    except ValueError:
        continue
    raise AssertionError('tamper accepted')
assert v not in Path('register.txt').read_text() and s not in Path('register.txt').read_text()
print('Public Dora fixture only. No external trial is registered.')
