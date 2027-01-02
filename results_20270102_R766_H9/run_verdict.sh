#!/usr/bin/env bash
# Procedura decyzyjna kampanii R766 H9: rozpakowanie dowodow, bramki P6, redukcja,
# werdykt i predeklarowane analizy opisowe. Nie wykonuje zadnego pomiaru.
#
#   run_verdict.sh KATALOG_ROBOCZY
#       werdykt kampanii. Wejscia: artifacts/R766/r766_gates_rdb.tar.gz (P6 workera)
#       i artifacts/R766/archives/ (P8, po collect_p8_archives.sh). Wynik trafia do
#       matrix/ tego katalogu i nie jest nadpisywany: werdykt wydaje sie raz.
#   run_verdict.sh --proba KATALOG_P6 KATALOG_ROBOCZY
#       proba calej procedury przed kampania (wymog §7.5 K26v3): P6 z podanego
#       katalogu, P8 i Flink z zamrozonych archiwow K26v3. Zada wyniku K26v3 co do
#       liczby i pisze wylacznie do katalogu roboczego.
#
# Mianownik Flinka pochodzi z zamrozonego archiwum K26v3: port Flinka i korpus sie
# nie zmienily, a po stronie Flinka liczone sa bajty i praca, nigdy czas.
# Katalog roboczy musi byc pusty i lezec poza repozytorium (ok. 700 MB).
# Kody: 0 - H9 wsparta, 1 - brak wsparcia, 2 - brak werdyktu albo blad aparatury.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXP="$(cd "$HERE/.." && pwd)"
ARTIFACTS="${ARTIFACTS:-$EXP/artifacts/R766}"
K26V3="$EXP/results_20260814_K26v3"
export RDB_CODE_REPO="${CODE_REPO:-/home/michal/github/retractordb}" PYTHONDONTWRITEBYTECODE=1

fail() { echo "BLAD WERDYKTU: $*" >&2; exit 2; }

proba=0
p6=""
if [[ "${1:-}" == "--proba" ]]; then
  (( $# == 3 )) || fail "uzycie: $(basename "$0") --proba KATALOG_P6 KATALOG_ROBOCZY"
  proba=1
  p6="$(realpath "$2")"
  shift 2
fi
(( $# == 1 )) || fail "uzycie: $(basename "$0") [--proba KATALOG_P6] KATALOG_ROBOCZY"
work="$(realpath -m "$1")"
[[ "$work/" != "$EXP/"* ]] || fail "katalog roboczy musi lezec poza repozytorium"
[[ ! -e "$work" || -z "$(ls -A "$work")" ]] || fail "$work nie jest pusty"
mkdir -p "$work"/{flink,p6,raw,matrix,tmp}
export TMPDIR="$work/tmp"

(cd "$EXP" && sha256sum --quiet --check "$HERE/flink_frozen.sha256") || fail "zamrozona strona Flinka ma inna sume"
if (( proba )); then
  archives="$EXP/artifacts/K26v3/k26v3_archives"
  prefix="K26v3"
  [[ -d "$p6" ]] || fail "brak katalogu P6 $p6"
else
  archives="$ARTIFACTS/archives"
  prefix="R766"
  [[ ! -e "$HERE/matrix/verdict.log" ]] || fail "werdykt juz wydany ($HERE/matrix/verdict.log)"
  [[ -e "$archives/COLLECT_COMPLETE" ]] || fail "brak $archives/COLLECT_COMPLETE - odbior P8 niekompletny"
  [[ -r "$ARTIFACTS/r766_gates_rdb.tar.gz" ]] || fail "brak $ARTIFACTS/r766_gates_rdb.tar.gz"
  tar xzf "$ARTIFACTS/r766_gates_rdb.tar.gz" -C "$work/p6"
  p6="$work/p6/gates_rdb"
fi

pids=()
tar xzf "$EXP/artifacts/K26v3/k26v3_gates_flink.tar.gz" -C "$work/flink" & pids+=("$!")
for family in F9-R2 F9-R1 F9-X; do
  archive="$archives/$prefix-P8-$family.tar.gz"
  [[ -r "$archive" ]] || fail "brak $archive"
  sum="$(sha256sum "$archive" | awk '{print $1}')"
  grep -q "$sum" "$archives/archive-index.tsv" || fail "$archive: suma spoza archive-index.tsv"
  tar xzf "$archive" -C "$work/raw" & pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid" || fail "rozpakowanie archiwum nie powiodlo sie"; done
flink="$work/flink/k26v3_gates_flink"

cd "$HERE"
# Bramki i obie redukcje nie zaleza od siebie, wiec biegna rownolegle; kazdy kod
# wyjscia jest sprawdzany osobno, a werdykt rusza dopiero po komplecie.
./run_gates.py --rdb "$p6" --flink "$flink" --plans corpus_validation/plans --work "$work/mutants" \
  --out "$work/matrix/gates.tsv" >"$work/matrix/gates.log" 2>&1 & gates=$!
./reduce_results.py mechanism --rdb "$p6" --flink "$flink" \
  --flink-curve "$K26V3/flink/results/flink_q_curve.tsv" \
  --flink-work-curve "$K26V3/flink/results/flink_work_q_curve.tsv" --out "$work/matrix/mechanism.tsv" & mechanism=$!
./reduce_results.py timing --raw "$work/raw" --blocks blocks.tsv --out "$work/matrix/timing.tsv" & timing=$!
wait "$gates" || { tail -20 "$work/matrix/gates.log" >&2; fail "bramki P6 nie przeszly albo nie daly wyniku"; }
wait "$mechanism" || fail "redukcja mechanizmu nie powiodla sie"
wait "$timing" || fail "redukcja czasow nie powiodla sie"
echo "bramki PASS: $(awk -F'\t' '$3=="PASS" && $4=="clean"' "$work/matrix/gates.tsv" | wc -l)/21"
rc=0
./verdict.py --matrix "$work/matrix" >"$work/matrix/verdict.log" 2>&1 || rc=$?
cat "$work/matrix/verdict.log"
(( rc == 0 || rc == 1 )) || fail "verdict.py nie wydal werdyktu (kod $rc)"

if (( proba )); then
  for name in mechanism timing; do
    cmp "$work/matrix/$name.tsv" "$K26V3/matrix/$name.tsv" || fail "$name.tsv rozni sie od K26v3"
    echo "$name.tsv rowny K26v3 bajt po bajcie"
  done
  ./secondary.py --selftest-k26v3 --raw "$work/raw" --out "$work/matrix/secondary" || fail "analizy opisowe nie odtwarzaja K26v3"
  ./phase_shift.py --raw "$work/raw" --timing "$work/matrix/timing.tsv" --out "$work/matrix/secondary" || fail "analiza przesuniecia nie dziala na K26v3"
  echo "PROBA OK: procedura decyzyjna dziala na P6 kandydata i zamrozonych danych K26v3"
else
  ./secondary.py --raw "$work/raw" --timing "$work/matrix/timing.tsv" --out "$work/matrix/secondary"
  ./phase_shift.py --raw "$work/raw" --timing "$work/matrix/timing.tsv" --out "$work/matrix/secondary"
  cp -r "$work/matrix" "$HERE/"
  echo "wynik zapisany w $HERE/matrix (kod werdyktu $rc)"
fi
exit "$rc"
