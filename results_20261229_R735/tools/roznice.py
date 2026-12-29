#!/usr/bin/env python3
"""Przyczyny roznic w kontroli zgodnosci wstecznej: pin artefaktu wobec silnika 0.1.18 (retractordb #735).

Uzycie:
  roznice.py <katalog>    katalog --work z check_backward_corpus_compatibility.sh
  roznice.py --self-test  kontrole negatywne na malych planach i drzewach

Kazda roznica dostaje jedna z dwoch znanych przyczyn:
  #711  brak pliku .meta strumienia, ktory na pinie nie mial obok siebie pliku danych (strumien w pamieci);
  #280  inna kolejnosc wezlow planu albo inna nazwa substratu przy tej samej definicji i tresci.
Wszystko inne to INNE. Kod wyjscia: 0 - brak INNE, 1 - jest INNE albo brakuje dowodu.
"""
import re
import sys
from collections import Counter
from pathlib import Path

SUBSTRATE = re.compile(r"\bSTREAM_(?:TIMEMOVE|HASH|DEHASH\w*|ADD|SUBTRACT|SELECT|AGSE|AVG|MIN|MAX|SUMC)_\w+")
META, NAME, ORDER = "brak .meta strumienia w pamieci (#711)", "inna nazwa substratu, ta sama tresc (#280)", "sama kolejnosc wezlow (#280)"


def blocks(text):
    """Wezly wydruku -c: wiersz bez wciecia i wiersze wciete po nim."""
    out, current = [], []
    for line in text.splitlines():
        if line[:1] not in ("\t", " ") and current:
            out.append("\n".join(current))
            current = []
        current.append(line)
    return out + ["\n".join(current)]


def canonical(text):
    """Multizbior wezlow, w ktorym nazwa substratu jest zastapiona jego definicja, rekurencyjnie."""
    nodes = blocks(text)
    defined = {}
    for node in nodes:
        name = SUBSTRATE.match(node)
        if name:
            defined.setdefault(name.group(0), node)

    def expand(node, own, path):
        def replace(match):
            name = match.group(0)
            if name == own:
                return "<SELF>"
            if name not in defined or name in path:
                return name
            return "<" + expand(defined[name], name, path | {name}) + ">"
        return SUBSTRATE.sub(replace, node)

    result = Counter()
    for node in nodes:
        name = SUBSTRATE.match(node)
        own = name.group(0) if name else None
        result[expand(node, own, frozenset({own}))] += 1
    return result


def classify_plan(pin, engine):
    if pin == engine:
        return "rowne"
    if Counter(blocks(pin)) == Counter(blocks(engine)):
        return ORDER
    return NAME if canonical(pin) == canonical(engine) else "INNE"


def tree(directory, skip_meta_header=False):
    files = {}
    for path in directory.rglob("*"):
        if path.is_file():
            data = path.read_bytes()
            # Pierwsze 8 bajtow .meta to czas utworzenia; tak samo porownuje rdb-artifact/bin/compare_artifacts.sh.
            files[str(path.relative_to(directory))] = data[8:] if skip_meta_header and path.suffix == ".meta" else data
    return files


def classify_tree(pin, engine):
    result, missing = Counter(), set(pin) - set(engine)
    pool = {name: engine[name] for name in set(engine) - set(pin)}
    for name in sorted(missing):
        if name.endswith(".meta") and name[:-5] not in pin:
            result[META] += 1
            continue
        renamed = next((other for other in sorted(pool) if pool[other] == pin[name]
                        and Path(other).parent == Path(name).parent and Path(other).suffix == Path(name).suffix
                        and SUBSTRATE.match(Path(name).name) and SUBSTRATE.match(Path(other).name)), None)
        if renamed is None:
            result["INNE: brak " + name] += 1
        else:
            del pool[renamed]
            result[NAME] += 1
    for name in pool:
        result["INNE: nadmiar " + name] += 1
    for name in set(pin) & set(engine):
        result["rowne" if pin[name] == engine[name] else "INNE: tresc " + name] += 1
    return result


def report_trees(label, items):
    total, bad, differing = Counter(), [], 0
    for name, result in items:
        differing += any(key != "rowne" for key in result)
        bad += [f"{name}: {key}" for key in result if key.startswith("INNE")]
        total += Counter({("INNE" if key.startswith("INNE") else key): value for key, value in result.items()})
    print(f"{label}: pozycji {len(items)}, z roznicami {differing}; pliki: {dict(sorted(total.items()))}")
    return bad


