#!/usr/bin/env bash
# Buduje pięć profili ablacyjnych K6 z profiles.tsv w izolowanych katalogach
# build/K6-<slug> repozytorium kodu i weryfikuje --build-info bajtowo.
#
# KOPIA results_20261103_R593_K6c/build_profiles.sh (jawne RDB_OPT_SIMPLIFY_EXPRESSIONS=ON we
# wszystkich profilach) z DWIEMA zmianami:
#   1. zastany katalog Conana jest przyjmowany tylko z wersją Boosta, której wymaga conanfile.py;
#   2. K6_REUSE_PREFIX=R766 buduje tylko profil OFF, a cztery pozostałe kopiuje z buildów H9
#      o identycznych przełącznikach (decyzja człowieka 2026-11-03 dla R593, ok. 1 h 45 min
#      mniej budowania na Pi). Kopia przechodzi tę samą weryfikację --build-info i dostaje
#      własne capabilities.
#
# Ten sam skrypt działa na nadzorcy (kontrola wejściowa liczników, compile-only)
# i na workerze (kampania pomiarowa). Różnicę robią zmienne środowiskowe:
#
#   RDB_CODE_REPO   repozytorium kodu (domyślnie ../../retractordb)
#   K6_BUILD_JOBS   równoległość builda (domyślnie 4)
#   K6_SETCAP=1     nadaje cap_sys_nice+cap_ipc_lock każdej binarce (worker, R7)
#   K6_RUN_CTEST=1  uruchamia macierz it_optimizer_ablation w każdym profilu
#   K6_CCACHE=1     kompilator przez ccache
#   K6_CPUS         lista rdzeni dla builda (np. 0-3); domyślnie bez przypięcia
#   K6_RAW_DIR      katalog na logi (domyślnie results/raw/profiles)
#
# `K6_CCACHE` jest bezpieczne dla kampanii pomiarowej: przełączniki `RDB_OPT_*`
# są definicjami **wyłącznie celu `retractor`** (`src/retractor/lib/CMakeLists.txt`),
# więc reszta drzewa ma między profilami identyczne wyjście preprocesora i trafia
# w cache. ccache nie zmienia wynikowej binarki — `--build-info` i tak jest
# weryfikowane bajtowo dla każdego profilu.
#
# `K6_RUN_CTEST` wymaga zbudowania WSZYSTKICH celów, co na Raspberry Pi trwa
# godziny. Macierz funkcjonalną można wykonać na nadzorcy dla tego samego
# commita (artefakty są bajtowo identyczne między architekturami, K18), a worker
# buduje wtedy tylko binarki pomiarowe.
#
# Zgodnie z R2 skrypt nie zapisuje niczego do repozytorium kodu poza katalogami
# build/K6-*, które są wyłączone z odcisku drzewa (lib/common.sh).
set -euo pipefail

cd "$(dirname "$0")"
here=$(pwd)
experiment_repo=$(realpath ..)
code_repo=${RDB_CODE_REPO:-"$experiment_repo/../retractordb"}
code_repo=$(realpath "$code_repo")
jobs=${K6_BUILD_JOBS:-4}
raw_dir=${K6_RAW_DIR:-"$here/results/raw/profiles"}

# Przypięcie builda. W czasie budowania nie trwa żaden pomiar, więc wolno użyć
# także izolowanego rdzenia 3 — ale nigdy w trakcie kampanii.
build_wrapper=()
if [ -n "${K6_CPUS:-}" ]; then
  build_wrapper=(taskset -c "$K6_CPUS")
fi
ccache_args=()
if [ "${K6_CCACHE:-0}" = "1" ]; then
  command -v ccache >/dev/null || { echo "BLAD: K6_CCACHE=1, ale brak ccache" >&2; exit 1; }
  ccache_args=(-DCMAKE_CXX_COMPILER_LAUNCHER=ccache -DCMAKE_C_COMPILER_LAUNCHER=ccache)
fi

# shellcheck source=../lib/common.sh
source "$experiment_repo/lib/common.sh"

conan_dir="$code_repo/build/Conan-K6-Profiles"
toolchain="$conan_dir/build/Release/generators/conan_toolchain.cmake"
mkdir -p "$raw_dir"

if [ ! -f "$toolchain" ]; then
  log "conan install (jednorazowo dla wszystkich profili)"
  conan install "$code_repo" \
    -s build_type=Release \
    --build missing \
    -of "$conan_dir" >"$raw_dir/conan-install.log" 2>&1
fi

