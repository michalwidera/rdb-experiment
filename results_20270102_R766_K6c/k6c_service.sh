#!/usr/bin/env bash
# Lancuch R766 K6c po stronie workera pod systemd: kalibracja, Tier A i siedem badan Tier B.
#
#   k6c_service.sh print     tresc unitu (jedyne zrodlo; host moze ja porownac z plikiem workera)
#   k6c_service.sh install   zapis unitu i wlaczenie na boot; niczego nie mierzy
#   k6c_service.sh run       jeden krok (wywoluje systemd), potem restart workera
#
# Wzorzec: results_20270102_R766_H9/{run_matrix_chain,install_worker_service}.sh. Jedno `run`
# wykonuje DOKLADNIE JEDEN krok: pierwszy, ktorego wyniku nie ma na wypchnietej galezi. Harness
# (worker/run_k6_step.sh, worker/run_ablation_study.sh) wypycha wynik dopiero po pelnym sukcesie,
# wiec obecnosc pliku na origin jest znacznikiem zamkniecia kroku. Krok przerwany zanikiem
# zasilania nie zostawia wyniku i po starcie maszyny biegnie od zera; kazdy START jest w chain.log.
# Blad konczy lancuch plikiem HALT, ktory blokuje nastepne wejscia do decyzji czlowieka.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SELF="$HERE/$(basename "${BASH_SOURCE[0]}")"
EXP_REPO="$(cd "$HERE/.." && pwd)"
RESULTS_ROOT="$(basename "$HERE")"

BRANCH="experiment/20270102_R766"
CODE_COMMIT="803599b27377e04c0ff7848330a44ca996a6cc04"
CODE_REPO="${CODE_REPO:-/home/michal/R766}"
CONTROL="${CONTROL:-/home/michal/scratch-R766/k6c}"
UNIT="${UNIT:-r766-k6c.service}"
UNIT_PATH="${UNIT_PATH:-/etc/systemd/system/$UNIT}"
SUDO="${SUDO:-sudo -n}"
SETTLE_SECONDS="${SETTLE_SECONDS:-60}"
FETCH_TRIES="${FETCH_TRIES:-30}"
REPS=15
STEPS=(calibrate tier-a 1:W2 2:W3 3:W4 4:W5 5:W7 6:W8 7:W9)

log() { printf '%s %s\n' "$(date '+%F %T %Z')" "$*"; }

unit_text() {
  cat <<UNIT
[Unit]
Description=R766 K6c: kalibracja, Tier A i Tier B (jeden krok na uruchomienie)
Documentation=file://$HERE/README.md
Wants=network-online.target
After=local-fs.target network-online.target time-sync.target

[Service]
Type=simple
User=michal
WorkingDirectory=$HERE
Environment=PATH=/home/michal/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
Environment=CODE_REPO=$CODE_REPO
Environment=CONTROL=$CONTROL
Environment=UNIT=$UNIT
Environment=SETTLE_SECONDS=$SETTLE_SECONDS
ExecStart=$SELF run
Restart=no
TimeoutStopSec=120
StandardOutput=append:$CONTROL/chain.log
StandardError=append:$CONTROL/chain.log

[Install]
WantedBy=multi-user.target
UNIT
}

install_unit() {
  mkdir -p "$CONTROL"
  # Odmowa cichego nadpisania: powtorna instalacja jest dozwolona tylko dla identycznego pliku.
  if [[ -e "$UNIT_PATH" ]] && ! diff -u "$UNIT_PATH" <(unit_text) >&2; then
    echo "BLAD: $UNIT_PATH istnieje i rozni sie od generowanego" >&2
    exit 2
  fi
  unit_text | $SUDO tee "$UNIT_PATH" >/dev/null
  $SUDO systemctl daemon-reload
  $SUDO systemctl enable "$UNIT" >/dev/null 2>&1
  [[ "$(systemctl is-enabled "$UNIT" 2>&1 || true)" == enabled ]] ||
    { echo "BLAD: $UNIT nie jest enabled" >&2; exit 2; }
  printf 'OK: %s zainstalowany i wlaczony na boot, sha256 %s\n' \
    "$UNIT_PATH" "$(sha256sum "$UNIT_PATH" | awk '{print $1}')"
}

step=""

