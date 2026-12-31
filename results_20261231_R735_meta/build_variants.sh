#!/usr/bin/env bash
# Osiem binarek porównania: cztery profile H9 (profiles.tsv) x dwa warianty indeksu NULL strumieni
# w pamięci, wszystkie z jednej rewizji silnika. Działa na workerze, przed pomiarem.
#
#   FILE   RDB_MEMORY_INDEX_IN_RAM=OFF: przy każdym rekordzie wpis do pliku `.meta` (silnik do 0.1.17)
#   RAM    RDB_MEMORY_INDEX_IN_RAM=ON: indeks tylko w pamięci (silnik od 0.1.18, retractordb #711)
#
# Wynik: $CODE_REPO/build/M735-<wariant>-<profil>/src/retractor/xretractor oraz sumy binarek
# w $CODE_REPO.variants.tsv (kolumny jak w ANEKS-2 kampanii H9: nazwa, sha256).
#
# Wszystkie warianty powstają w jednym katalogu budowy. Ścieżki i opcje są wtedy te same, a ccache
# kompiluje od nowa tylko pliki, których wyjście preprocesora zmienia dany przełącznik. Przełączniki
# RDB_OPT_* sprawdza `--build-info`. Opcji indeksu `--build-info` nie pokazuje, więc sprawdza ją
# przebieg próbny planu F9_X_Q1: FILE zostawia `.meta` strumienia bez pliku danych, RAM nie zostawia.
set -euo pipefail

REV=9732a1c769f3e3c559930411af033ddc638df623
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODE_REPO="${CODE_REPO:-$HOME/M735}"
TOOLCHAIN="${TOOLCHAIN:-$HOME/R735/build/Conan-K6-Profiles/build/Release/generators/conan_toolchain.cmake}"
H9="${H9:-$HOME/rdb-experiment/results_20261229_R735_H9}"
JOBS="${JOBS:-4}"
SETCAP="${SETCAP:-1}"
LOGS="${LOGS:-$CODE_REPO.logs}"
SUMS="$CODE_REPO.variants.tsv"

step() { printf '%s %s\n' "$(date '+%F %T')" "$*"; }
die() { step "BLAD: $*"; exit 1; }

[ "$(git -C "$CODE_REPO" rev-parse HEAD)" = "$REV" ] || die "silnik nie stoi na $REV"
[ -z "$(git -C "$CODE_REPO" status --short)" ] || die "drzewo silnika nie jest czyste"
want=$(sed -n 's/^ *"boost\/\([0-9.]*\)",$/\1/p' "$CODE_REPO/conanfile.py" | head -1)
have=$(sed -n 's/.*set(Boost_VERSION_STRING "\([0-9.]*\)").*/\1/p' "$(dirname "$TOOLCHAIN")/BoostConfig.cmake" | head -1)
[ -n "$want" ] && [ "$want" = "$have" ] || die "toolchain ma Boost '$have', silnik wymaga '$want'"
step "START silnik $REV, Boost $have"

probe=$(mktemp -d)
trap 'rm -rf "$probe"' EXIT
check_index() { # check_index <binarka> <wariant>: liczba plików .meta bez pliku danych, zgodna z wariantem
  local d="$probe/run" n=0 f
  rm -rf "$d"
  mkdir -p "$d/temp"
  cp "$H9/rql/F9_X_Q1.rql" "$H9"/data/main/*.txt "$d/"
  (cd "$d" && RDB_NAMESPACE=m735probe timeout 120 "$1" F9_X_Q1.rql -m 50 -f -k >run.out 2>&1) || return 1
  while IFS= read -r f; do
    [ -e "${f%.meta}" ] || n=$((n + 1))
  done < <(find "$d" -name '*.meta')
  echo "$n"
  case "$2" in
    FILE) [ "$n" -ge 1 ] ;;
    RAM) [ "$n" -eq 0 ] ;;
  esac
}

work="$CODE_REPO/build/M735-work"
mkdir -p "$LOGS"
printf 'variant\tsha256\n' >"$SUMS.tmp"
built=0
for variant in FILE RAM; do
  case "$variant" in
    FILE) index=OFF ;;
    RAM) index=ON ;;
  esac
  while IFS=$'\t' read -r profile slug dedup share commutative factor; do
    [ "$profile" = profile ] && continue
    [ -n "$profile" ] || continue
    name="$variant-$slug"
    cmake -S "$CODE_REPO" -B "$work" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" \
      -DCMAKE_CXX_COMPILER_LAUNCHER=ccache -DCMAKE_C_COMPILER_LAUNCHER=ccache \
      -DRDB_OPT_DEDUP_SUBSTRATES="$dedup" -DRDB_OPT_SHARE_EQUIVALENT_SELECTS="$share" \
      -DRDB_OPT_COMMUTATIVE_ADD="$commutative" -DRDB_OPT_FACTOR_MATCHED_HASH_TIMEMOVES="$factor" \
      -DRDB_OPT_SIMPLIFY_EXPRESSIONS=ON -DRDB_BENCH_PROBE=ON -DRDB_RQL2SVG=OFF \
      -DRDB_MEMORY_INDEX_IN_RAM="$index" >"$LOGS/cmake-$name.log" 2>&1 || die "cmake $name"
    grep -q -- "RDB_MEMORY_INDEX_IN_RAM=$index\$" "$LOGS/cmake-$name.log" || die "$name: opcja indeksu w logu cmake"
    cmake --build "$work" --target xretractor --parallel "$JOBS" >"$LOGS/build-$name.log" 2>&1 || die "budowa $name"
    expected=$(printf '%s\n' "RDB_OPT_DEDUP_SUBSTRATES=$dedup" "RDB_OPT_SHARE_EQUIVALENT_SELECTS=$share" \
      "RDB_OPT_COMMUTATIVE_ADD=$commutative" "RDB_OPT_FACTOR_MATCHED_HASH_TIMEMOVES=$factor" \
      "RDB_BENCH_PROBE=ON" "RDB_OPT_SIMPLIFY_EXPRESSIONS=ON")
    out="$CODE_REPO/build/M735-$name/src/retractor"
    mkdir -p "$out"
    cp "$work/src/retractor/xretractor" "$out/xretractor"
    [ "$("$out/xretractor" --build-info)" = "$expected" ] || die "$name: --build-info"
    orphans=$(check_index "$out/xretractor" "$variant") || die "$name: przebieg próbny, .meta bez danych: ${orphans:-brak}"
    if [ "$SETCAP" = 1 ]; then
      sudo -n setcap cap_sys_nice,cap_ipc_lock+ep "$out/xretractor" || die "$name: setcap"
      getcap "$out/xretractor" | grep -q 'cap_ipc_lock,cap_sys_nice=ep' || die "$name: brak uprawnień RT"
    fi
    printf '%s\t%s\n' "$name" "$(sha256sum "$out/xretractor" | cut -d' ' -f1)" >>"$SUMS.tmp"
    step "$name gotowy; .meta strumieni w pamięci w przebiegu próbnym: $orphans"
    built=$((built + 1))
  done <"$HERE/profiles.tsv"
done
[ "$built" -eq 8 ] || die "zbudowano $built wariantów, oczekiwano 8"
[ "$(tail -n +2 "$SUMS.tmp" | cut -f2 | sort -u | wc -l)" -eq 8 ] || die "warianty nie są różnymi binarkami"
[ -z "$(git -C "$CODE_REPO" status --short)" ] || die "budowa zabrudziła drzewo silnika"
mv "$SUMS.tmp" "$SUMS"
cat "$SUMS"
step GOTOWE
