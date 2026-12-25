# Modular Constraints on a Fermat Center

This is a separate experiment. It does not modify the existing
`aa_measure_separated_20261224/experiment.py`, PR #43 records, or PR #46 files.

## Reproducible input

`public_modulus.txt` contains the full decimal public modulus N. The exact
canonical-decimal SHA-256 is
`d9f52b541166b72d383fc9f18eeb24168294f0bcfd7063383d60ed4c899d951e`.
The file-byte SHA-256, including its final newline, is
`ac7d032812e1bf8ad684b186f48d2920afb7648d838f99dd6444a6bb6975e1f9`.
N is 617 decimal digits (2048 bits).

## Constraint method

For a semiprime N = p*q with odd p and q, the center
`a=(p+q)/2` satisfies `a^2-N=((p-q)/2)^2`. For each selected prime modulus m,
the script derives the admissible residue labels r modulo m for which
`(r^2-N) mod m` is a quadratic residue. It ranks moduli by their exact
admissible-residue fraction, then combines the independent residue-class
counts using the Chinese remainder theorem's product rule.
The script also computes a strict lower bound on the number of values in the
universal center interval `[ceil(sqrt(N)), floor((N+1)/2)]` that satisfy these
modular constraints: each compatible residue class occurs at least
`floor(interval_length / combined_modulus)` times. This is a count from the
periodic constraint representation, not by listing or scanning center values.

Only small residue labels (modulo primes at most 97) are counted. The script
does not generate candidate center integers, a candidate list, or a fixed
range; it never scans `a` values in sequence. It uses Python standard-library
arbitrary-precision integers and does not call any factorization library.

This constructs necessary modular constraints, not a factorization method.
The observations do not provide a direction or distance scale, nor do they
select a unique integer center from the compatible CRT classes. Therefore the
script reports `verified: false` unless a center is actually derived and
passes the exact product check; no such derivation is attempted here.

Run from the repository root:

```bash
python3 aa_review/aa_modular_center_constraints_20261225/derive_constraints.py \
  --expected-sha256 d9f52b541166b72d383fc9f18eeb24168294f0bcfd7063383d60ed4c899d951e \
  --axes 12
```

## Recorded result

For the bundled 2048-bit N, the run selected axes
`[3, 11, 37, 41, 43, 53, 79, 89, 97, 83, 73, 71]` and formed a combined
modulus of 65 bits with `4,623,086,576,908,800` compatible CRT residue
classes. Even within the universal center interval, the periodic constraints
leave a proven lower bound of `2,034` bits worth of admissible integer values.
No center candidate was enumerated or verified (`verified: false`); the
modular constraints alone do not recover the center. The recorded derivation
took about 0.0014 seconds in this environment.
