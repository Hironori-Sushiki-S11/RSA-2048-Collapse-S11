// Node.js, no dependencies. Bit i represents speed i+1 (31 bits).
function check(ok){if(!ok) throw Error("verification failed")}
function bad([a,d]) {
 let mask=0;
 for(let v=1;v<=31;v++){const r=v*a%d;if(16*Math.min(r,d-r)<d)mask|=1<<(v-1)}
 return mask;
}
const bits=x=>{let c=0;while(x){x&=x-1;c++}return c};
function choose(n,k){
 if(k<0||k>n)return 0;
 let z=1;for(let i=1;i<=k;i++)z=z*(n-i+1)/i;
 return z
}
// Partition the unhit edge by its first chosen bit. Later branches exclude earlier bits.
function residual(edges, target=15){
 const out=[];
 function visit(chosen,free,k){
  if(bits(free)<k)return;
  let edge=0,min=32;
  for(const e of edges){
   if(e&chosen)continue;
   const available=e&free;
   if(!available||!k)return;
   const size=bits(available);
   if(size<min){min=size;edge=available}
  }
  if(!edge){out.push({chosen,free,k});return}
  while(edge){
   const b=edge&-edge;
   edge^=b;free^=b;
   visit(chosen|b,free,k-1)
  }
 }
 visit(0,0x7fffffff,target);
 return out;
}
function gain(rows,mask){
 let s=0;for(const {chosen,free,k} of rows)if(!(chosen&mask))s+=choose(bits(free&~mask),k);
 return s
}
// Reuse the 16 times from round 1, now tested against 1..31.
const start=[[1,32],[1,16],[1,15]];
for(let i=2;i<=14;i++){
 let a=1;while(a*i%31!==1)a++;
 start.push([a,31])
}
const pool=new Map();
for(let v=1;v<=31;v++)for(let j=0;j<v;j++)for(let s of [1,15]){
 const t=[16*j+s,16*v];
 if(t[0]*2<=t[1]&&!pool.has(bad(t)))pool.set(bad(t),t)
}
const masks=[...pool.keys()].sort((x,y)=>bits(x)-bits(y)).filter((x,i,a)=>!a.slice(0,i).some(y=>(x&y)===y));
const times=start.slice();
const trace=[];
while(true){
 const rows=residual(times.map(bad));
 const left=gain(rows,0);
 if(!left)break;
 let best=0,pick;
 for(const m of masks){let g=gain(rows,m);if(g>best){best=g;pick=m}}
 if(!best)throw Error("stalled");
 trace.push([left,pool.get(pick),best]);
 times.push(pool.get(pick))
}
function prune(order) {
 let a=times.slice();
 for(const t of order){const next=a.filter(x=>x!==t);if(!residual(next.map(bad)).length)a=next}
 return a
}
const final=prune(times);

check(trace[0][0]===47805615 && times.length===38 && final.length===32);
check(!residual(final.map(bad)).length);
console.log("remaining, selected time, resolved",trace);
console.log("retained times",final);
function antichain(edges){
 return [...new Set(edges)].sort((a,b)=>bits(a)-bits(b)).filter((x,i,a)=>!a.slice(0,i).some(y=>(x&y)===y))
}
// x=0 encodes a whole interval of radius 1/d; otherwise require x safe at the center.
function grid(d,x=0){
 const edges=[];
 for(let a=0;a*2<=d;a++){
 if(x&&16*Math.min(a*x%d,d-a*x%d)<d)continue;
 let m=0;
 for(let v=1;v<=31;v++){
 const r=a*v%d;
 if(16*Math.min(r,d-r)<d+(x?0:16*v))m|=1<<(v-1)
 }
 edges.push(m)
 }
 return antichain(edges)
}

// Separate decision procedure: pick any member of a shortest unhit edge.
// No exclusions or counting. A disjoint subfamily gives a lower bound.
function canHit(edges,k){
 if(!edges.length)return true;
 let used=0, lower=0;
 for(const e of edges)if(!(used&e)){
   used|=e;
   if(++lower>k)return false;
 }
 let e=edges[0];
 while(e){
   const bit=e&-e;
   if(canHit(edges.filter(m=>!(m&bit)),k-1))return true;
   e^=bit;
 }
 return false;
}
check(!canHit(final.map(bad).sort((a,b)=>bits(a)-bits(b)),15));
check(canHit(start.map(bad),15));
for(let x=0;x<128;x++){
 const edges=grid(2048,x);
 check(!residual(edges,14).length);
 check(!canHit(edges,14));
}
const control=grid(1024,0);
check(canHit(control,14) && gain(residual(control,14),0)===93);
console.log("127 fixed speeds and 1 interval certificate passed; control: 93 misses.");
