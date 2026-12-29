#!/usr/bin/env python3
"""Wydruki przykladow z examples/: pin artefaktu wobec silnika 0.1.18. Opisowo, poza kryteriami.

Uzycie: przyklady_pin.py <repozytorium retractordb> <rewizja> <xretractor pinu> <xretractor rewizji>
Kazdy plik .rql z examples/ podanej rewizji kompiluja oba silniki (-c -q oraz -c -m -q) w kopii z git archive.
"""
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from roznice import classify_plan  # noqa: E402

if len(sys.argv) != 5:
    sys.exit(__doc__)
repo, revision, engines = sys.argv[1], sys.argv[2], [str(Path(p).resolve()) for p in sys.argv[3:5]]
listing = subprocess.run(["git", "-C", repo, "ls-tree", "-r", revision, "--name-only", "--", "examples"],
                         capture_output=True, text=True, check=True).stdout.split()
programs = [name for name in listing if name.endswith(".rql")]
total = Counter()
with tempfile.TemporaryDirectory(prefix="przyklady-") as work:
    archive = subprocess.run(["git", "-C", repo, "archive", revision, "--", "examples"], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", work], input=archive, check=True)
    for name in programs:
        for mode, args in (("-c -q", ["-c", "-q"]), ("-c -m -q", ["-c", "-m", "-q"])):
            pin, engine = (subprocess.run([binary, *args, Path(name).name], cwd=Path(work, name).parent,
                                          capture_output=True, text=True) for binary in engines)
            if pin.returncode or engine.returncode:
                kind = f"kody {pin.returncode}/{engine.returncode}"
            elif pin.stdout == engine.stdout:
                kind = "rowne"
            elif "-m" not in args:
                kind = classify_plan(pin.stdout, engine.stdout)
            else:
                same = Counter(pin.stdout.splitlines()) == Counter(engine.stdout.splitlines())
                kind = "te same wiersze w innej kolejnosci" if same else "INNE"
            total[kind] += 1
            if kind != "rowne":
                print(f"{name} [{mode}]: {kind}")
print(f"{len(programs)} programow, {2 * len(programs)} wydrukow: {dict(total)}")
sys.exit(1 if any(key.startswith(("INNE", "kody")) for key in total) else 0)
