# Przebiegi zastąpione powtórzeniem: 17-18 lipca 2026

Pierwsze przebiegi trzech kampanii: baseline-numpy, baseline-flink i exactness. Każdy miał błąd w skrypcie albo w ustawieniach i został powtórzony, a [`JOURNAL.md`](../JOURNAL.md) opisuje powód. Wyniki końcowe są w [`results_20260717/`](../results_20260717/) i [`results_20260718/exactness/`](../results_20260718/exactness/).

**To nie są wyniki żadnej kampanii.** Nie wolno ich łączyć z przebiegami końcowymi. Żadna liczba artykułu od nich nie zależy. Są tutaj po to, żeby dało się sprawdzić, co dziennik mówi o powodach powtórek.

| Katalog | Przebieg i commit | Powód powtórzenia | Co widać w danych |
|---|---|---|---|
| [`numpy-przebieg-1/`](numpy-przebieg-1/) | 2026-07-17 20:09, `5dd27bb313a0116be8ba19d1604dea19d2cad958` | zła składnia `chrt`: proces biegł bez priorytetu `SCHED_FIFO` | mediana obliczeń 77,9 µs (końcowo 77,0 µs), maksimum 754,6 µs (328,0 µs) |
| [`numpy-przebieg-3/`](numpy-przebieg-3/) | 2026-07-17 20:14, `3b12ece9ab282a794de40a8a7d50ce85208afea5` | priorytet dostał proces `timeout`, a nie interpreter | mediana obliczeń 77,5 µs, maksimum 336,9 µs |
| [`flink-przebieg-1/`](flink-przebieg-1/) | 2026-07-17 21:06, `324c64f28c1a2c0b3c935a2eaee1e9d7164f800e` | domyślny bufor Flinka: rekord czekał na wysłanie do 100 ms | p99,9 spóźnienia pobudki 80,1 ms (końcowo 24,5 ms) |
| [`exactness-przebieg-1/`](exactness-przebieg-1/) | 2026-07-18 07:41, `ffc8add862b5d31ff1acc767892ded192b7601b4` | skrypt porównał tablice różnej długości i wydał fałszywy werdykt FAIL w badaniu B | rozplot zgadza się z wejściem co do bitu (`a2[1:] == a`, `b2 == b`): błąd był w skrypcie sprawdzającym, nie w silniku |

Przebieg końcowy NumPy ma w dzienniku numer 4. Przebiegu 2 dziennik nie opisuje i tutaj go nie ma.

Dziennik pisze, że przebiegi 1 i 4 NumPy różnią się tylko ogonami. Tak jest w czasie obliczeń. W spóźnieniu pobudki inna jest także mediana: 82,9 µs w przebiegu 1 i 23,2 µs w końcowym (kolumna `wake_lag_ns` w `probe_slot.csv`).

## Pochodzenie

Pliki są bajt w bajt takie jak w podanych commitach. Należały do gałęzi `experiment/20260717` i `experiment/20260718` repozytorium `retractordb`, bo pomiary trafiały tam, zanim powstało `rdb-experiment`. Tych gałęzi nie ma już na serwerze. `COMMIT.txt` w każdym katalogu podaje commit, datę i tytuł.

Do tego repozytorium przebiegi trafiły 2027-01-01 (retractordb #735). Wcześniej dziennik odsyłał do commita `5dd27bb`, którego nie dało się pobrać.
