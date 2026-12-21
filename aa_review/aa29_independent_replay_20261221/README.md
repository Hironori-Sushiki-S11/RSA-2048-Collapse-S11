# AA29 independent replay and AA evaluation records (2026-12-21)

This directory publishes the independent full-scale replay of AA29 and the
AA evaluation records fixed on 2026-12-21. It resolves the public report's
"independent third-party decoder replay is pending" status
(`docs/AA29_10B_DOCKING_20261217.md`).

## Contents

- `AA29_REPLAY_REPORT.md` — independent verification report: archive
  SHA-256 match, manifest re-verification (1,000 tiles, coverage
  0..10,000,000,000, wrong=0, ledger hash match), and full re-execution of
  all 1,000 tiles / 10 billion decimal digits with zero field differences
  against the original manifest (except execution-mode fields on 50 tiles).
- `manifest_check.json`, `replay_check.json` — machine-readable check results.
- `AA_ADJUDICATION_PROTOCOL.md` — AA claim adjudication sheet (A/B/C),
  evaluation principles, and common 8-item criteria.
- `AA_PORTFOLIO_REPORT.md`, `AA_PORTFOLIO_V2_REPORT.md` — blind tests of
  group-family (p-1 / p+1 / ECM) portfolio allocation.

## Accounting caveats

- The AA29 series is a seeded synthetic decimal series held by a Sensor that
  answers scan/observe queries; observer responses count as input information.
- This is not restoration of arbitrary external input and not prime
  factorization.
