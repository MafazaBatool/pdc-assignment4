#!/usr/bin/env python3
"""
generator.py -- creates input.csv for the Examination Branch assignment.

    python3 generator.py --n 2000000 --output input.csv

Seed = full Reg# (235149).  S = N / 5 students, each with a random class (1-20)
and 5 DIFFERENT random courses (C01-C40); marks are random 0-100; the records
are shuffled before writing.
"""
import argparse
import random
import sys
from array import array

import common as C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True, help="number of records (multiple of 5)")
    ap.add_argument("--seed", type=int, default=C.SEED)
    ap.add_argument("--output", default="input.csv")
    a = ap.parse_args()
    if a.n % 5:
        sys.exit("N must be a multiple of 5 (5 records per student)")

    rng = random.Random(a.seed)
    students = a.n // 5

    sid = array("I")
    cid = array("B")
    code = array("B")
    marks = array("B")
    for s in range(1, students + 1):
        c = rng.randint(1, C.NUM_CLASSES)
        for k in rng.sample(range(1, C.NUM_COURSES + 1), C.COURSES_PER_STUDENT):
            sid.append(s)
            cid.append(c)
            code.append(k)
            marks.append(rng.randint(0, 100))

    order = list(range(a.n))
    rng.shuffle(order)                       # records in random order

    with open(a.output, "w", newline="\n") as f:
        f.write("student_id,class_id,course_code,credit_hours,marks\n")
        for i in order:
            k = code[i]
            f.write(f"{sid[i]},{cid[i]},C{k:02d},{C.credit_hours(k)},{marks[i]}\n")

    print(f"wrote {a.n} records ({students} students) to {a.output}  (seed={a.seed})")


if __name__ == "__main__":
    main()
