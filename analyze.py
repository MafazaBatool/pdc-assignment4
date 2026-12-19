#!/usr/bin/env python3
"""
analyze.py -- Amdahl's Law analysis + charts from results.csv.

    python3 analyze.py

Serial fraction from a measured speedup S at p workers (Amdahl: S = 1/(f + (1-f)/p)):
    f = (1/S - 1/p) / (1 - 1/p)
Maximum possible speedup with infinite workers = 1 / f.
Creates speedup_chart.png and efficiency_chart.png (needs matplotlib).
"""
import csv

rows = list(csv.DictReader(open("results.csv")))
serial = next(r for r in rows if r["config"] == "serial")
par = [r for r in rows if r["config"] != "serial"]
T1 = float(serial["median_seconds"])

print(f"Serial median time: {T1:.4f}s\n")
print(f"{'p':>3} {'time(s)':>9} {'speedup':>8} {'effic.':>7} {'serial fraction f':>18}")
fs = {}
for r in par:
    p, t = int(r["workers"]), float(r["median_seconds"])
    s = T1 / t
    f = (1 / s - 1 / p) / (1 - 1 / p) if p > 1 else float("nan")
    if p > 1:
        fs[p] = max(f, 0.0)
    print(f"{p:>3} {t:>9.4f} {s:>8.3f} {s / p:>7.3f} {f:>18.4f}" if p > 1
          else f"{p:>3} {t:>9.4f} {s:>8.3f} {s / p:>7.3f} {'(n/a)':>18}")

use = [fs[p] for p in (2, 4) if p in fs] or list(fs.values())
f_est = sum(use) / len(use) if use else 0.0
print(f"\nEstimated serial fraction f (mean of p=2,4) = {f_est:.4f}")
if f_est > 0:
    print(f"Amdahl maximum speedup 1/f                  = {1 / f_est:.2f}")
    print("Amdahl predicted S(p):", ", ".join(
        f"S({p})={1 / (f_est + (1 - f_est) / p):.2f}" for p in (2, 4, 8, 16)))
s4 = T1 / float(next(r for r in par if r["workers"] == "4")["median_seconds"])
print(f"\nTarget S(4) >= 2.0  ->  measured S(4) = {s4:.2f}  ->  {'MET' if s4 >= 2 else 'NOT MET (explain with Amdahl)'}")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:
    print("\nmatplotlib not installed: sudo apt install python3-matplotlib   (then rerun for charts)")
    raise SystemExit

NAVY, TEAL, GREY = "#1f2a5a", "#1aa6a6", "#9aa3b2"
ps = [int(r["workers"]) for r in par]
sp = [T1 / float(r["median_seconds"]) for r in par]
ef = [s / p for s, p in zip(sp, ps)]
xs = list(range(1, max(ps) + 1))

plt.figure(figsize=(6.5, 4.2))
plt.plot(xs, xs, "--", color=GREY, label="Ideal (linear)")
if f_est > 0:
    plt.plot(xs, [1 / (f_est + (1 - f_est) / x) for x in xs], color=TEAL,
             label=f"Amdahl prediction (f={f_est:.3f})")
plt.plot(ps, sp, "o-", color=NAVY, linewidth=2, label="Measured")
for p, s in zip(ps, sp):
    plt.annotate(f"{s:.2f}", (p, s), textcoords="offset points", xytext=(0, 8), ha="center", color=NAVY)
plt.xlabel("Workers (processes)")
plt.ylabel("Speedup S(p)")
plt.title("Speedup vs number of workers")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig("speedup_chart.png", dpi=200)

plt.figure(figsize=(6.5, 4.2))
plt.bar([str(p) for p in ps], ef, color=TEAL, edgecolor=NAVY)
for i, e in enumerate(ef):
    plt.text(i, e + 0.02, f"{e:.2f}", ha="center", color=NAVY)
plt.axhline(1.0, linestyle="--", color=GREY)
plt.xlabel("Workers (processes)")
plt.ylabel("Efficiency E(p) = S(p) / p")
plt.title("Efficiency vs number of workers")
plt.ylim(0, max(1.1, max(ef) + 0.15))
plt.tight_layout()
plt.savefig("efficiency_chart.png", dpi=200)
print("\nSaved speedup_chart.png and efficiency_chart.png")
