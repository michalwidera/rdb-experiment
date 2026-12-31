#!/usr/bin/env python3
"""Redukcja i reguła decyzyjna pomiaru M735. Reguła jest w README; tutaj stoją jej stałe.

  analyze.py reduce --raw KATALOG    rozpakowane r735_meta_runs.tar.gz -> runs.tsv (jeden wiersz na przebieg)
  analyze.py verdict                 runs.tsv -> prices.tsv, levels.tsv i werdykt na wyjściu
  analyze.py selftest                dane syntetyczne o znanej odpowiedzi
  analyze.py proba                   kampanie z archiwum jako FILE i RAM: ma odtworzyć ich opublikowane ceny

Cena wariantu to mediana_bloków(DEFAULT) / mediana_bloków(ablacja). D = cena FILE / cena RAM. Replikacja
bootstrapu losuje numery bloków wspólnie dla czterech ramion komórki; losowanie, ziarno, liczba replikacji
i percentyl pochodzą z verdict.py kampanii H9, więc przedział ceny jest tam i tutaj liczony tak samo.
S = ln D / ln(cena wcześniejszej kampanii / cena R735), czyli część zmiany między kampaniami, którą daje
sam przełącznik.
"""
import argparse
import csv
import glob
import math
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "results_20261229_R735_H9"))
import verdict as h9  # noqa: E402

MIN_SHARE = 2 / 3
BLOCKS = {"k6c": 15, "h9": 10}
VARIANTS = ("FILE", "RAM")
K6C_WARMUP = 0.05  # summarize_run.py kampanii K6c odrzuca pierwsze 5% slotów, aparatura H9 żadnego
TRIM = 0.01  # średnia do kosztu zapisu pomija 1% najdłuższych slotów (pojedyncze postoje systemu)
RUN_COLUMNS = ["part", "block", "position", "cell", "profile", "variant", "compute_median_ns", "compute_p99_ns",
               "compute_trimmed_mean_ns", "slots", "memory_appends", "orphans", "sha256"]
K6C_PROFILE = {"DEFAULT": "ALGSTRUCT", "NO_R1_NO_R2": "STRUCT"}
H9_MEMORY = re.compile(r"^LOGICAL substrat: dopisania=(\d+) ", re.M)
K6C_MEMORY = re.compile(r"^MATERIALIZED trwale: .*pamieciowe: dopisania=(\d+) ", re.M)


class Problem(RuntimeError):
    pass


