# R766 K18g - exactness/replay

Ta część pomiaru używa RetractorDB z gałęzi `master`, commit `803599b27377e04c0ff7848330a44ca996a6cc04`. Zakres i reguły porównania są takie jak w `results_20260728_K18/exactness/README.md`.

Harness `../run.sh` używa planów po migracji S1/S2 z `../config/` (sumy i dowód w `../config/migration.tsv`) i zapisuje do tego katalogu surowe logi, identyfikator binarki, `configuration.sha256`, porównania i migawki stanu.
