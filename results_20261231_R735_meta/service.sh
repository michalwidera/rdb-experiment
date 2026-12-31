#!/usr/bin/env bash
# Pomiar pod systemd na workerze: część K6c, część H9, archiwum. PC nie jest potrzebny do końca.
#
#   service.sh print     treść unitu
#   service.sh install   zapis unitu i włączenie na boot; niczego nie mierzy
#   service.sh run       wywołuje systemd
#
# Start następuje po restarcie workera, a między częściami usługa restartuje go sama, tak jak w kampaniach
# R735. Zanik zasilania obsługuje ta sama ścieżka: część H9 pomija przebiegi kompletne, część K6c biegnie od zera. Części są niezależne: błąd
# jednej zostaje w pliku HALT-<część> i nie zatrzymuje drugiej. Część z plikiem HALT nie rusza ponownie
# bez decyzji człowieka. Po obu częściach usługa pakuje wyniki i wyłącza się z bootu.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXPERIMENT_REPO="$(cd "$HERE/.." && pwd)"
REV=9732a1c769f3e3c559930411af033ddc638df623
export CODE_REPO="${CODE_REPO:-/home/michal/M735}"
OUT="${OUT:-/home/michal/scratch-M735}"
UNIT="${UNIT:-m735.service}"
UNIT_PATH="/etc/systemd/system/$UNIT"
SETTLE_SECONDS="${SETTLE_SECONDS:-60}"

log() { printf '%s %s\n' "$(date '+%F %T %Z')" "$*"; }
die() { log "BLAD: $*"; exit 2; }

unit_text() {
  cat <<UNIT
[Unit]
Description=M735: zapis .meta strumieni w pamieci a ceny K6c i H9
After=local-fs.target time-sync.target

[Service]
Type=simple
User=michal
WorkingDirectory=$HERE
Environment=PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=CODE_REPO=$CODE_REPO
Environment=OUT=$OUT
Environment=UNIT=$UNIT
Environment=SETTLE_SECONDS=$SETTLE_SECONDS
Environment=EXPERIMENT_SHA=$(git -C "$EXPERIMENT_REPO" rev-parse HEAD)
ExecStart=$HERE/service.sh run
Restart=no
TimeoutStopSec=120
StandardOutput=append:$OUT/chain.log
StandardError=append:$OUT/chain.log

[Install]
WantedBy=multi-user.target
UNIT
}

preflight() {
  [ "$(git -C "$EXPERIMENT_REPO" rev-parse HEAD)" = "$EXPERIMENT_SHA" ] || die "rewizja eksperymentu inna niż przy instalacji"
  [ -z "$(git -C "$EXPERIMENT_REPO" status --short)" ] || die "drzewo eksperymentu nie jest czyste"
  [ "$(git -C "$CODE_REPO" rev-parse HEAD)" = "$REV" ] || die "silnik nie stoi na $REV"
  [ -z "$(git -C "$CODE_REPO" status --short)" ] || die "drzewo silnika nie jest czyste"
  local name sum file count=0
  while IFS=$'\t' read -r name sum; do
    [ "$name" != variant ] || continue
    file="$CODE_REPO/build/M735-$name/src/retractor/xretractor"
    [ "$name" != CLIENT ] || file="$CODE_REPO/build/M735-client/xqry"
    [ "$(sha256sum "$file" | cut -d' ' -f1)" = "$sum" ] || die "$name: suma inna niż w ANEKS-1"
    count=$((count + 1))
  done <"$HERE/ANEKS-1_binaria.tsv"
  [ "$count" -eq 9 ] || die "ANEKS-1: $count programów, oczekiwano 9"
  [ "$(uname -r)" = "$(sed -n 's/^kernel\t//p' "$HERE/ANEKS-2_srodowisko.tsv")" ] || die "inne jądro niż w ANEKS-2"
  grep -qw 'isolcpus=3' /proc/cmdline || die "rdzeń 3 nie jest izolowany"
  ! systemctl is-enabled apt-daily.timer apt-daily-upgrade.timer 2>/dev/null | grep -qx enabled || die "włączone aktualizacje systemu"
  ! pgrep -x xretractor >/dev/null || die "silnik już działa"
}

