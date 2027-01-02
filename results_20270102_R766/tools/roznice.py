#!/usr/bin/env python3
"""Przyczyny roznic w kontroli zgodnosci wstecznej: pin artefaktu 0.1.18 wobec silnika 0.1.19 (paper-arXiv #12).

Uzycie:
  roznice.py <katalog>    katalog --work z check_backward_corpus_compatibility.sh
  roznice.py --przyklady <repozytorium retractordb> <rewizja> <xretractor pinu> <xretractor rewizji>
  roznice.py --self-test  kontrole negatywne na malym planie

Zapowiedziana jest jedna przyczyna: retractordb #738. Numer w nazwie pola z `SELECT *` 0.1.18 bralo z licznika wspolnego
dla calego planu, a w 0.1.19 jest to pozycja pola w rekordzie, liczona od zera w kazdym zapytaniu. Roznica ma te
przyczyne tylko wtedy, gdy samo przenumerowanie pol w kazdym wezle zamienia wydruk pinu w wydruk silnika, znak w znak.
Wszystko inne to INNE.
Pliki przebiegow i artefaktow musza byc rowne. Kod wyjscia: 0 - brak INNE, 1 - jest INNE albo brakuje dowodu.
"""
import importlib.util
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

# Podzial wydruku na wezly i porownanie drzew plikow sa te same co w R735.
SPEC = importlib.util.spec_from_file_location(
    "roznice_r735", Path(__file__).resolve().parents[2] / "results_20261229_R735" / "tools" / "roznice.py")
R735 = importlib.util.module_from_spec(SPEC)
sys.dont_write_bytecode = True
SPEC.loader.exec_module(R735)
blocks, classify_tree, tree = R735.blocks, R735.classify_tree, R735.tree

FIELD = re.compile(r"^\t\w+: ")
STAR = "numer pola z SELECT * liczony od zera w zapytaniu (#738)"


def renumber(text):
    """Numer pola `nazwa_N` staje sie jego pozycja w wezle, liczona od zera."""
    result = []
    for node in blocks(text):
        position = 0
        for line in node.split("\n"):
            if FIELD.match(line):
                line = re.sub(r"^(\t\w+_)\d+(?=: )", rf"\g<1>{position}", line)
                position += 1
            result.append(line)
    return "\n".join(result)


def classify_plan(pin, engine):
    if pin == engine:
        return "rowne"
    target = "\n".join(blocks(engine))
    return STAR if renumber(pin) == target and renumber(engine) == target else "INNE"


def classify_table(pin, engine, pin_plan, engine_plan):
    """Wydruk -c -m: wiersze moga roznic sie tylko nazwami, ktore zmienil wydruk -c tego samego planu."""
    if pin == engine:
        return "rowne"
    if classify_plan(pin_plan, engine_plan) != STAR:
        return "INNE"
    renamed = {(before.split("(")[0], a.split(":")[0].strip()): b.split(":")[0].strip()
               for before, after in zip(blocks(pin_plan), blocks(engine_plan))
               for a, b in zip(before.split("\n"), after.split("\n")) if a != b}

    def row(line):
        cells = line.split("\t")
        return "\t".join(next((new for (node, old), new in renamed.items() if node in cells and cell == old), cell) for cell in cells)
    return STAR if "\n".join(map(row, pin.split("\n"))) == engine else "INNE"


def main(work):
    bad, plans = [], Counter()
    for pin in sorted((work / "plans").rglob("ref.out")):
        engine, name = pin.with_name("new.out"), str(pin.parent.relative_to(work / "plans"))[:-2]
        kind = classify_plan(pin.read_text(), engine.read_text()) if engine.exists() else "INNE"
        plans[kind] += 1
        if kind != "rowne":
            print(f"plans {name}: {kind}")
            before, after = pin.read_text().splitlines(), engine.read_text().splitlines()
            print("\n".join(f"    {a.strip()} -> {b.strip()}" for a, b in zip(before, after) if a != b))
        if kind == "INNE":
            bad.append(f"plans {name}")
    print(f"plans: wydrukow {sum(plans.values())}; {dict(sorted(plans.items()))}")
    for group, pairs in (
            ("runs", [(ref / "temp", ref.parent / "new" / "temp") for ref in sorted(work.glob("runs/*/*/ref"))]),
            ("artifacts", [(pin / "tree", pin.parent / "new" / "tree") for pin in sorted(work.glob("artifacts/*/*/pin"))])):
        total = Counter()
        for pin, engine in pairs:
            result = classify_tree(tree(pin, group == "artifacts"), tree(engine, group == "artifacts"))
            total += Counter({("rowne" if key == "rowne" else "INNE"): value for key, value in result.items()})
            bad += [f"{group} {pin}: {key}" for key in result if key != "rowne"]
        print(f"{group}: pozycji {len(pairs)}; pliki: {dict(total)}")
        if not pairs:
            bad.append(f"{group}: brak danych")
    codes = Counter(tuple((ref.parent / f"{side}.manifest").read_text().split("\n")[0] for side in ("ref", "new"))
                    for ref in work.glob("runs/*/*/ref"))
    print(f"runs, kody wyjscia (pin, silnik): {dict(codes)}")
    bad += [f"kody {pair}" for pair in codes if pair[0] != pair[1]]
    for line in bad:
        print("INNE", line)
    print(f"WYNIK: {'jedna zapowiedziana przyczyna (#738)' if not bad else str(len(bad)) + ' pozycji INNE'}")
    return 1 if bad else 0


