"""Optional chart. Run with matplotlib; computation and CI use only stdlib."""
import csv
from pathlib import Path
from fractions import Fraction
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with (root / "trace.csv").open() as f:
    data = [r for r in csv.DictReader(f) if r["base"] == "10"]
x = list(range(1,41))
def values(key):
    return [float(Fraction(r[key])) for r in data]

mpl.rcParams.update({"svg.fonttype":"none","svg.hashsalt":"aapi03","font.size":10})
fig, axes = plt.subplots(1, 2, figsize=(11,4.6))
fig.subplots_adjust(left=.08,right=.975,top=.76,bottom=.16,wspace=.29)
fig.text(.045,.91,"AA-π   /   03      One decimal digit per step",size=17,weight="bold",color="#17314b")
teal, coral = "#007571", "#bd481a"
for ax in axes:
    ax.spines[:].set_visible(False)
    ax.grid(axis="y",alpha=.25)
    ax.set_xticks([1,10,20,30,40])
    ax.set_xlabel("Step")
    ax.set_yscale("log")
    ax.set_xlim(.5,40.5)
a,b = axes
a.set_title("A   Mean rotation rate (turns/s)",loc="left",pad=12)
b.set_title("B   Lag after n steps (radians)",loc="left",pad=12)
a.plot(x,values("turns_per_s_uniform"),color=teal,lw=2.5,label="Uniform clock")
a.plot(x,values("turns_per_s_slow"),color=coral,lw=2.5,label="Slower clock")
b.plot(x,values("cumulative_gap_low"),color=teal,lw=2.5,label="Keep prior steps")
b.plot(x,values("revised_low"),color=coral,lw=2,label="Revise entire history")
a.legend(frameon=False,loc="center right")
b.legend(frameon=False,loc="center left",bbox_to_anchor=(.02,.27))
fig.savefig(root/"comparison.svg",metadata={"Date":None})
