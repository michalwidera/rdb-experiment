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

## Wynik

**Werdykt z 2026-12-31: H9 wsparta w klasie `Q = 8`, 3 rodziny z 3** (próg wymagał dwóch). Wydał go `verdict.py`, uruchomiony raz na komplecie danych, z kodem wyjścia 0. Bramki przeszły: 21 z 21 `PASS`, klasyfikacja `clean`.

| Rodzina | Ablacja minimalna | Redukcja wobec ablacji | Redukcja wobec `FLINK_NATURAL` | Cena czasowa [95% CI] | K26v3 | R593 |
|---|---|---:|---:|---|---|---|
| F9-R2 | `NO_R2_CANON` | 50,000% | 87,500% | 0,9934 [0,9702; 1,0157] | 0,9170 [0,9150; 0,9274] | 0,9212 [0,9176; 0,9245] |
| F9-R1 | `NO_R1_FACTOR` | 50,000% | 87,497% | 0,9402 [0,9363; 1,0108] | 0,9799 [0,9495; 0,9934] | 0,9921 [0,9897; 0,9945] |
| F9-X | `NO_R1_NO_R2` | 58,333% | 84,374% | 0,9664 [0,9062; 0,9701] | 0,7399 [0,7207; 0,7437] | 0,7510 [0,7303; 0,7526] |

Cena to iloraz mediany czasu slotu `DEFAULT` i ablacji; poniżej 1 oznacza zysk. Dwie ostatnie kolumny pokazują ceny z wcześniejszych kampanii na starszych silnikach; ich danych nie łączymy z tą kampanią.

- **Redukcja bajtów jest taka sama jak w K26v3.** `matrix/mechanism.tsv` jest równy tamtemu bajt po bajcie.
- **Zysk czasu przy `Q = 8` w większości zniknął.** W F9-R2 i F9-R1 przedział obejmuje 1, więc zysku nie wykazano. W F9-X cały przedział leży poniżej 1, ale cena wynosi 0,966, a nie 0,740.
- **Strata przy `Q = 1` i `Q = 2` prawie zniknęła.** W F9-R1 cena wynosi 1,029 i 1,013 (w K26v3 1,630 i 1,299), a w F9-X 1,045 i 1,021 (1,477 i 1,296). Wszystkie cztery przedziały leżą powyżej 1, więc mała strata zostaje.
- **Obliczenia w slocie są krótsze w każdej z 72 komórek.** Mediana to od 23% do 75% mediany z K26v3.

`verdict.py` powtórzył dwie uwagi z K26v3 o chybionych przewidywaniach redukcji przy `Q = 1` (F9-R2: 100,000%, przewidywano 0,000%; F9-X: -0,011%, przewidywano -25,000%). Liczniki się nie zmieniły, więc uwagi są te same. Próg ich nie obejmuje.

### Cena dla każdego Q, bez progu

| Rodzina | Q=1 | Q=2 | Q=4 | Q=8 | Q=16 | Q=32 |
|---|---|---|---|---|---|---|
| F9-R2 | 0,996 [0,990; 1,003] | 1,005 [0,993; 1,016] | 0,985 [0,957; 1,004] | 0,993 [0,970; 1,016] | 0,998 [0,955; 1,053] | 1,054 [0,977; 1,059] |
| F9-R1 | 1,029 [1,012; 1,037] | 1,013 [1,010; 1,018] | 1,021 [0,985; 1,071] | 0,940 [0,936; 1,011] | 0,995 [0,937; 1,023] | 0,996 [0,962; 1,004] |
| F9-X | 1,045 [1,035; 1,050] | 1,021 [1,008; 1,026] | 0,974 [0,969; 0,997] | 0,966 [0,906; 0,970] | 0,934 [0,922; 1,001] | 0,936 [0,927; 0,994] |

