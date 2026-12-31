# R735 / meta - czy zapis `.meta` strumieni w pamięci jest przyczyną zmiany cen H9 i K6c

Predeklaracja z 2026-12-31, zapisana i wypchnięta przed pierwszym przebiegiem pomiaru. Pomiar należy do retractordb #735.

## Pytanie

Do wersji 0.1.17 silnik prowadził dla każdego strumienia w pamięci indeks `NULL` w pliku `.meta`: przy każdym rekordzie otwierał plik, dopisywał wpis i zamykał. Od 0.1.18 ten indeks jest tylko w pamięci (retractordb #711). Kampanie [R735 H9](../results_20261229_R735_H9/) i [R735 K6c](../results_20261229_R735_K6c/) dały na 0.1.18 inne ceny niż wcześniejsze [K26v3](../results_20260814_K26v3/) i [K6c](../results_20260730_K6c/), ale między rewizjami silnika zmieniło się więcej niż ten zapis, więc same kampanie nie wskazują przyczyny. Ten pomiar przełącza tylko zapis: ta sama rewizja, ten sam katalog budowy, ta sama maszyna i te same bloki.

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
