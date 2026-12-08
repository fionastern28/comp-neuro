#!/usr/bin/env python3
"""
C-fiber input rate -> NK1 firing rate sweep (1-comp / _cn model).

Loads your cfg/netParams (files are not modified), keeps only the C-fiber
pop (C_PEP) and target pop (NK1) and the C_PEP -> NK1 connections, drives
the C fibers with Poisson input, and measures NK1 firing rate.
Trial k uses the same connectivity at every rate.

Each run writes one CSV:  <out>/<model>_rate<R>_trial<T>.csv
(default out = data/cfiber_sweep)

Run from the model folder.

RUN
  Full sweep (one core, plots at the end):
      python3 c_nk1_sweep.py
  Custom rates/trials:
      python3 c_nk1_sweep.py --rates 0 1 2 5 10 20 --trials 4
  Other model (label is used in the CSVs and the plot legend):
      python3 c_nk1_sweep.py --model SDH --cfg CFG.py --netparams NETPARAMS.py

  Parallel (20 at a time):
      mkdir -p logs
      for r in 0 1 2 5 7 10 12 15 17 20 25; do for t in 0 1 2 3; do echo "$r $t"; done; done | \
        xargs -P 20 -n 2 sh -c 'python3 c_nk1_sweep.py --cpop C_PEP_NK1 --rate $0 --trial $1 \
         > logs/log_r$0_t$1.txt 2>&1'

PLOT  (mean +/- SEM across trials, one line per model name)
  From data/cfiber_sweep:
      python3 c_nk1_sweep.py --plot
  From several folders (to overlay models):
      python3 c_nk1_sweep.py --plot FOLDER1 FOLDER2
  Saved as <out>/all_models_nk1_vs_cfiber.png.
  CSVs with the same model name are averaged into one line.


python3 c_nk1_sweep.py --plot data/cfiber_sweep  /Users/fstern/Desktop/SDHmodel/data/cfiber_sweep

   """
import argparse
import csv
import importlib
import os
import sys

DEFAULT_RATES = [0, 1, 2, 5, 7, 10, 12, 15, 17, 20, 25]   # Hz

# pops whose AMPA/NMDA synapses report to an ExcCap point process
EXCCAP_POPS = ('PV', 'VGLUT3', 'PKC', 'DYN')

# make the model folder (cwd) importable
sys.path.insert(0, os.getcwd())


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="1-comp", help="label stored in the CSV (used for overlaying)")
    ap.add_argument("--cfg", default="cfg_mechanical_cn.py")
    ap.add_argument("--netparams", default="netParams_mechanical_cn.py")
    ap.add_argument("--cpop", default="C_PEP", help="C-fiber input population label")
    ap.add_argument("--target", default="NK1", help="population whose firing rate is measured")
    ap.add_argument("--rates", type=float, nargs="+", default=DEFAULT_RATES,
                    help="C-fiber Poisson rates (Hz) for the full sweep")
    ap.add_argument("--trials", type=int, default=4, help="trials per rate")
    ap.add_argument("--rate", type=float, help="run only this rate (use with --trial)")
    ap.add_argument("--trial", type=int, help="run only this trial index (0-based)")
    ap.add_argument("--duration", type=float, default=5000.0, help="sim length (ms)")
    ap.add_argument("--win", type=float, nargs=2, default=[00.0, 5000.0],
                    metavar=("START", "END"),
                    help="window (ms) for measuring target firing rate; skips the start-up transient")
    ap.add_argument("--out", default="data/cfiber_sweep", help="folder for the per-run CSVs")
    ap.add_argument("--save-json", action="store_true",
                    help="also save the full NetPyNE JSON for every run (large)")
    ap.add_argument("--plot", nargs="*", default=None, metavar="DIR",
                    help="skip simulations; plot target rate vs C-fiber rate from the CSVs in "
                         "the listed folders (no folders given -> use --out)")
    a, _ = ap.parse_known_args()
    if a.plot is not None and len(a.plot) == 0:
        a.plot = [a.out]          # bare --plot -> read --out
    if (a.rate is None) != (a.trial is None):
        ap.error("--rate and --trial must be given together")
    if a.win[1] > a.duration:
        ap.error("--win END cannot be later than --duration")
    return a


