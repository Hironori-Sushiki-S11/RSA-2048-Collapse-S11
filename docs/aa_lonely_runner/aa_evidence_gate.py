"""Minimal evidence-state prototype, not full AA implementation."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Address:
    claim: str
    scope: str
    evidence: str
    status: str

def select(addresses):
    return tuple(a for a in addresses if a.status in ('unsupported','contradicted'))

def update(history, new):
    assert new.claim == history[-1].claim
    assert new.scope == history[-1].scope
    if new.status == 'verified' and not new.evidence:
        raise ValueError('missing evidence')
    return (*history,new)

if __name__ == '__main__':
    a=Address('9828 finite cases','n=4..7, speeds 1..15','','unsupported')
    b=Address('general proof','arbitrary n and speeds','','open')
    c=Address('overlap identity','finite measure sets','triple overlap','contradicted')
    assert select((a,b,c)) == (a,c)
    try: update((a,),Address(a.claim,a.scope,'','verified'))
    except ValueError: print('unsupported promotion rejected')
    else: raise AssertionError
    h=update((a,),Address(a.claim,a.scope,'8906a3907e068b58eed49e57d2b204b0e5118b83','verified'))
    assert h[0]==a and len(h)==2 and b.status=='open'
    print('history retained; general proposition remains open')
