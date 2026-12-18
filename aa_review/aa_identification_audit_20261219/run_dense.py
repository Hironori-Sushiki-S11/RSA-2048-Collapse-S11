import subprocess,resource
with open('dense.log','w') as f:subprocess.run(['./dense',open('dense_seed.txt').read().strip()],stdout=f,check=True)
print('Linux peak RSS KiB',resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
