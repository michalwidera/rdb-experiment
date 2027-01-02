# R766 - produkty artykułu bez czasu na silniku 0.1.19

Dowód przeniesienia. Pin silnika w artefakcie ma przejść z `6d2fabdd43894f4a67e7e42e660a912016586b82` (0.1.18) na R = `803599b27377e04c0ff7848330a44ca996a6cc04` (tag `v0.1.19`), bo w 0.1.18 przepisanie R2 mogło oddać zapytaniu wartości innego zapytania (retractordb #766). Ten katalog sprawdza produkty bez czasu: plany, przebiegi, kampanie K24e i K24f, most G3, `fig:qrs`, przykłady, dowody Lean i zgodność z dokumentacją. Czas mierzą na tej samej rewizji trzy osobne katalogi: `results_20270102_R766_K18g` (360 Hz), `results_20270102_R766_K6c` i `results_20270102_R766_H9`. Żaden wcześniejszy wynik nie jest poprawiany: każdy zostaje wynikiem swojej rewizji. Wzór: `results_20261229_R735/`.

## Co zmienia silnik

Między pinem a R jest 36 commitów i 148 plików, w tym 54 w `src/`. `examples/`, `math_proofs/`, `test/proof_manifest.tsv` i test zgodności z dowodami są bez zmian. 0.1.19 jest wydaniem poprawkowym: część planów, które 0.1.18 przyjmowało, dostaje teraz odmowę z powodem, a kilka rodzajów zapytań oddaje inne, poprawne wartości. Pełną listę podaje opis wydania `v0.1.19` w retractordb.

W planach artykułu widoczna może być przede wszystkim jedna zmiana: numer w nazwie pola z `SELECT *` jest teraz liczony od zera w każdym zapytaniu (#738). Zmienia ona nazwy pól w wydruku `-c` i w plikach `.desc`, a nie dane.

## Binarki

Zbudowane 2027-01-02 przed zapisaniem kryteriów, z czystego drzewa `retractordb` na R, z flagami `production_cmake_args` z `scripts/buildrdb/builds.sh`; przy all-off pięć przełączników `RDB_OPT_*=OFF`. GCC 15.2.0, x86_64.

| Wariant | Katalog | SHA-256 `xretractor` | SHA-256 `xqry` |
|---|---|---|---|
| R, all-on | `build/R766-Release` | `7ca3855805c57b2bd5eb06d8cae9abd8e25a3f47824ba402ca157d2e6e8839e5` | `00c9848eaf1ac3238082994063a9894acc4783f89b9fae4a58345d06fd85db0a` |
| R, all-off | `build/R766-Ablation-alloff` | `003f3bc18e9371df2391a0c4d0f41e5b2aad85b60ee2d6e367d17d5d99d0341b` | `00c9848eaf1ac3238082994063a9894acc4783f89b9fae4a58345d06fd85db0a` |
| pin | paczka `rdb-6d2fabdd4389-h9-DEFAULT-linux-x86_64.tar.gz` z `rdb-binaries`, SHA-256 `bbf64ed94188eba2928118a1c7b3fbde42b7435bec6f26745e6c151fe1f9c9ee` jak w `MANIFEST.md` §7 | z tej paczki | z tej paczki |

## Narzędzia

| Narzędzie | SHA-256 |
|---|---|
| `paper-arXiv/measurment-tool/check_backward_corpus_compatibility.sh` | `116f81e4c511038a17a7c525b29dd556abc3b4819c9d9ca7e9e7fea8aad53347` |
| `paper-arXiv/measurment-tool/migrate_corpus.py` | `07789c413297a0c98a7309310f6c4c20494f18880feebfb6d0e9b2c6a455052f` |
| `paper-arXiv/measurment-tool/check_backward_corpus_compatibility.accepted`, pusta lista | `e62c84c5ebcd2896c3d7d79b9d3955221b2fbbd79824d02a44e02e5a4ef0b705` |
| `results_20261111_R618/tools/examples_census.sh` | `c0c99466c959d9097d9b67dcb9c1be1514fada90953f7ecc15db4951e07bc998` |

Korpus pochodzi z pinu artefaktu `rdb-experiment` `a8c00a3f323a85ff4d010f12fc1e5ade2903bcb2`.

## Co było wiadomo przed zapisaniem kryteriów

Na R porównano już z 0.1.18 plany i przebiegi H9 (84 wydruki i 4274 pliki bramek równe), liczniki planów K6c (230 z 230 par równych) oraz pliki K18 exactness (równe). Opisują to predeklaracje trzech kampanii czasu. Pozostałe części korpusu, czyli reszta planów, K24e, K24f, G3, `fig:qrs`, przykłady i dowody, nie biegły jeszcze na R.

## Kryteria - zapisane przed przebiegami na R

Wynik jest **POTWIERDZONY**, gdy wszystkie warunki zachodzą jednocześnie:

1. **K24e, oba ziarna.** CSV silnika R bajt w bajt równy `raw/campaign_seed20260818.csv` i `raw/campaign_seed20260820.csv` (`results_20260818_K24e/`).
2. **K24f, oba ziarna.** CSV silnika R bajt w bajt równy `raw/h10_20260912.csv` i `raw/h10_20260913.csv` (`results_20260912_K24f/`).
3. **Zgodność wsteczna.** `check_backward_corpus_compatibility.sh` z silnikiem R wobec paczki pinu, siedem grup, tryb domyślny, nowy katalog roboczy.
   - Grupy `g3` i `ecg` bez różnic. Replay K18: 67 plików równych między pinem a R i między dwoma przebiegami R.
   - Żaden plan przyjmowany na pinie nie jest odrzucany na R. Wszystkie kody wyjścia w `runs` równe.
   - Każda różnica w `plans`, `runs` i `artifacts` ma przyczynę z opisu wydania 0.1.19, wskazaną dla każdego planu z osobna. Różnica wartości w danych strumienia jest dozwolona tylko wtedy, gdy opis wydania nazywa wartości 0.1.18 błędnymi.
4. **Przykłady.** Każdy z 27 plików `.rql` z `examples/` kompiluje się binarką all-on i all-off w obu trybach (`-c -m -q` i `-c -q`, kod 0), a stdout jest bajtowo identyczny ON/OFF. Trzy kontrole pozytywne z `test/IntegrationTest` dają różne zwykłe listingi ON/OFF.
5. **Tryb dowodowy.** Świeży katalog z `rdb-artifact/bin/checkout.sh`; w kopii skryptu zmienione są tylko `ENGINE_SNAPSHOT` = R i `DOCS_EN_SNAPSHOT` = `74ff2e215a89a81d0a2edf7b40991ceba972d4b9`. `install-lean.sh --no-upgrade-check`, potem `./render.sh` drukuje `AKSJOMATY: OK` i kończy się `DOWODY: OK`, bez ostrzeżeń i `sorry`. `proof_drift` i `ut_proofOracle` zielone, `test/proof_manifest.tsv` bez niepokrytych twierdzeń, każdy wiersz TEST wskazuje test zaliczony, `lean-toolchain` = `leanprover/lean4:v4.37.0`. Opisowo: liczby twierdzeń, oczekiwane jak w R735 (376 w wierszu `AKSJOMATY: OK`, 269 w manifeście).
6. **Dokumentacja.** W tym samym katalogu `doc_drift_scalar_functions` jest zielony przeciw `documentation-rdb` `74ff2e215a89a81d0a2edf7b40991ceba972d4b9` i `dokumentacja-rdb` `091ee24e6e1e5dfbb4d01cf457eab159498c69d3`, czyli książkom opisującym 0.1.19.

**Różnica z inną przyczyną zatrzymuje przesunięcie pinu** i idzie do człowieka z surowymi danymi. Przebieg nie jest powtarzany ani poprawiany po cichu, a narzędzia nie są zmieniane po starcie. Pin `6d2fabdd` zostaje, dopóki wynik nie jest potwierdzony.

## Stan

**POTWIERDZONY 2027-01-02: wszystkie sześć kryteriów zachodzi na R `803599b27377e04c0ff7848330a44ca996a6cc04`.** Kryteria zapisał commit `3f71afa7bdf2f5ec1b3382877a8fbc341a9cb384`, przed przebiegami. Żaden przebieg nie był powtarzany.

1. **K24e:** ziarno `20260818` 35 835 obserwacji, ziarno `20260820` 35 703, oba bajt w bajt jak zapisane CSV.
2. **K24f:** ziarno `20260912` 36 162 obserwacje, ziarno `20260913` 36 089, oba bajt w bajt jak zapisane CSV.
3. **Zgodność wsteczna:** dwie różnice w 757 planach, obie z zapowiedzianej przyczyny #738. Skrypt kontroli zakończył się kodem 1, bo plik akceptacji jest pusty. Wyciągi: [`compat-summary.txt`](compat-summary.txt), [`roznice.txt`](roznice.txt).

   | Grupa | Pozycje | Równe | Różne | Uwagi |
   |---|---|---|---|---|
   | `plans` | 757 | 755 | 2 | w tym 36 planów, które odrzucają oba silniki, z tym samym wynikiem; żaden plan przyjmowany na pinie nie jest odrzucany na R |
   | `runs` | 67 | 67 | 0 | 3945 plików równych, kody wyjścia równe w 67 z 67 |
   | `artifacts` | 48 | 48 | 0 | 3075 plików równych |
   | `g3` | 13 | 13 | 0 | |
   | `ecg` | 1 | 1 | 0 | trzy kanały po 400 próbek, bez NULL, piki MLII `x=122,365` |

   Dwa różne plany to `crash_revread_80.rql` i `crash_revread_97.rql` z `results_20260803_K24/evidence/`. W zapytaniach `SELECT * ... FROM s0` i `FROM s1` pole nazywa się teraz `s0_0` i `s1_0`, a na pinie `s0_3`, `s0_2` i `s1_1`. Typy, programy pól i układ rekordu są te same. Replay K18: 67 plików równych między pinem a R i między dwoma przebiegami R.
4. **Przykłady:** 27 z 27 programów kompiluje się all-on i all-off w obu trybach, stdout bajtowo identyczny ON/OFF; trzy kontrole pozytywne dają różne listingi. Opisowo, wobec pinu: 26 programów ma ten sam wydruk w obu trybach, a `issue-multiple-read-form-one-file` różni się jednym numerem w nazwie pola (#738). Dowody: [`examples/`](examples/).
5. **Tryb dowodowy:** `./render.sh` w świeżym katalogu drukuje `AKSJOMATY: OK` (376 twierdzeń) i kończy się `DOWODY: OK`, bez ostrzeżeń i `sorry`. `test/proof_manifest.tsv`: 269 twierdzeń, 142 TEST, 127 poza zakresem, 0 niepokrytych; wiersze TEST wskazują 77 testów, wszystkie wśród 80 zaliczonych testów `ut_proofOracle`. Lean v4.37.0. Dowód: [`proofs/summary.txt`](proofs/summary.txt).
6. **Dokumentacja:** `doc_drift_scalar_functions` `ZGODNY`, 21 funkcji w dwóch dokumentacjach. Dowód: [`docs/summary.txt`](docs/summary.txt).

**Klasyfikator [`tools/roznice.py`](tools/roznice.py) powstał po przebiegu kontroli**, więc nie ma go na liście narzędzi w kryteriach. Sprawdza on przyczynę #738 mechanicznie: samo przenumerowanie pól od zera w każdym zapytaniu ma zamienić wydruk pinu w wydruk R znak w znak. Ma 13 własnych kontroli, w tym 9 negatywnych. Pierwsza jego wersja liczyła numer osobno dla każdej nazwy strumienia i odmówiła planowi `crash_revread_97`, w którym jest suma strumieni; numer jest pozycją w całym rekordzie (`src/retractor/lib/compiler.cpp`, w. 1147 na R).

## Plany kampanii czasu na obu silnikach

Kampanie czasu R766 powtarzają programy kampanii R735. [`tools/plany_kampanii.py`](tools/plany_kampanii.py) sprawdza, czy naprawa #766 zmieniła którykolwiek z ich planów: kompiluje każdy program pinem i R w tym samym profilu i porównuje cały wydruk `-c` bajt w bajt. Wszystkie 1500 par wydruków jest równych: 84 w H9 (21 programów, 4 profile), 36 w nierównych podziałach H9 (9 programów, 4 profile) i 1380 w K6c (276 programów, czyli 46 w sześciu skalach kalibracji, 5 profili). Wydruk: [`plany-kampanii.txt`](plany-kampanii.txt).

Kontrola czułości: wydruki profilu z R1 i R2 oraz profilu bez nich różnią się w 18 programach H9, 9 programach nierównych podziałów i 162 programach K6c, więc porównanie widzi zmianę planu. Binarki czterech profili pochodzą z paczek w `rdb-binaries`. Profil OFF kampanii K6c nie ma paczki; jego binarki zbudowano lokalnie, SHA-256 `4ebd523bf5a7db90ac90b3c2cf430cdfc65a5db31430334012fdf17d007bc684` na pinie i `88e2ec775e08d442847160327c7f81048a8882248a49461bb760bd862d921a38` na R. To sprawdzenie powstało po zapisaniu kryteriów i do nich nie należy.

Nierówne podziały H9 mają osobny katalog: [`results_20270102_R766_H9_uneven/`](../results_20270102_R766_H9_uneven/).
