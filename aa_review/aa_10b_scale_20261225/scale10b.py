import json, math
digits=10_000_000_000
bits=digits*math.log2(10)
offset=0.1495*bits
axes_needed=(offset-2)/0.294
rows=[{"digits":digits,"bits":bits,"offset_digits":offset,"axes_needed":axes_needed}]
print(rows)
json.dump(rows,open("scale10b.json","w"),indent=2)
