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

Kryteria zapisane 2027-01-02, przed przebiegami.
