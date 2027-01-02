#!/usr/bin/env python3
"""Jak czesto sam rozrzut pomiaru zmienilby werdykt H9, gdyby silnik nie zmienil zadnego czasu.

Uruchomione raz, przed kampania R766. Nie nalezy do procedury decyzyjnej i niczego w niej nie zmienia.

Kampanie sa symulowane z 1440 median R735 (silnik 0.1.18). W F9-R2 i F9-R1 po dwa profile maja
identyczny plan, wiec kazdy plan ma 40 zmierzonych blokow, a nie 20. Symulowana kampania losuje
z nich ze zwracaniem 20 blokow licznika i 20 mianownika i liczy gorna granice przedzialu ta sama
statystyka co verdict.py (2000 replikacji). F9-X ma cztery rozne plany i losuje ze swoich 20 i 20.

  zmierzone     plany maja takie rozklady czasu, jakie zmierzono w R735
  bez_roznicy   w F9-R2 i F9-R1 oba plany maja ten sam rozklad, czyli prawdziwa cena wynosi 1
"""
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

import secondary
import verdict

TIMING = Path(__file__).resolve().parent.parent / "results_20261229_R735_H9" / "matrix" / "timing.tsv"
PLANS = {"F9-R2": (("DEFAULT", "NO_R1_FACTOR"), ("NO_R2_CANON", "NO_R1_NO_R2")),
         "F9-R1": (("DEFAULT", "NO_R2_CANON"), ("NO_R1_FACTOR", "NO_R1_NO_R2")),
         "F9-X": (("DEFAULT",), ("NO_R1_NO_R2",))}
REPLICATIONS = 2000
CAMPAIGNS_PER_TASK, TASKS = 50, 20


def upper_limit(rng, top, bottom):
    picks = [rng.choices(range(len(top)), k=len(top)) for _ in range(REPLICATIONS)]
    ratios = sorted(median([top[i] for i in pick]) / median([bottom[i] for i in pick]) for pick in picks)
    return verdict.percentile(ratios, verdict.CI_UPPER_PCT)


def simulate(task):
    scenario, seed, populations = task
    rng = random.Random(seed)
    campaigns = []
    for _ in range(CAMPAIGNS_PER_TASK):
        fits = []
        for family, (top, bottom) in populations.items():
            if scenario == "bez_roznicy" and family != "F9-X":
                top = bottom = top + bottom
            blocks = verdict.BOOTSTRAP_BLOCKS
            fits.append(upper_limit(rng, rng.choices(top, k=blocks), rng.choices(bottom, k=blocks)) <= 1.05)
        campaigns.append(fits)
    return campaigns


def main():
    timing = secondary.load_timing(TIMING)
    populations = {family: tuple([value for profile in side for value in secondary.blocks_of(timing, family, profile, 8).values()]
                                 for side in sides) for family, sides in PLANS.items()}
    print("scenario", "campaigns", *(f"{family}_within_1.05" for family in PLANS), "h9_supported", "all_three", sep="\t")
    with ProcessPoolExecutor() as pool:
        for index, scenario in enumerate(("zmierzone", "bez_roznicy")):
            tasks = [(scenario, 20270102 + 100 * index + task, populations) for task in range(TASKS)]
            runs = [fits for part in pool.map(simulate, tasks) for fits in part]
            shares = [sum(fits[i] for fits in runs) / len(runs) for i in range(len(PLANS))]
            shares += [sum(sum(fits) >= 2 for fits in runs) / len(runs), sum(all(fits) for fits in runs) / len(runs)]
            print(scenario, len(runs), *(f"{share:.3f}" for share in shares), sep="\t")
    return 0


if __name__ == "__main__":
    sys.exit(main())
