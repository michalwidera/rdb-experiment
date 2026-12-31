#!/usr/bin/env bash
# ANEKS-2: środowisko workera w chwili zapisania binarek. service.sh porównuje z nim jądro przed startem.
set -euo pipefail
row() { printf '%s\t%s\n' "$1" "$2"; }
row key value
row engine_sha "$(git -C "$HOME/M735" rev-parse HEAD)"
row kernel "$(uname -r)"
row kernel_build "$(uname -v)"
row cpu_pinning "$(tr ' ' '\n' </proc/cmdline | grep -E '^(isolcpus|nohz_full|rcu_nocbs)=' | paste -sd ' ' -)"
row arch "$(uname -m)"
row model "$(tr -d '\0' </proc/device-tree/model)"
row os "$(. /etc/os-release && echo "$PRETTY_NAME")"
row gcc "$(gcc-14 --version | head -1)"
row boost "$(sed -n 's/.*set(Boost_VERSION_STRING "\([0-9.]*\)").*/\1/p' "$HOME"/R735/build/Conan-K6-Profiles/build/Release/generators/BoostConfig.cmake | head -1)"
row python "$(python3 --version)"
row home_filesystem "$(findmnt -n -o SOURCE,FSTYPE --target "$HOME" | tr -s ' ')"
row apt_timers "$(systemctl is-enabled apt-daily.timer apt-daily-upgrade.timer | paste -sd ' ' - || true)"
row mem_total_mb "$(awk '/MemTotal/{print int($2 / 1024)}' /proc/meminfo)"
