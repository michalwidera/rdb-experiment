# R766 / H9 - pełna powtórka kampanii współdzielenia na silniku 0.1.19

Predeklaracja z 2027-01-02, zapisana i wypchnięta przed pierwszym przebiegiem. Kampania mierzy H9 na wydaniu 0.1.19, czyli na silniku `803599b27377e04c0ff7848330a44ca996a6cc04` (tag `v0.1.19`, gałąź `master`). Pytanie jest takie samo jak w K26v3 (`results_20260814_K26v3/`) i R735 (`results_20261229_R735_H9/`): czy automatyczne rozpoznanie wspólnego materializowanego podplanu zmniejsza logiczne bajty zapisu substratów na publiczny rekord o co najmniej 40%, bez ceny czasowej większej niż 5%.

Skróty: R1 to przepisanie `(a>n)#(b>k)` na `(a#b)>(n+k)`, R2 to rozpoznanie równości przemiennego `+`. Cena to iloraz mediany czasu obliczeń w slocie z oboma przepisaniami (`DEFAULT`) i w ablacji bez badanego przepisania. Poniżej 1 oznacza zysk, powyżej 1 stratę.

## Powód powtórki

Powodem jest błąd silnika, a nie wynik R735. W wydaniu 0.1.18 R2 mogło oddać zapytaniu wartości innego zapytania: gdy ten sam strumień stał w obu składnikach sumy, dwa zapytania z przestawioną sumą dostawały jedno wspólne obliczenie, choć czytały różne pola (retractordb #766). Wydanie 0.1.19 ma poprawkę (`20c2738185bd3774425ea1f5cbeae787a4ed9c49`). Artykuł mówi, że przepisania nie zmieniają wartości, więc ma opisywać silnik, dla którego to prawda. Jego czasy mają pochodzić z tej samej rewizji, którą czytelnik uruchomi z artefaktu.

Kampanii R735 ten błąd nie dotknął. Porównanie pochodzenia pól z R2 i bez R2 nie pokazało różnicy w żadnym z 21 planów H9 i 46 planów K6c, ani na 0.1.18, ani na 0.1.19, a na dwóch planach z #766 wykryło błąd w obu. R735 zostaje ważnym wynikiem wydania 0.1.18.

## Kryteria - zapisane przed pomiarem

Kryteria są przeniesione z K26v3 bez zmian; stoją w `verdict.py` jako stałe, nie jako parametry. Skrypt jest bajt w bajt równy kopii z K26v3 i R735.

- Komórka rozstrzygająca: `Q = 8`. Pozostałe `Q` (1, 2, 4, 16, 32) opisują trend i nie są dodatkową szansą na zaliczenie progu.
- Rodzina wspiera H9, gdy redukcja wobec ablacji minimalnej i wobec naturalnego planu Flinka wynosi co najmniej 40%, a górna granica sparowanego bootstrapu 95% CI ceny nie przekracza 1,05 (20 bloków, 10 000 replikacji, ziarno `20260809_2603`).
- H9 jest wsparta, gdy wspierają ją co najmniej 2 z 3 rodzin (F9-R2, F9-R1, F9-X).
- Warunkiem werdyktu jest siedem bramek poprawności (`run_gates.py`, 21 wierszy `gates.tsv`). Nieprzechodząca bramka idzie do człowieka i nie jest klasyfikowana automatycznie.
- STOP-8: utracony rekord publiczny albo p99 czasu slotu powyżej 80% najkrótszego slotu rodziny zatrzymuje kampanię.

## Zasady użycia wyniku - zapisane przed pomiarem

1. Wynik trafia do artykułu niezależnie od kierunku, także wtedy, gdy wypadnie gorzej niż R735. Pomiar nie jest po cichu powtarzany: każde zatrzymanie, wznowienie i odrzucenie zostaje opisane w tym katalogu.
2. Liczby główne artykułu daje ta kampania. R735 zostaje wynikiem wydania 0.1.18 i artykuł może ją przywołać tylko jako osobną, wcześniejszą kampanię z podaną wersją silnika. Nie wybieramy między nimi.
3. Progi i tempo źródeł są takie jak w K26v3 i R735 (`rate_scale = 4`), żeby ewentualną różnicę tłumaczył silnik albo rozrzut pomiaru, a nie obciążenie. Strona Flinka pochodzi z zamrożonego archiwum K26v3.
4. Danych K26v3, R593, R735 i tej kampanii nie wolno łączyć w jedną próbę.

Wolno wznowić wyłącznie bieg przerwany przez aparaturę (zanik zasilania, błąd skryptu). Komórka kompletna i zweryfikowana nie jest wtedy liczona drugi raz (`cell_is_complete` w `run_matrix_worker.py`). STOP-8 nie jest powodem do wznowienia.

## Co było wiadomo przed pomiarem

**Wynik R735 na 0.1.18 jest znany w całości** (`results_20261229_R735_H9/`). H9 była tam wsparta w trzech rodzinach z trzech:

| Rodzina | Redukcja wobec ablacji | Cena przy `Q = 8` [95% CI] | Cena przy `Q = 1` | Cena przy `Q = 2` |
|---|---:|---|---:|---:|
| F9-R2 | 50,000% | 0,9934 [0,9702; 1,0157] | 0,996 | 1,005 |
| F9-R1 | 50,000% | 0,9402 [0,9363; 1,0108] | 1,029 | 1,013 |
| F9-X | 58,333% | 0,9664 [0,9062; 0,9701] | 1,045 | 1,021 |

**Redukcji spodziewamy się takich samych.** Przebiegi P6 silnika 0.1.19 na PC dały we wszystkich 84 komórkach te same liczniki i te same 4274 pliki, bajt w bajt, co P6 z R735 na workerze.

**Zmiany czasów się nie spodziewamy.** Zapis rekordu w slocie wykonuje w obu wydaniach te same kroki, a wydruki wszystkich 84 planów są równe. Cena może jednak wyjść inna przez sam rozrzut pomiaru.

### Czułość reguły

W R735 mediany bloków przy `Q = 8` leżą na dwóch poziomach odległych o 5-8%, także w profilach o identycznym planie. Przyczyny nie ustalono. Przy 20 blokach cena zależy więc od tego, ile bloków każdego profilu trafiło na który poziom, i górna granica przedziału potrafi przekroczyć 1,05 nawet wtedy, gdy oba profile mają ten sam plan: w kontroli F9-R1 w R735 wyniosła 1,057.

`sensitivity.py` losuje kampanie z median R735 i sprawdza, jak często sam rozrzut zmieniłby werdykt (`sensitivity.tsv`, po 1000 kampanii):

| Założenie | F9-R2 mieści się w 1,05 | F9-R1 | F9-X | H9 wsparta | Trzy rodziny naraz |
|---|---:|---:|---:|---:|---:|
| plany mają czasy zmierzone w R735 | 81% | 83% | 100% | 96% | 68% |
| w F9-R2 i F9-R1 prawdziwa cena wynosi 1 | 92% | 33% | 100% | 94% | 30% |

Dwie rodziny z trzech zamiast trzech byłyby więc zwykłym wynikiem na niezmienionym silniku, a brak wsparcia H9 zdarzałby się w 4-6% kampanii. Zapisujemy to teraz, bo po pomiarze wyglądałoby na wymówkę. Progów, liczby bloków i reguły 2 z 3 nie zmieniamy, a w artykule liczba rodzin idzie za werdyktem.

## Zakres i różnice wobec R735

| Element | R735 | R766 | Powód |
|---|---|---|---|
| Silnik | `6d2fabdd` (0.1.18) | `803599b2` (0.1.19) | przedmiot powtórki |
| Siatka | 3 rodziny, 6 wartości Q, 4 profile, 20 bloków, 1440 przebiegów | ta sama | - |
| Bloki, kolejność, plany RQL, dane | - | te same pliki bajt w bajt | porównywalność |
| Tempo źródeł | zamrożony ANEKS-1 K26v3 (suma `fc6e549a…`) | ten sam plik | zasada 3 |
| Flink | zamrożone archiwum K26v3, sumy w `flink_frozen.sha256` | to samo | port i korpus się nie zmieniły; po stronie Flinka liczone są bajty, praca i wartości, nigdy czas |
| Bramki P6 | siedem | te same siedem | - |
| Jądro, kompilator, systemd workera | `6.8.0-2049-raspi-realtime`, gcc-14 `14.2.0-4ubuntu2~24.04.2`, systemd `255.4-1ubuntu8.18` | te same | - |
| Boost silnika | 1.92.0 | 1.92.0 | - |
| Biblioteka C workera | `libc6` `2.39-0ubuntu8.13` | `libc6` `2.39-0ubuntu8.14` | automatyczna aktualizacja 2026-12-31 o 20:29, po zakończeniu macierzy R735 |
| Analizy opisowe | `secondary.py` | `secondary.py` i `phase_shift.py` | opis niżej |

Automatyczne aktualizacje workera (`apt-daily.timer`, `apt-daily-upgrade.timer`) są wyłączone od 2027-01-02 18:42 do końca kampanii.

Między `6d2fabdd` a `803599b2` jest 36 commitów. Mierzonego slotu dotyczą pośrednio:

- magazyny (`src/rdb`): zmieniło się otwieranie magazynu (#739), rotacja na końcu sesji (#740) i odczyt pierwszego zachowanego rekordu (#742); kroki zapisu rekordu w slocie są te same;
- usunięcie opcji `RDB_HOST_INPUT` (#718): w 0.1.18 była domyślnie wyłączona, a źródeł plikowych tej kampanii zmiana nie dotyczy;
- kompilator: nowe odmowy i poprawki, w tym #766. Plany tej kampanii są takie same jak w 0.1.18.

## Analizy opisowe - zapisane przed pomiarem, bez progu

Żadna nie zmienia werdyktu. `secondary.py` liczy te same cztery tabele co w R735:

- `ratios.tsv`: cena wobec ablacji minimalnej dla każdego `Q`; `DEFAULT` wobec kontroli pustej przy `Q = 8` (profil, którego wyłączone przejście nie ma czego dopasować, więc plan jest identyczny); cztery profile F9-X przy `Q = 8` wobec obu przejść wyłączonych;
- `phases.tsv`: F9-R1 i F9-X przy `Q = 1` i `Q = 2`, średnia i p99 czasu slotu po odrzuceniu pierwszych 10% slotów, mediana z 20 bloków;
- `overruns.tsv`: liczba slotów dłuższych od najdłuższego i od najkrótszego slotu rodziny oraz największy udział p99 w slocie;
- `medians.tsv`: mediany komórek obok median K26v3, bez testu, bo to dwie różne kampanie.

**Nowa jest jedna analiza, `phase_shift.py`.** Artykuł pisze, że przy `Q = 1` i `Q = 2` R1 podnosi medianę głównie dlatego, że przesuwa pracę między slotami. Przesunięcie zmienia medianę, a średnią zostawia; dodana praca podnosi obie. Skrypt liczy w czterech komórkach (F9-R1 i F9-X, `Q = 1` i `Q = 2`) różnicę median i różnicę średnich w mikrosekundach, z tych samych 10 000 losowań bloków co cena. Obok podaje te same liczby dla dwóch par profili o identycznych planach.

Reguła użycia ma trzy stopnie. Słowo „głównie” może zostać tylko wtedy, gdy w każdej z czterech komórek dolna granica różnicy median przekracza 0, a w co najmniej 95% losowań średnia rośnie o mniej niż połowę wzrostu mediany. Gdy w czterech komórkach zachodzi tylko pierwszy warunek, artykuł może napisać najwyżej, że wzrost jest zgodny z przesunięciem pracy między slotami. W pozostałych przypadkach podaje same liczby. Wynik reguły zapisuje `phase_shift_rule.tsv`. Na danych R735 regułę spełnia jedna komórka z czterech, więc przy rozrzucie takim jak w R735 ma ona małą moc. Na danych K26v3, gdzie przesunięcie było wielokrotnie większe, spełniają ją cztery z czterech.

## Granica twierdzenia

Obowiązuje §11 predeklaracji K26v3: wsparcie H9 dotyczy trzech badanych rodzin przy `Q = 8` i nie dowodzi ogólnej przewagi nad Flinkiem ani uniwersalnej redukcji pamięci. Kampania mierzy wydanie 0.1.19. Nie wskazuje przyczyny ewentualnej różnicy wobec R735, bo między kampaniami zmienił się silnik i biblioteka C, a rozrzut między kampaniami nie jest znany.

## Zmiany w skopiowanej aparaturze

Pliki pochodzą z `results_20261229_R735_H9/`. Poza nazwami (`R766-`, `~/R766`, `r766-p8`, `artifacts/R766/`), przypięciem silnika i wersją w komentarzu `freeze_check.sh` zmieniają się tylko:

- nowe: `phase_shift.py`, `sensitivity.py` i jego wynik `sensitivity.tsv`;
- `run_verdict.sh` woła `phase_shift.py` po `secondary.py`;
- `gen_manifest.sh` obejmuje trzy nowe pliki.

`verdict.py`, `reduce_results.py`, `secondary.py`, `run_matrix_worker.py`, `blocks.tsv`, plany i dane nie mają innych zmian niż nazwy, a dwa pierwsze są bajt w bajt równe K26v3.

## Dowody przed pomiarem (2027-01-02, PC)

- korpus: 84 z 84 kompilacji, 4 z 4 mutantów odrzuconych (`corpus_validation/` na profilach `R766-*`); 84 wydruki planów równe R735 bajt w bajt;
- testy aparatury: 46, w tym 2 pominięte z podanym powodem; selftesty werdyktu, korpusu i kalibratora czyste;
- P6 silnika 0.1.19: 84 z 84 komórek, 4274 z 4274 plików równych archiwum bramek R735 (`artifacts/R735/r735_gates_rdb.tar.gz`);
- `run_verdict.sh --proba` na tych przebiegach i surowych danych K26v3: bramki 21 z 21, `mechanism.tsv` i `timing.tsv` równe K26v3 bajt po bajcie, werdykt K26v3 odtworzony co do liczby;
- `phase_shift.py --selftest-r735`: cztery komórki R735 równe liczbom policzonym wcześniej osobnym programem.

Znane ograniczenie odziedziczone po K26v3: historyczny mutant F9-X w `validate_corpus.py` jest odrzucany błędem składni, a nie błędem odwołania do składnika przeplotu `#` (opis w README powtórki R593).

Budowa binarek na workerze ruszyła 2027-01-02 o 18:42, przed wypchnięciem tej predeklaracji. Żaden przebieg pomiarowy jej nie wyprzedził.

## Przebieg

Kolejność jak w R735: 360 Hz, K6c, na końcu H9, bo wiązanie ANEKS-0 zapisuje rewizję eksperymentu, a harness K6c dopisuje wyniki do gałęzi.

```bash
# host: silnik w osobnym klonie, żeby praca w głównym drzewie nie blokowała bramek
export CODE_REPO=<klon silnika na v0.1.19>
./freeze_check.sh preflight
# worker: cztery profile z sondą, uprawnienia RT
RDB_CODE_REPO=/home/michal/R766 K6_SETCAP=1 K6_CCACHE=1 ./build_profiles.sh
# host: ANEKS-2 i ANEKS-3, manifest, commit i push; worker: ten sam commit
./capture_worker.py && ./gen_manifest.sh
# host: wiązanie rewizji (ANEKS-0); od tej chwili zmiana rewizji oznacza nową iterację
./bind_campaign.py --code-repo "$CODE_REPO"
# worker: P6
CODE_REPO=/home/michal/R766 OUT=/home/michal/scratch-R766/gates_rdb ./run_main_rdb.sh
# host: P8 pod systemd; potem host nie jest potrzebny
./start_matrix_p8.sh
./collect_p8_archives.sh            # po komplecie: COLLECT_COMPLETE 1440/1440
./run_verdict.sh <pusty katalog poza repozytorium>
```

Czas R735 na tym samym workerze: P6 45 min, P8 48 h 34 min.
