#!/usr/bin/env python3
"""Opisowa analiza kampanii R766 H9, zapisana w predeklaracji przed pomiarem: czy wzrost
mediany czasu slotu przy Q = 1 i Q = 2 to praca przesunieta miedzy slotami, czy praca dodana.

Przesuniecie zmienia mediane, a srednia zostawia bez zmian; dodana praca podnosi obie. Skrypt
liczy wiec obie roznice w mikrosekundach, z tych samych blokow i tych samych losowan:

  median_shift  mediana 20 median blokow (statystyka ceny z verdict.py) w liczniku minus w mianowniku;
  mean_shift    to samo dla sredniej slotu po odrzuceniu pierwszych 10% slotow (regula secondary.py);
  share_mean_below_half  udzial replikacji, w ktorych mediana rosnie, a srednia rosnie mniej niz
                o polowe tego wzrostu.

Porownania w kazdej z czterech komorek (F9-R1 i F9-X, Q = 1 i Q = 2): cena, czyli DEFAULT wobec
ablacji minimalnej, oraz dwie kontrole o identycznych planach, ktore pokazuja sam rozrzut pomiaru.

Regula czytania (README, "Analizy opisowe"), zapisywana do phase_shift_rule.tsv: slowa "glownie"
o przesunieciu wolno uzyc tylko wtedy, gdy w kazdej z czterech komorek dolna granica median_shift
przekracza 0, a share_mean_below_half wynosi co najmniej 0,95 (mostly_allowed). Gdy zachodzi tylko
pierwszy warunek, wolno napisac, ze wzrost jest zgodny z przesunieciem (consistent_allowed).
Regula nie dotyczy werdyktu H9.

Statystyka pochodzi z ``verdict.py`` (ziarno, 10 000 replikacji, losowanie blokow, percentyle).
``--selftest-r735 KATALOG_RAW`` liczy to samo na surowych danych R735 i porownuje z liczbami
policzonymi wczesniej innym skryptem; bez tego ten skrypt nie jest dowodem.
"""

import argparse
import sys
from pathlib import Path

import secondary
import verdict

HERE = Path(__file__).resolve().parent
R735 = HERE.parent / "results_20261229_R735_H9"
CELLS = [(family, q) for family in ("F9-R1", "F9-X") for q in (1, 2)]
MINIMUM_SHARE = 0.95


def comparisons(family):
    return [("price", "DEFAULT", verdict.MINIMAL_ABLATION[family]),
            ("identical_plans_r1_on", "DEFAULT", "NO_R2_CANON"),
            ("identical_plans_r1_off", "NO_R1_FACTOR", "NO_R1_NO_R2")]


def shifts(top, bottom):
    """(median_shift, mean_shift) punktowo i w replikacjach; top i bottom: blok -> (mediana, srednia) w ns."""
    blocks = sorted(top)

    def difference(picked, index):
        return float(verdict.median([top[b][index] for b in picked]) - verdict.median([bottom[b][index] for b in picked]))

    state, replicates = verdict.BOOTSTRAP_SEED, []
    for _ in range(verdict.BOOTSTRAP_REPLICATIONS):
        picked = []
        for _ in blocks:
            state, value = verdict.splitmix64(state)
            picked.append(blocks[value % len(blocks)])
        replicates.append((difference(picked, 0), difference(picked, 1)))
    return (difference(blocks, 0), difference(blocks, 1)), replicates


def interval(values):
    ordered = sorted(values)
    return verdict.percentile(ordered, verdict.CI_LOWER_PCT), verdict.percentile(ordered, verdict.CI_UPPER_PCT)


def shift_job(job):
    family, q, name, numerator, denominator, top, bottom = job
    (median_shift, mean_shift), replicates = shifts(top, bottom)
    median_low, median_high = interval([m for m, _ in replicates])
    mean_low, mean_high = interval([a for _, a in replicates])
    share = sum(m > 0 and a < m / 2 for m, a in replicates) / len(replicates)
    microseconds = {"median_shift_us": median_shift, "median_ci_low_us": median_low, "median_ci_high_us": median_high,
                    "mean_shift_us": mean_shift, "mean_ci_low_us": mean_low, "mean_ci_high_us": mean_high}
    return {"family": family, "q": q, "comparison": name, "numerator": numerator, "denominator": denominator,
            **{key: f"{float(value) / 1000:.3f}" for key, value in microseconds.items()},
            "share_mean_below_half": f"{share:.4f}"}


