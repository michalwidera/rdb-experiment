#!/usr/bin/env bash
# Część K6c: 15 bloków x 5 komórek x 4 ramiona = 300 przebiegów, ok. 12 s każdy.
#
# Przebieg jest kopią pętli z worker/run_ablation_study.sh: te same opcje silnika, klient, rdzenie, próbniki
# w tle, odstępy czasu i podsumowanie (summarize_run.py kampanii R735 K6c), katalog roboczy na tmpfs.
# Różnice: kolejność i budżet slotów z plików tego katalogu, wszystkie ramiona biegną z jednego katalogu
# i jednej ścieżki silnika (dowiązanie M735-current), po przebiegu run_checks.py sprawdza wariant indeksu,
# a wyniki zostają na workerze, bez commitu. Część przerwana biegnie od zera.
#
#   run_k6c_part.sh <katalog wyniku>       CODE_REPO wskazuje klon silnika z binarkami M735-*
#   PROBA=1    tylko pierwszy blok; sprawdza aparaturę, nie mierzy
#   BEZ_RT=1   razem z PROBA=1: maszyna bez uprawnień RT (PC)
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXPERIMENT_REPO="$(cd "$HERE/.." && pwd)"
K6C="$EXPERIMENT_REPO/results_20261229_R735_K6c"
CODE_REPO="${CODE_REPO:-/home/michal/M735}"
RESULTS_DIR="$1"
PROBA="${PROBA:-0}"
BEZ_RT="${BEZ_RT:-0}"
GEN_SCALE=12 # drabinka K6c i R593; w R735 rodzina W3 biegła na 24, W8 bierze tempo ze źródła
XR_CPU=3
BG_CPUS="0-2"
WORKDIR="/dev/shm/m735-k6c"

# shellcheck source=../lib/common.sh
source "$EXPERIMENT_REPO/lib/common.sh"

[ "$BEZ_RT" = 0 ] || [ "$PROBA" = 1 ] || die "BEZ_RT=1 jest dozwolone tylko z PROBA=1"
[ ! -e "$RESULTS_DIR" ] || die "$RESULTS_DIR już istnieje"
require_tmpfs /dev/shm || exit 1
export PATH="$CODE_REPO/build/M735-client:$PATH"
[ "$(command -v xqry)" = "$CODE_REPO/build/M735-client/xqry" ] || die "brak klienta M735-client"
if [ "$BEZ_RT" = 0 ]; then
  uname -v | grep -q PREEMPT_RT || die "jądro bez PREEMPT_RT"
  [ "$(cat /sys/devices/system/cpu/cpu$XR_CPU/cpufreq/scaling_governor)" = performance ] || die "governor inny niż performance"
fi

rm -rf "$WORKDIR"
mkdir -p "$WORKDIR/runs"
METRICS_PID=""
CLIENT_PID=""
ENGINE_WRAPPER_PID=""
SAMPLER_PID=""
DONE=0

cleanup() {
  local status=$?
  terminate_process "$CLIENT_PID" || true
  terminate_process "$ENGINE_WRAPPER_PID" || true
  terminate_process "$SAMPLER_PID" || true
  terminate_process "$METRICS_PID" || true
  wait 2>/dev/null || true
  if [ "$DONE" -eq 0 ]; then # dowód niedokończonej części zostaje obok wyniku
    rm -rf "$WORKDIR/workloads"
    cp -r "$WORKDIR" "$RESULTS_DIR.przerwana.$(date +%s)" || true
  fi
  rm -rf "$WORKDIR"
  return "$status"
}
trap cleanup EXIT

sample_metrics() {
  local out="$1"
  echo "ts_epoch,load1,mem_used_kb,temp_mC" > "$out"
  while true; do
    local ts load1 mem_used temp=""
    ts=$(date +%s)
    load1=$(cut -d' ' -f1 /proc/loadavg)
    mem_used=$(awk '/MemTotal/{t=$2} /MemAvailable/{a=$2} END{print t-a}' /proc/meminfo)
    for z in /sys/class/thermal/thermal_zone*/temp; do
      [ -r "$z" ] && { temp=$(cat "$z"); break; }
    done
    echo "${ts},${load1},${mem_used},${temp:-NA}" >> "$out"
    sleep 1
  done
}

sample_process() {
  local pid="$1" out="$2"
  local hwm=0 utime=0 stime=0 value fields
  while [ -r "/proc/$pid/status" ]; do
    value=$(awk '/^VmHWM:/{print $2}' "/proc/$pid/status" 2>/dev/null || true)
    [ -n "$value" ] && [ "$value" -gt "$hwm" ] 2>/dev/null && hwm=$value
    # shellcheck disable=SC2207
    fields=($(awk '{print $14, $15}' "/proc/$pid/stat" 2>/dev/null || true))
    if [ "${#fields[@]}" -eq 2 ]; then
      utime=${fields[0]}
      stime=${fields[1]}
    fi
    printf 'vmhwm_kb=%s\nutime_ticks=%s\nstime_ticks=%s\n' "$hwm" "$utime" "$stime" > "$out"
    sleep 0.05
  done
  printf 'vmhwm_kb=%s\nutime_ticks=%s\nstime_ticks=%s\n' "$hwm" "$utime" "$stime" > "$out"
}

