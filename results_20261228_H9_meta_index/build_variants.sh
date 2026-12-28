#!/usr/bin/env bash
# Osiem silników: cztery profile H9 x indeks NULL strumieni w pamięci (OFF = plik .meta, ON = tylko pamięć).
#
#   ENGINE=<klon retractordb> TOOLCHAIN=<conan_toolchain.cmake> VARIANTS=<katalog> ./build_variants.sh
#
# ENGINE musi stać na 9732a1c769f3e3c559930411af033ddc638df623. To ostatnia rewizja z opcją
# RDB_MEMORY_INDEX_IN_RAM: od retractordb #711 w wersji 0.1.18 istnieje tylko wariant ON.
# TOOLCHAIN daje `conan install` dla tej rewizji (Boost 1.92.0), tak jak w `scripts/buildrdb.sh release`.
set -euo pipefail
: "${ENGINE:?}" "${TOOLCHAIN:?}" "${VARIANTS:?}"
[ "$(git -C "$ENGINE" rev-parse HEAD)" = 9732a1c769f3e3c559930411af033ddc638df623 ] || { echo "ENGINE: inna rewizja" >&2; exit 2; }
mkdir -p "$VARIANTS"

for index in OFF ON; do
  for profile in DEFAULT NO_R1_FACTOR NO_R2_CANON NO_R1_NO_R2; do
    r1=ON r2=ON
    case $profile in *NO_R1*) r1=OFF ;; esac
    case $profile in *NO_R2*) r2=OFF ;; esac
    dir=$VARIANTS/$index-$profile
    cmake -S "$ENGINE" -B "$dir" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$TOOLCHAIN" \
      -DRDB_BENCH_PROBE=ON -DRDB_RQL2SVG=OFF -DRDB_OPT_FACTOR_MATCHED_HASH_TIMEMOVES=$r1 \
      -DRDB_OPT_COMMUTATIVE_ADD=$r2 -DRDB_MEMORY_INDEX_IN_RAM=$index >"$dir.log" 2>&1
    cmake --build "$dir" --target xretractor >>"$dir.log" 2>&1
    echo "$index-$profile: $("$dir/src/retractor/xretractor" --build-info | tr '\n' ' ')"
  done
done