def main(work):
    bad = []
    report = (work / "report.txt").read_text(errors="replace")
    section = report.split("== plans", 1)[1].split("\n== ", 1)[0]
    listed = re.findall(r"^ +ROZBIEZNOSC +(\S+) \[", section, re.M)
    plans = Counter()
    for item in listed:
        folder = work / "plans" / (item + ".d")
        pin = next((folder / name for name in ("pin.out", "ref.out") if (folder / name).exists()), None)
        if pin is None or not (folder / "new.out").exists():
            kind = "INNE"
        else:
            kind = classify_plan(pin.read_text(), (folder / "new.out").read_text())
        plans[kind] += 1
        if kind in ("INNE", "rowne"):
            bad.append(f"plans {item}: {kind}")
    print(f"plans: rozbieznosci {len(listed)}; {dict(sorted(plans.items()))}")

    runs, codes = [], Counter()
    for ref in sorted(work.glob("runs/*/*/ref")):
        runs.append((str(ref.parent.relative_to(work)), classify_tree(tree(ref / "temp"), tree(ref.parent / "new" / "temp"))))
        pair = tuple((ref.parent / f"{side}.manifest").read_text().split("\n")[0] for side in ("ref", "new"))
        codes[pair] += 1
        if pair[0] != pair[1]:
            bad.append(f"{ref.parent}: kody {pair}")
    bad += report_trees("runs", runs)
    print(f"runs, kody wyjscia (pin, silnik): {dict(codes)}")

    bad += report_trees("artifacts", [
        (str(pin.parent.relative_to(work)), classify_tree(tree(pin / "tree", True), tree(pin.parent / "new" / "tree", True)))
        for pin in sorted(work.glob("artifacts/*/*/pin"))])
    k18 = work / "artifacts" / "k18" / "replay"
    pin, first, second = (tree(k18 / side / "tree", True) for side in ("pin", "new", "new2"))
    for label, pair in (("pin wobec silnika", (pin, first)), ("dwa przebiegi silnika", (first, second))):
        result = classify_tree(*pair)
        print(f"K18 replay, {label}: {dict(result)}")
        if set(result) != {"rowne"}:
            bad.append(f"K18 {label}: {dict(result)}")
    for line in bad:
        print("INNE", line)
    print(f"WYNIK: {'tylko dwie znane przyczyny (#711, #280)' if not bad else str(len(bad)) + ' pozycji INNE'}")
    return 1 if bad else 0


def self_test():
    pin = ("STREAM_HASH_A_B(1/150)\n\t:- PUSH_STREAM(A)\n\t:- PUSH_STREAM(B)\n\t:- STREAM_HASH\n"
           "STREAM_HASH_STREAM_TIMEMOVE_2_A_STREAM_TIMEMOVE_1_B(1/150)\n\t:- PUSH_STREAM(STREAM_HASH_A_B)\n\t:- STREAM_TIMEMOVE(3)\n"
           "out(1/150)\n\t:- PUSH_STREAM(STREAM_HASH_STREAM_TIMEMOVE_2_A_STREAM_TIMEMOVE_1_B)")
    renamed = pin.replace("STREAM_HASH_STREAM_TIMEMOVE_2_A_STREAM_TIMEMOVE_1_B", "STREAM_TIMEMOVE_3_STREAM_HASH_A_B")
    wrong_reference = renamed.replace("out(1/150)\n\t:- PUSH_STREAM(STREAM_TIMEMOVE_3_STREAM_HASH_A_B)", "out(1/150)\n\t:- PUSH_STREAM(STREAM_HASH_A_B)")
    files = {"out": b"1", "out.desc": b"d", "STREAM_HASH_A_B.meta": b"m", "STREAM_HASH_A_B.desc": b"s"}
    without = lambda *names: {key: value for key, value in files.items() if key not in names}
    checks = [
        ("plan: ta sama tresc", classify_plan(pin, pin), "rowne"),
        ("plan: inna kolejnosc", classify_plan(pin, "\n".join(reversed(blocks(pin)))), ORDER),
        ("plan: inna nazwa", classify_plan(pin, renamed), NAME),
        ("plan: zle wskazanie", classify_plan(pin, wrong_reference), "INNE"),
        ("plan: inny interwal", classify_plan(pin, renamed.replace("out(1/150)", "out(1/75)")), "INNE"),
        ("plan: inne przesuniecie", classify_plan(pin, renamed.replace("TIMEMOVE(3)", "TIMEMOVE(2)")), "INNE"),
        ("plan: brak wezla", classify_plan(pin, "\n".join(blocks(pin)[1:])), "INNE"),
        ("pliki: brak .meta w pamieci", dict(classify_tree(files, without("STREAM_HASH_A_B.meta"))), {"rowne": 3, META: 1}),
        ("pliki: inna nazwa .desc", dict(classify_tree(files, {**without("STREAM_HASH_A_B.desc"), "STREAM_TIMEMOVE_3_X.desc": b"s"})), {"rowne": 3, NAME: 1}),
    ]
    data = {**files, "out.meta": b"o"}
    for label, engine in (("pliki: brak danych", {k: v for k, v in data.items() if k != "out"}),
                          ("pliki: brak .meta przy danych", {k: v for k, v in data.items() if k != "out.meta"}),
                          ("pliki: inna tresc", {**data, "out": b"2"}),
                          ("pliki: plik nadmiarowy", {**data, "obcy.desc": b"d"}),
                          ("pliki: inna nazwa strumienia publicznego", {**{k: v for k, v in data.items() if k != "out.desc"}, "wynik.desc": b"d"})):
        result = classify_tree(data, engine)
        checks.append((label, any(key.startswith("INNE") for key in result), True))
    failed = 0
    for label, got, expected in checks:
        failed += got != expected
        print(f"{'ok ' if got == expected else 'ZLE'} {label}: {got}")
    print(f"self-test: {len(checks) - failed} z {len(checks)}")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(self_test() if sys.argv[1] == "--self-test" else main(Path(sys.argv[1])))
