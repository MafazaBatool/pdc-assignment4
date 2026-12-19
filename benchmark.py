#!/usr/bin/env python3
"""
benchmark.py -- runs every configuration 5 times and reports the MEDIAN.

    python3 benchmark.py

Each run is a fresh process (same input.csv, outputs not written, only the
processing phase is timed).  The runs are interleaved
(serial, p1, p2, p4, p8, serial, p1, ...) so slow drift (heat, background
load) hits every configuration equally.

Writes: timings_raw.csv (every run) and results.csv (median, speedup, efficiency).
"""
import csv
import re
import statistics
import subprocess
import sys

RUNS = 5
WORKERS = [1, 2, 4, 8]


def run(cmd):
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return float(re.search(r"PROC_TIME_SECONDS=([0-9.]+)", out).group(1))


def main():
    configs = [("serial", 0)] + [(f"parallel_{p}", p) for p in WORKERS]
    times = {name: [] for name, _ in configs}

    print("warm-up run (not recorded)...", flush=True)
    run([sys.executable, "serial.py", "--input", "input.csv", "--no-write"])

    for r in range(1, RUNS + 1):
        for name, p in configs:
            if p == 0:
                cmd = [sys.executable, "serial.py", "--input", "input.csv", "--no-write"]
            else:
                cmd = [sys.executable, "parallel.py", "--workers", str(p),
                       "--input", "input.csv", "--no-write"]
            t = run(cmd)
            times[name].append(t)
            print(f"run {r}/{RUNS}  {name:<11} {t:.4f}s", flush=True)

    with open("timings_raw.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "run", "seconds"])
        for name, _ in configs:
            for i, t in enumerate(times[name], 1):
                w.writerow([name, i, f"{t:.6f}"])

    serial_med = statistics.median(times["serial"])
    rows = []
    for name, p in configs:
        med = statistics.median(times[name])
        sp = serial_med / med
        eff = sp / p if p else ""
        rows.append([name, p, f"{med:.6f}", f"{sp:.4f}", f"{eff:.4f}" if p else ""])
    with open("results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "workers", "median_seconds", "speedup", "efficiency"])
        w.writerows(rows)

    print("\nconfig        workers  median(s)   speedup  efficiency")
    for r in rows:
        print(f"{r[0]:<13} {r[1]:>7}  {float(r[2]):>9.4f}  {float(r[3]):>7.3f}  {r[4]:>10}")
    print("\nSaved results.csv and timings_raw.csv  ->  now run: python3 analyze.py")


if __name__ == "__main__":
    main()
