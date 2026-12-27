# Certified leap (QR wheel) — measurement

Input provenance: p,q generated for case construction and scoring only.
Transition code receives N only. Moduli [16,9,5,7,11,13], period 720720.
Seed 20261227 for the 2048-bit case. Same cases as REPORT.md.

## Result

The certificate is valid: a skipped x fails x^2-N being a quadratic
residue modulo at least one listed modulus, so x^2-N cannot be a square.
No closed case was skipped; every closed case verified pq=N and matched
the generated pair.

Measured average delta on long runs: 429.01 (skewed large, 100,000 steps,
x advanced 42,901,710) and 500.50 (random balanced 2048-bit, 100,000
steps, x advanced 50,050,705). Allowed density was 0.00233 and 0.00200
respectively, so average delta = 1/density as expected. All 100,000
deltas were > 1 in both long runs; max delta 2008 and 2250.

Closed cases: centre distance 499 closed in 3 checked steps after an
initial jump of 99; distance 4048 in 9 steps; distance 40460 in 152
steps (avg delta 265.7). Distance 4 closed at the initial jump.

## Limit

Speedup is the constant 1/density for the fixed modulus set. The
2048-bit centre distance is about 1.75e303, so at avg delta about 500
the remaining step count is still about 3.5e300. Halving density per
added prime modulus would need roughly log2(1.75e303) ~ 1007 such
moduli to bring step count to order 1, and constructing/finding the
next jointly allowed residue for that modulus set is not free: the
wheel period is the product of the moduli. This is a finite-residue
(N mod m) sieve certificate, exact but constant-factor at fixed moduli.
