# Independent review: AA-L2C1–AA-L2C5 (2026-11-30)

Freeze the exact head SHA and source SHA. Assess the following five claims separately as SUPPORTED / CONTRADICTED / NOT ESTABLISHED / NOT ASSESSED. Do not treat CI success as independent mathematical review.

| ID | Frozen claim |
|---|---|
| AA-L2C1 | For the predeclared constrained families Pp: N=a^p and Dd: N=u(u+d), the modular exclusion conditions are sound necessary conditions. A true in-scope generation hypothesis is never incorrectly rejected. |
| AA-L2C2 | Greedy q selection uses surviving hypotheses and public q arithmetic, never an unobserved target residue N mod q, target factor pair, or primality oracle. It maximizes the predicted number of hypothesis exclusions *under uniform modular residues*, not guaranteed actual removals. |
| AA-L2C3 | Seed 20261130, five corpora of total 2,374 integers, and three policies yield identical selected axes and remaining hypotheses between cached AA residues and direct residues, with 0 invalid exclusions against the independently generated in-scope positive truths. The deterministic output hash is reproducible. |
| AA-L2C4 | At most three new axes beyond held primes 3,5,7,11,13: reported greedy selection eliminates more *predefined constrained hypotheses* than ascending / seeded-random choices on random and positive corpora, but costs more Python Select time; adversarial modular aliases yield 0 additional exclusions. |
| AA-L2C5 | This is shared observation of one saved residue across two constrained hypothesis families, **not** unknown factor retrieval, new primality proof, unconstrained u*v structural classification, autonomous discovery of the hypothesis family, or demonstrated AA-only speed superiority. Prior finite-corpus AA results remain separate. |

Required audit: prove each necessary condition and expectation formula independently; verify no unobserved q is inspected during selection; distinguish corpus construction and validation-only true labels from Select inputs; compare exact same axes, budget, final test, total time and state cost; inspect adversarial modular aliases; submit direct executed logs and counterexamples. No favorable verdict is preassigned.
