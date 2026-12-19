from pathlib import Path
import json
data=[[g,i,y,w] for g,i,x,y,w,*_ in map(json.loads,open("ring.jsonl"))]
html="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AA 11｜向きと巻き数</title>
<style>body{font:16px/1.6 sans-serif;background:#0e2032;color:#eff8ff;margin:18px auto;padding:0 16px;max-width:620px}h1{font-size:1.5em}button,select{color:white;background:#1a3a55;border:1px solid #6695ab;border-radius:9px;font-size:16px;padding:8px;margin:3px}strong{color:#71ead5;font-size:1.22em}small{color:#b7cfde}svg{max-height:345px;width:100%}</style>
<small>AA 第11回　／　12点の環・終了時</small><h1>順番を逆にすると、何が変わる？</h1>
<button onclick="pick(0)">0周</button><button onclick="pick(1)">＋1周</button><button onclick="pick(-1)">−1周</button><button onclick="pick(-2)">−2周</button><br>
<select id="trial"></select><button onclick="flip()">順番を反転</button>
<svg viewBox="-163 -163 326 326" id="plot"></svg>
<div id="summary"></div>
<p>大きい円の上を時計回りにたどります。小さな円の針は位相、数字は円を4等分した住所です。隣への変化を足し、4で割ると巻き数が出ます。</p>
<p>順番を反転しても、同じ12本の針なので集中度 R は変わりません。ねじれがあるとき、巻き数は符号が逆になります。</p>
<script>
let D=DATA,rev=false,$=i=>document.getElementById(i),t=$('trial');
D.forEach((r,i)=>t.add(new Option(r[0]+' #'+r[1],i)))
function pick(w){rev=false;t.value=D.findIndex(r=>r[3]==w);show()}
function flip(){rev=!rev;show()}
function show(){
let z=D[+t.value],a=z[2].slice(),M=Math,P=M.PI;
if(rev)a.reverse()
let q=a.map(x=>(M.floor(x*2/P)%4+4)%4),d=q.map((v,i)=>(q[(i+1)%12]-v+5)%4-1),w=d.reduce((a,b)=>a+b,0)/4;
if(w!==(rev?-z[3]:z[3])||d.includes(2))throw Error();
let s='<circle r="118" stroke="#6c97ae" fill="none"/>',X=0,Y=0;
a.forEach((x,i)=>{X+=M.cos(x);Y+=M.sin(x);let u=i*P/6,dx=M.sin(u),dy=-M.cos(u);
s+='<g transform="translate('+118*dx+' '+118*dy+')"><circle r="18" fill="#15354a" stroke="#70b8ca"/><path stroke="#71ead5" stroke-width="3" d="M0 0L'+14*M.sin(x)+' '+(-14*M.cos(x))+'"/><text text-anchor="middle" x="'+31*dx+'" y="'+(31*dy+5)+'" fill="white">'+q[i]+'</text></g>'})
$('plot').innerHTML=s+'<text text-anchor="middle" fill="#71ead5" y="0" font-size="21">巻き数 '+w+'</text><text text-anchor="middle" fill="white" y="26">R = '+(M.hypot(X,Y)/12).toFixed(5)+'</text>'
$('summary').innerHTML='<strong>'+(rev?'逆順':'元の順')+'</strong>　隣同士の差<br>'+d.map(x=>x>0?'+1':x).join('　')}
t.onchange=show;pick(1)
</script></html>"""
Path("AA_spatial_11.html").write_text(html.replace('DATA',json.dumps(data)))
