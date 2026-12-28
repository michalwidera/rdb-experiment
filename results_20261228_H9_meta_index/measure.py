#!/usr/bin/env python3
"""Mediana i średnia czasu slotu na planach H9: profil x indeks NULL strumieni w pamięci (OFF/ON).

  VARIANTS=<katalog z build_variants.sh> ./measure.py fast  40 Q1,Q2,Q8,Q32 fast.tsv
  VARIANTS=<katalog z build_variants.sh> ./measure.py paced  6 Q8           paced.tsv

fast:  -f, komórki po kolei na jednym rdzeniu, w każdym bloku w losowej kolejności (ziarno 711).
paced: tempo rzeczywiste, 24 komórki naraz na 12 rdzeniach; slot liczy ok. 0,1 ms i przez resztę czasu śpi.
Każdy przebieg ma świeży katalog w /dev/shm i tę samą nazwę programu. Pierwsze 5% slotów odpada.
"""

import csv
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

H9 = Path(__file__).resolve().parent.parent / "results_20261103_R593_H9"
ABLATION = {"F9_R2": "NO_R2_CANON", "F9_R1": "NO_R1_FACTOR", "F9_X": "NO_R1_NO_R2"}
SLOTS = {"F9_R2": 3000, "F9_R1": 6000, "F9_X": 6000}


def run(number, cell, fast):
    block, family, q, profile, index = cell
    work = Path(tempfile.mkdtemp(prefix="h9meta.", dir="/dev/shm"))
    try:
        (work / "temp").mkdir()
        shutil.copy(Path(os.environ["VARIANTS"]) / f"{index}-{profile}/src/retractor/xretractor", work)
        shutil.copy(H9 / "rql" / f"{family}_{q}.rql", work / "query.rql")
        for source in (H9 / "data/main").glob("*.txt"):
            shutil.copy(source, work)
        env = dict(os.environ, RDB_BENCH_CSV=str(work / "slot.csv"), RDB_BENCH_LOGICAL="1",
                   RDB_NAMESPACE=f"h9meta{number}", XDG_CONFIG_HOME=str(work), TMPDIR=str(work))
        cpu = "6" if fast else str(number % 12 + 2)
        command = ["taskset", "-c", cpu, "./xretractor", "query.rql", "-m", str(SLOTS[family]), "-r", "-k"]
        done = subprocess.run(command + (["-f"] if fast else []), cwd=work, env=env, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=300)
        if done.returncode:
            raise RuntimeError(f"{cell}: kod {done.returncode}, {done.stderr[:300]}")
        with open(work / "slot.csv", encoding="utf-8") as handle:
            compute = [int(row["compute_ns"]) for row in csv.DictReader(handle)]
        compute = compute[len(compute) // 20:]
        orphans = sum(not meta.with_suffix("").exists() for meta in (work / "temp").glob("*.meta"))
        return (*cell, statistics.median(compute), statistics.mean(compute), orphans)
    finally:
        shutil.rmtree(work)


def main():
    fast, blocks, qs, out = sys.argv[1] == "fast", int(sys.argv[2]), sys.argv[3].split(","), sys.argv[4]
    generator = random.Random(711)
    cells = []
    for block in range(blocks):
        part = [(block, family, q, profile, index) for family in ABLATION for q in qs
                for profile in ("DEFAULT", ABLATION[family]) for index in ("OFF", "ON")]
        generator.shuffle(part)
        cells += part
    with ThreadPoolExecutor(1 if fast else 24) as pool:
        rows = sorted(pool.map(lambda item: run(*item, fast), enumerate(cells)))
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["block", "family", "q", "profile", "index", "median_ns", "mean_ns", "meta_without_data"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