W trzech komórkach górna granica przekracza 1,05: F9-R2 przy `Q = 16` i `Q = 32` oraz F9-R1 przy `Q = 4`. Nie rozstrzygają one o H9, a różnice tej wielkości pojawiają się też między profilami o identycznym planie. W K26v3 od `Q = 4` wszystkie ceny punktowe leżały poniżej 1. Tu powyżej 1 są dwie: F9-R1 przy `Q = 4` i F9-R2 przy `Q = 32`.

### Kontrole i wkład przepisań w F9-X, Q = 8

- Kontrola pusta, czyli profil o planie identycznym z `DEFAULT`: F9-R2 1,001 [0,978; 1,022], F9-R1 0,999 [0,942; 1,057]. Druga kontrola pokazuje, że sam rozrzut pomiaru sięga tu 6%.
- F9-X wobec obu przepisań wyłączonych: samo R2 0,984 [0,937; 1,017], samo R1 0,973 [0,917; 0,998], oba 0,966 [0,906; 0,970].

### Skąd szersze przedziały niż w K26v3

To analiza zrobiona po pomiarze, nie było jej w predeklaracji. Rozstęp median bloków (najwyższa minus najniższa) jest w mikrosekundach podobny jak w K26v3: przy `Q = 8` 40-45 µs, w K26v3 44-48 µs. Obliczenia w slocie są jednak krótsze, więc podobny rozstęp stanowi większą ich część.

Przy `Q = 8` mediany bloków skupiają się na dwóch poziomach odległych o 5-8%, w każdym z 12 profili, także tam, gdzie plany są identyczne. Mediana z 20 bloków zależy więc od tego, ile bloków trafiło na który poziom. W F9-R1 na dolnym poziomie jest 12 z 20 bloków `DEFAULT` i 9 z 20 bloków `NO_R1_FACTOR`, a same poziomy obu profili są prawie równe (524 i 520 µs, 560 i 561 µs). Dlatego punktowe 0,940 w F9-R1 nie jest dowodem zysku. W F9-X `DEFAULT` jest szybszy na obu poziomach (535 wobec 567 µs i 576 wobec 596 µs). Przyczyny dwóch poziomów nie ustalono; miejsce przebiegu w bloku jej nie tłumaczy.

### Fazy przy Q = 1

W K26v3 R1 nie zmieniało średniego czasu slotu, ale przesuwało zapisy między slotami, przez co p99 malał z 251,8 do 207,5 µs (F9-R1, `Q = 1`; [analiza](../results_20261116_issue623_step1/README.md)). Na tym silniku przesunięcia nie widać: po odrzuceniu pierwszych 10% slotów `DEFAULT` ma średnią 64,5 µs i p99 109,8 µs, a `NO_R1_FACTOR` 63,9 i 107,2 µs. Komplet liczb: `matrix/secondary/phases.tsv`.

### Jakość pomiaru

- 1440 z 1440 przebiegów, 7 198 560 slotów, zero utraconych rekordów, bez `HALT` i `STOP-8`.
- Największy udział p99 w slocie to 20,8% (F9-R1, `DEFAULT`, `Q = 32`, blok 16); w K26v3 było 34,5%, a próg STOP-8 to 80%.
- W 171 slotach (151 przebiegów) obliczenia trwały dłużej niż najdłuższy slot rodziny, z tego w 24 slotach przy `Q = 8`. W K26v3 takich slotów było 184. Górna granica, liczona od najkrótszego slotu, to 218 slotów w 190 przebiegach. Najdłuższe obliczenia trwały 75,1 ms (w K26v3 987,1 ms).

### Pliki odniesienia P6

