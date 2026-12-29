"""AA-pi 03: separate pitch, angular speed and accumulated phase lag."""
from fractions import Fraction as F
from pathlib import Path
import csv
import json

OUT = Path(__file__).resolve().parent
N = 40
BASES = (2, 7, 10, 16)


def atan_bounds(q):
    # Even truncation of the alternating arctan series, followed by one more term.
    a = sum(F((-1)**i, (2*i+1)*q**(2*i+1)) for i in range(60))
    return a, a+F(1, 121*q**121)


a, b = atan_bounds(5)
c, d = atan_bounds(239)
LO, HI = 16*a-4*d, 16*b-4*c
assert 3 < LO < HI < 4 and HI-LO < F(1, 10**80)


def prefix(base, n):
    q = base**n
    m = int(q*LO)
    assert m == int(q*HI)
    return F(m, q)


def decimal_interval(low, high, places=55):
    scale = 10**places
    def fmt(integer):
        return f"{integer // scale}.{integer % scale:0{places}d}"
    return [fmt(int(low*scale)), fmt(-((-high*scale) // 1))]


def run(base, out):
    prev = F(3)
    total = F(0)
    digits, zeros, rebounds = [], [], []
    for n in range(1, N+1):
        p = prefix(base, n)
        width = F(1, base**n)
        pitch = p-prev
        digit = pitch/width
        assert digit.denominator == 1 and 0 <= digit < base
        assert 0 < LO-p <= HI-p < width
        digits.append("0123456789ABCDEF"[int(digit)])
        if not pitch:
            zeros.append(n)
        if n > 1 and pitch > last_pitch:
            rebounds.append(n)
        # Model A: one complete turn per digit; two different clocks.
        # Model B: one second per step, angle increment 2*p radians.
        total += p
        # Control: apply the current prefix to all elapsed turns.
        revised = decimal_interval(2*n*(LO-p), 2*n*(HI-p))
        lag = decimal_interval(2*(n*LO-total), 2*(n*HI-total))
        out.writerow([base, n, int(digit), p, width, pitch, n, n*n, 1, F(1,2*n-1),
                      2*p, *decimal_interval(2*(LO-p),2*(HI-p)), *lag, *revised])
        last_pitch, prev = pitch, p
    tail = F(2, (base-1)*base**N)
    return dict(base=base, digits="".join(digits), zero_steps=zeros,
                rising_pitch_steps=rebounds, lag_after_40_rad=lag, revised_after_40_rad=revised,
                limit_lag_rad=decimal_interval(2*(N*LO-total), 2*(N*HI-total)+tail),
                remaining_lag_bound=str(tail))


def main():
    with (OUT/"trace.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("base n digit prefix width pitch t_uniform t_slow turns_per_s_uniform turns_per_s_slow angle_step_rad step_gap_low step_gap_high cumulative_gap_low cumulative_gap_high revised_low revised_high".split())
        data = [run(base,w) for base in BASES]
    (OUT/"results.json").write_text(json.dumps(data,indent=2)+"\n")
    for row in data:
        print(row["base"], row["digits"], row["zero_steps"], row["rising_pitch_steps"],
              row["lag_after_40_rad"][0][:15])


if __name__ == "__main__":
    main()
