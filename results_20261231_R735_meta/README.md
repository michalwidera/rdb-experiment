# R735 / meta - czy zapis `.meta` strumieni w pamięci jest przyczyną zmiany cen H9 i K6c

Predeklaracja z 2026-12-31, zapisana i wypchnięta przed pierwszym przebiegiem pomiaru. Pomiar należy do retractordb #735.

**Wynik z 2027-01-01: przyczyna potwierdzona w obu częściach.** Opis i dowody: sekcja [Wynik](#wynik).

## Pytanie

Do wersji 0.1.17 silnik prowadził dla każdego strumienia w pamięci indeks `NULL` w pliku `.meta`: przy każdym rekordzie otwierał plik, zapisywał w nim wpis i go zamykał. Od 0.1.18 ten indeks jest tylko w pamięci (retractordb #711). Kampanie [R735 H9](../results_20261229_R735_H9/) i [R735 K6c](../results_20261229_R735_K6c/) dały na 0.1.18 inne ceny niż wcześniejsze [K26v3](../results_20260814_K26v3/) i [K6c](../results_20260730_K6c/), ale między rewizjami silnika zmieniło się więcej niż ten zapis, więc same kampanie nie wskazują przyczyny. Ten pomiar przełącza tylko zapis: ta sama rewizja, ten sam katalog budowy, ta sama maszyna i te same bloki.

Cena to iloraz mediany czasu obliczeń w slocie z przepisaniami R1 i R2 (`DEFAULT`, w K6c `ALGSTRUCT`) i w ablacji bez nich. Poniżej 1 oznacza zysk, powyżej 1 stratę.

## Warianty

Silnik `9732a1c769f3e3c559930411af033ddc638df623`, ostatnia rewizja z opcją `RDB_MEMORY_INDEX_IN_RAM`, w ośmiu binarkach: cztery profile z [profiles.tsv](profiles.tsv) i dwa warianty indeksu.

| Wariant | Opcja | Zachowanie |
|---|---|---|
| `FILE` | `OFF` | wpis do pliku `.meta` przy każdym rekordzie w pamięci, jak do 0.1.17 |
| `RAM` | `ON` | indeks tylko w pamięci, jak od 0.1.18 |

Wariant `RAM` ma kod wydania 0.1.18: między `9732a1c7` a `6d2fabdd43894f4a67e7e42e660a912016586b82` (tag `v0.1.18`) program silnika różni się tylko usunięciem tej opcji i numerem wersji, a `conanfile.py` jest ten sam.

## Zakres

500 przebiegów na pi400: 300 w części K6c (15 bloków) i 200 w części H9 (10 bloków). Każda komórka ma cztery ramiona: `DEFAULT` i ablacja, `FILE` i `RAM`. Definicje są w [cells.tsv](cells.tsv), kolejność w [schedule.tsv](schedule.tsv).

| Komórka | Ablacja | Wcześniejsza kampania | R735 | Rola |
|---|---|---:|---:|---|
| F9-R1, `Q = 1` | `NO_R1_FACTOR` | 1,6304 | 1,0288 | rozstrzyga |
| F9-X, `Q = 1` | `NO_R1_NO_R2` | 1,4773 | 1,0450 | rozstrzyga |
| F9-X, `Q = 8` | `NO_R1_NO_R2` | 0,7399 | 0,9664 | rozstrzyga |
| F9-R1, `Q = 8` | `NO_R1_FACTOR` | 0,9799 | 0,9402 | opis |
| F9-R2, `Q = 8` | `NO_R2_CANON` | 0,9170 | 0,9934 | opis |
| W2_Q08 | `STRUCT` | 1,0606 | 1,0031 | rozstrzyga |
| W3_d1 | `STRUCT` | 1,0565 | 1,0022 | rozstrzyga |
| W3_d3 | `STRUCT` | 1,1035 | 1,0062 | rozstrzyga |
| W9_Q08 | `STRUCT` | 0,9134 | 0,9803 | rozstrzyga |
| W8_Q08 | `STRUCT` | 0,9895 | 1,0057 | opis |

Trzy komórki mają tylko rolę opisową, bo nie da się dla nich z góry podać wiarygodnego kierunku. W F9-R1 i F9-R2 przy `Q = 8` różnica między kampaniami (4% i 8%) jest tej samej wielkości co odstęp dwóch poziomów, na których w R735 leżały mediany bloków (5-8%). W W8_Q08 K6c i jej powtórka R593 dały przeciwne kierunki: 0,990 i 1,078.

## Kryteria - zapisane przed pomiarem

Dla komórki liczymy D, czyli cenę `FILE` podzieloną przez cenę `RAM`, oraz S = ln D / ln(cena wcześniejszej kampanii / cena R735). S mówi, jaką część zmiany między kampaniami daje sam przełącznik: 1 to cała zmiana, 0 to brak wpływu. Przedziały 95% pochodzą z bootstrapu bloków: replikacja losuje numery bloków wspólnie dla czterech ramion, a ziarno, 10 000 replikacji i percentyl są wzięte z `verdict.py` kampanii H9.

Komórka rozstrzygająca jest:

- **potwierdzona**, gdy zachodzą trzy warunki: cały przedział D leży po tej stronie jedynki, po której zmieniła się cena między kampaniami; S wynosi co najmniej 2/3; cena `RAM` odtwarza cenę z R735 z dokładnością do 8% w części H9 i 3% w części K6c;
- **częściowa**, gdy zachodzi pierwszy warunek, a co najmniej jeden z pozostałych nie;
- **niepotwierdzona**, gdy pierwszy warunek nie zachodzi.

Każda część dostaje osobny werdykt: potwierdzona albo niepotwierdzona, gdy takie są wszystkie jej komórki rozstrzygające, a w pozostałych przypadkach częściowa. Tolerancja 8% to największy odstęp dwóch poziomów median w R735. Tolerancja 3% to około połowa najmniejszej oczekiwanej zmiany w części K6c, a zarazem trzykrotność różnic między K6c i R593 w komórkach rozstrzygających.

Pomiar części jest ważny, gdy: ma wszystkie przebiegi; `FILE` zostawia w każdym przebiegu pliki `.meta` strumieni w pamięci, a `RAM` w żadnym; wynik zapytania w obrębie komórki i profilu jest jeden, ten sam w obu wariantach (suma artefaktów strumieni nazwanych w zapytaniu); w części H9 nie zginął żaden rekord publiczny. Obowiązuje STOP-8 z H9: utracony rekord albo p99 powyżej 80% najkrótszego slotu rodziny zatrzymuje część.

## Zasady użycia wyniku - zapisane przed pomiarem

1. Wynik jest podawany niezależnie od kierunku. Pomiar nie jest po cichu powtarzany; każde zatrzymanie, wznowienie i odrzucenie zostaje opisane w tym katalogu.
2. Werdykt „potwierdzona” pozwala nazwać zapis `.meta` przyczyną różnicy między wcześniejszą kampanią a R735 w danej części. Przy werdykcie „częściowa” jest to jedna z przyczyn, i tylko w komórkach wymienionych z nazwy. Przy „niepotwierdzona” przyczyna zostaje nieustalona. Jeżeli S przekracza 1,5, trzeba dodać, że inne zmiany silnika działały w przeciwną stronę.
3. Ceny `FILE` opisują silnik, którego nie ma w żadnym wydaniu. Nie są wynikiem H9 ani K6c, a danych tego pomiaru nie wolno łączyć z danymi żadnej kampanii. Wynikami dla 0.1.18 pozostają R735 H9 i R735 K6c.

Wolno wznowić wyłącznie część przerwaną przez aparaturę albo zanik zasilania. W części H9 przebieg kompletny i zgodny z przeliczoną sondą nie jest wtedy liczony drugi raz; część K6c biegnie od zera.

## Co było wiadomo przed pomiarem

Kierunek jest znany z orientacyjnego pomiaru H9 na x86-64 ([results_20261228_H9_meta_index](../results_20261228_H9_meta_index/)): indeks w pliku dawał tam ceny bliskie K26v3, a indeks w pamięci bliskie 1. Tamten pomiar nie miał predeklaracji i biegł na innej maszynie. Dla planów K6c takiego porównania nie było. Powtórka R593 na `dfcc42d2` dała ceny bliskie wcześniejszym kampaniom: przy `Q = 8` 0,921 w F9-R2, 0,992 w F9-R1 i 0,751 w F9-X, a w K6c 1,068 w W2_Q08, 1,066 w W3_d1, 1,113 w W3_d3 i 0,906 w W9_Q08. Wyjątkiem jest W8_Q08. Zmiana powstała więc między `dfcc42d2` a `6d2fabdd`.

## Odstępstwa od kampanii źródłowych

| Element | Kampanie R735 | Ten pomiar | Powód |
|---|---|---|---|
| Bloki H9 | 20 | 10 | czas; czułość policzona niżej |
| Kolejność | profile losowo w obrębie rodziny, bloku i `Q` (H9) albo wszystkie przebiegi losowo w obrębie rodziny (K6c) | blok zawiera wszystkie komórki, a cztery ramiona komórki biegną jedno po drugim w losowej kolejności | dryf maszyny ma dotykać ramion tak samo |
| Ścieżka silnika i katalog przebiegu | zawierają nazwę profilu | jedna dla wszystkich ramion | sama długość ścieżki i `argv[0]` przesuwa czas |
| Tempo W3 | skala 24 | skala 12, jak w K6c i R593 | przy tej skali mieściły się oba silniki |
| Bramki P6 | siedem | liczba rekordów publicznych z P6 kampanii R735 ([expected_public.tsv](expected_public.tsv)) i równość wyników między wariantami | pytanie dotyczy czasu, nie poprawności planów |
| Commit wyników | worker | PC, z archiwum | pomiar nie potrzebuje sieci ani PC |

Bez zmian zostają: plany, dane, tempo źródeł H9 (`rate_scale = 4`), liczba slotów, opcje silnika, klient i próbniki w tle w części K6c, rdzeń 3, governor `performance`, jądro, kompilator i Boost. Tak jak w kampaniach źródłowych, część K6c zapisuje na tmpfs, a część H9 na karcie, więc wpisy `.meta` trafiają tam, gdzie wtedy.

Automatyczne aktualizacje workera (`apt-daily.timer`, `apt-daily-upgrade.timer`) są wyłączone od 2026-12-31 21:27 do końca pomiaru.

Pomiar prowadzi usługa systemd `m735.service`: restart workera, 60 s odczekania, część K6c, drugi restart, część H9, archiwum. PC i sieć nie są wtedy potrzebne, a na worker nikt się nie loguje.

Archiwum przebiegów nie zawiera danych wejściowych części K6c (`a.txt`, `b.txt`, `wa.txt`, `wb.txt`, `rec205`, `bp_coef.txt` i `d_coef.txt`). Każdy przebieg komórki dostaje te same pliki: odtwarza je `generate.py` kampanii R735 K6c z `--scale 12`, a trzy ostatnie są w przykładach silnika. Redukcja ich nie czyta.

## Dowody aparatury przed pomiarem

- `analyze.py selftest`: 9 z 9. Reguła rozpoznaje przypadki o znanej odpowiedzi i odmawia przy brakującym przebiegu, złym wariancie i różnym wyniku zapytania.
- `analyze.py proba`: wcześniejsze kampanie podstawione jako `FILE` i R735 jako `RAM` odtwarzają 46 z 46 liczb: opublikowane ceny, ich przedziały oraz S równe 1.
- `power.py` ([power.tsv](power.tsv)), po 300 losowań z danych archiwalnych: gdy przełącznik działa tak, jak różniły się kampanie, komórki rozstrzygające wychodzą potwierdzone w 263-300 losowaniach (najsłabsza jest W3_d1). Gdy nie działa wcale, żadna nie wychodzi potwierdzona, a częściowa zdarza się najwyżej 10 razy.
- Próby na PC, po jednym bloku każdej części: w każdym z 20 ramion wynik zapytania jest ten sam w obu wariantach. Sumy części K6c są równe sumom z R593, a dla W8_Q08 z R735.
- Po wypchnięciu predeklaracji ta sama próba biegnie raz na workerze, na binarkach pomiaru. Nie pokazuje czasów, a jej wyniki są kasowane bez czytania. Przebieg opisuje [JOURNAL.md](../JOURNAL.md).

## Analizy opisowe - zapisane przed pomiarem, bez progu

`levels.tsv` podaje dla każdej komórki i profilu mediany obu wariantów obok median obu kampanii oraz koszt jednego zapisu: różnicę średnich czasów slotu `FILE` i `RAM` podzieloną przez liczbę rekordów w pamięci na slot. Średnia pomija 1% najdłuższych slotów. Jeżeli przyczyną jest zapis, koszt powinien być podobny we wszystkich komórkach jednej części.

## Granica twierdzenia

Pomiar dotyczy dziesięciu komórek i jednej maszyny. Nie ocenia opłacalności R1 i R2 poza nimi i nie wyjaśnia, skąd biorą się dwa poziomy median przy `Q = 8`.

## Przebieg

```bash
# worker: osiem wariantów silnika i klient tej samej rewizji
git clone ~/R735 ~/M735 && git -C ~/M735 checkout --detach 9732a1c769f3e3c559930411af033ddc638df623
./build_variants.sh && ./build_client.sh
# PC: ANEKS-1 (sumy programów) i ANEKS-2 (środowisko), commit, push; worker: ten sam commit
./service.sh install      # worker; potem restart workera uruchamia pomiar
# PC, po zakończeniu: r735_meta_runs.tar.gz z workera, rozpakowane poza repozytorium
./analyze.py reduce --raw <katalog> && ./analyze.py verdict
```

## Wynik

**Werdykt z 2027-01-01: przyczyna potwierdzona w obu częściach.** Różnicę cen między kampaniami K26v3 i K6c a kampaniami R735 powoduje zapis `.meta` strumieni w pamięci. Każda z siedmiu komórek rozstrzygających spełnia wszystkie trzy warunki. Werdykt wydał `analyze.py verdict`, uruchomiony raz na komplecie 500 przebiegów. Wydruk jest w [verdict.log](verdict.log), a liczby w [prices.tsv](prices.tsv).

| Komórka | Wcześniejsza kampania | Cena `FILE` [95% CI] | R735 | Cena `RAM` [95% CI] | D [95% CI] | S | Wynik |
|---|---:|---|---:|---|---|---:|---|
| F9-R1, `Q = 1` | 1,630 | 1,629 [1,624; 1,637] | 1,029 | 1,028 [1,021; 1,035] | 1,584 [1,572; 1,598] | 1,00 | potwierdzona |
| F9-X, `Q = 1` | 1,477 | 1,523 [1,518; 1,525] | 1,045 | 1,032 [1,029; 1,046] | 1,476 [1,455; 1,479] | 1,12 | potwierdzona |
| F9-X, `Q = 8` | 0,740 | 0,747 [0,729; 0,749] | 0,966 | 0,964 [0,938; 0,984] | 0,775 [0,753; 0,782] | 0,95 | potwierdzona |
| W2_Q08 | 1,061 | 1,069 [1,055; 1,075] | 1,003 | 1,003 [1,000; 1,008] | 1,066 [1,052; 1,073] | 1,15 | potwierdzona |
| W3_d1 | 1,056 | 1,076 [1,072; 1,084] | 1,002 | 1,006 [1,003; 1,009] | 1,070 [1,066; 1,079] | 1,29 | potwierdzona |
| W3_d3 | 1,103 | 1,130 [1,130; 1,132] | 1,006 | 1,008 [1,007; 1,011] | 1,121 [1,119; 1,123] | 1,23 | potwierdzona |
| W9_Q08 | 0,913 | 0,907 [0,872; 0,913] | 0,980 | 0,989 [0,978; 1,005] | 0,918 [0,880; 0,929] | 1,22 | potwierdzona |
| F9-R1, `Q = 8` | 0,980 | 0,996 [0,940; 0,999] | 0,940 | 0,973 [0,945; 1,002] | 1,024 [0,943; 1,055] | 0,57 | opis |
| F9-R2, `Q = 8` | 0,917 | 0,923 [0,921; 0,925] | 0,993 | 0,996 [0,994; 0,999] | 0,927 [0,924; 0,929] | 0,95 | opis |
| W8_Q08 | 0,990 | 1,080 [1,076; 1,092] | 1,006 | 1,008 [1,003; 1,013] | 1,072 [1,063; 1,086] | -4,28 | opis |

- **Przełącznik odtwarza obie kampanie.** W komórkach rozstrzygających cena `FILE` różni się od wcześniejszej kampanii najwyżej o 3,1%, a cena `RAM` od R735 najwyżej o 1,3%.
- **S wynosi w nich od 0,95 do 1,29**, czyli sam przełącznik daje niemal całą zmianę między kampaniami albo nieco więcej. Próg 1,5 z zasady 2 nie jest przekroczony. Najprostsze wyjaśnienie wartości powyżej 1: slot jest dziś krótszy niż w tamtych kampaniach, więc ten sam zapis waży w nim więcej.

### Co wolno z tego wnioskować

Zapis `.meta` wolno nazwać przyczyną różnicy cen w obu częściach (zasada 2), z dwoma ograniczeniami:

- **Zapis nie odpowiada za całe skrócenie slotu.** Sam przełącznik daje tylko jego część, opisaną niżej.
- **Ceny `FILE` nie są wynikiem H9 ani K6c** (zasada 3). Wynikami dla 0.1.18 pozostają R735 H9 i R735 K6c.

### Komórki opisowe

- **F9-R2, `Q = 8`** zachowuje się jak komórki rozstrzygające.
- **F9-R1, `Q = 8`:** wpływu przełącznika na cenę nie widać, bo przedział D obejmuje 1. Cena `RAM` wynosi 0,973 [0,945; 1,002], a w R735 było 0,940. Punktowe 0,940 nie jest więc dowodem zysku, tak jak napisano w README tamtej kampanii.
- **W8_Q08:** cena `FILE` jest taka jak w powtórce R593 (1,078), a nie jak w K6c (0,990). Dlatego S jest ujemne i nic tu nie znaczy.

### Koszt zapisu i długość slotu

Opis zapowiedziany w predeklaracji, liczby w [levels.tsv](levels.tsv). Jeden zapis kosztował średnio 44-50 µs w części H9 i 34-46 µs w części K6c.

Mediany `FILE` są o 22-28% krótsze niż w K26v3 i o 31-57% krótsze niż w K6c, choć zapis jest włączony. To skutek innych zmian między rewizjami, których ten pomiar nie rozdziela. W komórkach rozstrzygających oba ramiona skróciły się przez nie podobnie (różnica do 2,4 punktu procentowego), dlatego cena prawie się od nich nie zmieniła. Na sam przełącznik przypada od 4% do 72% skrócenia mediany w części H9 i najwyżej 22% w części K6c.

### Obserwacje po pomiarze

Nie było ich w predeklaracji i nie zmieniają werdyktu.

**Strata w medianie to przesunięcie zapisów między slotami, a nie dodatkowa praca.** W pięciu komórkach z tabeli niżej oba plany robią tyle samo zapisów na slot (różnica do 0,2%). Po R1 trafiają one jednak do najczęstszego slotu, a to na niego przypada mediana. Średni czas slotu prawie się nie zmienia (kolumna `compute_trimmed_mean_ns` w [runs.tsv](runs.tsv), mediana z bloków):

| Komórka, wariant `FILE` | Cena, czyli iloraz median | Iloraz średnich |
|---|---:|---:|
| F9-R1, `Q = 1` | 1,629 | 0,987 |
| F9-X, `Q = 1` | 1,523 | 1,001 |
| W2_Q08 | 1,069 | 0,981 |
| W3_d1 | 1,076 | 0,987 |
| W3_d3 | 1,130 | 1,005 |

**Zapis `.meta` nie jest przyczyną dwóch poziomów median**, które przy `Q = 8` opisała kampania R735 H9. W F9-R1 widać je z zapisem i bez niego: mediany bloków `DEFAULT` skupiają się przy 579 i 616 µs w `FILE` oraz przy 530 i 570 µs w `RAM`. W F9-R2 wszystkie bloki leżą na jednym poziomie, z rozstępem do 0,9%. Przyczyna pozostaje nieustalona.

### Jakość pomiaru

- 500 z 500 przebiegów, bez zatrzymań, wznowień i odrzuceń. `FILE` zostawiał w każdym przebiegu od 1 do 14 plików `.meta` strumieni w pamięci, `RAM` ani jednego. Wynik zapytania jest ten sam w obu wariantach każdej komórki i profilu.
- Część H9: 1 079 800 slotów, zero utraconych rekordów. Największe p99 to 10,4% slotu (F9-X, `Q = 8`, `NO_R1_NO_R2`, `FILE`). W 42 slotach obliczenia trwały dłużej niż najkrótszy slot rodziny, najdłużej 60,5 ms.
- **STOP-8 a część K6c.** Tekst kryteriów nie mówi wprost, której części dotyczy ta reguła. Pochodzi z H9 i tylko tam sprawdzał ją skrypt (`run_h9_part.py`); aparatura K6c jej nie ma. Stosowana także do części K6c, zatrzymałaby ją na komórce opisowej W8_Q08: w wariancie `FILE` 29 z 30 przebiegów ma p99 powyżej 80% slotu, najwyżej 84,6%. Werdykt od tego nie zależy, bo w komórkach rozstrzygających tej części p99 sięga najwyżej 35,1% slotu (W3_d3).
- Temperatura procesora od 32 do 38°C, `throttled=0x0` przed każdą częścią i po niej.

### Przebieg i dowody

| Element | Wartość |
|---|---|
| Rewizje | eksperyment `4bd63fb88588389e34758025ddf33f20246a924d`, silnik `9732a1c769f3e3c559930411af033ddc638df623`; sumy programów w [ANEKS-1](ANEKS-1_binaria.tsv), środowisko w [ANEKS-2](ANEKS-2_srodowisko.tsv) |
| Część K6c | 2027-01-01 00:12:22 - 00:48:53, 300 przebiegów |
| Część H9 | 2027-01-01 00:50:37 - 07:31:09, 200 przebiegów, po zaplanowanym restarcie workera |
| Odbiór | 2027-01-01 08:00, `artifacts/R735/meta/`: surowe przebiegi `r735_meta_runs.tar.gz` (SHA-256 `6eb32de6d09235273a4ac4033ee6aab38abdba20ca21b3dc5a5bc06642bb8527`), oś czasu `chain.log`, logi budowy `r735_meta_build_logs.tar.gz` |
| Werdykt | 2027-01-01 08:00:59 |

Od restartu o 00:10 do odbioru nikt nie logował się na workera: jego dziennik `sshd` nie ma żadnego wpisu między 00:10:36 a 08:00:39. Łącze zanikło tylko raz, na czas zaplanowanego restartu między częściami (dziennik routera). Automatyczne aktualizacje są znów włączone od 2027-01-01 08:07.

Redukcję i werdykt powtarza się bez silnika, w kilka sekund (sprawdzone 2027-01-01 w świeżym klonie):

```bash
mkdir /tmp/m735 && tar -xzf artifacts/R735/meta/r735_meta_runs.tar.gz -C /tmp/m735
cd results_20261231_R735_meta
./analyze.py reduce --raw /tmp/m735
./analyze.py verdict | diff - verdict.log
git diff --exit-code .      # runs.tsv, prices.tsv i levels.tsv wychodzą takie same
```

### Poprawka opisu po pomiarze

Sekcja „Pytanie” mówiła, że silnik przy każdym rekordzie „dopisywał wpis” do `.meta`. Nowy wpis dopisywał tylko przy zmianie układu `NULL`, a poza tym nadpisywał ostatni (`src/rdb/lib/metaData.cc:113-129` i `src/rdb/lib/metaIndexStore.cc:132-164` w `9732a1c769f3e3c559930411af033ddc638df623`). Zdanie jest poprawione. Kryteriów, zakresu ani skryptów to nie zmienia.
