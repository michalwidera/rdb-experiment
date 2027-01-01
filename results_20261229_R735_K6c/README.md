# R735 / K6c - powtórka kampanii ablacyjnej na silniku 0.1.18

Predeklaracja z 2026-12-29, zapisana i wypchnięta przed pierwszym przebiegiem. Kampania powtarza K6c (`results_20260730_K6c/`) na silniku `6d2fabdd43894f4a67e7e42e660a912016586b82` (kandydat wydania 0.1.18, `master`), w ramach retractordb #735. Pytanie jest takie samo jak w K6c: czy mniejszy plan, który dają przepisania R1 i R2, skraca czas slotu.

Powód powtórki: od retractordb #711 silnik nie zapisuje na dysk indeksu `NULL` (`.meta`) strumieni w pamięci. Substraty wszystkich 46 planów kampanii są w pamięci (`SUBSTRAT 'memory'`), więc czasy K6c zawierają zapis, którego nowy silnik nie wykonuje. Artykuł ma opisywać silnik, który czytelnik uruchomi z artefaktu.

Skróty: R1 to przepisanie `(a>n)#(b>k)` na `(a#b)>(n+k)`, R2 to rozpoznanie równości przemiennego `+`. Tier A mierzy kompilację, Tier B czas slotu. Komórka to para rodzina i krotność (np. `W2_Q08`), profil to zestaw włączonych przełączników `RDB_OPT_*`.

## Kryteria - zapisane przed pomiarem

Reguła klasyfikacji jest regułą K6c bez zmian; stoi w `analyze.py` jako stałe, nie jako parametry.

- Metryka główna: mediana `compute_ns` na slot w przebiegu; komórka i profil mają 15 takich median. Iloraz `r` = mediana 15 median `ALGSTRUCT` / mediana 15 median `STRUCT`, z przedziałem bootstrapowym 95% (10 000 replikacji, ziarno `20260730`).
- Klasa A (poprawa): `r` <= 0,90 i górna granica przedziału poniżej 1,00. Klasa C (regresja): `r` >= 1,10 i dolna granica powyżej 1,00. Klasa B (neutralna): każda inna.
- Wynikiem kampanii jest liczba komórek w każdej klasie, z każdą komórką w tabeli. Brak klasy A nie jest porażką kampanii, tylko wynikiem.
- Kontrole negatywne: `W5_Q32` i `W7_Q32`. Plany obu profili są w nich identyczne.

**Kalibracja** (`calibrate.py`) według reguły K6c: tempo rodziny to największe `s` z drabiny 36, 24, 12, 6, 3, 1, przy którym p99 `compute_ns` każdej jej niewykluczonej komórki nie przekracza połowy slotu w gorszym z profili `OFF` i `STRUCT` (po 3 powtórzenia). Komórka, która nie spełnia tego nawet przy `s = 1`, wypada z Tier B. Budżet przebiegu: 8 sekund slotów, od 400 do 6000.

**Rodzina W8** ma tempo ze źródła EKG (strumień 720 Hz), więc drabina jej nie dotyczy. Komórka W8 wypada z Tier B, gdy jej średni `compute_ns` po odrzuceniu pierwszych 5% slotów, w najgorszym przebiegu kalibracji, przekracza slot. Mierzyłaby wtedy nasycenie rdzenia, a nie koszt slotu. W K6c tak wypadła `W8_Q32` (średnia 212% slotu), a `W8_Q08` została (72%). Tam decyzję podjął człowiek po nieudanym badaniu; tutaj jest to reguła zapisana przed pomiarem. Komórka `W8_Q32` może więc wrócić do Tier B, jeżeli nowy silnik zmieści się w slocie.

Liczba przebiegów Tier B: 14 komórek × 4 profile × 15 powtórzeń = 840, minus 60 na każdą wykluczoną komórkę.

### Warunki unieważniające

Sześć warunków K6c; zmienia się tylko warunek 2.

