# H9 przy Q=8 z nierównym podziałem monitorów - liczniki na silniku 0.1.19

Powtórka [tej samej analizy na silniku 0.1.18](../results_20270101_R735_H9_uneven/README.md) na silniku, który ma przypiąć artefakt: `803599b27377e04c0ff7848330a44ca996a6cc04` (0.1.19, paper-arXiv #12). Analiza powstała post hoc 2026-12-18 na `806a2cce24475acd0bb316af3b95b77cead90db0`.

**Wynik z 2027-01-02: liczniki się nie zmieniły.** Wszystkie 36 plików `cells/<profil>/<plan>/cell.counters` i cała [tabela](summary.tsv) są bajt w bajt równe [wynikom na 0.1.18](../results_20270101_R735_H9_uneven/). Równe podziały zgadzają się też z [macierzą R735 H9](../results_20261229_R735_H9/matrix/mechanism.tsv), bo macierzy R766 w chwili przebiegu jeszcze nie było.

## Po co powtórka

Silnik 0.1.19 naprawia przepisanie R2 (retractordb #766), a nierówne podziały pokazują właśnie wkład R1 i R2 w redukcję bajtów. Plany tej analizy nie powinny się zmienić, bo żadna z sum w jej programach nie leży pod przeplotem, oknem ani reduktorem. Ten przebieg to sprawdza.

## Wynik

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

Co z tego wynika dla R1 i R2, opisuje [README z 2026-12-18](../results_20261218_H9_uneven/README.md#wnioski); te wnioski się nie zmieniają.

## Procedura

Aparatura jest skopiowana z `results_20270101_R735_H9_uneven/`. Zmieniły się w niej tylko trzy rzeczy:

- **Silnik.** [Skrypt pomiarowy](run_uneven.sh) bierze cztery profile H9 z paczek x86-64 `rdb-binaries/803599b27377e04c0ff7848330a44ca996a6cc04` i sprawdza ich sumy z `rdb-artifact/MANIFEST.md` §7. W chwili przebiegu tamten plik opisywał jeszcze paczki 0.1.18, więc skrypt dostał przez zmienną `MANIFEST` jego kopię z wierszami nowych paczek. Te same sumy są w `SHA256SUMS` obok paczek.
- **Katalog odniesienia.** Profile, dane i plany kontrolne pochodzą z [R766 H9](../results_20270102_R766_H9/), a nie z R735 H9. Te pliki są w obu katalogach jednakowe.
- **Kontrola równych podziałów.** `summarize.py` porównuje je z macierzą `matrix/mechanism.tsv` kampanii R766, a dopóki jej nie ma, z macierzą R735. Skrypt wypisuje, której użył.

Dziewięć programów w [`rql/`](rql/) jest bajt w bajt takich samych jak 2026-12-18.

## Jak odtworzyć wynik

W roboczej kopii repozytorium, w tym katalogu, sprawdź plany i przelicz tabelę z zachowanych liczników. Skrypt `summarize.py` nadpisuje `summary.tsv`.

```bash
python3 gen_uneven.py --check
cp summary.tsv summary.original.tsv
python3 summarize.py
cmp summary.original.tsv summary.tsv
```

Aby zebrać liczniki od nowa, uruchom w osobnej kopii `bash run_uneven.sh` przed `python3 summarize.py`. Skrypt zastępuje katalog `cells/`. Paczek szuka w `$HOME/github/rdb-binaries`, a manifestu w `$HOME/github/rdb-artifact/MANIFEST.md`; inne miejsca podają zmienne `BIN_REPO` i `MANIFEST`. 36 przebiegów na stacji x86-64 z 16 CPU zajęło 18 minut.

## Ograniczenia

Są takie jak 2026-12-18: tylko liczniki, bez czasu i bez Flinka, po dwa nierówne podziały na rodzinę. Analiza jest post hoc i nie zmienia werdyktu żadnej kampanii H9.
