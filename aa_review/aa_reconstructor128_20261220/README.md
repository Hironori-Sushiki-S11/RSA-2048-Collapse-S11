# AAReconstructor128 External Audit Artifact

This directory contains the bounded C++ reconstruction experiment,
updated after external audit. It recursively assembles decimal digits of candidate factors of
`N`, pruning when the partial product exceeds `N` or the smaller factor
exceeds `floor(sqrt(N))`. It is an experimental artifact, not a claim of
general-purpose factoring, RSA key recovery, or a demonstrated performance
advantage. Despite the class name, it does **not** implement the fixed five
axes `{2, 3, 5, 7, 11}` or read a retained AA observation/address ledger;
it uses decimal digit constraints and bounded recursive candidate search.

## Usage (blind harness)

The true factors are never passed to the search. `N` is given on the
command line or read from stdin; the node limit is configurable.

```sh
g++ -std=c++17 -O2 -Wall -Wextra -pedantic AA_reconstructor128.cpp -o AA_reconstructor128
./AA_reconstructor128 1000036000099                 # N as argument
./AA_reconstructor128 1000036000099 --node-limit 5000000
echo 1000036000099 | ./AA_reconstructor128 -        # N from stdin
./AA_reconstructor128 --fixtures                    # original 4 fixtures
./AA_reconstructor128 --self-test                   # congruence/parser/isqrt checks
```

Output is one machine-readable line, e.g.
`result=RECONSTRUCTED N=... p=... q=... nodes=... elapsed_ms=...`.

Exit codes distinguish the outcomes:

| Exit | Meaning |
|---:|---|
| 0 | factor pair found (`RECONSTRUCTED`) |
| 1 | search exhausted without a pair (`NOT_FOUND`) |
| 2 | node limit reached (`ABORTED_NODE_LIMIT`); unexplored space remains |
| 3 | input/usage error (non-decimal, negative, above `2^128 - 1`, bad option) |

A node-limit abort or `NOT_FOUND` is not evidence that no factorization
exists.

## Scope and limitations

- **Units-digit restriction (corrected):** both candidate factors start
  with a nonzero units digit, so a factor pair in which a factor is a
  multiple of 10 is not directly represented. This does *not* exclude
  factors divisible by 2 or by 5 in general: units digits 2, 4, 5, 6, 8
  are all tried (e.g. `2000006 = 2 x 1000003` is reconstructed).
- **Range:** digit positions 0..37 are searched, so factors `>= 10^38`
  are not constructed. Although `unsigned __int128` holds some 39-digit
  values, the full 39-digit range is not covered. Inputs above
  `2^128 - 1` are rejected as input errors. Candidate arithmetic is
  overflow-checked, and the exact-product test uses division, so no
  intermediate wraps.
- **No primality guarantee:** a returned pair is only checked to multiply
  to `N`. Either factor may be composite (e.g. `441` returns `21 x 21`).
- **Fixture bias:** the four bundled fixtures are all 13-digit products
  (about 40 bits) whose factors lie near powers of ten and contain many
  zero digits. Digits are tried in ascending order, so these fixtures are
  much easier than random balanced semiprimes of the same size and are not
  evidence of scaling. See `REPORT.md` for blind random measurements:
  at a 2,000,000-node limit, random balanced semiprimes succeeded
  20/20 at 11 and 13 digits, 3/20 at 15 digits, and 0/20 at 17 digits.
- **Exponential branching remains:** `dq` is now solved directly from the
  digit congruence instead of scanning 100 `(dp, dq)` pairs per node, but
  for units digits coprime to 10 each `dp` still yields exactly one `dq`,
  so the tree still grows by roughly a factor of 10 per digit until
  magnitude pruning engages near `sqrt(N)`. Total work is on the order of
  `10^(D/2)` nodes for a `D`-digit `N`. Multiprecision types alone do not
  change this.
- The program uses compiler-specific `unsigned __int128`; `-pedantic`
  warns about it. That warning is expected.

## Tests

```sh
python3 run_tests.py           # fixtures, blind random semiprimes, edge cases
python3 run_scaling_extra.py   # 15-digit cases re-run with a 20M node limit
```

`run_tests.py` generates random balanced semiprimes (seed 20261221) but
passes only `N` to the binary; the known factors are used solely to verify
the output. Raw results are in `results.json` and `scaling_extra.json`;
the audit summary is in `REPORT.md`.

## External review questions

1. Does each digit-level pruning condition preserve every valid factor pair
   in the supported input domain (nonzero units digits, factors `< 10^38`)?
2. Are the node-limit and `NOT_FOUND` states reported without implying
   exhaustive failure?
3. Are integer-width, square-root, and multiplication bounds valid across
   the stated domain?
4. How does total work compare with a clearly specified baseline on the
   same inputs, including setup and verification?