1. Kontrola negatywna w klasie A albo C.
2. Wynik się zmienił. Artefakty strumieni nazwanych przez użytkownika muszą mieć jedną sumę w obrębie komórki i jednego stanu R1 (`STRUCT_R1` i `ALGSTRUCT` mają R1 włączone, pozostałe wyłączone). Różnica między stanami R1 jest dozwolona tylko wtedy, gdy `check_obs_r1.py` potwierdzi dla tych samych sum relację Obs: ten sam deskryptor, te same wartości i kolejność na wspólnym prefiksie, brak luk i `NULL`, liczba rekordów z R1 nie mniejsza. Bez potwierdzenia `analyze.py` ogłasza kampanię nieważną. Powód zmiany: od `fcc5a444` R1 skraca ogon strumienia, więc profile z R1 dają dwa rekordy więcej przy tych samych wartościach. Tę interpretację człowiek przyjął 2026-11-03 w powtórce R593 dla tych samych siedmiu komórek.
3. Środowisko nie trzymało reżimu: brak wątku `SCHED_FIFO` 50, governor inny niż `performance`, dławienie termiczne.
4. Liczniki planu nie zgadzają się z K5 (`check_counters.py`).
5. Defekt silnika: zatrzymanie przed werdyktem.
6. Tempo albo slot niejednakowe w obrębie komórki.

Zero porównanych rzeczy jest błędem, nie zgodnością.

## Zasady użycia wyniku - zapisane przed pomiarem

1. Wynik trafia do artykułu niezależnie od kierunku. Pomiar nie jest po cichu powtarzany: każde zatrzymanie, wznowienie i odrzucenie zostaje opisane w tym katalogu.
2. Wolno powtórzyć wyłącznie krok przerwany przez aparaturę (zanik zasilania, sieć, błąd skryptu), który nie zostawił wyniku na gałęzi; taki krok biegnie od zera. Każdy start kroku jest w `chain.log`.
3. Liczby główne artykułu daje ta kampania. K6c zostaje w tekście jako wcześniejszy pomiar: jedno zdanie z przyczyną różnicy.
4. Danych K6c, R593 i tej kampanii nie wolno łączyć w jedną próbę.

## Co było wiadomo przed pomiarem

- K6c dała A=0, B=12, C=1 (regresja `W3_d3` 1,103), a powtórka Tier B na `dfcc42d2` (R593) ten sam rozkład z tą samą regresją (1,113). Oba silniki zapisywały `.meta` strumieni w pamięci.
- Orientacyjny pomiar H9 na x86-64 (`results_20261228_H9_meta_index/`) pokazał, że bez tego zapisu różnice czasu między profilami maleją. Dla obciążeń K6c takiego porównania nie ma. Spodziewany kierunek: krótsze sloty i ilorazy rodziny W9 bliższe 1.
- Struktura planów na kandydacie jest znana z prób na PC. We wszystkich 230 parach przypadek i profil liczniki `r1`, `r2`, liczba węzłów i tokeny `FROM` są równe K6c. Tokeny pól różnią się w W4 i W8 (`to_integer` dodane przy migracji składni), a pojemności buforów niemal wszędzie, bo silnik liczy je inaczej już od `dfcc42d2`: w 52 parach Tier B z R593 wszystkie liczniki planu są równe.
- Próba aparatury na PC (dwa powtórzenia, bez zegara, x86-64) policzyła też ilorazy. Służyły wyłącznie do sprawdzenia skryptów; kryteria i zakres były zatwierdzone wcześniej, a tych liczb nikt nie użyje.

## Zakres i odstępstwa od K6c

| Element | K6c | R735 | Powód |
|---|---|---|---|
| Silnik | `e1e5181` (W2-W7), `1bb2d2c` (W8-W9) | `6d2fabdd` dla wszystkich rodzin | przedmiot powtórki; jedna rewizja zamiast dwóch |
| Kroki | kalibracja, Tier A, Tier B, punkt saturacji, model kosztu | kalibracja, Tier A, Tier B | artykuł przytacza nieudany model kosztu jako wynik K6c z jej rewizjami; punktu saturacji nie podaje |
| Macierz Tier B | 13 komórek po wykluczeniu `W8_Q32`, 780 przebiegów | te same 14 komórek kandydujących, wykluczenia według reguł wyżej | nowy silnik ma inne czasy |
| Tier A | 46 przypadków × 5 profili × 15, `s = 6` | to samo, 3450 kompilacji | - |
| Profile | 5, `RDB_OPT_SIMPLIFY_EXPRESSIONS` nie istniał | te same 5 i jawne `SIMPLIFY=ON` we wszystkich | przełącznik powstał po K6c; `ON` to wartość domyślna |
| Plany | składnia z lipca 2026 | te same plany po migracji (niżej) | bieżąca składnia |
| Kolejność przebiegów | losowa w rodzinie, ziarno z nazwy rodziny | ta sama | - |
| Przebieg | nadzorca na PC, restart między badaniami | usługa systemd na workerze, restart po każdym kroku | PC nie jest potrzebny w trakcie |
| Harness | `worker/run_k6_step.sh`, `worker/run_ablation_study.sh` | te same pliki bez zmian | - |
| Boost silnika | 1.91.0 | 1.92.0 | wymaganie `conanfile.py` kandydata |
| Kompilator workera | gcc-14 `14.2.0` | gcc-14 `14.2.0-4ubuntu2~24.04.2` | aktualizacja systemu z 2026-12-29, sprzed predeklaracji |

