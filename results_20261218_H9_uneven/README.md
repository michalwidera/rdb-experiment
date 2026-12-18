# H9 przy Q=8 z nierównym podziałem monitorów - analiza post hoc

W kampanii K26v3 monitory były rozdzielone po równo między postacie zapytania. W analizie z 18.12.2026 powtórzyliśmy podział z kampanii i sprawdziliśmy dwa nierówne podziały w każdej rodzinie. Te dodatkowe porównania wykraczają poza prerejestrację.

## Pytanie

Jak przy Q=8 zmienia się oszczędność zapisu, gdy zmieniamy liczbę monitorów przypisanych do każdej postaci zapytania? Dla każdej rodziny porównujemy liczbę logicznych bajtów substratu na rekord publiczny w `DEFAULT` i w minimalnej ablacji.

## Procedura

- [Generator](gen_uneven.py) zmienia wyłącznie przypisanie ośmiu monitorów do postaci. W F9-R2 i F9-R1 sprawdzamy 4+4, 6+2 i 7+1, a w F9-X kolejno 2+2+2+2, 3+3+1+1 i 5+1+1+1 w ustalonej kolejności postaci W1, W4, W2, W3. Opcja `--check` porównuje dziewięć programów z generatorem, a po pominięciu pierwszego wiersza z opisem podziału porównuje też trzy programy kontrolne z [planami H9](../results_20261103_R593_H9/rql/).
- [Skrypt pomiarowy](run_uneven.sh) wykonuje każdy program na danych głównych w [czterech profilach H9](../results_20261103_R593_H9/profiles.tsv) zgodnie z procedurą P6. Ustawia `RDB_BENCH_LOGICAL=1 RDB_BENCH_WORK=1` i używa opcji `-r -k` oraz `-m 3000` dla F9-R2 lub `-m 6000` dla pozostałych rodzin. Sprawdza SHA-256 i `--build-info` pakietów silnika `806a2cce24475acd0bb316af3b95b77cead90db0`. Zapisuje liczniki w `cells/<profil>/<plan>/cell.counters`.
- [Podsumowanie](summarize.py) korzysta z funkcji `verdict.metric` i `verdict.reduction` z H9. Dla równych podziałów porównuje bajty substratu, dopisania publiczne i scalenia w `DEFAULT` oraz minimalnej ablacji z [macierzą K26v3](../results_20260814_K26v3/matrix/mechanism.tsv) przy Q=8.

### Jak odtworzyć wynik

W roboczej kopii repozytorium przejdź do katalogu `results_20261218_H9_uneven`. Aby sprawdzić plany i przeliczyć [tabelę](summary.tsv) z zachowanych liczników, wykonaj poniższe polecenia. Skrypt `summarize.py` nadpisuje `summary.tsv`.

```bash
python3 gen_uneven.py --check
cp summary.tsv summary.original.tsv
python3 summarize.py
cmp summary.original.tsv summary.tsv
```

Aby ponownie zebrać liczniki we wszystkich 36 przebiegach, w osobnej kopii uruchom `bash run_uneven.sh` przed `python3 summarize.py`. Skrypt pomiarowy zastępuje katalog `cells/`. Domyślnie szuka pakietów w `$HOME/github/rdb-binaries` i manifestu w `$HOME/github/rdb-artifact/MANIFEST.md`. Inne ścieżki można podać w zmiennych `BIN_REPO` i `MANIFEST`. Na stacji x86-64 z 16 CPU przebiegi zajęły 18 minut.

## Wynik

Dla każdego z trzech równych podziałów liczniki zgadzają się z K26v3. Redukcję w procentach obliczamy z całkowitych liczników w `summary.tsv` według wzoru `100 * (1 - (default_bytes / default_public) / (ablation_bytes / ablation_public))`. Zaokrąglamy dopiero wynik każdego obliczenia.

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

