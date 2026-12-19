#!/usr/bin/env python3
"""
find_n.py -- applies the SIZE RULE automatically.

  start N = (d + 1) * 200,000   (d = last digit of Reg#)
  generate input.csv, time the SERIAL processing phase;
  if it takes < 2 seconds, N += 1,000,000 and try again.

    python3 find_n.py
Writes the final N to final_n.txt and leaves the matching input.csv in place.
"""
import re
import subprocess
import sys

import common as C


def serial_time():
    out = subprocess.run([sys.executable, "serial.py", "--input", "input.csv", "--no-write"],
                         capture_output=True, text=True, check=True).stdout
    return float(re.search(r"PROC_TIME_SECONDS=([0-9.]+)", out).group(1))


def main():
    n = (C.D + 1) * 200_000
    while True:
        print(f"\n=== N = {n:,} ===", flush=True)
        subprocess.run([sys.executable, "generator.py", "--n", str(n), "--output", "input.csv"],
                       check=True)
        t = serial_time()
        print(f"serial processing time: {t:.3f}s", flush=True)
        if t >= 2.0:
            break
        n += 1_000_000
    with open("final_n.txt", "w") as f:
        f.write(f"{n}\n")
    print(f"\nFINAL N = {n:,}  (serial time {t:.3f}s >= 2s).  Saved to final_n.txt")
    print("Tip: run `python3 serial.py --no-write` a few more times; if it ever drops below "
          "2.0s, add another 1,000,000 to be safe.")


if __name__ == "__main__":
    main()