Automatyczne aktualizacje workera są wyłączone od 2026-12-29 10:42 do końca kampanii #735; usługa odmawia startu, gdy są włączone.

## Plany po migracji

`generate.py` uruchamia zamrożony generator K6c i podmienia każdy `query.rql` na plan w bieżącej składni. R593 zmigrowała z dowodem 138 planów (skale 1, 6 i 12). Nowa kalibracja schodzi po całej drabinie, więc plany skal 3, 24 i 36 są wyprowadzone z planu skali 1: skala zmienia w planie tylko interwały deklaracji, a skrypt sprawdza to przy każdym użyciu i porównuje sumy z `migration/plans.tsv` (276 planów, 138 równych R593 bajt w bajt, 138 wyprowadzonych).

## Metryki opisowe - zapisane przed pomiarem, bez progu

Liczą je `analyze.py` i `calibrate.py`. Żadna nie zmienia klasy komórki. Zestaw jest zamknięty i odpowiada liczbom, które artykuł podaje z K6c:

- p99 `compute_ns` oraz mediana i p99,9 opóźnienia emisji do kolejki klienta (`secondary` w `analysis.json`), w obu kierunkach;
- czas kompilacji `ALGSTRUCT`/`STRUCT` w 46 przypadkach (`compile`);
- liczba węzłów i tokenów usuniętych przez R1 oraz bajty trwałej materializacji w profilach;
- średni i p99 udział slotu w komórkach W8 z kalibracji;
- udział czterech odczytów zegara sondy w najmniejszej medianie slotu.

## Zmiany w skopiowanej aparaturze

Bez zmian: `matrix.tsv`, `collect_compile.py` (K6c), `summarize_run.py`, `profiles.tsv` (R593). Zmienione:

- `calibrate.py`: zapis średniej `compute_ns` i reguła wykluczenia W8 (`decision_excluded_cases`, klucz, który harness i `analyze.py` już czytają; harness opisuje takie komórki w dzienniku jako wykluczone decyzją);
- `analyze.py`: warunek 2 w dwóch stanach R1, argument `--obs`;
- `check_obs_r1.py` (R593): komórki brane z danych, a nie z listy; potwierdzenie związane z sumami artefaktów;
- `check_counters.py`: licznik `r3` w wierszu `REWRITE_APPLIED` jest opcjonalny;
- `stream_interval.py`: `xqry -t` z opcją `-y`, bo od retractordb #707 zwykłe wyjście jest tabelą bez wiersza `delta:`;
- `build_profiles.sh` (R593): sprawdzenie wersji Boosta i kopiowanie czterech profili z buildów H9;
- nowe: `generate.py` z wyprowadzaniem skal, `k6c_service.sh`, `test_k6c.py`.

Binarki na workerze: `K6-OFF` jest zbudowany osobno, a `STRUCT`, `STRUCT_R1`, `STRUCT_R2` i `ALGSTRUCT` są kopiami buildów H9 o tych samych przełącznikach (`NO_R1_NO_R2`, `NO_R2_CANON`, `NO_R1_FACTOR`, `DEFAULT`). Każda kopia przechodzi kontrolę `--build-info`. Sumy pięciu binarek i klienta `xqry` zapisuje `worker_binaries.sha256`; usługa sprawdza je przed każdym krokiem.

## Dowody przed pomiarem (2026-12-29, PC)