**F9-R2.** Przy 4+4 i 6+2 R2 zmniejsza zapis o połowę. Przy [7+1](rql/F9_R2_Q8_7x1.rql#L12-L21) siedem monitorów już w ablacji korzysta ze wspólnego wyniku, a ósmy sam oblicza normę nad `B+A`. Po włączeniu R2 wszystkie korzystają ze wspólnego wyniku. [Oba profile](summary.tsv#L4) zapisują 26 991 B na 23 992 dopisania publiczne. Oszczędność zapisu wynosi więc 0,0%, choć liczba scaleń spada z 5 998 do 2 999 tak jak przy pozostałych podziałach.

**F9-R1.** Oszczędności są równe dopiero po zaokrągleniu do 50,0%. Dla 4+4, 6+2 i 7+1 wynoszą odpowiednio 50,000002%, 50,005564% i 50,008345%. [Minimalna ablacja](summary.tsv#L5-L7) zapisuje za każdym razem 80 928 B, ale liczba dopisań publicznych maleje z 35 960 przez 35 956 do 35 954. W `DEFAULT` zapis wynosi zawsze 40 473 B na 35 968 dopisań.

W [planie 7+1](rql/F9_R1_Q8_7x1.rql#L12-L21) w profilu `NO_R1_FACTOR` na [8 992 dopisania do substratów](cells/NO_R1_FACTOR/F9_R1_Q8_7x1/cell.counters#L1) składają się dwa przesunięcia (`A>2` daje 2 997 rekordów, `B>1` daje 1 498) i przeplot (`A#B` daje 4 497). Liczba 4 496 dotyczy publicznego wyjścia `m8` po przesunięciu przeplotu o trzy pozycje.

Plik `cell.counters` podaje sumę dopisań. Aby sprawdzić jej składniki, w osobnym katalogu z podkatalogiem `temp/` umieść program oraz pliki `cur.txt` i `vib.txt` z [danych H9](../results_20261103_R593_H9/data/main/). Użyj programu `xretractor` z pakietu `NO_R1_FACTOR`. Poniższe polecenia pokazują plan i odczytują liczbę rekordów w trzech substratach oraz na wyjściu `m8`. W tym przebiegu na Linuksie x86-64 każdy z czterech plików metadanych zawiera jeden wpis.

```bash
RDB_BENCH_PLAN=1 xretractor F9_R1_Q8_7x1.rql -c
RDB_BENCH_LOGICAL=1 RDB_BENCH_WORK=1 xretractor F9_R1_Q8_7x1.rql -m 6000 -r -k -f -a
for file in temp/STREAM_*.meta temp/m8.meta; do
    printf '%s ' "$file"
    od -An -j9 -N8 -tu8 "$file"
done
```

**F9-X.** Spośród trzech sprawdzonych podziałów największą oszczędność zapisu dał podział 2+2+2+2 (58,3%). Przy 3+3+1+1 oszczędność spadła do 50,0%, a przy 5+1+1+1 do 44,4%. [Tabela wyników](summary.tsv#L8-L10) porównuje profil bez obu reguł z `DEFAULT`. Spadek liczby scaleń z 17 980 do 4 496 wynika z **łącznego działania R1 i R2**.

Każdy z trzech podziałów daje poniższe wartości pola `add: scalenia` w wierszu `WORK`. Odsyłacze prowadzą do liczników dla 5+1+1+1.

| Profil | Włączone reguły | Scalenia sum strumieni |
|---|---|---:|
| [`NO_R1_NO_R2`](cells/NO_R1_NO_R2/F9_X_Q8_5x1x1x1/cell.counters#L2) | żadna z dwóch | 17 980 |
| [`NO_R2_CANON`](cells/NO_R2_CANON/F9_X_Q8_5x1x1x1/cell.counters#L2) | tylko R1 | 8 992 |
| [`NO_R1_FACTOR`](cells/NO_R1_FACTOR/F9_X_Q8_5x1x1x1/cell.counters#L2) | tylko R2 | 8 990 |
| [`DEFAULT`](cells/DEFAULT/F9_X_Q8_5x1x1x1/cell.counters#L2) | R1 i R2 | 4 496 |

Przy włączonym R1 dodanie R2 obniża liczbę scaleń z 8 992 do 4 496. Przy wyłączonym R1 obniża ją z 17 980 do 8 990.

## Ograniczenia

Zebraliśmy tylko liczniki deterministyczne, bez pomiaru czasu i uruchomień Flinka. Przy Q=8 sprawdziliśmy po dwa nierówne podziały na rodzinę. Wyniki nie wyznaczają górnej granicy dla pozostałych podziałów. Analiza post hoc nie zmienia werdyktu K26v3 ani wyniku powtórki R593.
