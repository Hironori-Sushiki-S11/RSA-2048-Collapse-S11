# Small semiprime reconstruction: submitted summary

**Date:** 2026-12-20  
**Repository:** `Hironori-Sushiki-S11/RSA-2048-Collapse-S11`

This page preserves the benchmark summary supplied for publication. No implementation source, source revision, command line, raw execution transcript, environment details, or measured elapsed times were supplied. Accordingly, the reported reconstruction outcomes and node/pruning counts are recorded claims; this page does not independently reproduce or audit them. The elapsed-time fields below are retained as submitted placeholders.

The test headings say 8, 10, 12, and 14 digits, while the corresponding `N` values have 7, 9, 11, and 13 decimal digits. The basis for those headings was not provided.

## Submitted output

```text
=== Test 1: 8-digit semiprime ===
  N        = 1022117 (true: 1009 x 1013)
  Result   = RECONSTRUCTED
  Recovered= 1009 x 1013 (exact check: OK)
  Nodes    = 453 | Scale pruned: 3732 | Overshoot pruned: 303
  Elapsed  = (実行環境に応じた計測値) ms

=== Test 2: 10-digit semiprime ===
  N        = 100160063 (true: 10007 x 10009)
  Result   = RECONSTRUCTED
  Recovered= 10007 x 10009 (exact check: OK)
  Nodes    = 2986 | Scale pruned: 24820 | Overshoot pruned: 2002
  Elapsed  = (実行環境に応じた計測値) ms

=== Test 3: 12-digit semiprime ===
  N        = 10002200057 (true: 100003 x 100019)
  Result   = RECONSTRUCTED
  Recovered= 100003 x 100019 (exact check: OK)
  Nodes    = 15118 | Scale pruned: 125999 | Overshoot pruned: 10001
  Elapsed  = (実行環境に応じた計測値) ms

=== Test 4: 14-digit semiprime ===
  N        = 1000036000099 (true: 1000003 x 1000033)
  Result   = RECONSTRUCTED
  Recovered= 1000003 x 1000033 (exact check: OK)
  Nodes    = 150609 | Scale pruned: 1255408 | Overshoot pruned: 100002
  Elapsed  = (実行環境に応じた計測値) ms
```

## Evidence needed for reproducibility

To reproduce the algorithmic results and performance counters, provide the implementation and exact revision, invocation command, complete unedited run output, runtime and hardware details, and actual elapsed times. This summary alone is not an independent external review.