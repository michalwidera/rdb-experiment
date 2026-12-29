# R735 - produkty artykułu na silniku 0.1.18

Dowód przeniesienia w ramach retractordb #735. Pin silnika w artefakcie przechodzi z `c4e3eddfb434d0709169d8d573889f45cae7d655` (0.1.15, `rdb-artifact/MANIFEST.md` od 2026-12-23) na R = `6d2fabdd43894f4a67e7e42e660a912016586b82` (`master`, 0.1.18). Ten katalog sprawdza produkty bez czasu: plany, przebiegi, kampanie K24e i K24f, most G3, `fig:qrs`, przykłady, dowody Lean i zgodność z dokumentacją. Czas mierzą na tej samej rewizji trzy osobne katalogi: `results_20261229_R735_K18f` (360 Hz), `results_20261229_R735_K6c` i `results_20261229_R735_H9`. Żaden wcześniejszy wynik nie jest poprawiany: każdy zostaje wynikiem swojej rewizji. Wzór: `results_20261128_R651/`.

## Co zmienia silnik

Między pinem a R jest 38 commitów bez scaleń i 210 plików, w tym 81 w `src/`. `examples/`, `math_proofs/` i `test/proof_manifest.tsv` są bez zmian. W produktach artykułu mają być widoczne tylko dwie zmiany:

- **#711:** strumień w pamięci nie zostawia na dysku indeksu NULL. Znika plik `.meta`, obok którego nie było pliku danych.
- **#280:** przy równym interwale o kolejności węzłów planu rozstrzyga nazwa. Zmienia się kolejność węzłów w wydruku `-c`, a czasem nazwa substratu: `(A>2)#(B>1)` i `(A#B)>3` to ten sam strumień i silnik może nazwać go od jednej albo od drugiej postaci.

