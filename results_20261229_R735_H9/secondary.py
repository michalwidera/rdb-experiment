#!/usr/bin/env python3
"""Opisowe analizy wtorne kampanii R735 H9, zapisane w predeklaracji przed pomiarem.

Zaden wynik tego skryptu nie ma progu i zaden nie zmienia werdyktu: werdykt wydaje
wylacznie ``verdict.py``. Skrypt liczy te same wielkosci, ktore dla K26v3 podaje
artykul, zeby po zmianie silnika mozna bylo je zastapic liczbami jednej kampanii:

  ratios.tsv    cena DEFAULT/ablacja minimalna dla kazdej rodziny i kazdego Q;
                cena DEFAULT/kontrola pusta przy Q=8 (F9-R2, F9-R1);
                cztery profile F9-X przy Q=8 wobec NO_R1_NO_R2;
  phases.tsv    F9-R1 i F9-X, Q=1 i Q=2: srednia i p99 czasu slotu po odrzuceniu
                pierwszych 10% slotow, mediana z 20 blokow, cztery profile;
  overruns.tsv  sloty dluzsze od najdluzszego (dolna granica) i od najkrotszego
                (gorna granica) slotu rodziny oraz najwiekszy udzial p99 w slocie;
  medians.tsv   mediana median blokow w kazdej z 72 komorek obok tej samej liczby
                z K26v3 (dwie rozne kampanie, zestawienie bez testu).

Statystyka pochodzi z aparatury kampanii: ``verdict.paired_bootstrap_ratio`` (ziarno
i 10 000 replikacji zamrozone) oraz ``verdict.median``. Reguly faz sa kopia
``results_20261116_issue623_step1/diagnose.py``, a reguly przekroczen kopia
``rdb-artifact/bin/check_k26v3_slots.py``.

``--selftest-k26v3 KATALOG_RAW`` liczy to samo na surowych danych K26v3 i zada
liczb opublikowanych w artykule; bez tego skrypt nie jest dowodem.
"""

import argparse
import csv
import re
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path

import verdict

HERE = Path(__file__).resolve().parent
K26V3 = HERE.parent / "results_20260814_K26v3"
FAMILIES = ["F9-R2", "F9-R1", "F9-X"]
PROFILES = ["DEFAULT", "NO_R2_CANON", "NO_R1_FACTOR", "NO_R1_NO_R2"]
Q_GRID = [1, 2, 4, 8, 16, 32]
SCALE = "4_1"
PROBE = re.compile(r"^(F9-(?:R1|R2|X))/raw/block-(\d+)/q-(\d+)/order-\d+_(\w+)/slot\.csv$")
HEADER = "iter,compute_ns,wake_lag_ns,e2e_ns"
PHASE_FAMILIES = {"F9-R1", "F9-X"}
PHASE_Q = {1, 2}


class SecondaryError(RuntimeError):
    pass


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def write_tsv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def slot_bounds():
    """Najkrotszy i najdluzszy slot rodziny w ns przy skali pomiaru."""
    bounds = {}
    for row in read_tsv(K26V3 / "calib" / "slots.tsv"):
        if row["scale"] == SCALE:
            bounds[row["family"].replace("_", "-")] = (
                int(Fraction(row["min_slot_ms"]) * 10**6), int(Fraction(row["max_slot_ms"]) * 10**6))
    return bounds


def percentile99(values):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(0.99 * len(ordered)))]


