#!/usr/bin/env python3
"""Część H9: 10 bloków x 5 komórek x 4 ramiona = 200 przebiegów, ok. 121 s każdy.

Zapytanie, dane, tempo, polecenie silnika, liczba slotów i STOP-8 pochodzą z aparatury kampanii R735 H9
(run_matrix_worker.py, reduce_results.py, ANEKS-1_rate.tsv), a ta z K26v3. Różnice:
  - kolejność z schedule.tsv;
  - wszystkie ramiona biegną z tego samego katalogu i tej samej ścieżki silnika (dowiązanie M735-current),
    bo sama długość ścieżki i argv[0] przesuwa czas; gotowy przebieg jest przenoszony na swoje miejsce;
  - po przebiegu run_checks.py sprawdza wariant indeksu i liczy sumę wyniku.
Wznowienie pomija wyłącznie przebiegi kompletne i zgodne z przeliczoną sondą. `--proba` wykonuje pierwszy
blok na 300 slotach i nie wypisuje czasów: sprawdza aparaturę, nie mierzy.
"""
import argparse
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
H9 = HERE.parent / "results_20261229_R735_H9"
sys.path.insert(0, str(H9))
import run_matrix_worker as h9  # noqa: E402
from reduce_results import ReductionError, read_tsv, summarize_probe, write_tsv  # noqa: E402
from run_checks import CheckError, check  # noqa: E402

COLUMNS = ["part", "block", "position", "cell", "profile", "variant", "compute_median_ns", "compute_p99_ns",
           "slot_ns", "probe_rows", "public_appends", "lost_records", "orphans", "sha256", "artifacts",
           "temp_before_millic", "temp_after_millic"]


def temperature():
    try:
        return h9.temperature_millic()
    except h9.MatrixError:
        return -1


def expected_public(cell, profile):
    rows = read_tsv(HERE / "expected_public.tsv")
    found = [int(row["public_appends"]) for row in rows if (row["cell"], row["profile"]) == (cell, profile)]
    if len(found) != 1:
        raise h9.MatrixError(f"expected_public.tsv: {cell}/{profile}")
    return found[0]


def complete(path):
    try:
        row, = read_tsv(path / "summary.tsv")
        probe = summarize_probe(path / "slot.csv")
        return list(row) == COLUMNS and all(int(row[key]) == probe[key] for key in
                                            ("compute_median_ns", "compute_p99_ns", "probe_rows"))
    except (OSError, ValueError, KeyError, ReductionError):
        return False


def run_one(row, args, rate):
    family, q = row["cell"].split("_Q")
    target = args.out / "raw" / f"b{int(row['block']):02d}" / f"{int(row['position']):02d}_{row['cell']}_{row['profile']}_{row['variant']}"
    if target.exists():
        if complete(target):
            return "pominięty"
        shutil.rmtree(target)
    run = args.out / "work" / "run"
    if run.exists():
        shutil.rmtree(run)
    (run / "temp").mkdir(parents=True)
    h9.make_query(family, int(q), Fraction(rate["rate_scale"]), run / "query.rql")
    inputs = sorted((H9 / "data" / "main").glob("*.txt"))
    for source in inputs:
        shutil.copy2(source, run / source.name)

    arm = args.code_repo / "build" / f"M735-{row['variant']}-{row['profile']}"
    if not os.access(arm / "src" / "retractor" / "xretractor", os.X_OK):
        raise h9.MatrixError(f"brak binarki {arm}")
    current = args.code_repo / "build" / "M735-current"
    current.unlink(missing_ok=True)
    current.symlink_to(arm.name)

    slots = 300 if args.proba else h9.SLOTS[family]
    env = dict(os.environ, RDB_BENCH_CSV=str(run / "slot.csv"), RDB_BENCH_LOGICAL="1")
    before = temperature()
    command = ["timeout", "900", "taskset", "-c", "3", str(current / "src" / "retractor" / "xretractor"),
               "query.rql", "-m", str(slots), "-r", "-k", "-t"]
    with (run / "run.out").open("w") as stdout, (run / "run.err").open("w") as stderr:
        code = subprocess.run(command, cwd=run, env=env, stdout=stdout, stderr=stderr).returncode
    after = temperature()
    for source in inputs:
        (run / source.name).unlink()
    if code != 0:
        raise h9.MatrixError(f"{target.name}: kod wyjścia {code}")

    probe = summarize_probe(run / "slot.csv")
    matches = h9.LOGICAL.findall((run / "run.err").read_text(encoding="utf-8", errors="replace"))
    if len(matches) != 1:
        raise h9.MatrixError(f"{target.name}: brak jednego wiersza LOGICAL")
    public = int(matches[0])
    lost = 0 if args.proba else expected_public(row["cell"], row["profile"]) - public
    if lost < 0:
        raise h9.MatrixError(f"{target.name}: publicznych rekordów więcej niż w P6 ({public})")
    orphans, digest, artifacts = check(run, row["variant"])
    slot_ns = int(Fraction(rate[f"slot_min_ms_{family.replace('-', '_')}"]) * 1_000_000)
    write_tsv(run / "summary.tsv", COLUMNS, [dict(
        row, compute_median_ns=probe["compute_median_ns"], compute_p99_ns=probe["compute_p99_ns"], slot_ns=slot_ns,
        probe_rows=probe["probe_rows"], public_appends=public, lost_records=lost, orphans=orphans, sha256=digest,
        artifacts=artifacts, temp_before_millic=before, temp_after_millic=after)])
    target.parent.mkdir(parents=True, exist_ok=True)
    run.rename(target)
    reason = None if args.proba else h9.stop_reason(lost, probe["compute_p99_ns"], slot_ns)
    if reason:
        raise h9.MatrixError(f"STOP-8: {reason} w {target.name}")
    return "gotowy"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--code-repo", type=Path, required=True)
    parser.add_argument("--proba", action="store_true")
    args = parser.parse_args()
    args.out, args.code_repo = args.out.resolve(), args.code_repo.resolve()
    try:
        rate = h9.key_values(H9 / "ANEKS-1_rate.tsv")
        rows = [row for row in read_tsv(HERE / "schedule.tsv") if row["part"] == "h9"]
        if len(rows) != 200:
            raise h9.MatrixError(f"schedule.tsv: {len(rows)} przebiegów H9, oczekiwano 200")
        if args.proba:
            rows = [row for row in rows if row["block"] == "1"]
        for index, row in enumerate(rows, 1):
            state = run_one(row, args, rate)
            print(f"[{index:03d}/{len(rows)}] blok {row['block']} {row['cell']} {row['profile']} {row['variant']} {state}", flush=True)
        (args.out / "COMPLETE").write_text(f"{len(rows)}/{len(rows)}\n")
    except (OSError, KeyError, ValueError, ReductionError, CheckError, h9.MatrixError) as exc:
        print(f"BLAD: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
