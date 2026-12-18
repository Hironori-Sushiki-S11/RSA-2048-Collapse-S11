"""Generate a counterbalanced timing variant from the unchanged dense.cpp."""
from pathlib import Path
import subprocess
src=Path("dense.cpp").read_text()
src='#include <ctime>\n'+src.replace('for(int pass=0;pass<2;pass++){','''int order[]={0,1,1,0,1,0,0,1};
 for(int trial=0;trial<8;trial++){
   int pass=order[trial];
   auto cpu=std::clock();
   t=Clock::now();''').replace('if(pass &&','if(trial &&').replace('   cout<<"pass "', '''   double wall=lap(), seconds=double(std::clock()-cpu)/CLOCKS_PER_SEC;
   if(initial.size()!=12 || finals.size()!=24)return 6;
   cout<<"trial "<<trial<<" cpu_s "<<seconds<<" pass "''').replace('read_compute_s "<<lap()', 'read_compute_s "<<wall')
Path('timed.cpp').write_text(src)
subprocess.run(['g++','-std=c++17','-O3','timed.cpp','-o','timed'],check=True)
out=subprocess.check_output(['./timed',Path('dense_seed.txt').read_text().strip()],text=True)
assert out.splitlines()[-24:]==Path('dense.log').read_text().splitlines()[-24:]
print(out,end='')
