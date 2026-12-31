#!/usr/bin/env python3
"""Kontrola jednego przebiegu: wariant indeksu i wynik widoczny dla użytkownika.

  orphans  pliki `.meta` bez pliku danych, czyli indeks NULL strumienia w pamięci zapisany na dysk.
           FILE zostawia co najmniej jeden, RAM żadnego; inna liczba oznacza złą binarkę i błąd.
  sha256   suma artefaktów strumieni nazwanych w zapytaniu, liczona jak w summarize_run.py kampanii
           K6c, ale bez powyższych plików. W obrębie komórki i profilu ma być jedna dla obu wariantów.

Wypisuje: orphans, sha256 i liczbę zsumowanych plików, rozdzielone tabulatorem.
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "results_20261229_R735_K6c"))
from summarize_run import normalize_artifact, user_named_streams  # noqa: E402


class CheckError(RuntimeError):
    pass


def check(run_dir, variant):
    root = Path(run_dir) / "temp"
    streams = user_named_streams(Path(run_dir) / "query.rql")
    digest, count, orphans = hashlib.sha256(), 0, 0
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        if path.suffix == ".meta" and not path.with_suffix("").exists():
            orphans += 1
            continue
        if path.name.split(".")[0] not in streams:
            continue
        payload = normalize_artifact(path)
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(str(len(payload)).encode("utf-8"))
        digest.update(payload)
        count += 1
    if count == 0:
        raise CheckError(f"{run_dir}: brak artefaktów strumieni użytkownika")
    if (variant == "FILE") != (orphans > 0):
        raise CheckError(f"{run_dir}: wariant {variant}, a plików .meta strumieni w pamięci: {orphans}")
    return orphans, digest.hexdigest(), count


if __name__ == "__main__":
    try:
        print(*check(sys.argv[1], sys.argv[2]), sep="\t")
    except (CheckError, OSError) as exc:
        sys.exit(f"BLAD: {exc}")