want_boost=$(sed -n 's/.*"boost\/\([0-9.]*\)".*/\1/p' "$code_repo/conanfile.py" | head -1)
have_boost=$(sed -n 's/.*set(Boost_VERSION_STRING "\([0-9.]*\)").*/\1/p' "$(dirname "$toolchain")/BoostConfig.cmake" | head -1)
[ -n "$want_boost" ] && [ "$want_boost" = "$have_boost" ] ||
  die "Conan w $conan_dir ma Boost '$have_boost', a silnik wymaga '$want_boost'; usun katalog i powtorz"
log "Boost $have_boost zgodny z conanfile.py"

# Profil K6c -> build H9 z tymi samymi przelacznikami (results_20270102_R766_H9/profiles.tsv).
declare -A same_as_h9=([STRUCT]=NO_R1_NO_R2 [STRUCT_R1]=NO_R2_CANON [STRUCT_R2]=NO_R1_FACTOR [ALGSTRUCT]=DEFAULT)

built=0
while IFS=$'\t' read -r profile slug dedup share commutative factor; do
  [ "$profile" = "profile" ] && continue
  [ -n "$profile" ] || continue

  build_dir="$code_repo/build/K6-$slug"
  if [ -n "${K6_REUSE_PREFIX:-}" ] && [ -n "${same_as_h9[$slug]:-}" ]; then
    source_binary="$code_repo/build/$K6_REUSE_PREFIX-${same_as_h9[$slug]}/src/retractor/xretractor"
    [ -x "$source_binary" ] || die "brak binarki H9 do skopiowania: $source_binary"
    log "profil $profile -> kopia $source_binary"
    mkdir -p "$build_dir/src/retractor"
    cp "$source_binary" "$build_dir/src/retractor/xretractor"
    cmp "$source_binary" "$build_dir/src/retractor/xretractor" || die "kopia profilu $profile rozni sie od zrodla"
  else
    log "profil $profile -> $build_dir"
    cmake -S "$code_repo" -B "$build_dir" -G Ninja \
      -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_TOOLCHAIN_FILE="$toolchain" \
      "${ccache_args[@]}" \
      -DRDB_OPT_DEDUP_SUBSTRATES="$dedup" \
      -DRDB_OPT_SHARE_EQUIVALENT_SELECTS="$share" \
      -DRDB_OPT_COMMUTATIVE_ADD="$commutative" \
      -DRDB_OPT_FACTOR_MATCHED_HASH_TIMEMOVES="$factor" \
      -DRDB_OPT_SIMPLIFY_EXPRESSIONS=ON \
      -DRDB_BENCH_PROBE=ON >"$raw_dir/cmake-$slug.log" 2>&1

    "${build_wrapper[@]}" cmake --build "$build_dir" --target xretractor \
      --parallel "$jobs" >"$raw_dir/build-$slug.log" 2>&1
  fi

  binary="$build_dir/src/retractor/xretractor"
  verify_probe_binary_profile "$binary" "$dedup" "$share" "$commutative" "$factor" ON ||
    die "profil $profile nie potwierdza się w --build-info"
  "$binary" --build-info >"$raw_dir/build-info-$slug.txt"

  if [ "${K6_SETCAP:-0}" = "1" ]; then
    # R7: sonda mierzy pod SCHED_FIFO i mlockall, więc capabilities muszą być
    # na KAŻDEJ z pięciu binarek, nie tylko na zainstalowanej.
    sudo -n setcap cap_sys_nice,cap_ipc_lock+ep "$binary" ||
      die "nie można nadać capabilities RT na $binary"
    getcap "$binary" | grep -q "cap_ipc_lock,cap_sys_nice=ep\|cap_sys_nice,cap_ipc_lock=ep" ||
      die "binarka $binary nie ma wymaganych capabilities RT"
  fi

  if [ "${K6_RUN_CTEST:-0}" = "1" ]; then
    "${build_wrapper[@]}" cmake --build "$build_dir" --parallel "$jobs" >>"$raw_dir/build-$slug.log" 2>&1
    ctest --test-dir "$build_dir" \
      -R '^it_optimizer_ablation-' \
      --output-on-failure >"$raw_dir/ctest-$slug.log" 2>&1 ||
      die "macierz it_optimizer_ablation nie przechodzi w profilu $profile"
  fi

  built=$((built + 1))
done < profiles.tsv

# Reguła zliczania: zero zbudowanych profili nie jest sukcesem.
[ "$built" -eq 5 ] || die "zbudowano $built profili, oczekiwano 5"
log "profile zbudowane i zweryfikowane: $built"