def shift_rows(probes, workers):
    def side(family, profile, q):
        return {block: (probes[(family, profile, q, block)]["median"], probes[(family, profile, q, block)]["trimmed_mean"])
                for block in range(1, verdict.BOOTSTRAP_BLOCKS + 1)}

    jobs = [(family, q, name, top, bottom, side(family, top, q), side(family, bottom, q))
            for family, q in CELLS for name, top, bottom in comparisons(family)]
    with secondary.ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(shift_job, jobs))


def rule_rows(rows):
    price = [row for row in rows if row["comparison"] == "price"]
    rises = [float(row["median_ci_low_us"]) > 0 for row in price]
    mostly = [rise and float(row["share_mean_below_half"]) >= MINIMUM_SHARE for rise, row in zip(rises, price)]

    def verdict_of(cells):
        return "yes" if len(cells) == len(CELLS) and all(cells) else "no"

    return [{"key": "cells_meeting_rule", "value": f"{sum(mostly)}/{len(CELLS)}"},
            {"key": "mostly_allowed", "value": verdict_of(mostly)},
            {"key": "cells_with_median_rise", "value": f"{sum(rises)}/{len(CELLS)}"},
            {"key": "consistent_allowed", "value": verdict_of(rises)}]


def analyse(raw, timing_path, out, workers):
    probes, _ = secondary.load_probes(raw, secondary.load_timing(timing_path), workers)
    rows = shift_rows(probes, workers)
    out.mkdir(parents=True, exist_ok=True)
    secondary.write_tsv(out / "phase_shift.tsv", rows)
    secondary.write_tsv(out / "phase_shift_rule.tsv", rule_rows(rows))
    return rows


# Policzone 2027-01-02, przed napisaniem tego skryptu, osobnym programem na tych samych surowych danych R735.
R735_SHIFTS = {("F9-R1", 1): (2.139, 0.605), ("F9-R1", 2): (1.870, -1.470), ("F9-X", 1): (3.723, 1.545), ("F9-X", 2): (3.260, -1.250)}


def selftest(raw, out, workers):
    rows = analyse(raw, R735 / "matrix" / "timing.tsv", out, workers)
    price = {(row["family"], row["q"]): row for row in rows if row["comparison"] == "price"}
    problems = []
    for key, expected in R735_SHIFTS.items():
        got = tuple(float(price[key][column]) for column in ("median_shift_us", "mean_shift_us"))
        if any(abs(have - want) > 0.0015 for have, want in zip(got, expected)):
            problems.append(f"{key}: {got} != {expected}")
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    print(f"SELFTEST phase_shift: {len(R735_SHIFTS) - len(problems)}/{len(R735_SHIFTS)} komorek R735 odtworzonych")
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw", type=Path, required=True, help="katalog z rozpakowanymi archiwami P8")
    parser.add_argument("--timing", type=Path, help="matrix/timing.tsv kampanii")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--selftest-r735", action="store_true")
    args = parser.parse_args()
    try:
        if args.selftest_r735:
            return selftest(args.raw, args.out, args.workers)
        if args.timing is None:
            parser.error("--timing jest wymagane poza --selftest-r735")
        rows = analyse(args.raw, args.timing, args.out, args.workers)
    except (OSError, KeyError, ValueError, secondary.SecondaryError, verdict.Problem) as exc:
        print(f"BLAD: {exc}", file=sys.stderr)
        return 2
    print(f"OK: phase_shift.tsv i phase_shift_rule.tsv w {args.out}; {rule_rows(rows)[0]['value']} komorek spelnia regule")
    return 0


if __name__ == "__main__":
    sys.exit(main())
