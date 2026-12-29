"""Run inside the checkout. Replay round 12 in a temporary directory."""
import csv, runpy, shutil, tempfile
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
from math import gcd
from collections import Counter
import sympy as sp

if not __debug__:
    raise RuntimeError("Use python3 without -O")
here = Path(__file__).resolve().parent
root = here.parent
with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    for name in ("round-11/all.csv","round-12/verify.py"):
        (base/name).parent.mkdir(exist_ok=True)
        shutil.copyfile(root/name,base/name)
    old = runpy.run_path(str(base/"round-12/verify.py"))
    source = root/"round-12/new.csv"
    assert (base/"round-12/new.csv").read_text() == source.read_text()

def fields(word,b):
    d = {}
    for term in word.split("+"):
        r,w = term.split(":")
        n = 0
        for digit in w.split("."):
            n = n*b+int(digit)
        d[int(r)] = F(n,b*b)
    return d

def exact(d):
    return sum(sp.Rational(c)*sp.sqrt(s) for s,c in d.items())

def replay(d,cache,link=False):
    area = {1:sum(s*x*x/4 for s,x in d.items())}
    event = None
    for s,t in combinations(sorted(d),2):
        if s==1:
            g,r = 1,t
        else:
            assert event is None  # one nontrivial pair per tested circle at most
            key = (s,t)
            if key in cache:
                g,r,first = cache[key]
                status = "hit"
            else:
                g = gcd(s,t)
                r = (s//g)*(t//g)
                first = len(trace)+1
                cache[key] = g,r,first
                if link:
                    for x,y in ((s,t),(t,s)):
                        k = tuple(sorted((x,r)))
                        if k in cache:
                            assert cache[k][:2]==(x//g,y)
                        else:
                            cache[k] = x//g,y,first
                status = "miss"
            event = [s,t,g,r,status,first]
        area[r] = area.get(r,F(0))+g*d[s]*d[t]/2
    return area,event

cache,linked,trace,seen = {},{},[],set()
def audit(group,d,b,words):
    key = tuple(sorted(d.items()))
    assert key not in seen
    seen.add(key)
    fresh,_ = replay(d,{})
    saved,event = replay(d,cache)
    derived,ev = replay(d,linked,True)
    assert fresh==saved==derived==fields(words[2],b)
    if event:
        trace.append([len(trace)+1,group,str(exact(d)),*event,*ev[-2:],b,*words])

with (root/"round-11/all.csv").open() as f:
    for row in csv.DictReader(f):
        audit("11",old["prior"](F(row["D_squared"])),int(row["b"]),[row[k] for k in ("pi","C","A")])
with source.open() as f:
    for row in csv.DictReader(f):
        b = int(row["b"])
        audit("12"+row["group"],fields(row["C"],b),b,[row[k] for k in ("pi","C","A")])
assert len(seen)==2813 and len(cache)==21 and len(trace)==84
history = cache.copy()
def add(group,s,t,a):
    d = {s:F(a),t:F(1)}
    b,words = old["verify"](d,exact(d))
    audit(group,d,b,words)

for (s,t),(g,r,first) in history.items():
    add("same",s,t,F(2,3))
    add("axis",s,r,F(1))
    add("axis",t,r,F(1))
for s in old["roots"]:
    add("control",s,17,F(1))
assert all(cache[k]==v for k,v in history.items())
assert len(seen)==2883 and len(trace)==154
print("round 13")
for name in ("12B","same","axis","control"):
    part = [r for r in trace if r[1]==name]
    print(name,len(part),"hit",sum(r[7]=="hit" for r in part),"linked hit",sum(r[9]=="hit" for r in part))
print("fresh gcd",len(trace),"retained gcd",len(cache),"lookups",len(trace))
print("linked gcd",sum(r[9]=="miss" for r in trace),"linked entries",len(linked))
print("prior identical",len(seen)-70,"total",len(seen),"outputs",3*len(seen),"mismatches",0)
with (here/"trace.csv").open("w",encoding="utf-8",newline="") as f:
    out = csv.writer(f,lineterminator="\n")
    out.writerow("id group D s t g r result first_id linked linked_first b pi C A".split())
    out.writerows(trace)
