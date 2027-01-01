# Artefakty kampanii

Dowody objętościowe czterech kampanii łuku H9, trzymane **w repozytorium**,
żeby przetrwały zmianę maszyny. Powstał 2026-08-16, gdy te pliki leżały luzem
w katalogach domowych hosta i workera.

Reguła nadrzędna jest w [`../README.md`](../README.md), sekcja „Artefakty poza
gitem — gdzie wolno pisać": aparatura nie pisze do katalogu domowego, a to, co
wytworzy, ma trafić pod kontrolę repozytorium.

## Postać przechowywania

Drzewa katalogów są spakowane, bo kompresują się 20-krotnie (bramki RDB:
27 MB → 1,3 MB). Rozpakowywać **poza repozytorium**:

```bash
tar xzf artifacts/K26v3/k26v3_gates_rdb.tar.gz -C /tmp
```

Spakowane trzymają tylko oryginalne drzewa; archiwa sond P8 (`*_archives/`)
zostają w postaci, w jakiej wyszły z workera, bo są już skompresowane.

**Rozpakowanych kopii archiwów P8 tu nie ma i nie ma ich odtwarzać do
repozytorium.** Poprzednie `k26v3_p9/raw/` i `k26v2_p9/raw/` (2 × 659 MB) były
bajtowo tym samym co archiwa — sprawdzono sumą sum przed usunięciem. Wejścia
werdyktu (`*_p9/matrix/`) zostają, bo są małe i to one karmią `verdict.py`.

## Mapa

| Katalog | Kampania | Werdykt | Co zawiera |
|---|---|---|---|
| `K23v2/` | K23 iteracja 2, `results_20260808_K23v2/` | brak — `apparatus` | bramki Flinka; `k23v2_worker_evidence` = bramki i kalibracja odzyskane z workera 2026-08-16, **jedyna kopia** |
| `K26/` | K26, `results_20260809_K26/` | brak — `apparatus` | bramki, kalibracja; `k26_p8_partial` = 9/480 komórek sprzed awarii SSH, **jedyna kopia** |
| `K26v2/` | K26v2, `results_20260810_K26v2/` | **BRAK WERDYKTU** | archiwa pełnej macierzy 1440/1440, bramki, kalibracja, dowody STOP-8, wejścia werdyktu |
| `K26v3/` | K26v3, `results_20260814_K26v3/` | **H9 WSPARTA, `Q=8`, 3/3** | archiwa P8, bramki P6, kalibracja P7, `k26v3_control/`, wejścia werdyktu |
| `R593/` | powtórka kontrolna #593 na `dfcc42d2`, `results_20261103_R593_H9/` i `results_20261103_R593_K6c/` | H9 `Q=8` **POTWIERDZONA 3/3** (`R593_H9.md`); K6c A=0, B=12, C=1 | archiwa P8 H9 (`archives/`), bramki P6 (`r593_gates_rdb.tar.gz`), oś czasu P8 (`r593_control/`), logi workera z budowy profili, P6 i badań K6c (`r593_worker_logs.tar.gz`), wydruk analizy (`r593_analyze.log`); `k18_build/` = log i kod wyjścia budowy binarki Release-Probe pomiaru R593 K18 na workerze (`results_20261104_R593_K18/`); `k6c_raw/` = surowe `raw.tar.gz` siedmiu badań K6c i ich sumy `raw.sha256`; sześć w git (wyjątki w `.gitignore`, decyzja 2026-11-04), W8 (162 MB) **poza git**, tylko na hoście |
| `R735/` | silnik wydania 0.1.18 (`6d2fabdd`, retractordb #735): `results_20261229_R735_H9/`, `results_20261229_R735_K6c/`, `results_20261229_R735_K18f/`; pomiar przyczyny zmiany cen na `9732a1c7`: `results_20261231_R735_meta/` | H9 `Q=8` **WSPARTA 3/3**; K6c A=0, B=13, C=0; 360 Hz potwierdzone; zapis `.meta` jako przyczyna zmiany cen **POTWIERDZONY** | archiwa P8 H9 z pełnej macierzy (`archives/`), bramki P6 (`r735_gates_rdb.tar.gz`), oś czasu P8 (`r735_control/`), logi workera (`r735_worker_logs.tar.gz`); `k6c_raw/` = surowe `raw.tar.gz` siedmiu badań K6c i ich sumy `raw.sha256`; sześć w git (wyjątki w `.gitignore`, decyzja 2026-12-29), W8 (162 MB) **poza git**, tylko na hoście; `meta/` = surowe przebiegi pomiaru przyczyny (`r735_meta_runs.tar.gz`), oś czasu i logi budowy |
| `NIEREJESTROWANE/` | — | — | `k26v2_explore` — patrz niżej |

## Czego nie wolno

* **`NIEREJESTROWANE/k26v2_explore` nie jest dowodem.** Powstał poza
  predeklaracją, żeby rozstrzygnąć „czy warto powtarzać". Liczb stamtąd nie
  wolno cytować w artykule, planie ani w dokumentach kampanii.
* **Danych różnych kampanii nie wolno łączyć.** Każda ma osobną
  predeklarację; werdykt pełnej macierzy mają K26v3 i R735.
* `K26v3/k26v3_control/chain.log` i logi rodzin **nie są w archiwach P8** —
  archiwum zawiera wyłącznie `F9-*/raw/…` i `RUN_COMPLETE`. To jedyny zapis osi
  czasu P8 i źródło czasów 16 h 09 / 16 h 10 / 16 h 10, na które powołuje się
  `research_plan.md` §14.21. Tak samo `R593/r593_control/` dla powtórki R593
  i `R735/r735_control/` dla kampanii R735.

## Nazwy kont w logach workera

W `R593/r593_worker_logs.tar.gz` i `R735/r735_worker_logs.tar.gz` nazwy kont są od 2027-01-01 zastąpione znacznikiem `XXXX`, takim samym, jakiego lustro recenzenckie używa w tekstach. Lustro podaje archiwa bez redakcji, więc trzeba to zrobić przed dodaniem ich do repozytorium. **Logi z następnych kampanii przepisać tak samo, zanim zostaną spakowane.**

Poza tymi miejscami nic się nie zmieniło: 20 z 31 i 17 z 29 wpisów ma podmienione nazwy, a reszta jest bajt w bajt taka jak przedtem. Nagłówki obu archiwów nie podają już właściciela plików.

| Archiwum | SHA-256 do 2026-12-31 | SHA-256 od 2027-01-01 |
|---|---|---|
| `R593/r593_worker_logs.tar.gz` | `af408c6c496f77d407da5f72186c7037c67f475acbcfb4164685d39590dd704d` | `0e23ff85418508b3097da2527ab906ec3dc954f7326cc3e0c9244fbe2567b282` |
| `R735/r735_worker_logs.tar.gz` | `fff1aa6d5b2a71e626c1a3c5c7b60c90819a4dbbbb273652f3dd5c533f54d783` | `0b4b761b0dd84618cb2c7f1f6b0d790ec65165df1e343279afb21d4a7028bf33` |

## Kontrola spójności

```bash
cd artifacts && sha256sum -c MANIFEST.sha256        # 194 pozycje

# archiwa K26v3 dodatkowo wobec indeksu kampanii w git:
cd K26v3/k26v3_archives && sha256sum -c <(awk 'NR>1 {print $2"  "$1}' \
  ../../../results_20260814_K26v3/K26v3-P8_raw.index.tsv)
```
