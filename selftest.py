#!/usr/bin/env python3
"""
selftest.py -- proves the fast integer-based code is correct.

  1. Checks the worked examples printed in the assignment (GPA 3.00, ranks 1,2,2,4).
  2. Generates a SMALL dataset and compares serial AND parallel (1, 3, 4 workers)
     against a slow, obviously-correct reference written with Decimal + plain loops.

    python3 selftest.py
"""
import os
import subprocess
import sys
import tempfile
from array import array
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

import common as C
from parallel import process_parallel
from serial import process_serial


def check(name, ok):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if not ok:
        sys.exit(1)


# ---------------------------------------------------------------- examples
def test_examples():
    # GPA example from the assignment: 36.02 / 12 = 3.0017 -> 3.00
    n = 367 * 2 + 400 * 3 + 267 * 4 + 0 * 1 + 300 * 2
    d = 2 + 3 + 4 + 1 + 2
    check("GPA example = 3.00", (2 * n + d) // (2 * d) == 300)
    # half-up: 2.5 must become 3 (Python's round(2.5) gives 2)
    check("half-up rounding (5/2 -> 3)", (2 * 5 + 2) // (2 * 2) == 3)
    # rank example: 3.90, 3.75, 3.75, 3.60 -> 1, 2, 2, 4
    stu_cls = array("B", [0, 1, 1, 1, 1])
    gpa = array("H", [0, 390, 375, 375, 360])
    keys, ranks = C.rank_classes([1], stu_cls, gpa, 4)[1]
    check("rank example 1,2,2,4", list(ranks) == [1, 2, 2, 4])
    check("grade boundaries",
          [C.GRADE_NAMES[C.MARK_TO_GRADE[m]] for m in (100, 85, 84, 80, 79, 75, 74, 70, 69, 65,
                                                       64, 60, 59, 55, 54, 50, 49, 0)]
          == ["A", "A", "A-", "A-", "B+", "B+", "B", "B", "B-", "B-",
              "C+", "C+", "C", "C", "C-", "C-", "F", "F"])
    check("credit hours C01..C04 = 2,3,4,1", [C.credit_hours(k) for k in (1, 2, 3, 4)] == [2, 3, 4, 1])


# ---------------------------------------------------------------- reference
def naive_grade(m):
    for g, low in enumerate(C.GRADE_MIN_MARK):
        if m >= low:
            return g


def reference(path):
    points = [Decimal("4.00"), Decimal("3.67"), Decimal("3.33"), Decimal("3.00"),
              Decimal("2.67"), Decimal("2.33"), Decimal("2.00"), Decimal("1.67"), Decimal("0.00")]
    recs = defaultdict(list)
    cls_of, dist = {}, defaultdict(int)
    with open(path) as f:
        next(f)
        for line in f:
            s, c, code, cr, m = line.strip().split(",")
            s, c, cr, m = int(s), int(c), int(cr), int(m)
            g = naive_grade(m)
            recs[s].append((points[g], cr))
            cls_of[s] = c
            dist[(code, C.GRADE_NAMES[g])] += 1
    gpa = {}
    for s, rs in recs.items():
        num = sum(p * cr for p, cr in rs)
        den = sum(cr for _, cr in rs)
        gpa[s] = (num / den).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    rank = {}
    for c in range(1, C.NUM_CLASSES + 1):
        members = [s for s in gpa if cls_of[s] == c]
        for s in members:
            rank[s] = 1 + sum(1 for t in members if gpa[t] > gpa[s])
    return gpa, rank, dist, cls_of


def compare(label, result, ref):
    gpa, ranked, dist, _ = result
    rgpa, rrank, rdist, cls_of = ref
    ok = all(C.fmt_gpa(gpa[s]) == str(rgpa[s]) for s in rgpa)
    check(f"{label}: all GPAs match reference", ok)
    got_rank, order_ok = {}, True
    for c in range(1, C.NUM_CLASSES + 1):
        keys, ranks = ranked[c]
        prev = None
        for k, r in zip(keys, ranks):
            s = k & C.MASK
            got_rank[s] = r
            cur = (r, s)
            order_ok &= prev is None or prev < cur          # sorted by rank, then student_id
            prev = cur
            order_ok &= cls_of[s] == c
    check(f"{label}: all ranks match reference", got_rank == rrank)
    check(f"{label}: ranks.csv ordering correct", order_ok)
    ok = all(dist[c][g] == rdist[(f"C{c + 1:02d}", C.GRADE_NAMES[g])]
             for c in range(C.NUM_COURSES) for g in range(9))
    check(f"{label}: grade distribution matches reference", ok)


def main():
    test_examples()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "small.csv")
        subprocess.run([sys.executable, "generator.py", "--n", "40000", "--seed", "7",
                        "--output", path], check=True, stdout=subprocess.DEVNULL)
        data = C.load_input(path)
        ref = reference(path)
        compare("serial", process_serial(data), ref)
        for p in (1, 3, 4):
            compare(f"parallel p={p}", process_parallel(data, p), ref)
    print("\nALL TESTS PASSED")


if __name__ == "__main__":
    main()
