#!/usr/bin/env python3
"""Redukcja metryki pierwotnej względem ablacji minimalnej dla podziałów z gen_uneven.py.

Metryka i redukcja to funkcje kampanii (`verdict.metric`, `verdict.reduction` z
results_20270102_R766_H9), importowane bez zmian. Kontrola aparatury: dla podziału
równego liczniki DEFAULT i ablacji minimalnej muszą być równe wierszom Q=8 zapisanym
w matrix/mechanism.tsv kampanii R766, a dopóki jej macierzy nie ma — kampanii R735.
Skrypt wypisuje, z którą macierzą porównał.

Wynik: summary.tsv i tabela na stdout. Kod 1, gdy kontrola nie przechodzi.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
H9 = HERE.parent / "results_20270102_R766_H9"
sys.path.insert(0, str(H9))
sys.path.insert(0, str(HERE))
import gen_uneven  # noqa: E402
import reduce_results as rr  # noqa: E402
import verdict  # noqa: E402

R735 = HERE.parent / "results_20261229_R735_H9"
STORED = next(p for p in (d / "matrix" / "mechanism.tsv" for d in (H9, R735)) if p.is_file())
CELLS = HERE / "cells"


def cell(profile, plan):
    counters = CELLS / profile / plan / "cell.counters"
    logical = rr.read_single_match(counters, rr.RDB_LOGICAL, "LOGICAL")
    work = rr.read_single_match(counters, rr.RDB_WORK, "WORK")
    return {"substrate_bytes": logical[2], "public_appends": logical[3], "add_merges": work[3]}


def stored_rows():
    with STORED.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return {(r["family"], r["profile"]): r for r in rows if r["system"] == "RDB" and r["q"] == str(gen_uneven.Q)}


def main():
    stored = stored_rows()
    out, bad = [], []
    for family, splits in gen_uneven.SPLITS.items():
        ablation = verdict.MINIMAL_ABLATION[family]
        for k, split in enumerate(splits):
            plan = gen_uneven.plan_name(family, split)
            d, a = cell("DEFAULT", plan), cell(ablation, plan)
            if k == 0:
                for profile, c in (("DEFAULT", d), (ablation, a)):
                    s = stored[(family, profile)]
                    mine = (c["substrate_bytes"], c["public_appends"], c["add_merges"])
                    theirs = (int(s["substrate_bytes"]), int(s["public_appends"]), int(s["work_add_merges"]))
                    if mine != theirs:
                        bad.append(f"{family} {profile} {plan}: {mine} != {STORED.parts[-3]} {theirs}")
            try:
                red = verdict.reduction(d, a)
                red_txt = f"{float(red) * 100:.1f}"
            except verdict.Problem:
                red_txt = "brak"  # m(ablacja)=0 przy m(DEFAULT)>0: §7.4 zabrania werdyktu
            out.append({
                "family": family, "split": "+".join(map(str, split)), "control": "tak" if k == 0 else "nie",
                "ablation": ablation,
                "ablation_bytes": a["substrate_bytes"], "ablation_public": a["public_appends"],
                "default_bytes": d["substrate_bytes"], "default_public": d["public_appends"],
                "ablation_B_per_public": f"{a['substrate_bytes'] / a['public_appends']:.3f}",
                "default_B_per_public": f"{d['substrate_bytes'] / d['public_appends']:.3f}",
                "reduction_pct": red_txt,
                "ablation_merges": a["add_merges"], "default_merges": d["add_merges"],
            })
    cols = list(out[0])
    with (HERE / "summary.tsv").open("w") as f:
        f.write("\t".join(cols) + "\n")
        for r in out:
            f.write("\t".join(str(r[c]) for c in cols) + "\n")
    for r in out:
        print(f"{r['family']:6} {r['split']:8} ablacja {r['ablation_B_per_public']:>7} B/rek  "
              f"DEFAULT {r['default_B_per_public']:>7} B/rek  redukcja {r['reduction_pct']:>5}%  "
              f"scalenia {r['ablation_merges']}->{r['default_merges']}")
    for line in bad:
        print(f"BLAD kontroli: {line}", file=sys.stderr)
    print(f"kontrola podziałów równych z {STORED.parts[-3]}: " + ("NIE" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
