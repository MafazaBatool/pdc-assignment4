#!/usr/bin/env python3
"""
measure_memory.py -- peak memory of serial and parallel (1, 2, 4, 8 workers).

    python3 measure_memory.py

Runs each program as a child process and polls psutil every 20 ms, adding up the
parent + all worker processes.  Two totals are reported:
  * RSS sum  : counts shared (copy-on-write) pages once PER process -> pessimistic upper bound
  * PSS sum  : shared pages divided between the processes sharing them -> the real total
The assignment limit is 1 GB = 1024 MB.
"""
import subprocess
import sys
import time

try:
    import psutil
except ImportError:
    sys.exit("psutil missing:  sudo apt install python3-psutil")


def measure(cmd):
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ps = psutil.Process(proc.pid)
    peak_rss = peak_pss = 0
    while proc.poll() is None:
        try:
            tree = [ps] + ps.children(recursive=True)
            rss = pss = 0
            for q in tree:
                try:
                    rss += q.memory_info().rss
                    pss += q.memory_full_info().pss
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            peak_rss, peak_pss = max(peak_rss, rss), max(peak_pss, pss)
        except psutil.NoSuchProcess:
            break
        time.sleep(0.02)
    return peak_rss / 2**20, peak_pss / 2**20


def main():
    print(f"{'config':<12} {'peak RSS sum (MB)':>18} {'peak PSS sum (MB)':>18}")
    cfgs = [("serial", [sys.executable, "serial.py", "--input", "input.csv", "--no-write"])]
    for p in (1, 2, 4, 8):
        cfgs.append((f"parallel_{p}", [sys.executable, "parallel.py", "--workers", str(p),
                                       "--input", "input.csv", "--no-write"]))
    for name, cmd in cfgs:
        rss, pss = measure(cmd)
        print(f"{name:<12} {rss:>18.1f} {pss:>18.1f}   {'OK (< 1024 MB)' if rss < 1024 else 'OVER 1 GB!'}")


if __name__ == "__main__":
    main()