Pozostałe zmiany nie powinny zostawić śladu: wyjście `xqry` i `xtrdb` (#707), odmowa planu piszącego do cudzego pliku (#708), limit czasu muteksu kolejek IPC (#410, #732), rekordy z procesu gospodarza za wyłączoną opcją (#718) oraz Boost 1.92.0 i magic_enum 0.10.0. Ślad którejkolwiek z nich jest rozbieżnością.

## Binarki

Zbudowane 2026-12-29 przed zapisaniem kryteriów, z czystego drzewa `retractordb` na R (`git status` pusty i `HEAD` = R przed budową i po niej), w nowych katalogach, z flagami `production_cmake_args` z `scripts/buildrdb/builds.sh`; przy all-off pięć przełączników `RDB_OPT_*=OFF`. GCC 15.2.0, x86_64.

| Wariant | Katalog | SHA-256 `xretractor` | SHA-256 `xqry` |
|---|---|---|---|
| R, all-on | `build/R735-Release` | `7ab34686379060cb51304b702916b6748be1a533143e821d385ca436d0c9314f` | `a378a3d074a30464bfbfe1fc67b5ecd41c3385e601857f682c448023294f3be6` |
| R, all-off | `build/R735-Ablation-alloff` | `74792ff6badafa17f235a295fdbe85a70c952df4ab3f5698d4659b29bb23a859` | `a378a3d074a30464bfbfe1fc67b5ecd41c3385e601857f682c448023294f3be6` |
| pin | paczka `rdb-c4e3eddfb434-h9-DEFAULT-linux-x86_64.tar.gz` z `rdb-binaries`, SHA-256 `d95c0ac6409146759515db5da86bf7fcc99b5e0a0554cc85004537987ab0367d` jak w `MANIFEST.md` §7 | `da73396cd6f139218c201e3e6d49e5eb2ccfaa304e1c879d0ff5179b4500e54e` | z tej samej paczki |

## Narzędzia

| Narzędzie | SHA-256 |
|---|---|
| `paper-arXiv/measurment-tool/check_backward_corpus_compatibility.sh` (`paper-arXiv` `86d90ddca2144d01afbd6091e42cff68fdadadd1`) | `116f81e4c511038a17a7c525b29dd556abc3b4819c9d9ca7e9e7fea8aad53347` |
| `paper-arXiv/measurment-tool/migrate_corpus.py` | `07789c413297a0c98a7309310f6c4c20494f18880feebfb6d0e9b2c6a455052f` |
| `paper-arXiv/measurment-tool/check_backward_corpus_compatibility.accepted` | `c63031175a6a58d3f178c4c7bf3fb065a9a377d3c4a65327d9424d75826c7e25` |
| `results_20261111_R618/tools/examples_census.sh`, bez zmian | `c0c99466c959d9097d9b67dcb9c1be1514fada90953f7ecc15db4951e07bc998` |
| [`tools/roznice.py`](tools/roznice.py), nowe | `04d3243175209236d4b3db1b7041b0f6e6c6f7c90e73f497d0ee51fea047bafd` |

Korpus pochodzi z pinu artefaktu `rdb-experiment` `d7cfb28fddf534406b9ab5ff0a723cfe081eb3b7`.

`roznice.py` czyta dowody kontroli zgodności i przypisuje każdej różnicy jedną z dwóch przyczyn powyżej albo `INNE`. Nazwę substratu zastępuje jego definicją, rekurencyjnie, więc plan wskazujący na niewłaściwy strumień jest `INNE`, a nie „inną nazwą”. `--self-test` ma 14 kontroli, w tym złe wskazanie, zmieniony interwał, brakujące dane i zmienioną treść.

Plik akceptacji nie jest odnawiany przed przebiegiem, bo odcisk zależy od pinu; odnawia go przesunięcie pinu. Skrypt kontroli zakończy się więc werdyktem `ROZBIEZNOSC` i kodem 1. O kryterium 3 rozstrzyga `roznice.py`.

## Co było wiadomo przed zapisaniem kryteriów

Kryteria 1-4 nie są ślepe. Te same kontrole przeszły rano 2026-12-29 na `7d124e7da6305126e252c6426b39d3ffba3f3b76`, który różni się od R tylko plikami `VERSION` i `CMakeLists.txt`. Wynik próby: K24e, K24f, G3 i `fig:qrs` bez różnic; 388 różnic w pozostałych grupach (301 z 724 planów, 53 z 67 przebiegów, 34 z 48 drzew artefaktów), wszystkie z dwóch przyczyn powyżej; 27 z 27 przykładów identycznych. Przebieg na R ma to potwierdzić na binarkach z tabeli. Kryteria 5 i 6 nie biegły jeszcze na R; pliki dowodów są te same co na pinie, sprawdzonym w #702.

## Kryteria - zapisane przed przebiegami na R

Wynik jest **POTWIERDZONY**, gdy wszystkie warunki zachodzą jednocześnie:

1. **K24e, oba ziarna.** CSV silnika R bajt w bajt równy `raw/campaign_seed20260818.csv` i `raw/campaign_seed20260820.csv` (`results_20260818_K24e/`).
2. **K24f, oba ziarna.** CSV silnika R bajt w bajt równy `raw/h10_20260912.csv` i `raw/h10_20260913.csv` (`results_20260912_K24f/`).
3. **Zgodność wsteczna.** `check_backward_corpus_compatibility.sh` z silnikiem R wobec paczki pinu, siedem grup, tryb domyślny, nowy katalog roboczy. Grupy `g3` i `ecg` bez różnic. Żaden plan przyjmowany na pinie nie jest odrzucany na R. Wszystkie kody wyjścia w `runs` równe. Replay K18: 67 plików równych między pinem a R i między dwoma przebiegami R. `roznice.py` kończy się kodem 0, czyli każda różnica w `plans`, `runs` i `artifacts` ma jedną z dwóch przyczyn. Opisowo: liczby różnic; oczekiwane te same co w próbie.
4. **Przykłady.** Każdy z 27 plików `.rql` z `examples/` kompiluje się binarką all-on i all-off w obu trybach (`-c -m -q` i `-c -q`, kod 0), a stdout jest bajtowo identyczny ON/OFF. Trzy kontrole pozytywne z `test/IntegrationTest` dają różne zwykłe listingi ON/OFF.
5. **Tryb dowodowy.** Świeży katalog z `rdb-artifact/bin/checkout.sh`; w kopii skryptu zmienione są tylko `ENGINE_SNAPSHOT` = R i `DOCS_EN_SNAPSHOT` = `6b68608459c33f9a0046f619326b01f59a274fe2`. `install-lean.sh --no-upgrade-check`, potem `./render.sh` drukuje `AKSJOMATY: OK` i kończy się `DOWODY: OK`, bez ostrzeżeń i `sorry`. `proof_drift` i `ut_proofOracle` zielone, `test/proof_manifest.tsv` bez niepokrytych twierdzeń, każdy wiersz TEST wskazuje test zaliczony, `lean-toolchain` = `leanprover/lean4:v4.37.0`. Opisowo: liczby twierdzeń, oczekiwane jak na pinie (376 w wierszu `AKSJOMATY: OK`, 269 w manifeście).
6. **Dokumentacja.** W tym samym katalogu `doc_drift_scalar_functions` jest zielony przeciw `documentation-rdb` `6b68608459c33f9a0046f619326b01f59a274fe2` i `dokumentacja-rdb` `e7f47b8f7d9e1ace205a0c9966301137ee6f56f0`. Po wpisaniu numeru 0.1.18 do książek test biegnie jeszcze raz na rewizji, która zostanie pinem.

**Różnica z inną przyczyną zatrzymuje przesunięcie pinu** i idzie do człowieka z surowymi danymi. Przebieg nie jest powtarzany ani poprawiany po cichu, a narzędzia nie są zmieniane po starcie. Pin `c4e3eddf` zostaje, dopóki wynik nie jest potwierdzony.

## Stan

**POTWIERDZONY 2026-12-29: wszystkie sześć kryteriów zachodzi na R `6d2fabdd43894f4a67e7e42e660a912016586b82`.** Kryteria zapisał commit `e656db74252fb6d16ce850740714323659b100c4`, przed przebiegami. Żaden przebieg nie był powtarzany.

1. **K24e:** ziarno `20260818` 35 835 obserwacji, ziarno `20260820` 35 703, oba bajt w bajt jak zapisane CSV.
2. **K24f:** ziarno `20260912` 36 162 obserwacje, ziarno `20260913` 36 089, oba bajt w bajt jak zapisane CSV.
3. **Zgodność wsteczna:** `roznice.py` kończy się kodem 0, każda różnica ma jedną z dwóch zapowiedzianych przyczyn. Liczby są te same co w próbie. Skrypt kontroli zakończył się kodem 1, bo plik akceptacji nie był odnawiany; to też było zapowiedziane. Wyciągi: [`compat-summary.txt`](compat-summary.txt), [`roznice.txt`](roznice.txt).

   | Grupa | Pozycje | Równe | Różne | Przyczyny różnic |
   |---|---|---|---|---|
   | `plans` | 724 | 387 | 301 | 282 planów: sama kolejność węzłów; 19 planów: inna nazwa substratu (#280). Pozostałe 36 planów odrzucają oba silniki |
   | `runs` | 67 | 14 | 53 | 160 plików `.meta` strumieni w pamięci (#711), 5 plików pod inną nazwą substratu (#280); 3940 plików równych; kody wyjścia równe w 67 z 67 |
   | `artifacts` | 48 | 14 | 34 | 118 plików `.meta` strumieni w pamięci (#711); 3075 plików równych |
   | `g3` | 13 | 13 | 0 | |
   | `ecg` | 1 | 1 | 0 | trzy kanały po 400 próbek, bez NULL, piki MLII `x=122,365` |

   Replay K18: 67 plików równych między pinem a R i między dwoma przebiegami R.
4. **Przykłady:** 27 z 27 programów kompiluje się all-on i all-off w obu trybach, stdout bajtowo identyczny ON/OFF; trzy kontrole pozytywne dają różne listingi. Opisowo, wobec pinu: 24 programy mają ten sam wydruk w obu trybach, a trzy (`candlestick`, `rec205-offload`, `issue-multiple-read-form-one-file`) różnią się tylko kolejnością węzłów (#280). Dowody: [`examples/`](examples/).
5. **Tryb dowodowy:** `./render.sh` w świeżym katalogu drukuje `AKSJOMATY: OK` (376 twierdzeń) i kończy się `DOWODY: OK`, bez ostrzeżeń i `sorry`. `test/proof_manifest.tsv`: 269 twierdzeń, 142 TEST, 127 poza zakresem, 0 niepokrytych; wiersze TEST wskazują 77 testów, wszystkie wśród 80 zaliczonych testów `ut_proofOracle`. Lean v4.37.0. Dowód: [`proofs/summary.txt`](proofs/summary.txt).
6. **Dokumentacja:** `doc_drift_scalar_functions` `ZGODNY`, 21 funkcji w dwóch dokumentacjach. Dowód: [`docs/summary.txt`](docs/summary.txt).

Przy przesunięciu pinu zostają dwie rzeczy z tego katalogu: powtórka kryterium 6 na rewizji książek z numerem 0.1.18 i odnowienie pliku akceptacji.