def examples(repo, revision, *engines):
    engines = [str(Path(path).resolve()) for path in engines]
    listing = subprocess.run(["git", "-C", repo, "ls-tree", "-r", revision, "--name-only", "--", "examples"],
                             capture_output=True, text=True, check=True).stdout.split()
    programs, total = [name for name in listing if name.endswith(".rql")], Counter()
    with tempfile.TemporaryDirectory(prefix="przyklady-") as work:
        archive = subprocess.run(["git", "-C", repo, "archive", revision, "--", "examples"], capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", work], input=archive, check=True)
        for name in programs:
            plan = [subprocess.run([binary, "-c", "-q", Path(name).name], cwd=Path(work, name).parent, capture_output=True, text=True)
                    for binary in engines]
            table = [subprocess.run([binary, "-c", "-m", "-q", Path(name).name], cwd=Path(work, name).parent,
                                    capture_output=True, text=True) for binary in engines]
            codes = [run.returncode for run in plan + table]
            texts = [run.stdout for run in plan + table]
            for mode, kind in (("-c -q", classify_plan(*texts[:2])), ("-c -m -q", classify_table(*texts[2:], *texts[:2]))):
                kind = f"kody {codes}" if any(codes) else kind
                total[kind] += 1
                if kind != "rowne":
                    print(f"{name} [{mode}]: {kind}")
    print(f"{len(programs)} programow, {2 * len(programs)} wydrukow: {dict(total)}")
    return 1 if any(key == "INNE" or key.startswith("kody") for key in total) else 0


def self_test():
    pin = "a(1)\n\t:- PUSH_STREAM(s)\n\ts_0: INTEGER\n\ts_1: INTEGER\nb(1)\n\t:- PUSH_STREAM(s)\n\ts_2: INTEGER\n\ts_3: INTEGER"
    engine = pin.replace("s_2", "s_0").replace("s_3", "s_1")
    total = "\nc(1)\n\t:- PUSH_STREAM(s)\n\t:- PUSH_STREAM(t)\n\t:- STREAM_ADD\n\ts_0: INTEGER\n\tt_1: INTEGER"
    checks = [
        ("ten sam wydruk", classify_plan(engine, engine), "rowne"),
        ("numery od zera w drugim zapytaniu", classify_plan(pin, engine), STAR),
        ("inny typ pola", classify_plan(pin, engine.replace("s_1: INTEGER\nb", "s_1: FLOAT\nb")), "INNE"),
        ("inna nazwa strumienia", classify_plan(pin, engine[:engine.rindex("s_1")] + "t_1: INTEGER"), "INNE"),
        ("brak pola", classify_plan(pin, engine[:engine.rindex("\n")]), "INNE"),
        ("pola w odwrotnej kolejnosci", classify_plan(pin, pin.replace("s_2", "s_1").replace("s_3", "s_0")), "INNE"),
        ("silnik nadal liczy przez caly plan", classify_plan(engine, pin), "INNE"),
        ("inny program zapytania", classify_plan(pin, engine.replace("b(1)", "b(2)")), "INNE"),
        ("suma: numer jest pozycja w calym rekordzie", classify_plan(pin + total, engine + total), STAR),
        ("suma liczona osobno dla kazdej nazwy", classify_plan(pin + total, engine + total.replace("t_1", "t_0")), "INNE"),
        ("-m: ta sama zmiana nazwy", classify_table("b\ts_2\tx", "b\ts_0\tx", pin, engine), STAR),
        ("-m: inny program pola", classify_table("b\ts_2\tx", "b\ts_0\ty", pin, engine), "INNE"),
        ("-m: zmiana w innym wezle", classify_table("a\ts_2\tx", "a\ts_0\tx", pin, engine), "INNE"),
    ]
    for label, got, expected in checks:
        print(f"{'ok ' if got == expected else 'ZLE'} {label}: {got}")
    passed = sum(got == expected for _, got, expected in checks)
    print(f"self-test: {passed} z {len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    if len(sys.argv) == 6 and sys.argv[1] == "--przyklady":
        sys.exit(examples(*sys.argv[2:]))
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(Path(sys.argv[1])))
