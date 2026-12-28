#!/usr/bin/env python3
"""Cena = mediana po blokach (DEFAULT) / mediana po blokach (ablacja minimalna); 95% CI z bootstrapu bloków parami.

  ./summarize.py fast.tsv
"""

import csv
import random
import statistics
import sys

ABLATION = {"F9_R2": "NO_R2_CANON", "F9_R1": "NO_R1_FACTOR", "F9_X": "NO_R1_NO_R2"}
REPLICATES = 4000

groups = {}
with open(sys.argv[1], encoding="utf-8") as handle:
    for row in csv.DictReader(handle, delimiter="\t"):
        cell = groups.setdefault((row["family"], int(row["q"][1:]), row["index"]), {})
        cell.setdefault(int(row["block"]), {})[row["profile"]] = (float(row["median_ns"]), float(row["mean_ns"]))

generator = random.Random(1)
print("| Rodzina | Q | Indeks | Bloki | DEFAULT [us] | Ablacja [us] | Cena mediany [95% CI] | Cena średniej |")
print("|---|---:|---|---:|---:|---:|---:|---:|")
for (family, q, index), blocks in sorted(groups.items()):
    def medians(sample, column):
        return [statistics.median(blocks[b][p][column] for b in sample) for p in ("DEFAULT", ABLATION[family])]

    def ratio(sample, column):
        default, ablation = medians(sample, column)
        return default / ablation

    keys = sorted(blocks)
    boot = sorted(ratio(generator.choices(keys, k=len(keys)), 0) for _ in range(REPLICATES))
    low, high = boot[int(REPLICATES * 0.025)], boot[int(REPLICATES * 0.975) - 1]
    default, ablation = medians(keys, 0)
    print(f"| {family.replace('_', '-')} | {q} | {index} | {len(keys)} | {default / 1e3:.2f} | {ablation / 1e3:.2f} | "
          f"{ratio(keys, 0):.3f} [{low:.3f}; {high:.3f}] | {ratio(keys, 1):.3f} |")
