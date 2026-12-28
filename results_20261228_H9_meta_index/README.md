# H9: wpływ pliku `.meta` strumieni w pamięci na cenę czasową - pomiar orientacyjny

Pomiar z 2026-12-28, zrobiony przed wydaniem silnika 0.1.18 (retractordb #735). Nie jest kampanią: nie miał predeklaracji i biegł na x86-64 pod WSL2, a nie na pi400. Służy do zaplanowania powtórki H9 i **nie jest źródłem liczb do artykułu**.

## Pytanie

Do wydania 0.1.17 silnik zapisywał na dysku indeks `NULL` strumieni w pamięci (`SUBSTRAT 'memory'`, `VOLATILE`), czyli plik `.meta` bez pliku danych. Przy każdym rekordzie otwierał go, dopisywał i zamykał. Od 0.1.18 indeks istnieje tylko w pamięci (retractordb #711, commit `731aa320830f0d4df2817e43add2b91032c2d507`). Substraty wszystkich trzech rodzin H9 są w pamięci, więc zmiana dotyka mierzonego czasu. Jaka część ceny czasowej z K26v3 pochodzi z tego zapisu i czy próg 1,05 nadal jest spełniony?

## Procedura

- Silnik `9732a1c769f3e3c559930411af033ddc638df623` w ośmiu wariantach: cztery profile H9 i indeks w pliku (`OFF`) albo w pamięci (`ON`). Buduje je [build_variants.sh](build_variants.sh); GCC 15.2, Release, `RDB_BENCH_PROBE=ON`.
- Plany i dane główne z [R593 H9](../results_20261103_R593_H9/), `-m 3000` dla F9-R2 i `-m 6000` dla pozostałych. Katalog roboczy na tmpfs.
- Tryb szybki (`-f`): Q = 1, 2, 8 i 32, 40 bloków, jeden rdzeń, losowa kolejność komórek w bloku. Surowe mediany: [fast.tsv](fast.tsv).
- Tempo rzeczywiste: Q = 8, 6 bloków. Surowe mediany: [paced.tsv](paced.tsv). Kolumna `meta_without_data` jest w tym pliku pusta, bo skrypt roboczy nie liczył w tym trybie plików `.meta`; `measure.py` liczy je w obu.
- Cena to mediana czasu slotu w `DEFAULT` podzielona przez medianę w minimalnej ablacji rodziny. 95% CI z bootstrapu bloków parami, 4000 replikacji.

## Wynik

Tryb szybki, Q = 1, 2 i 8, obok wynik K26v3 z pi400:

| Rodzina | Q | K26v3 (pi400) | Indeks w pliku | Indeks w pamięci |
|---|---:|---:|---:|---:|
| F9-R2 | 1 | 0,997 | 1,002 [0,993; 1,008] | 0,999 [0,992; 1,005] |
| F9-R2 | 2 | 0,994 | 1,005 [0,998; 1,012] | 1,001 [0,994; 1,008] |
| F9-R2 | 8 | 0,917 | 0,917 [0,909; 0,924] | 0,981 [0,976; 0,987] |
| F9-R1 | 1 | 1,630 | 1,716 [1,700; 1,729] | 1,034 [1,027; 1,040] |
| F9-R1 | 2 | 1,299 | 1,370 [1,360; 1,382] | 1,020 [1,012; 1,026] |
| F9-R1 | 8 | 0,980 | 0,998 [0,991; 1,007] | 0,994 [0,989; 1,003] |
| F9-X | 1 | 1,477 | 1,576 [1,568; 1,591] | 1,049 [1,045; 1,054] |
| F9-X | 2 | 1,296 | 1,347 [1,336; 1,356] | 1,026 [1,015; 1,037] |
| F9-X | 8 | 0,740 | 0,739 [0,735; 0,743] | 0,948 [0,941; 0,954] |

Tempo rzeczywiste, Q = 8:

| Rodzina | Indeks w pliku | Indeks w pamięci |
|---|---:|---:|
| F9-R2 | 0,952 [0,910; 0,970] | 0,973 [0,949; 1,005] |
| F9-R1 | 1,017 [1,006; 1,063] | 0,988 [0,968; 1,052] |
| F9-X | 0,776 [0,756; 0,820] | 0,932 [0,918; 0,957] |

Pełne tabele, razem z Q = 32 i ceną średniej, wypisuje `summarize.py`.

**Liczniki i dane bez zmian.** W 84 komórkach P6 wariant z indeksem w pamięci daje 4274 pliki. Z 4604 plików archiwum [r593_gates_rdb.tar.gz](../artifacts/R593/r593_gates_rdb.tar.gz) 4264 są równe bajt w bajt, razem z licznikami `LOGICAL` i `WORK`. Brakuje 330 plików `.meta` bez danych, a 10 plików `.desc` ma inną nazwę i tę samą treść (retractordb #280). Żaden wspólny plik nie ma innej treści.

## Wnioski

- Redukcja logicznych bajtów zapisu się nie zmienia, bo liczniki są te same.
- Przy Q = 8 punktowa cena jest niższa niż 1,05 w trzech rodzinach. W trybie szybkim cały przedział mieści się pod progiem; w tempie rzeczywistym górna granica F9-R1 to 1,052 przy zaledwie sześciu blokach.
- Zysk czasu w F9-R2 i F9-X oraz strata przy Q = 1 i 2 w większości znikają. Pochodziły głównie z zapisu `.meta` przy każdym rekordzie, a nie z obliczeń.
- Indeks w pliku daje na x86-64 ceny bliskie pi400, więc tryb szybki nadaje się na sondę przed kampanią. Nie zastępuje pomiaru na pi400.

## Jak powtórzyć

```bash
export ENGINE=<klon retractordb na 9732a1c7> TOOLCHAIN=<conan_toolchain.cmake> VARIANTS=<katalog na osiem buildów>
./build_variants.sh
./measure.py fast 40 Q1,Q2,Q8,Q32 /tmp/fast.tsv     # ok. 4 minuty
./measure.py paced 6 Q8 /tmp/paced.tsv              # ok. 90 sekund
./summarize.py fast.tsv && ./summarize.py paced.tsv # tabele z zachowanych danych
```

Od wersji 0.1.18 opcji `RDB_MEMORY_INDEX_IN_RAM` nie ma, więc wariant `OFF` można zbudować tylko z podanej rewizji. Zachowane dane zebrały robocze skrypty o tym samym układzie i tych samych poleceniach silnika; `measure.py` łączy je w jeden program.

## Do powtórzenia na pi400

Czasy trzech pomiarów pochodzą z silników, które zapisywały `.meta` strumieni w pamięci. Na 0.1.18 wymagają powtórki z kryteriami zapisanymi przed pomiarem:

| Pomiar | Źródło obecnych liczb | Zakres |
|---|---|---|
| H9 | [K26v3](../results_20260814_K26v3/), [R593](../results_20261103_R593_H9/) | cztery profile, Q = 1, 2, 4, 8, 16, 32, 20 bloków: 1440 przebiegów; w R593 240 przebiegów zajęło 8,5 godziny |
| K6c | [K6c](../results_20260730_K6c/) | czasy planów z `SUBSTRAT 'memory'`, w tym W9 |
| 360 Hz | [R648 K18e](../results_20261124_R648_K18e/) | opóźnienie i udział w slocie na silniku artefaktu |
