# R735 K18f - exactness/replay

Ta część pomiaru używa RetractorDB z gałęzi `master`, commit `6d2fabdd43894f4a67e7e42e660a912016586b82`. Zakres i reguły porównania są takie jak w `results_20260728_K18/exactness/README.md`.

Harness `../run.sh` używa planów po migracji S1/S2 z `../config/` (sumy i dowód w `../config/migration.tsv`) i zapisuje do tego katalogu surowe logi, identyfikator binarki, `configuration.sha256`, porównania i migawki stanu.
