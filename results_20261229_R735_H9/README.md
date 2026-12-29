# R735 / H9 - pełna powtórka kampanii współdzielenia na silniku 0.1.18

Predeklaracja z 2026-12-29, zapisana i wypchnięta przed pierwszym przebiegiem. Kampania powtarza K26v3 (`results_20260814_K26v3/`) na silniku `6d2fabdd43894f4a67e7e42e660a912016586b82` (kandydat wydania 0.1.18, `master`), w ramach retractordb #735. Pytanie jest takie samo jak w K26v3: czy automatyczne rozpoznanie wspólnego materializowanego podplanu zmniejsza logiczne bajty zapisu substratów na publiczny rekord o co najmniej 40%, bez ceny czasowej większej niż 5%.

Powód powtórki: od retractordb #711 silnik nie zapisuje na dysk indeksu `NULL` (`.meta`) strumieni w pamięci. Substraty tej kampanii są w pamięci (`SUBSTRAT 'memory'`), więc wszystkie czasy K26v3 zawierają zapis, którego nowy silnik nie wykonuje. Artykuł ma opisywać silnik, który czytelnik uruchomi z artefaktu.

## Kryteria - zapisane przed pomiarem

Kryteria są przeniesione z K26v3 bez zmian; stoją w `verdict.py` jako stałe, nie jako parametry. Skrypt jest bajt w bajt równy kopii z K26v3.

- Komórka rozstrzygająca: `Q = 8`. Pozostałe `Q` (1, 2, 4, 16, 32) opisują trend i nie są dodatkową szansą na zaliczenie progu.
- Rodzina wspiera H9, gdy redukcja wobec ablacji minimalnej i wobec naturalnego planu Flinka wynosi co najmniej 40%, a górna granica sparowanego bootstrapu 95% CI ilorazu median czasu slotu `DEFAULT`/ablacja nie przekracza 1,05 (20 bloków, 10 000 replikacji, ziarno `20260809_2603`).
- H9 jest wsparta, gdy wspierają ją co najmniej 2 z 3 rodzin (F9-R2, F9-R1, F9-X).
- Warunkiem werdyktu jest siedem bramek poprawności (`run_gates.py`, 21 wierszy `gates.tsv`); nieprzechodząca bramka idzie do człowieka i nie jest klasyfikowana automatycznie.
- STOP-8: utracony rekord publiczny albo p99 czasu slotu powyżej 80% najkrótszego slotu rodziny zatrzymuje kampanię.

## Zasady użycia wyniku - zapisane przed pomiarem

1. Wynik trafia do artykułu niezależnie od kierunku. Pomiar nie jest po cichu powtarzany: każde zatrzymanie, wznowienie i odrzucenie zostaje opisane w tym katalogu.
2. Progi i tempo źródeł są takie jak w K26v3 (`rate_scale = 4`), żeby różnicę wobec K26v3 tłumaczył silnik, a nie obciążenie. Strona Flinka pochodzi z zamrożonego archiwum K26v3.
3. Liczby główne artykułu daje ta kampania. K26v3 zostaje w tekście jako wcześniejszy pomiar: jedno zdanie z przyczyną różnicy.
4. Danych K26v3, R593 i tej kampanii nie wolno łączyć w jedną próbę.

Wolno wznowić wyłącznie bieg przerwany przez aparaturę (zanik zasilania, błąd skryptu); komórka kompletna i zweryfikowana nie jest wtedy liczona drugi raz (`cell_is_complete` w `run_matrix_worker.py`). STOP-8 nie jest powodem do wznowienia.

## Co było wiadomo przed pomiarem

Kierunek zmiany jest znany z orientacyjnego pomiaru na x86-64 (`results_20261228_H9_meta_index/`): bez zapisu `.meta` ceny przy `Q = 8` zbliżają się do 1, a strata przy `Q = 1` i `Q = 2` maleje. Ten pomiar nie ma predeklaracji, pochodzi z innej maszyny i nie wchodzi do artykułu ani do werdyktu. Zapisujemy go tutaj, bo predeklaracja, która by go przemilczała, udawałaby niewiedzę.

