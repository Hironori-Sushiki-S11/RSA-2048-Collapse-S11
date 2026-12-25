import math
digits=100_000_000_000
bits=digits*math.log2(10)
print({"bits":bits,"offset_digits":0.1495*bits,"axes_needed":0.1495*bits/0.294})
