# Unstructured-stream residue benchmark source

**Submitted:** 2026-12-20  
**Source:** [`unstructured_stream_benchmark.cpp`](unstructured_stream_benchmark.cpp)

This directory preserves the C++ source supplied for a proposed benchmark. It scans 16 deterministic SplitMix64-derived digit streams, each with 10,000,000 generated decimal digits, and computes residues for the eight axes `{2, 3, 5, 7, 11, 13, 17, 19}`. It then counts pairs with identical residue vectors and estimates a per-stream time for 10 billion digits by linear extrapolation.

## Evidence status

No compiler invocation, compiler/version, platform details, execution transcript, measured elapsed time, or independent rerun was supplied with the source. This repository entry therefore preserves the source but does not claim that it has been built or executed. The 10-billion-digit figure is an estimate printed by the program, not a 10-billion-digit run.

The source's description of the stream as uniformly generated should be interpreted as pseudorandom decimal digits derived from SplitMix64 and reduced modulo 10; this is deterministic and modulo reduction can introduce a tiny distribution bias. The stream seeds are fixed and reproducible, not independent samples in the statistical sense.

The scan retains all stream/axis accumulators, and collision counting builds a map after the scan, so the complete program is not strictly constant-memory. The reported “Memory per stream” is only the residue accumulator size for one stream, not total process memory. A zero collision count would establish only that these 16 generated streams have distinct signatures under these eight selected moduli; it would not prove collision-freedom for other inputs or establish that a 10-billion-digit scan was performed.

For an independent reproduction, record compiler and version, exact build and run commands, operating system and hardware, full unedited output, and measured run time. Treat extrapolations separately from measured results.
