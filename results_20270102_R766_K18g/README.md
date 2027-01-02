# R766 K18g - kotwica 360 Hz na silniku 0.1.19

Predeklaracja z 2027-01-02, zapisana i wypchnięta przed pierwszym przebiegiem. Pomiar powtarza R735 K18f (`results_20261229_R735_K18f/`, silnik 0.1.18) na wydaniu 0.1.19, czyli na silniku `803599b27377e04c0ff7848330a44ca996a6cc04` (tag `v0.1.19`, gałąź `master`). Nie poprawia i nie zastępuje wcześniejszych pomiarów K18...K18f: każdy zostaje wynikiem swojej rewizji. Artykuł nie podaje tych liczb; potrzebuje ich `MANIFEST.md` §3 w `rdb-artifact`, bo artefakt ma wskazywać silnik 0.1.19.

Powód pomiaru: artykuł i artefakt przechodzą na wydanie 0.1.19 z powodu błędu retractordb #766, opisanego w predeklaracji H9 (`results_20270102_R766_H9/README.md`). Wynik R735 K18f był potwierdzony i nie jest powodem powtórki.

## Kryteria - zapisane przed pomiarem

Takie same jak w R735 K18f. Wynik jest **POTWIERDZONY**, gdy wszystkie trzy warunki zachodzą jednocześnie:

1. **exactness/replay**: dwa przebiegi potoku 17 strumieni tworzą ten sam zbiór 67 plików artefaktów; dane, deskryptory i cienie są bitowo identyczne, pliki `.meta` identyczne po pominięciu 8-bajtowego czasu utworzenia (część porównawcza `run.sh` bez zmian);
2. **round-trip**: `a2 == a` i `b2 == b` na wspólnych prefiksach, bez rekordu zastępczego, z prefiksami co najmniej `samples - 10`; `c[2i] == b[i]`, `c[2i+1] == a[i]`;
3. **360 Hz**: jeden przebieg (`config/campaign_rate_r766k18g.csv` = wiersz K18 `1,360,1,20000`), sonda z dokładnie 19 999 interwałami (`validate_probe_csv`: żaden rekord nie zaginął), jeden klient `xqry`, harness kończy się sukcesem.

Każdy inny wynik jest niepotwierdzony i idzie do człowieka z surowymi danymi; nie jest powtarzany ani poprawiany po cichu.

**Czas jest opisowy, bez progu.** Raport podaje E1 (mediana, p99, max), opóźnienie emisji do kolejki (mediana, p99, p99,9, max), medianę i maksimum spóźnienia pobudki oraz udział maksimum w budżecie slotu 2777,8 µs, obok wartości K18...K18f. Jeden przebieg nie wystarcza do przypisania różnicy silnikowi i raport jej tak nie nazywa.

## Co było wiadomo przed pomiarem

- R735 K18f na 0.1.18: wszystkie trzy warunki spełnione, E1 mediana 265,9 µs, p99 424,7 µs, maksimum 524,0 µs; opóźnienie emisji mediana 313,8 µs, p99 531,6 µs, p99,9 595,7 µs, maksimum 686,8 µs (24,7% budżetu slotu); spóźnienie pobudki 21,6 µs i 68,7 µs.
- Próba `run.sh` na PC, z binarką 0.1.19 i pełną liczbą próbek, spełniła warunki 1 i 2. Listy plików i sumy obu przebiegów, porównanie i wynik round-trip są bajt w bajt równe plikom R735 K18f z workera. Próba biegła w osobnym repozytorium roboczym i nie jest wynikiem.

## Różnice wobec R735 K18f

| Element | R735 K18f | R766 K18g | Powód |
|---|---|---|---|
| Silnik | `master@6d2fabdd` (0.1.18) | `master@803599b2` (0.1.19) | przedmiot pomiaru |
| Gałąź wyników | `experiment/20261229_R735` | `experiment/20270102_R766` | gałąź tej kampanii |
| Repozytorium kodu na workerze | `/home/michal/R735` | `/home/michal/R766` | osobny klon na rewizję |
| Kampania wykonawcza | `config/campaign_rate_r735k18f.csv` | `config/campaign_rate_r766k18g.csv`, ta sama treść | osobny identyfikator |
| Plan 360 Hz i dane `examples/ecg/rec205/` | - | te same bajt w bajt | - |
| Biblioteka C workera | `libc6` `2.39-0ubuntu8.13` | `libc6` `2.39-0ubuntu8.14` | automatyczna aktualizacja z 2026-12-31, po pomiarach R735 |

`run.sh` jest kopią `results_20261229_R735_K18f/run.sh`; zmienione są tylko pin, gałąź wyników, nagłówek i tekst pomocy. Plany `config/exactness-*.rql` są bajt w bajt równe, a dowód migracji `config/migration.tsv`, policzony od nowa na binarce 0.1.19, jest równy plikowi R735 K18f. Wydruki `-c` trzech planów nie zmieniły się więc między wydaniami.

## Uruchomienie

Na workerze silnik jest zbudowany z gałęzi `master` na tagu `v0.1.19` (`scripts/buildrdb.sh conan ninja probe`, `cmake --install build/Release-Probe`):

```bash
./results_20270102_R766_K18g/run.sh --code-repo /home/michal/R766 --preflight-only
./results_20270102_R766_K18g/run.sh --code-repo /home/michal/R766
```

Na nadzorcy, po zatwierdzeniu exactness/replay:

```bash
./start_supervisor.sh rate_r766k18g \
  --experiment-id 20270102_R766_K18g \
  --experiment-branch experiment/20270102_R766 \
  --code-branch master \
  --code-repo <klon silnika na v0.1.19> \
  --worker 192.168.88.13 \
  --worker-code-repo /home/michal/R766 \
  --skip-build
```

W trakcie obu pomiarów nikt poza nadzorcą nie łączy się z workerem.