WORKLOADS="$WORKDIR/workloads"
python3 "$K6C/generate.py" --output "$WORKLOADS" --scale "$GEN_SCALE" >/dev/null

declare -A CELL_SLOTS CELL_STREAM CELL_STREAM_HZ
while IFS=$'\t' read -r part cell _ _ _ slots stream stream_hz _; do
  [ "$part" = k6c ] || continue
  CELL_SLOTS[$cell]="$slots"
  CELL_STREAM[$cell]="$stream"
  CELL_STREAM_HZ[$cell]="$stream_hz"
done < "$HERE/cells.tsv"
[ "${#CELL_SLOTS[@]}" -eq 5 ] || die "cells.tsv: ${#CELL_SLOTS[@]} komórek K6c, oczekiwano 5"

PLAN_FILE="$WORKDIR/plan.tsv"
awk -F'\t' -v proba="$PROBA" '$1 == "k6c" && (proba == 0 || $2 == 1)' "$HERE/schedule.tsv" > "$PLAN_FILE"
TOTAL_RUNS=$(wc -l < "$PLAN_FILE")
[ "$TOTAL_RUNS" -eq "$([ "$PROBA" = 1 ] && echo 20 || echo 300)" ] || die "plan ma $TOTAL_RUNS przebiegów"

(
  taskset -p -c "$BG_CPUS" "$BASHPID" >/dev/null 2>&1
  sample_metrics "$WORKDIR/metrics.csv"
) &
METRICS_PID=$!
process_is_running "$METRICS_PID" || die "próbnik metryk nie działa"

RUNS_CSV="$WORKDIR/runs.csv"
echo "case,profile,rep,scale,f_phi_hz,stream_hz,samples,exit_code,compute_median_ns,compute_p99_ns,compute_max_ns,compute_sum_ns,wake_p999_ns,e2e_p50_ns,e2e_p99_ns,e2e_p999_ns,e2e_max_ns,vmhwm_kb,cpu_ticks,compile_ns,probe_ns,r1,r2,nodes_public,nodes_substrates,tokens_from,tokens_fields,capacity_streams,capacity_sum,capacity_max,mat_bytes,mat_mem_bytes,artifacts_sha256,artifact_count,wall_ms" > "$RUNS_CSV"
printf 'block\tposition\tcell\tprofile\tvariant\torphans\tsha256\tartifacts\n' > "$WORKDIR/checks.tsv"