Przebiegi P6 na workerze dały 4274 pliki. Z 4604 plików archiwum R593 4264 są równe bajt w bajt. Brakuje 330 plików `.meta` strumieni w pamięci (retractordb #711), a 10 plików `.desc` ma inną nazwę i tę samą treść (retractordb #280). Innych różnic nie ma.

### Przebieg i dowody

| Element | Wartość |
|---|---|
| Wiązanie | `results/ANEKS-0_start.tsv`: silnik `6d2fabdd43894f4a67e7e42e660a912016586b82`, eksperyment `ff65032ca0ce9cc5d795a3fff7e642fd8c4c93de` |
| P6 | worker, 2026-12-29 18:27-19:12, 84 z 84 komórek; `artifacts/R735/r735_gates_rdb.tar.gz`, SHA-256 `273398e2186992468fd6d6838e226d04d7b229abb640f4546795b83b62c87f38` |
| P8 | worker, usługa `r735-p8.service`, po 480 przebiegów: F9-R2 2026-12-29 19:13:59 - 2026-12-30 11:23:43, F9-R1 2026-12-30 11:25:25 - 2026-12-31 03:35:52, F9-X 2026-12-31 03:37:36 - 19:48:13; oś czasu w `artifacts/R735/r735_control/` |
| Odbiór | 2026-12-31 20:15, sumy archiwów równe po obu stronach (`artifacts/R735/archives/archive-index.tsv`) |
| Werdykt | 2026-12-31 20:16, `run_verdict.sh`; wydruk `matrix/verdict.log`, analizy opisowe `matrix/secondary/` |

Każda rodzina miała jedno podejście, a między rodzinami był zaplanowany restart workera. Nie było zatrzymań, wznowień ani odrzuconych przebiegów. Sesja prowadząca pomiar nie logowała się na workera od startu do odbioru, a jego łącze sieciowe nie zanikło w tym czasie ani razu (dziennik routera).

Sam werdykt odtwarza się w świeżym klonie repozytorium z zapisanych tabel, w kilka sekund i bez silnika:

```bash
cd results_20261229_R735_H9
./verdict.py --matrix matrix | diff - matrix/verdict.log
```

Całą procedurę od surowych archiwów (bramki, redukcja, werdykt, analizy opisowe) powtarza `run_verdict.sh`, w ok. minutę. Potrzebuje drzewa silnika z czterema binarkami `build/R735-*` o sumach z `results/ANEKS-0_start.tsv`, bo bramka korpusu porównuje te sumy; binarka zbudowana inaczej zatrzyma ją na tej bramce. Skrypt nie nadpisuje zapisanego wyniku, więc trzeba go najpierw odsunąć:

```bash
mv matrix /tmp/matrix-zapisana
CODE_REPO=<drzewo silnika> ./run_verdict.sh /tmp/werdykt-R735      # katalog nie może istnieć albo musi być pusty
diff -r matrix /tmp/matrix-zapisana
```

Obie drogi sprawdzono 2026-12-31 w świeżym klonie. Pierwsza daje wydruk bez różnic, a w drugiej różni się tylko ścieżka katalogu roboczego w `gates.log`.

### Czego ta kampania nie rozstrzyga

Ceny przy `Q = 1` i `Q = 2` oraz w F9-X zmieniły się wobec K26v3 w tym samym kierunku i o podobną wielkość jak w pomiarze orientacyjnym na x86-64 ([results_20261228_H9_meta_index](../results_20261228_H9_meta_index/)), gdzie jedyną różnicą był zapis `.meta` strumieni w pamięci. Sama kampania tej przyczyny nie dowodzi, bo między rewizjami zmieniło się więcej. Wynik nie pokazuje też, że współdzielenie przyspiesza obliczenia w F9-R2 i F9-R1. Pokazuje, że zmniejsza o połowę zapis materializacji i nie wydłuża slotu ponad przyjętą granicę.

**Dopisek z 2027-01-01:** przyczynę rozstrzygnął osobny pomiar na pi400, [results_20261231_R735_meta](../results_20261231_R735_meta/). Zapis `.meta` odpowiada za zmianę cen w F9-R1 przy `Q = 1` i w F9-X przy `Q = 1` i `Q = 8`. Dwa poziomy median występują z nim i bez niego.
