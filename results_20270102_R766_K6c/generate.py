#!/usr/bin/env python3
"""Obciazenia kampanii R766 K6c: zamrozony generator K6c i plany po migracji, w szesciu skalach.

Harness wola `generate.py --output DIR --scale S`. Ten plik nie generuje niczego sam:
uruchamia zamrozony generator kampanii (`results_20260730_K6c/generate.py`), a potem podmienia
kazdy `query.rql` na plan po migracji do biezacej skladni.

Powtorka R593 zmigrowala z dowodem 138 planow (skale 1, 6 i 12, `migration/migration.tsv`
tamtego katalogu). Nowa kalibracja schodzi po calej drabinie 36, 24, 12, 6, 3, 1, wiec plany
pozostalych skal sa WYPROWADZANE z planu skali 1: skala zmienia w planie wylacznie interwaly
deklaracji, a migracja nie dotyka interwalow. Wyprowadzenie sprawdza to przy kazdym uzyciu:

  1. plan generatora w skali S i w skali 1 sa rowne po zamaskowaniu interwalow deklaracji,
  2. suma planu generatora i suma planu po podmianie sa rowne `migration/plans.tsv`.

`migration/plans.tsv` ma 276 wierszy (46 przypadkow x 6 skal). Wiersze skal 1, 6 i 12 maja sumy
rowne R593; `--rebuild-table` liczy tabele od nowa i odmawia, gdy ktorykolwiek sie nie zgadza.
"""

import argparse
import csv
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FROZEN_GENERATOR = HERE.parent / "results_20260730_K6c" / "generate.py"
R593 = HERE.parent / "results_20261103_R593_K6c"
TABLE = HERE / "migration" / "plans.tsv"
LADDER = [36, 24, 12, 6, 3, 1]
COLUMNS = ["scale", "case", "orig_sha256", "migrated_sha256", "source"]
DECLARE = re.compile(r"^(DECLARE .*STREAM \w+, )(\d+(?:/\d+)?)( .*)$", re.M)


class DerivationError(RuntimeError):
    pass


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def masked(plan):
    return DECLARE.sub(r"\1@\3", plan)


def derive(migrated_s1, original_s1, original):
    """Plan po migracji w skali planu `original`, z planu po migracji w skali 1."""
    if masked(original) != masked(original_s1):
        raise DerivationError("skala zmienia w planie cos poza interwalem deklaracji")
    intervals = [match.group(2) for match in DECLARE.finditer(original)]
    if len(intervals) != len(DECLARE.findall(migrated_s1)):
        raise DerivationError("plan po migracji ma inna liczbe deklaracji niz plan generatora")
    remaining = iter(intervals)
    return DECLARE.sub(lambda match: match.group(1) + next(remaining) + match.group(3), migrated_s1)


def generated(output, scale):
    subprocess.run([sys.executable, str(FROZEN_GENERATOR), "--output", str(output), "--scale", str(scale)],
                   check=True, stdout=subprocess.DEVNULL)
    return {path.parent.name: path for path in sorted(output.glob("*/query.rql"))}


def migrated_plans(plans, reference):
    """{przypadek: (plan generatora, plan po migracji)} dla jednej skali."""
    if set(plans) != set(reference):
        raise DerivationError("generator daje inne przypadki w skali 1 i w zadanej skali")
    out = {}
    for case, path in plans.items():
        base = (R593 / "plans" / "s1" / case / "query.rql").read_text(encoding="utf-8")
        original = path.read_text(encoding="utf-8")
        try:
            out[case] = (original, derive(base, reference[case].read_text(encoding="utf-8"), original))
        except DerivationError as exc:
            raise DerivationError(f"{case}: {exc}") from exc
    return out


def read_table(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def rebuild_table():
    r593 = {row["plan"]: row for row in read_table(R593 / "migration" / "migration.tsv")}
    rows, proven = [], 0
    with tempfile.TemporaryDirectory() as root:
        reference = generated(Path(root) / "ref", 1)
        for scale in LADDER:
            for case, (original, plan) in sorted(migrated_plans(generated(Path(root) / f"s{scale}", scale),
                                                                reference).items()):
                known = r593.get(f"s{scale}/{case}/query.rql")
                if known:
                    if known["m1"] not in ("SAME", "MIGRATED") or known["s"] != "MIGRATED":
                        raise DerivationError(f"s{scale}/{case}: R593 nie ma dowodu migracji")
                    if (sha256(original), sha256(plan)) != (known["orig_sha256"], known["migrated_sha256"]):
                        raise DerivationError(f"s{scale}/{case}: wyprowadzenie nie odtwarza planu R593")
                    proven += 1
                rows.append([scale, case, sha256(original), sha256(plan), "R593" if known else "wyprowadzony"])
    if proven != len(r593):
        raise DerivationError(f"odtworzono {proven} z {len(r593)} planow R593")
    TABLE.parent.mkdir(exist_ok=True)
    with TABLE.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f"OK: {len(rows)} planow w {TABLE}; {proven} rownych planom R593, {len(rows) - proven} wyprowadzonych")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--scale", type=int, choices=LADDER)
    parser.add_argument("--rebuild-table", action="store_true")
    args = parser.parse_args()
    try:
        if args.rebuild_table:
            rebuild_table()
            return 0
        if args.output is None or args.scale is None:
            parser.error("--output i --scale sa wymagane")
        table = {row["case"]: row for row in read_table(TABLE) if int(row["scale"]) == args.scale}
        plans = generated(args.output, args.scale)
        with tempfile.TemporaryDirectory() as root:
            migrated = migrated_plans(plans, generated(Path(root) / "ref", 1))
        if set(migrated) != set(table):
            raise DerivationError(f"plans.tsv ma inne przypadki skali {args.scale} niz generator")
        for case, (original, plan) in migrated.items():
            if (sha256(original), sha256(plan)) != (table[case]["orig_sha256"], table[case]["migrated_sha256"]):
                raise DerivationError(f"s{args.scale}/{case}: suma inna niz w plans.tsv")
            plans[case].write_text(plan, encoding="utf-8")
    except (OSError, KeyError, ValueError, StopIteration, subprocess.CalledProcessError, DerivationError) as exc:
        print(f"BLAD: {exc}", file=sys.stderr)
        return 2
    print(f"OK: skala {args.scale}: {len(migrated)} planow podmienionych na plany po migracji")
    return 0


if __name__ == "__main__":
    sys.exit(main())