executed=0
binary="$CODE_REPO/build/M735-current/src/retractor/xretractor"
# Plan z deskryptora 9: procesy potomne dziedziczą stdin i czytałyby plik planu.
while IFS=$'\t' read -r _ block position case profile variant <&9; do
  arm="M735-$variant-$profile"
  [ -x "$CODE_REPO/build/$arm/src/retractor/xretractor" ] || die "brak binarki $arm"
  ln -sfn "$arm" "$CODE_REPO/build/M735-current"
  if [ "$BEZ_RT" = 0 ]; then
    getcap "$(readlink -f "$binary")" | grep -q "cap_ipc_lock,cap_sys_nice=ep\|cap_sys_nice,cap_ipc_lock=ep" ||
      die "$arm nie ma uprawnień RT"
  fi
  SAMPLES="${CELL_SLOTS[$case]}"
  stream="${CELL_STREAM[$case]}"
  scale_text="$GEN_SCALE" f_phi_hz=180
  [ "$case" != W8_Q08 ] || { scale_text=-; f_phi_hz=-; } # tempo z deklaracji źródła

  run_tag="b$(printf '%02d' "$block")_$(printf '%02d' "$position")_${case}_${profile}_${variant}"
  run_dir="$WORKDIR/runs/run"
  rm -rf "$run_dir"
  mkdir -p "$run_dir/temp"
  cp "$WORKLOADS/$case/query.rql" "$run_dir/query.rql"
  if [ -f "$WORKLOADS/$case/external_data.txt" ]; then
    while read -r relative; do
      [ -n "$relative" ] || continue
      cp "$CODE_REPO/$relative" "$run_dir/$(basename "$relative")"
    done < "$WORKLOADS/$case/external_data.txt"
  fi
  for extra in "$WORKLOADS/$case"/*.txt; do
    [ -f "$extra" ] || continue
    [ "$(basename "$extra")" = "external_data.txt" ] && continue
    cp "$extra" "$run_dir/"
  done
  cat > "$run_dir/study.toml" <<'EOF'
[scheduling]
rt_priority = 50
EOF

  run_timeout=$(( SAMPLES / 20 + 180 ))
  started_ms=$(date +%s%3N)
  (
    cd "$run_dir"
    RDB_BENCH_CSV="$run_dir/e1_probe.csv" \
    RDB_BENCH_PLAN=1 \
    RDB_BENCH_MATERIALIZE=1 \
      exec timeout --kill-after=10s "${run_timeout}s" taskset -c "$XR_CPU" \
      "$binary" query.rql -r -k -m "$SAMPLES" -t -g study.toml \
      >"$run_dir/xretractor.log" 2>&1 </dev/null
  ) &
  ENGINE_WRAPPER_PID=$!

  sleep 2
  kill -0 "$ENGINE_WRAPPER_PID" 2>/dev/null || {
    cat "$run_dir/xretractor.log" >&2 || true
    die "$run_tag: silnik zakończył się przed dołączeniem klienta"
  }
  engine_pid=$(pgrep -P "$ENGINE_WRAPPER_PID" -x xretractor | sed -n '1p')
  [ -n "$engine_pid" ] || die "$run_tag: nie znaleziono procesu silnika"
  if [ "$BEZ_RT" = 0 ]; then
    ps -eLo pid=,cls=,rtprio= | awk -v pid="$engine_pid" '$1 == pid && $2 == "FF" && $3 == 50 {f=1} END {exit !f}' ||
      die "$run_tag: silnik nie uruchomił wątku SCHED_FIFO 50"
  fi

  sample_process "$engine_pid" "$run_dir/process.txt" </dev/null &
  SAMPLER_PID=$!

  taskset -c "$BG_CPUS" xqry -s "$stream" -r >/dev/null 2>"$run_dir/xqry.err" </dev/null &
  CLIENT_PID=$!
  sleep 1
  # Klient nieobecny przy działającym silniku to awaria; klient nieobecny po zakończonym silniku to normalny
  # koniec krótkiego przebiegu, pod warunkiem kodu 0.
  if ! process_is_running "$CLIENT_PID"; then
    process_is_running "$ENGINE_WRAPPER_PID" && {
      cat "$run_dir/xqry.err" >&2 || true
      die "$run_tag: klient xqry zniknął, choć silnik nadal działa"
    }
    client_status=0
    wait "$CLIENT_PID" || client_status=$?
    CLIENT_PID=""
    [ "$client_status" -eq 0 ] || {
      cat "$run_dir/xqry.err" >&2 || true
      die "$run_tag: klient xqry zakończył się kodem $client_status"
    }
  fi

  exit_code=0
  wait "$ENGINE_WRAPPER_PID" || exit_code=$?
  ENGINE_WRAPPER_PID=""
  finished_ms=$(date +%s%3N)
  wait "$SAMPLER_PID" 2>/dev/null || true
  SAMPLER_PID=""
  if [ -n "$CLIENT_PID" ]; then
    finalize_required_process "$CLIENT_PID" "xqry" ||
      die "$run_tag: klient xqry zakończył się błędem lub nie został zatrzymany"
    CLIENT_PID=""
  fi
  [ "$exit_code" -eq 0 ] || {
    tail -20 "$run_dir/xretractor.log" >&2 || true
    die "$run_tag: silnik zakończył się kodem $exit_code"
  }
  validate_probe_csv "$run_dir/e1_probe.csv" "$SAMPLES" || die "$run_tag: nieprawidłowy plik sondy"

  python3 "$K6C/summarize_run.py" --run-dir "$run_dir" --case "$case" --profile "$variant-$profile" --rep "$block" \
    --scale "$scale_text" --f-phi-hz "$f_phi_hz" --stream-hz "${CELL_STREAM_HZ[$case]}" --samples "$SAMPLES" \
    --exit-code "$exit_code" --wall-ms "$((finished_ms - started_ms))" --append "$RUNS_CSV" ||
    die "$run_tag: podsumowanie nie powiodło się"
  checks=$(python3 "$HERE/run_checks.py" "$run_dir" "$variant") || die "$run_tag: kontrola wariantu"
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$block" "$position" "$case" "$profile" "$variant" "$checks" >> "$WORKDIR/checks.tsv"

  rm -rf "$run_dir/temp"
  mv "$run_dir" "$WORKDIR/runs/$run_tag"
  executed=$((executed + 1))
  log "[$executed/$TOTAL_RUNS] $run_tag"
done 9< "$PLAN_FILE"
[ "$executed" -eq "$TOTAL_RUNS" ] || die "wykonano $executed przebiegów z $TOTAL_RUNS"

terminate_process "$METRICS_PID" || true
METRICS_PID=""
rm -rf "$WORKLOADS"
mkdir -p "$(dirname "$RESULTS_DIR")"
rm -rf "$RESULTS_DIR.kopia" # ślad po zaniku zasilania w trakcie kopiowania
cp -r "$WORKDIR" "$RESULTS_DIR.kopia"
printf '%s/%s\n' "$executed" "$TOTAL_RUNS" > "$RESULTS_DIR.kopia/COMPLETE"
sync
mv "$RESULTS_DIR.kopia" "$RESULTS_DIR"
DONE=1
log "część K6c zakończona: $executed przebiegów"
