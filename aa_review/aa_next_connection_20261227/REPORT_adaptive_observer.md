# AdaptiveObserver (held-information Select) — measurement

Input provenance: p,q generated for case construction and scoring only.
Observer receives N only. Candidate axes: first 50 odd primes, 20 steps.
Seed 20261227 for the 2048-bit case.

## Result

All cases held, centre satisfied every accumulated constraint (no false
exclusion). 20 axes reduced density by 20.81-21.36 bits, about 1.01-1.32
bits per axis. The 2048-bit centre distance is 1008 bits, so density
reduction alone would need on the order of 1000 such axes to reach one
expected candidate in that interval.

## What Select actually did

Selected order exactly equalled sorting all candidate axes by score
before any observation, in all three cases. The score depends only on
m and N mod m; accumulated constraints and collisions do not enter it,
except that used axes are skipped. No collisions were recorded, because
no prime axis had zero reduction. So history is retained non-destructively
and held is respected, but selection is a static ordering, not yet
collision-driven adaptation of the PureAA v2 kind, where indistinguishable
candidates forced a jump to another axis.

Score is also not cost-normalised: with a mixed candidate set including
720720, that composite axis scored 8.70 bits and was selected first,
ahead of every prime axis at about 1 bit. Candidate-set design, not
held information, decides that jump.

## Missing closure connection

Constraints restrict a modulo each m_i, i.e. a lies in a union of CRT
residue classes modulo M = product m_i. They do not name a. Connecting
them to a^2-N=b^2 without stepping requires producing the a in those
classes inside the centre interval; the number of class combinations is
the product of allowed counts, and sieving the interval costs its width
times density. At about 1000 axes the expected remaining count reaches
order 1, but constructing/finding that residue combination is the wall,
exactly as with the QR wheel period.
