// Run with node verify.mjs. All arithmetic below is exact at these bounds.
function check(ok) { if (!ok) throw Error("certificate failed"); }
function bad(B, [a,d]) {
  const out=[];
  for (let v=1;v<=B;v++) {
    const r=v*a%d;
    if (16*Math.min(r,d-r)<d) out.push(v);
  }
  return out;
}
function verify(B,times) {
  const seen=new Set();
  check(times.length===16);
  for (const t of times) {
    const blocked=bad(B,t);
    for (const v of blocked) { check(!seen.has(v)); seen.add(v); }
    console.log(t.join("/"),blocked);
  }
}
verify(20,[[1,16],[1,22],[2,22],[11,23],[2,24],[6,25],[8,25],[2,26],
           [5,26],[2,28],[4,29],[5,29],[11,29],[2,30],[3,31],[2,18]]);
const times=[[1,32],[1,16],[1,15]];
for(let i=2;i<=14;i++){
  let a=1;
  while(a<31 && a*i%31!==1) a++;
  check(a<31);
  times.push([a,31]);
}
verify(30,times);
// Every open cell has a boundary where the bad set can only shrink.
// Scan both signs of v*t = integer +/- 1/16, including the wrap at 0.
const small=new Set();
for(let v=1;v<=31;v++) for(let j=0;j<v;j++) for(const s of [1,15]){
  const b=bad(31,[16*j+s,16*v]);
  if(b.length<=2) small.add(b.join(","));
}
const pairs=[...small].filter(s=>s.includes(","));
check(!small.has("") && small.has("16") && small.size===pairs.length+1);
for(const [v,forced] of [[31,"1,31"],[30,"15,30"],[17,"15,17"]]){
  const options=pairs.filter(s=>s.split(",").includes(String(v)));
  check(options.length===1 && options[0]===forced);
}
console.log("B=31: only singleton {16}, forced pairs verified.",pairs.length);

// Explicit candidate groups for the small worked example in section 5.
const speeds=[1,2,3,4,5,6,7,8,9,10,11,12,13,14,16];
function score(a){
  return speeds.filter(v=>Math.min(a*v%32,32-a*v%32)<2).length;
}
let group=Array.from({length:16},(_,i)=>2*i+1);
const sum=g=>g.reduce((s,a)=>s+score(a),0);
check(sum(group)===14);
for(let bit=2;bit<32;bit*=2){
  const left=group.filter(a=>!(a&bit)), right=group.filter(a=>a&bit);
  group=sum(left)<=sum(right)?left:right;
  check(sum(group)<group.length);
}
check(group.length===1 && score(group[0])===0 && score(15)===0);
console.log("Selected numerator",group[0]);