def read_probe(task):
    """Jedna sonda -> wielkosci potrzebne dalej; surowych probek nie przekazujemy."""
    path, family, q, (low, high) = task
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != HEADER:
        raise SecondaryError(f"{path}: nieoczekiwany naglowek sondy")
    compute = [int(line.split(",", 2)[1]) for line in lines[1:]]
    out = {"rows": len(compute), "median": int(statistics.median(compute)), "p99": percentile99(compute),
           "over_longest": sum(value > high for value in compute),
           "over_shortest": sum(value > low for value in compute), "max": max(compute)}
    if family in PHASE_FAMILIES and q in PHASE_Q:
        stable = compute[max(30, len(compute) // 10):]
        out["trimmed_mean"] = statistics.mean(stable)
        out["trimmed_p99"] = sorted(stable)[int(0.99 * len(stable))]
    return out


def load_probes(raw, timing, workers):
    bounds = slot_bounds()
    keys, tasks = [], []
    for path in sorted(raw.rglob("slot.csv")):
        match = PROBE.match(str(path.relative_to(raw)))
        if not match:
            continue
        family, block, q, profile = match[1], int(match[2]), int(match[3]), match[4]
        keys.append((family, profile, q, block))
        tasks.append((path, family, q, bounds[family]))
    if len(keys) != len(set(keys)) or set(keys) != set(timing):
        raise SecondaryError(f"sondy {len(keys)} nie pokrywaja {len(timing)} wierszy timing.tsv")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        probes = dict(zip(keys, pool.map(read_probe, tasks, chunksize=16)))
    for key, probe in probes.items():
        if (probe["median"], probe["p99"]) != (timing[key]["median"], timing[key]["p99"]):
            raise SecondaryError(f"{key}: mediana albo p99 sondy rozni sie od timing.tsv")
    return probes, bounds


def load_timing(path):
    timing = {}
    for row in read_tsv(path):
        key = (row["family"], row["profile"], int(row["q"]), int(row["block"]))
        if key in timing:
            raise SecondaryError(f"{path}: zdublowany wiersz {key}")
        timing[key] = {"median": int(row["compute_median_ns"]), "p99": int(row["compute_p99_ns"]),
                       "slot": int(row["slot_ns"]), "lost": int(row["lost_records"])}
    if len(timing) != 1440:
        raise SecondaryError(f"{path}: {len(timing)} wierszy, oczekiwano 1440")
    return timing


def blocks_of(timing, family, profile, q):
    return {block: timing[(family, profile, q, block)]["median"] for block in range(1, verdict.BOOTSTRAP_BLOCKS + 1)}


def ratio_job(job):
    comparison, family, q, numerator, denominator, top, bottom = job
    point, low, high = verdict.paired_bootstrap_ratio(top, bottom)
    return {"comparison": comparison, "family": family, "q": q, "numerator": numerator,
            "denominator": denominator, "numerator_ns": float(verdict.median(list(top.values()))),
            "denominator_ns": float(verdict.median(list(bottom.values()))),
            "ratio": f"{float(point):.6f}", "ci_low": f"{float(low):.6f}", "ci_high": f"{float(high):.6f}"}


def ratio_rows(timing, workers):
    wanted = [("price", family, q, "DEFAULT", verdict.MINIMAL_ABLATION[family])
              for family in FAMILIES for q in Q_GRID]
    wanted += [("empty_control", family, 8, "DEFAULT", verdict.EMPTY_CONTROL[family])
               for family in FAMILIES if verdict.EMPTY_CONTROL[family]]
    wanted += [("f9x_profiles", "F9-X", 8, profile, "NO_R1_NO_R2")
               for profile in ("NO_R1_FACTOR", "NO_R2_CANON", "DEFAULT")]
    jobs = [(name, family, q, top, bottom, blocks_of(timing, family, top, q), blocks_of(timing, family, bottom, q))
            for name, family, q, top, bottom in wanted]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(ratio_job, jobs))


def phase_rows(probes):
    rows = []
    for family in ("F9-R1", "F9-X"):
        for q in sorted(PHASE_Q):
            for profile in PROFILES:
                cells = [probes[(family, profile, q, block)] for block in range(1, 21)]
                rows.append({"family": family, "q": q, "profile": profile,
                             "mean_us": f"{statistics.median(c['trimmed_mean'] for c in cells) / 1000:.3f}",
                             "p99_us": f"{statistics.median(c['trimmed_p99'] for c in cells) / 1000:.3f}"})
    return rows


def overrun_rows(probes, timing):
    def count(name, keys):
        chosen = [probes[key] for key in keys]
        return [(f"{name}_slots", sum(p["over_longest"] for p in chosen)),
                (f"{name}_runs", sum(p["over_longest"] > 0 for p in chosen))]

    share, key = max((Fraction(row["p99"], row["slot"]), key) for key, row in timing.items())
    rows = [("runs", len(probes)), ("slot_rows", sum(p["rows"] for p in probes.values())),
            ("lost_records", sum(row["lost"] for row in timing.values())),
            ("worst_p99_share_percent", f"{float(share) * 100:.3f}"),
            ("worst_p99_cell", "/".join(str(part) for part in key))]
    rows += count("over_longest", probes)
    rows += count("over_longest_q8", [key for key in probes if key[2] == 8])
    rows += [("over_shortest_slots", sum(p["over_shortest"] for p in probes.values())),
             ("over_shortest_runs", sum(p["over_shortest"] > 0 for p in probes.values())),
             ("longest_compute_ns", max(p["max"] for p in probes.values()))]
    return [{"key": name, "value": value} for name, value in rows]


def median_rows(timing):
    reference = load_timing(K26V3 / "matrix" / "timing.tsv")
    rows = []
    for family in FAMILIES:
        for q in Q_GRID:
            for profile in PROFILES:
                here = float(verdict.median(list(blocks_of(timing, family, profile, q).values())))
                there = float(verdict.median(list(blocks_of(reference, family, profile, q).values())))
                rows.append({"family": family, "q": q, "profile": profile, "median_ns": here,
                             "k26v3_median_ns": there, "ratio_to_k26v3": f"{here / there:.4f}"})
    return rows


def analyse(timing_path, raw, out, workers):
    timing = load_timing(timing_path)
    probes, _ = load_probes(raw, timing, workers)
    tables = {"ratios": ratio_rows(timing, workers), "phases": phase_rows(probes),
              "overruns": overrun_rows(probes, timing), "medians": median_rows(timing)}
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        write_tsv(out / f"{name}.tsv", rows)
    return tables


# Liczby K26v3 z paper-debs2027.tex (tabela glowna, rysunek ceny, akapity o Q=1,2,
# kontrolach, fazach i przekroczeniach slotu).
PUBLISHED_RATIOS = {
    ("price", "F9-R2", 8, "DEFAULT"): ("0.917", "0.915", "0.927"),
    ("price", "F9-R1", 8, "DEFAULT"): ("0.980", "0.950", "0.993"),
    ("price", "F9-X", 8, "DEFAULT"): ("0.740", "0.721", "0.744"),
    ("price", "F9-R1", 1, "DEFAULT"): ("1.630", None, None),
    ("price", "F9-R1", 2, "DEFAULT"): ("1.299", None, None),
    ("price", "F9-X", 1, "DEFAULT"): ("1.477", None, None),
    ("price", "F9-X", 2, "DEFAULT"): ("1.296", None, None),
    ("price", "F9-R2", 1, "DEFAULT"): ("0.997", None, None),
    ("price", "F9-R2", 2, "DEFAULT"): ("0.994", None, None),
    ("price", "F9-R2", 4, "DEFAULT"): ("0.862", None, None),
    ("price", "F9-R2", 32, "DEFAULT"): ("0.975", None, None),
    ("empty_control", "F9-R2", 8, "DEFAULT"): ("1.004", "1.001", "1.011"),
    ("empty_control", "F9-R1", 8, "DEFAULT"): ("0.986", "0.955", "0.997"),
    ("f9x_profiles", "F9-X", 8, "NO_R1_FACTOR"): ("0.892", "0.886", "0.894"),
    ("f9x_profiles", "F9-X", 8, "NO_R2_CANON"): ("0.778", "0.774", "0.794"),
}
PUBLISHED_PHASES = {("F9-R1", 1, "DEFAULT"): ("133.4", "207.5"), ("F9-R1", 1, "NO_R1_FACTOR"): ("133.3", "251.8")}
PUBLISHED_OVERRUNS = {
    "runs": "1440", "slot_rows": "7198560", "lost_records": "0", "worst_p99_share_percent": "34.545",
    "worst_p99_cell": None, "over_longest_slots": "184", "over_longest_runs": "173",
    "over_longest_q8_slots": "25", "over_longest_q8_runs": "24", "over_shortest_slots": "264",
    "over_shortest_runs": "241", "longest_compute_ns": "987103484",
}


def selftest(raw, out, workers):
    tables = analyse(K26V3 / "matrix" / "timing.tsv", raw, out, workers)
    problems = []
    ratios = {(r["comparison"], r["family"], r["q"], r["numerator"]): r for r in tables["ratios"]}
    for key, expected in PUBLISHED_RATIOS.items():
        got = tuple(f"{float(ratios[key][column]):.3f}" for column in ("ratio", "ci_low", "ci_high"))
        problems += [f"{key}: {have} != {want}" for have, want in zip(got, expected) if want and have != want]
    phases = {(r["family"], r["q"], r["profile"]): r for r in tables["phases"]}
    for key, expected in PUBLISHED_PHASES.items():
        got = tuple(f"{float(phases[key][column]):.1f}" for column in ("mean_us", "p99_us"))
        if got != expected:
            problems.append(f"{key}: {got} != {expected}")
    for row in tables["overruns"]:
        want = PUBLISHED_OVERRUNS[row["key"]]
        if want is not None and str(row["value"]) != want:
            problems.append(f"{row['key']}: {row['value']} != {want}")
    if any(row["ratio_to_k26v3"] != "1.0000" for row in tables["medians"]):
        problems.append("medians: K26v3 wobec samej siebie rozne od 1")
    for problem in problems:
        print(f"FAIL {problem}", file=sys.stderr)
    checks = sum(sum(v is not None for v in values) for values in PUBLISHED_RATIOS.values())
    checks += 2 * len(PUBLISHED_PHASES) + sum(v is not None for v in PUBLISHED_OVERRUNS.values()) + 1
    print(f"SELFTEST secondary: {checks - len(problems)}/{checks} liczb K26v3 odtworzonych")
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw", type=Path, required=True, help="katalog z rozpakowanymi archiwami P8")
    parser.add_argument("--timing", type=Path, help="matrix/timing.tsv kampanii")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--selftest-k26v3", action="store_true")
    args = parser.parse_args()
    try:
        if args.selftest_k26v3:
            return selftest(args.raw, args.out, args.workers)
        if args.timing is None:
            parser.error("--timing jest wymagane poza --selftest-k26v3")
        analyse(args.timing, args.raw, args.out, args.workers)
    except (OSError, KeyError, ValueError, SecondaryError, verdict.Problem) as exc:
        print(f"BLAD: {exc}", file=sys.stderr)
        return 2
    print(f"OK: ratios, phases, overruns i medians w {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
