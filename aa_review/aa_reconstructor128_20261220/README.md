# AAReconstructor128 External Audit Artifact

This directory publishes a bounded C++ experiment for independent inspection. The program accepts a product `N` in its constructor and recursively assembles decimal digits of candidate factors, pruning when their partial product exceeds `N` or the smaller factor exceeds `floor(sqrt(N))`. It stops after 2,000,000 visited nodes.

## Scope and limitations

- The test cases construct `N` from known factor fixtures in `run_test`; those factors are printed for comparison. The reconstructor itself receives only `N`.
- Despite the class name, this source does **not** implement the fixed five axes `{2, 3, 5, 7, 11}` or read a retained AA observation/address ledger. It uses decimal digit constraints and bounded recursive candidate search.
- Both candidate factors start with a nonzero units digit, so factors divisible by 2 or 5 are not covered. The loop also stops at digit position 37; although `unsigned __int128` can hold some 39-digit values, the search does not process that full range.
- Returned factors are only checked to multiply to `N`; the program does not test whether either factor is prime.
- The program uses compiler-specific `unsigned __int128`. A node-limit abort or `NOT FOUND` is not evidence that no factorization exists.
- This is an experimental artifact, not a claim of general-purpose factoring, RSA key recovery, or a demonstrated performance advantage.

The original test labels described the inputs as “14 digits”; that was inaccurate. All four products in this artifact have 13 decimal digits, and the labels here are corrected.

## Reproduce

With GCC or Clang on a platform supporting `unsigned __int128`:

```sh
g++ -std=c++17 -O2 -Wall -Wextra -pedantic AA_reconstructor128.cpp -o AA_reconstructor128
./AA_reconstructor128
```

The compiler may warn that `unsigned __int128` is a non-standard extension. Output includes the node count, pruning counts, elapsed time, and an exact product check for any returned pair.

In one GCC `-O2` run, all four supplied fixtures were reconstructed and passed the product check. Visited-node counts were 150,609; 301,438; 453,112; and 1,536, respectively. Timings are machine-dependent and are not a benchmark claim.

## External review questions

1. Does each digit-level pruning condition preserve every valid factor pair in the supported input domain?
2. Are the node-limit and `NOT FOUND` states reported without implying exhaustive failure?
3. Are integer-width, square-root, and multiplication bounds valid across the stated 128-bit domain?
4. How does total work compare with a clearly specified baseline on the same inputs, including setup and verification?
