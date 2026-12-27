# Sequential leap transition — measurement

Input provenance: p,q were generated for case construction and scoring only.
The transition code receives N only. Seed 20261227 for the 2048-bit case.

## Result

In every case delta_t was exactly 1 at every step (delta_gt1_count = 0),
including balanced cases that closed, skewed cases that closed, a large
skewed case held at 100,000 steps, and a random balanced 2048-bit case
held at 100,000 steps. Closed cases verified pq=N and matched the
generated pair. Step count t equalled A_N - ceil(sqrt(N)) in closed cases,
identical to fixed +1 Fermat scanning.

## Why delta_t is always 1

r = x^2 - N < x^2, so s = floor(sqrt(r)) <= x-1.
gap = (s+1)^2 - r <= 2s+1 <= 2x-1 < 2x, and gap >= 1.
Therefore delta = ceil(gap / (2x)) = 1 always, before closure.

kappa also telescopes: sum of (new_s - s) over steps is final s minus
initial s, so it adds no information beyond the current s.

## Consequence

Each step does obtain a new response r_{t+1} from N, but the transition
never leaps. It is fixed +1 Fermat scanning written through (r_t, s_t).
A genuine leap delta_t > 1 requires a certificate that every skipped
x cannot satisfy x^2 - N = b^2; the gap to the next square alone cannot
supply that certificate, because the next integer x is already the
smallest move that reaches or passes that square boundary in r.
