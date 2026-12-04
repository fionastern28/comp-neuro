import csv, statistics
import matplotlib.pyplot as plt

DATASETS = {
    "SDHmodel":   "/Users/fstern/Desktop/SDHmodel/data/nk1_pctdecrease_vs_scs.csv",
    "comp-neuro": "/Users/fstern/Desktop/comp-neuro/data/nk1_pctdecrease_vs_scs.csv",
}
COLORS = ["#1f4e79", "#c55a11"]
DODGE = [0.99, 1.01]   # nudge each dataset left/right (multiplicative, for log axis)

fig, ax = plt.subplots(figsize=(6.5, 4.5))
ax.axhline(0, color="0.6", lw=0.8, ls="--", zorder=0)
all_rates = set()
for (label, path), color, dodge in zip(DATASETS.items(), COLORS, DODGE):
    runs = {}
    with open(path) as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if not row:
                break
            runs.setdefault(float(row[0]), []).append(float(row[5]))
    rates = sorted(runs)
    all_rates.update(rates)
    xs = [x * dodge for x in rates]
    means = [statistics.mean(runs[x]) for x in rates]
    sds = [statistics.stdev(runs[x]) if len(runs[x]) > 1 else 0 for x in rates]
    # shaded ±SD band
    ax.fill_between(xs, [m - s for m, s in zip(means, sds)],
                    [m + s for m, s in zip(means, sds)],
                    color=color, alpha=0.15, lw=0, zorder=1)
    # individual runs: small, faint
    for x, r in zip(xs, rates):
        ax.scatter([x] * len(runs[r]), runs[r], s=10, color=color,
                   alpha=0.35, lw=0, zorder=2)
    # mean line
    ax.plot(xs, means, "o-", color=color, lw=2, ms=6, zorder=3,
            label=f"{label} (mean ± SD)")

ticks = sorted(all_rates)
ax.set_xscale("log")
ax.set_xticks(ticks)
ax.set_xticklabels([f"{r:g}" for r in ticks])
ax.minorticks_off()
ax.set_xlabel("SCS input rate (Hz)")
ax.set_ylabel("NK1 firing rate decrease (%)\n11.5–13 s vs. 10–11.5 s")
ax.set_title("NK1 firing rate % decrease vs. SCS rate")
ax.legend(frameon=False, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("/Users/fstern/Desktop/nk1_overlay.png", dpi=200)
print("Saved /Users/fstern/Desktop/nk1_overlay.png")