import json, math
k=0.1465; bits=2048; d=k*bits
print({"k":k,"bits":bits,"predicted_digits":d,"window_width_digits":d})
json.dump({"k":k,"bits":bits,"predicted_digits":d},open("k_window.json","w"),indent=2)
