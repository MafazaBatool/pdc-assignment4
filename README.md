# CS-426 PDC - Assignment 04: Parallel Result Processing

Student: Mafaza Batool | Reg#: 235149 | d = 9 | seed = 235149 | Language: Python 3.10+ (multiprocessing)

## 1. One-time setup (inside Ubuntu / WSL)

```bash
sudo apt update
sudo apt install -y python3 python3-psutil python3-matplotlib time unzip
lscpu | grep -E "Model name|^CPU\(s\)"     # report this in the report (needs >= 4 cores)
```

Copy the project into your Linux home folder (much faster than /mnt/c):

```bash
cp /mnt/c/Users/User/Downloads/pdc_assignment4_mafaza_235149.zip ~/
cd ~ && unzip pdc_assignment4_mafaza_235149.zip && cd pdc_assignment4
```

(Adjust the Downloads path to wherever you saved the zip.)

## 2. Commands in order

| Step | Command | What it does |
|---|---|---|
| 0 | `python3 selftest.py` | Proves the code matches a slow Decimal-based reference. Should end with `ALL TESTS PASSED`. |
| 1 | `python3 find_n.py` | Applies the size rule: starts at N = 2,000,000, grows by 1,000,000 until serial time >= 2 s. Creates `input.csv`, saves `final_n.txt`. **Report this N.** |
| 2 | `python3 serial.py --input input.csv --no-write` | Serial time + breakdown (screenshot for the Day-3 checkpoint). |
| 3 | `python3 serial.py --input input.csv --no-write --profile` | cProfile output = slowest steps of the serial version (profiling requirement). |
| 4 | `bash verify.sh` | Runs serial and parallel (1, 2, 4, 8) and `diff`s all three files. Silent diff = identical. Screenshot the output. |
| 5 | `python3 benchmark.py` | 5 runs each (interleaved), medians -> `results.csv`, `timings_raw.csv`. Close other programs first. |
| 6 | `python3 analyze.py` | Speedup, efficiency, serial fraction f, Amdahl prediction, `speedup_chart.png`, `efficiency_chart.png`. |
| 7 | `python3 measure_memory.py` | Peak memory (RSS sum and PSS sum) for every configuration, against the 1 GB limit. |
| 8 | `/usr/bin/time -v python3 serial.py --input input.csv --no-write 2>&1 \| grep "Maximum resident"` | Optional second memory source. |

Single runs by hand:

```bash
python3 generator.py --n 2000000 --output input.csv
python3 serial.py   --input input.csv --outdir out_serial
python3 parallel.py --workers 4 --input input.csv --outdir out_parallel_4
diff -r out_serial out_parallel_4 && echo IDENTICAL
```

## 3. Tips for fair timings

- Run in Ubuntu/WSL from `~`, laptop plugged in, Windows power mode = Best performance.
- Close browsers, Teams, etc. Do not touch the laptop during `benchmark.py`.
- Use the same `input.csv` for every measurement. Do not upload `input.csv` (regenerate it with `find_n.py`, or `generator.py --n <final N>`).
- Google Colab is not suitable here: it has only 2 cores and the assignment needs at least 4.

## 4. Files

| File | Purpose |
|---|---|
| `common.py` | Grade table, integer half-up GPA rule, kernels (step 1, 2, 3), loader, writers |
| `generator.py` | Creates `input.csv` (seed 235149) |
| `find_n.py` | Automates the size rule |
| `serial.py` | Reference version (1 process) |
| `parallel.py` | Parallel version (multiprocessing, fork, shared memory) |
| `selftest.py` | Correctness tests vs an independent reference |
| `verify.sh` | Serial vs parallel `diff` for 1, 2, 4, 8 workers |
| `benchmark.py` | 5 runs per config, medians |
| `analyze.py` | Speedup, efficiency, Amdahl, charts |
| `measure_memory.py` | Peak memory via psutil |
| `DESIGN_NOTES.md` | Dependency diagram and decision on every conflict (for D1) |

## 5. AI-use statement (required by the assignment)

Suggested sentence for the report: "I used an AI assistant (Claude) to help draft the initial code structure and the benchmark scripts; I reviewed, ran and tested all code myself and can explain every line."
Only write this if it is true for you, and make sure you really can explain every line in the viva.
