# Second-layer Select on full gradation bins

Provenance first: full gradation delta in [0, 0.5 log N], no supplied
centre range, input N only, p,q generation/scoring only.
60/256-bit, 5 cases each, 200 bins.

First layer: 20 nodes distinguish all 200 bins (groups 200) in all
10 cases. Identification / non-destructive retention.

Second layer: pending-edge displacement vector between neighbouring
bins retained. Additive edge-variation score reproduced static ranking
exactly (ranks 0,1,2,...), i.e. not state-driven Select.
State-dependent gain (diminishing return per pending edge,
sqrt(pending+add)-sqrt(pending)) rewrote selection ranking in all
10 cases: chosen axes' static ranks e.g. 6,0,7,1,5,10,22,3,8,9
(60-bit case 0) and 0,6,5,2,12,9,1,3,24,18 (256-bit case 2).

Scope: Select ranking rewrite from held pending-edge state measured.
Centre-bin identification is not claimed by this measurement.
