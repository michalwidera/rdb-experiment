#!/usr/bin/env bash
# Klient xqry z tej samej rewizji co osiem wariantów silnika (build_variants.sh). Aparatura K6c wymaga
# klienta i silnika z jednego commitu. Program trafia do osobnego katalogu; ~/.local/bin zostaje bez zmian.
# Opcja indeksu nie dotyczy klienta, więc jeden klient obsługuje oba warianty.
set -euo pipefail

REV=9732a1c769f3e3c559930411af033ddc638df623
CODE_REPO="${CODE_REPO:-$HOME/M735}"
JOBS="${JOBS:-4}"
LOGS="${LOGS:-$CODE_REPO.logs}"

die() { printf '%s BLAD: %s\n' "$(date '+%F %T')" "$*"; exit 1; }

[ "$(git -C "$CODE_REPO" rev-parse HEAD)" = "$REV" ] || die "silnik nie stoi na $REV"
[ -s "$CODE_REPO.variants.tsv" ] || die "brak ośmiu wariantów silnika"
cmake --build "$CODE_REPO/build/M735-work" --target xqry --parallel "$JOBS" >"$LOGS/build-client.log" 2>&1 || die "budowa klienta"
mkdir -p "$CODE_REPO/build/M735-client"
cp "$CODE_REPO/build/M735-work/src/qry/xqry" "$CODE_REPO/build/M735-client/xqry"
commit=$("$CODE_REPO/build/M735-client/xqry" --help 2>&1 | sed -n 's/.*Branch: [^:]*:\([0-9a-f]\{7,\}\).*/\1/p' | head -1)
[ -n "$commit" ] || die "klient nie podaje rewizji"
case "$REV" in "$commit"*) ;; *) die "klient pochodzi z $commit" ;; esac
[ -z "$(git -C "$CODE_REPO" status --short)" ] || die "budowa zabrudziła drzewo silnika"
printf 'variant\tsha256\nCLIENT\t%s\n' "$(sha256sum "$CODE_REPO/build/M735-client/xqry" | cut -d' ' -f1)" >"$CODE_REPO.client.tsv"
cat "$CODE_REPO.client.tsv"
printf '%s KLIENT GOTOWY\n' "$(date '+%F %T')"
