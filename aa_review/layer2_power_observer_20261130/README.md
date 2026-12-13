# AA layer-two known power observer — independent research packet

**Scope:** A predefined exact perfect-power witness is activated only when the previously published two-layer gate returns `UNRESOLVED_GENERATIVE_STRUCTURE`.

**Reproduce on GitHub:** `python -m pip install sympy==1.14.0`, then `python AA_layer2_power_extension_20261130.py` from this directory. The program prints `AA_LAYER2_OBSERVATION_PASS 37 91 oracle 20299` after independent validation and writes a reproducible results JSON.

This script starts from the full original PR #7 audit functions, and adds a separate classical power observer. Compare with [the original PR #7](https://github.com/Hironori-Sushiki-S11/RSA-2048-Collapse-S11/pull/7) as a distinct task. A matching modular residue contains neither the power witness nor any factor oracle; integer `N` is deliberately retained. The result is **not an AA-exclusive discovery**, not a novel prime/factor algorithm, and not general unknown-semiprime structure recognition.

**Evidence:** 19,999 integers for axes 2..40 and axes128; 37 and 91 additional composite witnesses respectively; no false certificate on oracle checks, independent `sympy.perfect_power` tested on 20,299 inputs. An external AI review and a GitHub Action reproduction are separate statuses.

For cost and other cases, see the [Japanese report](AA_layer2_power_observer_report_20261130.md). Its benchmark came from a separate standalone implementation; re-measure separately before making performance claims. PR #7 and `main` remain unchanged by this branch.
