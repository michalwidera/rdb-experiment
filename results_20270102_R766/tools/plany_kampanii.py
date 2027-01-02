#!/usr/bin/env python3
"""Czy naprawa R2 (0.1.18 -> 0.1.19, retractordb #766) zmienila ktorykolwiek plan kampanii?

Uzycie: plany_kampanii.py [--binaries KATALOG] [--off XRETRACTOR_0.1.18 XRETRACTOR_0.1.19]

Porownuje caly wydruk `-c` obu silnikow bajt w bajt dla trzech zbiorow: 21 programow H9, 9 programow H9 z nierownym
podzialem i 46 programow K6c w szesciu skalach kalibracji. Cztery profile biora binarki z paczek H9 w `rdb-binaries`
(K6c ma te same opcje kompilacji: STRUCT = NO_R1_NO_R2, STRUCT_R1 = NO_R2_CANON, STRUCT_R2 = NO_R1_FACTOR,
ALGSTRUCT = DEFAULT). Profil OFF kampanii K6c nie ma paczki, wiec jego dwie binarki podaje `--off`.

Kontrola czulosci: wydruki profili z R1 i R2 oraz bez nich musza sie roznic w czesci programow kazdego zbioru.
"""
import argparse
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROFILES = ("DEFAULT", "NO_R2_CANON", "NO_R1_FACTOR", "NO_R1_NO_R2")
PIN, R = "6d2fabdd43894f4a67e7e42e660a912016586b82", "803599b27377e04c0ff7848330a44ca996a6cc04"
ap = argparse.ArgumentParser()
ap.add_argument("--binaries", type=Path, default=REPO.parent / "rdb-binaries")
ap.add_argument("--off", type=Path, nargs=2, metavar=("PIN", "R"))
args = ap.parse_args()

bad_total = 0
with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
    tmp = Path(tmp)
    engines = {}
    for revision in (PIN, R):
        for profile in PROFILES:
            archive = next((args.binaries / revision).glob(f"*-h9-{profile}-linux-x86_64.tar.gz"))
            target = tmp / f"{revision[:8]}-{profile}"
            with tarfile.open(archive) as t:
                t.extractall(target, filter="data")
            engines[revision, profile] = next(target.glob("*/bin/x*or"))
    if args.off:
        engines[PIN, "OFF"], engines[R, "OFF"] = (p.resolve() for p in args.off)
    sets = {"H9": [(p.stem, p) for p in sorted((REPO / "results_20270102_R766_H9/rql").glob("*.rql"))],
            "H9, nierowne podzialy": [(p.stem, p) for p in sorted((REPO / "results_20270102_R766_H9_uneven/rql").glob("*.rql"))]}
    k6c = sets["K6c"] = []
    for scale in (36, 24, 12, 6, 3, 1):
        out = tmp / f"w{scale}"
        subprocess.run([sys.executable, str(REPO / "results_20270102_R766_K6c/generate.py"), "--output", str(out), "--scale", str(scale)],
                       check=True, capture_output=True)
        k6c += [(f"{p.parent.name}@{scale}", p) for p in sorted(out.rglob("query.rql"))]

    def dump(job):
        revision, profile, name, rql = job
        with tempfile.TemporaryDirectory(dir=tmp) as cwd:
            (Path(cwd) / "query.rql").write_bytes(rql.read_bytes())
            p = subprocess.run([str(engines[revision, profile]), "query.rql", "-c"], cwd=cwd, capture_output=True, timeout=120)
            return (revision, profile, name), (p.returncode, p.stdout)

    for title, programs in sets.items():
        profiles = [*PROFILES, *(["OFF"] if title == "K6c" and args.off else [])]
        jobs = [(revision, profile, name, rql) for name, rql in programs for profile in profiles for revision in (PIN, R)]
        with ThreadPoolExecutor(6) as pool:
            result = dict(pool.map(dump, jobs))
        pairs = [(profile, name) for name, _ in programs for profile in profiles]
        different = [k for k in pairs if result[(PIN, *k)] != result[(R, *k)]]
        failed = [k for k in pairs if result[(R, *k)][0] != 0 or not result[(R, *k)][1]]
        sensitive = sum(result[R, "DEFAULT", name] != result[R, "NO_R1_NO_R2", name] for name, _ in programs)
        bad_total += len(different) + len(failed) + (not sensitive)
        print(f"{title}: programow {len(programs)}, profili {len(profiles)}, par wydrukow {len(pairs)}, rownych {len(pairs) - len(different)}, "
              f"nieudanych kompilacji {len(failed)}; kontrola: DEFAULT i NO_R1_NO_R2 rozne w {sensitive} programach")
        for k in different[:10]:
            print("  ROZNE", *k)
print("PLANY KAMPANII BEZ ZMIAN" if not bad_total else "PLANY KAMPANII: SA ROZNICE")
sys.exit(1 if bad_total else 0)