- `test_k6c.py`: 10 testów; `analyze.py` na surowych danych K6c i R593 oddaje ich zapisane werdykty klucz po kluczu;
- `check_counters.py` w sześciu skalach: po 230 kompilacji i 46 porównań, zero niezgodności;
- `check_obs_r1.py` na danych R593: 7 z 7 komórek potwierdzonych, zarówno na binarkach R593, jak i na kandydacie; sumy artefaktów z PC równe sumom z workera;
- kalibracja, Tier A (dwa powtórzenia) i 112 przebiegów Tier B (wszystkie komórki i profile, dwa powtórzenia) przeszły od generatora do `summary.md`; interwały strumieni z silnika są równe K6c;
- `k6c_service.sh` na atrapach harnessu: pełny łańcuch dziewięciu kroków oraz odmowy przy braku znacznika commita, innej binarce, błędzie kroku, kroku bez wyniku i braku sieci.

## Przebieg

```bash
# worker: piec profili; cztery kopie z buildow H9 (najpierw results_20261229_R735_H9/build_profiles.sh)
RDB_CODE_REPO=/home/michal/R735 K6_REUSE_PREFIX=R735 K6_SETCAP=1 K6_CCACHE=1 ./build_profiles.sh
sha256sum /home/michal/R735/build/K6-*/src/retractor/xretractor /home/michal/.local/bin/xqry   # -> worker_binaries.sha256
# host: commit z wierszem "Experiment-Branch: experiment/20261229_R735" i push; worker: ten sam commit
./k6c_service.sh install && sudo systemctl start --no-block r735-k6c.service
```

Usługa wykonuje po jednym kroku na uruchomienie maszyny: kalibrację, Tier A, potem W2, W3, W4, W5, W7, W8 i W9. Harness dopisuje wynik każdego kroku do ostatniego commita gałęzi i wypycha go. Koniec oznacza `~/scratch-R735/k6c/K6C_COMPLETE`, a zatrzymanie `~/scratch-R735/k6c/HALT`. W trakcie nikt nie loguje się na workera.

```bash
# host, po komplecie
git fetch origin && git reset --hard origin/experiment/20261229_R735
./check_obs_r1.py --code-repo /home/michal/github/retractordb/build/issue735/silnik-R735 --out results
./analyze.py --runs ablation/study_*/runs.csv --compile-runs results/compile_runs.csv --rate-json results/rate.json --obs results/obs_r1.json --output results
```

Surowe archiwa siedmiu badań (`raw.tar.gz`, poza git) zostają na workerze do skopiowania i sprawdzenia z indeksami sum, które harness commituje.

Czas na tym samym workerze: kalibracja K6c poniżej godziny, Tier A 20 min, Tier B w R593 z restartami 2 h 45 min.

## Wynik

**Kampania ważna, 2026-12-29: klasa A = 0, klasa B = 13, klasa C = 0.** Żaden z sześciu warunków unieważniających nie zaszedł. Mniejszy plan nie skraca czasu slotu o 10% w żadnej komórce i w żadnej go tyle nie wydłuża. Regresja `W3_d3`, obecna w K6c (1,103) i w R593 (1,113), na tym silniku nie występuje (1,006). Rodzina W3 biegła teraz w dwukrotnie wyższym tempie, więc ta zmiana nie zależy wyłącznie od silnika.

Mediany w mikrosekundach. Iloraz to `ALGSTRUCT`/`STRUCT`, poniżej 1 oznacza zysk z przepisań. Dwie ostatnie kolumny pokazują wcześniejsze kampanie na starszych silnikach; ich danych nie łączymy z tą kampanią.

