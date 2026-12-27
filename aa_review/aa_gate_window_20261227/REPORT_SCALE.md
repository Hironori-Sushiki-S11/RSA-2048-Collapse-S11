# Gate window-width scaling — measurement

Input provenance first: p,q generated for case construction and scoring
only. Code receives N and a supplied centre-containing window only;
placement around the generated centre A_N is supplied input, not extracted
from N. Not general N-only recovery.

## Result (random balanced 2048-bit, seed 20261227)

- Width 3,000,000: closed in 17 axes, 0.27 s, centre matched.
- Width 30,000,000: closed in 21 axes, 1.46 s, centre matched.
- Width 100,000,000: closed in 22 axes, 12.68 s, centre matched.

Selection ranking changed in all cases (9, 15 and 12 selections whose
initial rank differed from step index). Axes grow like log2(width):
each axis removes about 1 bit of candidate uncertainty inside the window.
Time grows with width because candidate offsets are held explicitly in
this implementation; a bitset representation holds width/8 bytes instead.

## Acquisition accounting

Centre distance for this N is about 2^1008. A width-10^8 window is about
2^26.6, so locating such a window still needs about 981 bits of position
information about A_N. A residue axis supplies about 1 such bit, which is
the axis-count wall already recorded. No candidate is claimed here for
obtaining the centre-containing window, or an equivalent colliding
candidate state, from N below centre-distance cost. Inside the supplied
window, the gate structure operates as measured.
