#!/usr/bin/env python3
"""Jak często reguła z analyze.py rozpozna prawdziwy efekt i jak często pomyli się przy jego braku.

Bloki są losowane ze zwracaniem z archiwalnych kampanii, tyle razy, ile bloków ma ten pomiar.
  efekt  FILE z wcześniejszej kampanii, RAM z R735: przełącznik działa tak, jak różniły się kampanie
  brak   oba warianty z R735: przełącznik nie działa
300 powtórzeń na komórkę, 2000 replikacji bootstrapu w każdym. Uruchomione przed pomiarem.
"""
import collections
import random
from concurrent.futures import ProcessPoolExecutor

import analyze

analyze.h9.BOOTSTRAP_REPLICATIONS = 2000
REPEATS = 300


def simulate(task):
    cell, effect, seed = task
    rng, counts = random.Random(seed), collections.Counter()
    source = {"FILE": cell["old"] if effect else cell["new"], "RAM": cell["new"]}
    data = {(variant, role): analyze.reference_blocks(cell, campaign, cell[role])
            for variant, campaign in source.items() for role in ("treatment", "ablation")}
    old, new = (analyze.reference_price(cell, cell[key]) for key in ("old", "new"))
    for _ in range(REPEATS):
        arms = {}
        for variant in analyze.VARIANTS:
            blocks = sorted(data[(variant, "treatment")])
            picked = [rng.choice(blocks) for _ in range(analyze.BLOCKS[cell["part"]])]
            for role in ("treatment", "ablation"):
                arms[(variant, role)] = {index: data[(variant, role)][block] for index, block in enumerate(picked)}
        _, ram, ratio = analyze.bootstrap(arms)
        counts[analyze.classify(old, new, float(cell["tolerance"]), ram, ratio)[0]] += 1
    return cell["cell"], cell["role"], "efekt" if effect else "brak", counts


if __name__ == "__main__":
    tasks = [(cell, effect, index) for index, cell in enumerate(analyze.cells()) for effect in (True, False)]
    print("cell\trole\tcase\tPOTWIERDZONA\tCZESCIOWA\tNIEPOTWIERDZONA")
    with ProcessPoolExecutor() as pool:
        for name, role, case, counts in pool.map(simulate, tasks):
            print(name, role, case, *(counts[key] for key in ("POTWIERDZONA", "CZESCIOWA", "NIEPOTWIERDZONA")), sep="\t")