state() {
  log "stan: $1; temperatura $(cat /sys/class/thermal/thermal_zone0/temp); $(vcgencmd get_throttled); load $(cat /proc/loadavg); uptime $(cut -d' ' -f1 /proc/uptime) s; wolne $(df --output=avail -BM / | tail -1)"
}

part() { # part <nazwa> <polecenie...>
  local name="$1" rc=0
  shift
  if [ -e "$OUT/$name/COMPLETE" ]; then
    log "część $name jest już kompletna"
    return
  fi
  if [ -e "$OUT/HALT-$name" ]; then
    log "część $name zatrzymana wcześniej: $(cat "$OUT/HALT-$name")"
    return
  fi
  log "START części $name"
  state "przed $name"
  "$@" >>"$OUT/$name.log" 2>&1 || rc=$?
  state "po $name"
  if [ "$rc" -ne 0 ] || [ ! -e "$OUT/$name/COMPLETE" ]; then
    printf 'rc=%s %s\n' "$rc" "$(date '+%F %T %Z')" >"$OUT/HALT-$name"
    log "HALT części $name, rc=$rc: $(tail -1 "$OUT/$name.log")"
    return
  fi
  log "KONIEC części $name: $(cat "$OUT/$name/COMPLETE")"
}

run() {
  if [ -e "$OUT/DONE" ]; then
    log "pomiar już zakończony"
    exit 0
  fi
  log "start usługi; odczekanie $SETTLE_SECONDS s po boocie"
  sleep "$SETTLE_SECONDS"
  sudo -n sh -c 'for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo performance >"$f"; done' || die "governor"
  preflight
  if [ ! -e "$OUT/k6c/COMPLETE" ] && [ ! -e "$OUT/HALT-k6c" ]; then
    part k6c "$HERE/run_k6c_part.sh" "$OUT/k6c"
    log "restart workera przed częścią h9 (REQUIREMENTS R8); usługa wstanie sama"
    sync
    sudo -n systemctl --no-block reboot
    exit 0
  fi
  part h9 "$HERE/run_h9_part.py" --out "$OUT/h9" --code-repo "$CODE_REPO"
  # Archiwum powstaje obok katalogu: tar, który pisze do pakowanego katalogu, kończy się kodem 1. Bez kopii
  # danych wejściowych, bo te same pliki dostaje każdy przebieg części K6c, a z nimi archiwum miałoby ok. 101 MB.
  tar -C "$OUT" --exclude='temp' --exclude='r735_meta_runs.*' --exclude='chain.log' \
    --exclude='[ab].txt' --exclude='w[ab].txt' --exclude='rec205' --exclude='bp_coef.txt' --exclude='d_coef.txt' \
    -czf "$OUT.tar.gz" .
  mv "$OUT.tar.gz" "$OUT/r735_meta_runs.tar.gz"
  (cd "$OUT" && sha256sum r735_meta_runs.tar.gz >r735_meta_runs.sha256)
  sync
  log "archiwum: $(cat "$OUT/r735_meta_runs.sha256")"
  touch "$OUT/DONE"
  sudo -n systemctl disable "$UNIT" >/dev/null 2>&1 || log "OSTRZEZENIE: $UNIT nadal włączony na boot"
  log "DONE"
}

case "${1:-}" in
  print) unit_text ;;
  install)
    [ ! -e "$UNIT_PATH" ] || die "$UNIT_PATH już istnieje"
    [ ! -e "$OUT" ] || die "$OUT już istnieje"
    mkdir -p "$OUT"
    unit_text | sudo -n tee "$UNIT_PATH" >/dev/null
    sudo -n systemctl daemon-reload
    sudo -n systemctl enable "$UNIT" >/dev/null 2>&1
    [ "$(systemctl is-enabled "$UNIT" || true)" = enabled ] || die "$UNIT nie jest włączony"
    log "OK: $UNIT_PATH, sha256 $(sha256sum "$UNIT_PATH" | cut -d' ' -f1)"
    ;;
  run) run ;;
  *) echo "użycie: $(basename "$0") {print|install|run}" >&2; exit 2 ;;
esac
