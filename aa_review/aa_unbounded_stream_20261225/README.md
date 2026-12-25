# Unbounded Streaming Residue Search

This is a separate experiment. It does not modify
`aa_review/aa_measure_separated_20261224/experiment.py` or the PR #43 audit.

## Reproducible input

`public_modulus.txt` contains the complete decimal public modulus used by this
experiment. It is a freshly generated RSA-2048 public N; only N was retained.
No private key or factor is included.

- Decimal digits: 617
- Bit length: 2048
- SHA-256 of the canonical decimal digits (no whitespace or newline):
  `d9f52b541166b72d383fc9f18eeb24168294f0bcfd7063383d60ed4c899d951e`
- SHA-256 of the checked-in file bytes (including its final newline):
  `ac7d032812e1bf8ad684b186f48d2920afb7648d838f99dd6444a6bb6975e1f9`

## Search method

`verify_stream.py` uses Python's arbitrary-precision integers and the standard
library only. It ranks prime moduli from 3 through 1999 by their exact
quadratic-residue retention rate, with smaller moduli breaking ties. It then
streams `a = ceil(sqrt(N)), ceil(sqrt(N))+1, ...` one candidate at a time.
Each candidate is tested against the ranked modular observations; candidates
passing every available axis are checked exactly with
`(a-b)(a+b) = N`, where `b = isqrt(a*a-N)`.

There is no finite candidate window and no candidate list. The configurable
wall-clock limit is a safety stop, not a search bound; if reached, the script
reports `status: time_limit`, the number scanned, and `verified: false`.
The axis ranking is an exact residue-density ordering, not the finite-corpus
greedy scoring policy in the other experiment.

Run from the repository root:

```bash
python3 aa_review/aa_unbounded_stream_20261225/verify_stream.py \
  --expected-sha256 d9f52b541166b72d383fc9f18eeb24168294f0bcfd7063383d60ed4c899d951e \
  --max-seconds 10
```

The modulus is already recorded, so no key generation or factorization package
is needed to reproduce the run.
Verify the bundled artifact hashes from this directory with
`sha256sum -c SHA256SUMS.txt`.

## Recorded run

`observed_run.json` records a 10-second run on the bundled N and the exact
source revision. It scanned 5,808,128 consecutive candidates, reached 22 of
the 302 ranked axes, and observed zero candidates passing all reached axes.
The time limit stopped the unbounded stream; no exact factor verification was
reached (`verified: false`). The precise number scanned can vary with runtime
performance, while the input modulus and its hash remain fixed.

A small known test value `N=1022117` completed in one candidate and returned
`verified: true` (`a=1011`); this only checks that the streaming predicate and
exact square-difference verifier can succeed on a close-factor example.
