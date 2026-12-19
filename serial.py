#!/usr/bin/env python3
"""
serial.py -- the REFERENCE version: one process, one thread.

    python3 serial.py --input input.csv --outdir out_serial
    python3 serial.py --input input.csv --no-write            # timing only
    python3 serial.py --input input.csv --no-write --profile  # cProfile report

Timer starts AFTER input.csv is fully loaded and stops when all results are
calculated, BEFORE the output files are written (assignment Requirement 5).
"""
import argparse
from array import array
from time import perf_counter

import common as C


def process_serial(data):
    s = data.s
    t0 = perf_counter()

    num = array("H", [0]) * (s + 1)       # sum of grade_points_x100 * credit
    den = array("B", [0]) * (s + 1)       # sum of credit hours
    stu_cls = array("B", [0]) * (s + 1)
    gpa = array("H", [0]) * (s + 1)

    counts = C.accumulate(data, 0, data.n, num, den, stu_cls)       # step 1
    t1 = perf_counter()
    C.compute_gpa([num], [den], 1, s + 1, gpa)                       # step 2
    t2 = perf_counter()
    ranked = C.rank_classes(range(1, C.NUM_CLASSES + 1), stu_cls, gpa, s)  # step 3
    dist = C.build_distribution([counts])
    t3 = perf_counter()

    timings = {"total": t3 - t0, "step1_records": t1 - t0,
               "step2_gpa": t2 - t1, "step3_rank_dist": t3 - t2}
    return gpa, ranked, dist, timings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="input.csv")
    ap.add_argument("--outdir", default="out_serial")
    ap.add_argument("--no-write", action="store_true", help="skip writing output files")
    ap.add_argument("--profile", action="store_true", help="print a cProfile report")
    a = ap.parse_args()

    t = perf_counter()
    data = C.load_input(a.input)
    print(f"loaded {data.n} records, {data.s} students in {perf_counter() - t:.2f}s (not timed)")

    if a.profile:
        import cProfile
        import pstats
        pr = cProfile.Profile()
        pr.enable()
        gpa, ranked, dist, tm = process_serial(data)
        pr.disable()
        pstats.Stats(pr).sort_stats("tottime").print_stats(8)
    else:
        gpa, ranked, dist, tm = process_serial(data)

    print("MODE=serial  WORKERS=1")
    print(f"PROC_TIME_SECONDS={tm['total']:.6f}")
    print(f"BREAKDOWN step1_records={tm['step1_records']:.3f}s "
          f"step2_gpa={tm['step2_gpa']:.3f}s step3_rank_dist={tm['step3_rank_dist']:.3f}s")
    me, _ = C.peak_memory_mb()
    print(f"PEAK_RSS_MB={me:.1f}")

    if not a.no_write:
        C.write_outputs(a.outdir, data.s, gpa, ranked, dist)
        print(f"outputs written to {a.outdir}/")


if __name__ == "__main__":
    main()
