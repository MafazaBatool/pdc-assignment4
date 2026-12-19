# Design notes (material for D1)

## Dependency diagram

```
 input.csv  --(read into memory, NOT timed)-->  compact arrays (sid, cid, course, credit, marks)

 ============================ TIMED REGION STARTS ============================
 create shared memory + fork p workers                                  [overhead]

 STEP 1  PARALLEL by record range (worker w takes records w*N/p .. (w+1)*N/p)
   W1  W2  ...  Wp      each: grade lookup, num[s]+=pts*credit, den[s]+=credit,
    |   |        |            counts[(course,mark)]+=1, stu_cls[s]=class
    +---+---+----+       every worker writes ONLY its own row -> no locks
            |
   BARRIER  (a student's 5 records are scattered over all chunks)
            |
 STEP 2  PARALLEL by student range
   W1  W2  ...  Wp      add the p rows, gpa_x100 = (2*num + den) // (2*den)
    +---+---+----+
            |
   BARRIER  (ranking needs EVERY GPA of a class)
            |
 STEP 3  PARALLEL by class group (classes w, w+p, w+2p, ...)
   W1  W2  ...  Wp      bucket students by class, sort, assign ranks (ties share, skip next)
    +---+---+----+
            |
 MERGE   SERIAL (tiny): add p x 4,040 distribution counters, map marks -> grades
 ============================ TIMED REGION ENDS ==============================
 write gpa.csv, ranks.csv, distribution.csv   (NOT timed)
```

What stays serial: pool start-up, the two barriers, collecting results, the final counter merge, and
duplicated work (each step-3 worker scans the student table to find its classes). These form the serial fraction in Amdahl's Law.

## Decision on each conflict (Section 4)

| Conflict | Decision | Why / evidence |
|---|---|---|
| Speed vs identical results | All arithmetic is **whole numbers**: grade points x100 (e.g. 3.67 -> 367) times credit hours; GPA = floor((2*num + den) / (2*den)), which is exact round-half-up. Integer addition is associative, so any order of adding gives the same result. | `diff` shows no output for 1, 2, 4, 8 workers; `selftest.py` matches a Decimal(ROUND_HALF_UP) reference. |
| More workers vs overhead | Fork-based pool (workers inherit data, nothing pickled except small results). Test 1, 2, 4, 8 workers and explain the drop in efficiency beyond the physical cores. | Timing table + breakdown printed by `parallel.py` (pool_start, step times). |
| Memory vs 1 GB | Data stored in compact `array` objects (about 8 bytes/record) instead of tuples/dicts, loaded once before forking, so workers share it copy-on-write. | `measure_memory.py` (RSS and PSS sums); tens of MB, far below 1 GB. |
| Parallel vs dependent steps | Three phases with two barriers (diagram above): GPA needs all 5 records, ranking needs all GPAs of the class. | Dependency diagram + per-phase timings. |
| Shared results vs locks | **Separate counters per worker, combined afterwards.** Each worker owns a private row of num/den and a private distribution list; no locks at all. The only shared writes are `stu_cls[s]=class`, which always store the same value for a student. | Cost of combining is step 2 + the tiny merge; visible in the breakdown. |

## Why Python processes (not threads)

CPython threads share the GIL, so CPU-bound loops do not run faster. Processes bypass it.
