# H9 przy Q=8 z nierównym podziałem monitorów - analiza post hoc

Analiza z 18.12.2026, poza predeklaracją K26v3 i bez pomiaru czasu. Odpowiada na zarzut wobec metody z metryki zgłoszenia DEBS 2027 (`paper-arXiv/debs/debs-proceedings/metryka.md`, uzasadnienie ME): kampania rozdzielała Q monitorów po równo między postacie zapytania, więc nie pokazywała, czy redukcja zapisu zależy od podziału. Decyzja człowieka o wykonaniu: 18.12.2026, wariant (a).

## Pytanie

Czy redukcja metryki pierwotnej (logiczne bajty substratu na rekord publiczny) względem ablacji minimalnej rodziny przy Q=8 zależy od tego, ile monitorów używa każdej postaci?

## Procedura

- `gen_uneven.py` generuje plany przy Q=8 z generatora H9 (`results_20261103_R593_H9/gen_corpus.py`, import bez zmian), zmieniając wyłącznie przypisanie monitorów do postaci. Podziały: F9-R2 i F9-R1 - 4+4, 6+2, 7+1; F9-X - 2+2+2+2, 3+3+1+1, 5+1+1+1 (liczby w zamrożonej kolejności postaci W1, W4, W2, W3). `--check` sprawdza, że podział równy jest bajtowo równy planowi H9 `rql/<rodzina>_Q8.rql`.
- `run_uneven.sh` wykonuje każdy plan w czterech profilach H9 na danych głównych tą samą komórką co P6 (`run_main_rdb.sh`: `-m` 3000/6000, `RDB_BENCH_LOGICAL=1 RDB_BENCH_WORK=1`, `-r -k`, ta sama asercja). Silnik: paczki profili przypięte w `rdb-artifact` (`MANIFEST.md` §1 i §7, rewizja `806a2cce24475acd0bb316af3b95b77cead90db0`, x86-64), z kontrolą SHA-256 i `--build-info`. Wynik: `cells/<profil>/<plan>/cell.counters`.
- `summarize.py` liczy redukcję funkcjami `verdict.metric` i `verdict.reduction` z H9 i zapisuje `summary.tsv`. Kontrola aparatury: liczniki podziału równego w DEFAULT i w ablacji minimalnej muszą być równe wierszom Q=8 w `results_20260814_K26v3/matrix/mechanism.tsv`.

Odtworzenie: `./gen_uneven.py --check && bash run_uneven.sh && ./summarize.py` (przebieg 18 minut na stacji roboczej, x86-64, 16 CPU).

## Wynik

Kontrola przeszła: podziały równe dały w DEFAULT i w ablacji minimalnej te same bajty substratu, dopisania publiczne i scalenia co K26v3.

| Rodzina | Podział | Ablacja [B/rek. publ.] | DEFAULT [B/rek. publ.] | Redukcja | Scalenia sum strumieni (ablacja -> DEFAULT) |
|---|---|---:|---:|---:|---|
| F9-R2 | 4+4 (kampania) | 2,250 | 1,125 | 50,0% | 5998 -> 2999 |
| F9-R2 | 6+2 | 2,250 | 1,125 | 50,0% | 5998 -> 2999 |
| F9-R2 | 7+1 | 1,125 | 1,125 | 0,0% | 5998 -> 2999 |
| F9-R1 | 4+4 (kampania) | 2,251 | 1,125 | 50,0% | brak sum |
| F9-R1 | 6+2 | 2,251 | 1,125 | 50,0% | brak sum |
| F9-R1 | 7+1 | 2,251 | 1,125 | 50,0% | brak sum |
| F9-X | 2+2+2+2 (kampania) | 13,501 | 5,626 | 58,3% | 17980 -> 4496 |
| F9-X | 3+3+1+1 | 11,251 | 5,626 | 50,0% | 17980 -> 4496 |
| F9-X | 5+1+1+1 | 10,127 | 5,626 | 44,4% | 17980 -> 4496 |

## Wnioski

1. **Redukcja zapisu zależy od podziału w F9-R2 i F9-X, a w F9-R1 nie.** W F9-R2 postać użyta przez jeden monitor nie ma substratu w ablacji, więc przy 7+1 zapis się nie zmienia (0,0%, poniżej progu 40% kampanii). W F9-R1 ablacja zapisuje substrat także dla postaci pojedynczej (8992 dopisania = 2 x 4496 przy 7+1), więc redukcja zostaje 50,0%. W F9-X redukcja maleje z 58,3% do 44,4%, ale zostaje powyżej progu.
2. **Wartości z tabeli 3 artykułu są górną granicą dla danego Q w F9-R2 i F9-X.** Podział równy jest dla tych rodzin najkorzystniejszy spośród zbadanych.
3. **Liczba scaleń sum strumieni nie zależy od podziału.** R2 zmniejsza ją o połowę w F9-R2 i z 17980 do 4496 w F9-X przy każdym podziale, także wtedy, gdy zapis się nie zmienia.
4. Wyjaśnienie, dlaczego F9-R1 materializuje postać pojedynczą, a F9-R2 nie, opiera się na licznikach, nie na zrzutach planu. Prawdopodobna przyczyna to odwołanie pola monitora F9-R1 do własnego strumienia (`m1[0]*m1[0]`, docstring `monitor_select` w generatorze); nie sprawdzono tego osobno.

## Ograniczenia

Tylko liczniki deterministyczne, bez pomiaru czasu i bez Flinka. Jedna wartość Q i po dwa nierówne podziały na rodzinę. Wynik nie zmienia werdyktu K26v3 ani R593; jest analizą post hoc i tak ma być opisany w każdym tekście, który go cytuje.
