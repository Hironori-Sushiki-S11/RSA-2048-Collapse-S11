"""AA-pi 02. Angles in turns and times in seconds. Standard library only."""
import csv
import json
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
LAPS = 5
OFFSETS = 120
RATES = (1, 2, 3, 4, 6, 12, 24)
LEVELS = ("exact", "2", "3", "4", "6", "12", "24", "48", "refine")


def sample(phi, t, mode):
    """Observation contains no unwrapped angle or turn counter."""
    if mode == "exact":
        return phi
    bins = 3 * 2 ** min(int(t), 4) if mode == "refine" else int(mode)
    return F(2 * int(phi * bins) + 1, 2 * bins)


def crossings(series):
    """Assume shortest signed step. Abstain on a tied half-turn."""
    count = 0
    for a, b in zip(series, series[1:]):
        delta = b - a
        if abs(delta) == F(1, 2):
            return None
        count += int(delta < -F(1, 2)) - int(delta > F(1, 2))
    return count


def main():
    times = [F(i, 12) for i in range(61)]
    angles = [t % 1 for t in times]
    trace = []
    for i, (t, a) in enumerate(zip(times, angles)):
        row = [t, a, crossings(angles[:i+1]), sample(a, t, "refine")]
        trace.append(row)
    with (OUT / "trace.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["t_seconds", "phase_turns", "inferred_signed_crossings", "refined_midpoint"])
        writer.writerows(trace)

    summary = []
    for rate in RATES:
        ts = [F(i, rate) for i in range(rate * LAPS + 1)]
        obs = [(sign, [(F(k, OFFSETS) + sign * t) % 1 for t in ts])
               for sign in (-1, 1) for k in range(OFFSETS)]
        for mode in LEVELS:
            good = tie = wrong = 0
            for sign, phases in obs:
                prediction = crossings([sample(p, t, mode) for p, t in zip(phases, ts)])
                if prediction is None:
                    tie += 1
                elif prediction == LAPS * sign:
                    good += 1
                else:
                    wrong += 1
            summary.append(dict(samples_per_turn=rate, precision=mode,
                                correct=good, abstained=tie, wrong=wrong))

    # The two motions give exactly the same timestamped phases.
    alias_t = [F(i, 4) for i in range(21)]
    alias_obs = [[(t, (v * t) % 1) for t in alias_t] for v in (1, -3)]
    assert alias_obs[0] == alias_obs[1]
    result = dict(samples=len(trace), spatial_states=len(set(angles)),
                  timestamped_states=len(set(zip(times, angles))),
                  history_states=len(set((r[1], r[2]) for r in trace)),
                  returns=sum(a == angles[0] for a in angles[1:]),
                  signed_crossings=crossings(angles),
                  alias=dict(samples=len(alias_t), turns=[5, -15], identical=True),
                  grid=summary)
    (OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print("samples=61 rates=7 precision_modes=9")
    for row in summary:
        print(*row.values())


if __name__ == "__main__":
    main()
