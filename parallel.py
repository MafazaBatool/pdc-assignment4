#!/usr/bin/env python3
"""
parallel.py -- parallel version using PROCESSES (multiprocessing, fork).

    python3 parallel.py --workers 4 --input input.csv --outdir out_parallel_4
    python3 parallel.py --workers 4 --input input.csv --no-write      # timing only

Design (see DESIGN_NOTES.md):
  Step 1  [parallel by RECORD range]  each worker fills its OWN private row of
          shared num/den arrays + its own distribution counters  -> no locks.
  ---- barrier: every record of every student must be finished ----
  Step 2  [parallel by STUDENT range] add the workers' rows, compute GPA with
          whole-number half-up rounding  -> identical to serial.
  ---- barrier: every GPA of a class must be finished ----
  Step 3  [parallel by CLASS group]   sort + rank each class.
  Merge   [serial, tiny]              add the 4,040 distribution counters.

The data is loaded BEFORE the pool is created, so the forked workers inherit it
(copy-on-write, nothing is copied or pickled).  Pool creation, shared-memory
allocation, fork, result transfer and shutdown are all INSIDE the timed region.
"""
import argparse
import mmap
import multiprocessing as mp
from time import perf_counter
from types import SimpleNamespace

import common as C

_CTX = None    # set in the parent BEFORE the Pool is created -> inherited by fork


def _phase_a(w):
    c = _CTX
    lo, hi = c.rec_bounds[w]
    return C.accumulate(c.data, lo, hi, c.num_rows[w], c.den_rows[w], c.stu_cls)


def _phase_b1(w):
    c = _CTX
    lo, hi = c.stu_bounds[w]
    C.compute_gpa(c.num_rows, c.den_rows, lo, hi, c.gpa)


def _phase_b2(w):
    c = _CTX
    my_classes = list(range(1, C.NUM_CLASSES + 1))[w::c.p]     # round-robin classes
    return C.rank_classes(my_classes, c.stu_cls, c.gpa, c.data.s)


def process_parallel(data, p):
    global _CTX
    n, s = data.n, data.s
    row = s + 1
    t0 = perf_counter()

    # Shared memory (anonymous MAP_SHARED mmap) created BEFORE forking.
    num_all = memoryview(mmap.mmap(-1, p * row * 2)).cast("H")   # p private rows
    den_all = memoryview(mmap.mmap(-1, p * row))                 # p private rows
    stu_cls = memoryview(mmap.mmap(-1, row))
    gpa = memoryview(mmap.mmap(-1, row * 2)).cast("H")

    _CTX = SimpleNamespace(
        p=p, data=data, stu_cls=stu_cls, gpa=gpa,
        num_rows=[num_all[w * row:(w + 1) * row] for w in range(p)],
        den_rows=[den_all[w * row:(w + 1) * row] for w in range(p)],
        rec_bounds=[(w * n // p, (w + 1) * n // p) for w in range(p)],
        stu_bounds=[(1 + w * s // p, 1 + (w + 1) * s // p) for w in range(p)],
    )
    t1 = perf_counter()

    pool = mp.get_context("fork").Pool(p)
    t2 = perf_counter()
    counts = pool.map(_phase_a, range(p), chunksize=1)           # step 1
    t3 = perf_counter()
    pool.map(_phase_b1, range(p), chunksize=1)                   # step 2
    t4 = perf_counter()
    parts = pool.map(_phase_b2, range(p), chunksize=1)           # step 3
    pool.close()
    pool.join()
    t5 = perf_counter()

    ranked = {}
    for part in parts:
        ranked.update(part)
    dist = C.build_distribution(counts)                          # tiny serial merge
    t6 = perf_counter()

    timings = {"total": t6 - t0, "alloc": t1 - t0, "pool_start": t2 - t1,
               "step1_records": t3 - t2, "step2_gpa": t4 - t3,
               "step3_rank": t5 - t4, "merge": t6 - t5}
    return gpa, ranked, dist, timings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, required=True)
    ap.add_argument("--input", default="input.csv")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--no-write", action="store_true", help="skip writing output files")
    a = ap.parse_args()
    outdir = a.outdir or f"out_parallel_{a.workers}"

    t = perf_counter()
    data = C.load_input(a.input)
    print(f"loaded {data.n} records, {data.s} students in {perf_counter() - t:.2f}s (not timed)")

    gpa, ranked, dist, tm = process_parallel(data, a.workers)

    print(f"MODE=parallel  WORKERS={a.workers}")
    print(f"PROC_TIME_SECONDS={tm['total']:.6f}")
    print("BREAKDOWN " + " ".join(f"{k}={v:.3f}s" for k, v in tm.items() if k != "total"))
    me, kid = C.peak_memory_mb()
    print(f"PEAK_RSS_MB parent={me:.1f} largest_worker={kid:.1f} "
          f"estimate_all={(me + kid * a.workers):.1f}")

    if not a.no_write:
        C.write_outputs(outdir, data.s, gpa, ranked, dist)
        print(f"outputs written to {outdir}/")


if __name__ == "__main__":
    main()
