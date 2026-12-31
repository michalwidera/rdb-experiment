#!/usr/bin/env python3
"""Kolejność przebiegów: schedule.tsv z cells.tsv i stałego ziarna.

Blok zawiera każdą komórkę swojej części jeden raz, w losowej kolejności. Cztery ramiona komórki
(DEFAULT i ablacja, FILE i RAM) biegną w bloku jedno po drugim, też w losowej kolejności, więc
wolny dryf maszyny dotyka ich tak samo. `--check` porównuje plik z wynikiem generatora.
"""
import csv
import io
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLOCKS = {"k6c": 15, "h9": 10}
VARIANTS = ("FILE", "RAM")
COLUMNS = ["part", "block", "position", "cell", "profile", "variant"]


def cells():
    with (HERE / "cells.tsv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def schedule():
    rows = []
    for part, blocks in BLOCKS.items():
        rng = random.Random(f"20261231-meta-{part}")
        chosen = [cell for cell in cells() if cell["part"] == part]
        for block in range(1, blocks + 1):
            order = chosen[:]
            rng.shuffle(order)
            position = 0
            for cell in order:
                arms = [(profile, variant) for profile in (cell["treatment"], cell["ablation"]) for variant in VARIANTS]
                rng.shuffle(arms)
                for profile, variant in arms:
                    position += 1
                    rows.append([part, block, position, cell["cell"], profile, variant])
    return rows


def main():
    text = io.StringIO()
    writer = csv.writer(text, delimiter="\t", lineterminator="\n")
    writer.writerow(COLUMNS)
    rows = schedule()
    writer.writerows(rows)
    target = HERE / "schedule.tsv"
    if sys.argv[1:] == ["--check"]:
        if target.read_text(encoding="utf-8") != text.getvalue():
            sys.exit("BLAD: schedule.tsv różni się od wyniku generatora")
        print(f"OK: schedule.tsv zgodny, {len(rows)} przebiegów")
        return
    if target.exists():
        sys.exit("BLAD: schedule.tsv już istnieje")
    target.write_text(text.getvalue(), encoding="utf-8")
    print(f"OK: {len(rows)} przebiegów")


if __name__ == "__main__":
    main()
