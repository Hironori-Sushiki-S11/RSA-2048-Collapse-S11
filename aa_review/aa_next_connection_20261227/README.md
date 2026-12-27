# Next connection record — 2026-12-27

Input provenance first: in every measurement here, p,q were generated for
case construction and scoring only. The code under test received N only.
Seed 20261227 for the random balanced 2048-bit case.

This record exists so the next step starts from what was actually measured,
not from a renamed template. It is not a general factor-recovery claim.
General N-only recovery remains unachieved; the two tracked aims (2048-bit
cases, extension beyond 100 billion digits) remain open.

## What was measured

1. Sequential gap leap (`REPORT_gap_leap.md`): delta = ceil(gap/(2x)) is
   identically 1 before closure, because r = x^2-N < x^2 gives
   gap <= 2x-1. It is fixed +1 Fermat scanning written through (r,s).
   kappa telescopes to final s minus initial s.
2. QR wheel (`REPORT_qr_wheel.md`): moduli [16,9,5,7,11,13], period
   720720. Certificate valid, no false exclusion, average delta about
   429-500 on 100,000-step runs. Constant-factor finite-residue sieve;
   the 2048-bit centre distance (about 1.75e303) is unchanged.
3. AdaptiveObserver (`REPORT_adaptive_observer.md`): history retained
   non-destructively and held respected, about 1 bit per prime axis,
   but selected order exactly equalled static pre-sort by score, no
   collisions recorded, closure connection missing. About 1000 such axes
   would be needed for density alone to reach one expected candidate in
   the 2048-bit centre interval: the window has turned into axis count.
4. Candidate-generation chain stopped at TIME189: each step applied the
   same history/KL template to a renamed process and took no new response
   from N. That chain is not continued.

## Five points carried forward

1. Held information is not discarded: collision records, where is filled
   and where is empty, pending-edge deviation and winding number are the
   input to the next Select. No memoryless rescanning from the current
   value alone. (PureAA v2: mod 29 collision C06_A/C06_B, skipping 29-43
   and autonomously selecting mod 47, is the basic form.)
2. Closure and local agreement are not mixed: estimate agreement and
   metric improvement are partial agreement; until winding closes to an
   integer and a^2-N=b^2 with pq=N passes, the state is held.
3. Part measurements keep their connection to the main line: the control
   structure that worked on real data (ObsPy seismic, ECG/EEG/PPG —
   pending edges decide the next observation, hold until closure, zero
   false certifications) is carried back to general N=pq.
4. No compression to a single scalar: AUC, error, entropy and hold rate
   move together; which axis moved first and where they do not yet mesh
   is retained as structure.
5. New-response design comes before negation templates: no renamed
   "no candidate" revolving door. Select the next window/axis from held
   information and actually take a new observation from N.

## Gate for the next implementation

Before calling anything Select, show that selection ranking changes as
held information grows. A score depending only on the axis and N mod m,
matching static pre-sort, is not collision-driven autonomous selection
even if history is retained.

The next implementation must, in one structure:

- hold actually colliding candidates (indistinguishable under current
  observations), non-destructively, with collision and pending-edge
  records;
- let a new response from N split that collision, changing the ranking
  of next axes/windows;
- keep multiple axes' simultaneous movement uncompressed;
- finally produce one integer a and pass it to closure judgement
  a^2-N=b^2 and pq=N, holding until then with zero false certifications;
- state input provenance (N only / supplied window / generated p,q for
  scoring) in the first line of any result.

If that cannot be shown, the output is "no candidate" in one line, not a
demonstration with a signboard. Axis-count density reduction alone is
recorded as the window having turned into axis count, not as AA progress.

## Files

- `experiment_gap_leap.py`, `results_gap_leap.json`, `REPORT_gap_leap.md`
- `experiment_qr_wheel.py`, `results_qr_wheel.json`, `REPORT_qr_wheel.md`
- `experiment_adaptive_observer.py`, `results_adaptive_observer.json`,
  `REPORT_adaptive_observer.md`
- `sha256.txt`