def module_name(path):
    """'cfg_mechanical_cn.py' -> 'cfg_mechanical_cn'"""
    return os.path.splitext(os.path.basename(path))[0]


def poisson_trains(rate, n_cells, t_stop, seed_base):
    """One independent Poisson train per cell (seed = seed_base + i). rate 0 -> no spikes."""
    from spkt_gen_cn import poisson_generator
    if rate <= 0:   # poisson_generator divides by rate
        return [[] for _ in range(n_cells)]
    return [poisson_generator(rate=rate, t_start=0, t_stop=t_stop,
                              seed=seed_base + i).tolist()
            for i in range(n_cells)]


def pop_of(conds):
    return conds.get("popLabel", conds.get("pop"))


def wire_exccap(sim, h):
    """Point each AMPA/NMDA synapse at its cell's ExcCap accumulator (same as tests_cn.py).
    NK1 (PROcellRule) has no ExcCap, so it is skipped."""
    for cell in sim.net.cells:
        if cell.tags.get('pop') not in EXCCAP_POPS:
            continue
        pointps = cell.secs['soma'].get('pointps', {})
        if 'ExcCap' not in pointps:
            continue
        excCap = pointps['ExcCap']['hObj']
        for sm in cell.secs['soma']['synMechs']:
            if sm['label'] == 'AMPA':
                h.setpointer(excCap._ref_iacc_ampa, 'iacc', sm['hObj'])
            elif sm['label'] == 'NMDA':
                h.setpointer(excCap._ref_iacc_nmda, 'iacc', sm['hObj'])


def run_one(a, rate, trial):
    from netpyne import sim
    from neuron import h

    # Load cfg + netParams the same way poisson_sweep.py / tests_cn.py do.
    # netParams does `from cfg_mechanical_cn import cfg`, so reload cfg first
    # (fresh object each run), set duration, then reload netParams so both
    # share the same cfg.
    cfgmod = importlib.reload(importlib.import_module(module_name(a.cfg)))
    cfg = cfgmod.cfg
    cfg.duration = a.duration
    npmod = importlib.reload(importlib.import_module(module_name(a.netparams)))
    netParams = npmod.netParams

    # ---- keep only the C-fiber pop and the target pop ----
    for p in list(netParams.popParams.keys()):
        if p not in (a.cpop, a.target):
            del netParams.popParams[p]
    if a.cpop not in netParams.popParams or a.target not in netParams.popParams:
        sys.exit(f"Need populations '{a.cpop}' and '{a.target}' in {a.netparams}")

    # ---- keep only  cpop -> target  connections ----
    kept = []
    for c in list(netParams.connParams.keys()):
        cp = netParams.connParams[c]
        if pop_of(cp["preConds"]) == a.cpop and pop_of(cp["postConds"]) == a.target:
            kept.append(c)
        else:
            del netParams.connParams[c]
    for k in list(netParams.stimSourceParams.keys()):
        del netParams.stimSourceParams[k]
    for k in list(netParams.stimTargetParams.keys()):
        del netParams.stimTargetParams[k]
    if not kept:
        sys.exit(f"No {a.cpop} -> {a.target} connections found in {a.netparams}")
    print(f"Connections kept: {kept}")

    # ---- C-fiber input at the requested rate ----
    n_c = netParams.popParams[a.cpop]["numCells"]
    seed_base = 1_000_000 * (trial + 1) + int(round(rate * 1000)) * 100
    netParams.popParams[a.cpop]["spkTimes"] = poisson_trains(rate, n_c, a.duration, seed_base)

    # ---- sim settings for a lean sweep ----
    cfg.simLabel = f"{a.model}_rate{rate:g}_trial{trial}"
    cfg.saveFolder = a.out
    cfg.seeds = {"conn": 4311 + trial, "stim": 1214 + trial, "loc": 4121 + trial}
    cfg.analysis = {}          # no raster/trace plots popping up
    cfg.recordTraces = {}      # no voltage traces (saves memory)
    cfg.saveJson = bool(a.save_json)
    cfg.savePickle = False
    cfg.printPopAvgRates = list(a.win)
    cfg.verbose = False

    sim.create(netParams=netParams, simConfig=cfg)
    wire_exccap(sim, h)
    sim.simulate()
    sim.analyze()

    # ---- target firing rate in the analysis window ----
    gids = set(sim.net.allPops[a.target]["cellGids"])
    spkt = list(sim.allSimData["spkt"])
    spkid = list(sim.allSimData["spkid"])
    t0, t1 = a.win
    n_spk = sum(1 for i, t in zip(spkid, spkt) if int(i) in gids and t0 <= t < t1)
    target_rate = n_spk / len(gids) / ((t1 - t0) / 1000.0)

    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, f"{a.model}_rate{rate:g}_trial{trial}.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "cfiber_rate_hz", "trial", "target_pop", "target_rate_hz",
                    "n_target_cells", "n_target_spikes", "win_start_ms", "win_end_ms",
                    "duration_ms"])
        w.writerow([a.model, rate, trial, a.target, target_rate, len(gids), n_spk,
                    t0, t1, a.duration])
    print(f"[{a.model}] C={rate:g} Hz trial {trial}: {a.target} = {target_rate:.3f} Hz -> {path}")

    sim.clearAll()
    return target_rate


