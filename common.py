"""
common.py -- code shared by generator.py, serial.py and parallel.py

Everything that decides the *numbers* (grade table, rounding rule, sort key,
output format) lives here, so the serial and parallel versions cannot disagree.

Student: Mafaza Batool    Reg#: 235149
"""
import os
from array import array
from operator import add
from types import SimpleNamespace

# ----------------------------------------------------------------------------
# Assignment constants
# ----------------------------------------------------------------------------
REG_NUMBER = "235149"
SEED = int(REG_NUMBER)            # random seed = full Reg# (digits only)
D = int(REG_NUMBER[-1])           # d = last digit of Reg#  (= 9)

NUM_COURSES = 40                  # C01 .. C40
NUM_CLASSES = 20                  # class_id 1 .. 20
COURSES_PER_STUDENT = 5

GRADE_NAMES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "F"]
GRADE_POINTS_X100 = [400, 367, 333, 300, 267, 233, 200, 167, 0]   # whole numbers!
GRADE_MIN_MARK = [85, 80, 75, 70, 65, 60, 55, 50, 0]


def credit_hours(course_number):
    """Course Ck has (k mod 4) + 1 credit hours (k = 1..40)."""
    return (course_number % 4) + 1


def _grade_index(mark):
    for idx, low in enumerate(GRADE_MIN_MARK):
        if mark >= low:
            return idx


# Lookup tables indexed by mark 0..100 (no if/else chain inside the hot loop)
MARK_TO_GRADE = [_grade_index(m) for m in range(101)]
MARK_TO_POINTS = [GRADE_POINTS_X100[g] for g in MARK_TO_GRADE]

# Ranking key = ((400 - gpa_x100) << SHIFT) | student_id
#   sorting keys ascending  ==  GPA descending, then student_id ascending
SHIFT = 24
MASK = (1 << SHIFT) - 1
MAX_GPA = 400


# ----------------------------------------------------------------------------
# Loading (NOT timed). Compact arrays instead of Python objects keep memory tiny:
# 2,000,000 records need ~16 MB instead of hundreds of MB with tuples/dicts.
# ----------------------------------------------------------------------------
def load_input(path):
    sid = array("I")      # student id
    cid = array("B")      # class id
    crs = array("B")      # course index 0..39
    credit = array("B")   # credit hours
    marks = array("B")    # marks 0..100
    sid_a, cid_a, crs_a, cr_a, mk_a = (sid.append, cid.append, crs.append,
                                       credit.append, marks.append)
    with open(path, "r") as f:
        f.readline()                                   # header line
        for line in f:
            a, b, c, d, e = line.split(",")
            sid_a(int(a))
            cid_a(int(b))
            crs_a(int(c[1:]) - 1)                      # "C07" -> 6
            cr_a(int(d))
            mk_a(int(e))
    return SimpleNamespace(sid=sid, cid=cid, crs=crs, credit=credit, marks=marks,
                           n=len(sid), s=max(sid))


# ----------------------------------------------------------------------------
# The three processing kernels (used by BOTH versions)
# ----------------------------------------------------------------------------
def accumulate(data, lo, hi, num, den, stu_cls):
    """
    STEP 1 (embarrassingly parallel over records lo..hi-1)
      * num[s] += grade_points_x100 * credit_hours      (whole numbers)
      * den[s] += credit_hours
      * counts[(course, mark)] += 1                      (grade distribution)
      * stu_cls[s] = class of the student                (same value every time)
    num / den are THIS worker's private row -> no locks needed.
    Returns the worker's private distribution counters.
    """
    counts = [0] * (NUM_COURSES * 101)
    pts = MARK_TO_POINTS
    for s, c, k, cr, m in zip(data.sid[lo:hi], data.cid[lo:hi], data.crs[lo:hi],
                              data.credit[lo:hi], data.marks[lo:hi]):
        counts[k * 101 + m] += 1
        num[s] += pts[m] * cr
        den[s] += cr
        stu_cls[s] = c
    return counts


def compute_gpa(num_rows, den_rows, lo, hi, gpa):
    """
    STEP 2 (parallel over students lo..hi-1; needs ALL step-1 rows finished)
    Adds the per-worker rows, then GPA x100 rounded HALF-UP using integers only:
        gpa_x100 = floor( (2*num + den) / (2*den) )
    """
    n = list(num_rows[0][lo:hi])
    d = list(den_rows[0][lo:hi])
    for r in range(1, len(num_rows)):
        n = list(map(add, n, num_rows[r][lo:hi]))
        d = list(map(add, d, den_rows[r][lo:hi]))
    gpa[lo:hi] = array("H", [(2 * a + b) // (2 * b) for a, b in zip(n, d)])


def rank_classes(class_ids, stu_cls, gpa, s_count):
    """
    STEP 3 (parallel over classes; needs ALL GPAs of the class finished)
    Returns {class_id: (sorted_keys, ranks)}.  Equal GPAs share a rank and the
    next rank is skipped (3.90, 3.75, 3.75, 3.60 -> 1, 2, 2, 4).
    """
    buckets = {c: [] for c in class_ids}
    for s, c, g in zip(range(1, s_count + 1), stu_cls[1:], gpa[1:]):
        b = buckets.get(c)
        if b is not None:
            b.append(((MAX_GPA - g) << SHIFT) | s)
    out = {}
    for c, keys in buckets.items():
        keys.sort()
        ranks = array("I")
        prev, rank = -1, 0
        for i, k in enumerate(keys, 1):
            g = k >> SHIFT
            if g != prev:
                rank, prev = i, g
            ranks.append(rank)
        out[c] = (array("Q", keys), ranks)
    return out


def build_distribution(count_lists):
    """Add the workers' (course, mark) counters, then turn marks into grades."""
    total = [sum(col) for col in zip(*count_lists)]
    dist = [[0] * 9 for _ in range(NUM_COURSES)]
    for c in range(NUM_COURSES):
        base = c * 101
        for m in range(101):
            dist[c][MARK_TO_GRADE[m]] += total[base + m]
    return dist


# ----------------------------------------------------------------------------
# Output (NOT timed)
# ----------------------------------------------------------------------------
def fmt_gpa(g_x100):
    return f"{g_x100 // 100}.{g_x100 % 100:02d}"


def write_outputs(outdir, s_count, gpa, ranked, dist):
    os.makedirs(outdir, exist_ok=True)

    with open(os.path.join(outdir, "gpa.csv"), "w", newline="\n") as f:
        f.write("student_id,gpa\n")
        f.writelines(f"{s},{fmt_gpa(gpa[s])}\n" for s in range(1, s_count + 1))

    with open(os.path.join(outdir, "ranks.csv"), "w", newline="\n") as f:
        f.write("class_id,student_id,gpa,rank\n")
        for c in range(1, NUM_CLASSES + 1):
            keys, ranks = ranked[c]
            f.writelines(
                f"{c},{k & MASK},{fmt_gpa(MAX_GPA - (k >> SHIFT))},{r}\n"
                for k, r in zip(keys, ranks))

    with open(os.path.join(outdir, "distribution.csv"), "w", newline="\n") as f:
        f.write("course_code,grade,count\n")
        for c in range(NUM_COURSES):
            for g, name in enumerate(GRADE_NAMES):
                f.write(f"C{c + 1:02d},{name},{dist[c][g]}\n")


def peak_memory_mb():
    """(this process, largest child process) peak resident memory in MB (Linux)."""
    import resource
    me = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    kids = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    return me, kids
