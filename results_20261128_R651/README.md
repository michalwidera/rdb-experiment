# R651 - produkty artykułu na rewizji silnika z dowodem Θ i ~Θ nad każdym wejściem i Lean v4.36.0

Kampania potwierdzająca w ramach retractordb #651, etap 1 planu przesunięcia pinu (komentarz z planem w #651, decyzje D1-D3 z 2026-11-28): przepięcie silnika artefaktu z `7e5659f4c070b39f1c1a711217fb98548ca60cf4` (pin z `rdb-artifact/MANIFEST.md` od 2026-11-24, R648) na R = `a11f1a1ddeb3f6e3ec1e0ba5d577145ed99a1d8d` (`master` = `dev/muro`, scalenie #655). Kotwica czasowa nie jest mierzona na nowo (D2): K18e z R648 przenosi się na R, bo kod, który mierzy, jest w delcie bez zmian (niżej). Ten katalog nie poprawia K24e, K24f, R618, R631 ani R648 i nie zastępuje ich liczb: każda zostaje wynikiem swojej rewizji.

## Dlaczego pomiar, a nie wymiana SHA

Powód przesunięcia: na `7e5659f4` model Lean obejmuje reguły początku i ogona Θ i ~Θ tylko przy hipotezie interwałów przeplotu. #651 (`992e6a7d`) wyprowadza tę hipotezę z reguły interwału kompilatora (`dehash_interval_inverse`, `theta_ratio_compiler`, `theta_leastTail_compiler`, `ntheta_leastTail_compiler`, `thetaStartupLatencyCpp_exact_compiler`, `nthetaStartupLatencyCpp_exact_mod_compiler`) i dodaje testy `ProofOracle` z planami RQL nad wejściem niebędącym przeplotem. `983f0964` przenosi `math_proofs/` z Lean, Mathlib i Verso v4.33.0 na v4.36.0 i `Profs/` na system modułów Lean, bez zmiany treści twierdzeń.

Przesunięcie przesuwa cały silnik: między `7e5659f4` a R jest 10 commitów i 70 plików, w tym 2 w `src/`:

- `src/retractor/lib/executorsm.hpp`: tylko komentarz wymagań (zakres testów bez `it_slot_schedule-vg-run`);
- `src/rdb/xtrdbTypes.hpp` (`89478dec`): pola `Colors` domyślnie `""` zamiast pustego `string_view` - usuwa zachowanie niezdefiniowane w `xtrdb` z `noprompt`, które UBSan przerywał.