def plot_sweep(a):
    """Read every per-run CSV in the --plot folders (or a.out if none were given) and plot
    mean +/- SEM target rate vs C-fiber rate, one line per model.
    Saves <out>/all_models_nk1_vs_cfiber.png."""
    import glob
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")          # no display needed (works on clusters)
    import matplotlib.pyplot as plt

    # data[model][cfiber_rate] -> list of target rates (one per trial)
    data = {}
    target_pop = a.target
    folders = a.plot if a.plot else [a.out]
    files = []
    for folder in folders:
        found = sorted(glob.glob(os.path.join(folder, "*.csv")))
        print(f"{len(found)} CSV files in {folder}")
        files.extend(found)
    for path in files:
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                if "cfiber_rate_hz" not in row or "target_rate_hz" not in row:
                    continue       # not a sweep row file
                target_pop = row.get("target_pop", target_pop)
                rate = float(row["cfiber_rate_hz"])
                data.setdefault(row["model"], {}).setdefault(rate, []).append(
                    float(row["target_rate_hz"]))
    if not data:
        print(f"No sweep CSVs found in {', '.join(folders)}; nothing to plot.")
        return None

    fig, ax = plt.subplots(figsize=(6, 4.5))
    for model in sorted(data):
        rates = sorted(data[model])
        vals = [np.asarray(data[model][r]) for r in rates]
        mean = np.array([v.mean() for v in vals])
        sem = np.array([v.std(ddof=1) / np.sqrt(len(v)) if len(v) > 1 else 0.0
                        for v in vals])
        n = sorted({len(v) for v in vals})
        n_lbl = f"n={n[0]}" if len(n) == 1 else f"n={n[0]}-{n[-1]}"
        ax.errorbar(rates, mean, yerr=sem, marker="o", capsize=3,
                    label=f"{model} ({n_lbl} trials)")
        print(f"[{model}] " + ", ".join(f"{r:g} Hz: {m:.2f}+/-{s:.2f}"
                                       for r, m, s in zip(rates, mean, sem)))

    ax.set_xlabel("C-fiber rate (Hz)")
    ax.set_ylabel(f"{target_pop} firing rate (Hz)")
    ax.set_title(f"{target_pop} response to C-fiber input (mean ± SEM)")
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    os.makedirs(a.out, exist_ok=True)
    png = os.path.join(a.out, "all_models_nk1_vs_cfiber.png")
    fig.savefig(png, dpi=200)
    plt.close(fig)
    print(f"Plot saved -> {png}")
    return png


def main():
    a = parse_args()
    sys.argv = [sys.argv[0]]   # stop netpyne seeing this script's own args
    if a.plot:
        plot_sweep(a)
        return
    if a.rate is not None:
        run_one(a, a.rate, a.trial)   # single parallel job: no plot
        return
    for rate in a.rates:
        for trial in range(a.trials):
            print(f"\n=== {a.model}: C-fiber {rate:g} Hz, trial {trial + 1}/{a.trials} ===")
            run_one(a, rate, trial)
    plot_sweep(a)


if __name__ == "__main__":
    main()