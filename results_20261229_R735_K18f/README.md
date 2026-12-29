# R735 K18f - kotwica 360 Hz na silniku 0.1.18

Predeklaracja z 2026-12-29, zapisana i wypchnięta przed pierwszym przebiegiem. Pomiar powtarza R648 K18e (`results_20261124_R648_K18e/`, silnik `7e5659f4`) na silniku `6d2fabdd43894f4a67e7e42e660a912016586b82` (kandydat wydania 0.1.18, `master`), w ramach retractordb #735. Nie poprawia i nie zastępuje wcześniejszych pomiarów K18...K18e: każdy zostaje wynikiem swojej rewizji. Artykuł nie podaje tych liczb; potrzebuje ich `MANIFEST.md` §3 w `rdb-artifact`, bo artefakt ma wskazywać silnik 0.1.18.

Powód pomiaru: między `7e5659f4` a kandydatem w `src/` zmieniły się 104 pliki. Mierzonej ścieżki dotykają #711 (indeks `NULL` strumieni w pamięci nie jest już zapisywany na dysk), #280 (kolejność węzłów planu przy równym interwale) oraz #410 i #732 (limit czasu zajęcia muteksu kolejek IPC, ważny dla opóźnienia emisji do klienta).

## Kryteria - zapisane przed pomiarem

Takie same jak w R648 K18e. Wynik jest **POTWIERDZONY**, gdy wszystkie trzy warunki zachodzą jednocześnie:

1. **exactness/replay**: dwa przebiegi potoku 17 strumieni tworzą ten sam zbiór 67 plików artefaktów; dane, deskryptory i cienie są bitowo identyczne, pliki `.meta` identyczne po pominięciu 8-bajtowego czasu utworzenia (część porównawcza `run.sh` bez zmian);
2. **round-trip**: `a2 == a` i `b2 == b` na wspólnych prefiksach, bez rekordu zastępczego, z prefiksami co najmniej `samples - 10`; `c[2i] == b[i]`, `c[2i+1] == a[i]`;
3. **360 Hz**: jeden przebieg (`config/campaign_rate_r735k18f.csv` = wiersz K18 `1,360,1,20000`), sonda z dokładnie 19 999 interwałami (`validate_probe_csv`: żaden rekord nie zaginął), jeden klient `xqry`, harness kończy się sukcesem.

Każdy inny wynik jest niepotwierdzony i idzie do człowieka z surowymi danymi; nie jest powtarzany ani poprawiany po cichu.

**Czas jest opisowy, bez progu.** Raport podaje E1 (mediana, p99, max), opóźnienie emisji do kolejki (mediana, p99, p99,9, max), medianę i maksimum spóźnienia pobudki oraz udział maksimum w budżecie slotu 2777,8 µs, obok wartości K18...K18e. Jeden przebieg nie wystarcza do przypisania różnicy silnikowi i raport jej tak nie nazywa.

## Różnice wobec R648 K18e

| Element | R648 K18e | R735 K18f | Powód |
|---|---|---|---|
| Silnik | `dev/muro@7e5659f4` | `master@6d2fabdd` | przedmiot pomiaru |
| Gałąź wyników | `experiment/20261124_R648` | `experiment/20261229_R735` | gałąź kampanii #735 |
| Repozytorium kodu na workerze | `/home/michal/R648` | `/home/michal/R735` | osobny klon na rewizję |
| Kampania wykonawcza | `config/campaign_rate_r648k18e.csv` | `config/campaign_rate_r735k18f.csv`, ta sama treść | osobny identyfikator |
| Plan 360 Hz | `rec205-detect.rql` `8c03d005…` | `rec205-detect.rql` `be955c30…` | #659: dwie deklaracje współczynników mają słowo `LOOP` i nowy komentarz |
| Kompilator workera | gcc-14 `14.2.0-4ubuntu2~24.04.1` | gcc-14 `14.2.0-4ubuntu2~24.04.2` | aktualizacja systemu z 2026-12-29 |

Harness bierze plan 360 Hz z repozytorium silnika, więc jego tekst idzie za rewizją. `LOOP` zmienia zachowanie tylko przy `-u` (koniec przebiegu na końcu źródła), którego pomiar nie używa. Na kandydacie stary i nowy tekst dają bajt w bajt ten sam wydruk `-c`; dane wejściowe `examples/ecg/rec205/` (`rec205`, `bp_coef.txt`, `d_coef.txt`) nie zmieniły się od `7e5659f4`.

`run.sh` jest kopią `results_20261124_R648_K18e/run.sh`; zmienione są tylko pin, gałąź kodu, gałąź wyników i tekst pomocy. Plany `config/exactness-*.rql` są bajt w bajt równe planom R648 K18e. Dowód migracji `config/migration.tsv` liczy `config/migration_evidence.py`; na binarce `7e5659f4` skrypt odtwarza plik R648 K18e bajt w bajt. Na kandydacie wydruk `-c` planu replay ma inną sumę niż na `7e5659f4` z dwóch powodów: #280 zmienia kolejność węzłów, a wydruk podaje teraz wymiar tablicy (`INTEGER[25]` zamiast `INTEGER`). Po posortowaniu wierszy zostają tylko te wymiary. Oba plany round-trip mają sumy bez zmian, a wydruk przed migracją i po niej jest ten sam.

## Uruchomienie

Na workerze silnik jest zbudowany z gałęzi `master` = kandydat (`scripts/buildrdb.sh conan ninja probe`, `cmake --install build/Release-Probe`):

```bash
./results_20261229_R735_K18f/run.sh --code-repo /home/michal/R735 --preflight-only
./results_20261229_R735_K18f/run.sh --code-repo /home/michal/R735
```

Na nadzorcy, po zatwierdzeniu exactness/replay:

```bash
./start_supervisor.sh rate_r735k18f \
  --experiment-id 20261229_R735_K18f \
  --experiment-branch experiment/20261229_R735 \
  --code-branch master \
  --code-repo /home/michal/github/retractordb/build/issue735/silnik-R735 \
  --worker 192.168.88.13 \
  --worker-code-repo /home/michal/R735 \
  --skip-build
```

W trakcie obu pomiarów nikt poza nadzorcą nie łączy się z workerem.
