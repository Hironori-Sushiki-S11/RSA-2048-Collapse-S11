"""AA-pi 05. Predict complementarity before reading a second prefix."""
import csv
import json
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASES = tuple(b for b in range(3,17) if b != 10)


def arc(q):
    lo = sum(F((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(200))
    return lo, lo+F(1,401*q**401)


def sensor():
    a,b = arc(5)
    c,d = arc(239)
    lo,hi = 16*a-4*d,16*b-4*c

    def read(q):
        m = int(q*lo)
        assert m == int(q*hi)
        return m
    return read


def digits(l,u,q):
    """Largest d for which (l/q,u/q) is contained in one decimal cell."""
    assert 3*q <= l < u <= 4*q
    low,high = 0,len(str(q))+1
    while high-low > 1:
        k = (low+high)//2
        f = 10**k
        if l*f//q == (u*f-1)//q:
            low = k
        else:
            high = k
    return low


def scale(b,q):
    r = 1
    while r*b <= 2*q:
        r *= b
    return r


def score(m,q,j,r):
    l,u = max(m*r,j*q), min((m+1)*r,(j+1)*q)
    assert l < u
    single = digits(j,j+1,r)
    joint = digits(l,u,q*r)
    return u-l,single,joint


def select(m,q):
    # The only inputs are the held interval and fixed design constants.
    held = digits(m,m+1,q)
    ranks = {}
    for b in BASES:
        r = scale(b,q)
        wins = total = mass = 0
        for j in range(m*r//q, ((m+1)*r-1)//q+1):
            w,solo,joint = score(m,q,j,r)
            wins += w*int(joint>max(held,solo))
            total += w*joint
            mass += w
        assert mass == r
        ranks[b] = (F(wins,r),F(total,r),-b)
    best = max(ranks,key=ranks.get)
    return best,ranks[best][0]


def trial(n,read):
    q = 2**n
    m = read(q)
    held = digits(m,m+1,q)
    b,prob = select(m,q)
    row = dict(n=n,held=held,selected=b,probability=str(prob))
    # Actual values are read only after the choice has been frozen.
    outcomes = {}
    for axis in (b,)+tuple(x for x in BASES if x != b):
        r = scale(axis,q)
        _,solo,joint = score(m,q,read(r),r)
        assert joint >= max(solo,held)
        outcomes[axis] = (joint-max(solo,held),joint-held)
        row[f"solo_{axis}"] = solo
        row[f"joint_{axis}"] = joint
    for key,d in (("plus_one",2*q),("binary_budget",2*q*q)):
        v = read(d)
        row[key] = digits(v,v+1,d)
    return row,outcomes


def summary(records):
    def stats(pairs):
        return dict(hits=sum(int(g>0) for g,_ in pairs),added=sum(x for _,x in pairs))
    fixed = {b:stats([o[b] for _,o in records]) for b in BASES}
    best = max(BASES,key=lambda b:(fixed[b]["hits"],fixed[b]["added"],-b))
    chosen = [o[r["selected"]] for r,o in records]
    return dict(stages=len(records),selected=stats(chosen),fixed=fixed,best_fixed=best,
                possible_hits=sum(any(g>0 for g,_ in o.values()) for _,o in records),
                selected_histogram={b:sum(r["selected"]==b for r,_ in records) for b in BASES},
                plus_one_added=sum(r["plus_one"]-r["held"] for r,_ in records),
                binary_budget_added=sum(r["binary_budget"]-r["held"] for r,_ in records))


def main():
    read = sensor()
    first = [trial(n,read) for n in range(1,202)]
    known = summary(first)
    fixed = known["best_fixed"]
    second = [trial(n,read) for n in range(202,402)]
    new = summary(second)
    passed = new["selected"]["hits"] > new["fixed"][fixed]["hits"]
    report = dict(known=known,new=new,passed=passed)
    with (HERE/"trace.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(first[0][0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(r for r,_ in first+second)
    (HERE/"results.json").write_text(json.dumps(report,indent=2)+"\n")
    for name,s in (("known",known),("new",new)):
        print(name,"select",s["selected"],"fixed",fixed,s["fixed"][fixed],
              "best",s["best_fixed"],"possible",s["possible_hits"])
    print("primary criterion:",passed)


if __name__ == "__main__":
    main()
