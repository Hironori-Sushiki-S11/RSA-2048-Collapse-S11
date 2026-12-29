"""Render the decimal cell at step 92 using only trace.csv and the standard library."""
import csv
from fractions import Fraction as F
from pathlib import Path

root=Path(__file__).resolve().parent
with (root/'trace.csv').open() as f:
    row=next(x for x in csv.DictReader(f) if x['step']=='92')
lo=F(int(row['inner_lo']),10**100)
hi=F(int(row['outer_hi']),10**100)
unit=10**55
origin=int(lo*unit)


def cell(b):
    q=b**int(row['k'+str(b)])
    return F(int(lo*q),q),F(int(lo*q)+1,q)


def x(v):
    return 310+360*float(v*unit-origin)


binary,seven=cell(2),cell(7)
combined=(max(binary[0],seven[0]),min(binary[1],seven[1]))
lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 384" width="1000" height="384">',
       '<rect width="1000" height="384" fill="#f7fafc"/>',
       '<g font-family="sans-serif" fill="#17314b" font-size="21">',
       '<text x="38" y="42" font-size="25" font-weight="bold">AA-π  /  04     •     Step 92</text>',
       '<rect x="310" y="62" width="360" height="267" fill="#d9f2e9"/>',
       '<text x="490" y="92" text-anchor="middle">55th decimal digit = 9</text>']
for xi,lab in [(310,'0'),(670,'1')]:
    lines.append(f'<path d="M{xi} 62v267" stroke="#226150" stroke-dasharray="5 4" stroke-width="2"/>')
    lines.append(f'<text x="{xi}" y="358" text-anchor="middle">{lab}</text>')
for j,(label,interval,color) in enumerate([('Base 2',binary,'#2a63ab'),('Base 7',seven,'#b04620'),
                                           ('Intersection',combined,'#006657'),('Polygon',(lo,hi),'#412c61')]):
    y=130+j*56
    a,b=map(x,interval)
    lines.append(f'<text x="38" y="{y+7}">{label}</text>')
    lines.append(f'<path d="M{a:.4f} {y}H{b:.4f}" stroke="{color}" stroke-width="10"/>')
    for xi in (a,b):
        lines.append(f'<circle cx="{xi:.4f}" cy="{y}" r="6" fill="white" stroke="{color}" stroke-width="3"/>')
lines+=['</g>','</svg>']
(root/'step92.svg').write_text('\n'.join(lines)+'\n')
