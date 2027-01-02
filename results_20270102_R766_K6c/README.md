# R766 / K6c - powtórka kampanii ablacyjnej na silniku 0.1.19

Predeklaracja z 2027-01-02, zapisana i wypchnięta przed pierwszym przebiegiem. Kampania mierzy K6c na wydaniu 0.1.19, czyli na silniku `803599b27377e04c0ff7848330a44ca996a6cc04` (tag `v0.1.19`, gałąź `master`). Pytanie jest takie samo jak w K6c (`results_20260730_K6c/`) i R735 (`results_20261229_R735_K6c/`): czy mniejszy plan, który dają przepisania R1 i R2, skraca czas slotu.

Skróty: R1 to przepisanie `(a>n)#(b>k)` na `(a#b)>(n+k)`, R2 to rozpoznanie równości przemiennego `+`. Tier A mierzy kompilację, Tier B czas slotu. Komórka to para rodzina i krotność (np. `W2_Q08`), profil to zestaw włączonych przełączników `RDB_OPT_*`.

## Powód powtórki

Powodem jest błąd silnika, a nie wynik R735. W wydaniu 0.1.18 R2 mogło oddać zapytaniu wartości innego zapytania (retractordb #766), więc artykuł przechodzi na wydanie 0.1.19, które ma poprawkę. Obie kampanie artykułu, K6c i H9, mają pochodzić z jednej rewizji, tej samej, którą czytelnik uruchomi z artefaktu. Szczegóły są w predeklaracji H9 (`results_20270102_R766_H9/README.md`).

Kampanii R735 ten błąd nie dotknął: w żadnym z 46 planów R2 nie zmienia pochodzenia pola, ani na 0.1.18, ani na 0.1.19. R735 zostaje ważnym wynikiem wydania 0.1.18.

## Kryteria - zapisane przed pomiarem

Reguła klasyfikacji jest regułą K6c bez zmian; stoi w `analyze.py` jako stałe, nie jako parametry.

- Metryka główna: mediana `compute_ns` na slot w przebiegu; komórka i profil mają 15 takich median. Iloraz `r` = mediana 15 median `ALGSTRUCT` / mediana 15 median `STRUCT`, z przedziałem bootstrapowym 95% (10 000 replikacji, ziarno `20260730`).
- Klasa A (poprawa): `r` <= 0,90 i górna granica przedziału poniżej 1,00. Klasa C (regresja): `r` >= 1,10 i dolna granica powyżej 1,00. Klasa B (neutralna): każda inna.
- Wynikiem kampanii jest liczba komórek w każdej klasie, z każdą komórką w tabeli. Brak klasy A nie jest porażką kampanii, tylko wynikiem.
- Kontrole negatywne: `W5_Q32` i `W7_Q32`. Plany obu profili są w nich identyczne.

**Kalibracja** (`calibrate.py`) biegnie od nowa, według reguły K6c: tempo rodziny to największe `s` z drabiny 36, 24, 12, 6, 3, 1, przy którym p99 `compute_ns` każdej jej niewykluczonej komórki nie przekracza połowy slotu w gorszym z profili `OFF` i `STRUCT` (po 3 powtórzenia). Komórka, która nie spełnia tego nawet przy `s = 1`, wypada z Tier B. Budżet przebiegu: 8 sekund slotów, od 400 do 6000.

**Rodzina W8** ma tempo ze źródła EKG (strumień 720 Hz), więc drabina jej nie dotyczy. Komórka W8 wypada z Tier B, gdy jej średni `compute_ns` po odrzuceniu pierwszych 5% slotów, w najgorszym przebiegu kalibracji, przekracza slot. Mierzyłaby wtedy nasycenie rdzenia, a nie koszt slotu. Tę regułę zapisano już przed R735.

Liczba przebiegów Tier B: 14 komórek × 4 profile × 15 powtórzeń = 840, minus 60 na każdą wykluczoną komórkę.

### Warunki unieważniające

Te same sześć co w R735:

1. Kontrola negatywna w klasie A albo C.
2. Wynik się zmienił. Artefakty strumieni nazwanych przez użytkownika muszą mieć jedną sumę w obrębie komórki i jednego stanu R1 (`STRUCT_R1` i `ALGSTRUCT` mają R1 włączone, pozostałe wyłączone). Różnica między stanami R1 jest dozwolona tylko wtedy, gdy `check_obs_r1.py` potwierdzi dla tych samych sum relację Obs: ten sam deskryptor, te same wartości i kolejność na wspólnym prefiksie, brak luk i `NULL`, liczba rekordów z R1 nie mniejsza. Bez potwierdzenia `analyze.py` ogłasza kampanię nieważną.
3. Środowisko nie trzymało reżimu: brak wątku `SCHED_FIFO` 50, governor inny niż `performance`, dławienie termiczne.
4. Liczniki planu nie zgadzają się z K5 (`check_counters.py`).
5. Defekt silnika: zatrzymanie przed werdyktem.
6. Tempo albo slot niejednakowe w obrębie komórki.

Zero porównanych rzeczy jest błędem, nie zgodnością.

## Zasady użycia wyniku - zapisane przed pomiarem

1. Wynik trafia do artykułu niezależnie od kierunku. Pomiar nie jest po cichu powtarzany: każde zatrzymanie, wznowienie i odrzucenie zostaje opisane w tym katalogu.
2. Wolno powtórzyć wyłącznie krok przerwany przez aparaturę (zanik zasilania, sieć, błąd skryptu), który nie zostawił wyniku na gałęzi; taki krok biegnie od zera. Każdy start kroku jest w `chain.log`.
3. Liczby główne artykułu daje ta kampania. R735 zostaje wynikiem wydania 0.1.18 i artykuł może ją przywołać tylko jako osobną, wcześniejszą kampanię z podaną wersją silnika. Nie wybieramy między nimi.
4. Danych K6c, R593, R735 i tej kampanii nie wolno łączyć w jedną próbę.

## Co było wiadomo przed pomiarem

- **Wynik R735 na 0.1.18 jest znany w całości:** A=0, B=13, C=0, ilorazy od 0,980 (`W9_Q08`) do 1,046 (`W8_Q01`), kontrole 1,001 i 0,994. Żaden przedział nie jest szerszy niż 0,03, więc do progów 0,90 i 1,10 jest daleko. Spodziewamy się tego samego rozkładu klas.
- **Plany się nie zmieniły.** Na PC wszystkie liczniki planu, razem z sumą listy węzłów, są w 230 z 230 par przypadek i profil równe R735.
- **Tempa mogą wyjść inne niż w R735**, bo kalibracja biegnie od nowa. Tam mnożnik wynosił 12 w W2, W5, W7 i W9, 24 w W3 i 1 w W4, a komórka `W8_Q32` wypadła z Tier B (średnia 110,2% slotu).

## Zakres i różnice wobec R735

| Element | R735 | R766 | Powód |
|---|---|---|---|
| Silnik | `6d2fabdd` (0.1.18) | `803599b2` (0.1.19) | przedmiot powtórki |
| Kroki | kalibracja, Tier A, Tier B | te same | - |
| Komórki kandydujące | 14 | te same 14, wykluczenia według reguł wyżej | - |
| Tier A | 46 przypadków × 5 profili × 15, `s = 6` | to samo, 3450 kompilacji | - |
| Plany, profile, kolejność przebiegów | - | te same | porównywalność |
| Harness | `worker/run_k6_step.sh`, `worker/run_ablation_study.sh` | te same pliki bez zmian | - |
| Jądro, kompilator, systemd workera, Boost silnika | `6.8.0-2049-raspi-realtime`, gcc-14 `14.2.0-4ubuntu2~24.04.2`, systemd `255.4-1ubuntu8.18`, Boost 1.92.0 | te same | - |
| Biblioteka C workera | `libc6` `2.39-0ubuntu8.13` | `libc6` `2.39-0ubuntu8.14` | automatyczna aktualizacja z 2026-12-31, po zakończeniu pomiarów R735 |

Zmiany silnika między wydaniami opisuje predeklaracja H9. Automatyczne aktualizacje workera są wyłączone od 2027-01-02 18:42 do końca kampanii; usługa odmawia startu, gdy są włączone.

## Metryki opisowe - zapisane przed pomiarem, bez progu

Liczą je `analyze.py` i `calibrate.py`. Żadna nie zmienia klasy komórki. Zestaw jest zamknięty i taki sam jak w R735:

- p99 `compute_ns` oraz mediana i p99,9 opóźnienia emisji do kolejki klienta (`secondary` w `analysis.json`), w obu kierunkach;
- czas kompilacji `ALGSTRUCT`/`STRUCT` w 46 przypadkach (`compile`);
- liczba węzłów i tokenów usuniętych przez R1 oraz bajty trwałej materializacji w profilach;
- średni i p99 udział slotu w komórkach W8 z kalibracji;
- udział czterech odczytów zegara sondy w najmniejszej medianie slotu.

## Skopiowana aparatura

Pliki pochodzą z `results_20261229_R735_K6c/`. Zmieniają się tylko nazwy (`R766-`, `~/R766`, `r766-k6c`) i przypięcie silnika. Komentarze, które opisują powstanie skryptu w R735, zostały bez zmian.

Binarki na workerze: `K6-OFF` jest zbudowany osobno, a `STRUCT`, `STRUCT_R1`, `STRUCT_R2` i `ALGSTRUCT` są kopiami buildów H9 o tych samych przełącznikach (`NO_R1_NO_R2`, `NO_R2_CANON`, `NO_R1_FACTOR`, `DEFAULT`). Każda kopia przechodzi kontrolę `--build-info`. Sumy pięciu binarek i klienta `xqry` zapisuje `worker_binaries.sha256`; usługa sprawdza je przed każdym krokiem.

## Dowody przed pomiarem (2027-01-02, PC)

- `test_k6c.py`: 10 testów; `analyze.py` na surowych danych K6c i R593 oddaje ich zapisane werdykty;
- `check_counters.py` w sześciu skalach: po 230 kompilacji i 46 porównań, zero niezgodności;
- Tier A w dwóch powtórzeniach: liczniki 230 z 230 par równe R735;
- `check_obs_r1.py` na danych R735: 7 z 7 komórek potwierdzonych na binarkach 0.1.19, a sumy artefaktów z PC są równe sumom z workera na 0.1.18.

## Przebieg

```bash
# worker: pięć profili; cztery kopie z buildów H9 (najpierw results_20270102_R766_H9/build_profiles.sh)
RDB_CODE_REPO=/home/michal/R766 K6_REUSE_PREFIX=R766 K6_SETCAP=1 K6_CCACHE=1 ./build_profiles.sh
sha256sum /home/michal/R766/build/K6-*/src/retractor/xretractor /home/michal/.local/bin/xqry   # -> worker_binaries.sha256
# host: commit z wierszem "Experiment-Branch: experiment/20270102_R766" i push; worker: ten sam commit
./k6c_service.sh install && sudo systemctl start --no-block r766-k6c.service
```

Usługa wykonuje po jednym kroku na uruchomienie maszyny: kalibrację, Tier A, potem W2, W3, W4, W5, W7, W8 i W9. Harness dopisuje wynik każdego kroku do ostatniego commita gałęzi i wypycha go. Koniec oznacza `~/scratch-R766/k6c/K6C_COMPLETE`, a zatrzymanie `~/scratch-R766/k6c/HALT`. W trakcie nikt nie loguje się na workera.

```bash
# host, po komplecie
git fetch origin && git reset --hard origin/experiment/20270102_R766
./check_obs_r1.py --code-repo <klon silnika na v0.1.19> --out results
./analyze.py --runs ablation/study_*/runs.csv --compile-runs results/compile_runs.csv --rate-json results/rate.json --obs results/obs_r1.json --output results
```

Surowe archiwa siedmiu badań (`raw.tar.gz`, poza git) zostają na workerze do skopiowania i sprawdzenia z indeksami sum, które harness commituje.

Czas R735 na tym samym workerze: 3 h 22 min, razem z restartami.
