"""Read the audit traversal and independently check the sorted speed partition."""
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

def require(ok):
    if not ok:
        raise ValueError("invalid or incomplete traversal")

def main():
    counts=Counter()
    with open("audit-tree.txt") as data:
        def visit(prefix):
            fields=list(map(int,next(data).split()))
            depth=len(prefix)
            require(len(fields)==5 and fields[:4]==[depth]+prefix+[0]*(3-depth))
            level=fields[-1]
            require(0<=level<=2)
            counts[depth,level]+=1
            length=F(1,[512,1024,2048][level])
            remaining=4-depth
            first=prefix[-1]+1 if prefix else 32
            v=first
            while True:
                scaled=v*length
                if scaled>F(remaining,8) or (remaining==1 and scaled==F(1,8)):
                    break
                if remaining==1:
                    counts[4,3]+=1
                else:
                    visit(prefix+[v])
                v+=1
        visit([])
        require(not data.read().strip())
    for log in ["proof.log","audit.log"]:
        lines=Path(log).read_text().splitlines()
        for k in range(5):
            require(lines[k].split()==["fixed",str(k)]+[str(counts[k,i]) for i in range(4)])
        require(lines[5].split()[1]==Path("proof.log").read_text().splitlines()[5].split()[1])
    print("partition verified",sum(counts.values()),"prefixes including terminal tuples")
if __name__=="__main__":
    main()
