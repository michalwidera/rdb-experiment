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
