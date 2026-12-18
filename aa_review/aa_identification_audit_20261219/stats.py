from statistics import median
a=[l.split() for l in open('compare.log') if l.startswith('trial')]
assert len(a)==8
for i in [-1,3]:
 x,y=[median(float(l[i]) for l in a if l[5]==j) for j in '01']
 print(x,y,y/x,100-100*x/y)
