#!/usr/bin/env bash
# verify.sh -- runs serial + parallel (1,2,4,8 workers) and diffs ALL three output files.
# Identical files => diff prints nothing.
set -e
python3 serial.py --input input.csv --outdir out_serial
for p in 1 2 4 8; do
  python3 parallel.py --workers "$p" --input input.csv --outdir "out_parallel_$p"
  if diff -r out_serial "out_parallel_$p"; then
    echo ">>> workers=$p : IDENTICAL to serial (diff printed nothing)"
  else
    echo ">>> workers=$p : DIFFERENT!"
    exit 1
  fi
done
echo
echo "All parallel outputs are identical to the serial output."