| Komórka | `STRUCT` | `ALGSTRUCT` | iloraz [95% CI] | klasa | R593 | K6c |
|---|---:|---:|---|:--:|---:|---:|
| `W2_Q01` | 61,34 | 60,70 | 0,990 [0,985; 1,002] | B | 1,032 (B) | 1,064 (B) |
| `W2_Q08` | 406,09 | 407,33 | 1,003 [1,000; 1,007] | B | 1,068 (B) | 1,061 (B) |
| `W2_Q32` | 1617,43 | 1617,95 | 1,000 [0,996; 1,006] | B | 0,992 (B) | 0,991 (B) |
| `W3_d1` | 404,45 | 405,33 | 1,002 [0,999; 1,008] | B | 1,066 (B) | 1,056 (B) |
| `W3_d3` | 397,70 | 400,16 | 1,006 [1,003; 1,009] | B | 1,113 (C) | 1,103 (C) |
| `W4_Q08` | 4625,48 | 4678,80 | 1,012 [1,009; 1,014] | B | 1,010 (B) | 1,002 (B) |
| `W4_Q32` | 18273,88 | 18481,50 | 1,011 [1,010; 1,015] | B | 1,001 (B) | 0,998 (B) |
| `W5_Q32` (kontrola) | 1675,17 | 1676,54 | 1,001 [0,998; 1,008] | B | 0,999 (B) | 1,019 (B) |
| `W7_Q32` (kontrola) | 2060,75 | 2048,87 | 0,994 [0,991; 0,999] | B | 0,998 (B) | 1,006 (B) |
| `W8_Q01` | 104,31 | 109,12 | 1,046 [1,033; 1,061] | B | 1,005 (B) | 0,996 (B) |
| `W8_Q08` | 462,78 | 465,43 | 1,006 [1,002; 1,011] | B | 1,078 (B) | 0,990 (B) |
| `W9_Q08` | 535,70 | 525,15 | 0,980 [0,970; 0,989] | B | 0,906 (B) | 0,913 (B) |
| `W9_Q32` | 2005,32 | 2018,87 | 1,007 [1,001; 1,011] | B | 0,983 (B) | 0,965 (B) |

Przedział leży w całości powyżej 1 w sześciu komórkach (`W3_d3`, `W4_Q08`, `W4_Q32`, `W8_Q01`, `W8_Q08`, `W9_Q32`), z ilorazami od 1,006 do 1,046. W całości poniżej 1 leży w `W9_Q08` (0,980) i w kontroli `W7_Q32` (0,994). Kontrola pokazuje, że różnica do 0,6% pojawia się także przy identycznych planach.

### Warunki unieważniające

| Nr | Warunek | Stan | Dowód |
|---|---|---|---|
| 1 | kontrola negatywna w klasie A albo C | nie zaszedł | `W5_Q32` i `W7_Q32` w klasie B |
| 2 | wynik się zmienił | nie zaszedł | jedna suma artefaktów na komórkę i stan R1; w siedmiu komórkach z różnicą między stanami R1 relacja Obs potwierdzona 7/7, sumy z PC równe sumom z workera (`results/check_obs_r1.md`) |
| 3 | środowisko | nie zaszedł | harness wymaga wątku `SCHED_FIFO` 50 w każdym przebiegu; governor `performance` na czterech rdzeniach przed każdym badaniem; `throttled=0x0` przed każdym badaniem i po nim; najwyższa temperatura 37,5°C |
| 4 | liczniki planu niezgodne z K5 | nie zaszedł | `check_counters.py` w skalach 1, 6, 12 i 24: po 230 kompilacji i 46 porównań, zero niezgodności; w Tier A `r1`, `r2`, liczba węzłów i tokeny `FROM` równe K6c w 230 z 230 par |
| 5 | defekt silnika | nie zaszedł | 780 z 780 przebiegów z kodem 0 |
| 6 | tempo albo slot niejednakowe w komórce | nie zaszedł | 13 komórek sprawdzonych, zero różnic |

`state_after.md` pokazuje governor `ondemand`, bo harness przywraca go przed zapisaniem tego pliku. Tak samo jest w K6c i R593.

### Kalibracja

Mnożnik tempa: W2, W5, W7 i W9 - 12, W3 - 24, W4 - 1. W3 i W7 dostały tempo dwukrotnie wyższe niż w K6c i R593, pozostałe rodziny takie samo. Komórka `W8_Q32` wypadła z Tier B według reguły zapisanej przed pomiarem: średni czas obliczeń po rozgrzewce to 110% slotu. Zostało 13 komórek i 780 przebiegów. W sześciu parach komórka i profil największe p99 z 15 przebiegów przekroczyło połowę slotu, najwyżej do 53%. To ostrzeżenie, a nie warunek unieważniający. W żadnym z 780 przebiegów czas obliczeń po rozgrzewce nie przekroczył długości slotu, nawet w maksimum.

### Metryki opisowe

