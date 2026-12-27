# AA gate inside a supplied window — measurement 2026-12-27

Input provenance first: p,q were generated for case construction and
scoring only. The code receives N and a supplied window [lo,hi) only.
Centre-containing windows were placed around the generated centre A_N;
that placement is supplied input, not extracted from N. This is not
general N-only recovery.

## Gate measurement

Candidates are a-values inside the window. Axes are prime-modulus
allowed-residue responses. Select scores each remaining axis on the
current remaining candidates (equally spaced subsample above 20,000),
records remaining count, collision pairs, entropy and top-5 ranking at
each step, and holds certification until one a remains and a^2-N=b^2
with pq=N verifies.

- Balanced 60-bit, width 300,000, centre-containing: closed in 14 axes,
  pq=N verified, selection ranking changed after the first selections.
- Skewed (ratio about 99), width 60,000, centre-containing: closed in
  12 axes, verified.
- Random balanced 2048-bit, width 3,000,000, centre-containing: closed
  in 17 axes, centre matched, ranking changed.
- Same 2048-bit N, width 3,000,000 from ceil(sqrt(N)) (centre outside):
  remaining 0 after 17 axes, held, zero false certifications.

Structure satisfied inside the window: colliding candidates held
non-destructively, split by responses, Select ranking rewritten by the
held state (not a static pre-sort), one a passed to a^2-N=b^2 and pq=N,
and no closure when the centre is outside the window.

Caveats, required: scoring computes candidate-axis responses on the held
state before selecting, so it is not purely "select, then observe";
window placement was supplied with the centre known.

## Width scaling (same 2048-bit N, centre-containing)

- Width 3,000,000: 17 axes, 0.27 s, closed, centre matched.
- Width 30,000,000: 21 axes, 1.46 s, closed, centre matched.
- Width 100,000,000: 22 axes, 12.68 s, closed, centre matched.

Axes grow like log2(width), about 1 bit per axis. Time grows with width
in the explicit-candidate implementation; a bitset holds width/8 bytes.

## Acquisition accounting

Centre distance is about 2^1008. A width-10^8 window still leaves about
981 bits of centre-position information. A residue axis supplies about
1 bit, which is the axis-count wall. Window acquisition cost from N was
not lowered by this measurement, and no candidate is claimed for
obtaining a centre-containing window, or an equivalent colliding
candidate state, from N below centre-distance cost. That is the exact
next connection point.

## Files

- experiment.py / results.json — gate measurement
- experiment_scale.py / results_scale.json / REPORT_SCALE.md — width scaling

## Collision state in Select

AA's role, fixed 2026-12-27: without computing or scanning everything
first, autonomously select only the next minimal observation from held
information (address, history, collision), and carry it non-destructively
to closure, holding certification while undetermined. Obtaining a centre
window from general N alone is a separate question of a new observable /
response itself, not a shortfall of this control function.

Collision groups (signature classes of remaining candidates) were held
and entered Select together with survival proportion, without collapsing
to one scalar. All closed, centre matched: balanced 60-bit width
300,000 proportion 14 axes / collision-only 19 / combined 15; skewed
ratio about 99 width 60,000: 12 / 18 / 12; balanced 2048-bit width
3,000,000: 18 / 23 / 18. Combined ranking is rewritten by held collision
state from the second selection, at the proportion axis count.
Files: experiment_collision.py / results_collision.json /
REPORT_COLLISION.md.
