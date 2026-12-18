#!/usr/bin/env python3
"""Plany H9 przy Q=8 z NIERÓWNYM podziałem monitorów między postacie zapytania.

Analiza po fakcie (post hoc), poza predeklaracją K26v3. Kampania rozdzielała Q
monitorów po równo (`gen_corpus.formOf`), więc każda czynna postać występowała co
najmniej dwa razy. Ten generator zmienia WYŁĄCZNIE przypisanie monitorów do postaci;
źródła, programy pól, postacie i ich kolejność pochodzą z generatora H9
(`results_20261103_R593_H9/gen_corpus.py`), importowanego bez zmian.

Kontrola aparatury: podział równy (4+4, 2+2+2+2) musi dać plan bajtowo równy
zamrożonemu planowi H9 `rql/<rodzina>_Q8.rql` (poza pierwszym wierszem nagłówka).

Uruchomienie:
    ./gen_uneven.py           # zapisuje rql/*.rql
    ./gen_uneven.py --check   # porównuje z dyskiem i z planami H9, nic nie zapisuje
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
H9 = HERE.parent / "results_20261103_R593_H9"
sys.path.insert(0, str(H9))
import gen_corpus as g  # noqa: E402

Q = 8

# Liczba monitorów na kolejne postacie, w zamrożonej kolejności `forms` rodziny.
# Pierwszy podział każdej rodziny to podział kampanii (kontrola).
SPLITS = {
    "F9-R2": [(4, 4), (6, 2), (7, 1)],
    "F9-R1": [(4, 4), (6, 2), (7, 1)],
    "F9-X": [(2, 2, 2, 2), (3, 3, 1, 1), (5, 1, 1, 1)],
}

HEADER = "# Wariant podziału {split} — analiza post hoc, wygenerowany przez gen_uneven.py."


def split_tag(split):
    return "x".join(str(n) for n in split)


def plan_name(family, split):
    return f"{family.replace('-', '_')}_Q{Q}_{split_tag(split)}"


def render(family, split):
    """Plan rodziny przy Q=8 z podanym podziałem; reszta treści z generatora H9."""
    assert sum(split) == Q and all(n >= 1 for n in split)
    assert len(split) <= g.FAMILIES[family]["f_max"]
    assignment = [form for form, n in enumerate(split) for _ in range(n)]
    saved = g.formOf, g.formsForQ
    try:
        g.formOf = lambda i, q, f_max: assignment[i]
        g.formsForQ = lambda q, f_max: len(split)
        body = g.render_family(family, Q)
    finally:
        g.formOf, g.formsForQ = saved
    return HEADER.format(split="+".join(map(str, split))) + "\n" + body


def corpus():
    return {f"rql/{plan_name(f, s)}.rql": render(f, s) for f, splits in SPLITS.items() for s in splits}


def check_controls():
    """Podział równy = zamrożony plan H9 przy Q=8."""
    bad = []
    for family, splits in SPLITS.items():
        even = splits[0]
        mine = render(family, even).split("\n", 1)[1]
        frozen = (H9 / "rql" / f"{family.replace('-', '_')}_Q{Q}.rql").read_text()
        if mine != frozen:
            bad.append(f"podział {'+'.join(map(str, even))} rodziny {family} różni się od planu H9")
    return bad


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="tylko porównaj, nic nie zapisuj")
    args = parser.parse_args()

    bad = check_controls()
    files = corpus()
    if args.check:
        for rel, content in sorted(files.items()):
            path = HERE / rel
            if not path.exists() or path.read_text() != content:
                bad.append(f"plik rozjechany z generatorem: {rel}")
    if bad:
        for line in bad:
            print(f"BLAD: {line}", file=sys.stderr)
        return 1
    if not args.check:
        for rel, content in sorted(files.items()):
            path = HERE / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    print(f"OK: {len(files)} planów; podziały równe zgodne z planami H9 przy Q={Q}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