`executor_rt.cpp`, `executorsm*.cpp`, `compiler.cpp`, `SOperations.hpp` i `dataModel.cpp` bez zmian; `VERSION` bez zmian (0.1.14); `examples/` bez zmian. Oczekiwanie: plany i przebiegi korpusu bajtowo równe. Suchy przebieg `rdb-artifact/bin/move_pin.sh` (#651 etap 0, 2026-11-28): 0 problemów, w delcie brak pliku tekstowego >= 1,2 MB i brak dodanej linii pasującej do terminów anonimizacji.

## Binarki (przed tą predeklaracją)

Czyste drzewo `retractordb` na R (`git status --porcelain --untracked-files=all` pusty przed i po budowie, `HEAD` = R), nowe katalogi budowy, Conan (`-of build/Conan-R651-<wariant>`) i CMake jak `scripts/buildrdb.sh release` (konfiguracja `production_cmake_args`, przy all-off pięć przełączników `RDB_OPT_*=OFF`), zmienne wstrzykujące flagi usunięte ze środowiska, cele `xretractor`, `xqry`, `xtrdb`. Obie binarki zbudowane 2026-11-28 przed tą predeklaracją:

| Wariant | Katalog | `--build-info` | SHA-256 `xretractor` | SHA-256 `xqry` |
|---|---|---|---|---|
| all-on | `build/R651-Release` | 5 × `RDB_OPT_*=ON`, `RDB_BENCH_PROBE=OFF` | `1692fd9751c456f62293a0eec715da9766d1b992c91dd0daec19378bc01e8c54` | `d9df1b890e0cf2f9d1be94c3a594bc9159e23c1493068733d2e177639160efaa` |
| all-off | `build/R651-Ablation-alloff` | 5 × `RDB_OPT_*=OFF`, `RDB_BENCH_PROBE=OFF` | `f530d6ea5c1bd9949689e71346a45b0dcb2ffbcb1e1b59e184d0d787eecb476b` | `208e8b902be5d0adb986c29be86c5d04509bf232f9baae0840b854f8a3345fe3` |

Odniesienie: czysta binarka pinu `7e5659f4` z R648, `retractordb/build/R648-Release/src/retractor/xretractor`, SHA-256 `beab738586af50960a2a5f102e47f8007eb52a9a09e6005db6f964de7169ed93` (tabela binarek `results_20261124_R648/README.md`, wariant all-on, sprawdzona 2026-11-28), przekazana skryptowi jawnie przez `--ref`. Binarka all-off odniesienia dla kryterium 4 (opisowo): `build/R648-Ablation-alloff`, `5eb519c54c48e85d3576296f73a0a52f010d8a4740a20953d8367202f294816a`. Korpus: `rdb-experiment` na pinie artefaktu `0517298e5c3e8dca4156fa5c2901fe5c8661f895`.

Aparatura bez zmian wobec R648: `paper-arXiv/measurment-tool/check_backward_corpus_compatibility.sh` SHA-256 `1540b7127f11bcce85fe492472b1f7a52ddfa7ba61cbe77b2625b141d9de7834` (`paper-arXiv` `2da2d7c`, czysty), `migrate_corpus.py` SHA-256 `8be34ca79c2d8064ffa7f4439638f02e3f5667884484c3e7904f3a5a93285b28`, plik akceptacji `check_backward_corpus_compatibility.accepted` SHA-256 `e56d3ed315c5a369a7fe635f089f694b133acfde86c1164c668ac3f40b1479f4` (3 wpisy).

## Kryteria - zapisane przed przebiegami

Przebiegi biegną na hoście x86_64. Wynik jest **POTWIERDZONY**, gdy wszystkie warunki zachodzą jednocześnie:

1. **K24e, oba ziarna.** Grupa `k24e` kontroli zgodności, silnik all-on R: CSV bajt w bajt równy zapisanemu `raw/campaign_seed20260818.csv` i `raw/campaign_seed20260820.csv` (`results_20260818_K24e/`).
2. **K24f, oba ziarna.** Grupa `k24f`, ziarna `20260912` i `20260913`, silnik all-on R: CSV bajt w bajt równy `raw/h10_20260912.csv` i `raw/h10_20260913.csv` (`results_20260912_K24f/`).
3. **Pozostałe grupy kontroli zgodności wstecznej.** `check_backward_corpus_compatibility.sh` z silnikiem pod testem all-on R wobec binarki pinu `7e5659f4` (`--ref` jak wyżej), wszystkie siedem grup (`plans`, `runs`, `artifacts`, `g3`, `k24e`, `k24f`, `ecg`), tryb domyślny (po migracji M1, S1, S2), nowy katalog roboczy `run/compat-20261128-a11f1a1d`: wynik `ZGODNY`, kod 0, zero niezaakceptowanych rozbieżności, plik akceptacji bez zmian; każda kopia `current/` zgodna albo zgodna modulo M1 (oczekiwane z R648: 170 + 54 = 224). Zero planów przyjmowanych na pinie, a odrzucanych na R. Liczba planów grupy `plans` nie jest kryterium; oczekiwana 715 = 712 z R648 + 3 plany, które pin korpusu `0517298` dodaje wobec `b3ca436` (`results_20261124_R648_K18e/config/exactness-*.rql`); inna liczba nie jest rozbieżnością, ale raport ją wyjaśnia.
4. **Przykłady.** Każdy plik `.rql` z `examples/` w drzewie R (27 programów, bez zmian wobec `7e5659f4`) kompiluje się binarką all-on i all-off z własnego katalogu (`-c -m -q <plik>` i `-c -q <plik>`, kod 0); stdout obu trybów jest bajtowo identyczny ON/OFF dla każdego programu. Kontrola trafności porównania: trzy kontrole pozytywne z #612 (`test/IntegrationTest/issue167_dedup_positive/query.rql`, `issue202_hash_shift_factorization/matched.rql`, `select_cse_commutative_add/query.rql`) dają różne zwykłe listingi (`-c -q`) ON/OFF. Narzędzie: `results_20261111_R618/tools/examples_census.sh` bez zmian. Opisowo, poza kryterium: porównanie sum zrzutów z R648.
5. **Tryb dowodowy.** Świeży katalog z `rdb-artifact/bin/checkout.sh` z pinem silnika R (`REPRODUCE.md` §6; w kopii skryptu jedyna zmiana `ENGINE_SNAPSHOT`, czyli to, co zapisze `move_pin.sh --apply`): `install-lean.sh --no-upgrade-check` pobiera toolchain i cache Mathlib v4.36.0; w `math_proofs/` `./render.sh` drukuje `AKSJOMATY: OK` i kończy się `DOWODY: OK`, bez linii z `warning` / `sorry`; `proof_drift` i `ut_proofOracle` zielone (`ctest -LE valgrind` po zbudowaniu celu `test_proofOracle`); `test/proof_manifest.tsv` R: 0 niepokrytych, każdy wiersz TEST wskazuje test zaliczony; `lean-toolchain` = `leanprover/lean4:v4.36.0`. Opisowo: liczby manifestu (oczekiwane z #651: 242 twierdzenia, 126 TEST), liczba testów gtest `ut_proofOracle` (oczekiwana 75; na `7e5659f4`: 72), liczba twierdzeń w wierszu `AKSJOMATY: OK` (oczekiwana 316; na `7e5659f4`: 307) i zgodność opisu kroków `REPRODUCE.md` §6 z wyjściem `render.sh`.
6. **Dokumentacja.** `doc_drift_scalar_functions` i `proof_drift` na R przeciw `documentation-rdb` na rewizji z poprawką akapitu o rozplocie (D3; potomek `e3e142b`, SHA zapisany przy przebiegu, w delcie tylko ten akapit) - kopia `documentation-rdb` w katalogu z kryterium 5 przełączona na tę rewizję (`git checkout`, ta sama ścieżka, bez przekonfigurowania), wartość `RDB_DOCS_EN` sprawdzona w `CMakeCache.txt` i w poleceniu testu - zielone. Ta rewizja staje się pinem dokumentacji w artefakcie (etap 3).

**Każda rozbieżność zatrzymuje kampanię** i idzie do człowieka z surowymi danymi (`STOP.md`). Bez korekt po fakcie: przebieg nie jest powtarzany ani poprawiany po cichu, plik akceptacji, aparatura kampanii i skrypt kontroli nie są zmieniane po starcie. Czerwony wynik niczego nie psuje w artefakcie: pin `7e5659f4` zostaje, dopóki kampania nie jest potwierdzona.

Kryteria 1-3 rozstrzyga jeden przebieg kontroli zgodności; kryteria 4-6 mogą biec w osobnej sesji, z tymi samymi kryteriami, bez nowej predeklaracji. Kryterium 6 czeka na commit poprawki dokumentacji, który wymaga zgody człowieka na diff.

**Kotwica czasowa (D2, decyzja człowieka 2026-11-28): bez nowego pomiaru.** K18e (`results_20261124_R648_K18e/`, POTWIERDZONY na `7e5659f4`) przenosi się na R. Uzasadnienie: kotwica mierzy pętlę slotów i emisję (`executor_rt.cpp`, `executorsm*.cpp`) oraz plan K18; w delcie `7e5659f4..R` żaden z tych plików nie zmienia kodu (`executorsm.hpp` - tylko komentarz), a kryterium 3 (grupa `artifacts`, replay K18) sprawdza, że plan i artefakty K18 są na R bajtowo równe.

## Stan

Predeklaracja zapisana w `b25bd69`, przed przebiegami.

**Kryteria 1-3, 2026-11-28: zachodzą na R `a11f1a1d` wobec czystej binarki pinu `7e5659f4` (`build/R648-Release`, `beab7385…`).**

1. K24e: ziarno `20260818` 35 835 obserwacji, ziarno `20260820` 35 703, oba bajt w bajt jak `raw/campaign_seed*.csv`;
2. K24f: ziarno `20260912` 36 162, ziarno `20260913` 36 089, oba bajt w bajt jak `raw/h10_*.csv`;
3. kontrola zgodności (2026-11-28 19:14, skrypt SHA-256 `1540b712…`, `paper-arXiv` `2da2d7c`, katalog `run/compat-20261128-a11f1a1d`): `WYNIK: ZGODNY`, kod 0, 0 rozbieżności w siedmiu grupach. `plans` 715 (679 zgodnych, 36 odrzucanych przez oba silniki, 0 przyjętych dopiero teraz; wobec R648 +3 plany K18e z pinu korpusu `0517298`, jak przewidziano), kopie `current/` 170 bajtowo równych + 54 zgodnych modulo M1 = 224; `runs` 67/67; `artifacts` 48/48 (replay K18 67 plików: pin = silnik, plan pinu = plan S1/S2, dwa przebiegi silnika równe); `g3` 13/13; `fig:qrs` 3/3 kanały, 400 próbek, 0 NULL, 0 rozbieżności wartości, piki MLII `x=122,365`. Trzy wpisy pliku akceptacji nieużyte jak w R618, R631 i R648; plik bez zmian. Wyciąg z logu: [`compat-summary.txt`](compat-summary.txt); poza nagłówkiem, pinami, liczbą planów i czasami równy wyciągowi R648.

Delta `7e5659f4..a11f1a1d` nie zmienia wydruku żadnego planu korpusu, nie odrzuca żadnego planu przyjmowanego na `7e5659f4` i nie zmienia wyniku żadnego przebiegu.

**Kryterium 4 (przykłady), 2026-11-28:** 27/27 programów z `examples/` kompiluje się all-on (`1692fd97…`) i all-off (`f530d6ea…`) w obu trybach (`-c -m -q`, `-c -q`; kod 0, stderr puste), stdout bajtowo identyczny ON/OFF dla 27/27; trzy kontrole pozytywne dają różne listingi ON/OFF. Opisowo: źródła (`sources.sha256`), lista programów, tabela `census.tsv` i wszystkie 120 zrzutów (`dumps.sha256`) bajtowo równe R648 na `7e5659f4`. Dowody: [`examples/`](examples/), narzędzie `results_20261111_R618/tools/examples_census.sh` bez zmian.

Kryteria 5 (tryb dowodowy) i 6 (dokumentacja przeciw `documentation-rdb` `e433a8d07ce690f55acb966e0ef9d5ca9351d8d3`, poprawka akapitu o rozplocie zatwierdzona przez autora 2026-11-28) jeszcze nie biegły.
