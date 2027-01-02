#!/usr/bin/env python3
"""Dowod migracji S1/S2 trzech planow exactness na podanej binarce silnika.

Uzycie: migration_evidence.py BINARKA > migration.tsv

Oryginaly to zamrozone plany K18 (config/exactness-*.rql repozytorium), plany po migracji leza
obok tego skryptu. Kolumny sa takie jak w R648 K18e: sumy obu tekstow, sumy wydruku `-c`
(stdout i stderr razem, sciezka binarki zamieniona na XR), liczba ostrzezen `is deprecated`
przy --verbose oraz wiersz paper-arXiv/measurment-tool/migrate_corpus.py.
"""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINALS = HERE.parent.parent / "config"
TOOL = HERE.parents[2] / "paper-arXiv" / "measurment-tool" / "migrate_corpus.py"
PLANS = ["exactness-replay.rql", "exactness-roundtrip-write.rql", "exactness-roundtrip-read.rql"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compiled(binary, plan, *options):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "p.rql").write_bytes(plan.read_bytes())
        done = subprocess.run([binary, "p.rql", "-c", *options], cwd=tmp,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if done.returncode != 0:
        sys.exit(f"BLAD: {plan} nie kompiluje sie ({done.returncode}): {done.stdout[:300]!r}")
    return done.stdout.replace(binary.encode(), b"XR")


def main():
    binary = str(Path(sys.argv[1]).resolve())
    print("\t".join(["plan", "orig_sha256", "migrated_sha256", "c_orig_sha256", "c_migrated_sha256",
                     "deprecated_orig", "deprecated_migrated", "migrate_corpus.py"]))
    for name in PLANS:
        original, migrated = ORIGINALS / name, HERE / name
        with tempfile.TemporaryDirectory() as tmp:
            pin, new = Path(tmp) / "pin.rql", Path(tmp) / "new.rql"
            verdict = subprocess.run([sys.executable, str(TOOL), binary, binary, str(original), str(pin), str(new)],
                                     check=True, capture_output=True, text=True).stdout.split()
            if new.read_bytes() != migrated.read_bytes():
                sys.exit(f"BLAD: migrate_corpus.py daje inny plan niz {migrated}")
        counts = [compiled(binary, plan, "--verbose").count(b"is deprecated") for plan in (original, migrated)]
        print("\t".join([name, sha(original.read_bytes()), sha(migrated.read_bytes()),
                         sha(compiled(binary, original)), sha(compiled(binary, migrated)),
                         *map(str, counts), " ".join(verdict)]))


if __name__ == "__main__":
    main()
