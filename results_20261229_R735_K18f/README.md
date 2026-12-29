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

## Wynik

**POTWIERDZONY 2026-12-29** - wszystkie trzy warunki z kryteriów zachodzą na `master@6d2fabdd43894f4a67e7e42e660a912016586b82`. Oba pomiary wykonano raz, bez powtórzeń. Binarka to Release-Probe z `/home/michal/R735` (SHA-256 `xretractor` `a10fab7a26137d1b32c699e19eeabbb6fcab0ee90f559482ea7e3f6d054b304e`, `xqry` `1803a434aa725e73ce3b1f1502009fcee3ce4a6399bab59dfd879b43df918b50`, `xtrdb` `cd4a5e336b7957343240f4263e0cc3477e28868fb6bccd66b39c206846b02c47`; `xretractor` w `~/.local/bin` bajt w bajt równy buildowi).

1. **exactness/replay** (`exactness/`, commit `4f58765dd95dc1a815b4a0ce4407bd7e42236974`): dwa przebiegi, 67 plików, 51 identycznych bitowo, 16 plików `.meta` identycznych po pominięciu czasu utworzenia, zero różnic.
2. **round-trip**: `a2 == a` i `b2 == b` bez rekordu zastępczego, `c[2i] == b[i]`, `c[2i+1] == a[i]`; rekordy a=19 999, b=19 999, c=39 994, a2=19 996, b2=19 997, przy wymaganych co najmniej 19 990.
3. **360 Hz** (`rate_r735k18f/study_01/`, commit `d9ace13af08ebedb241f0226af0a24e7e74c3aae`): 19 999 interwałów w sondzie bez dziury, jeden klient `xqry` z pustym `xqry_1.err`, harness zakończony sukcesem, governor `performance`, `throttled=0x0` przed badaniem i po nim.

Opisowo, poza kryteriami: `replay_artifacts.txt`, `replay_hashes_run1.txt`, `replay_hashes_run2.txt`, `configuration.sha256` i `roundtrip_compare.txt` są bajt w bajt równe plikom R648 K18e na `7e5659f4`. Wartości strumieni nie zmieniły się więc między tymi rewizjami.

### Czasy - opisowo, jeden przebieg na każdej rewizji

| Metryka | K18 `bc37186` | R593 K18 `dfcc42d2` | R593 K18b `e389edd3` | R618 K18c `16c516f9` | R631 K18d `758be53b` | R648 K18e `7e5659f4` | R735 K18f `6d2fabdd` |
|---|---|---|---|---|---|---|---|
| E1 mediana | 1312,4 µs | 885,7 µs | 916,4 µs | 851,6 µs | 870,6 µs | 864,4 µs | 265,9 µs |
| E1 p99 | 1617,9 µs | 1105,6 µs | 1115,7 µs | 1064,8 µs | 1075,7 µs | 1075,9 µs | 424,7 µs |
| E1 max | 1838,5 µs | 1303,0 µs | 1284,8 µs | 1225,9 µs | 1257,0 µs | 1200,3 µs | 524,0 µs |
| max E1 / budżet 2777,8 µs | - | 46,9% | 46,3% | 44,1% | 45,3% | 43,2% | 18,9% |
| queue-emission mediana | 1372,8 µs | 937,2 µs | 970,8 µs | 906,6 µs | 925,6 µs | 919,6 µs | 313,8 µs |
| queue-emission p99 | 1718,6 µs | 1211,1 µs | 1215,0 µs | 1168,8 µs | 1177,7 µs | 1182,9 µs | 531,6 µs |
| queue-emission p99,9 | 1832,5 µs | 1291,4 µs | 1276,5 µs | 1229,4 µs | 1240,5 µs | 1243,5 µs | 595,7 µs |
| queue-emission max | 1944,0 µs | 1420,3 µs | 1426,1 µs | 1351,5 µs | 1372,4 µs | 1363,7 µs | 686,8 µs |
| max queue-emission / budżet 2777,8 µs | 70,0% | 51,1% | 51,3% | 48,7% | 49,4% | 49,1% | 24,7% |
| wake_lag mediana / max | 20,7 / 54,3 µs | 22,2 / 71,2 µs | 22,3 / 69,6 µs | 22,3 / 106,0 µs | 22,7 / 73,6 µs | 22,7 / 122,9 µs | 21,6 / 68,7 µs |

Wobec R648 K18e mediana E1 jest niższa o 69%, p99 o 61%, a maksimum o 56%. Opóźnienie emisji do kolejki jest niższe o 66% w medianie i o 50% w maksimum. Mediana spóźnienia pobudki zmieniła się o 1,1 µs. Zgodnie z kryteriami raport nie przypisuje tej różnicy silnikowi: to jeden przebieg na każdej rewizji, a między nimi zmieniły się też Boost (1.91.0 na 1.92.0) i wydanie kompilatora. Zmiany silnika na mierzonej ścieżce wymienia początek tego pliku.

### Przebieg

Exactness: 2026-12-29 od 14:43:45, zebrane jednym logowaniem o 14:51:13. Badanie 360 Hz: od 14:52:10 do 14:53:07. W trakcie obu pomiarów nikt poza nadzorcą nie łączył się z workerem. Kopie 15 plików `exactness/` na workerze porównano sumami z commitem i usunięto przed badaniem 360 Hz. Nadzorca wypchnął najpierw commit z samym manifestem (`5eb3022b53e3eda2625d300ce3a5680e96359cd5`), a potem zastąpił go wymuszonym pushem commitu badania. Odstępstw od planu nie było.
