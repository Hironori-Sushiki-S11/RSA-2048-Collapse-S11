"""Check an existing trace independently. Uses no polygon code or stored pi digits."""
from fractions import Fraction as F
from pathlib import Path
import csv
import json


def arc(q):
    # atan(1/q) is enclosed by two consecutive partial sums.
    lo = sum(F((-1)**j, (2*j+1)*q**(2*j+1)) for j in range(130))
    return lo, lo+F(1,261*q**261)


def last_cell(upper, q):
    """Last integer cell touched by [lower, upper) at resolution 1/q."""
    return (upper.numerator*q-1)//upper.denominator


def check(folder):
    a,b = arc(2)
    c,d = arc(3)
    # tan(atan(1/2)+atan(1/3))=1 with both angles positive and sum < pi/2
    low, high = 4*(a+c), 4*(b+d)
    data = json.loads((folder/'results.json').read_text())
    with (folder/'trace.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==101 and data['scale']==str(10**100)
    gains=[]
    for i,row in enumerate(rows):
        assert int(row['step'])==i and int(row['sides'])==6*2**i
        l = F(int(row['inner_lo']),10**100)
        u = F(int(row['outer_hi']),10**100)
        assert l < low < high < u
        pairs={}
        for base in (2,7,10,16):
            q=base**int(row['k'+str(base)])
            m=int(low*q)
            assert int(high*q)==m
            assert F(m,q)<=l<u<=F(m+1,q)
            assert int(l*q*base) != last_cell(u,q*base)
            pairs[base]=(F(m,q),F(m+1,q))
            if i==100:
                left,right=data['prefixes'][str(base)].split('.')
                assert len(right)==int(row['k'+str(base)]) and int(left+right,base)==m
        joint=(max(pairs[b][0] for b in (2,7,16)),min(pairs[b][1] for b in (2,7,16)))
        for name,(ll,uu) in [('dec_joint',joint)]+[('dec'+str(b),pairs[b]) for b in (2,7,16)]:
            q=10**int(row[name])
            assert int(ll*q)==last_cell(uu,q)
            assert int(ll*q*10)!=last_cell(uu,q*10)
        gain=int(row['dec_joint'])-max(int(row['dec'+str(b)]) for b in (2,7,16))
        assert gain==int(row['gain']) and gain>=0
        if gain:
            gains.append(i)
    assert gains==data['gain_steps']==[92]
    assert [int(rows[92][s]) for s in ('dec2','dec7','dec16','dec_joint')]==[53,54,53,55]
    assert [int(rows[-1]['k'+str(b)]) for b in (2,7,10,16)]==[201,70,60,50]
    assert data['restart_updates']==5050 and data['polygon_updates']==100
    print("Round 4: 101 geometric enclosures, 404 prefixes and all decoder counts checked via arctan sum")


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    check(Path(__file__).resolve().parent)
