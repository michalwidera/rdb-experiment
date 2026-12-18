#!/usr/bin/env bash
# Liczniki LOGICAL i WORK dla planów z rql/ w czterech profilach H9.
#
# Ta sama komórka co w P6 kampanii (`results_20261103_R593_H9/run_main_rdb.sh`):
# dane główne, `-m` według rodziny, RDB_BENCH_LOGICAL=1 RDB_BENCH_WORK=1, `-r -k`,
# asercja: kod 0, wiersz LOGICAL, niezerowy mianownik, wiersz WORK. Nie mierzy
# czasu i nie wolno z niego czytać kosztu.
#
# Silnik: paczki profili przypięte w rdb-artifact (MANIFEST.md §1 i §7), z
# kontrolą SHA-256 i `--build-info` — te same, których używa `--remeasure` luster.
#
# Wynik: cells/<profil>/<plan>/{cell.counters,cell.rc,cell.slots}; wyjścia
# publiczne są usuwane po asercji.
set -euo pipefail

cd "$(dirname "$0")"
HERE="$(pwd)"
H9="$HERE/../results_20261103_R593_H9"
PIN="806a2cce24475acd0bb316af3b95b77cead90db0"
BIN_REPO="${BIN_REPO:-$HOME/github/rdb-binaries}"
MANIFEST="${MANIFEST:-$HOME/github/rdb-artifact/MANIFEST.md}"
ARCH="$(uname -m)"
OUT="$HERE/cells"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

if pgrep -af '[x]retractor' >/dev/null; then
  echo "BLAD: w systemie biegnie silnik — najpierw sprzatnij" >&2
  pgrep -af '[x]retractor' >&2
  exit 2
fi

slots_for() {
  case "$1" in
    F9_R2*) echo 3000 ;;
    F9_R1*|F9_X*) echo 6000 ;;
    *) echo "BLAD: nieznana rodzina $1" >&2; exit 2 ;;
  esac
}

# --- paczki profili --------------------------------------------------------------
mapfile -t ROWS < <(awk -F'\t' 'NR > 1 && NF == 6' "$H9/profiles.tsv")
[ "${#ROWS[@]}" -eq 4 ] || { echo "BLAD: oczekiwano 4 profili w $H9/profiles.tsv" >&2; exit 2; }
for row in "${ROWS[@]}"; do
  IFS=$'\t' read -r profile slug dedup share commutative factor <<<"$row"
  name="rdb-${PIN:0:12}-h9-$slug-linux-$ARCH.tar.gz"
  archive="$BIN_REPO/$PIN/$name"
  want="$(sed -nE "s/^\| \`${name//./\\.}\` \| [^|]* \| [^|]* \| \`([0-9a-f]{64})\` \|.*/\1/p" "$MANIFEST" | head -n 1)"
  [ -n "$want" ] || { echo "BLAD: $name nie jest zadeklarowany w $MANIFEST" >&2; exit 2; }
  got="$(sha256sum "$archive" | cut -d' ' -f1)"
  [ "$got" = "$want" ] || { echo "BLAD: $name: SHA-256 $got, MANIFEST deklaruje $want" >&2; exit 2; }
  mkdir -p "$WORK/$slug"
  tar -xzf "$archive" -C "$WORK/$slug" --strip-components=1
  expected="$(printf '%s\n' \
    "RDB_OPT_DEDUP_SUBSTRATES=$dedup" \
    "RDB_OPT_SHARE_EQUIVALENT_SELECTS=$share" \
    "RDB_OPT_COMMUTATIVE_ADD=$commutative" \
    "RDB_OPT_FACTOR_MATCHED_HASH_TIMEMOVES=$factor" \
    "RDB_BENCH_PROBE=ON" \
    "RDB_OPT_SIMPLIFY_EXPRESSIONS=ON")"
  actual="$("$WORK/$slug/bin/xretractor" --build-info 2>&1)" || true
  [ "$actual" = "$expected" ] || { echo "BLAD: $name: --build-info nie jest profilem $profile" >&2; exit 2; }
  echo "ok  paczka $profile ($got)"
done

# --- komórki ----------------------------------------------------------------------
rm -rf "$OUT"
cells=0
for row in "${ROWS[@]}"; do
  IFS=$'\t' read -r profile slug _ <<<"$row"
  binary="$WORK/$slug/bin/xretractor"
  for rql in "$HERE"/rql/*.rql; do
    plan="$(basename "$rql" .rql)"
    dir="$OUT/$profile/$plan"
    slots="$(slots_for "$plan")"
    mkdir -p "$dir/temp"
    echo "$slots" >"$dir/cell.slots"
    ( cd "$dir"
      cp "$rql" .
      cp "$H9"/data/main/*.txt .
      set +e
      RDB_BENCH_LOGICAL=1 RDB_BENCH_WORK=1 timeout 1800 \
        "$binary" "$plan.rql" -m "$slots" -r -k >/dev/null 2>cell.counters
      echo $? >cell.rc
      set -e
      rm -rf ./*.txt "$plan.rql" temp
    )
    rc="$(cat "$dir/cell.rc")"
    logical="$(grep -m1 '^LOGICAL ' "$dir/cell.counters" || true)"
    pub="$(sed -n 's/.*publiczne: dopisania=\([0-9]*\).*/\1/p' <<<"$logical")"
    if [ "$rc" != "0" ] || [ -z "$logical" ] || [ "${pub:-0}" -le 0 ] || ! grep -q '^WORK ' "$dir/cell.counters"; then
      echo "BLAD: $profile/$plan (kod $rc)" >&2
      sed -n '1,5p' "$dir/cell.counters" >&2
      exit 3
    fi
    printf 'ok  %-13s %-22s %s\n' "$profile" "$plan" "$logical"
    cells=$((cells + 1))
  done
done
echo "OK: $cells komórek"