def read_tsv(path, delimiter="\t"):
    with Path(path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def write_tsv(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cells():
    return read_tsv(HERE / "cells.tsv")


# ── redukcja ─────────────────────────────────────────────────────────────────────────────────────

def probe(path, warmup):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "iter,compute_ns,wake_lag_ns,e2e_ns":
        raise Problem(f"{path}: nagłówek sondy")
    compute = [int(line.split(",", 2)[1]) for line in lines[1:]]
    if not compute:
        raise Problem(f"{path}: pusta sonda")
    ordered = sorted(compute)
    kept = ordered[:max(1, len(ordered) - int(TRIM * len(ordered)))]
    return {"median": int(statistics.median(compute[int(len(compute) * warmup):])),
            "mean": round(statistics.mean(kept)), "slots": len(compute)}


def one_match(pattern, path):
    found = pattern.findall(Path(path).read_text(encoding="utf-8", errors="replace"))
    if len(found) != 1:
        raise Problem(f"{path}: {len(found)} wierszy licznika, oczekiwano 1")
    return found[0]


def reduce_h9(raw, schedule):
    rows = []
    for plan in schedule:
        name = f"{int(plan['position']):02d}_{plan['cell']}_{plan['profile']}_{plan['variant']}"
        run = raw / "h9" / "raw" / f"b{int(plan['block']):02d}" / name
        summary, = read_tsv(run / "summary.tsv")
        data = probe(run / "slot.csv", 0)
        if any(summary[key] != plan[key] for key in plan) or int(summary["compute_median_ns"]) != data["median"]:
            raise Problem(f"{run}: podsumowanie niezgodne z planem albo sondą")
        if int(summary["lost_records"]) != 0:
            raise Problem(f"{run}: utracone rekordy")
        rows.append(dict(plan, compute_median_ns=data["median"], compute_p99_ns=summary["compute_p99_ns"],
                         compute_trimmed_mean_ns=data["mean"], slots=data["slots"],
                         memory_appends=int(one_match(H9_MEMORY, run / "run.err")),
                         orphans=summary["orphans"], sha256=summary["sha256"]))
    return rows


def reduce_k6c(raw, schedule):
    base = raw / "k6c"
    checks = {(row["block"], row["position"]): row for row in read_tsv(base / "checks.tsv")}
    runs = read_tsv(base / "runs.csv", ",")
    if len(checks) != len(schedule) or len(runs) != len(schedule):
        raise Problem(f"K6c: {len(runs)} przebiegów i {len(checks)} kontroli, plan ma {len(schedule)}")
    rows = []
    for plan, summary in zip(schedule, runs):  # runs.csv jest w kolejności wykonania
        check = checks[(plan["block"], plan["position"])]
        tag = f"b{int(plan['block']):02d}_{int(plan['position']):02d}_{plan['cell']}_{plan['profile']}_{plan['variant']}"
        run = base / "runs" / tag
        data = probe(run / "e1_probe.csv", K6C_WARMUP)
        wanted = (plan["cell"], f"{plan['variant']}-{plan['profile']}", plan["block"])
        if (summary["case"], summary["profile"], summary["rep"]) != wanted \
                or any(check[key] != plan[key] for key in ("cell", "profile", "variant")) \
                or int(summary["compute_median_ns"]) != data["median"]:
            raise Problem(f"{run}: podsumowanie niezgodne z planem albo sondą")
        rows.append(dict(plan, compute_median_ns=data["median"], compute_p99_ns=summary["compute_p99_ns"],
                         compute_trimmed_mean_ns=data["mean"], slots=data["slots"],
                         memory_appends=int(one_match(K6C_MEMORY, run / "xretractor.log")),
                         orphans=check["orphans"], sha256=check["sha256"]))
    return rows


def reduce_all(raw):
    schedule = read_tsv(HERE / "schedule.tsv")
    rows = []
    for part, reducer in (("k6c", reduce_k6c), ("h9", reduce_h9)):
        if (raw / part / "COMPLETE").exists():
            rows += reducer(raw, [row for row in schedule if row["part"] == part])
        else:
            print(f"UWAGA: część {part} nie jest kompletna; bez niej nie ma werdyktu tej części")
    if not rows:
        raise Problem("żadna część nie jest kompletna")
    write_tsv(HERE / "runs.tsv", [{key: row[key] for key in RUN_COLUMNS} for row in rows])
    return rows


# ── statystyka ───────────────────────────────────────────────────────────────────────────────────

def bootstrap(arms):
    """arms: {(wariant, rola): {blok: mediana}}; zwraca punkt i 95% CI cen FILE, RAM i ich ilorazu D."""
    blocks = sorted(arms[("FILE", "treatment")])
    if any(sorted(values) != blocks for values in arms.values()):
        raise Problem("ramiona mają różne bloki")

    def prices(picked):
        mid = {key: statistics.median([values[b] for b in picked]) for key, values in arms.items()}
        file, ram = (mid[(variant, "treatment")] / mid[(variant, "ablation")] for variant in VARIANTS)
        return file, ram, file / ram

    point, state, samples = prices(blocks), h9.BOOTSTRAP_SEED, []
    for _ in range(h9.BOOTSTRAP_REPLICATIONS):
        picked = []
        for _ in blocks:
            state, value = h9.splitmix64(state)
            picked.append(blocks[value % len(blocks)])
        samples.append(prices(picked))
    out = []
    for index in range(3):
        ordered = sorted(sample[index] for sample in samples)
        out.append((point[index], h9.percentile(ordered, h9.CI_LOWER_PCT), h9.percentile(ordered, h9.CI_UPPER_PCT)))
    return out


def reference_blocks(cell, campaign, profile):
    """Mediany przebiegów wcześniejszej kampanii dla jednej komórki i profilu: {blok: ns}."""
    base = ROOT / campaign
    if cell["part"] == "h9":
        family, q = cell["cell"].split("_Q")
        return {int(row["block"]): int(row["compute_median_ns"]) for row in read_tsv(base / "matrix" / "timing.tsv")
                if (row["family"], row["q"], row["profile"]) == (family, q, profile)}
    rows = [row for path in sorted(glob.glob(str(base / "ablation" / "*" / "runs.csv"))) for row in read_tsv(path, ",")]
    return {int(row["rep"]): int(row["compute_median_ns"]) for row in rows
            if (row["case"], row["profile"]) == (cell["cell"], K6C_PROFILE[profile])}


def reference_price(cell, campaign):
    top, bottom = (statistics.median(reference_blocks(cell, campaign, cell[role]).values())
                   for role in ("treatment", "ablation"))
    return top / bottom


def classify(old, new, tolerance, ram, ratio):
    """Trzy warunki z README; zwraca klasę i S z przedziałem."""
    change = math.log(old / new)
    share = sorted(math.log(value) / change for value in ratio[1:])
    point = math.log(ratio[0]) / change
    direction = share[0] > 0  # cały przedział D po stronie zmiany między kampaniami
    if not direction:
        verdict = "NIEPOTWIERDZONA"
    elif point >= MIN_SHARE and abs(ram[0] / new - 1) <= tolerance:
        verdict = "POTWIERDZONA"
    else:
        verdict = "CZESCIOWA"
    return verdict, (point, *share)


def evaluate(rows, parts, check_validity=True):
    grouped = {}
    for row in rows:
        key = (row["cell"], row["variant"], row["profile"])
        if int(row["block"]) in grouped.setdefault(key, {}):
            raise Problem(f"zdublowany przebieg {key} blok {row['block']}")
        grouped[key][int(row["block"])] = row
    out = []
    for cell in cells():
        if cell["part"] not in parts:
            continue
        arms, sums = {}, {}
        for variant in VARIANTS:
            for role in ("treatment", "ablation"):
                chosen = grouped.get((cell["cell"], variant, cell[role]), {})
                if check_validity and len(chosen) != BLOCKS[cell["part"]]:
                    raise Problem(f"{cell['cell']} {variant} {cell[role]}: {len(chosen)} bloków")
                arms[(variant, role)] = {block: int(row["compute_median_ns"]) for block, row in chosen.items()}
                for row in chosen.values() if check_validity else ():
                    if (int(row["orphans"]) > 0) != (variant == "FILE"):
                        raise Problem(f"{cell['cell']} blok {row['block']}: wariant {variant}, .meta {row['orphans']}")
                    sums.setdefault(role, set()).add(row["sha256"])
        if any(len(values) != 1 for values in sums.values()):
            raise Problem(f"{cell['cell']}: wynik zapytania różni się między przebiegami albo wariantami")
        file, ram, ratio = bootstrap(arms)
        old, new = (reference_price(cell, cell[key]) for key in ("old", "new"))
        verdict, share = classify(old, new, float(cell["tolerance"]), ram, ratio)
        if cell["role"] != "decisive":
            verdict = "OPISOWA"
        out.append({"part": cell["part"], "cell": cell["cell"], "role": cell["role"], "old": old, "new": new,
                    "file": file, "ram": ram, "D": ratio, "S": share, "verdict": verdict})
    return out


def part_verdict(results, part):
    chosen = [row["verdict"] for row in results if row["part"] == part and row["role"] == "decisive"]
    if not chosen:
        return "brak danych"
    return chosen[0] if len(set(chosen)) == 1 else "CZESCIOWA"


def show(results):
    def span(value):
        return f"{value[0]:.4f} [{value[1]:.4f}; {value[2]:.4f}]"
    for row in results:
        print(f"{row['cell']:9s} {row['role']:11s} kampanie {row['old']:.4f} -> {row['new']:.4f}  FILE {span(row['file'])}  "
              f"RAM {span(row['ram'])}  D {span(row['D'])}  S {row['S'][0]:.2f} [{row['S'][1]:.2f}; {row['S'][2]:.2f}]  {row['verdict']}")


def level_rows(rows):
    """Opis bez progu: mediany ramion i koszt jednego zapisu z różnicy średnich."""
    out = []
    for cell in cells():
        for profile in (cell["treatment"], cell["ablation"]):
            arms = {variant: [row for row in rows if (row["cell"], row["profile"], row["variant"]) ==
                              (cell["cell"], profile, variant)] for variant in VARIANTS}
            if not all(arms.values()):
                continue
            median = {variant: statistics.median(int(row["compute_median_ns"]) for row in chosen)
                      for variant, chosen in arms.items()}
            mean = {variant: statistics.median(int(row["compute_trimmed_mean_ns"]) for row in chosen)
                    for variant, chosen in arms.items()}
            appends = int(arms["FILE"][0]["memory_appends"]) / int(arms["FILE"][0]["slots"])
            old, new = (statistics.median(reference_blocks(cell, cell[key], profile).values()) for key in ("old", "new"))
            out.append({"cell": cell["cell"], "profile": profile, "median_file_us": f"{median['FILE'] / 1000:.1f}",
                        "median_ram_us": f"{median['RAM'] / 1000:.1f}", "ram_to_file": f"{median['RAM'] / median['FILE']:.3f}",
                        "campaign_old_us": f"{old / 1000:.1f}", "campaign_new_us": f"{new / 1000:.1f}",
                        "campaign_new_to_old": f"{new / old:.3f}", "memory_appends_per_slot": f"{appends:.3f}",
                        "write_cost_us": f"{(mean['FILE'] - mean['RAM']) / 1000 / appends:.1f}"})
    return out


def run_verdict():
    rows = read_tsv(HERE / "runs.tsv")
    parts = sorted({row["part"] for row in rows}, reverse=True)
    results = evaluate(rows, parts)
    show(results)
    for part in parts:
        print(f"WERDYKT {part}: przyczyna {part_verdict(results, part)}")
    write_tsv(HERE / "prices.tsv", [
        dict({key: row[key] for key in ("part", "cell", "role", "verdict")},
             **{f"campaign_{key}": f"{row[key]:.6f}" for key in ("old", "new")},
             **{f"{key}{suffix}": f"{row[key][index]:.6f}" for key in ("file", "ram", "D", "S")
                for index, suffix in enumerate(("", "_low", "_high"))}) for row in results])
    write_tsv(HERE / "levels.tsv", level_rows(rows))


# ── dowody skryptu ───────────────────────────────────────────────────────────────────────────────

PUBLISHED = {  # punkt i 95% CI z README kampanii R735 H9 i z verdict.log
    "F9-R2_Q8": ((0.9170, 0.9150, 0.9274), (0.9934, 0.9702, 1.0157)),
    "F9-R1_Q8": ((0.9799, 0.9495, 0.9934), (0.9402, 0.9363, 1.0108)),
    "F9-X_Q8": ((0.7399, 0.7207, 0.7437), (0.9664, 0.9062, 0.9701)),
    "F9-R1_Q1": ((1.630, None, None), (1.029, 1.012, 1.037)),
    "F9-X_Q1": ((1.477, None, None), (1.045, 1.035, 1.050)),
    "W2_Q08": ((1.061, None, None), (1.003, None, None)),
    "W3_d1": ((1.056, None, None), (1.002, None, None)),
    "W3_d3": ((1.103, None, None), (1.006, None, None)),
    "W8_Q08": ((0.990, None, None), (1.006, None, None)),
    "W9_Q08": ((0.913, None, None), (0.980, None, None)),
}


def run_proba():
    rows = [{"cell": cell["cell"], "variant": variant, "profile": cell[role], "block": block, "compute_median_ns": value}
            for cell in cells() for variant, key in zip(VARIANTS, ("old", "new")) for role in ("treatment", "ablation")
            for block, value in reference_blocks(cell, cell[key], cell[role]).items()]
    results = evaluate(rows, ("h9", "k6c"), check_validity=False)
    show(results)
    checked, bad = 0, []
    for row in results:
        for have, want in zip((row["file"], row["ram"]), PUBLISHED[row["cell"]]):
            for value, target in zip(have, want):
                if target is None:
                    continue
                checked += 1
                digits = 4 if row["cell"].endswith("_Q8") else 3
                if abs(value - target) > 0.5001 * 10 ** -digits:
                    bad.append(f"{row['cell']}: {value:.5f} zamiast {target}")
        checked += 1
        if abs(row["S"][0] - 1) > 1e-9:
            bad.append(f"{row['cell']}: S = {row['S'][0]}, a kampanie porównane same ze sobą dają 1")
    for line in bad:
        print(f"FAIL {line}")
    print(f"PROBA: {checked - len(bad)}/{checked} liczb z archiwum odtworzonych")
    return 1 if bad else 0


def run_selftest():
    def rows_for(price_file, price_ram, noise=0.004, orphan_file=1, sha_ram="s"):
        out = []
        for cell in cells():
            for variant, price in (("FILE", price_file), ("RAM", price_ram)):
                for role in ("treatment", "ablation"):
                    for block in range(1, BLOCKS[cell["part"]] + 1):
                        wobble = 1 + noise * ((block * 7 + len(variant)) % 5 - 2)
                        out.append({"cell": cell["cell"], "variant": variant, "profile": cell[role], "block": block,
                                    "orphans": orphan_file if variant == "FILE" else 0,
                                    "sha256": sha_ram if variant == "RAM" else "s",
                                    "compute_median_ns": round(1e6 * wobble * (price(cell) if role == "treatment" else 1))})
        return out

    def old(cell):
        return reference_price(cell, cell["old"])

    def new(cell):
        return reference_price(cell, cell["new"])

    def verdicts(rows):
        results = evaluate(rows, ("h9", "k6c"))
        return {part_verdict(results, part) for part in ("h9", "k6c")}

    cases = [("FILE = wcześniejsza kampania, RAM = R735", rows_for(old, new), {"POTWIERDZONA"}),
             ("przełącznik bez wpływu", rows_for(new, new), {"NIEPOTWIERDZONA"}),
             ("wpływ w przeciwną stronę", rows_for(new, old), {"NIEPOTWIERDZONA"}),
             ("połowa zmiany", rows_for(lambda c: math.sqrt(old(c) * new(c)), new), {"CZESCIOWA"}),
             ("po jednej komórce bez wpływu",
              rows_for(lambda c: (new if c["cell"] in ("F9-X_Q1", "W3_d1") else old)(c), new), {"CZESCIOWA"}),
             ("RAM nie odtwarza R735", rows_for(lambda c: 1.12 * old(c), lambda c: 1.12 * new(c)), {"CZESCIOWA"})]
    bad = 0
    for name, rows, wanted in cases:
        got = verdicts(rows)
        bad += got != wanted
        print(f"{'OK  ' if got == wanted else 'FAIL'} {name}: {', '.join(sorted(got))}")
    broken = [("brak przebiegu", rows_for(old, new)[1:]),
              ("FILE bez zapisu .meta", rows_for(old, new, orphan_file=0)),
              ("inny wynik zapytania w RAM", rows_for(old, new, sha_ram="t"))]
    for name, rows in broken:
        try:
            evaluate(rows, ("h9", "k6c"))
            print(f"FAIL {name}: przyjęte")
            bad += 1
        except Problem as exc:
            print(f"OK   {name}: odmowa ({exc})")
    print(f"SELFTEST: {len(cases) + len(broken) - bad}/{len(cases) + len(broken)}")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("reduce", "verdict", "selftest", "proba"))
    parser.add_argument("--raw", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "reduce":
            if args.raw is None:
                parser.error("reduce wymaga --raw")
            print(f"OK: runs.tsv, {len(reduce_all(args.raw))} przebiegów")
        elif args.command == "verdict":
            run_verdict()
        else:
            return run_selftest() if args.command == "selftest" else run_proba()
    except (Problem, OSError, KeyError, ValueError) as exc:
        print(f"BLAD: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