halt() {
  printf 'reason\t%s\nstep\t%s\nrc\t%s\nepoch\t%s\n' "$1" "$step" "$2" "$(date +%s)" >"$CONTROL/HALT"
  log "HALT: $1 (krok=${step:-brak} rc=$2); lancuch zatrzymany do decyzji czlowieka"
  exit "$2"
}

result_path() {
  case "$1" in
    calibrate) echo "$RESULTS_ROOT/results/rate.json" ;;
    tier-a) echo "$RESULTS_ROOT/results/compile_runs.csv" ;;
    *) printf '%s/ablation/study_%02d_%s/runs.csv\n' "$RESULTS_ROOT" "${1%%:*}" "${1##*:}" ;;
  esac
}

step_done() { git -C "$EXP_REPO" cat-file -e "origin/$BRANCH:$(result_path "$1")" 2>/dev/null; }

fetch_branch() {
  local try
  for ((try = 1; try <= FETCH_TRIES; try++)); do
    git -C "$EXP_REPO" fetch -q origin "+refs/heads/$BRANCH:refs/remotes/origin/$BRANCH" && return 0
    log "fetch $try/$FETCH_TRIES nieudany; ponawiam za 10 s"
    sleep 10
  done
  return 1
}

finish_chain() {
  log "K6C_COMPLETE: ${#STEPS[@]}/${#STEPS[@]} krokow na origin/$BRANCH"
  date '+%F %T %Z' >"$CONTROL/K6C_COMPLETE"
  $SUDO systemctl disable "$UNIT" >/dev/null 2>&1 || log "OSTRZEZENIE: nie udalo sie wylaczyc $UNIT"
  exit 0
}

next_step() {
  local candidate
  for candidate in "${STEPS[@]}"; do
    step_done "$candidate" || { echo "$candidate"; return; }
  done
}

run_step() {
  mkdir -p "$CONTROL"
  if [[ -e "$CONTROL/HALT" ]]; then
    log "zastany HALT - lancuch nie rusza bez decyzji czlowieka"
    cat "$CONTROL/HALT"
    exit 2
  fi
  log "start lancucha; odczekanie $SETTLE_SECONDS s po boocie"
  sleep "$SETTLE_SECONDS"
  fetch_branch || halt brak_sieci 2

  step="$(next_step)"
  [[ -n "$step" ]] || finish_chain

  # Harness sprawdza znacznik dopiero PO pomiarze, a binarek kroku nie porownuje z niczym;
  # obie kontrole musza zapasc, zanim krok cokolwiek zmierzy.
  git -C "$EXP_REPO" log -1 --pretty=%B "origin/$BRANCH" | grep -qxF "Experiment-Branch: $BRANCH" ||
    halt brak_znacznika_commita 2
  sha256sum --quiet --check "$HERE/worker_binaries.sha256" || halt binarki_inne_niz_zapisane 2
  if systemctl is-enabled apt-daily.timer apt-daily-upgrade.timer 2>/dev/null | grep -qx enabled; then
    halt wlaczone_aktualizacje_systemu 2
  fi

  log "START: krok $step"
  local rc=0
  local common=(--code-repo "$CODE_REPO" --code-commit "$CODE_COMMIT"
    --experiment-branch "$BRANCH" --results-root "$RESULTS_ROOT" --reps "$REPS")
  case "$step" in
    calibrate|tier-a) "$EXP_REPO/worker/run_k6_step.sh" "${common[@]}" --step "$step" || rc=$? ;;
    *) "$EXP_REPO/worker/run_ablation_study.sh" "${common[@]}" \
        --study-id "${step%%:*}" --family "${step##*:}" || rc=$? ;;
  esac
  (( rc == 0 )) || halt blad_kroku "$rc"
  fetch_branch || halt brak_sieci 2
  step_done "$step" || halt krok_bez_wyniku_na_origin 2
  log "KONIEC: krok $step rc=0, wynik na origin"

  step="$(next_step)"
  [[ -n "$step" ]] || finish_chain
  log "restart workera przed krokiem $step; usluga wstanie sama z bootu"
  sync
  $SUDO systemctl --no-block reboot || halt restart_odrzucony 2
}

case "${1:-}" in
  print) unit_text ;;
  install) install_unit ;;
  run) run_step ;;
  *) echo "uzycie: $(basename "$0") {print|install|run}" >&2; exit 2 ;;
esac