Liczniki logiczne kandydata też są znane: przebiegi P6 kandydata na PC (2026-12-28) dają `mechanism.tsv` równy K26v3 bajt po bajcie. Redukcje 50,0%, 50,0% i 58,3% są więc oczekiwane, a otwartym pytaniem jest cena czasowa.

## Zakres i odstępstwa od K26v3

| Element | K26v3 | R735 | Powód |
|---|---|---|---|
| Silnik | `856ee54b` | `6d2fabdd` | przedmiot powtórki |
| Siatka | 3 rodziny, 6 wartości Q, 4 profile, 20 bloków, 1440 przebiegów | ta sama | liczby główne artykułu potrzebują całej siatki |
| Bloki i kolejność | `blocks.tsv` | ten sam plik bajt w bajt | ta sama randomizacja |
| Tempo źródeł | kalibracja P7, ANEKS-1 | zamrożony ANEKS-1 K26v3 (suma `fc6e549a…`) | zasada 2; nowy silnik wykonuje mniej pracy, więc zapas slotu nie maleje |
| Plany RQL | `DECLARE ... FILE` | `DECLARE ... TEXTFILE`, bajt w bajt równe R593 | bieżąca składnia (#346); dowód migracji w `results_20261103_R593_H9/migration/` |
| Dane | `data/` | te same bajt w bajt | - |
| Flink | natural i manual, 2.3.0 | zamrożone archiwum `artifacts/K26v3/k26v3_gates_flink.tar.gz`, sumy w `flink_frozen.sha256` | port i korpus się nie zmieniły; po stronie Flinka liczone są bajty, praca i wartości, nigdy czas |
| Pilot | wykonany | brak | dotyczył konstrukcji aparatury |
| Bramki P6 | siedem | te same siedem, przebiegi RetractorDB na workerze | - |
| Kompilator workera | gcc-14 `14.2.0-4ubuntu2~24.04.1` | gcc-14 `14.2.0-4ubuntu2~24.04.2` | aktualizacja systemu z 2026-12-29, sprzed predeklaracji |
| Jądro workera | `6.8.0-2049-raspi-realtime` | to samo | - |
| Boost silnika | 1.91.0 | 1.92.0 | wymaganie `conanfile.py` kandydata |

Automatyczne aktualizacje workera (`apt-daily.timer`, `apt-daily-upgrade.timer`) są wyłączone od 2026-12-29 10:42 do końca kampanii.

Zmiany silnika między `856ee54b` a `6d2fabdd`, które dotykają mierzonej ścieżki: #711 (brak zapisu `.meta` strumieni w pamięci), #280 (remis interwału rozstrzyga nazwa, więc zmienia się kolejność węzłów planu i nazwy części substratów, a wartości zostają), #593 (krótszy ogon przy R1). Powtórka R593 (`dfcc42d2`, `Q = 8`) dała ceny bliskie K26v3, więc ewentualna różnica powstała między `dfcc42d2` a `6d2fabdd`.

## Analizy opisowe - zapisane przed pomiarem, bez progu

Liczy je `secondary.py` z tych samych surowych danych. Żadna nie zmienia werdyktu. Zestaw jest zamknięty i odpowiada liczbom, które artykuł podaje z K26v3:

- `ratios.tsv`: cena wobec ablacji minimalnej dla każdego `Q`; `DEFAULT` wobec kontroli pustej przy `Q = 8` (profil, którego wyłączone przejście nie ma czego dopasować, więc plan jest identyczny); cztery profile F9-X przy `Q = 8` wobec obu przejść wyłączonych;
- `phases.tsv`: F9-R1 i F9-X przy `Q = 1` i `Q = 2`, średnia i p99 czasu slotu po odrzuceniu pierwszych 10% slotów, mediana z 20 bloków;
- `overruns.tsv`: liczba slotów dłuższych od najdłuższego i od najkrótszego slotu rodziny oraz największy udział p99 w slocie;
- `medians.tsv`: mediany komórek obok median K26v3, bez testu, bo to dwie różne kampanie.

Dowód skryptu: `secondary.py --selftest-k26v3` na surowych danych K26v3 odtwarza 45 z 45 liczb podanych w artykule.

## Granica twierdzenia

Obowiązuje §11 predeklaracji K26v3: wsparcie H9 dotyczy trzech badanych rodzin przy `Q = 8` i nie dowodzi ogólnej przewagi nad Flinkiem ani uniwersalnej redukcji pamięci. Ta kampania mierzy nowy silnik; nie dowodzi, że różnicę wobec K26v3 powoduje wyłącznie zapis `.meta`, bo między rewizjami zmieniło się więcej. Przyczynę wskazuje kontrolowane porównanie dwóch budów tej samej rewizji w `results_20261228_H9_meta_index/`.

## Zmiany w skopiowanej aparaturze

Pliki pochodzą z `results_20260814_K26v3/` (siatka, bloki, wiązanie rewizji) i `results_20261103_R593_H9/` (plany po migracji, korpus, bramka klasyfikatora na dowodzie korpusu). Poza nazwami (`R735-`, `~/R735`, `r735-p8`, `artifacts/R735/`) zmienia się tylko:

- `run_matrix_worker.py`: ANEKS-1 czytany z tego katalogu, śledzony w git; poza tym kopia K26v3;
- `build_profiles.sh`: zastany katalog Conana jest przyjmowany tylko z wersją Boosta wymaganą przez `conanfile.py`;
- `freeze_check.sh`: przypięcie do `6d2fabdd`, `blocks.tsv` równy całemu plikowi K26v3, plany i dane równe R593, sumy zamrożonej strony Flinka;
- `test_pipeline.py`: krzywe Flinka i zrzuty planu czytane z zamrożonych katalogów; dwa testy pominięte z podanym powodem (kalibracji nie ma);
- nowe: `run_verdict.sh` (cała procedura decyzyjna jednym poleceniem, z trybem `--proba`), `secondary.py`, `flink_frozen.sha256`.

`verdict.py` i `reduce_results.py` są bajt w bajt równe K26v3. `run_gates.py` różni się od K26v3 tylko domyślnym katalogiem roboczym mutantów, a `oracle_values.py` usuniętym znakiem miękkiego dywizu w komentarzu (jak w R593).

## Dowody przed pomiarem (2026-12-29, PC)

- korpus: 84 z 84 kompilacji, 4 z 4 mutantów odrzuconych, `corpus_validation/` na profilach `R735-*` kandydata;
- testy aparatury: 46, w tym 2 pominięte; selftesty werdyktu, korpusu i kalibratora czyste;
- `run_verdict.sh --proba` na P6 kandydata i surowych danych K26v3: bramki 21 z 21, `mechanism.tsv` i `timing.tsv` równe K26v3 bajt po bajcie, werdykt K26v3 odtworzony co do liczby.

Znane ograniczenie odziedziczone po K26v3: historyczny mutant F9-X w `validate_corpus.py` jest odrzucany błędem składni, a nie błędem odwołania do składnika przeplotu `#` (opis w README powtórki R593).

## Przebieg

Kolejność w #735: 360 Hz, K6c, na końcu H9, bo wiązanie ANEKS-0 zapisuje rewizję eksperymentu, a harness K6c dopisuje wyniki do gałęzi.

```bash
# host: silnik w osobnym klonie, żeby praca w głównym drzewie nie blokowała bramek
export CODE_REPO=/home/michal/github/retractordb/build/issue735/silnik-R735
./freeze_check.sh preflight
# worker: cztery profile z sondą, uprawnienia RT
RDB_CODE_REPO=/home/michal/R735 K6_SETCAP=1 K6_CCACHE=1 ./build_profiles.sh
# host: ANEKS-2 i ANEKS-3, manifest, commit i push; worker: ten sam commit
./capture_worker.py && ./gen_manifest.sh
# host: wiązanie rewizji (ANEKS-0); od tej chwili zmiana rewizji oznacza nową iterację
./bind_campaign.py --code-repo "$CODE_REPO"
# worker: P6
CODE_REPO=/home/michal/R735 OUT=/home/michal/scratch-R735/gates_rdb ./run_main_rdb.sh
# host: P8 pod systemd; potem host nie jest potrzebny
./start_matrix_p8.sh
./collect_p8_archives.sh            # po komplecie: COLLECT_COMPLETE 1440/1440
./run_verdict.sh <pusty katalog poza repozytorium>
```

Czas K26v3 na tym samym workerze: P8 48 h 34 min.