- **p99 czasu slotu i opóźnienie emisji:** żadna komórka nie trafiłaby do klasy A ani C. Zakres ilorazów: p99 `compute_ns` od 0,977 do 1,012; mediana opóźnienia emisji od 0,981 do 1,018; p99,9 opóźnienia emisji od 0,964 do 1,058.
- **Czas kompilacji (46 przypadków):** sześć w klasie A (od 0,869 do 0,896: `W2_Q04`, `W2_Q08`, `W2_Q16`, `W3_d1`, `W3_d2`, `W3_d3`), 35 w klasie B, pięć w klasie C (`W4_Q08` 1,142, `W4_Q16` 1,266, `W4_Q32` 1,482, `W8_Q32` 1,108, `W9_Q02` 1,221). Największy koszt ma `W4_Q32`: 15,86 ms dla `STRUCT` i 23,49 ms dla `ALGSTRUCT`.
- **Rozmiar planu:** R1 usuwa jeden węzeł, a w `W3_d3` trzy, oraz od 1,5% (`W8_Q01`) do 30,0% (`W2_Q01`) tokenów.
- **Trwała materializacja:** w siedmiu komórkach z warunku 2 profile z R1 zapisują o 0,06-0,75% bajtów więcej, bo R1 skraca ogon od `fcc5a444` i najdłuższy strumień komórki ma dwa rekordy więcej. W pozostałych sześciu komórkach bajty są identyczne. W K6c były identyczne we wszystkich 13. W pamięci R2 zmniejsza materializację `W9_Q08` i `W9_Q32` o połowę, ze 122 624 do 61 312 bajtów.
- **Udział slotu w W8 (kalibracja, najgorszy przebieg):** `W8_Q01` średnia 6,9% i p99 11,6%; `W8_Q08` 29,0% i 36,5%; `W8_Q32` 110,2% i 129,0%.
- **Narzut sondy:** cztery odczyty zegara po 45 ns to 0,30% najmniejszej mediany (60,22 µs, `W2_Q01`, `STRUCT_R1`). Koszt odczytu pochodzi z artykułu; ta kampania go nie mierzyła.

### Czego ta kampania nie rozstrzyga

Kampania nie wskazuje przyczyny różnicy wobec K6c i R593, bo między rewizjami zmieniło się więcej niż zapis `.meta`, a W3 i W7 miały też inne tempo. W czterech komórkach widać, gdzie różnica powstaje: w `W2_Q08`, `W3_d1`, `W3_d3` i `W8_Q08` mediana `STRUCT` jest taka jak w R593 (do 4 µs), a mediana `ALGSTRUCT` jest niższa o 26-41 µs. `W2_Q08` i `W8_Q08` biegły przy tym w niezmienionym tempie. Pasuje to do hipotezy, że wcześniejszą stratę dawał zapis `.meta` strumieni w pamięci, usunięty w #711. Rozstrzygnęłoby to porównanie dwóch budów tej samej rewizji na planach K6c, takie jak w `results_20261228_H9_meta_index/` dla H9. Dla K6c nikt go nie wykonał.

**Dopisek z 2027-01-01:** to porównanie zrobił na pi400 pomiar [results_20261231_R735_meta](../results_20261231_R735_meta/). W `W2_Q08`, `W3_d1`, `W3_d3` i `W9_Q08` przyczyną różnicy jest zapis `.meta`. W `W8_Q08` zapis odtwarza iloraz z R593, a nie z K6c.

### Przebieg

Usługa wystartowała o 14:54:09 i skończyła o 18:16:33. Każdy z dziewięciu kroków wystartował dokładnie raz; między krokami worker się restartował (`results/chain.log`). Nie było zatrzymań, wznowień ani odrzuconych przebiegów. Od startu do zebrania wyników o 18:20:58 sesja prowadząca pomiar nie logowała się na workera, a postęp czytała z GitHuba. Wiersz `date: write error: Broken pipe` w `chain.log` pochodzi z zatrzymania próbnika metryk po ostatnim przebiegu W8.

Siedem surowych archiwów zgadza się plik po pliku z indeksami `raw.index.tsv`. Leżą poza git, na workerze i na komputerze autora; ich sumy zapisuje `artifacts/R735/k6c_raw/raw.sha256`.
