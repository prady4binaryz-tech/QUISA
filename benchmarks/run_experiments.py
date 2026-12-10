"""Reproduce every number and figure reported in the project report.

Usage:  python benchmarks/run_experiments.py      (from the project root)
Outputs: results/results.json and results/fig_*.png
"""
import json, sys, time, pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quisa import Simulator, assemble, circuits  # noqa: E402

OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
R = {}

def p_inputs_zero(sim):
    return float(sum(p for i, p in enumerate(sim.probabilities()) if i & 7 == 0))

oracles = {"constant 0": "", "constant 1": "X q3\n", "balanced (x0)": "CNOT q0, q3\n",
           "balanced (parity)": "CNOT q0, q3\nCNOT q1, q3\nCNOT q2, q3\n"}
R["dj"] = {k: p_inputs_zero(Simulator(4).run(assemble(circuits.deutsch_jozsa(3, o)))) for k, o in oracles.items()}

R["grover"] = {}
for k in range(5):
    words = assemble(circuits.grover3(5, k))
    s = Simulator(3).run(words)
    t_count = sum(1 for wd in map(int, words) if (wd >> 26) in (7, 8))
    R["grover"][k] = dict(p=float(s.probabilities()[5]),
                          theory=float(np.sin((2 * k + 1) * np.arcsin(1 / np.sqrt(8))) ** 2),
                          gates=s.gate_count, depth=s.depth, t_count=t_count)

words = assemble(circuits.grover3(5, 2))
R["noise"] = {}
for p2 in [0, 0.001, 0.005, 0.01, 0.02, 0.05]:
    vals = [Simulator(3, seed=i, p1=p2 / 10, p2=p2).run(words).probabilities()[5] for i in range(300)]
    R["noise"][str(p2)] = dict(mean=float(np.mean(vals)), sem=float(np.std(vals, ddof=1) / np.sqrt(len(vals))))

R["scaling"] = {}
for n in [8, 12, 16, 18, 20, 22]:
    src = "".join(f"H q{q}\n" for q in range(n)) + "".join(f"CNOT q{q}, q{q+1}\n" for q in range(n - 1))
    prog = assemble(src)
    times = []
    for _ in range(3):
        t0 = time.perf_counter(); Simulator(n).run(prog); times.append(time.perf_counter() - t0)
    R["scaling"][n] = dict(seconds=min(times), megabytes=2 ** n * 16 / 1e6, gates=len(prog))

rng = np.random.default_rng(0)
thetas = rng.uniform(0, 2 * np.pi, 20000)
R["angle_bits"] = {}
for bits in (6, 8, 10, 12, 16):
    steps = 1 << bits
    q = np.round(thetas / (2 * np.pi) * steps) % steps * 2 * np.pi / steps
    err = np.abs(np.angle(np.exp(1j * (q - thetas))))
    R["angle_bits"][bits] = dict(max_error=float(err.max()), rms_error=float(np.sqrt(np.mean(err ** 2))))

json.dump(R, open(OUT / "results.json", "w"), indent=2)

plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "figure.dpi": 200})
BLUE, RED, GREY = "#1f3b73", "#b3402c", "#6b6b6b"

fig, ax = plt.subplots(figsize=(3.6, 2.7))
ks = list(range(5))
ax.plot(ks, [R["grover"][k]["theory"] for k in ks], "--", color=GREY, label="closed form")
ax.plot(ks, [R["grover"][k]["p"] for k in ks], "o", color=BLUE, ms=5, label="QuISA simulator")
ax.set_xlabel("Grover iterations k"); ax.set_ylabel("P(marked state)"); ax.set_xticks(ks); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(OUT / "fig_grover.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(3.6, 2.7))
ps = [float(p) for p in R["noise"]]
ax.errorbar(ps, [v["mean"] for v in R["noise"].values()], yerr=[2 * v["sem"] for v in R["noise"].values()],
            fmt="s-", color=RED, ms=4, capsize=2, lw=1)
ax.axhline(1 / 8, color=GREY, ls=":", lw=1)
ax.set_xlabel("two-qubit error probability p"); ax.set_ylabel("P(marked state)")
fig.tight_layout(); fig.savefig(OUT / "fig_noise.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(3.6, 2.7))
ns = list(R["scaling"])
ax.semilogy([int(n) for n in ns], [R["scaling"][n]["seconds"] for n in ns], "d-", color=BLUE, ms=4)
ax.set_xlabel("number of qubits"); ax.set_ylabel("run time (s)")
fig.tight_layout(); fig.savefig(OUT / "fig_scaling.png"); plt.close(fig)
print("experiments finished")
