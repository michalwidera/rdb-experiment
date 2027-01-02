# Dziennik badawczy — eksperyment wydajnościowy RetractorDB

Reguła prowadzenia: patrz REQUIREMENTS.md (wpisy datowane, chronologiczne;
błędne hipotezy zostają w dzienniku — są częścią drogi badawczej, nie wstydem).
Sprzęt workera: Raspberry Pi 400 (4× Cortex-A72 @ 1,8 GHz), Ubuntu 24.04,
jądro 6.8.0-raspi-realtime (PREEMPT_RT), system i repo na karcie SD.

---

## 2026-07-15 — dzień 0: dobór systemu operacyjnego workera pod RT
## (wpis retrospektywny, dopisany 2026-07-17)

Droga dojścia do Ubuntu 24.04 z jądrem realtime — z dwiema ślepymi
uliczkami, które uzasadniają wybór.

### Punkt wyjścia: Debian 13 (trixie) na Pi 400

`xretractor --help -t` (wbudowany check RT) zgłaszał: [FAIL]
CAP_SYS_NICE i CAP_IPC_LOCK, [WARN] RT throttling, RLIMIT_MEMLOCK
i brak jądra PREEMPT_RT. Trzy pierwsze naprawione na miejscu
(`setcap cap_sys_nice,cap_ipc_lock+ep` na binarce — do powtórki po
każdym `ninja install`; `kernel.sched_rt_runtime_us` przez sysctl;
memlock w `/etc/security/limits.conf`). Został jeden WARN: jądro bez
PREEMPT_RT (`6.18.34+rpt-rpi-v8`, fork RPi).

### Ślepa uliczka 1: ręczne patchowanie PREEMPT_RT na forku RPi

- Oficjalne repo `raspberrypi/linux` utrzymuje gałęzie `-rt` tylko dla
  archiwalnych jąder (rpi-4.14.y-rt, rpi-4.19.y-rt) — nic w pobliżu 6.18.
- Upstream patch RT (kernel.org) istniał dla vanilla 6.18.37-rt6,
  a fork RPi to 6.18.34 z własnymi zmianami w schedulerze/IRQ/timerach —
  nałożenie patcha gwarantuje konflikty (`.rej`) w tych samych miejscach,
  ich ręczne rozwiązywanie to praca na dni bez gwarancji bootowalnego
  obrazu (stack kamer/display/USB specyficzny dla RPi).

Werdykt: odrzucone. Utrzymywanie własnego forka jądra jest nie do
obrony metodycznie (niepowtarzalne środowisko badawcze).

### Decyzja: migracja na Ubuntu (Server, nie Desktop)

Canonical dostarcza oficjalnie utrzymywane jądro realtime w wariancie
`raspi` (BCM2711 = rodzina RPi4, Pi 400 się kwalifikuje) przez Ubuntu
Pro (darmowy do 5 maszyn): `pro enable realtime-kernel --variant=raspi`.
Przewaga nad ręcznym patchem: integrację RT z gałęzią raspi robi i
testuje Canonical. Wybór wariantu **Server**: Desktop dokłada
kompozytor/GUI/tło sesji konkurujące o CPU z wątkiem RT (wprost
sprzeczne z celem migracji — niskim jitterem); worker i tak jest
headless po SSH, a narzędzia (`xretractor`/`xqry`/`xtrdb`) to CLI.

### Ślepa uliczka 2: Ubuntu 26.04 (najnowszy LTS)

Pierwszy flash: Ubuntu Server 26.04 (jądro `7.0.0-1009-raspi`,
PREEMPT_DYNAMIC). Dwie lekcje:

1. **WiFi nie wstało** — bug sterownika `brcmfmac` przy negocjacji
   SAE/WPA3 (pętla `CTRL-EVENT-ASSOC-REJECT status_code=16`); fix:
   wymuszenie czystego WPA2-PSK w netplanie
   (`auth: key-management: psk`).
2. **Wariant `raspi` jądra realtime okazał się dostępny wyłącznie dla
   24.04** — `pro enable realtime-kernel --variant=raspi` failował;
   `pro help realtime-kernel` opisuje wariant jako "24.04 Real-time
   kernel optimised for Raspberry Pi", wbrew zapowiedziom dokumentacji
   o wsparciu 26.04. Wariant `generic` na RPi jest wprost odradzany
   ("make your system unusable").

### Stan końcowy: Ubuntu Server 24.04 LTS + realtime kernel

Ponowny flash (Ubuntu Server 24.04, jądro bazowe `6.8.0-1047-raspi`,
WiFi wstało bez obejścia), następnie `pro attach` + `pro enable
realtime-kernel --variant=raspi`:

```
Linux pi400 6.8.0-2049-raspi-realtime #50-Ubuntu SMP PREEMPT_RT
/sys/kernel/realtime = 1
```

Po migracji powtórzony tuning RT z Debiana (setcap, throttling,
memlock) — od tego stanu startuje dzień 1.

**Uzasadnienie wyboru (podsumowanie):** Ubuntu 24.04 LTS Server to
jedyna kombinacja dająca na Pi 400 oficjalnie utrzymywane, testowane
jądro PREEMPT_RT bez własnego forka — powtarzalne środowisko badawcze
(wersja jądra przypięta pakietem), przy minimalnym szumie systemowym
(headless Server). Debian/RPi OS odpadł brakiem jakiejkolwiek ścieżki
do PREEMPT_RT poza nieutrzymywalnym patchowaniem; 26.04 odpadł brakiem
wariantu `raspi` jądra realtime (stan na 2026-07-15).

---

## 2026-07-16 — dzień 1: od wymagań do dwóch poprawek rdzenia silnika

### Rano — analiza wymagań i budowa infrastruktury

- Przegląd REQUIREMENTS.md wykazał niespójności: literówki w ścieżce skryptu
  startowego; pkt 19 wskazywał `ecg/e1_stats.py` jako "sondę", podczas gdy to
  tylko analizator CSV — właściwa sonda to kod `RDB_BENCH_PROBE` w
  `executorsm.cpp`, aktywowany zmienną `RDB_BENCH_CSV` (nie pisze nigdzie
  domyślnie); brak samplera temperatury/CPU/RAM wymaganego przez pkt 11.
- Zbudowano infrastrukturę: `start_supervisor.sh` (nadzorca), `worker/run_study.sh`
  (badanie na workerze), `lib/common.sh`, konfiguracje kampanii CSV.
  Decyzje: dwie osobne kampanie (rate, clients) zamiast siatki rate×clients;
  pełny fizyczny reboot workera między badaniami; jeden wspólny branch
  eksperymentu dla wszystkich kampanii (bez brancha per kampania).

### Falstarty infrastruktury (obie porażki pouczające)

1. **`conan: command not found`** — nieinteraktywna sesja SSH nie sourcuje
   `~/.bashrc` (guard na początku pliku), więc PATH do `~/.local/bin` i venv
   Pythona nie istniały. Fix: `ssh_worker` jawnie odtwarza środowisko.
2. **Badanie 1 ubite timeoutem (kod 124)** — wzór na timeout zakładał, że czas
   przebiegu zbiega do `samples/rate_hz`. Fałsz: bez `-t` pętla śpi względnie,
   a gdy compute przekracza budżet, dryf rośnie bez ograniczeń. Fix: timeout
   niezależny od nominalnej częstotliwości. Przy okazji: brak tożsamości git
   na workerze (commit padał) — skonfigurowano.

### Baseline (wyniki w `results_20260716/rate/rotated/01/`)

> **_NOTE:_** Artefakty: [results_20260716/rate/rotated/01/](results_20260716/rate/rotated/01/).
> Konwencja stała dla wszystkich kampanii rate: `study_01/02/03` =
> 360/720/1080 Hz; każde badanie zawiera `results.md` (opracowanie),
> `e1_probe.csv` (surowa sonda), `metrics.csv` (sampler temp/CPU/RAM)
> oraz migawki stanu `state_before.md` / `state_after.md`.

Algorytm: Pan-Tompkins QRS (`rec205-detect.rql`), 20 000 próbek, 1 klient xqry.

| Częstość | mediana E1 | p99 | max | budżet | max/budżet |
|---|---|---|---|---|---|
| 360 Hz | 7290,6 µs | 8884,6 | 14488,0 | 2777,8 µs | **521,6%** |
| 720 Hz | 7268,4 µs | 8863,6 | 21850,2 | 1388,9 µs | 1573,2% |
| 1080 Hz | 6127,2 µs | 7353,2 | 13049,5 | 925,9 µs | 1841,0% |

**Kluczowy wniosek dnia:** system nie dotrzymuje budżetu już przy natywnych
360 Hz — pytanie badawcze przesunęło się z "przy jakiej częstości pęknie"
na "dlaczego koszt interwału jest o 3 rzędy wielkości za wysoki".

Diagnoza pomocnicza: to NIE karta SD (compute_ns płaski przez cały przebieg,
artefakty `.desc`/`.meta` powstają przed pętlą pomiarową), NIE termika
(`vcgencmd get_throttled` = 0x0, temp. 36-43°C), NIE wysycenie 4 rdzeni
(load1 ≈ 1,7-2,3). Wąskie gardło: koszt jednordzeniowy w silniku.

Odkrycie metodyczne: **`/tmp` na tym Pi to ext4 na karcie SD, nie tmpfs** —
założenie pkt 17 wymagań było fałszywe na tym sprzęcie. Skrypty przeniesione
na `/dev/shm` (prawdziwy tmpfs); dodana reguła rotacji wyników.

### Hipotezy z analizy statycznej kodu (subagent)

Szacunek: ~280-300 operacji skalarnych na próbkę ≈ ~1 µs na A72; zmierzone
7,3 ms = 4000-9000× więcej → narzut implementacyjny, nie limit sprzętu.
Trzy hipotezy: (H1) rekonstrukcja Descriptora okna w `constructAgsePayload`
per interwał; (H2) `boost::rational` w agregacjach INTEGER; (H3) interpreter
wyrażeń per pole z alokacją stosu.

### Fix #1 — `constructAgsePayload` (H1), wyniki w `results_20260716/rate/` (przebieg 2)

> **_NOTE:_** Wyniki po rotacji w [results_20260716/rate/rotated/02/](results_20260716/rate/rotated/02/).

Cache deskryptora okna per `lengthAbs` + eliminacja pośredniej alokacji.

| Częstość | mediana E1 (Δ vs baseline) | max (Δ) |
|---|---|---|
| 360 Hz | 6842,0 µs (**-6,2%**) | 9639,3 µs (**-33,5%**) |
| 720 Hz | 6554,3 µs (-9,8%) | 9934,8 µs (-54,5%) |
| 1080 Hz | 5531,8 µs (-9,7%) | 8835,5 µs (-32,3%) |

Wniosek: poprawa realna, ale głównie w ogonie (jitter alokacji); mediana
prawie nietknięta → H1 nie była dominującym kosztem. Lekcja: **nie zgadywać
dalej — zmierzyć.**

### Zwrot metodyczny: profilowanie zamiast hipotez (callgrind, lokalnie x86)

300 interwałów tego samego pipeline'u pod callgrindem:

- `Descriptor::Descriptor(const&)` 17,4% + `rebuildFieldMappings()` 14,5%
  + `getSizeInBytes()` 8,8% + kopie wektorów + malloc/free ≈ **60% instrukcji**.
- **H2 obalona** — `boost::rational` nieobecny w czołówce profilu (<0,4%).
- **H3 obalona co do skali** — `expressionEvaluator::eval` self ≈ 1,3%.

Przyczyna źródłowa: `payload::getItem` (const) nie mógł leniwie przebudować
cache mapowań na własnym deskryptorze, więc **kopiował cały deskryptor przy
każdym odczycie pola**, przebudowywał mapowania na kopii i ją wyrzucał —
oryginał pozostawał "dirty" na zawsze. Dla okna 180-elementowego: O(N²)
alokacji na interwał.

### Fix #2 — const-poprawność cache Descriptora (commit `5ab4833`)

`mutable` cache mapowań + const-owe metody odczytu + `getItem` bez kopii
+ `getSizeInBytes` cache'owane w tej samej przebudowie. 3 pliki.

- Weryfikacja lokalna: **5,11 mld → 1,85 mld instrukcji (-63,7%)** na
  identycznym przebiegu; testy 152/152 (unit pod valgrindem + integracyjne).
- Zastrzeżenie do dokumentacji: leniwy mutable cache nie jest thread-safe
  przy równoczesnym pierwszym odczycie z dwóch wątków; w praktyce mapowania
  są budowane w jednowątkowej fazie kompilacji planu.

### W toku (16:11-...)

Kampania weryfikacyjna fixu #2 na workerze (rebuild + rotacja do
`rotated/02` + 3 badania). Oczekiwanie: jeśli -64% instrukcji przełoży się
choć w połowie na czas, mediana E1@360Hz spadnie w okolice budżetu 2,78 ms.

### Weryfikacja sprzętowa fixu #2 (kampania 3, wyniki w `results_20260716/rate/`,
### poprzednie przebiegi zrotowane do `rotated/01` i `rotated/02`)

> **_NOTE:_** Wyniki kampanii 3 po rotacji w [rotated/03](results_20260716/rate/rotated/03/);
> poprzednie przebiegi w [rotated/01](results_20260716/rate/rotated/01/)
> i [rotated/02](results_20260716/rate/rotated/02/).

| Częstość | Baseline | Fix #1 | Fix #2 | Δ łącznie |
|---|---|---|---|---|
| 360 Hz | 7290,6 µs | 6842,0 µs | **4321,7 µs** | **-40,7%** |
| 720 Hz | 7268,4 µs | 6554,3 µs | **3797,1 µs** | -47,8% |
| 1080 Hz | 6127,2 µs | 5531,8 µs | **2868,3 µs** | -53,2% |

(mediany E1; p99@360Hz: 8884,6 → 4997,3 µs; przepustowość unpaced:
137 → 236 próbek/s @360Hz). Teza fixu #2 potwierdzona — największy
pojedynczy skok wydajności. Lokalny wynik callgrind (-63,7% instrukcji)
przełożył się na ok. -37% czasu na ARM — różnica zgodna z oczekiwaniem
(instrukcje ≠ cykle; na Pi względnie droższy pozostały ruch pamięciowy).
Budżet @360Hz nadal przekroczony: mediana = 156% budżetu.

### Odkrycie: pływająca częstotliwość CPU (zauważone przez prowadzącego)

Migawki stanu pokazują "CPU(s) scaling MHz" wahające się **67-94%**
między przebiegami (governor `ondemand`, brak pinowania). Dowód wpływu
na pomiar: mediana E1 *maleje* ze wzrostem częstości napływu
(4322 → 3797 → 2868 µs), choć praca na interwał jest identyczna — przy
1080 Hz pętla działa niemal bez uśpień, governor trzyma wysokie takty;
przy 360 Hz dominują uśpienia i takty opadają. Stosunek median
360Hz/1080Hz = **1,51 ≈ 1,8 GHz / 1,2 GHz**. Wniosek: bez przypięcia
governora częstotliwość jest niekontrolowaną zmienną zakłócającą;
dotychczasowe porównania pozostają ważne co do istoty (delty >> wahań,
mediana z ~20k interwałów), ale liczby publikowalne wymagają `performance`.
Przewidywanie do zweryfikowania: z governorem `performance` mediana
@360Hz ≈ 2,9 ms, tuż przy budżecie 2,78 ms.

### Wdrożono: pakiet kontroli środowiska pomiarowego (`run_study.sh`)

1. Governor `performance` na czas badania (przywracany po, także przy
   awaryjnym wyjściu przez trap EXIT); worker ma pełne bezhasłowe sudo.
2. `taskset -c 3` dla xretractor; klienci xqry i sampler metryk na 0-2.
   Pełna wyłączność rdzenia 3 wymaga `isolcpus` — celowo osobny krok.
3. Migawki stanu rozszerzone o governor, chwilowe częstotliwości per
   rdzeń (cur/min/max) i `vcgencmd get_throttled` — przyszłe migawki
   będą rozstrzygające, nie poszlakowe.
Przy okazji: przywrócono parzystość master↔experiment (cherry-pick
`786f589` fix /tmp→/dev/shm, który żył tylko na branchu eksperymentu —
naruszenie pkt 6 wymagań).

### Kampania 4: weryfikacja pakietu kontroli środowiska (wyniki w
### `results_20260716/rate/`, poprzedni przebieg zrotowany do `rotated/03`)

> **_NOTE:_** Wyniki kampanii 4 po rotacji w [rotated/04](results_20260716/rate/rotated/04/).

Migawki potwierdzają kontrolę: wszystkie 4 rdzenie `performance` @ 1800000
kHz, `throttled=0x0`. Wyniki (mediany E1):

| Częstość | Fix #2 (ondemand) | Fix #2 + kontrola środowiska |
|---|---|---|
| 360 Hz | 4321,7 µs | **2960,3 µs** |
| 720 Hz | 3797,1 µs | **2969,8 µs** |
| 1080 Hz | 2868,3 µs | **3024,6 µs** |

**Oba przewidywania trafione:** (1) prognoza ~2,9 ms @360Hz → zmierzone
2960,3 µs (błąd <2%); (2) mediany wyrównały się między częstościami
(rozrzut 2960-3025 µs = 2,2% wobec wcześniejszych 50%) — zależność od
częstości napływu była w całości artefaktem governora, nie własnością
silnika. Uwaga metodyczna: kontrola środowiska nie przyspiesza kodu —
usuwa zakłócenie pomiaru; rzeczywisty koszt interwału tego algorytmu na
A72 @ 1,8 GHz to ~2,96-3,02 ms.

Stan celu badawczego po dniu 1: mediana = 106,6% budżetu @360Hz
(baseline: 262%), p99 = 132%. Silnik jeszcze nie dotrzymuje natywnego
tempa 360 Hz, ale od "3,5× za wolno w medianie" doszliśmy do "6,6% nad
kreską". Łączny postęp: 7290,6 → 2960,3 µs (**-59,4%**), przepustowość
unpaced 137 → 334 próbek/s (×2,4).

### Fix #3 — warstwa metaData (faza rozpoczęta na polecenie prowadzącego)

Diagnoza (callgrind, kontynuacja profilu z fixu #2): `MetaIndexStore::readAll()`
wywoływane 129 067× na 300 interwałów (~430×/interwał). Ścieżka odczytu
`nullBitset` per rekord robiła DWIE pełne kopie indeksu na dostęp
(`locateRecord` + `getNullBitset` → `readAll()[idx]` kopiuje cały wektor,
żeby zaindeksować jeden element), a każdy zapis (`appendEntry`/
`overwriteLast` przy każdym dopisanym rekordzie) unieważniał cache,
wymuszając ponowny odczyt pliku + pełną deserializację (67 205×
`IndexRecord::deserialize` → `unpackBits`).

Poprawka (3 pliki, semantyka bez zmian): `readAll()` zwraca `const&`
zamiast kopii (mutujący wywołujący dostają kopię przez `auto`);
cache write-through — `appendEntry` dopisuje do cache, `overwriteLast`
podmienia ostatni wpis, `rewrite`/`saveHeader` ustawiają nową zawartość;
plik czytany i deserializowany wyłącznie przy pierwszym dostępie.

Weryfikacja lokalna: 1,851 mld → 1,251 mld instrukcji (**-32,4%** vs
fix #2; łącznie od baseline **-75,5%**). Warstwa metaData zniknęła z
czołówki profilu; profil jest teraz płaski (lider: memcmp 5,95%) —
koniec ery pojedynczych dźwigni. Testy 152/152.

Incydent metodyczny (odnotowany zgodnie z regułą dziennika): 2 testy
integracyjne (`it_service_idle-*`) padły także na czystym masterze —
przyczyną okazała się binarka Release zainstalowana przeze mnie o 16:08
do `~/.local/bin` (workflow projektu instaluje z build/Debug; Release
wycina logi SPDLOG_INFO ze stderr, na których polega test trybu
usługowego). Naprawa: ponowna instalacja z Debug → 152/152. Wniosek
operacyjny: na maszynie nadzorcy `ninja install` wykonywać z build/Debug;
build Release+probe jest właściwy wyłącznie na workerze.

### Kampania 5: weryfikacja sprzętowa fixu #3 (wyniki w `results_20260716/rate/`,
### poprzedni przebieg zrotowany do `rotated/04`)

> **_NOTE:_** Wyniki kampanii 5 po rotacji w [rotated/05](results_20260716/rate/rotated/05/).

**Cel pośredni osiągnięty — silnik po raz pierwszy dotrzymuje budżetu
natywnego tempa 360 Hz** (mediana ORAZ p99 poniżej 2777,8 µs):

| Częstość | K4 (fix #2 + środowisko) | K5 (fix #3) | mediana/budżet |
|---|---|---|---|
| 360 Hz | 2960,3 µs | **1984,5 µs** | **71,4%** ✓ |
| 720 Hz | 2969,8 µs | 2006,2 µs | 144,5% |
| 1080 Hz | 3024,6 µs | 1873,0 µs | 202,3% |

@360Hz: p99 = 2521,4 µs (90,8% budżetu) ✓; jedynie max 2850,6 µs
(102,6%) minimalnie ponad — ogon do adresowania przez isolcpus/-t.
Lokalne -32,4% instrukcji przełożyło się na -33% czasu (niemal 1:1 —
usunięta warstwa była memory-bound, jak przewidziano). Skumulowany
postęp dnia: mediana @360Hz 7290,6 → 1984,5 µs (**-72,8%**),
przepustowość unpaced 137 → 495 próbek/s (**×3,6**).

Odpowiedź na pytanie badawcze pkt 21 (stan po dniu 1): na Pi 400
@1,8 GHz analiza w rygorze czasu rzeczywistego jest osiągalna do
~490 Hz napływu (przepustowość unpaced ~495-536 próbek/s); 720 Hz
pozostaje poza zasięgiem bez dalszych optymalizacji silnika.

### Test dymny SCHED_FIFO (-t) na workerze — dwa nowe ustalenia

Mechanizm: capabilities na binarce (`setcap cap_sys_nice,cap_ipc_lock+ep`,
rekomendacja samego rtCheckAndPrint) zamiast sudo-root — proces biegnie
jako michal (IPC shm i pliki bez zmiany właściciela). Weryfikacja: RT
check [OK]×3, PREEMPT_RT aktywny. Przebieg 3000 próbek @360Hz,
governor performance, taskset -c 3.

**Ustalenie 1 — E1 mieści się w budżecie, ale pełny slot NIE:**
E1 mediana 1796 µs (64,7% budżetu), lecz wake_lag rośnie liniowo
+0,32 ms/interwał. Arytmetyka sondy: `e2e − wake_lag ≈ 3,0 ms` =
E1 (1,8) + **~1,2 ms nieopomiarowanej pracy slotu** (getAwaitedStreamsSet
+ boradcast + księgowość osi czasu w executorsm). 3,0 > 2,78 ms → oś
czasu ucieka. Wniosek: metryka E1 ukrywała narzut slotu; dopiero oś E2E
(sensowna tylko z -t) go ujawnia. **Nowy, precyzyjny cel optymalizacyjny:
narzut slotu poza processRows (~1,2 ms).**

**Ustalenie 2 — piki E1 to dyskretne zdarzenia ~42,8 ms:** dokładnie
5 pików na 3000 interwałów, zaskakująco stała wielkość (41,8-42,9 ms),
odstępy 0,9-2,6 s — sygnatura kernelowego housekeepingu na
nieizolowanym rdzeniu. To motywacja dla `isolcpus` (plan 2), nie dla
zmian w kodzie.

Obserwacja operacyjna: zawartość /dev/shm na workerze zniknęła między
19:56 a 20:20 (timer tmpfiles odpalił wcześniej, reboot wykluczony) —
przyczyna nieustalona; dane badań są bezpieczne (kopiowane do repo
w trakcie badania), ale warto obserwować.

Decyzja: RT throttling jądra (95%) pozostaje włączony jako zawór
bezpieczeństwa — przy 720/1080 Hz wątek FIFO liczy niemal ciągle;
pełne wyłączenie mogłoby zagłodzić rdzeń. Odnotować przy interpretacji
ogonów na tych częstościach.

Wdrożono w `run_study.sh`: idempotentny `setcap` (capabilities znikają
po każdym rebuildzie) + flaga `-t`.

### Kampania 6: pierwsze pełne dane z SCHED_FIFO (-t), wyniki w
### `results_20260716/rate/`, poprzedni przebieg zrotowany do `rotated/05`

> **_NOTE:_** Wyniki kampanii 6 po rotacji w [rotated/06](results_20260716/rate/rotated/06/).

E1 pod SCHED_FIFO (mediana / p99, µs):

| Częstość | K5 (bez -t) | K6 (-t) |
|---|---|---|
| 360 Hz | 1984,5 / 2521,4 | **1777,1 / 2190,1** |
| 720 Hz | 2006,2 / 2501,1 | **1768,4 / 2172,3** |
| 1080 Hz | 1873,0 / 2461,0 | **1763,0 / 2164,5** |

Mediany E1 wyrównane do 0,8% rozrzutu (1763-1777 µs) — najczystszy
pomiar w historii eksperymentu; SCHED_FIFO ściął p99 o ~13%.

**Kluczowy wynik — pełny koszt slotu jest stały i wynosi ~3,17 ms:**
dryf wake_lag na 20k interwałów: 8,2 s @360Hz (+0,41 ms/slot),
35,6 s @720Hz (+1,78), 44,7 s @1080Hz (+2,24) — wszystkie trzy dają
slot ≈ budżet + dryf ≈ **3,16-3,19 ms** (E1 1,77 + ~1,4 ms narzutu
getAwaitedStreamsSet/boradcast/oś czasu; więcej niż 1,2 ms z testu
dymnego, bo doszedł 1 klient xqry). Wniosek: **rzeczywista przepustowość
end-to-end silnika to ~315 slotów/s < 360 Hz** — wynik kampanii 5
(E1 w budżecie) był optymistyczny o narzut slotu; dopiero oś E2E
pokazuje pełną prawdę. Korekta odpowiedzi na pkt 21: utrzymanie osi
czasu 360 Hz wymaga zejścia z narzutem slotu ~0,4 ms.

Piki ~43 ms obecne w każdym badaniu (max 42981-43266 µs, stała
wielkość) — potwierdzenie sygnatury housekeepingu jądra; adresat:
isolcpus.

### Fix #4 — leniwe formatowanie wiersza w boradcast + priorytet FIFO 80

Atrybucja narzutu slotu (callgrind, kontynuacja): `boradcast` = 53,1%
instrukcji inclusive, z czego `printRowValue` = 53,09% — **więcej niż
całe processRows (45,1%)**. Przyczyna: `boradcast` formatował wiersz
(printRowValue: budowa boost::property_tree + serializacja wszystkich
pól) dla KAŻDEGO strumienia w KAŻDYM interwale, zanim sprawdził, czy
ktokolwiek subskrybuje — przy 17 strumieniach i 1 kliencie (detect_out)
16 z 17 sformatowanych wierszy szło do kosza. Fałszywy trop po drodze:
to nie prezenter ekranowy (flaga -r nic tu nie daje) — formatowanie
siedzi w torze IPC.

Poprawka (executorsm.cpp, jedna funkcja): formatowanie leniwe — dopiero
przy pierwszym subskrybencie danego strumienia; semantyka dla
subskrybowanych strumieni bez zmian. Weryfikacja lokalna: 1,251 mld →
0,590 mld instrukcji (**-52,9%** vs fix #3; skumulowane od baseline
**-88,5%**). Testy 152/152.

Druga zmiana (run_study.sh): `scheduling.rt_priority = 80` przez TOML
(--config) — domyślne 50 jest RÓWNE domyślnemu priorytetowi wątków IRQ
PREEMPT_RT, więc wątek przerwań nie był wywłaszczany przez xretractor;
to główny podejrzany o dyskretne piki E1 ~43 ms. 80 = maksimum bez
ostrzeżenia appConfig. Hipoteza do weryfikacji w kampanii 7: piki
znikną lub zmaleją.

Zanotowany przyszły kandydat (poza zakresem): `IPC::message_queue
mq(open_only, ...)` otwierane per strumień per interwał dla
subskrybowanych strumieni — cache uchwytu kolejki.

### Kampania 7 (pierwsze podejście) — wynik negatywny FIFO 80,
### cenny i udokumentowany

Badanie 1 z `rt_priority=80`: **maszyna workera przestała odpowiadać
po sieci na >15 s** — sesja SSH nadzorcy padła, kampania przerwana.
Mechanizm: xretractor @FIFO 80 > wątki IRQ @50; przy 65% zajętości
rdzenia 3 wątki przerwań (sieć/mmc) były wywłaszczane na tyle długo,
że system wszedł w degradację. Wątek skryptu na workerze dokończył
badanie mimo zerwanej sesji (dane ocalone commitem 42cb4c8).

> **_NOTE:_** Artefakty jedynego ukończonego badania:
> [rotated/07/study_01](results_20260716/rate/rotated/07/study_01/).

Obserwacja z ocalonych danych: **pik E1 zmalał 43 → 25 ms** — hipoteza
"piki = wątki IRQ blokujące xretractor" potwierdzona kierunkowo; ale
E2E z tego przebiegu jest skażone degradacją systemu (dryf 24 s) i nie
nadaje się do porównań. Wniosek: eskalacja priorytetu ponad wątki
przerwań to zły kompromis (zamienia piki na głodzenie systemu) —
właściwy adres pików to izolacja rdzenia (isolcpus / IRQ affinity),
przy priorytecie 50. `run_study.sh` wraca jawnie do rt_priority=50.

### Kampania 7bis (priorytet 50 + fix #4) i diagnoza anomalii 3,2 ms

> **_NOTE:_** Wyniki po rotacji w [rotated/08](results_20260716/rate/rotated/08/).

Wyniki (E1 mediana / max, µs): 360 Hz: 1947 / **2655 — PIERWSZY RAZ
CAŁY rozkład E1 z maksimum w budżecie (95,6%)**; 720 Hz: 1736 / 42148;
1080 Hz: 1731 / 42098. Piki ~43 ms zniknęły @360Hz, obecne przy
720/1080 — hipoteza "piki = wątki IRQ" osłabiona; korelują z nasyceniem
pętli, nie z samą obecnością IRQ.

**Anomalia**: narzut slotu poza processRows @360Hz wyniósł 3,0 ms
(zamiast oczekiwanych ~0,2 ms) i oś czasu dalej uciekała. Diagnoza
przebiegami ręcznymi (3000 próbek, ±klient, dekompozycja per slot):
bez klienta narzut = **9 µs** i oś czasu utrzymana idealnie (fix #4
działa); w momencie podpięcia klienta narzut skacze do **~3,2 ms
stałych na slot**. Winowajca: `IPC::message_queue mq(open_only, ...)`
konstruowane w KAŻDYM slocie dla subskrybowanego strumienia
(shm_open+mmap per emisja). Zagadka K6 też rozwiązana: tam klient
odpadał na starcie (pełna kolejka), więc narzut 1,4 ms był czystym
formatowaniem 17 strumieni; fix #4 przesunął timing, klient przeżywa
i płaci otwarcie kolejki co slot.

Przy okazji rozwiązana zagadka znikającego /dev/shm: to systemd-logind
z RemoveIPC=yes (domyślne w Ubuntu) — po zamknięciu ostatniej sesji
użytkownika system usuwa jego pliki shm. Dane kampanii bezpieczne
(kopiowane do repo w trakcie sesji); diagnostyka musi być
jednosesyjna.

### Fix #5 — cache uchwytów kolejek IPC (executorsm.cpp)

`id2Queue_Cache`: kolejka otwierana przy pierwszej emisji do klienta,
uchwyt trzymany do usunięcia kolejki (przepełnienie) lub re-rejestracji
klienta (wtedy jawny erase — stary uchwyt wskazywałby odlinkowany
obiekt). Wzorzec współdzielenia między wątkami identyczny jak
istniejącej mapy klientów. Testy 152/152 (integracyjne ćwiczą tor
xqry→kolejka end-to-end). Oczekiwanie: narzut slotu z klientem
~3,2 ms → rzędu dziesiątek µs + koszt formatowania jednego strumienia.

### Kampania 8: fix #5 zweryfikowany — OŚ CZASU 360 Hz UTRZYMANA
### END-TO-END (wyniki w `results_20260716/rate/`, poprzedni przebieg w `rotated/08`)

> **_NOTE:_** Wyniki kampanii 8 po rotacji w [rotated/09](results_20260716/rate/rotated/09/);
> badanie 1: [rotated/09/study_01](results_20260716/rate/rotated/09/study_01/results.md).

Badanie 1 (360 Hz, 20 000 próbek, 1 klient xqry, SCHED_FIFO 50,
governor performance, taskset):

| Metryka | wartość | budżet 2777,8 µs |
|---|---|---|
| E1 mediana / p99 / max | 1865 / 2243 / 2635 µs | **max w budżecie (94,9%)** |
| **wake_lag mediana / p99** | **22,0 / 357 µs** | płaski — oś czasu trzyma |
| **E2E mediana / p99** | **1932 / 2519 µs** | **obie W BUDŻECIE** |
| E2E p99,9 / max | 29,9 / 43,3 ms | ogon: piki housekeepingu (~0,1%) |

Przewidywanie fixu #5 trafione z nawiązką (prognoza: wake_lag "setki µs";
zmierzone: mediana 22 µs — czysty jitter planisty). **Pierwsze
publikowalne CDF E2E**: silnik z podpiętym klientem dotrzymuje pełnego
rygoru czasu rzeczywistego przy natywnych 360 Hz w medianie i p99;
pozostały ogon (p99,9+) to rzadkie piki ~30-43 ms — adres: isolcpus.
720/1080 Hz: nasycenie bez zmian (E1 1756/1792 µs > budżety) — dryf
liniowy zgodnie z fizyką.

Bilans dnia 1 (@360 Hz, mediana): E1 7290,6 → 1865 µs (**-74,4%**);
E2E: z bezużytecznego (dryf dziesiątki sekund) do **1932 µs w budżecie**;
przepustowość unpaced 137 → ~540 próbek/s (×3,9). Pięć poprawek rdzenia
(AGSE cache, Descriptor const-cache, metaData write-through, leniwe
formatowanie, cache kolejek IPC) — każda: profil → hipoteza → pomiar
na sprzęcie → dziennik.

### Kampania 9: izolacja rdzenia (isolcpus=3 nohz_full=3 rcu_nocbs=3)
### — 2 przebiegi (decyzja prowadzącego: dla testów izolacji wystarczą 2)

> **_NOTE:_** Wyniki po rotacji w [rotated/10](results_20260716/rate/rotated/10/)
> (study_01 = 360 Hz, study_02 = 720 Hz).

Wdrożono w cmdline.txt workera (backup .bak-20260716), migawki stanu
rozszerzone o /proc/cmdline. Wyniki @360Hz vs K8 (bez izolacji):

| Metryka | K8 (bez izolacji) | K9 (izolacja) |
|---|---|---|
| E1 mediana / max | 1865 / 2635 µs | 1888 / 2680 µs (+1,2%) |
| E2E mediana / p99 | 1932 / 2519 µs | 1953 / 2683 µs (w budżecie) |
| wake_lag p99,9 / max | 26,9 / 40,9 ms | 35,6 / 47,2 ms |

**Wynik negatywny dla hipotezy ogona**: izolacja NIE usunęła pików
~40 ms — przetrwały w wake_lag (zdarzenie uderza w fazę snu; E1 max
pozostaje czysty). To nie jest szum planisty ani housekeeping usuwany
przez isolcpus — kandydaci: zdarzenie maszynowe (mmc/firmware
VideoCore/magistrala). Ogon p99,9 ≈ 0,1% pozostaje opisywalnym
artefaktem platformy. Koszt izolacji: +1,2% E1 @360Hz (akceptowalny),
~+8% przy nasyceniu 720 Hz.

**Hipoteza H-izolacja (sformułowana przez prowadzącego):** koszt
poniesiony na izolację xretractor na osobnym rdzeniu zwraca się w
niezależności metryk procesu (E1/E2E/wake_lag) od liczby klientów
xqry działających na rdzeniach 0-2 — weryfikacja: kampania `clients`
(1→2→3 klientów @360 Hz): metryki xretractor nie powinny się
degradować ze wzrostem liczby klientów.

### Projekt testu kontrastowego dsp-simple-fir (@note w REQUIREMENTS.md)

Cel: określić maks. tempo napływu dla PROSTEGO filtru FIR — kontrast
badawczy z pełnym potokiem QRS (~14 etapów SELECT). Baza:
`test/IntegrationTest_parallel/dsp` (okno @(1,25) → mnożenie
element-po-element → `.sumc` → złączenie; 4 etapy), zmodyfikowana
zgodnie z metodyką eksperymentu i dyspozycjami prowadzącego:

1. **Zero artefaktów** (problem przepustowości SD): usunięte
   `STORAGE 'temp'`, wszystkie SELECT `VOLATILE`, praca w /dev/shm.
2. Źródło: `BYTE` z `/dev/urandom` (pamięć, nie SD), interwał 1/RATE.
3. **Odbiór jak w badaniach QRS**: 1 klient xqry → /dev/null,
   przypięty do rdzeni 0-2.
4. Środowisko identyczne z kampaniami: governor performance,
   taskset -c 3, SCHED_FIFO 50 (-t), sonda RDB_BENCH_CSV, 20k próbek.
5. **Eskalacja tempa z regułą stopu**: stopnie 1000 → 2000 → 3000 Hz;
   jeśli mediana E1 (rdzeń obliczeń) przekroczy budżet stopnia,
   kolejne stopnie NIE są testowane (dyspozycja prowadzącego).

Implementacja: `worker/run_fir_contrast.sh`; wyniki do
`results_20260716/fir-contrast/` (results.md + surowe probe_*.csv), commit
konwencją eksperymentu (amend + force-with-lease na wspólnym commicie).

### Kampania clients: H-izolacja POTWIERDZONA w rdzeniu,
### ogon E2E skaluje się z N (wyniki w `results_20260716/clients/`)

> **_NOTE:_** Artefakty: [study_01](results_20260716/clients/study_01/results.md) /
> [study_02](results_20260716/clients/study_02/results.md) /
> [study_03](results_20260716/clients/study_03/results.md) = 1/2/3 klientów.

360 Hz, izolowany rdzeń 3, klienci na 0-2:

| Metryka | 1 klient | 2 klientów | 3 klientów |
|---|---|---|---|
| E1 mediana | 1890,9 µs | 1932,6 (+2,2%) | 1949,3 (+3,1%) |
| E1 max | 2761 µs | 2813 | 2781 |
| E2E mediana | 1956,2 µs | 2008,5 | 2028,8 (+3,7%) |
| E2E p99 | 2659 µs | 2800 | 4779 |
| E2E p99,9 | 37,5 ms | 65,9 ms | 105,5 ms |
| wake_lag mediana | 23,2 µs | 22,8 | 23,6 |

**Werdykt H-izolacji (hipoteza prowadzącego): potwierdzona dla
zachowania typowego** — mediany E1/E2E/wake_lag praktycznie niezależne
od liczby klientów (wzrost ≤3,7% przy potrojeniu N); izolacja
xretractor na rdzeniu 3 skutecznie ekranuje obliczenia od klientów na
0-2, a koszt izolacji (+1,2% E1) zwraca się w tej niezależności.
**Zastrzeżenie**: ogon E2E p99,9 skaluje się ~liniowo z N
(37,5→65,9→105,5 ms ≈ N × zdarzenie ~40 ms) — rzadkie zdarzenie
platformowe multiplikuje się w torze emisji do N klientów; do
odnotowania w paper (ograniczenie), osobne śledztwo opcjonalne.

Dodatkowo (dyspozycja): zapytanie testu FIR zapisane jako wersjonowany
plik `config/dsp-simple-fir.rql` (runner podmienia tempo sedem, jak
rec205-detect.rql w kampaniach QRS).

### Test dsp-simple-fir wykonany (wyniki w `results_20260716/fir-contrast/`)

> **_NOTE:_** Opracowanie: [results.md](results_20260716/fir-contrast/results.md);
> surowe przebiegi sondy:
> [probe_1000hz.csv](results_20260716/fir-contrast/probe_1000hz.csv),
> [probe_2000hz.csv](results_20260716/fir-contrast/probe_2000hz.csv),
> [probe_3000hz.csv](results_20260716/fir-contrast/probe_3000hz.csv).

| Stopień | budżet | E1 mediana | werdykt |
|---|---|---|---|
| 1000 Hz | 1000,0 µs | 392,4 µs | w budżecie ✓ |
| 2000 Hz | 500,0 µs | 398,2 µs | w budżecie ✓ |
| 3000 Hz | 333,3 µs | 384,3 µs | **przekroczony → stop** |

Reguła stopu zadziałała zgodnie z projektem. Wnioski kontrastu:
prosty FIR (4 etapy) kosztuje E1 ≈ 390 µs/próbkę — **4,8× mniej niż
pełny potok QRS** (~1890 µs, ~14 etapów), proporcjonalnie do liczby
etapów potoku. Maks. tempo napływu dla FIR na Pi 400: potwierdzone
w budżecie **2000 Hz**; granica teoretyczna (budżet = E1) ≈ 2550 Hz.
Kontrast do paper'a: ta sama platforma realizuje w rygorze RT prosty
DSP przy 2 kHz i złożoną detekcję QRS przy 360 Hz (natywne tempo EKG).

### Stan celów badawczych na koniec dnia 1 (pkt 21 + @note)

1. "Jak szybkie dane możemy analizować": QRS — 360 Hz utrzymane
   end-to-end (E2E p99 w budżecie), nasycenie ~490-530 Hz; prosty FIR —
   2000 Hz potwierdzone, granica ≈ 2550 Hz.
2. "Ilu klientów": 3 klientów bez wpływu na mediany (H-izolacja
   potwierdzona); ogon p99,9 skaluje się z N (ograniczenie platformy).
3. "Jakie opóźnienie wnosi xretractor end-2-end": @360 Hz mediana
   1956 µs, p99 2659 µs (z klientem, SCHED_FIFO, izolowany rdzeń).

### Plany (otwarte, do decyzji prowadzącego)

1. Śledztwo zdarzenia platformowego ~40 ms (ogon p99,9; przetrwało
   isolcpus; multiplikuje się z N klientów w torze emisji).
2. Podniesienie granicy nasycenia QRS (720 Hz): profil płaski — dalsze
   zyski wymagają zmian strukturalnych (np. mniej etapów pośrednich).
3. Eksperyment na SSD (pkt 18, zapowiedziany w wymaganiach).

### Zamknięcie dnia 1 — bilans (2026-07-16)

Dziewięć kampanii + test kontrastowy w jeden dzień; pięć poprawek
rdzenia silnika, dwie zmiany kontroli środowiska, dwa wyniki negatywne
i cztery rozwiązane zagadki poboczne. Pełna droga @360 Hz (mediany):

| Etap | E1 | E2E | oś czasu |
|---|---|---|---|
| Baseline (rano) | 7290,6 µs | bezużyteczne (dryf) | uciekała |
| Fix #1 AGSE cache | 6842,0 µs | — | — |
| Fix #2 Descriptor const-cache | 4321,7 µs | — | — |
| + governor performance + taskset | 2960,3 µs | — | — |
| Fix #3 metaData write-through | 1984,5 µs | — | — |
| Fix #4 leniwe formatowanie + SCHED_FIFO | 1947,2 µs | — | uciekała (kolejki) |
| Fix #5 cache kolejek IPC | 1865,4 µs | 1932 µs | **utrzymana** |
| + isolcpus (koszt) | 1890,9 µs | 1956 µs | utrzymana, N-niezależna |

Skumulowane: E1 **-74%**, E2E z niemierzalnego do **p99 w budżecie**,
przepustowość unpaced ×3,9, FIR-kontrast 2 kHz. Wyniki negatywne
(zachowane zgodnie z regułą dziennika): FIFO 80 (głodzenie systemu),
isolcpus vs ogon ~40 ms (przetrwał). Zagadki rozwiązane: pływający
governor, /tmp≠tmpfs na Pi, logind RemoveIPC czyszczący /dev/shm,
mechanizm dryfu K6/K7bis (kolejki IPC otwierane per slot).
Wszystkie dane: `results_20260716/{rate,clients,fir-contrast}/` + `rotated/01-08`
na branchu experiment/20260716; infrastruktura i dziennik na master.

> **_NOTE:_** Stan na moment zamknięcia dnia 1; po rotacji z 2026-07-17
> komplet przebiegów rate to [rotated/01-10](results_20260716/rate/rotated/) —
> patrz wpis niżej.

---

## 2026-07-17 — dzień 2

### Rano — rotacja wyników K8/K9 i uzupełnienie referencji w dzienniku

- Rotacja ręczna (prowadzący): wyniki kampanii 8 trafiły do
  [rotated/09](results_20260716/rate/rotated/09/), wyniki kampanii 9 (`study_01`,
  `study_02` + README kampanii) do [rotated/10](results_20260716/rate/rotated/10/);
  katalog roboczy `results_20260716/rate/` opróżniony przed kolejnymi przebiegami.
- Dziennik uzupełniony o względne odnośniki do artefaktów w miejscach,
  gdzie wpisy opisują konkretne badania. Mapowanie kampania → katalog
  zweryfikowane danymi (mediany E1 study_01 zgodne z tabelami wpisów
  dnia 1, daty README kampanii zgodne z chronologią dziennika):

| Wpis dziennika (dzień 1) | Artefakty |
|---|---|
| Baseline | [rotated/01](results_20260716/rate/rotated/01/) |
| Fix #1 — AGSE cache | [rotated/02](results_20260716/rate/rotated/02/) |
| K3 — fix #2 (ondemand) | [rotated/03](results_20260716/rate/rotated/03/) |
| K4 — kontrola środowiska | [rotated/04](results_20260716/rate/rotated/04/) |
| K5 — fix #3 (metaData) | [rotated/05](results_20260716/rate/rotated/05/) |
| K6 — SCHED_FIFO (-t) | [rotated/06](results_20260716/rate/rotated/06/) |
| K7 — FIFO 80 (wynik negatywny, 1 badanie) | [rotated/07](results_20260716/rate/rotated/07/) |
| K7bis — priorytet 50 + fix #4 | [rotated/08](results_20260716/rate/rotated/08/) |
| K8 — fix #5, oś czasu utrzymana | [rotated/09](results_20260716/rate/rotated/09/) |
| K9 — isolcpus, 2 przebiegi | [rotated/10](results_20260716/rate/rotated/10/) |
| clients — H-izolacja | [results_20260716/clients/](results_20260716/clients/) (study_01/02/03 = 1/2/3 klientów) |
| FIR-kontrast | [results_20260716/fir-contrast/](results_20260716/fir-contrast/) |

Konwencja w kampaniach rate: `study_01/02/03` = 360/720/1080 Hz
(wyjątki: `rotated/07` — tylko `study_01`, kampania przerwana;
`rotated/10` — `study_01/02` = 360/720 Hz, decyzja o 2 przebiegach).
Zawartość każdego badania: `results.md` (opracowanie i werdykt),
`e1_probe.csv` (surowa sonda E1/E2E/wake_lag), `metrics.csv`
(temp/CPU/RAM), `state_before.md` / `state_after.md` (migawki stanu
workera — od kampanii 4 z governorem i częstotliwościami per rdzeń,
od kampanii 9 z /proc/cmdline).

### Sekcja Performance Evaluation artykułu wypełniona wynikami

Rozdział 7 main-debs.tex (i tłumaczenie main-debs-pl.tex) wypełniony
danymi kampanii: Setup (platforma + dyscyplina pomiarowa), Throughput
and Latency (tabele z rotated/10 dla 360/720 Hz i rotated/09 dla
1080 Hz), Latency Isolation (kampania clients), Effect of Query-Plan
Depth (fir-contrast). Podsekcje Baselines i Exactness pozostają jako
TODO — brak danych. Oba dokumenty kompilują się czysto (12 stron).

### Decyzja: plan badawczy kampanii baseline (REQUIREMENTS.md)

Do REQUIREMENTS.md dopisany plan dwóch kampanii domykających sekcje
7.5/7.6 artykułu (szczegóły i uzasadnienia w REQUIREMENTS.md, sekcja
„Plan badawczy — kampanie baseline"):

1. **baseline-numpy (priorytet 1)**: potok Pan–Tompkinsa w float64
   (NumPy/SciPy na workerze), dwa tryby raportowane osobno — per-slot
   (odpowiednik E1, z narzutem interpretera) i batch (lfilter);
   dyscyplina środowiska identyczna z kampaniami QRS. Hipoteza: koszt
   semantyki wymiernej pomijalny (callgrind: boost::rational <0,4%),
   różnice zdominuje model wykonania. Ten sam baseline zasila 7.6
   (round-trip interleave/de-interleave vs scipy resample + bitowa
   równość artefaktów między przebiegami).
2. **baseline-flink (priorytet 2, expected fail)**: próba MiniCluster
   na Pi 400 z czterema zastrzeżeniami (4 GB RAM vs JVM, jitter GC/JIT
   przy 360 Hz, brak semantyki slotowej → ryzyko strawmana, nietypowa
   konfiguracja przy izolacji rdzenia); kryterium stopu: 1 dzień
   roboczy, porażka dokumentowana jako wynik negatywny. Opcja
   zapasowa: wariant silnika „engine-double" (przełącznik kompilacji
   double zamiast arytmetyki wymiernej).

### Infrastruktura kampanii baseline-numpy zbudowana i przetestowana dymnie

- `config/pan_tompkins_numpy.py` — wersjonowana implementacja potoku
  (etapy identyczne z rec205-detect.rql, float64; orientacja okna
  przejęta z examples/ecg/ref_float.py, ta sama uwaga o konieczności
  potwierdzenia semantyki AGSE przed publikacją liczb). Tryb `slot`
  emituje CSV zgodny z RDB_BENCH_CSV (analiza tym samym e1_stats.py);
  tryb `batch` — wektoryzowany, R powtórzeń. SCHED_FIFO: własna próba
  sched_setscheduler + okno settle na `chrt -f 50 -p` z runnera
  (własność plików bez zmian — analogia do ścieżki setcap).
- `worker/run_numpy_baseline.sh` — runner wg metodyki kampanii
  (migawki stanu, governor performance z trapem, taskset -c 3 /
  sampler na 0-2, /dev/shm, wersje python/numpy przypięte w
  results.md, commit amend + force-with-lease).
- Smoke test lokalny (x86): tryb slot 3000 próbek @2000 Hz — sonda
  czytelna dla e1_stats.py (E1 mediana 24,4 µs — rząd narzutu
  interpretera widoczny już na x86); batch 650k × 3 — 89 ns/próbkę.
  Zgodność numeryczna slot↔batch: max |Δ| = 8,5e-14 (względnie
  4,9e-16), 0/5000 rozbieżnych decyzji QRS.
- Do wykonania na workerze: pełna kampania (20k @360 Hz slot + batch)
  po decyzji prowadzącego.

### Kampania baseline-numpy wykonana na workerze (branch experiment/20260717)

> **_NOTE:_** Artefakty: [results_20260717/baseline-numpy/](results_20260717/baseline-numpy/)
> (results.md, probe_slot.csv, metrics.csv, state_before/after.md,
> logi obu trybów). Przebiegi 1 i 3, zastąpione powtórzeniem, są od 2027-01-01 w
> [results_20260717_przebiegi_zastapione/](results_20260717_przebiegi_zastapione/).

Przygotowanie: worker zastany na branchu 20260716 z **wyzerowanym**
JOURNAL.md w working tree (0 bajtów, niezacommitowane; przyczyna
nieustalona) — przywrócony `git checkout --`, drzewo czyste przed
badaniem.

Droga do poprawnego SCHED_FIFO — dwie usterki runnera, obie wykryte
dzięki polu `scheduler` w META (drukowanym po fazie settle, więc
rozstrzygającym):

1. **Składnia chrt** (commit 716d5b5): `chrt -f 50 -p PID` każe chrt
   *wykonać* „-p" jako polecenie (exit 127) — poprawnie
   `chrt -f -p 50 PID`. Przebieg 1 pobiegł na SCHED_OTHER (zachowany
   w historii brancha, commit 5dd27bb).
2. **Zły pid** (commit bc2dbda): `$!` po `timeout taskset python3 &`
   wskazuje proces `timeout`, nie interpretera; FIFO nadane rodzicowi
   nie przenosi się na już istniejące dziecko — runner raportował
   sukces chrt, a META dalej OTHER (przebieg 3). Dlatego pipeline
   drukuje `PID <n>` przed settle — runner czyta go teraz z logu.

Porównanie OTHER↔FIFO (przebiegi 1 i 4, identyczne parametry):
mediany praktycznie bez zmian (E1 77,9 → 77,0 µs), różnica wyłącznie
w ogonach — E1 max 754,6 → 328,0 µs, wake_lag max 441,2 → 56,1 µs.
Na rdzeniu izolowanym (isolcpus=3) SCHED_FIFO działa jak domknięcie
ogona, nie akcelerator — spójne z obserwacją K6.

**Wyniki (FIFO 50, taskset -c 3, governor performance, isolcpus=3,
20 000 próbek @360 Hz, python 3.12.3 / numpy 1.26.4):**

| Metryka | mediana | p99 | max | budżet 2777,8 µs |
|---|---|---|---|---|
| E1 (slot) | 77,0 µs | 215,8 | 328,0 | max = 11,8% ✓ |
| E2E (slot) | 112,8 µs | 293,7 | 368,6 | max = 13,3% ✓ |
| wake_lag | 23,2 µs | 42,1 | 56,1 | — |

Batch (650k próbek × 5, bez semantyki slotowej): 709 ns/próbkę,
~1,41 mln próbek/s. Sampler: load1 ≈ 0,48, temp ≈ 36,8°C.

Wnioski dla 7.5(i):

- Per-slot float64 (NumPy) mediana E1 = 77 µs wobec 1891 µs silnika
  (kampania clients, study_01, identyczne warunki) — **czynnik ~24,5×**.
  Zgodnie z hipotezą planu badawczego różnicy NIE wyjaśnia arytmetyka
  wymierna (callgrind: boost::rational <0,4%) — to model wykonania:
  wektoryzowane jądra C/BLAS na oknach kontra interpretowany
  14-etapowy plan zapytań z warstwą storage/metaData/IPC per slot.
  Do uczciwego opisu w artykule: NumPy per slot NIE świadczy usług
  silnika (trwałość, wielu klientów, retrakcja, RQL) — mierzy dolną
  granicę kosztu samych obliczeń w float64.
- wake_lag mediana 23,2 µs — praktycznie identyczny z silnikiem
  (22-23 µs w K8/K9/clients): dyscyplina pomiarowa obu badań jest
  porównywalna (ten sam rdzeń, governor, polityka RT); różnice E1/E2E
  są więc atrybutowalne do warstwy obliczeń, nie do środowiska.
- Batch 709 ns/próbkę to ~×109 wobec trybu slot per próbka — skala
  narzutu interpretera CPython + semantyki slotowej; raportowane
  osobno, nieporównywalne wprost (zgodnie z planem badawczym).

### Kampania baseline-flink, krok 1: instalacja + smoke test —
### wynik pozytywny (branch experiment/20260717, commit 5bd7c27)

> **_NOTE:_** Artefakty: [results_20260717/baseline-flink/](results_20260717/baseline-flink/)
> (results.md, smoke_stdout.log, ram_sample.csv, state_before/after.md);
> skrypt: `worker/run_flink_baseline.sh` (commit 3689650).

Plan badawczy (REQUIREMENTS.md, "kampania baseline-flink, priorytet 2")
spisał cztery zastrzeżenia co do wykonalności na Pi 400, z RAM (4 GB
wobec JobManager+TaskManager+heap+metaspace) jako pierwszym. Krok 1 to
sama instalacja + trywialny smoke test, przed napisaniem równoważnego
dataflow Pan–Tompkinsa — sprawdzenie, czy w ogóle jest co dalej robić,
zanim zainwestuje się czas w port DataStream API.

Wykonano: `apt-get install openjdk-17-jdk-headless` (aarch64, kandydat
17.0.19+10); pobranie `flink-2.3.0-bin-scala_2.12.tgz` (604 MB, ~750
KB/s po WiFi — jedno przerwanie transferu na 120 s timeout, dokończone
`curl -C -`), weryfikacja sha512, rozpakowanie. Struktura pakietu
sprawdzona na sprzęcie, nie z pamięci: `conf/config.yaml` (nie
`flink-conf.yaml` — nazewnictwo od Flink 2.x), checkpointing wyłączony
domyślnie (`execution.checkpointing.interval` nieustawiony, wystarczy
nie dotykać).

**Tryb local/MiniCluster w sensie planu ("jeden JVM")**: nie
`bin/start-cluster.sh` (to uruchamia JobManager i TaskManager jako
odrębne procesy demonów — dwa JVM), ale `bin/flink run -t local` —
CLI embeduje MiniCluster we własnym procesie na czas joba i kończy go
po zakończeniu. To dosłownie realizuje "local, jeden JVM" z planu.

Smoke test: wbudowany przykład `examples/streaming/WordCount.jar`,
pamięć ograniczona przez `-D`: `jobmanager.memory.process.size=768m`,
`taskmanager.memory.process.size=1024m` (razem ~1,75 GB wobec 3,7 GiB
RAM, 0 swap).

| Metryka | wartość |
|---|---|
| exit_code | 0 |
| Job Runtime (Flink) | 2936 ms |
| czas całkowity (JVM start + job) | 18,7 s |
| peak RAM systemowy w trakcie | 568-589 MB (dwa przebiegi) |

**Wniosek kroku 1**: instalacja i wykonanie trywialnego joba w trybie
MiniCluster na Pi 400 są wykonywalne w budżecie pamięci znacznie
niższym niż zastrzeżenie planu sugerowało — dla joba tej skali RAM nie
jest blokerem. To NIE anuluje pozostałych trzech zastrzeżeń planu
(jitter GC/JIT przy 360 Hz per-rekord, brak semantyki slotowej,
nietypowa izolacja rdzenia dla całego JVM na rdzeniu 3) — smoke test
nie mierzył per-rekord, tylko wykonywalność. Kryterium stopu kampanii
(budżet 1 dnia roboczego) nie zostało wyczerpane; krok 1 zajął ~10 min
łącznie z pobraniem.

**Decyzja (do potwierdzenia przez prowadzącego)**: krok 2 — port
równoważnego dataflow Pan–Tompkinsa na DataStream API i pomiar
per-rekord — jest zasadny do podjęcia, bo krok 1 nie sfalsyfikował
wykonalności. Pozostałe trzy zastrzeżenia planu (GC/JIT, semantyka
slotowa, izolacja rdzenia) będą rozstrzygane dopiero na tym etapie.

### Kampania baseline-flink, krok 2: równoważny dataflow Pan–Tompkinsa —
### zastrzeżenie #2 planu (jitter JVM) POTWIERDZONE pomiarem (branch
### experiment/20260717, commit finalny 49669ab)

> **_NOTE:_** Artefakty: [results_20260717/baseline-flink/](results_20260717/baseline-flink/)
> (`results_pantompkins.md`, `probe_flink.csv`, `PanTompkinsFlinkJob.java`,
> `metrics.csv`, migawki stanu); skrypty: `worker/run_flink_pantompkins.sh`
> (commit 4dd891d), poprawka bufora `a6a601c`. Przebieg sprzed tej poprawki jest od 2027-01-01 w
> [results_20260717_przebiegi_zastapione/](results_20260717_przebiegi_zastapione/).

**Implementacja** (`config/PanTompkinsFlinkJob.java`): DataStream API,
łańcuch operatorów BandPass→Derivative→SquareMwi→Threshold→ProbeSink
(Tuple8, te same okna 25/5/30/180 i formuła co
`pan_tompkins_numpy.py --mode slot`), źródło z paced `RichSourceFunction`
(absolutne terminy slotów, identyczny wzorzec co numpy/silnik `-t`).
Klasy legacy (`SourceFunction`/`RichSinkFunction` w pakiecie `.legacy`,
`open(OpenContext)`) zweryfikowane na miejscu przez `javap` na
`flink-dist-2.3.0.jar` przed napisaniem kodu — Flink 2.x przeniósł te
API, ale ich nie usunął. Sonda w formacie `RDB_BENCH_CSV` — analiza tym
samym `e1_stats.py`, bez zmian w narzędziu.

**Odkrycie metodyczne po drodze**: `/dev/shm` czyści się między
zamknięciami sesji SSH (znana zagadka `RemoveIPC=yes` z dnia 1,
[K7bis](#kampania-7bis-priorytet-50--fix-4-i-diagnoza-anomalii-32-ms))
— dwa nieudane manualne smoke testy (pliki zniknęły między poleceniami
`ssh`), naprawione przez łączenie przygotowania danych + przebiegu +
odczytu wyników w JEDNEJ sesji. Potwierdza regułę z K7bis: diagnostyka
na tym sprzęcie musi być jednosesyjna.

**Bug #1 znaleziony i naprawiony — `execution.buffer-timeout`**:
domyślna wartość Flinka (100 ms, potwierdzona przez `javap` —
`StreamExecutionEnvironment.setBufferTimeout` istnieje) opóźnia flush
kanału między operatorami do wypełnienia bufora lub upływu timeoutu;
przy 360 Hz (1 rekord / 2,8 ms) bufor nigdy się nie wypełnia, więc
KAŻDY rekord czekał do 100 ms na flush — to nie własność Flinka pod
testem, to przeoczony parametr tuningu. Fix: `env.setBufferTimeout(0)`
(flush natychmiastowy, rekomendacja Flinka dla low-latency). Efekt
(przebiegi diagnostyczne 20k próbek, taskset -c 3, przed/po fixie):
p99,9 wake_lag 80,1 ms → 19,3 ms (**-76%**); mediana wake_lag bez zmian
(~600 µs) — fix usunął jeden składnik ogona, nie floor mediany.

**Diagnoza #2 — pauzy GC (log `-Xlog:gc*`, taskset -c 3, przed fixem
buffera)**: 54 pauzy na 20 000 rekordów / 60 s przebiegu; najdłuższe:
Full GC (Allocation Failure / Metadata GC Threshold) do **93,4 ms**,
Young GC do **57,2 ms**. Bezpośredni dowód przyczyny ogona — nie
hipoteza, zmierzone.

**Diagnoza #3 — samo-rywalizacja `taskset` z wątkami JVM**: `taskset -c 3`
(dyscyplina identyczna z numpy/silnikiem) zamyka na JEDNYM rdzeniu
zarówno wątek pomiarowy, JAK I własne wątki JVM (GC, kompilator JIT) —
inaczej niż w numpy/silniku (jeden wątek, `taskset` daje wyłączność).
Porównanie diagnostyczne (20k próbek, bez fixu buffera): z `taskset`
max wake_lag = 132,8 ms; bez `taskset` (JVM ma 4 rdzenie, wątki GC/JIT
nie rywalizują z wątkiem pomiarowym) max wake_lag = **18,8 ms**
(**-86%**) — ale mediana wake_lag praktycznie identyczna (659 µs vs
649 µs) w obu wariantach. Wniosek: `taskset` na wielowątkowym runtime
pogarsza NAJGORSZY przypadek (rywalizacja o rdzeń podczas GC), nie
dotyka mediany. Decyzja: kampania oficjalna (committed) zachowuje
`taskset -c 3` dla spójności środowiskowej z resztą eksperymentu —
efekt ten jest udokumentowany jako ograniczenie interpretacyjne, nie
naprawiony (naprawa wymagałaby złamania konwencji izolacji rdzenia
wspólnej dla całego eksperymentu).

**Wynik finalny (kampania oficjalna, po fixie buffera, 20 000 próbek
@360 Hz, governor performance, taskset -c 3, BRAK SCHED_FIFO na JVM —
patrz odstępstwo w skrypcie):**

| Metryka | mediana | p99 | p99,9 | max | budżet 2777,8 µs |
|---|---|---|---|---|---|
| E1 (compute) | 4,7 µs | 49,1 | — | 54 714,8 | max = **1969,7%** |
| E2E | 607,7 µs | 1231,3 | 25 470,6 | 55 745,3 | max = **2006,8%** |
| wake_lag | 593,8 µs | 1105,2 | 24 457,2 | 52 981,6 | — |

**Porównanie z numpy/silnikiem (mediany, ten sam sprzęt, @360 Hz):**

| System | E1/compute mediana | wake_lag mediana | ogon max |
|---|---|---|---|
| Flink (krok 2) | 4,7 µs | 593,8 µs | 52 981,6 µs |
| numpy (float64, interpretowany) | 77,0 µs | 23,2 µs | 56,1 µs |
| silnik RetractorDB (K8/clients) | ~1865 µs (E1) | 22-23 µs | ~40 000 µs |

**Wnioski dla 7.5(ii):**

1. **Zastrzeżenie #1 planu (RAM) — obalone** (krok 1): instalacja i
   wykonanie w budżecie pamięci nie stanowią problemu dla tej skali
   joba.
2. **Koszt czystych obliczeń (E1) — Flink WYGRYWA**: po rozgrzewce JIT
   (20k iteracji) 4,7 µs mediana — szybciej niż numpy interpretowany
   (77 µs) i tego samego rzędu co silnik natywny. Kompilacja JIT
   *pomaga* w typowym przypadku, wbrew a priori intuicji planu.
3. **Zastrzeżenie #2 planu (jitter GC/JIT) — POTWIERDZONE pomiarem,
   liczbowo**: mediana wake_lag (594-659 µs, niezależnie od
   `taskset`/bufora) jest **7-28× wyższa** niż numpy (23,2 µs) i
   silnik (22-23 µs) na IDENTYCZNYM sprzęku — floor nieusuwalny naszą
   dyscypliną środowiska, przypisywalny do samego runtime'u JVM
   (ziarnistość `Thread.sleep`/bezpieczniki JIT), nie do GC (obecny
   też w przebiegu z niemal zerowym wpływem pełnych GC). Ogon (max
   53-135 ms wg wariantu) to bezpośredni, zmierzony efekt pauz GC
   (log `-Xlog:gc`) — 9-49× budżet 2,78 ms.
4. **Zastrzeżenie #3 planu (brak semantyki slotowej) — częściowo
   zaadresowane implementacją** (paced source z absolutnymi terminami
   jak numpy/silnik), ale ujawniło pochodny problem infrastrukturalny
   (buffer-timeout) niewidoczny bez tej implementacji — sama próba
   odtworzenia semantyki slotowej w Flinku była pouczająca.
5. **Werdykt całościowy**: Flink na Pi 400 jest zdolny do przetwarzania
   z medianą lepszą niż baseline numpy, ale kategorycznie NIE spełnia
   rygoru czasu rzeczywistego przy 360 Hz — ogon p99,9/max (24,5-55,7 ms,
   9-20× budżet) wynika ze WŁAŚCIWOŚCI RUNTIME'U (GC, ziarnistość
   planisty JVM), nie z modelu dataflow czy naszej dyscypliny
   środowiskowej, która zresztą w jednym wymiarze (`taskset` na
   wielowątkowym procesie) pogarsza sytuację. To dokładnie zastrzeżenia
   #2/#3 z planu badawczego — teraz z liczbami, nie a priori.

**Kryterium stopu**: budżet 1 dnia roboczego NIE wyczerpany (kroki 1+2
łącznie: kilka przebiegów ~60 s + diagnostyka, rząd wielkości godzin,
nie dnia).

**Decyzja prowadzącego (zamknięcie kampanii)**: kampania baseline-flink
uznana za zamkniętą — materiał dla 7.5(ii) wystarczający, opcje
dalszej optymalizacji (ZGC/Shenandoah, „engine-double") pozostają
niewykorzystane, poza zakresem. Komentarz prowadzącego, wart
odnotowania jako podsumowanie kampanii: **zaskoczenie** — dało się w
ogóle zainstalować i uruchomić na Pi 400 w budżecie pamięci (zastrzeżenie
#1 planu, RAM, było główną a priori obawą); **brak zaskoczenia** — Java/JVM
nie nadaje się do rygoru czasu rzeczywistego (zastrzeżenia #2/#3 planu,
teraz potwierdzone pomiarem, nie a priori). Worker po zamknięciu:
brak procesów java/flink, governor przywrócony do `ondemand`.

### Sekcja 7.5 (Baselines) artykułu wypełniona wynikami obu kampanii

Na polecenie prowadzącego wyniki baseline-numpy i baseline-flink
(z [results_20260717/baseline-numpy/](results_20260717/baseline-numpy/) i
[results_20260717/baseline-flink/](results_20260717/baseline-flink/); katalog `results/`
zostanie na koniec dnia przeniesiony do `results_20260717/`) wpisane do
main-debs.tex i main-debs-pl.tex:

- **7.5 Baselines**: nowa tabela `tab:eval-baselines` (RetractorDB /
  NumPy per-slot / Flink @360 Hz: mediany compute, wake-lag, E2E oraz
  max E2E) + trzy akapity: (i) numpy — czynnik ~25× przypisany modelowi
  wykonania, nie arytmetyce wymiernej (boost::rational <0,4%
  instrukcji), identyczny wake_lag 23 µs jako dowód porównywalności
  środowisk, batch 709 ns/próbkę raportowany osobno; (ii) Flink —
  mediana compute 4,7 µs najniższa z trzech (z uczciwą uwagą o jednym
  przejściu kolejki źródło→operator w sondzie), ale floor wake_lag
  594 µs (~26×) i ogon 25,5/55,7 ms (9–20× budżetu) przypisany logami
  GC; odnotowane oba dostosowania (buffer-timeout=0, brak SCHED_FIFO
  dla JVM) i efekt taskset na wielowątkowym runtime; (iii) werdykt —
  utrzymanie osi slotów wymaga procesu podatnego na dyscyplinę RT,
  którą oba procesy natywne spełniają, a JVM nie.
- Zaktualizowane miejsca „baseline w toku": abstrakt (nowe zdanie
  zamykające z werdyktem baseline'ów), wstęp, otwarcie sekcji 7
  (jedyną zaległą częścią pozostaje 7.6 exactness/replay), akapit
  „Performance evaluation" w Discussion (twierdzenia porównawcze
  ograniczone do modeli wykonania na tej płytce). Komentarze TODO-EVAL
  zawężone do części exactness.
- Kompilacja czysta: EN 12 stron, PL 13 stron, zero ostrzeżeń LaTeX.
- Otwarte: sekcja 7.6 (Exactness and Replay Stability) — nadal TODO,
  czeka na kampanię exactness/replay.

### Przygotowanie kampanii 7.6 — testy dymne lokalne (x86, Debug):
### determinizm artefaktów POTWIERDZONY, round-trip rozplotu ZABLOKOWANY
### błędem silnika

Dwa testy dymne przed budową infrastruktury kampanii (scratchpad,
poza repo; binarki z master:305506f).

**7.6(a) — determinizm artefaktów: wynik pozytywny z jednym
udokumentowanym wyjątkiem.** Wariant rec205-detect.rql z usuniętym
VOLATILE (17 strumieni zapisywanych), 2 przebiegi × 2000 cykli,
porównanie sha256 wszystkich artefaktów: **wszystkie pliki danych
i `.desc` identyczne co do bitu**; różnią się wyłącznie `.meta` —
i to dokładnie w 8 bajtach nagłówka: `metaIndexStore` zapisuje tam
czas utworzenia (`system_clock::now()`, metaIndexStore.cc:36,
nanosekundy epoki). Po odcięciu 8-bajtowego znacznika wszystkie
`.meta` również identyczne. Definicja porównania dla kampanii:
równość bitowa modulo znacznik czasu utworzenia w nagłówku `.meta`
(do jawnego opisania w artykule).

**7.6(b) — tożsamość okrężna: dwa defekty silnika znalezione przed
kampanią.** Ustalenia po drodze: (1) odwołanie do pola przeplotu
wymaga self-referencji (`SELECT c[0] STREAM c FROM a#b`, jak w teście
it_operations); (2) argument `&`/`%` to Δ strumienia usuwanego —
Δ_out = (Δ_c·x)/|Δ_c−x| (compiler.cpp, STREAM_DEHASH_*); (3) rozplot
działa tylko na źródle DEKLAROWANYM (bufor cykliczny) — naturalny
schemat dwufazowy: program 1 zapisuje przeplot jako artefakt,
program 2 DECLARE z pliku artefaktu i rozplata (zgodne z
„transmisyjnością artefaktów" z artykułu).

Test kontrolowany (sa=1..N @1/16, sb=1001.. @1/8, c=sa#sb @1/24,
wzorzec AAB): **przeplot przy różnych Δ dokładny** (c = 1,2,1001,
3,4,1002,… — bez strat, duplikatów, przestawień). Defekty:

1. **Rozplot szybszej składowej: błąd fazy o 1 pozycję.** Argument
   1/16 odzyskuje sb DOKŁADNIE (1001,1002,…,1011 — cor:exact
   potwierdzone dla wolniejszej składowej). Argument 1/8 zamiast
   sa=(1,2,3,4,…) daje (2,1001,4,1002,6,1003,…) — podciąg o dobrej
   gęstości 2/3, ale przesunięty o 1 (indeksy 1,2,4,5,… zamiast
   0,1,3,4,…): wynik zawiera krotki OBU strumieni — wprost narusza
   cor:exact. Podejrzenie: rozjazd floor/ceil w formułach
   Div/Mod (SOperations.hpp: Div = i+ceil((i+1)·dA/dB); poprawne
   pozycje szybszej składowej to i+floor(i·dA/dB)).
2. **`&` i `%` dają identyczne wyjścia** przy tym samym argumencie
   (testowane 4 kombinacje × 2 argumenty) — a realizują formalnie
   różne operatory (Θ vs ~Θ).
3. **Przeplot równych Δ (1/360 # 1/360): składowa B w całości
   nullowa** (c = a0,0,a1,0,… zamiast a0,b0,a1,b1,…) — degeneracja
   w torze STREAM_HASH przy Δa=Δb (przypadek „perfect shuffle",
   formalnie objęty def:interleave).

**Wniosek: kampania 7.6(b) na workerze jest zablokowana do czasu
naprawy rozplotu w silniku** (kandydat: fix #6, SOperations.hpp /
tor STREAM_DEHASH). 7.6(a) jest gotowe do wykonania. Decyzja o
naprawie rdzenia — do prowadzącego.

### Fix #6 — przeplot/rozplot zgodny z definicjami formalnymi
### (decyzja prowadzącego: naprawić i pokryć testem; wskazówka
### prowadzącego: stary test soperations mógł być błędny — potwierdzona)

Diagnoza pełna (trzy współdziałające defekty toru `#`/`&`/`%`):

1. **`Hash` (SOperations.hpp) używał Δ_c zamiast z** = Δb/(Δa+Δb)
   w formułach retPos — maskowane w starym teście jednostkowym przez
   Δa=1 (wtedy Δ_c == z liczbowo). Wskazówka prowadzącego trafna:
   tabela oczekiwań `divmod_operations` była drukowana z implementacji
   (`std::cout` w pętli testu), choć akurat Div/Mod zgadzały się
   z definicjami Θ/~Θ — błędne były miejsca WYWOŁAŃ.
2. **dataModel wołał Hash 1-bazowo** (`count+1`) i traktował wynik
   (indeks postępujący składowej) jak offset WSTECZNY (`revRead`),
   który dla źródeł deklarowanych był w dodatku ignorowany
   (`getPayload` pomija `revRead` dla declared) — stąd „działające"
   przeplatanie deklaracji (przypadkowa poprawność przez kadencję
   prefetch) i zerowe wyniki dla źródeł pochodnych.
3. **DEHASH dostawał `lengthOfSrc`** (licznik rekordów ŹRÓDŁA) zamiast
   0-bazowego indeksu rekordu WYJŚCIOWEGO, przez co offsety zawsze
   wypadały poza zakres → całe wyjście null.

Naprawa (6 plików): `Hash` na z (wzór z def:interleave); nowy
`dataModel::fetchForward` — konwersja indeksu postępującego na offset
wsteczny względem bieżącego licznika źródła (odporna na kadencję
prefetch), historia deklaracji czytana z bufora cyklicznego **bez
mutacji** bieżącego payloadu (nowe akcesory `storage::history/
historySize`), rekord all-null przy niedostępności; wywołania HASH
i DEHASH 0-bazowo; pojemność historii źródeł `#`/`&`/`%` podnoszona
w kompilatorze do stałej `kJunctionHistory=4` (offset wsteczny jest
stały w rekordach niezależnie od proporcji Δ — inaczej niż w AGSE,
gdzie lookback rośnie z oknem; pytanie prowadzącego o wyliczanie
zamiast stałej rozstrzygnięte wyprowadzeniem w komentarzu).

**Ustalenie semantyczne**: Θ (`&`) jest w silniku z natury
nieprzyczynowa — a_n = c_{n+⌈(n+1)Δa/Δb⌉} powstaje PO slocie n —
realizacja przyczynowa opóźnia Θ o jeden slot (rekord 0 = all-null,
poprawnie oznaczony w `.meta`; potem dokładnie a_0, a_1, …). ~Θ (`%`)
jest dokładna od rekordu 0.

Weryfikacja (wzorce liczone z definicji, nie z implementacji):
- jednostkowo: `hash_operations_nonunit_delta` (wyłapuje stary błąd
  z↔Δ_c), `hash_operations_equal_delta` (perfect shuffle),
  `divmod_inverts_hash` (własność cor:exact: Div/Mod trafiają
  w gałąź A/B Hash z tym samym indeksem; 4 pary delt × 200 pozycji);
- integracyjnie: nowy `it_deinterleave_roundtrip` (1/16#1/8 → `&`/`%`,
  porównanie bitowe c/a2/b2 z wzorcami z definicji);
- scenariusze ręczne: dwufazowy round-trip EKG (równe Δ, DECLARE
  z artefaktów): c = b0,a0,b1,a1,…; **a2[1:] == a i b2 == b co do
  bitu**; jednoprogramowy nierówny (deklaracje): dokładny.
- testy: **153/153** (152 stare + nowy; zmiana fazy przeplotu na
  zgodną z definicją nie psuje żadnego istniejącego testu).

**Znane ograniczenie (poza zakresem fixu #6, kandydat na fix #7):**
przeplot źródeł POCHODNYCH (SELECT→`#`) emituje null tam, gdzie
element składowej nie istnieje jeszcze w chwili slotu c — planista
daje c sloty zanim producenci wykonają swoje (kolejność wykonania
sortowana po rInterval rosnąco + nadmiarowe wczesne sloty c);
kampania 7.6 nie jest tym dotknięta (schemat dwufazowy przez
artefakty — zgodny z „transmisyjnością artefaktów" z artykułu).
Odnotowano też pokrewny trop: `STREAM_TIMEMOVE` (operator `>`)
na źródle deklarowanym ignoruje offset (ta sama ścieżka getPayload)
— do osobnego zbadania.

Fix #6 przeniesiony na master cherry-pickiem (e87b9ab; konflikt tylko
w JOURNAL.md — master nie miał wpisów dnia 2 — rozwiązany wersją
z brancha eksperymentu); pełny zestaw testów na masterze: 153/153.

---

## 2026-07-18 — dzień 3: kampania exactness (7.6)

### Rano — domknięcie dnia 2 i przygotowanie kampanii

- Rotacja wyników dnia 2 (zapowiedziana przez prowadzącego):
  `results/baseline-{numpy,flink}` → [results_20260717/](results_20260717/)
  (commit ec9c62d na branchu experiment/20260717).
- Dzień 2 scalony do master squashem (fd221d6) — wzorzec z dnia 1;
  master zawiera fix #6, wyniki baseline w results_20260717/ i dziennik.
- Infrastruktura kampanii exactness na master (27880d2), zgodnie
  z planem badawczym „Część dla 7.6" (REQUIREMENTS.md): trzy badania —
  A replay (2× potok QRS z zapisem WSZYSTKICH 17 strumieni, porównanie
  bitowe artefaktów; `.meta` po odcięciu 8-bajtowego znacznika czasu
  utworzenia), B round-trip przeplotu/rozplotu na kanałach EKG
  (cor:exact, schemat dwufazowy przez artefakty — rozplot wymaga
  źródła deklarowanego), C referencja float
  ([config/resample_roundtrip.py](config/resample_roundtrip.py):
  scipy `resample_poly` i `resample`, round-trip 360→720→360 Hz,
  normy błędu pełna/wnętrze w funkcji N z siatki 1250…650000).
- Decyzja metodyczna: przebiegi unpaced (bez `-t`) — mierzoną
  własnością jest równość bitowa, nie czas; dyscyplina środowiska
  (governor performance, taskset -c 3, /dev/shm) utrzymana dla
  spójności z kampaniami dni 1–2.
- Branch experiment/20260718 utworzony z master (zgodnie z pkt 23:
  master zsynchronizowany z origin na obu maszynach); worker
  zsynchronizowany, kampania uruchomiona przez
  [worker/run_exactness.sh](worker/run_exactness.sh) (rebuild
  Release+probe z fixem #6 + 3 badania + commit konwencją amend).
- Smoke test referencji float lokalnie (x86): `resample_poly` ma błąd
  strukturalny (wnętrze max ~0,5, RMS ~0,11 jednostki ADC; brzegi do
  ~184), `resample` (FFT) schodzi do błędu zaokrągleń float64
  (~1e-13), który rośnie z N — obie metody NIEZEROWE wobec dokładnego
  zera silnika. Liczby do artykułu wyłącznie z workera (przypięte
  wersje: python 3.12.3, numpy 1.26.4, scipy 1.11.4).
- Dodatkowo przygotowany przebieg lokalny x86 (te same parametry:
  rec205, 20 000 próbek, exactness-replay.rql) — hashe artefaktów do
  testu równości MIĘDZYPLATFORMOWEJ (x86-64 vs aarch64) po zakończeniu
  kampanii na workerze.

### Przebieg 1 kampanii: A=OK, B=fałszywy FAIL (błąd weryfikatora,
### nie silnika) — incydent metodyczny odnotowany zgodnie z regułą

> **_NOTE:_** Artefakty tego przebiegu są od 2027-01-01 w
> [results_20260717_przebiegi_zastapione/](results_20260717_przebiegi_zastapione/).

Badanie A (replay) na workerze: **OK** — wszystkie pliki danych,
`.desc` i `.shadow` obu przebiegów identyczne; `.meta` identyczne po
odcięciu 8-bajtowego znacznika czasu utworzenia (klasyfikacja
IDENT-PO-TIMESTAMP w replay_compare.txt).

Badanie B zgłosiło FAIL, ale sprawdzenia merytoryczne PRZESZŁY
(a2[1:]==a i b2==b co do bitu na danych workera); pękło pomocnicze
sprawdzenie wzorca c po stronie nieparzystej. Diagnoza reprodukcją
lokalną w tej samej skali: **zero niezgodności w danych** — błąd był
w mojej formule weryfikatora (w 39995 rekordach c pozycji
nieparzystych jest 19997, porównanie brało `len(c)-n`=19998 elementów;
`np.array_equal` na różnych długościach zwraca False). Poprawka
runnera (porównania na wspólnych prefiksach, commit ddfbd34 na master,
cherry-pick 526d510 na branch), kampania powtórzona w całości.

### Równość międzyplatformowa artefaktów (x86-64 ↔ aarch64) — BONUS

Porównanie hashów badania A z workera (aarch64, Release+probe,
GCC Ubuntu 24.04) z przebiegiem lokalnym x86-64 (Debug, GCC 15.2),
identyczne parametry: **51/51 artefaktów identycznych co do bitu**
(17 strumieni: dane + .desc + .shadow oraz .desc deklaracji).
Uwaga prowadzącego (zasadna a priori): różnice mogłyby wynikać
z odmiennego wyrównania niepakowanych struktur x86 vs ARM — nie
manifestują się, bo artefakty nie są zrzutami struktur C++: layout
rekordu definiuje Descriptor (jawne rozmiary pól, getSizeInBytes),
a obie platformy są little-endian LP64. Ustalenie wzmacnia tezę
o transmisyjności artefaktów między maszynami (sekcja System
artykułu) i jest warte zdania w 7.6.

### Przebieg 2 kampanii: A=OK, B=OK — kampania exactness ZAMKNIĘTA

> **_NOTE:_** Artefakty: [results_20260718/exactness/](results_20260718/exactness/)
> (results.md, replay_hashes_run1/2.txt, replay_compare.txt,
> roundtrip_compare.txt, float_roundtrip.csv, metrics.csv, migawki
> stanu); commit 4f312ef na branchu experiment/20260718.

Wyniki (worker: aarch64 Release GCC 14.2.0, binarka 526d510;
python 3.12.3, numpy 1.26.4, scipy 1.11.4 — wersje przypięte):

**A — stabilność odtwarzania**: dwa przebiegi potoku QRS (20 000
próbek, 17 strumieni zapisywanych) → 67 artefaktów: 51 (dane, .desc,
.shadow) **identycznych co do bitu**, 16 `.meta` identycznych po
odcięciu 8-bajtowego znacznika czasu utworzenia w nagłówku — jedyne
niedeterministyczne bajty, jakie silnik zapisuje. Plus równość
międzyplatformowa (wpis wyżej): te same artefakty na x86-64 i aarch64.

**B — tożsamość okrężna (cor:exact)**: c = a#b (39 995 rekordów
@720 Hz) odtwarza wzorzec definicji przeplotu dokładnie po obu
stronach (parzyste==b: 19 998, nieparzyste==a: 19 997); rozplot:
**a2[1:] == a i b2 == b co do bitu** (Θ z jednoslotowym opóźnieniem,
rekord 0 all-null oznaczony w .meta; ~Θ dokładna od rekordu 0).

**C — kontrast float** (round-trip 360→720→360 Hz, MLII, float64):
- `resample_poly` (FIR polifazowy): błąd WNĘTRZA strukturalny
  i niezależny od długości (RMS ≈ 0,111 jedn. ADC, max 0,39–0,64);
  brzegi do 184,4 jedn. (pełny max stały, pełny RMS maleje z N tylko
  przez rozcieńczenie efektu brzegowego: 6,21 → 0,30).
- `resample` (FFT): błąd na poziomie zaokrągleń float64, ale NIEZEROWY
  i ROSNĄCY z długością nagrania: max |err| 5,68e-13 (N=1250) →
  1,36e-12 (N=650 000); RMS ~2e-13 ≈ względnie ~2e-16.
- Silnik: błąd ≡ 0 potwierdzony jako równość BITOWA, nie jako małe
  residuum numeryczne.

Bilans kampanii: wszystkie trzy badania rozstrzygnięte za pierwszym
kompletnym przebiegiem (drugi przebieg = powtórka po fałszywym FAIL
weryfikatora); dodatkowy wynik ponadplanowy — równość
międzyplatformowa artefaktów. Sekcja 7.6 artykułu może zostać
wypełniona; po niej w Performance Evaluation nie zostaje żaden TODO.

### Sekcja 7.6 artykułu wypełniona — Performance Evaluation kompletna

Rozdział 7 main-debs.tex (i main-debs-pl.tex) domknięty wynikami
kampanii exactness: 7.6 opisuje replay bit-for-bit (modulo 8-bajtowy
znacznik czasu `.meta`) wraz z równością międzyplatformową
x86-64↔aarch64, tożsamość okrężną cor:exact potwierdzoną bitowo
(z uczciwą notą o jednoslotowym opóźnieniu Θ i zdaniem o dokładności
jako wyroczni testowej — złapany fix #6), oraz kontrast float
(resample_poly: strukturalne ~0,11 RMS; resample FFT: błąd rosnący
z N). Zaktualizowane abstrakt, wstęp, otwarcie sekcji 7 i Limitations;
usunięte wszystkie komentarze TODO-EVAL. Kompilacja czysta:
EN 13 stron, PL 14 stron. Commit 9148864 w repo paper-arXiv.

---

## 2026-07-18 — ZAMKNIĘCIE PROCESU EKSPERYMENTÓW (decyzja prowadzącego)

Trzydniowy proces eksperymentów zakończony. Wszystkie kampanie
zaplanowane w REQUIREMENTS.md wykonane, sekcja Performance Evaluation
artykułu kompletna (7.1–7.6, zero TODO). Wyniki zrotowane do katalogów
dziennych, branche eksperymentów squashowane do master i usunięte.

### Skorowidz pomiarów (stan końcowy na master)

| Dzień | Kampanie | Artefakty |
|---|---|---|
| 1 (2026-07-16) | rate K1–K9 (baseline → fix #1–#5 → isolcpus) | [results_20260716/rate/rotated/01–10](results_20260716/rate/rotated/) |
| 1 | clients (H-izolacja, 1/2/3 klientów) | [results_20260716/clients/](results_20260716/clients/) |
| 1 | fir-contrast (głębokość planu, 1–3 kHz) | [results_20260716/fir-contrast/](results_20260716/fir-contrast/) |
| 2 (2026-07-17) | baseline-numpy (7.5 i) | [results_20260717/baseline-numpy/](results_20260717/baseline-numpy/) |
| 2 | baseline-flink (7.5 ii, kroki 1+2) | [results_20260717/baseline-flink/](results_20260717/baseline-flink/) |
| 3 (2026-07-18) | exactness (7.6: replay + round-trip + float) | [results_20260718/exactness/](results_20260718/exactness/) |

Poprawki silnika wyniesione z procesu (wszystkie na master, każda
z drogą profil→hipoteza→pomiar→dziennik): #1 AGSE cache, #2 Descriptor
const-cache, #3 metaData write-through, #4 leniwe formatowanie,
#5 cache kolejek IPC, #6 przeplot/rozplot zgodny z definicjami
formalnymi (153/153 testów). Otwarte kandydatury na przyszłość:
fix #7 (przeplot źródeł pochodnych — planista), STREAM_TIMEMOVE na
źródle deklarowanym, śledztwo zdarzenia platformowego ~40 ms,
eksperyment na SSD (pkt 18).

### Korekta interpretacji ogona ~40 ms w artykule (po zamknięciu pomiarów)

Przegląd rzetelnościowy main-debs.tex wykazał, że artykuł przypisywał
ogon p99,9 (~40 ms) platformie (firmware/SoC) zbyt stanowczo: śledztwo
jest formalnie otwarte (patrz wyżej), a baseline float64 — taktowany
identycznie na tym samym izolowanym rdzeniu — nie zaobserwował ani
jednego takiego zdarzenia w 20 000 slotów (max E2E 368,6 µs), czego
nie da się pogodzić z czysto platformową atrybucją bez dodatkowych
badań. Symetrycznie: zdanie abstraktu o Flinku ("misses the slot
regime by an order of magnitude in its latency tail") było podatne na
kontrę własną Tabelą 5 (ogon silnika 38/49 ms jest tego samego rzędu
co 25,5/55,7 ms Flinka; p99 Flinka mieści się w budżecie).

Poprawki (main-debs.tex + main-debs-pl.tex, EN 13 str. / PL 14 str.,
bibliografia EN nadal od s. 12, kompilacja czysta):

- abstrakt: różnicą wobec Flinka jest teraz próg pobudki ~26× i ogon
  GC pochodzący z samego środowiska uruchomieniowego, nie "rząd
  wielkości w ogonie";
- 7.2: atrybucja ogona przeformułowana na hipotezę (kandydat:
  platforma; kontrargument: czysty przebieg float64; nie można
  wykluczyć interakcji z torem emisji) — przyczyna jawnie
  "nierozstrzygnięta";
- 7.3: "zdarzenie platformowe" → "zdarzenie ogonowe z 7.2";
  ograniczenie "na poziomie platformy" → "badanej konfiguracji, do
  czasu rozstrzygnięcia przyczyny";
- 7.5 (Flink): dopisane uczciwe zdanie, że ogony obu systemów są tego
  samego rzędu, a różnica leży w pochodzeniu (GC potwierdzone logami
  vs zdarzenia o nieustalonej przyczynie) i w progu pobudki;
- Limitations: "platform events" → zdarzenia o nierozstrzygniętej
  przyczynie z odsyłaczem do 7.2.

Wniosek metodyczny: fix #7-adjacent — śledztwo zdarzenia ~40 ms (pkt
"otwarte kandydatury" wyżej) zyskuje na priorytecie, bo od jego wyniku
zależy siła argumentacji porównawczej artykułu.

Stan maszyn na zamknięciu: worker (pi400) — governor przywrócony,
brak procesów pomiarowych, repo do przełączenia na master; nadzorca —
master zsynchronizowany z origin. Artykuł: rozdział 7 kompletny;
poza zakresem procesu pozostają TODO-ANON/TODO-CCS/TODO-TITLE
(kwestie redakcyjne submisji, nie pomiarów).

---

## 2026-07-18 — Śledztwo zdarzeń ~40 ms: plan i start Fazy 0

Otwarcie odrębnego procesu badawczego (poza zamkniętym eksperymentem
wydajnościowym): ustalenie pierwotnej przyczyny rzadkich zdarzeń
30–50 ms w wake_lag (ogon p99,9 silnika; wpisy z dni 1–2 oraz korekta
interpretacji w artykule wyżej). Od wyniku zależy siła argumentacji
porównawczej artykułu (7.2/7.5).

### Co już wiemy (przesłanki wyjściowe)

- zdarzenia trafiają w fazę uśpienia (wake_lag), maksimum compute czyste;
- przetrwały isolcpus/nohz_full/rcu_nocbs — to nie zwykły szum planisty;
- baseline NumPy (identyczne taktowanie, ten sam rdzeń, sampler metryk
  aktywny) — ZERO zdarzeń w 20 000 slotów (max E2E 368,6 µs);
- p99,9 skaluje się ~liniowo z liczbą klientów (tor emisji);
- odstępy między zdarzeniami 0,9–2,6 s (dzień 1).

Hipotezy: H1 platforma system-wide (firmware/SoC/mmc/magistrala);
H2 aktywność własna silnika (IPC boost::interprocess → mmap/IPI TLB
shootdown, zapisy tmpfs → kworker per-cpu, logi); H3 interakcja
(np. sampler/WiFi × silnik). Przesłanka NumPy mocno osłabia czyste H1.

### Plan (fazy)

- **Faza 0 — dyskryminacja bez zmian w silniku (ten wpis):**
  S1 pacer-solo — proces-cień (taktowana pętla bez pracy, FIFO 50) SAM
  na rdzeniu 3, 200 000 slotów (~9 min): czy platforma bez silnika
  generuje zdarzenia ≥ 5 ms? S2 engine-shadow — silnik (konfiguracja
  kampanii rate, 1 klient) na rdzeniu 3 + cień na rdzeniu 2, 5×20 000
  próbek: czy zdarzenia silnika widzi równocześnie niezależny proces na
  sąsiednim rdzeniu? Wokół przebiegów: snapshoty /proc/interrupts i
  /proc/softirqs (delta IPI/CAL = ślad TLB shootdown), dmesg.
  Kryteria werdyktu: cień widzi zdarzenia ≈ jak silnik → H1; cień
  czysty przy zdarzeniach silnika → H2 (z zastrzeżeniem stalli
  per-rdzeń — rozstrzyga Faza 2). Koincydencja czasowa w Fazie 0 tylko
  zgrubna (kotwica silnika znana z widełek launch/exit — sonda nie
  zapisuje czasu bezwzględnego, a silnika nie zmieniamy).
- **Faza 1 — ablacja silnika (jedna zmienna na raz):** 0 klientów →
  wszystkie strumienie VOLATILE → logi/CSV poza SD → WiFi off (SSH po
  eth) → bez samplera. Zniknięcie zdarzeń po przełączniku = trigger.
- **Faza 2 — instrumentacja jądra:** tracer osnoise/hwlat; trace-cmd
  z wyzwalanym snapshotem (sonda przy wake_lag > 5 ms → trace_marker);
  liczniki IPI/CAL; audyt mlockall/majflt; wtedy też dokładna
  koincydencja czasowa.
- **Faza 3 — domknięcie:** poprawka silnika (jeśli H2; oczekiwany
  spadek p99,9 o ~2 rzędy) albo udokumentowana atrybucja platformowa
  (jeśli H1) → aktualizacja main-debs.tex 7.2/7.5 z dowodem zamiast
  hipotezy.

### Decyzje procesowe (odstępstwo od reguł eksperymentu wydajnościowego)

- Branch **experiment/40ms** ZAWIERA skrypty badawcze (potencjalnie
  ślepa uliczka — dlatego nie na masterze, w odróżnieniu od
  poprzednich eksperymentów, gdzie branch niósł wyłącznie wyniki).
  REQUIREMENTS.md pkt 23 poluzowany datowanym wyjątkiem; worker buduje
  binarki Z BRANCHA eksperymentu, nie z mastera.
- Jeśli przyczyna zostanie jednoznacznie ustalona — branch będzie
  squashowany i dołączony do mastera; jeśli śledztwo utknie — zostaje
  niezmergowany jako udokumentowana ślepa uliczka.

### Infrastruktura Fazy 0 (dodana na branchu)

- `config/shadow_pacer.py` — proces-cień: absolutne deadline'y na
  CLOCK_MONOTONIC, mechanizm taktowania identyczny z
  pan_tompkins_numpy.py (porównywalność z opublikowanym baselinem),
  protokół "PID + settle + sudo chrt -f -p 50" jak w
  run_numpy_baseline.sh, SIGTERM = partial dump.
- `config/analyze_40ms.py` — percentyle, zdarzenia ≥ progu, odstępy,
  zgrubna koincydencja (z jawnie raportowaną tolerancją), werdykt.
- `worker/run_40ms_phase0.sh` — badania S1/S2 w konwencji
  run_study.sh (governor, snapshoty, /dev/shm, commit amend + push);
  dodatkowo snapshoty IRQ i dmesg.
- `start_40ms_phase0.sh` — nadzorca: checkout brancha na workerze,
  build z brancha (−DRDB_BENCH_PROBE=ON), S1 → reboot → S2.

Start Fazy 0: uruchomiono `start_40ms_phase0.sh` (S1 200k slotów,
S2 5×20k, build z brancha). Wyniki trafią do
`results/40ms/study_{pacer-solo,engine-shadow}/` na branchu; analiza
i werdykt — kolejny wpis.

### Wyniki Fazy 0 — werdykt: TO NIE PLATFORMA; zdarzenia są
### deterministyczne (start + podpięcie klienta), stan ustalony CZYSTY

> **_NOTE:_** Artefakty: branch `experiment/40ms`,
> [results_20260719/40ms/study_pacer-solo/](results_20260719/40ms/study_pacer-solo/)
> i [study_engine-shadow/](results_20260719/40ms/study_engine-shadow/)
> (results.md, e1_probe.csv per powtórzenie, shadow.csv.gz,
> irq_before/after, dmesg_tail). Kampania: build z brancha,
> S1 → reboot → S2 5×20k, zakończona 12:28.

**S1 pacer-solo** (cień SAM na rdzeniu 3, FIFO 50, 200 000 slotów
≈ 9,3 min): mediana wake_lag 22,5 µs (identyczna jak u silnika!),
**max 57 µs, ZERO zdarzeń ≥ 5 ms**. Platforma z izolowanym rdzeniem
nie generuje sama z siebie niczego — replikacja czystego NumPy na
10× dłuższym przebiegu. H1 (czysta platforma) obalona w praktyce.

**S2 engine-shadow** (silnik rdzeń 3 + cień rdzeń 2, 5×19 999
slotów): silnik 57–83 „zdarzeń" ≥ 5 ms na przebieg (max 39,1–47,5 ms
— znajoma sygnatura ~40 ms odtworzona), **cień równocześnie: ZERO
zdarzeń, max 0,088–0,125 ms** we wszystkich pięciu powtórzeniach.
Zdarzenia NIE są system-wide.

**Analiza klastrowa (przełom):** zdarzenia nie są rozproszone — w
każdym powtórzeniu układają się w DOKŁADNIE dwie serie kolejnych
slotów o liniowo malejącym opóźnieniu (sygnatura pojedynczego stalla
i doganiania osi czasu przez absolutne deadline'y):

| powt. | seria startowa | seria druga | szczyt drugiej |
|---|---|---|---|
| 1 (po reboocie) | sloty 0–36, szczyt 47,5 ms | sloty 679–724, t=1,89 s | 39,9 ms |
| 2–5 | sloty 0–11, szczyt 19,5 ms | sloty ~709–754, t=1,97 s | 39,1–39,5 ms |

Druga seria występuje ZAWSZE w t≈2,0 s od startu pętli — dokładnie w
momencie `sleep 2` skryptu, po którym podpina się klient xqry.
Długość serii ≈ szczyt/(budżet − compute) ≈ 40/(2,78−1,9)… zgadza się
z obserwowanymi 45–47 slotami. Po slocie 800 (stan ustalony) max
wake_lag w CAŁYM przebiegu to **0,50–0,69 ms** — żadnych zdarzeń
przez pozostałe ~53 s, w pięciu powtórzeniach.

**Werdykt:** pierwotna przyczyna to nie „firmware/SoC housekeeping".
Zdarzenia ~40 ms są deterministycznie związane z (a) inicjalizacją
pętli (kotwica czasu ustawiana PRZED rtActivate/mlockall/otwarciem
sondy — executorsm.cpp:617 vs 620–643; transjent startowy, po
reboocie większy: zimny cache) oraz (b) **podpięciem klienta xqry**
(tor komunikacyjny silnika). To wyjaśnia jednym mechanizmem:
przetrwanie isolcpus (zdarzenie wewnątrzprocesowe), trafianie w fazę
snu przy czystym compute, skalowanie p99,9 ≈ N×40 ms z liczbą
klientów (N podpięć), czystość NumPy/cienia (brak IPC) oraz p99,9
kampanii (serie 45+ slotów > 0,1% z 20k slotów → percentyl ląduje w
serii).

**Hipoteza mechanizmu (do potwierdzenia w Fazie 2):** rtActivate robi
`sched_setscheduler(0,…)` = FIFO 50 TYLKO dla wątku przetwarzającego;
wątek komunikacyjny (bt, executorsm.cpp:544) zostaje na SCHED_OTHER i
dzieli rdzeń 3 (taskset przypina cały proces). Przy podpięciu klienta
wykonuje on tworzenie/mapowanie segmentu boost::interprocess, a
`mlockall(MCL_CURRENT|MCL_FUTURE)` wymusza natychmiastową populację
stron nowego mapowania — kandydat na ~40 ms blokady (mmap_lock /
inwersja na blokadzie procesu), której budzący się wątek FIFO nie
może ominąć. Ftrace/osnoise w Fazie 2 ma pokazać, co dokładnie
wykonuje rdzeń 3 w oknie stalla.

**Korekta wcześniejszej interpretacji (dzień 1):** piki „co 0,9–2,6 s"
sprzed izolacji to była INNA populacja (housekeeping, usunięty przez
isolcpus). To, co „przetrwało izolację", to serie start+attach —
pomylone wtedy z tamtą populacją, bo patrzyliśmy na percentyle, nie
na rozkład zdarzeń w czasie.

**Konsekwencje dla artykułu (po Fazie 2):** narracja 7.2/7.3 do
wzmocnienia: ogon p99,9 nie jest losowym szumem platformy, lecz
deterministycznym kosztem zdarzeń łączeniowych (start, attach);
stan ustalony trzyma <0,7 ms przez 5×53 s. To lepsza i mocniejsza
teza niż obecna hipoteza platformowa — ale wymaga potwierdzenia
mechanizmu i najlepiej poprawki (fix #7-adjacent: FIFO/affinity dla
wątku komunikacyjnego albo prealokacja segmentów IPC + przesunięcie
kotwicy za inicjalizację).

**Następne kroki:** Faza 2 skrócona (ablacja Fazy 1 zbędna — trigger
już zlokalizowany): (1) ftrace/osnoise wokół okna attach; (2) przegląd
ścieżki attach w komunikacji IPC (rozmiar segmentu, moment mmap);
(3) kandydat poprawki i powtórka S2 z oczekiwanym zniknięciem drugiej
serii; (4) osobno: przesunięcie kotwicy pętli za rtActivate (usuwa
transjent startowy z metryk). Wtedy decyzja o squash do mastera
(REQUIREMENTS pkt 23, wyjątek).

## 2026-07-18 — Faza 2: mechanizm POTWIERDZONY ilościowo (badanie S3
## mlock-variant); ftrace zbędny — rozstrzygnęły dane sondy

### Ustalenie wstępne bez tracingu

Ponowna analiza danych S2 (sloty wokół początku drugiej serii)
rozstrzygnęła mechanizm szybciej niż planowany ftrace: w każdym
powtórzeniu slot POPRZEDZAJĄCY serię ma **czyste wake (0,03 ms) i
czysty compute (~2 ms), ale e2e = 41,9–42,2 ms**. Stall siedzi więc
wewnątrz `boradcast()` wątku przetwarzającego — między końcem
processRows() a końcem emisji: to pierwsza emisja do świeżo
zarejestrowanego klienta, czyli `message_queue(open_only)`
(executorsm.cpp:503) — shm_open+mmap segmentu kolejki. Rozmiar
segmentu potwierdzony na workerze: **3,77 MB** (3600 komunikatów
× 1 KB + indeks; bufor 10 s × 360 Hz). Kolejne sloty serii to czyste
doganianie (wake dziedziczy spóźnienie, maleje o budżet−compute).

### Badanie S3 (mlock-variant): warianty RDB_MLOCKALL, 3×3 przebiegi

Na branchu dodano przełącznik `RDB_MLOCKALL` w rtActivate
(populate = status quo / onfault = MCL_ONFAULT / off = bez mlockall;
zmiana funkcjonalna za zgodą poluzowanego pkt 23). Silnik @360 Hz,
5000 próbek, klient po 2 s; wyniki
[results_20260719/40ms/study_mlock-variant/](results_20260719/40ms/study_mlock-variant/)
na branchu:

| wariant | max e2e przy attach | zdarzeń wake≥5 ms | szczyt serii |
|---|---|---|---|
| populate (3 przebiegi) | 42,0–42,5 ms | 44–47 | 39,1–40,2 ms |
| onfault (3 przebiegi) | 17,3–17,4 ms | 14–16 | 14,3–14,5 ms |
| off (3 przebiegi) | 17,3 ms | 14 | 14,4 ms |

Polityki wątków (ps -eLo w trakcie biegu): wątek przetwarzający
**FF/50**, wątek komunikacyjny **TS**, oba na rdzeniu 3 — zgodnie z
hipotezą z Fazy 0 (sched_setscheduler(0,…) obejmuje tylko wątek
wywołujący).

### Werdykt Fazy 2

1. **Populacja stron pod MCL_FUTURE potwierdzona jako składnik
   dominujący**: ~25 ms z 42 ms (60%) znika po MCL_ONFAULT;
   identyczność wariantów onfault i off (17,3 ms co do dziesiątych!)
   dowodzi, że reszta nie ma związku z mlockall.
2. **Rezydualne ~17,3 ms** to koszt samego otwarcia/konstrukcji
   kolejki w torze emisji wątku FIFO (shm_open+mmap 3,77 MB +
   pierwszy try_send; kandydat na wyjaśnienie: inicjalizacja indeksu
   segmentu przez wątek komunikacyjny pod muteksem kolejki w shm —
   boost::interprocess bez dziedziczenia priorytetów — do
   potwierdzenia ftrace, jeśli będzie potrzebne).
3. Wniosek do poprawki docelowej (Faza 3): **MCL_ONFAULT jest
   konieczny, ale niewystarczający** — 17,3 ms nadal łamie budżet
   2,78 ms. Pełna poprawka = wyprowadzenie otwarcia/tworzenia kolejki
   poza tor emisji wątku RT (pre-otwarcie w wątku komunikacyjnym przy
   rejestracji `show` + przekazanie uchwytu do id2Queue_Cache, z
   synchronizacją dostępu) + MCL_ONFAULT; osobno przesunięcie kotwicy
   pętli za rtActivate (transjent startowy).

### Incydenty metodyczne (odnotowane zgodnie z regułą)

- **Fałszywy FAIL guardu binarki (2×)**: `strings | grep -q` pod
  `set -o pipefail` — grep -q zamyka potok po trafieniu, strings
  dostaje SIGPIPE (kod 141), pipefail uznaje potok za nieudany.
  Poprawka: grep bezpośrednio na pliku binarnym (commit 4eda822).
- **Samoaktualizacja skryptu w trakcie wykonania**: run_40ms_phase2.sh
  robi `git reset --hard` będąc uruchomionym ze zresetowanego pliku —
  bash kontynuował STARĄ wersję (stary inode), więc poprawka guardu
  nie weszła przy drugim podejściu. Obejście: aktualizacja brancha na
  workerze PRZED wywołaniem skryptu (tak robi start_supervisor.sh —
  wzorzec do zachowania).

Faza 2 zamknięta. Decyzja do podjęcia: implementacja poprawki
docelowej (Faza 3) i po jej walidacji squash brancha do mastera.

## 2026-07-18 — Faza 3: fix #7 zaimplementowany i ZWALIDOWANY;
## śledztwo ~40 ms ZAMKNIĘTE, branch squashowany do mastera

### Implementacja (decyzja prowadzącego: „naprawiamy")

Trzy zmiany (commit fix #7 na branchu, po squashu w masterze):

1. **Pre-otwarcie kolejki klienta w wątku komunikacyjnym** — kolejka
   tworzona i otwierana przy rejestracji `show`; uchwyt trafia do
   id2Queue_Cache pod nowym muteksem map klienckich (trzymanym tylko
   na operacjach na mapach, nigdy przy konstrukcji kolejki);
   rejestracja w id2StreamName_Relation dopiero z gotowym uchwytem —
   przy okazji usunięty istniejący wyścig rejestracja-przed-kolejką.
   Lazy open_only w boradcast zostaje jako tani fallback.
2. **Rozdzielone polityki mlockall** — `mlockall(MCL_CURRENT)`
   (populacja istniejących stron na starcie, przed kotwicą) +
   `mlockall(MCL_FUTURE|MCL_ONFAULT)` (nowe mapowania leniwie).
   RDB_MLOCKALL=populate/off zostaje diagnostycznie.
3. **Kotwica osi czasu za rtActivate i otwarciem sondy** — koszty
   inicjalizacji nie obciążają slotów.

### Iteracja walidacji — wartość dziennika w praktyce

Pierwsza walidacja (study_engine-shadow-fix): attach i start CZYSTE
(sloty 600–800: max 0,50 ms; powt. 2–5 bez zdarzeń w całości), ale
powt. 1 — pierwszy bieg po świeżej instalacji — pokazał NOWĄ serię
~20 ms przy t=50 s: pełne MCL_ONFAULT przeniosło koszt zimnego page
cache binarki w środek biegu (fault z karty SD przy pierwszym
dotknięciu rzadkiej ścieżki kodu). Stąd rozdzielenie polityk (zmiana
2 wyżej). Druga walidacja (study_engine-shadow-fix2) objęła ten sam
scenariusz naturalnie: rebuild+install przed badaniem → powt. 1 znów
było pierwszym biegiem po instalacji.

### Wynik końcowy (study_engine-shadow-fix2, 5×19 999 slotów @360 Hz,
### silnik+klient, cień na rdzeniu 2)

| metryka | przed (S2) | po (fix2) |
|---|---|---|
| zdarzenia ≥ 5 ms / przebieg | 57–83 | **0** (wszystkie 5 powt.) |
| max wake_lag | 39,1–47,5 ms | **0,52–0,61 ms** |
| p99,9 wake_lag | 25–34 ms | **~0,5 ms** |
| mediana wake_lag | 22,5–23,1 µs | 22,4–23,0 µs (bez zmian) |

Redukcja p99,9 o ~50–70×; zdarzenia łączeniowe zniknęły z osi czasu
w całości, łącznie z pierwszym biegiem po instalacji. Mediana
nietknięta — poprawka nie kosztuje nic w stanie ustalonym.
ctest: 153/153 (x86 Debug, valgrind), integracyjne na aarch64
przechodziły w ramach badań.

### Zamknięcie procesu

- Branch experiment/40ms squashowany do mastera (przyczyna ustalona
  jednoznacznie — warunek prowadzącego spełniony) i usunięty;
  wyjątek pkt 23 REQUIREMENTS.md skonsumowany.
- Wyniki wszystkich badań (S1/S2/S3/S4) w
  [results_20260719/40ms/](results_20260719/40ms/) (w chwili wpisu:
  `results/40ms/` na masterze; zrotowane 2026-07-21).
- **Konsekwencje dla artykułu (do osobnej sesji):** sekcje 7.2/7.3/7.5
  main-debs.tex do przepisania na mocniejszą narrację: ogon p99,9 był
  deterministycznym kosztem zdarzeń łączeniowych (start + attach), po
  fix #7 wyeliminowanym — stan ustalony i pełny przebieg trzymają
  <0,7 ms; znika też zastrzeżenie o skalowaniu ogona ×N klientów.
  Wymaga to powtórki kampanii clients (1–3 klientów) i rate na
  poprawionym silniku, żeby tabele artykułu odzwierciedlały nowe
  binarki — pomiary sprzed poprawki pozostają w results/ jako
  dokumentacja drogi.

## 2026-07-18 — Powtórka kampanii rate i clients na poprawionym silniku
## (branch experiment/20260718_40ms)

Decyzja prowadzącego: przeprowadzić pkt 1 następstw śledztwa ~40 ms —
powtórkę kampanii rate (360/720/1080 Hz, 1 klient, 20 000 próbek) oraz
clients (1–3 klientów @360 Hz, 20 000 próbek) na silniku z fix #7, aby
tabele artykułu (7.2/7.3) odzwierciedlały wydanie z poprawką, a nie
pomiary sprzed niej. Po zakończeniu kampanii branch będzie squashowany
do mastera i usunięty; następnie sekcje 7.2/7.3/7.5 artykułu zostaną
przepisane na nową narrację.

Ustalenia metodyczne:

- Branch: `experiment/20260718_40ms` (wyjątek pkt 23 rozszerzony przez
  prowadzącego o ten branch; worker buduje binarki z brancha
  eksperymentu). W praktyce branch startuje z mastera zawierającego już
  fix #7, więc "zmiany funkcjonalne" sprowadzają się do tożsamości
  z masterem — wyjątek dotyczy głównie źródła builda.
- Infrastruktura bez zmian: `start_supervisor.sh rate` +
  `start_supervisor.sh clients --rate-hz 360 --skip-build`, konfiguracje
  `campaign_rate.csv` / `campaign_clients.csv` identyczne jak w
  kampaniach z 2026-07-16 — jedyną zmienną jest wersja silnika
  (one-variable-at-a-time: różnica wyników = efekt fix #7).
- Worker buduje pełny łańcuch `scripts/buildrdb.sh conan ninja probe`
  z brancha (bez --skip-build w kampanii rate): wyniki do publikacji
  muszą pochodzić z udokumentowanego builda, mimo że zainstalowana
  binarka jest treściowo identyczna (ostatnie commity mastera to
  wyłącznie dziennik/wymagania).
- Wyniki trafiają do `examples/experiment/results/{rate,clients}/`
  na branchu (katalogi po squashu 40 ms nie zawierają tych kampanii,
  więc rotacja nie zajdzie — stare wyniki żyją w `results_20260716/`).

Hipotezy przed startem (do weryfikacji, nie do potwierdzenia):

- H-R1: mediany E1/compute bez zmian względem 2026-07-16 (fix nie
  dotyka ścieżki stanu ustalonego).
- H-R2: p99,9 wake_lag @360 Hz spada z ~38 ms do <1 ms (przeniesienie
  wyniku walidacji fix2 na pełną metodykę kampanii z restartami).
- H-R3: w kampanii clients ogon przestaje zależeć od liczby klientów
  (przed poprawką każdy attach wnosił zdarzenie ~40 ms).
- Otwarte: zachowanie @720/1080 Hz — budżet slotu 1,39/0,93 ms jest
  ciaśniejszy niż koszt ~0,5 ms zdarzeń resztkowych; tu poprawka może
  zmienić liczbę przekroczeń budżetu, nie tylko ogon bezwzględny.

### Werdykt powtórki kampanii (2026-07-18, wieczór)

Obie kampanie przebiegły bez incydentów (rate ~18 min z buildem
z brancha, clients ~25 min; restart workera między badaniami oraz
dodatkowy ręczny restart między kampaniami — nadzorca nie restartuje
po ostatnim badaniu kampanii). Wyniki na masterze
w results/{rate,clients} (squash f461529).

> **_NOTE:_** Artefakty: [results_20260719/rate/](results_20260719/rate/)
> i [results_20260719/clients/](results_20260719/clients/)
> (`study_01/02/03` = 360/720/1080 Hz oraz 1/2/3 klientów; każde
> badanie zawiera results.md, e1_probe.csv, metrics.csv, migawki
> stanu). Zrotowane z `results/` 2026-07-21 przed eksperymentem
> core_speed_1 — wpisy powyżej opisują je jeszcze pod starą ścieżką.

Weryfikacja hipotez:

- **H-R1 POTWIERDZONA** — stan ustalony nietknięty: compute mediana
  @360 Hz 1880–1962 µs (poprzednio 1888–1949), wake_lag mediana
  22,4–24,0 µs (poprzednio 22,4–23,6). Różnice w szumie między biegami.
- **H-R2 POTWIERDZONA** — @360 Hz (1 klient): E2E p99,9
  38 061 → **2692 µs** (w budżecie slotu 2777,8 µs!), max
  49 169 → **3251 µs** (117% budżetu); wake_lag p99,9
  35 641 → **471 µs**, max 47 235 → **939 µs**. W surowych danych
  ZERO slotów z wake_lag lub E2E ≥ 5 ms w całych przebiegach
  (4×19 999 slotów @360 Hz łącznie z kampanią clients).
- **H-R3 POTWIERDZONA** — clients 1/2/3: E2E p99,9 =
  2789/2845/2877 µs (poprzednio 37,5/65,9/105,5 ms). Ogon przestał
  skalować się z liczbą klientów — zależność ×N zniknęła wraz
  z przyczyną (attach nie wnosi już zdarzenia). Mediany rosną
  śladowo (E2E +4% przy 3 klientach), jak poprzednio.
- **Kwestia otwarta @720/1080 Hz rozstrzygnięta trywialnie**: compute
  mediana 1838/1845 µs > budżet 1389/926 µs — nasycenie i liniowa
  dywergencja osi czasu jak w 2026-07-16; fix #7 niczego tu nie
  zmienia (i nie miał zmienić). Przepustowość unpaced 518–527
  próbek/s (poprzednio 508–548).

Obserwacja poboczna (poza zakresem, do ewentualnego osobnego
śledztwa): w reżimie NASYCONYM (720/1080 Hz) występują periodyczne
sloty compute ~43–45 ms co ~477–500 slotów (~1 s czasu ściennego).
Zjawisko widoczne identycznie w danych starej kampanii
(results_20260716/rate/rotated/10/study_02: 29 takich slotów, max
43,9 ms) — istniało przed fix #7 i nie dotyczy reżimu RT (nasycenie
jest poza kontraktem czasu rzeczywistego; artykuł raportuje dla
skalowanych częstości tylko medianę/p99 compute). Odnotowane, nie
badane.

Konsekwencja dla artykułu: tabele 7.2 (tab:eval-360, tab:eval-rate),
7.3 (tab:eval-clients) i wiersz RetractorDB w 7.5
(tab:eval-baselines) do podmiany na nowe wartości; narracja o ogonie
z "nierozwiązany" na "zdiagnozowany i wyeliminowany (fix #7)";
twierdzenie RT wzmacnia się z "budżet do p99" na "budżet do p99,9
włącznie" @360 Hz. Branch experiment/20260718_40ms squashowany do
mastera i usunięty; worker wraca na master.

Artykuł zaktualizowany (paper-arXiv, commit a4554a6): tabele
tab:eval-360 / tab:eval-rate / tab:eval-clients i wiersz RetractorDB
w tab:eval-baselines podmienione na wyniki powtórki; akapity o ogonie
w 7.2/7.3/7.5 przepisane (przyczyna zdiagnozowana i wyeliminowana,
opis metody śledztwa i poprawki); abstract, Limitations, Timing
guarantees i Conclusion wzmocnione z "budżet w medianie i p99" na
"budżet do p99,9" (z uczciwym zastrzeżeniem: max slotu 117–126%
budżetu, przy 2–3 klientach p99,9 w granicach 4% budżetu). Obie
wersje (EN 13 s. / PL 14 s.) kompilują się czysto. Pełny łańcuch
zamknięty: śledztwo → fix → walidacja → powtórka kampanii → artykuł.

## 2026-07-21 — eksperyment core_speed_1: pomiar silnika po scaleniu
## zmian wydajnościowych #190/#191/#193 (branch experiment/core_speed_1)

Powód uruchomienia: na masterze wylądowały trzy zmiany dotykające
gorącej ścieżki `processRows` — f3044a5 (#190, eliminacja kopii obiektu
`query`), 5b1cee3 (#191, perf/processrows-hotpath) i 2b8b590 (#193,
investigation/result 1). Poprzednie kampanie (results_20260719, dawne
`results/`) mierzyły silnik sprzed tych zmian, więc tabele artykułu
są nieaktualne.

Zakres i metodyka bez zmian względem powtórki z 2026-07-18: worker
pi400 (kernel 6.8.0-2049-raspi-realtime), governor performance,
`taskset -c 3`, SCHED_FIFO 50, dane w /dev/shm, 20 000 próbek na
badanie, sonda `RDB_BENCH_CSV`, restart maszyny między badaniami.
Baza brancha: master 1750f3a. Poprzednie wyniki zrotowane w całości
do `results_20260719/` (154 pliki), `results/` wystartował pusty.

> **_NOTE:_** Artefakty całego eksperymentu:
> [results_20260721/](results_20260721/) — trzy kampanie
> ([rate/](results_20260721/rate/), [clients/](results_20260721/clients/),
> [fir-contrast/](results_20260721/fir-contrast/)), 37 plików.
> Zebrane do `results/` i zrotowane do `results_20260721/` po
> zamknięciu eksperymentu, żeby kolejny startował z pustego katalogu
> (pkt o rotacji przy dostarczeniu nowego kodu). Poprzedni eksperyment
> leży w [results_20260719/](results_20260719/).

Decyzja zakresowa: mierzymy **wyłącznie master**. Gałąź
`investigation/speed_improvement` ma dalsze, niescalone commity
wydajnościowe (f80e0a9 E3a, 1814030 E3b, c65c782 S1, 9bd9686 S2) —
świadomie poza tym pomiarem, żeby branch eksperymentu pozostał bez
zmian funkcjonalnych (pkt 6). Zweryfikowane po fakcie:
`git diff 1750f3a origin/experiment/core_speed_1` poza `results/`
jest pusty.

### Kampania rate (360/720/1080 Hz, 1 klient)

> **_NOTE:_** Artefakty: [study_01](results_20260721/rate/study_01/results.md) /
> [study_02](results_20260721/rate/study_02/results.md) /
> [study_03](results_20260721/rate/study_03/results.md) = 360/720/1080 Hz.

| f [Hz] | E1 mediana | E1 p99 | przepustowość | E2E mediana | E2E p99,9 |
|---|---|---|---|---|---|
| 360 | 1333,7 µs | 1614,2 µs | 742 próbek/s | 1398,3 µs | 1880,5 µs |
| 720 | 1308,0 µs | 1556,2 µs | 735 próbek/s | 363,1 ms | 733,1 ms |
| 1080 | 1281,3 µs | 1525,9 µs | 754 próbek/s | 4680,5 ms | 9394,6 ms |

Wobec 2026-07-18 @360 Hz: E1 mediana 1880,0 → **1333,7 µs** (−29,1 %),
przepustowość 527 → **742 próbek/s** (+40,8 %), E2E p99,9
2692,1 → **1880,5 µs**, a E2E max spadł ze **117 % budżetu
(przekroczony)** do **78,3 % (mieści się)**. To jakościowa zmiana
twierdzenia RT @360 Hz: budżet slotu jest dotrzymany również
w maksimum, nie tylko do p99,9.

`wake_lag` p99,9 spadł 471,2 → 33,4 µs. Wstępnie zapisałem to jako
podejrzanie duży skok wymagający wyjaśnienia stanem maszyny —
**hipoteza obalona przez własne dane kampanii**: przy 360 Hz
wykorzystanie budżetu spadło z ~68 % do ~48 %, więc zaległość slotowa
przestaje się kumulować. Potwierdzenie w badaniach 720/1080 Hz, gdzie
`wake_lag` rośnie monotonicznie do setek ms — to nasycenie kolejki,
nie jitter pobudki.

Ustalenie główne: pojemność silnika jest **płaska i wynosi
~735–754 próbek/s** niezależnie od zadanej częstości (E1 mediana
~1,3 ms w każdym z trzech badań). 720 i 1080 Hz to czyste nasycenie.

Kwestia otwarta: siatka 360/720/1080 nie lokalizuje nowego sufitu —
leży on teraz między 360 a 720 Hz, a żaden stopień go nie próbkuje.
Do rozstrzygnięcia w kolejnym przebiegu dogęszczoną drabinką
(np. 480/540/600/660 Hz).

### Kampania clients (1/2/3 klientów @360 Hz)

> **_NOTE:_** Artefakty: [study_01](results_20260721/clients/study_01/results.md) /
> [study_02](results_20260721/clients/study_02/results.md) /
> [study_03](results_20260721/clients/study_03/results.md) = 1/2/3 klientów.

| klienci | E1 mediana | E2E p99,9 | wake_lag p99,9 |
|---|---|---|---|
| 1 | 1300,7 µs | 1834,8 µs | 31,3 µs |
| 2 | 1330,0 µs | 1872,7 µs | 33,9 µs |
| 3 | 1361,3 µs | 1912,9 µs | 32,3 µs |

Przyrost 1→3 klientów: E1 mediana +4,7 %, E2E p99,9 +4,3 %,
`wake_lag` bez trendu. Wniosek H-R3 z 2026-07-18 (ogon nie skaluje się
z liczbą klientów) utrzymany, teraz z większym zapasem budżetu.
Badanie 1 tej kampanii odtwarza rate@360 Hz z dokładnością ~2 %, co
potwierdza powtarzalność punktu odniesienia między kampaniami.

### Test kontrastowy FIR (dsp-simple-fir)

> **_NOTE:_** Artefakty:
> [results_20260721/fir-contrast/](results_20260721/fir-contrast/)
> ([results.md](results_20260721/fir-contrast/results.md) + `probe_{1000,2000,3000,4000}hz.csv`).
> Bez migawek stanu i metrics.csv — `run_fir_contrast.sh` ich nie
> zbiera, w odróżnieniu od `run_study.sh`.

Drabinka rozszerzona z 1000/2000/3000 na 1000–5000 Hz, bo przy
poprzednim sufizie ~2522 próbek/s i spodziewanym +40 % wszystkie trzy
stare stopnie musiały przejść, zostawiając sufit niewyznaczony.

| f [Hz] | budżet | E1 mediana | przepustowość | E2E mediana |
|---|---|---|---|---|
| 1000 | 1000,0 µs | 259,7 µs | 3800 próbek/s | 310,2 µs |
| 2000 | 500,0 µs | 255,1 µs | 3909 próbek/s | 559,0 µs |
| 3000 | 333,3 µs | 254,0 µs | 3935 próbek/s | 609,7 µs |
| 4000 | 250,0 µs | 251,3 µs | 3946 próbek/s | 434,4 ms |

Reguła stopu zadziałała na 4000 Hz i to na włos: 251,3 µs vs 250,0 µs,
przekroczenie o 1,3 µs (0,5 %). Sufit FIR to ~3950 próbek/s wobec
~2522 poprzednio (**+56 %**); poprzednio eskalacja urywała się już na
3000 Hz (384,3 µs > 333,3 µs).

**Zastrzeżenie do reguły stopu — do rozstrzygnięcia.** Reguła patrzy
wyłącznie na E1, a E2E przekracza budżet slotu wcześniej: już przy
2000 Hz E2E mediana 559,0 µs > 500,0 µs budżetu (przy E1 na poziomie
51 % budżetu), przy 3000 Hz 609,7 µs > 333,3 µs. Jeśli kryterium
czasu rzeczywistego ma być dostarczenie wyniku w slocie, a nie samo
obliczenie, sufit FIR wynosi między 1000 a 2000 Hz, nie ~3950
próbek/s. Obie liczby mierzą co innego i nie wolno ich mieszać
w artykule — wymaga decyzji, którą raportujemy jako „przepustowość
FIR".

### Uwagi infrastrukturalne

- Restarty workera trwały 5–15 min, co wyglądało na wolny rozruch.
  Logi rozstrzygnęły inaczej: `systemd-analyze` = 6,571 s (kernel) +
  17,183 s (userspace) = **23,755 s**, brak jednostek failed,
  `uptime -s` pokazuje start ~22 s po wydaniu `reboot`. Czas zjada
  wywołanie `ssh_worker "sudo -n reboot"` w nadzorcy, które nie
  kończy się po zerwaniu połączenia — dopiero po jego powrocie
  startuje `wait_for_worker` (stąd mylące „odpowiada po 10s").
  Wpływu na wyniki brak: `journalctl --list-boots` potwierdza pięć
  osobnych rozruchów, po jednym na badanie (pkt 4 spełniony).
  Do poprawy: timeout na tym wywołaniu.
- Dodane `sync` przed `sudo -n reboot` (master d643b6e) — worker
  trzyma system i repozytorium na karcie SD, a wyniki są commitowane
  tuż przed restartem.
- `state_before.md` nie zapisuje `uptime -s` ani czasu startu systemu,
  więc artefakty nie dowodzą wprost restartu z pkt 4 (tym razem
  dowiodły go logi zbierane ręcznie po fakcie). Do dopisania
  w migawce stanu.
- Nadzorca przerwał start kampanii `clients` na `git push` odbitym
  przez remote: commity powstają na workerze (`--amend`), więc
  lokalny branch na hoście zostaje w tyle po każdej kampanii.
  Obejście doraźne: `git reset --hard origin/<branch>` na hoście
  przed kolejną kampanią. Do poprawy w skrypcie.

Wynik eksperymentu: jeden commit na `experiment/core_speed_1` zgodnie
z pkt 5 — rotacja poprzednich wyników do `results_20260719/`, trzy
kampanie, rotacja własnych wyników do `results_20260721/` i ten wpis.

Przy okazji rotacji wyszła usterka dokumentacyjna: rotacja z
2026-07-21 przeniosła dane do `results_20260719/`, ale **nie
zaktualizowała odwołań w dzienniku** — cztery wskaźniki
(`NOTE` Fazy 0 śledztwa 40 ms, link do `study_mlock-variant`,
lokalizacja wyników S1–S4 oraz wyników powtórki kampanii) prowadziły
do `results/`, czyli po rotacji do danych *innego* eksperymentu.
Poprawione w tym samym commicie; proza opisująca stan z dnia wpisu
została nietknięta (pkt 27), a aktualną lokalizację wskazują dopisane
bloki `NOTE`. Wniosek na przyszłość: rotacja katalogu wyników musi
obejmować przegląd odwołań w JOURNAL.md — inaczej linki cicho
zmieniają znaczenie zamiast się psuć.

## 2026-07-21 — eksperyment core_speed_1 (powtórka): pomiar po fixie
## buforowania textSourceRO (#195)

Powód uruchomienia: w rozkładzie E1 od dawna siedziały odstające sloty
~1,2 ms. Artykuł raportował je uczciwie, ale ich nie tłumaczył, co było
słabym punktem wobec śledztwa ~40 ms, gdzie przyczynę wskazano.
Przyczynę ustalono i usunięto (#195, `f458c0f`), więc tabele artykułu
opisywały silnik, którego już nie ma.

**Przyczyna odstających slotów.** `textSourceRO` wyłączał buforowanie
`fstream` (`pubsetbuf(nullptr, 0)`) dla każdego źródła. libstdc++ schodzi
wtedy do bufora 1-znakowego, więc `myFile_ >> token` kosztuje ruch I/O na
znak. Strumienie deklarowane ze współczynnikami mają okres `1` (1 s), więc
raz na `rate` slotów silnik przepisywał cały plik tekstowy znak po znaku
wewnątrz `processRows`. Odcisk palca w danych `results_20260721/`: sloty
odstające leżą **dokładnie** na indeksach `k·P − 1`, gdzie `P` = tempo
źródła w Hz — zero wyjątków w 80 000 slotów; amplituda niezależna od
tempa, ale liniowa w BAJTACH pliku współczynników (FIR 208 B → ~960 µs;
QRS 69 B + 12 B → ~470 µs). Potwierdzenie eksperymentalne na workerze
(trzy ramiona, te same 26 wartości, różne dopełnienie białymi znakami):
208 B → 959,7 µs, 416 B → 1829,8 µs, 832 B → 3585,1 µs, regresja
**4,209 µs/bajt**. Fix: bufor włączony tylko dla plików zwykłych
(`stat` + `S_ISREG`); źródła nieregularne (urządzenia, FIFO) zostają
nieburowane, bo tam bufor czytałby w przód poza bieżącą krotkę.
Drugi krok: `std::from_chars` zamiast `std::istringstream` w `parseAs`,
tylko dla typów całkowitych — dla zmiennoprzecinkowych `from_chars`
przyjmuje `"inf"/"nan"`, gdzie strumień daje 0 (cicha zmiana danych,
złapana testem różnicowym, nie przez ctest).

Metodyka bez zmian. Baza brancha: master `f458c0f`. Rotacja: wyniki tego
eksperymentu trafiły do `results_20260721_bufferfix/`, **nie** do
`results_20260721/` — poprzedni eksperyment zamknął się tego samego dnia
kalendarzowego i konwencja „po dacie" wskazałaby ten sam katalog, mieszając
dwa eksperymenty o identycznej strukturze wewnętrznej. Konwencja nazewnicza
jest wadliwa z założenia i wymaga poprawki.

> **_NOTE:_** Artefakty: [results_20260721_bufferfix/](results_20260721_bufferfix/)
> — trzy kampanie ([rate/](results_20260721_bufferfix/rate/),
> [clients/](results_20260721_bufferfix/clients/),
> [fir-contrast/](results_20260721_bufferfix/fir-contrast/)).
> Punkt odniesienia (silnik sprzed fixa): [results_20260721/](results_20260721/).

### Wynik główny: tryb graniczny usunięty, składowa jitterowa nietknięta

Nadwyżka slotu granicznego wobec mediany, stary → nowy silnik:

| badanie | stary | nowy |
|---|---|---|
| rate 360 Hz | 473,0 µs | **59,3 µs** |
| rate 720 Hz | 480,5 µs | **58,0 µs** |
| rate 1080 Hz | 473,8 µs | **77,4 µs** |
| clients 1/2/3 | 466,3 / 469,8 / 470,7 µs | **59,0 / 58,5 / 59,5 µs** |
| FIR 1000–4000 Hz | 962,8 / 968,5 / 971,3 / 974,3 µs | **42,6 / 44,6 / 45,0 / 43,4 µs** |

Kontrola rozstrzygająca w danych FIR: **maksimum slotu poza granicą nie
drgnęło** (431,0–433,6 µs przed, 426,1–431,8 µs po). Zmienił się wyłącznie
tryb strukturalny; składowa jitterowa jest ta sama. Bez rozbicia rozkładu
na tryby ta kontrola nie była możliwa.

Skutek: globalne maksimum przestało być slotem granicznym. FIR @1000 Hz —
max E1 ze **123,5 % budżetu do 43,2 %**, max E2E ze 128,1 % do 46,5 %.

### Wynik uboczny: outliery wake_lag były skutkiem trybu granicznego

Hipoteza postawiona po zobaczeniu spadku wake_lag max 219–317 → 37–44 µs,
zweryfikowana pozycyjnie: w starym przebiegu trzy największe wartości
`wake_lag` (317, 279, 262 µs) leżą **wszystkie** na `iter % 360 == 0`,
czyli w slocie bezpośrednio po granicznym; w nowym pięć największych
(44, 41, 39, 39, 38 µs) leży na pozycjach bez struktury. Mechanizm:
przekroczenie budżetu o 470 µs sporadycznie przesuwało pobudkę następnego
slotu. W medianie niewidoczne (22,6 vs 21,4 µs), w maksimum tak.
Twierdzenie „wake-up lag nie przekracza 0,32 ms" przez cztery przebiegi
360 Hz staje się **„nie przekracza 0,05 ms"** (47,1 / 38,9 / 36,5 / 44,2 µs).

### Wynik negatywny: zdarzenia ~43 ms NIE zniknęły

| badanie | zdarzenia >5 ms stary → nowy | E2E mediana (głębokość nasycenia) |
|---|---|---|
| 360 Hz | 0 → 0 | brak nasycenia |
| 720 Hz | 19 → **0** | 363 ms → 93 ms |
| 1080 Hz | 16 → **14** | 4680 ms → 5198 ms |

Przy 1080 Hz zostały, w tej samej skali (max E1 43628,6 → 43692,6 µs).
Nie mają związku z fixem i wiążą się z **głębokim nasyceniem**: przy
360 Hz nie ma ich nigdy, przy 720 Hz zniknęły razem ze spadkiem zaległości,
przy 1080 Hz trzymają się mocno. Konsekwencja dla artykułu: twierdzenie
`sec:eval-latency`, że ogon ~40 ms został „eliminated", jest prawdziwe
wyłącznie dla konfiguracji nieprzesyconej i wymaga zawężenia zakresu —
inaczej recenzent znajdzie 14 zdarzeń po 43 ms w artefakcie z 1080 Hz.
Te zdarzenia były już w kampanii z 2026-07-21; utonęły, bo nikt nie
rozbił rozkładu nasyconego przebiegu na tryby.

### Ustalenie metodyczne: „przepustowość" jako 1/średnia jest zanieczyszczona

Raportowana przepustowość liczona jest jako 1/średnia, a średnia łapie
rzadkie zdarzenia skrajne: przy 720 Hz 19 zdarzeń po ~43 ms dokłada ~41 µs
do średniej na slot i samo to daje różnicę 735 → 774 próbek/s, mylnie
wyglądającą na efekt fixa. Na medianie różnica schodzi do ~2 %
(1/mediana: 750/765/780 stary, 751/780/747 nowy). **Twierdzenie o płaskiej
pojemności opierać na medianie, nie na średniej.**

### Decyzja: kryterium sufitu

Nowe dane FIR dają cztery różne sufity zależnie od definicji: mediana E1
w budżecie → ~3930 próbek/s; każdy slot E1 → między 2000 a 3000 Hz;
mediana E2E → 2000 Hz (489,0 < 500); **każdy slot E2E → 1000 Hz**
(przy 2000 Hz max 758,8 > 500). Przyjęto **„każdy slot E2E w budżecie"**,
a wartość ~3930 próbek/s raportowana osobno jako przepustowość, nie sufit
czasu rzeczywistego. Uzasadnienie: twierdzenie RT dotyczy dostarczenia
wyniku w slocie, a kryterium „w każdym slocie" jest jedyne odporne na
pytanie „a co z p99,9". Przy tym kryterium: **QRS trzyma 360 Hz**
(E2E max 1860–1935 µs = 67–70 % budżetu w czterech przebiegach),
**FIR trzyma 1000 Hz** (46,5 %).

Uwaga: mediana E2E FIR @2000 Hz zeszła z 559,0 do 489,0 µs, czyli weszła
do budżetu. Przy kryterium medianowym sufit FIR przesunąłby się z „poniżej
2000" na „2000" — kolejny powód, żeby kryterium ustalić raz i trzymać.

### Zastrzeżenie do odczytu median

Mediany E1 w kampanii `clients` wyszły o 1–4 % wyżej niż w starej
(1300,7 → 1350,5 przy jednym kliencie). To **nie jest regresja**: kontrola
wewnątrz danych — ta sama konfiguracja (360 Hz, 1 klient) zmierzona dwa razy
*starym* silnikiem dała 1333,7 (kampania rate) i 1300,7 (kampania clients),
czyli rozrzut 2,5 % między kampaniami. Skutek dla tekstu: przyrost mediany
od 1 do 3 klientów spada z +4,7 % do +2,6 % i przestaje być monotoniczny —
teza o izolacji robi się mocniejsza (wpływ liczby klientów jest mniejszy
niż szum między przebiegami).

### Usterka infrastruktury: wait_for_worker wiesza się deterministycznie

Cztery restarty na cztery zakończyły się zawieszeniem sondy dostępności
w `lib/common.sh`. `ssh -o ConnectTimeout=5 ... true` łączy się w oknie
wczesnego rozruchu i sesja nigdy nie wraca — `ConnectTimeout` bounduje
tylko zestawienie TCP. Gorzej: skoro `ssh` nie wraca, **ciało pętli się nie
wykonuje**, więc licznik `waited` zostaje na zerze i zadeklarowany timeout
600 s nigdy nie wystrzeliwuje. Zawieszenie jest trwałe i ciche.

Dlaczego nie ujawniło się wcześniej: poprzednio wywołanie `sudo -n reboot`
samo nie wracało przez kilka minut (usterka odnotowana we wpisie
z 2026-07-21) i mimowolnie przepuszczało workera przez rozruch, zanim ruszyło
`wait_for_worker`. Po dodaniu `sync` przed `reboot` (`d643b6e`) wywołanie
zaczęło wracać po ~2 s i sonda trafia prosto w rozruch. **Dwie usterki
maskowały się nawzajem; naprawa jednej odsłoniła drugą.**

Obejście doraźne: watchdog po stronie nadzorcy ubijający sondę starszą niż
60 s. Kampanie dokończono bez utraty danych. Do poprawki na masterze przed
kolejnym eksperymentem: `timeout 15 ssh …` wokół sondy plus
`-o ServerAliveInterval=5 -o ServerAliveCountMax=3` (jak w `ssh_worker`)
i przeniesienie inkrementacji `waited` tak, żeby timeout faktycznie działał.

### Otwarte

1. Siatka 360/720/1080 nadal nie lokalizuje sufitu — leży między 360 a 720 Hz.
   Dogęszczenie (540/600/660/700) jako osobna kampania, po wejściu poprawki
   `wait_for_worker` i nowej siatki na mastera. Świadomie NIE łączone z tą
   powtórką, żeby nie zmieniać dwóch rzeczy naraz i nie stracić pary
   porównawczej ze starym silnikiem.
2. Zdarzenia ~43 ms przy nasyceniu — przyczyna nieustalona; czy to ta sama
   ścieżka co ogon ~40 ms, czy zjawisko wtórne do zaległości kolejkowej.
3. Konwencja nazewnicza rotacji („po dacie") kolizyjna dla dwóch eksperymentów
   tego samego dnia.
4. Resztkowa nadwyżka graniczna ~43–59 µs: `std::string` per token
   w `readTokenFromFstream` i `payload::setItem` na `std::any`. To drugie
   pokrywa się z planowanym P1 E4 na `investigation/speed_improvement`.

## 2026-07-21 — poprawka harnessu i zagęszczona siatka temp (przygotowanie
## eksperymentu thick_mesh)

Zamknięcie punktu 1 z listy otwartych powyżej wymagało wcześniej dwóch zmian
infrastruktury, obie na masterze (branch eksperymentu nie może zawierać zmian
funkcjonalnych, pkt 6).

**`wait_for_worker` (`lib/common.sh`).** Sonda opakowana w `timeout 15`, dołożone
`ServerAliveInterval/CountMax` jak w `ssh_worker`, a odmierzanie czasu przeniesione
z sumowania `sleep` na zegar (`date +%s` i termin). Sumowanie było błędne
niezależnie od zawieszania: nieudana iteracja trwa tyle, ile sonda plus `sleep`,
więc licznik przyrostowy zawyżał faktyczny timeout. Zweryfikowane: host osiągalny —
powrót po 3 s; host nieosiągalny z `timeout_s=5` — `die` po 5 s zamiast wiszenia.

**Siatka.** Nowa kampania `rate_dense` (`config/campaign_rate_dense.csv`):
360 / 540 / 600 / 660 / 700 Hz, 1 klient, 20 000 próbek. Kampania ma własną nazwę,
własny plik konfiguracji i własny katalog wyników — siatka rzadka i gęsta nie
mieszają się w jednym zestawie. W `start_supervisor.sh` wprowadzone `CAMPAIGN_KIND`
(układ kolumn CSV i treść celu) obok `CAMPAIGN` (nazwa własna), więc `rate_dense`
dziedziczy zachowanie `rate` bez powielania kodu.

Dobór stopni: pojemność wynosi ~750 próbek/s (mediana), a 360 Hz jest trzymane
z ~52 % zapasu, więc 480 i 540 Hz niemal na pewno przejdą — punkty poniżej 540
kupowałyby restart workera za potwierdzenie rzeczy już wiadomej. Przedział
faktycznie próbkujący przejście to 600–720 Hz (stosunek żądania do pojemności
0,80–0,96). 360 Hz zostaje jako kotwica kalibracyjna: zmienność między kampaniami
wynosi ~2,5 %, więc bez punktu wspólnego nie dałoby się odróżnić przesunięcia
sufitu od dryfu maszyny.

Kryterium oceny — zgodnie z decyzją z wpisu wyżej — „każdy slot E2E w budżecie".

## 2026-07-22 — eksperyment thick_mesh: sufit utrzymywanego tempa ZLOKALIZOWANY
## (480 Hz), dwie kampanie: rate_dense i rate_fine

Zamknięcie punktu 1 z listy otwartych eksperymentu core_speed_1. Dwie kampanie na
wspólnej gałęzi `experiment/thick_mesh`, silnik bez zmian (master `f458c0f` + wyłącznie
infrastruktura eksperymentu).

> **_NOTE:_** Artefakty: [results_20260722_thick_mesh/](results_20260722_thick_mesh/) —
> [rate_dense/](results_20260722_thick_mesh/rate_dense/) (360/540/600/660/700 Hz)
> i [rate_fine/](results_20260722_thick_mesh/rate_fine/) (360/420/450/480/510 Hz).

### Wynik

| Hz | budżet | E1 max | E1max% | E2E max | E2Emax% | wake_lag p99 | kryterium |
|---|---|---|---|---|---|---|---|
| 360 | 2777,8 | 1698,0 | 61,1 % | 1780,4 | 64,1 % | 25,7 | **przechodzi** |
| 420 | 2381,0 | 1851,0 | 77,7 % | 1984,3 | 83,3 % | 28,7 | **przechodzi** |
| 450 | 2222,2 | 1845,6 | 83,1 % | 1992,5 | 89,7 % | 29,4 | **przechodzi** |
| 480 | 2083,3 | 1824,9 | 87,6 % | 1928,8 | 92,6 % | 28,7 | **przechodzi** |
| 510 | 1960,8 | 1845,6 | 94,1 % | 2424,4 | 123,6 % | 443,9 | nie |
| 540 | 1851,9 | 1772,2 | 95,7 % | 2630,0 | 142,0 % | 486,3 | nie |
| 600 | 1666,7 | 1770,0 | 106,2 % | 6056,8 | 363,4 % | 655,2 | nie |
| 660 | 1515,2 | 1761,9 | 116,3 % | 8014,8 | 529,0 % | 2598,5 | nie |
| 700 | 1428,6 | 1766,5 | 123,7 % | 9569,8 | 669,9 % | 4157,3 | nie |

**Sufit utrzymywanego tempa: 480 Hz**, próg w przedziale (480, 510]. Dotychczasowe
twierdzenie artykułu („siatka lokuje sufit między 360 a 720 Hz, nie lokalizując go
dokładniej") można zastąpić liczbą.

**Przejście jest progiem, nie degradacją.** `wake_lag` p99 skacze z 28,7 na 443,9 µs
w jednym kroku 30 Hz (15×), przy czym cztery stopnie poniżej trzymają się w paśmie
25,7–29,4 µs — zaległości nie ma wcale.

**Mechanizm progu.** W reżimie bez ślizgu maksimum E2E jest stałe (~1930–1990 µs).
Ślizg zaczyna się tam, gdzie to maksimum zrównuje się z budżetem: slot przekraczający
budżet opóźnia następny i zasiewa zaległość, która się kumuluje. Czyli próg ślizgu
i kryterium „każdy slot E2E w budżecie" pokrywają się **nie z definicji, tylko
z mechanizmu** — to jest argument za tym kryterium mocniejszy niż ten, którym je
przyjmowano. Kryterium medianowe byłoby ślepe: mediana E2E przy 510 Hz to 1386 µs
(71 % budżetu) i wyglądałaby zdrowo jeszcze przy 700 Hz.

**Maksimum E1 płaskie w całym zakresie: 1698–1851 µs przy tempach różniących się
dwukrotnie** (mediana 1278–1354). Koszt slotu nie zależy od tempa ani w medianie, ani
w ogonie — twierdzenie mocniejsze niż to, które artykuł stawia dziś na samej medianie.
Stąd sufit obliczeniowy daje się policzyć: budżet zrównuje się z ~1850 µs przy ~540 Hz,
co zgadza się z pomiarem (540 → 95,7 %, 600 → 106,2 %). Sufit dostarczania (480 Hz)
leży niżej niż obliczeniowy (~540–565 Hz), a cała różnica to sprzężenie zwrotne
zaległości.

### Błąd doboru pierwszej siatki

Kampania `rate_dense` (360/540/600/660/700) **nie zlokalizowała sufitu** — 360 przechodzi,
540 już nie, przejście w pominiętym przedziale. Stopnie 420–510 odrzucono argumentem,
że „niemal na pewno przejdą", opartym na pojemności **obliczeniowej** (~750 próbek/s,
360 Hz z ~52 % zapasu), podczas gdy przy przyjętym kryterium wiąże **maksimum E2E wobec
budżetu**. Rozumowanie z niewłaściwej metryki wycięło dokładnie ten przedział, w którym
leżała odpowiedź. Pierwotna propozycja użytkownika (360/480/540/600) była bliższa trafnej.

Wniosek na przyszłość: drabinkę dobierać z wielkości, którą testuje kryterium stopu,
a nie z wielkości pokrewnej. Tu wystarczyło zestawić zmierzone maksimum E2E przy 360 Hz
(1788 µs) z budżetem 1/f — to od razu wskazuje przedział 480–560 Hz.

### Kontrola porównywalności

Kotwica 360 Hz w obu kampaniach: E1 mediana 1310,8 vs 1307,6 µs (0,2 %), E2E max
1788,2 vs 1780,4 µs (0,4 %). Kampanie szły jedna po drugiej na tej samej binarce
(`--skip-build`), więc dziewięć stopni złożono w jedną drabinkę bez korekty na dryf.
Dla porównania: zmienność między kampaniami rozdzielonymi przebudową wynosiła ~3 %.

### Infrastruktura

**Poprawka `wait_for_worker` zwalidowana:** dziewięć restartów, zero zawieszeń. Przed
poprawką zawieszenie występowało na czterech restartach z czterech.

**Nowa usterka, znaleziona przed startem `rate_fine`:** nadzorca czyta plik konfiguracji
kampanii (`mapfile`, linia 185) **po** przełączeniu na gałąź eksperymentu (linia 96).
Gałąź `experiment/thick_mesh` stała na starszym masterze i nie zawierała
`campaign_rate_fine.csv`, więc plik zniknąłby z drzewa roboczego, lista badań byłaby
pusta, a kampania zakończyłaby się **kodem 0 z pustym katalogiem wyników** — cicha
porażka wyglądająca jak sukces. Obejście: przebazowanie gałęzi eksperymentu na aktualny
master (co i tak jest wymagane przez pkt 26). Do poprawki: asercja przerywająca, gdy
`${#ROWS[@]}` wynosi zero, oraz przeniesienie odczytu CSV przed `git checkout` gałęzi.

To już trzecia usterka tej samej rodziny w tym harnessie (zawieszenie bez timeoutu,
timeout nieosiągalny, pusta lista badań bez błędu): **wszystkie objawiają się jako cisza
albo fałszywy sukces**. Warto przejrzeć nadzorcę pod tym kątem systematycznie.

### Otwarte

1. Zdarzenia ~43 ms przy głębokim nasyceniu — przyczyna nadal nieustalona (z core_speed_1).
2. Sufit 480 Hz jest wielkością zależną od ogona jittera, więc powtarzalną tylko
   w przybliżeniu: przy 510 Hz maksimum bez ślizgu (1929–1993 µs) ociera się o budżet
   1960,8 µs, więc pojedynczy przebieg mógłby wypaść po drugiej stronie. Do rozstrzygnięcia
   powtórzeniem stopni 480/510 kilka razy, jeśli liczba ma trafić do artykułu jako ostra.
3. Asercja pustej listy badań w nadzorcy (wyżej).

## 2026-07-22 — nadzorca: konfiguracja badań wczytywana przed checkoutem gałęzi

Zamknięcie punktu 3 z listy wyżej. Poprawka jest dwuczęściowa, bo sama asercja
leczyłaby objaw, a nie przyczynę.

Przyczyna: `mapfile` czytał plik konfiguracji tuż przed pętlą badań, czyli **po**
przełączeniu drzewa roboczego na gałąź eksperymentu. Gdy gałąź stała na starszym
masterze i nie zawierała jeszcze danego `campaign_*.csv`, plik znikał z drzewa
i lista badań wychodziła pusta — kampania kończyła się kodem 0 z pustym katalogiem
wyników.

Poprawka: odczyt przeniesiony w górę, tuż za weryfikację `master == origin/master`,
gdzie plik jest gwarantowany. Lista trafia do pamięci (`ROWS`, `TOTAL`) i nie jest
już czytana ponownie, więc dalsze przełączenia drzewa nie mogą jej zmienić. Do tego
asercja `TOTAL > 0` i log potwierdzający liczbę wczytanych badań — nadzorca ma teraz
mówić, ile zamierza wykonać, zanim zacznie.

Zweryfikowane: plik z samym nagłówkiem → `die`, `campaign_rate_fine.csv` → 5 badań.
Kolejność w skrypcie: `git checkout master` (77), odczyt konfiguracji (89–93),
`git checkout $BRANCH` (108).

To domyka trzy usterki tej samej rodziny znalezione w tym harnessie — zawieszenie
bez timeoutu, timeout nieosiągalny z konstrukcji pętli, pusta lista badań bez
błędu. Wspólny wzorzec: **stan zewnętrzny zmienia się pod skryptem, a skrypt nie
sprawdza, czy to, na czym pracuje, nadal istnieje**. Warto przy okazji kolejnej
zmiany przejrzeć nadzorcę pod tym kątem, zamiast czekać na czwarty przypadek.

---

## 2026-07-25 — eksperyment semantyczny CSDF/SDF: równoważność przeplotu i koszt
## reprezentacji

Pierwszy wpis dotyczący badania **innej rodziny** niż wszystko powyżej. Nie ma
tu nadzorcy, workera ani jądra RT — nie mierzymy czasu. Badanie jest lokalne,
uruchamiane na zbudowanym silniku, a jego przedmiotem jest **semantyka**, nie
wydajność. Protokół z `REQUIREMENTS.md` (zapis stanu maszyny, rotacja katalogów,
restart workera) go nie dotyczy; katalog `results_20260725` trzyma się jednak
tej samej konwencji nazewniczej i zasady „jeden katalog = jedno badanie”.

**Cel.** Zamknąć lukę, którą artykuł deklarował wprost w §3.3: „Whether a Beatty
interleave actor can be translated into ordinary SDF/CSDF with the same
observable order and comparable state is an important comparison **not yet
evaluated here**”. Zdanie, które w zgłoszonej pracy czyta się jak przyznanie,
że praca nie jest gotowa.

### Decyzja projektowa: oracle nie może być przepisaniem wzoru

W `examples/python-model/` leżą prototypy na `Fraction` — `hash.py`,
`equations.py` i pokrewne. Wyglądają na gotowy oracle, ale nim nie są: liczą
**dokładnie ten sam wzór podłogowy** co silnik. Wykryją literówkę w transkrypcji
do C++, nie wykryją błędu we wzorze ani w regule remisów, bo popełnią ten sam
błąd. Artykuł odsyłał do nich zdaniem „a numerical verification of all
equations” — obietnica mocniejsza niż to, co ten kod daje.

Nowy oracle (`reference.py`) definiuje przeplot **operacyjnie**, przez scalenie
dwóch arytmetycznych siatek terminów:

```
termin A[k] = (k+1)·Δa
termin B[j] =  j   ·Δb
scalanie rosnące, remis na korzyść A
```

Ani jednej podłogi. Zgodność ze wzorem Beatty'ego jest więc zgodnością dwóch
niezależnych konstrukcji. Przesunięcie o jeden interwał po stronie A odpowiada
jednoslotowemu opóźnieniu `Theta` z dokumentacji algebry — to nie jest fudge
factor dobrany pod wynik, tylko odwzorowanie konwencji, którą algebra i tak ma.

Pierwsza kontrola: oracle odtwarza przykład z dokumentacji `φ(Epsilon, Alfa)`
= `1,2,a,3,b,4,5,c,6,d` oraz wzorzec `B,A,A` z testu silnika
`issue202_hash_shift_e2e`. Dopiero po tym warto było iść dalej.

### Co zbudowano

Cztery realizacje tej samej semantyki, każda zwracająca ślad
`(source-id, source-index)`: `beatty_online` (wzór z silnika), `csdf_explicit`
(P jawnych faz, tablica z oracle'a), `csdf_lookup` (tablica ze wzoru — wariant
kontrolny rozdzielający koszt reprezentacji od kosztu jej konstrukcji) oraz
`sdf_block` (aktor blokowy, `b/g` i `a/g` tokenów na odpalenie).

Do tego lemat o okresie: słowo wyboru ma minimalny okres `P = (a+b)/g`.
Okresowość z `Pz = b/g ∈ ℕ`; minimalność z tego, że liczba jedynek w oknie
długości `T` teleskopuje do `⌊(n+T)z⌋ − ⌊nz⌋`, a stałość tego wyrażenia wymusza
`Tz ∈ ℕ` — przy mianowniku skróconego `z` równym `P` daje to `P | T`.

### Wyniki

| Etap | Wynik |
|---|---|
| Kontrole mutacyjne | 4/4 wstrzyknięte błędy wykryte; kontrola negatywna poprawnie milczy |
| Macierz równoważności | 7908 par interwałów, **4 106 738 pozycji, zero rozbieżności** |
| Lemat o okresie | potwierdzony maszynowo w każdym przypadku |
| Most do silnika | **8/8** przypadków zgodnych rekord po rekordzie, w tym 160/147 (`P = 307`) |

Koszt reprezentacji: jawny CSDF przechowuje `Θ(P)` faz przy startup latency
jednego tokena; blokowy SDF ma zwartą sygnaturę rate'ów, ale startup i bufor
wejściowy rosną jak `Θ(P)`; postać online utrzymuje stałą liczbę liczników.
Wielkości są **wyprowadzone z definicji modeli**, nie zmierzone — i tak są w
artykule opisane.

Odtworzenie: `results_20260725/run.sh`. Macierz równoważności ~21 s, most do
silnika ~3 min (silnik taktuje w czasie rzeczywistym, więc to ogranicza liczbę
rekordów, nie moc obliczeniowa).

### Trzy rzeczy, które poszły nie tak — i co z nich wynika

**1. Jedna z zaplanowanych mutacji okazała się tożsamością.** Miała psuć indeks
po stronie B: `n − ⌊nz⌋` zamiast `n − ⌊(n+1)z⌋`. Nie wykryła jej żadna z 12
kontroli, bo w gałęzi B warunek rozgałęzienia brzmi **dokładnie**
`⌊nz⌋ = ⌊(n+1)z⌋` — obie postaci są równe z konstrukcji. Mutacja przeniesiona
na stronę A, gdzie `⌊(n+1)z⌋ = ⌊nz⌋ + 1` i podmiana daje prawdziwy off-by-one.

To jest ważniejsze niż sam incydent: **kontrola mutacyjna, która wygląda
sensownie i niczego nie sprawdza, jest gorsza niż jej brak**, bo daje fałszywe
poczucie pokrycia. Macierz mutacji trzeba czytać tak samo podejrzliwie jak
macierz wyników.

**2. Pierwszy przebieg mostu dał rozbieżność na pozycji 767** — oracle
oczekiwał `B[400]`, silnik dał `B[0]`. Nie była to rozbieżność semantyki:
plik źródłowy miał 400 rekordów, a **źródło plikowe czytane poza koniec danych
zaczyna indeksować od zera**. Harness porównuje teraz wyłącznie prefiks pokryty
danymi i raportuje, ile rekordów faktycznie porównał. Samo zachowanie zawijania
warto sprawdzić osobno — nie wiem, czy jest zamierzone.

**3. Przypadek 160/147 z `-m 26000` chodził ponad 11 minut** i wyprodukował
8596 rekordów, bo silnik taktuje w czasie rzeczywistym. Limit zszedł do 2800,
co daje ~1151 rekordów, czyli 3,75 okresu — wystarczająco, żeby pokazać
powtarzalność wzorca, a nie żeby czekać. Wniosek na przyszłość: w badaniach
semantycznych dobierać `-m` od strony liczby okresów, nie „z zapasem”.

### Ustalenie uboczne, które zawęża inny problem

Samo `A#B`, bez operatorów przesunięcia, **nie produkuje zerowego prefiksu** w
żadnym z ośmiu przypadków silnikowych. Zerowy prefiks pojawia się dopiero z
`>N`. To lokalizuje rozbieżność `factor_runtime_semantic_divergence` znaną z
macierzy `optimizer_ablation`: problem nie leży w przeplocie ani w jego
konwencji czasu, tylko po stronie przesunięcia — dokładnie tam, gdzie
dokumentacja definiuje `tau_m` jako odczyt w przód, a implementacja realizuje
opóźnienie.

### Decyzje

- **Mikrobenchmark `ns/token` świadomie pominięty.** Kolumna wymagałaby
  porównania czterech reprezentacji w jednym procesie, co jest tematem z obszaru
  embedded dataflow i na DEBS czytałoby się jako off-venue. Tabela w artykule
  podaje wyłącznie wielkości strukturalne i mówi wprost, że kosztu wykonania nie
  mierzono.
- **Kontrola w PREESM/ForSyDe-Atom/SDF3 zostaje opcjonalna.** Dowód i oracle są
  obowiązkowe, zewnętrzne narzędzie jest wzmocnieniem.
- **Nie twierdzimy, że SDF nie potrafi wyrazić przeplotu.** Aktor SDF może
  liczyć ten sam wzór wewnętrznie — wtedy opakowuje ten algorytm, zamiast go
  zastępować. Porównanie dotyczy jawnych reprezentacji rate/phase wobec
  reprezentacji algorytmicznej.

Wynik trafił do `paper-arXiv/debs/main-debs.tex` (§3.3 + `tab:repr`) i do wersji
polskiej; zniknęły z nich zdania „not yet evaluated here” oraz „remains
necessary before submission”.

### Następny krok

Oracle pokrywa **przeplot**, nie regułę shift-matching. Żeby domknąć
`factorMatchedHashTimeMoves()`, trzeba go rozszerzyć o operator `>N`, semantykę
`null` i luk — i dopiero wtedy powtórzyć ten sam schemat: mutacje najpierw,
wyniki potem.

---

## 2026-07-26 — eksperyment semantyczny G1/K1: obserwowalność planu; `#` nad
## strumieniami obliczanymi degeneruje

Kampania: `results_20260726_G1` (rodzina semantyczna, bez workera i bez pomiaru
czasu). Cel: dane do luki **G1** / kroku **K1** planu badawczego — zdefiniować
relację obserwowalnej równoważności planów, rozstrzygnąć status zerowego
prefiksu, rozstrzygnąć, **która strona tożsamości R1 jest stroną odniesienia**.

Metoda: `probe.py` uruchamia rodzinę zapytań różniących się wyłącznie kształtem
planu i porównuje **pary planów** w czterech warstwach — wartości, mapa `null`
(dekodowana wprost z wpisów RLE w `.meta`), długość prefiksu zerowego, nazwy
pól z `.desc`. Nie porównuje z oracle'em: K1 dotyczy relacji między planami,
poprawność bezwzględna to K2.

### Kontrola zadziałała

Para `add_declared` ↔ `add_computed` (operator `+` nad wejściem deklarowanym
kontra obliczanym) wyszła zgodna w wartościach i mapie `null`. To odróżnia
wynik poniżej od artefaktu konstrukcji sondy — gdyby degeneracja brała się ze
sposobu, w jaki sonda materializuje strumienie pośrednie, kontrola też by
padła. Para „ten sam plan dwa razy” również zgodna.

### Wynik główny: rozjazd **jest** w przeplocie

`A#B` nad źródłami deklarowanymi daje poprawny przeplot. Ten sam przeplot nad
dwoma strumieniami **obliczanymi** daje 23 z 35 rekordów all-null i sekwencję
`0,1,0,0,3,0,0,5,…`. Mechanizm: `dataModel::fetchForward()` liczy
`rev = count - 1 - forwardIndex` względem liczby rekordów **już zapisanych**
przez strumień obliczany; dla przeplotu indeks postępujący wyprzedza `count`,
odczyt wychodzi poza zakres i zwraca rekord all-null.

Osobno: `>N` nad źródłem **deklarowanym** jest operacją pustą —
`getPayload()` woła `revRead(offset)` tylko dla `!isDeclared()`. Token
`STREAM_TIMEMOVE` zostaje w planie, runtime go nie realizuje.

**To obala ustalenie uboczne z 2026-07-25** („problem nie leży w przeplocie ani
w jego konwencji czasu, tylko po stronie przesunięcia”). Tamten most do silnika
testował `#` wyłącznie nad źródłami deklarowanymi — szablon
`SELECT * STREAM hashed FROM A#B` z obydwoma `DECLARE` — więc tego przypadku
nie mógł objąć. Wynik 8/8 pozostaje w mocy dla swojej dziedziny. Błędna
hipoteza zostaje w dzienniku; nie przepisujemy historii.

### Co z tego wynika dla R1

Plan przepisany przez `factorMatchedHashTimeMoves()` jest identyczny co do bitu
z prawą stroną tożsamości zapisaną wprost w RQL — we wszystkich czterech
warstwach. Plan **nieprzepisany** rozchodzi się z obiema, i to nie o prefiks,
tylko o treść sekwencji: wykonuje `#` nad dwoma substratami obliczanymi.

Przepisanie zmienia dwie rzeczy naraz — przenosi `#` z wejść obliczanych na
deklarowane i `>N` ze źródeł deklarowanych na węzeł obliczany. Oba przeniesienia
idą w stronę zachowania poprawnego. **R1 w obecnym silniku nie jest
optymalizacją zachowującą wykonanie; jest naprawą.** Rozbieżność ablacyjna
`factor_runtime_semantic_divergence` jest więc większa, niż zakładał opis
w planie badawczym („o jeden rekord zerowego prefiksu więcej”).

Sposób uzyskania planu nieprzepisanego bez przebudowy binarki: zapisać
przesunięcia jako **strumienie użytkownika**, nie podwyrażenia. Przebieg
faktoryzacji wymaga substratów (`query::isSubstrat`), więc się nie odpala.
Przypadek `r1_lhs_blocked` w sondzie.

### Ustalenie uboczne: dwie konwencje „wartości niezdefiniowanej”

Prefiks zerowy z `>N` jest zapisany jako rekordy o wartości 0 z **pustą** mapą
`null` (`xtrdb`: „35 records, no nulls”) — nieodróżnialny od prawdziwego zera.
Rekord niedostępny z `fetchForward()` jest oznaczony all-null. Ta sama sytuacja
logiczna, dwie reprezentacje. Przy słowie „exact” w tytule sekcji i abstrakcie
to jest problem sam w sobie (dotyka też G11).

### Dlaczego to przetrwało zielone CI

Testy reguły shift-matching (`issue202_hash_shift_factorization`) uruchamiają
`xretractor -c` — sprawdzają kształt planu, nigdy go nie wykonują. Wariant
ablacyjny, który plan wykonuje, jest przy wyłączonej faktoryzacji oznaczony
`WILL_FAIL`, więc rejestruje **fakt** rozbieżności, nie jej treść. Nikt nie
oglądał sekwencji, która wtedy powstaje.

### Decyzje i następny krok

Trzy decyzje K1 (status prefiksu, strona odniesienia, status nazw pól) są
przygotowane z opcjami i rekomendacją w `paper-arXiv/debs/G1/03-decyzje.md` —
podejmuje je człowiek, nie zamyka ich ten wpis.

Następny krok jest **punktem go/no-go**: oszacować, czy `#` nad strumieniami
obliczanymi da się naprawić bez zmiany modelu wykonania. Jeżeli nie, R1
pozostaje normalizacją, a wtedy H4 nie ma czego mierzyć — dwa plany liczą co
innego — i kroki K5–K6 trzeba przeformułować, a nie tylko wykonać.

Do domknięcia macierzy brakuje jeszcze: profili `OFF`/`STRUCT`/`ALGSTRUCT`
(skrypt `build_profiles.sh` gotowy, wymaga trzech przebudów Release), osi
deduplikacji (`dedup_startup_prefix_divergence`) i przypadku `(A>i)#(B>k)`
z przesunięciami niedopasowanymi, gdzie reguła z definicji się nie odpala —
podejrzenie, że degeneruje tak samo, a to dotyczyłoby zapytań użytkownika,
nie tylko konfiguracji ablacyjnej.

---

## 2026-07-26 (cd.) — K1.1: F2 rozpada się na dwa defekty; kolejność planu
## zależy od tego, czy odpaliła się niezwiązana optymalizacja

Krok K1.1 planu G1 był punktem go/no-go: czy `#` nad strumieniami obliczanymi
da się naprawić bez przebudowy modelu wykonania. Odpowiedź jest złożona —
**F2 to dwa niezależne defekty**, nie jeden.

### W1 — porządek topologiczny jest niszczony i przypadkowo przywracany

`compiler::resolveStreamIntervals()` kończy się `coreInstance.sort()`, a
`qTree::sort()` porządkuje plan **rosnąco po interwale** (`query.cpp:13`).
To nadpisuje porządek topologiczny ustalony w `expandSchemaWildcards()`.
Jedynym późniejszym przebiegiem, który go przywraca, jest
`factorMatchedHashTimeMoves()` — i tylko gdy faktycznie coś przepisał
(`compiler.cpp:969`). `dataModel::processRows()` iteruje plan w tej kolejności,
więc konsument policzony przed producentem czyta stan sprzed taktu.

`#` jest **jedynym operatorem, którego interwał wyjściowy jest zawsze mniejszy
od interwałów wejść** (`Δc = ΔaΔb/(Δa+Δb)`), więc sortowanie po interwale
stawia go systematycznie przed jego producentami. `+` zachowuje interwał —
dlatego kontrola `add_computed` przechodziła.

Dowód: dopisanie do pliku RQL zapytania `(T1>2)#(T2>1)`, **niezwiązanego
z badanym strumieniem**, wyzwala R1, ta woła `topologicalSort()`, i wynik
badanego strumienia zmienia się z `–,a0,–,–,a2,–` na `–,a0,a1,–,a2,a3`.
Przypadek `hash_computed_sorted` w sondzie, odtwarzalny przez `run.sh`.

**To jest zmienna zakłócająca dla całej kampanii ablacyjnej.** Profil `OFF`
różni się od domyślnego nie tylko wyłączonymi przebiegami, ale też kolejnością
przetwarzania każdego planu, w którym R1 by się odpaliła. K4/K6 wykonane przed
naprawą W1 mierzą artefakt. Naprawa: bezwarunkowy `topologicalSort()` na końcu
`compile()`, ~0,5 dnia; sprawdzone, że nic w runtime nie zależy od porządku po
interwale (`getAvailableTimeIntervals()` zwraca `std::set`).

### W2 — drugi argument `#` jest wymagany zanim producent go wyprodukuje

Residuum po przywróceniu kolejności jest ostre: **gałąź pierwszego argumentu
działa w całości, gałąź drugiego jest zawsze all-null.** Zmierzone dla
`ΔA/ΔB` = 1/1, 1/2, 2/1, 3/1 — za każdym razem tak samo.

Element `b_j` jest potrzebny w slocie wyprzedzającym moment jego powstania o
`Δb − Δc = Δb²/(Δa+Δb)`, czyli o `Δb/Δa` slotów wyjściowych. Wyprzedzenie jest
**stałe**, nie startowe — dlatego gałąź B nie odzyskuje się po rozgrzewce.
Element `a_k` jest potrzebny dokładnie w slocie swojego powstania, więc
wystarcza mu poprawna kolejność w takcie. Stąd czysty rozdział obu gałęzi.

Źródła deklarowane tego nie odczuwają, bo `processZeroStep()` wykonuje
`revRead(0); fire();` przed pierwszym taktem (a `fire()` zwiększa
`recordsCount_`), i są dodatkowo przetwarzane w drugiej pętli `processRows()`.
Są więc trwale o jeden rekord do przodu względem strumienia obliczanego —
a wymagane wyprzedzenie jest mniejsze niż jeden slot źródła. Strumień
obliczany takiej rezerwy mieć nie może: jego rekord `n+1` zależy od jego
własnych wejść w takcie `n+1`, więc wyprzedzenie propagowałoby się rekurencyjnie
w górę grafu. To byłaby zmiana modelu wykonania na spekulacyjny — odrzucone.

Realna opcja: **realizacja przyczynowa** — opóźnić wyjście `#` o
`d = ⌈Δb/Δa⌉` slotów, rekordy `n < d` all-null. Architektonicznie spójna, bo
operator odwrotny `Θ` (`STREAM_DEHASH_DIV`) **już** jest tak zrealizowany
(komentarz w `dataModel.cpp:208-212`). Koszt 3–5 dni, bo dotyka wymaganej
głębokości historii, wzorców ośmiu testów integracyjnych z `#`, tożsamości
okrężnej `cor:exact`, oracle'a z `results_20260725` i kolumny startup latency
w `tab:repr`.

### Werdykt i konsekwencja dla kolejności prac

Naprawialne bez zmiany modelu wykonania, ale nie w budżecie K1. W1 — 0,5 dnia,
obowiązkowe przed kampanią ablacyjną. W2 — 3–5 dni i **musi nastąpić po
decyzji D1**, nie przed: opóźnienie wyjścia `#` jest wprowadzeniem rozgrzewki
do operatora podstawowego, czyli dokładnie tym, co D1 ma rozstrzygnąć jako
konwencję. Wykonanie W2 przed D1 oznaczałoby zmianę semantyki brzegu bez
zapisanej relacji, która ją opisuje.

Jeżeli wykonamy W1 + W2: obie strony tożsamości R1 stają się równoważne
niezależnie od przebiegu, R1 wraca do roli optymalizacji i H4 ma co mierzyć.
Jeżeli tylko W1: R1 pozostaje normalizacją, a do artykułu idzie zastrzeżenie.

Wycena i opcje: `paper-arXiv/debs/G1/04-k1.1-ocena.md`.

---

## 2026-07-26 — K1.1: rozkład defektu `#` na dwie przyczyny; **W1 naprawione**

Krok K1.1 planu badawczego (punkt go/no-go): czy `#` nad strumieniami
obliczanymi da się naprawić bez zmiany modelu wykonania. Odpowiedź: **to były
dwa niezależne defekty, nie jeden.**

### W1 — porządek przetwarzania planu (naprawione)

Kolejność elementów `qTree` jest kolejnością przetwarzania w takcie
(`dataModel::processRows`) i musi być topologiczna. `resolveStreamIntervals()`
woła `qTree::sort()`, które sortuje **rosnąco po interwale**, niszcząc ten
porządek; przywracał go potem wyłącznie `factorMatchedHashTimeMoves()`, i tylko
gdy reguła R1 faktycznie coś przepisała.

`#` jest jedynym operatorem, którego `Δ` wyniku jest zawsze **mniejsza** od
`Δ` argumentów, więc sortowanie po interwale stawiało go systematycznie przed
jego producentami. Operator `+` zachowuje `Δ`, dlatego kontrola `add_computed`
zawsze przechodziła.

Dowód, jaki dała sonda: dopisanie do pliku RQL zapytania **niezwiązanego**
z badanym strumieniem, które wyzwala R1, zmieniało wynik badanego strumienia
z `0,1,0,0,3,0,…` na `0,1,2,0,3,4,…`. Semantyka planu zależała od tego, czy
odpaliła optymalizacja w innym zapytaniu tego samego pliku.

Naprawa: bezwarunkowy `coreInstance.topologicalSort()` jako ostatni przebieg
`compile()`.

**Pierwsza próba przewróciła `ut_crsMath`** na
`storage::revRead: recordIndexFromBack 1 >= circularBuffer_.capacity() 1`.
Przyczyną był ukryty defekt w samym `topologicalSort()`: kończyło się ono
`coreInstance = tempInstance`, a `qTree` dziedziczy po `std::vector<query>`, ale
ma też pole `maxCapacity` — przypisanie całego obiektu **zerowało policzone
pojemności historii**. Było to nieszkodliwe dopóki sortowano wyłącznie przed
`computeRequiredCapacities()`. Poprawka: podmieniać tylko zawartość wektora.
Wniosek na przyszłość: klasa dziedzicząca po kontenerze i dokładająca własne
pola jest pułapką — „przypisz cały obiekt, żeby przestawić kolejność” wygląda
niewinnie i gubi stan.

Weryfikacja: `ctest` **164/164 w Debug i 164/164 w Release** (z `ninja install`
przed każdym przebiegiem — testy integracyjne używają zainstalowanej binarki).
18 testów wymagało regeneracji wzorca, bo porównują pełny listing planu albo
graf `-d`. Dla każdego sprawdzono, że **multizbiór linii jest identyczny** —
zmieniła się wyłącznie kolejność bloków. Żaden test porównujący dane nie
zmienił wyniku.

Efekt na sondzie (`results/probe-before-W1.json` vs `results/probe.json`):
para `hash_computed ↔ hash_computed_sorted` z rozbieżnej stała się zgodna;
`r1_lhs_blocked` poprawił się z 23/35 rekordów all-null do 12/35, a gałąź
pierwszego argumentu przeplotu zaczęła być w całości poprawna.

### Konsekwencja metodologiczna dla kampanii ablacyjnej

Przed tą naprawą profil `RDB_OPT_FACTOR_MATCHED_HASH_TIMEMOVES=OFF` nie miał
żadnego przebiegu przywracającego porządek topologiczny, więc wykonywał plany
w kolejności po interwale. Porównanie `OFF` z `ALG+STRUCT` mierzyłoby zatem
efekt optymalizacji **zmieszany ze zmianą kolejności przetwarzania** — zmienną,
której nie ma w projekcie eksperymentu. Danych ablacyjnych jeszcze nie
zbierano, więc nic nie trafia do odrzucenia; gdyby kampania ruszyła kilka dni
wcześniej, jej wyniki byłyby nieważne.

### W2 — nieprzyczynowość drugiego argumentu `#` (otwarte)

Residuum po naprawie kolejności jest ostre: **gałąź pierwszego argumentu działa
w całości, gałąź drugiego jest zawsze all-null.** Zmierzone dla czterech
stosunków `ΔA/ΔB` (1/1, 1/2, 2/1, 3/1) — za każdym razem tak samo.

Element `b_j` jest potrzebny w slocie wyjściowym wyprzedzającym moment jego
powstania o `Δb − Δc = Δb²/(Δa+Δb)`, czyli o `Δb/Δa` slotów wyjściowych.
Wyprzedzenie jest **stałe**, nie startowe — dlatego gałąź `B` nie odzyskuje się
po rozgrzewce. Element `a_k` jest potrzebny dokładnie w slocie swojego
powstania, więc wystarcza mu poprawna kolejność w takcie.

Dlaczego źródła deklarowane tego nie ujawniają: `processZeroStep()` wykonuje
dla każdej deklaracji `revRead(0); fire();` przed pierwszym taktem, a
`storage::fire()` inkrementuje `recordsCount_`; deklaracje są dodatkowo
przetwarzane w drugiej pętli `processRows()`, po zapytaniach obliczanych.
Źródło deklarowane jest więc trwale o jeden rekord z przodu, a wymagane
wyprzedzenie jest mniejsze niż jeden slot źródła. **`#` działa dziś dlatego, że
źródła deklarowane są uzbrajane naprzód — nie dlatego, że operator jest
przyczynowy.** Strumień obliczany takiej rezerwy mieć nie może: jego rekord
`n+1` zależy od jego wejść w takcie `n+1`.

### Decyzja i następny krok

W2 **nie idzie teraz.** Rekomendowana naprawa (opóźnienie wyjścia `#`
o `⌈Δb/Δa⌉` slotów, tak jak już działa operator odwrotny `Θ`) wprowadza
rozgrzewkę do operatora podstawowego, czyli zmienia obserwowalne wyjście `#`
także dla źródeł deklarowanych — a więc wzorce wszystkich testów przeplotu,
tożsamość okrężną `cor:exact` i oracle z `results_20260725`. To jest dokładnie
przedmiot decyzji D1 (status prefiksu), więc kolejność musi być D1 → W2, nie
odwrotnie. Wycena 3–5 dni.

Do rozstrzygnięcia przez człowieka: D1, D2, D3 —
`paper-arXiv/debs/G1/03-decyzje.md`.

---

## 2026-07-26 — zasada brzegu strumienia wdrożona: koniec półproduktów

Decyzja właściciela projektu, która uruchomiła tę pracę: **NULL jest wartością
pochłaniającą** — dane oczekiwane a nieobecne albo wynik nieistniejący w zbiorze
wartości. **Nigdy** nie oznacza „system przewiduje tu miejsce na dane”. Gdy
operator musi wstrzymać wydawanie wyniku, system czeka i raportuje ogon, zamiast
dostarczać półprodukty.

Moja wcześniejsza rekomendacja (prefiks jako rekordy all-null) była **błędna** —
popełniała dokładnie ten błąd, przed którym zasada chroni. Zostaje w dzienniku.

### Co zrobiono

1. **Ogon w kompilatorze.** `query::startupLatency` + przebieg
   `computeStartupLatency()`, arytmetyka wymierna, raport `tail=` w listingu.
   Rekurencja: `tau_N` dodaje `N`; `phi` dodaje `⌈Δy/Δx⌉` do ogonu **drugiego**
   argumentu; `Theta` dodaje slot.
2. **Brak emisji w slotach ogona.** `processRows` pomija strumień, dopóki ogon
   nie minie. Nowy licznik `streamInstance::elapsedSlots` rozdziela pozycję na
   siatce slotów od indeksu elementu — dotąd były tym samym, bo każdy strumień
   emitował w każdym slocie.
3. **`Theta` bez rekordu-zastępnika.** Usunięty przypadek `(n == 0) ? -1`;
   jednoslotowa nieprzyczynowość jest teraz częścią ogonu.
4. **Jedna konwencja `tau`.** Nowy `fetchBack()` honoruje offset także dla
   źródeł deklarowanych. Wybrano **opóźnienie**, nie odczyt w przód: zasada jest
   sformułowana jako czekanie, odczyt w przód jest nieprzyczynowy dla źródła na
   żywo, a runtime i testy już tak działały dla strumieni obliczanych.

### Czego nauczył eksperyment

**Sonda znalazła błąd w mojej rekurencji.** Ogon `phi` liczyłem jako
`max(wejścia, własne wyprzedzenie)`. Poprawnie: wyprzedzenie dotyczy odczytu
drugiego argumentu, więc **dodaje się do jego ogonu**. Przed poprawką lewa
strona tożsamości R1 dawała 3, prawa 5 — reguła nie zachowywałaby ogonu.
Wyszło to wyłącznie dlatego, że sonda porównuje pary planów, a nie pojedyncze
wyniki z oczekiwaniem.

**W2 rozwiązało się samo.** Wyceniłem naprawę nieprzyczynowości przeplotu nad
strumieniami obliczanymi na 3–5 dni jako osobny krok. Wdrożenie zasady zamknęło
ją mimochodem: ogon **jest** brakującym opóźnieniem przyczynowym. Wycena była
zawyżona, bo zakładałem osobny mechanizm dla czegoś, co jest tym samym
zjawiskiem.

**Półprodukty wychodziły na zewnątrz.** `issue56_timeshift` publikował pięć
rekordów `{ str1_0:0 str1_1:0 str1_2:20 }` — wartość `20` policzoną wyrażeniem
`str1[1]*str1[0]+20` z nieistniejących danych. Cztery prawdziwe rekordy po
zmianie pozostały identyczne co do bitu.

**Tożsamość okrężna jest teraz dokładna.** `deinterleave_roundtrip`: `a2 == sa`
i `b2 == sb` co do bitu. Wcześniej `a2` zaczynało się sfabrykowanym zerem i było
przesunięte o rekord. Wniosek `cor:exact` można podać bez zastrzeżenia „po
odrzuceniu zastępnika”.

### Wynik sondy (przed → po)

Macierz par planów jest teraz zgodna we wszystkich warstwach poza nazwami pól
(to osobna decyzja D3):

- `hash_declared` ↔ `hash_computed`: 23/35 rekordów all-null → **zgodne**, 0/33;
- `shift_declared` ↔ `shift_computed`: wartości różne → **zgodne**;
- `r1_lhs_blocked` ↔ `r1_rhs`: wartości i mapa null różne → **zgodne**.

Ostatnia pozycja jest najważniejsza: plan **nieprzepisany** i prawa strona
tożsamości dają ten sam wynik, więc R1 jest optymalizacją, a nie naprawą.
H4 (korzyść systemowa) ma wreszcie co mierzyć.

### Weryfikacja i stan

`ctest` 164/164 w Debug i Release. Oczekiwania czterech testów przepisano jako
stwierdzenia semantyczne, nie regenerację wyjścia — m.in. `a2 == sa` zamiast
„zastępnik, potem `sa`”, oraz kontrola równości ogonów obu stron tożsamości R1.

Otwarte: konwencja `tau` w `dokumentacja-rdb` (nadal odczyt w przód — do korekty
w wersji polskiej, potem angielskiej); operatory `MOD`, `SUBTRACT`, `AGSE` bez
własnego ogonu; decyzja D3 o nazwach pól; macierz profili ablacyjnych.

---

## 2026-07-26 — dziedzina z NULL-ami domknięta; warstwa luk okazała się pusta

Domknięcie pozycji, którą ujawniło pytanie o politykę null: cała weryfikacja R1
biegła na danych **bez** NULL-i (sonda: 0/33 rekordów all-null), więc twierdzenie
o zachowaniu obserwowalnego wyniku tej dziedziny nie obejmowało.

### Wynik pozytywny

Sonda ma teraz przypadki z NULL-ami w obu argumentach przeplotu, w tym serię
dłuższą niż próg nullfill. Wszystkie trzy postacie tożsamości R1 — przepisana,
nieprzepisana i prawa strona zapisana wprost w RQL — dają **ten sam wynik**:
6/30 rekordów all-null, identyczne mapy null, identyczne wartości. Kontrola
(ten sam plan dwa razy w dziedzinie z NULL-ami) przechodzi.

Przypięte w CI testem `r1_identity_nulls`. Porównuje dane **i** `.meta`, bo samo
porównanie bajtów by nie wystarczyło: rekord all-null i rekord o wartości zero
mają identyczną zawartość binarną, a różną denotację. Test ma kontrolę
niepustości — jeśli NULL-e nie dojdą do wyniku, przerywa z komunikatem, zamiast
cicho porównywać dane bez NULL-i.

### Ustalenie negatywne: wpisy gap nie powstają w przetwarzaniu

Szukając luk w wyniku odkryłem, że seria trzech NULL-i daje trzy zapisane
rekordy all-null, a nie lukę. Mechanizm: `configureGapDetection()` jest wołane
wyłącznie dla deklaracji (`streamInstance.cpp:38`), a deklaracje mają **inertny**
indeks null (bez pliku). Strumienie obliczane mają prawdziwy indeks, ale detekcja
nie jest dla nich włączona, więc `absorbAppend()` zwraca false i każdy rekord
all-null trafia do magazynu. `markTransmissionGap()` nie ma wywołania w runtime.

Kontrola: przeskanowałem 97 plików `.meta` w drzewie build — 175 wpisów, w tym
**2 wpisy gap**, oba z syntetycznego generatora fikstur do testu `xtrdb`, nie
z silnika.

Wnioski, które trzeba zapisać zamiast przemilczeć:

- punkt „znaczniki luk” w relacji równoważności jest pusty dla każdego strumienia,
  którego przepisanie może dotknąć — reguły zachowują go trywialnie;
- próg `nullFillCount` = 2 (R17) nie ma dziś żadnego wpływu na artefakt, więc
  pytanie „czy wchodzi do relacji” odpada, dopóki detekcja jest wyłączona;
- serie NULL-i nie są kompresowane — koszt składowania rośnie liniowo z długością
  przerwy.

Czego **nie** zrobiłem: nie włączyłem detekcji przerw dla strumieni obliczanych.
To zmieniłoby liczbę zapisanych rekordów, czyli obserwowalny artefakt — jest to
decyzja projektowa, a nie usterka do cichego naprawienia.

### Weryfikacja

`ctest` 166/166 w Debug i Release.

---

## 2026-07-26 — K2/G3: niezależny oracle ujawnia fazowy deficyt ogona `#`

Kampania: `results_20260726_G3`. Cel: zamknąć G3 niezależną kontrolą reguły
shift-matching:

```text
phi(tau_i(A), tau_k(B)) = tau_(i+k)(phi(A,B))
gdy i*delta_A = k*delta_B
```

### Metoda

Historyczny `results_20260725` pozostał nietknięty. Nowy oracle nie używa wzoru
Beatty'ego ani pętli silnika; scala arytmetyczne siatki zdarzeń A i B,
a `>N` realizuje jako fizyczne opóźnienie całej siatki. Ślad zawiera fazę,
czas logiczny, źródło, indeks, dwupolowy rekord i pełny bitset `NULL`.

Przed właściwym wynikiem zakwalifikowano osiem mutacji: off-by-one
przesunięcia, zły łączny shift, zamianę argumentów, zmianę remisu, utratę mapy
`NULL`, zamianę `NULL` na zero, wstrzykniętą lukę i zmianę schematu. Wszystkie
zostały wykryte. `6/4 == 3/2` pozostaje kontrolą benign — brak skrócenia
stosunku nie zmienia semantyki.

### Wynik oracle'a

| kampania | przypadków | pozycji | rozbieżności |
|---|---:|---:|---:|
| exhaustive `1 <= a,b <= 256`, min. `10P` | 65 536 | 123 053 540 | 0 |
| property-based, pary do `10^6` | 10 000 | 19 987 962 | 0 |
| przypadki obowiązkowe | 12 | 24 420 | 0 |
| **razem** | **75 548** | **143 065 922** | **0** |

Dziedzina nie była pusta: 714 rekordów bez `NULL`, 264 z częściowym `NULL`
i 22 all-null w jawnej kontroli payloadu. Wszystkie 12/12 niedopasowanych
przesunięć zostało odrzuconych.

### Most do silnika — wynik negatywny

Każdy przypadek wykonywał trzy plany:

1. LHS przepisana przez `factorMatchedHashTimeMoves()`;
2. LHS nieprzepisana, bo oba przesunięcia są publicznymi strumieniami;
3. jawna RHS `(A#B)>(i+k)`.

Wynik: **6/13 zgodnych**. We wszystkich siedmiu porażkach:

- plan zoptymalizowany był zgodny z jawną RHS i oracle'em;
- nieprzepisana LHS miała ten sam `delta`, deklarowany `tail`, schemat
  i liczbę rekordów;
- w jej payloadzie okresowo pojawiał się rekord all-null zamiast kolejnego
  elementu B;
- wpisów `gap` nie było, zgodnie z aktualną polityką `G_S = empty`.

Kontrole dla `3/2` i `7/11` powtórzono przy najkrótszym interwale 2 ms i 20 ms.
W obu tempach wystąpił ten sam wzorzec, więc nie jest to niedotrzymanie krótkiego
taktu.

### Zawężenie przyczyny

`computeStartupLatency()` przypisuje przeplotowi własny ogon:

```text
ceil(delta_B / delta_A)
```

To zabezpiecza pierwszą potrzebną próbkę B, ale nie zawsze najgorszą fazę
okresu. Dla skróconego `delta_A/delta_B = p/q` kontrola dostępności kolejnych
`B[j]` daje maksimum:

```text
max_{0 <= j < p} (
  ceil((j+1)q/p) - floor(jq/p)
)
```

W 6 przypadkach przechodzących maksimum było równe bieżącemu ogonowi.
W 7 przypadkach zawodzących było dokładnie o jeden większe:

| proporcja | bieżący / fazowo bezpieczny | błędów blocked |
|---|---:|---:|
| `3/5` | 2 / 3 | 7 |
| `3/2` | 1 / 2 | 14 (2 ms), 7 (20 ms) |
| `7/11` | 2 / 3 | 13 (2 ms), 5 (20 ms) |
| `160/147` | 1 / 2 | 103 |

Ta cecha przewidziała wszystkie porażki i nie przewidziała żadnej fałszywej.
To jest hipoteza poprawki, nie jeszcze wdrożony ani zweryfikowany fix.

### Werdykt i następny krok

**K2/G3 pozostaje otwarte.** Oracle spełnia wymagania i wykrył rozbieżność,
której nie obejmował test `r1_identity_nulls` ani przypadek
`issue202_hash_shift_e2e` o proporcji `1/2`.

Następny krok:

1. skorygować własny ogon `STREAM_HASH` na maksimum fazowe;
2. dodać regresje dla co najmniej `3/5`, `3/2`, `7/11` i `160/147`;
3. uruchomić pełne CTest;
4. powtórzyć `results_20260726_G3/run.sh` na poprawionym commicie;
5. dopiero po zerowej macierzy mostu oznaczyć K2/G3 jako zamknięte.

---

## 2026-07-26 — K2/G3: maksimum fazowe usuwa rozbieżność; most 13/13

Własny ogon `STREAM_HASH` został zmieniony z zabezpieczenia pierwszej próbki
`ceil(delta_B/delta_A)` na maksimum dostępności B po wszystkich fazach okresu.
Dla zredukowanego `delta_A/delta_B=p/q` silnik używa równoważnej postaci:

```text
ceil((p+q-1)/p)
```

Obliczenie pośrednie wykonuje się w 64 bitach, aby suma `p+q` nie przepełniła
typu `int` używanego przez `boost::rational<int>`. Test jednostkowy przypina
proporcje `3/5`, `3/2`, `7/11` i `160/147`. Test wykonawczy
`r1_identity_nulls` ma dodatkowo publiczne przesunięcia dla `3/2`, więc
faktoryzacja nie może ukryć wadliwej LHS.

Regresje najpierw odtworzyły błąd: cztery oczekiwania miały deficyt jednego
slotu, a wykonawcza LHS deklarowała `tail=6` zamiast `7`. Po poprawce pakiet
ukierunkowany przeszedł 6/6, a pełny Debug CTest **166/166**.

Oracle został doprecyzowany w tej samej warstwie obserwacji: ogon liczy
bezpośrednie maksimum po okresie, niezależnie od postaci zamkniętej silnika.
Nowa mutacja `legacy_first_b_tail` potwierdza, że komparator wykrywa dawny,
o jeden za krótki ogon.

Powtórzona pełna kampania:

- 75 548 przypadków i 143 065 922 pozycji modelowych, 0 rozbieżności;
- wszystkie mutacje wykryte, kontrola `6/4 == 3/2` pozostała benign;
- most RetractorDB **13/13**;
- zoptymalizowana LHS, zablokowana LHS i jawna RHS: 0 błędów payloadu,
  mapy `NULL`, schematu, interwału, ogona i luk.

Wynik zapisano z commitem bazowym oraz SHA-256 brudnych diffów, ponieważ zgodnie
z procedurą eksperyment został wykonany przed zatwierdzeniem poprawki.

**Werdykt: K2/G3 spełnia kryterium eksperymentalne.**

---

## 2026-07-28 — K9a: nadzorca odporny na fałszywy sukces

Audyt zmian z commita `4451c20` potwierdził odrzucanie pustej listy badań,
zewnętrzny timeout sondy SSH i podstawowe sprzątanie, ale ujawnił dwie luki
w kryterium K9a:

1. monitor sprawdzał dzieci tylko podczas działania `xretractor`; dziecko
   kończące się kodem `9` w tym samym oknie co proces główny mogło zostać
   pominięte;
2. test timeoutu zastępował program `timeout` atrapą zwracającą od razu kod
   `1`, więc nie dowodził przerwania zawieszonego procesu.

Worker po zakończeniu silnika zbiera teraz rzeczywisty status każdego klienta,
samplera i ujścia. Kod niezerowy unieważnia badanie. Proces nadal aktywny
otrzymuje `SIGTERM`; jeżeli nie kończy się w ograniczonym czasie, jest zbierany
po `SIGKILL`, a badanie również kończy się błędem. Timeouty sondy SSH i
`xretractor` mają dodatkowy limit `--kill-after`, więc ignorowanie `SIGTERM`
nie może zamienić timeoutu w bezterminowe oczekiwanie.

Regresja używa rzeczywiście zawieszonej atrapy `ssh` i sprawdza usunięcie jej
PID-u. Osobne przypadki przypinają pustą konfigurację, kod `7` zwykłego
dziecka, kod `9` w oknie końcowym oraz proces ignorujący `SIGTERM`.

Weryfikacja lokalna nadzorcy:

- `bash -n`: sukces;
- `tests/test_orchestration.sh`: **62/62 kontroli**;
- brak pozostawionych procesów testowych;
- `git diff --check`: sukces.

Nie uruchamiano kampanii pomiarowej ani restartu workera — kryterium K9a
dotyczyło wymuszonych ścieżek negatywnych nadzorcy. **K9a spełnione; K18, K5,
K6 i soak K11 nie są już blokowane przez nadzorcę.**

## 2026-07-28T15:02:47+02:00 — results_20260728_K18 / exactness

- wynik: sukces
- kod: master@bc37186ac87cb944d76cf74c7be92706a4a3a87f
- replay: 2 x 20 000 probek, 17 strumieni, 67 artefaktow, zero roznic
- round-trip: a2 == a, b2 == b, bez rekordu zastepczego
- dane: results_20260728_K18/exactness

## 2026-07-28T15:06:55+02:00 — results_20260728_K18 / rate_k18 / study_1

- wynik: sukces
- commit kodu: `bc37186ac87cb944d76cf74c7be92706a4a3a87f`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20260728_K18/rate_k18/study_01`

---

## 2026-07-28 — K4: rozdzielenie R1/R2 i liczniki zastosowań

RetractorDB na commicie
`50e19b75d71ef42c842c7db6214e5c31d5dd86ab` udostępnia w buildzie
`RDB_BENCH_PROBE=ON` stabilny licznik `REWRITE_APPLIED r1=<n> r2=<n>`.
R1 rośnie po skutecznej faktoryzacji dopasowanych przesunięć, a R2 liczy
unikalne węzły `STREAM_ADD`, dla których kanoniczny fingerprint rzeczywiście
zamienił dzieci. Ukierunkowane testy i pełny Debug CTest przeszły **167/167**.

Zbudowano pięć izolowanych profili Release: `OFF`, `STRUCT`, `STRUCT+R1`,
`STRUCT+R2` i `ALGSTRUCT`. Każdy przeszedł 6/6 testów
`optimizer_ablation`, łącznie **30/30**.

Istniejący korpus obejmuje 80 plików RQL: 37 z integracji szeregowej, 18
z równoległej i 25 przykładów. W każdym profilu 75 plików skompilowano,
a 5 historycznych lub celowo wadliwych fixture'ów odrzucono zgodnie z jawną
listą. Zapisano 400 wierszy wynikowych i osobne stdout/stderr dla każdej
kompilacji.

| Profil | R1 | R2 | Pliki z R1 | Pliki z R2 |
|---|---:|---:|---:|---:|
| `OFF` | 0 | 0 | 0 | 0 |
| `STRUCT` | 0 | 0 | 0 | 0 |
| `STRUCT+R1` | 5 | 0 | 5 | 0 |
| `STRUCT+R2` | 0 | 18 | 0 | 13 |
| `ALGSTRUCT` | 5 | 18 | 5 | 13 |

R1 trafiło wyłącznie w pięciu dedykowanych testach regresyjnych; żaden
istniejący przykład go nie aktywował. R2 trafiło w 13 plikach, w tym
w czterech przykładach. Licznik R2 świadczy o zastosowaniu prawa
przemienności podczas fingerprintowania, nie o usunięciu węzła ani
przyspieszeniu wykonania.

**Werdykt: K4 spełnione.** Profile osobno izolują R1 i R2, wyłączone reguły
mają zerowe liczniki, a surowe dane są kompletne. Zerowa reprezentacja R1
w przykładach pozostaje jawnym zagrożeniem trafności dla K5/K6.
Dane: `results_20260728_K4/results`.

## 2026-07-28T21:00:04+02:00 — results_20260728_extend / rate_extend / study_1

- wynik: sukces
- commit kodu: `3db781711a84c08ce794c3924aab533dba6fcbd1`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20260728_extend/rate_extend/study_01`

---

## 2026-07-28 — extend: regresja pojemności AGSE, audyt wyników z 2026-07-28 i luka pokrycia K19

**Ujawnienie.** Po zamknięciu K19, K18 i K4 w przykładzie `examples/ecg/rec205`
wykryto płaski sygnał detekcji QRS (`ninja ecg-qrs`). Bisekcja wskazała commit
`bc37186ac87cb944d76cf74c7be92706a4a3a87f` (`K19 - fix (#210)`) — czyli tę samą
rewizję, na której przypięto K18. W `compiler::computeRequiredCapacities`,
gałąź `STREAM_AGSE`, pojemność bufora źródła liczono jako `ceilR(retained)`,
podczas gdy `retained` jest odległością od rekordu najnowszego do najstarszego
pola okna; bufor musi pomieścić oba końce zakresu, więc poprawna pojemność to
odległość + 1. Dla źródeł o szerokości 1 odległość wypada całkowita (dla AGSE
zachodzi `ratio = step/F`), więc pojemność była o jeden rekord za mała: kołowy
bufor `MEMORY` nadpisywał najstarsze pole okna, a operator czytał w jego miejsce
rekord najnowszy. Defekt jest obserwowalny wyłącznie w planach łączących
politykę `MEMORY` z oknem nad strumieniem **obliczanym**; strumienie plikowe
czytają pełną historię z dysku i defekt maskują. Poprawka:
`3db781711a84c08ce794c3924aab533dba6fcbd1`.

**Luka pokrycia (`coverage_gap/`).** Zbudowano trzy drzewa Debug z klonów
repozytorium kodu. `HISTORICAL` (`7942b78`) i `MUTANT` (`3db7817` z odwróconą
wyłącznie silnikową częścią poprawki) mają bajtowo identyczny kod silnika
i różnią się jedynie zestawem testów, więc różnica ich wyników jest różnicą mocy
detekcyjnej testów. Selekcja `K19_ORIGINAL` na drzewie z epoki K19 mutanta
**nie wykryła** (zielona). Ta sama selekcja na drzewie z rozszerzonym zestawem
mutanta zabija (`ut_compiler`), a selekcja poszerzona o `it_agse_volatile`
zabija podwójnie. Wniosek jest ostrzejszy, niż zakładała hipoteza wejściowa:
luka nie leżała w doborze testów do selekcji — `ut_compiler` był w niej od
początku — tylko w zawartości zestawu, w którym brakowało przypadku pojemności
nad źródłem obliczanym oraz jakiegokolwiek przypadku z polityką `MEMORY`.

**Zasięg szkody (`artifact_diff/`).** Ta sama para binarek, trzy warstwy
obserwacji. Korpus 81 plików RQL: 81/81 identyczny zrzut planu i kod
zakończenia. Potok `exactness-replay.rql` (17 strumieni): 67/67 artefaktów
identycznych. Plan z polityką `MEMORY` (`rec205-qrs.rql`, 4000 próbek):
detekcja obecna w 563 próbkach po poprawce i w 0 przed nią — regresja kasowała
sygnał w całości, nie tłumiła go.

**Determinizm na poprawionej rewizji (`exactness/`).** Powtórzono procedurę K18
w jej reżimie (Release-Probe, `/dev/shm`, 20 000 próbek, dwa przebiegi):
determinizm zachowany, round-trip `a2 == a` i `b2 == b` bez rekordu
zastępczego. Dodatkowo wykonano porównanie **międzyrewizyjne**: 51 artefaktów
niebędących `.meta` ma hashe identyczne z zapisanymi w
`results_20260728_K18/exactness`. Pliki `.meta` są z tego porównania wyłączone
z konstrukcji — ich nagłówek zawiera znacznik czasu utworzenia.

**Kampania czasowa (`rate_extend/`).** Powtórka 360 Hz / 1 klient / 20 000
próbek na `3db7817`, przy pliku konfiguracji o tym samym SHA-256 co w K18.
E1 mediana 1292,8 us (K18: 1312,4), p99 1598,8 (1617,9), max 1816,5 (1838,5);
queue-emission mediana 1352,7 (1372,8), max 1976,6 (1944,0), czyli 71,2 %
budżetu slotu. Różnice mieszczą się w ±2 % poza pojedynczym outlierem jitteru
pobudki (54,3 → 73,1 us). Przy jednym badaniu na kampanię **nie ma podstawy do
czytania tych różnic jako efektu poprawki**; dane uprawniają wyłącznie do
wniosku, że rząd wielkości i margines budżetu się nie zmieniły.

**Skutki dla wyników z 2026-07-28.** K19: wynik zapisany pozostaje w mocy
(testy przechodziły i przechodzą), ale jego uzasadnienie dla twierdzenia
o pojemności historii było słabsze, niż zapisano — zestaw nie zawierał
przypadku, który mógłby je obalić. K18: część exactness/replay potwierdzona
bajtowo na obu rewizjach, powtórka zbędna; etap czasowy 360 Hz zmierzono na
potoku liczącym `mwi ≡ 0`, więc twierdzenie o potoku detekcji QRS ma pokrycie
dopiero w `rate_extend`. K4: liczniki R1/R2 i zrzuty planu bez zmian; korpus
urósł jednak z 80 do 81 plików RQL (nowy test `agse_volatile`), więc ponowny
przebieg da 405 zamiast 400 wierszy. Przy okazji ujawniono drugą — obok ASLR —
skazę odtwarzalności `results_20260728_K4/collect.py`: fixture `brokenQuery.rql`
wypisuje bezwzględną ścieżkę pliku wejściowego, a każda kompilacja idzie
z innego katalogu tymczasowego, więc jego `stdout_sha256` jest nieodtwarzalny
między przebiegami. `artifact_diff/run.sh` normalizuje oba artefakty
środowiskowe.

**Werdykt.** Żaden zapisany wynik z 2026-07-28 nie został unieważniony.
Powtórki wymagał wyłącznie etap czasowy 360 Hz i został wykonany. Luka pokrycia
K19 jest zamknięta w kodzie (`ut_compiler`, `it_agse_volatile`) i zmierzona
tutaj. Otwarte: `results_20260728_K4/collect.py` nadal hashuje wyjście
z niestabilnymi fragmentami; do naprawy przy następnym przebiegu K4.
Dane: `results_20260728_extend/`.

## 2026-07-29 — K5: punkt go/no-go, werdykt GO (po naprawie silnika)

**Przebieg dwuetapowy.** Pierwsza kampania (`results_20260729_K5/`, kod
`0e0f701`) została zatrzymana decyzją człowieka **przed** rozstrzygnięciem
go/no-go, bo przy budowie rodziny W4 ujawniła wadę silnika niezwiązaną
z badanymi regułami. Druga (`results_20260729_K5_rerun/`, kod `2a5aa86`)
rozstrzyga kryterium na naprawionym kodzie.

**Wada (`resolveStreamIntervals`).** Dwie ścieżki — program jednoelementowy
(`SELECT expr STREAM x FROM y`) oraz `STREAM_AGSE` — przyjmowały nierozwiązany
interwał źródła (`getDelta() == 0`) bez żądania kolejnego przebiegu, wbrew temu,
co robią gałęzie dwuargumentowe. Warunek zakończenia
(`unresolvedCount >= prevUnresolved`) był przy tym heurystyką postępu, nie
detektorem cykli. Skutkiem było odrzucenie planu bezcyklicznego jako
cyklicznego albo zerowy interwał (`bad rational: zero denominator`) — zależnie
od kolejności po `coreInstance.sort()`. Objaw niemonotoniczny w liczbie
zapytań: `Q ∈ {4,5,6,8,12}` zawodziło, `{1,2,3,7,9,10,16,20,32}` przechodziło.
Wada jest **niezależna od R1 i R2** — near-miss, w którym reguła nie odpala,
zawodził identycznie. Naprawa: `issue_213-defect-interval` → `master`
(`Fix (#214)`); warunek końca oparty na braku postępu.

**Luka pokrycia w pierwszym teście regresji.** Test napisany do tej naprawy
przechodził także na niepoprawionym silniku, bo `parserRQLString` bez dyrektyw
`STORAGE`/`SUBSTRAT` układa plan w kolejności, która wady nie trafia. Po
dodaniu dyrektyw i przemiataniu długości `{4,5,6,8,12}` test zabija
niepoprawiony silnik na wszystkich pięciu, łapiąc oba objawy. Sprawdzone
mutacyjnie w obie strony — to ten sam rodzaj luki, co opisany 2026-07-28
przy K19.

**Wynik K5 (powtórka).** Pięć profili × 40 przypadków, zero wykluczeń.

| Rodzina | net | r1 | oszczędność tokenów FROM |
|---|---|---|---|
| W1 | −1 | 1 | 2 |
| W2 wspólne `phi`, `Q = 1..32` | −1 | `= Q` | 2, 3, 5, 9, 17, 33 |
| W3 głębokość `d = 1,2,3` | −1, −2, −3 | 8, 9, 10 | 9, 11, 13 |
| W4 kosztowny operator | −1 | `= Q` | 2, 3, 5, 9, 17, 33 |
| W5 kontrola negatywna | 0 | 0 | 0 |
| W6 near-miss | 0 | 0 | 0 |
| W7 materializacja | 0 | 0 | 0 |
| W8 EKG (zewnętrznie umotywowana) | −1 | `= Q` | 2, 3, 5, 9, 17, 33 |

Warunki (a), (b), (c) spełnione, kwalifikator W8 spełniony → **GO**.
Odpowiedź na G6 jest niuansowana i tak musi zostać zaraportowana: liczba
usuniętych węzłów **nie** rośnie z `Q` — wspólny `phi` to jeden węzeł niezależnie
od liczby konsumentów — natomiast oszczędność tokenów FROM rośnie liniowo z `Q`,
a liczba węzłów rośnie z **głębokością** wspólnego podplanu.

**Dwa rozstrzygnięcia metodologiczne, oba ujawnione.** (1) Pierwszy przebieg
kontroli semantycznej porównywał sidecary substratów, czyli to, czego zmiana
JEST optymalizacją — warunek (b) był przez to niespełnialny zawsze, gdy reguła
zadziałała; poprawka opisana w `instrument_defect_semantic.md`, surowy wynik
zachowany. (2) `RETMEMORY` w `.desc` zmienia się wraz z kształtem planu
(`computeRequiredCapacities`). Pierwsza kampania tego nie rozstrzygnęła
(`verdict_open_question.md`); powtórka definiuje „wynik zachowany" **przed
danymi**, wyłączając wyłącznie to jedno pole i wymagając wypisania zmian
imiennie. Dane wszystkich monitorów W8 są bajtowo identyczne.

**Otwarte.** `results_20260728_K4/collect.py` nadal hashuje wyjście
z niestabilnymi fragmentami. Dane: `results_20260729_K5/`,
`results_20260729_K5_rerun/`.

## 2026-07-29 — Badanie higieniczne: `Fix (#214)` nie unieważnił żadnego zapisanego wyniku

**Po co.** `Fix (#214)` naprawił `resolveStreamIntervals`, czyli kod wspólny dla
wszystkich profili ablacyjnych i wszystkich zapytań, a wyniki K4, K18 i K19 są
zapisane na wcześniejszych rewizjach. Zdanie „żaden zapisany wynik nie został
unieważniony" wymagało pokrycia w danych, nie w rozumowaniu autora poprawki.

**Jak.** Dwa drzewa silnika — `HISTORICAL` `0e0f701` z klonu repozytorium kodu
i `FIXED` `2a5aa86` — zbudowane tym samym toolchainem, z identycznymi
przełącznikami potwierdzonymi porównaniem `--build-info`. Warunek ważności
sprawdzony wprost: `git diff` między commitami obejmuje wyłącznie
`compiler.cpp` i `test_compiler.cpp`, więc żaden plik `.rql` ani plik danych się
nie zmienił. Kontrola pozytywna: skrypt przerywa, gdyby drzewo historyczne
stało na commicie z poprawką.

Warstwa pierwsza — **81 plików RQL × 2 silniki**, compile-only, porównanie
zrzutu planu, kodu zakończenia i liczników `REWRITE_APPLIED`. Warstwa druga —
**4 potoki × 3 przebiegi**, porównanie bajtowe wszystkich artefaktów.

**Wynik: BRAK WPŁYWU.** Zero różnic w zrzutach planu, zero zmian statusu
kompilacji (76 skompilowanych, 5 oczekiwanych odrzuceń po obu stronach), zero
różnic w licznikach (R1=8, R2=18 identycznie), 142 artefakty bajtowo identyczne
w trzech deterministycznych potokach. Poprawka zamieniła wyłącznie porażki
w sukcesy, zgodnie z zamiarem.

**Uwaga do liczników.** R1=8 nie jest sprzeczne z zapisanym w K4 R1=5: tamta
liczba pochodzi z `50e19b7` i korpusu 80 plików, sprzed zniesienia warunku
jednego konsumenta w R1 i przed dodaniem `agse_volatile` oraz
`r1_identity_nulls`. Że wzrost nie pochodzi z tej poprawki, widać stąd, że oba
drzewa raportują tę samą wartość.

**Dwie wady instrumentu, obie w harnessie, obie znalezione pierwszym
przebiegiem** (`instrument_defects.md`, surowe wyniki zachowane):

1. Pierwszy przebieg dał fałszywy alarm „WPŁYW WYKRYTY" na potoku `dsp`, którego
   wejściem jest `/dev/urandom`. Ten sam silnik, dwa przebiegi → te same
   różnice. Poprawka nie polega na usunięciu kłopotliwego potoku, tylko na
   dodaniu **kontroli determinizmu** jako elementu badania: trzeci przebieg tym
   samym silnikiem, a potok niedeterministyczny jest wyłączany z kryterium
   z podaniem powodu. Ta klasa błędu ujawni się sama w przyszłych przebiegach.
2. Groźniejsza: potoki `rec205-qrs` i `agse_volatile` nie mają dyrektywy
   `STORAGE`, więc piszą do katalogu roboczego, a kolektor zbierał wyłącznie
   z `temp/`. Raportowały `identyczne: true` przy **zerze porównanych
   artefaktów** — połowa warstwy artefaktowej była pusta i przechodziła.
   Poprawka: artefakt definiowany różnicowo (snapshot hashy przed przebiegiem,
   zbieranie plików nowych i zmienionych) oraz **puste porównanie jako
   porażka**. Po poprawce 142 artefakty zamiast 116 przy dwóch potokach pustych.

**Wniosek metodologiczny do stosowania dalej.** Obie wady to ta sama klasa co
luka pokrycia z K19 i z pierwszego testu regresji do `Fix (#214)`: **milczenie
instrumentu wyglądało jak sukces**. Każde porównanie musi raportować liczbę
porównanych rzeczy, a zero musi być błędem — sam wynik „zgodne" nie odróżnia
zgodności od braku danych.

**Zamknięty dług.** Normalizacja wyjścia przed hashowaniem (ścieżka katalogu
roboczego → `<WORK>`) usuwa nieodtwarzalność odnotowaną 2026-07-28 przy
`results_20260728_K4/collect.py`. Dane: `results_20260729_hygiene/`.

## 2026-07-30 — R14: higiena artefaktów, katalogi wyników z powrotem przeglądalne

Cztery ostatnie kampanie zostawiły w repozytorium **8849 luźnych plików** — same
`results_20260729_K5_rerun` 4346. Taki katalog nie da się przejrzeć ręcznie,
a IDE i narzędzia indeksujące dławią się na drzewie artefaktów silnika. Wartość
merytoryczna była w niewielkiej części: kampania czytała z tych plików kilka
bajtów, które i tak trafiły do `summary.md`, a `semantic.py` kopiowało do
repozytorium całe drzewo `temp/` — wraz z artefaktami wewnętrznymi, **jawnie
pomijanymi w porównaniu**.

**Nowe wymaganie R14.** Surowe artefakty powstają w `/dev/shm` i tam są
porównywane. Do repozytorium trafiają wg trzech reguł: dowód porażki jest
plikiem w `results/evidence/`, przebieg udany zostawia wyłącznie `SHA-256`
w raporcie, a resztę zachowuje jedno deterministyczne archiwum `tar.gz`
z indeksem obok. Pakowanie idzie przez pułapkę `EXIT`, więc dzieje się także po
porażce — dowód porażki nie może być zachowany w gorszej formie niż dowód
sukcesu — i zachowuje kod wyjścia badania.

Mechanizm: `lib/artifacts.py`, `lib/artifacts.sh`, `compact_results.sh`.
Regresja: `tests/test_artifacts.sh` (8 kontroli) wymusza determinizm archiwum,
zgodność rozpakowanego drzewa z indeksem, pakowanie po porażce, brak plików dla
przebiegów udanych oraz limit 300 luźnych plików w każdym `results_*`.

**Sprzątnięcie po fakcie.** Cztery katalogi skompaktowane: 8777 plików surowych
zamieniono na 6 archiwów z indeksami `SHA-256` i 49 plików dowodowych, więc
z 8849 plików w tych katalogach zostało 133:

| Katalog | Plików przed | Plików po | Dowody luzem |
|---|---:|---:|---|
| `results_20260728_K4` | 833 | 40 | 25 × `stderr` oczekiwanych odrzuceń, po jednym na profil |
| `results_20260729_K5` | 2838 | 50 | 24 × `.desc` różniące się bajtowo w `W8_*` — treść werdyktu NO-GO |
| `results_20260729_K5_rerun` | 4346 | 22 | brak — wszystkie 25 przypadków identyczne co do bajtu |
| `results_20260729_hygiene` | 832 | 21 | brak — werdykt pozytywny |

Kompaktowanie zmienia formę, nie treść: rozpakowane archiwum zgadza się
z indeksem bajt w bajt (sprawdzone dla `results_20260729_K5/results/raw.tar.gz`,
2701 plików). Niemutowalność ukończonego badania z R3 pozostaje zachowana.

**Odtwarzalność zamiast przechowywania.** Każdy manifest ma teraz sekcję
„Artefakty surowe": tabelę archiwów z `SHA-256`, wskazanie dowodów porażki oraz
parę commitów `retractordb` + `rdb-experiment` z dosłownym ciągiem poleceń
odtwarzającym artefakty od zera. Zapisano też, co **nie jest** odtwarzalne
bajtowo: zrzuty `stdout` zawierają ścieżkę katalogu roboczego w `/dev/shm`,
a potok `dsp` jest niedeterministyczny.

Prowenancja trafiła do `manifest.md`, nie do `README.md` kampanii, bo manifesty
K5 i K5_rerun przypinają `SHA-256` swojego README — zmiana README unieważniłaby
tę kontrolę.

## 2026-07-30 — Badanie higieniczne: `bb3a521` bez wpływu na zapisane wyniki

**Po co.** `bb3a521` („Scalenie modyfikacji sond testowych") dodał trzy
instrumenty wymagane przez K6 — `COMPILE_NS`, `PLAN capacity`, `MATERIALIZED` —
dotykając `compiler.cpp` (`compile()`) i `storage.cc` (`storage::write`), czyli
kodu wspólnego dla wszystkich profili i wszystkich zapytań. `storage::write`
jest ścieżką gorącą wykonywaną raz na rekord. Argument „to jest za `#ifdef`" nie
wystarcza, bo kampanie pomiarowe budują z `RDB_BENCH_PROBE=ON` (R6) — dla nich
nowy kod nie jest wyłączony, lecz jest właśnie tym, co działa.

**Jak.** Dwa drzewa Release, oba z sondą, identyczne przełączniki potwierdzone
pustym `build-info-diff.txt`: `HISTORICAL` `2a5aa86` z klonu, `FIXED` `bb3a521`.
Warunek ważności sprawdzany **maszynowo**: różnica między commitami nie może
obejmować wejść silnika (`*.rql`, `examples/`). Warunek spełniony; zmiana
w `optimizer_ablation/verify.sh` została zgłoszona jako nieblokująca, bo to
harness testowy, którego badanie nie uruchamia. Kontrola pozytywna przerywa
przebieg, gdyby drzewo historyczne stało na commicie docelowym.

Warstwa pierwsza — 81 plików RQL × 2 silniki, compile-only. Warstwa druga —
4 potoki × 3 przebiegi, porównanie bajtowe; trzeci przebieg to kontrola
determinizmu.

**Wynik: BRAK WPŁYWU.** Zero różnic w zrzutach planu, zero zmian statusu
kompilacji (76 skompilowanych, 5 oczekiwanych odrzuceń po obu stronach), zero
różnic w licznikach (R1=8, R2=18 identycznie), 142 artefakty bajtowo identyczne
w trzech deterministycznych potokach. `dsp` wyłączony przez kontrolę
determinizmu — czyta `/dev/urandom`, co mechanizm wykrył samodzielnie.
**Wyniki K4, K18, K19 i K5 pozostają w mocy.**

**Dwie wady wykryte w kampanii, obie w harnessie, obie odnotowane w manifeście.**

1. **Katalog roboczy wewnątrz katalogu wyników.** `results/.trees` (klon i build
   drzewa historycznego) wnosił 3814 plików i `tests/test_artifacts.sh` słusznie
   odrzucił katalog jako nieprzeglądalny. `.gitignore` chronił repozytorium, ale
   nie przeglądalność katalogu, o którą upiera się R14 — katalog roboczy jest
   buildem, nie wynikiem. Domyślna lokalizacja przeniesiona do
   `<repo_kodu>/build/HYG2-trees`. Wada odziedziczona po
   `results_20260729_hygiene`, gdzie test przeszedł **tylko dlatego**, że
   katalog roboczy usunięto wcześniej ręcznie przy porządkowaniu dysku. Zielony
   wynik tamtej kampanii był więc przypadkiem, nie własnością harnessu.
2. **Raport nosił commity z poprzedniej kampanii.** `verdict.py` miał je
   zaszyte w kodzie, więc pierwszy wygenerowany `summary.md` wypisał
   `0e0f701` → `2a5aa86` i tytuł „Fix (#214)" zamiast badanej pary.
   Poprawione u źródła: `build_trees.sh` zapisuje `results/commits.tsv` na
   podstawie **faktycznie zbudowanych** drzew, a raport je odczytuje. Dane się
   nie zmieniły — nagłówek przeliczono z tych samych `corpus.json`
   i `pipelines.json`.

Druga wada jest tej samej klasy co wcześniejsze: raport twierdził coś
sprawdzalnie nieprawdziwego o własnym przedmiocie, a nikt poza czytającym nie
mógł tego wychwycić. Stąd reguła: **dane identyfikujące badanie muszą pochodzić
z badania, nie z szablonu.**

Dane: `results_20260730_hygiene/`.

## 2026-07-30 — K6: przygotowanie kampanii, trzeci defekt klasy „milczenie instrumentu"

**Decyzja o zakresie.** K6 nie wprowadza żadnej zmiany w silniku. Cała
instrumentacja z §9.2 istnieje po K5i (`COMPILE_NS`, `PLAN bench`,
`PLAN capacity`, `MATERIALIZED`, sonda E1), a peak RSS, CPU time i checksum leżą
poza silnikiem. Kod jest zamrożony na `bb3a521`; branch w repozytorium kodu
powstanie **wyłącznie reaktywnie**, jeżeli kampania wykryje defekt — ścieżką
K5 → `issue_213` → K5 rerun. Powód nie jest wygodą: każda zmiana `master`
unieważnia przypięcie wyników i wymusza kolejne badanie higieniczne.

**Defekt wykryty przy preflight, naprawiony u źródła.** Katalog
`examples/ecg/rec205/` w repozytorium **kodu** zawierał 34 artefakty silnika
(`STREAM_ADD_mlii_mwi`, `.desc`, `.meta`, `.shadow`, `temp/`), jeden z datą
`2026-07-29 21:03`. Kontrola R2 raportowała zero, bo lokalny `.gitignore`
wypisuje te nazwy imiennie, a `git status --short` jest ślepy na pliki
ignorowane. Trzy kampanie z rzędu twierdziły „repozytorium kodu czyste", mając
w nim wyniki poprzedniego przebiegu.

To **trzeci** defekt tej samej klasy co dwa z badań higienicznych: milczenie
instrumentu wyglądało jak sukces. Naprawa:

1. artefakty usunięte (`git clean -xdf` po ścieżce; 15 plików śledzonych, w tym
   wszystkie wejścia, nietknięte);
2. `lib/common.sh`: `code_tree_fingerprint`, `require_code_tree_unchanged`
   i `require_input_dirs_pristine` — odcisk obejmuje pliki ignorowane, katalogi
   budowy są z niego wyłączone, a zerowa liczba sprawdzonych ścieżek jest
   błędem;
3. `tests/test_code_guard.sh` — 7 regresji, w tym **dowód, że stary strażnik
   defektu nie widzi** (atrapa weryfikuje, że `git status --short` milczy);
4. R2 i R11 w `REQUIREMENTS.md` przepisane; dane wejściowe są od teraz
   **kopiowane** do `/dev/shm`, nie symlinkowane do repozytorium kodu.

**Wada wykryta przez własny test.** Pierwsza wersja odcisku filtrowała katalogi
budowy przez `grep -v`, który bez dopasowania zwraca 1; pod `pipefail`
zamieniało to **czyste** drzewo w awarię kontroli. Kontrola zawodząca dokładnie
wtedy, gdy wszystko jest w porządku, jest bezużyteczna. Filtr przepisany na
`awk`. Wada nie ujawniłaby się na workerze, którego drzewo ma 28 plików
ignorowanych w `examples/experiment/` — ujawniła ją atrapa czystego repozytorium.

Regresje po zmianie: 7 nowych, 8 higieny artefaktów, 66 orkiestracji.

**Uwaga o workerze.** `~/retractordb/examples/experiment/` na `pi400` zawiera
28 plików ignorowanych — wyniki kampanii sprzed wydzielenia `rdb-experiment`.
Leżą poza katalogami wejściowymi K6, więc nie blokują kampanii, ale nie są
sprzątnięte i zostają odnotowane.

## 2026-07-30 — K6.1 i K6.1b: workloady w rate pomiarowym, kontrola wejściowa, W9

**Rodziny przeskalowane, struktura niezmieniona.** `generate.py` produkuje osiem
rodzin K5 w konstrukcji bez zmian i z mnożnikiem rate'u `--scale` z zamrożonej
drabiny `{36, 24, 12, 6}`. Kontrola wejściowa dla `s = 36` (540 Hz): **230
kompilacji, 46 porównań, zero niezgodności** — `net` i `r1` odtwarzają tabelę
werdyktu K5, w tym `−1, −2, −3` dla W3 i zera dla kontroli W5/W6/W7. Warunek
unieważniający nr 4 spełniony; K6 mierzy te plany, które K5 rozstrzygnął.

**W9 działa, ale nie tak, jak przewidziałem — i to jest wynik.** Przewidywana
wartość `net = −2` (przez analogię do `select_cse_commutative_add`) jest błędna.
Zmierzone: `net = +1` dla `Q = 2` i `net = −1` dla `Q ≥ 4`, `r2 = Q/2`.

Mechanizm z predeklaracji potwierdził się dokładnie: liczba wykonań kosztownego
programu pól na slot spada **z 2 do 1** dla każdego `Q ≥ 2`. Pod `STRUCT`
deduplikacja strukturalna scala każdą połowę osobno (dwa substraty
`STREAM_SELECT_*`), pod `ALGSTRUCT` zostaje jeden. Dla `Q = 2` `STRUCT` nie ma
w ogóle substratu — dwa strumienie publiczne liczą same — więc R2 **dodaje**
węzeł wspólny i zamienia publiczne na lekkie projekcje: plan rośnie, praca
maleje.

**Konsekwencje.** Kryterium wejściowe W9 zmienione z węzłowego na mechanizmowe
(`exec_STRUCT = 2`, `exec_ALGSTRUCT = 1`, `r2 ≥ 1`); metryka główna kampanii bez
zmian. `W9_Q02` staje się samodzielnym wynikiem dla artykułu: rozmiar planu
i koszt wykonania idą w **przeciwne strony**, co jest dowodem z własnego systemu
na to, dlaczego H4 zabrania zastępowania korzyści rozmiarem planu.

Wszystko powyżej powstało **przed** pierwszym pomiarem czasu i przed
uruchomieniem czegokolwiek na workerze; zapis w `README.md` jako addendum
z datą, predeklaracja nietknięta.

**Dane:** `results_20260730_K6/results/counters.md`, `counters.json`,
`rates.json`.

## 2026-07-30T16:05+02:00 — results_20260730_K6 / krok K6.0

- wynik: **kalibracja odrzuciła całą drabinę**, `scale = null`, kampania nie wystartowała
- commit kodu: `bb3a5216b952432818b23a26365001fe4f7627f5`
- przebiegów kalibracyjnych: 96 (4 wartości `s` × 4 komórki × 2 profile × 3 powtórzenia)
- powód: `W4_Q32` ma `p99(compute_ns)` ≈ 35 ms **niezależnie od rate'u** (32,66 ms przy
  `s=36`, 35,48 ms przy `s=6`), więc żaden szczebel nie spełnia `p99 <= 0,5 * slot(phi)`.
  Pozostałe komórki mieszczą się przy `s=6`: `W2_Q32` 2,6–3,3 ms, `W3_d3` 1,08 ms,
  `W9_Q32` 3,6–4,0 ms.
- diagnostyka (`results/evidence/diag_w4*`, **nie są danymi kampanii**): koszt liniowy w Q
  (`W4_Q01` 0,98 ms, `W4_Q08` 7,89 ms, `W4_Q32` 32,29 ms mediany) i stały co-slot
  (`p99/mediana` 1,06–1,20). Brak ogona outlierów, brak podejrzenia defektu silnika.
- przyczyna źródłowa: **błąd modelu w predeklaracji**, nie w silniku. Okno `@(1,30)`
  w rodzinie W4 (`generate.py:114-124`) liczy 30 próbek w każdym slocie, więc praca na slot
  nie maleje przy dłuższym slocie. Drabina zakładała milcząco, że koszt każdej rodziny
  skaluje się z rate'em — dla okien próbkowych to założenie jest fałszywe.
- reżim zachowany: governor przywrócony do `ondemand`, odcisk drzewa kodu bez zmian,
  katalogi wejściowe czyste, żaden krok nie zapisał danych kampanii.
- decyzja o dalszym postępowaniu należy do człowieka: drabina i próg są zamrożone, więc
  zmiana wymaga nowego katalogu wyników z nową predeklaracją (R3).

## 2026-07-30T16:20+02:00 — decyzja człowieka po nieudanej kalibracji K6.0

Kampania K6 w katalogu `results_20260730_K6` **nie zostanie wznowiona** — jej drabina
rate'u opierała się na fałszywym założeniu (koszt każdej rodziny skaluje się z rate'em),
a predeklaracja zabrania korygowania parametru po zobaczeniu danych. Katalog zostaje
nietknięty jako zapis nieudanej kalibracji (R3).

Zatwierdzony kierunek: **nowy katalog `results_20260730_K6b` z predeklaracją v2**.
Parametry zamrożone decyzją człowieka 2026-07-30, przed wygenerowaniem danych:

- drabina rozszerzona: `s ∈ {36, 24, 12, 6, 3, 1}`, `f_phi = 15 * s` Hz;
- **rate wybierany per rodzina**, nie globalnie: największe `s`, przy którym każda komórka
  tej rodziny w najgorszym profilu spełnia `p99(compute_ns) <= 0,5 * slot(phi)`.
  Uzasadnienie wyboru „per rodzina", a nie „per komórka": przy różnych rate'ach dla `Q08`
  i `Q32` porównanie skalowania w Q wewnątrz rodziny byłoby skażone rate'em;
- komórka niemieszcząca się nawet przy `s=1` wypada z Tier B i jest **raportowana jako
  wykluczona** wraz z liczbami i przyczyną. Z pomiarów K6.0 dotyczy to `W4_Q32`
  (wymaga `f_phi <= 14 Hz`);
- budżet przebiegu `slots = clamp(round(8 s / slot), 400, 6000)` — podłoga obniżona
  z 1500 na 400, bo przy 15 Hz 1500 slotów to 100 s na przebieg; 400 slotów × 15 powtórzeń
  daje 6000 próbek na komórkę;
- **nowy warunek unieważniający:** rate nieidentyczny dla wszystkich profili w obrębie
  jednej komórki unieważnia kampanię;
- bez zmian względem v1: 5 profili, 15 powtórzeń, losowa kolejność wariantów, metryka
  główna = mediana `compute_ns`, próg istotności 10%, klasy A/B/C, pozostałe warunki
  unieważniające, `W8` na stałych 360 Hz, Tier A niezależny od rate'u (generowany przy `s=6`);
- przeniesione przez referencję, bez powtarzania (obie są niezależne od rate'u):
  `results_20260730_K6/results/counters.md` (230 kompilacji, 0 niezgodności) oraz
  `results_20260730_K6/results/functional_matrix.md` (45/45).

Ustalenie uboczne, warte zapisania niezależnie od kampanii: w `W4_Q32` profil `STRUCT`
nie jest szybszy od `OFF` (35,59 vs 34,77 ms p99). Współdzielenie podplanu `(A>2)#(B>1)`
nie daje korzyści czasowej, bo koszt zdominowany jest przez 32 niewspółdzielone okna
`@(1,30)`. Rodzina W4 w obecnej postaci mierzy własne okna, nie dedup.

## 2026-07-30T16:35+02:00 — uzupełnienie zakresu K6b: model kosztu slotu

Dodatek do zatwierdzonych parametrów v2, zapisany **przed wygenerowaniem danych**.
Reguła wyboru rate'u pozostaje bez zmian i pozostaje empiryczna: o tym, który szczebel
drabiny wchodzi, rozstrzyga pełne przemiecenie drabiny, nie predykcja.

Do zakresu K6b dochodzi produkt uboczny bez dodatkowych przebiegów pomiarowych:
`results/cost_model.md` — model kosztu slotu dopasowany na danych, które i tak powstają.
Wejście: pary (komórka, rate, `p99`) z kalibracji oraz liczniki Tier A (`PLAN bench`,
`PLAN capacity`, `MATERIALIZED`). Postać `a * tokeny + b * materializacje + c * bajty`,
dopasowanie na części rodzin, predykcja na pozostałych, walidacja na medianach Tier B.

Uzasadnienie: plan jest statyczny, a harmonogram deterministyczny, więc praca na slot
jest wielkością znaną w czasie kompilacji — brakuje wyłącznie stałych maszyny. Kalibracja
v1 ustaliła jedną informację (żaden szczebel nie przechodzi) kosztem 96 przebiegów;
przy działającym modelu byłoby to rachunkiem.

Model musi ważyć materializacje osobno od tokenów: `W4_Q32` to ~33 µs na element okna,
czyli koszt siedzi w zapisach przez `storage`, nie w arytmetyce. Model liczący same tokeny
pomyliłby się o rzędy wielkości. Sprawdzalna przepowiednia: ta sama komórka na
`SUBSTRAT memory` powinna być radykalnie tańsza.

Etap drugi — kontrola dopuszczenia planu wewnątrz `xretractor` — jest zmianą w silniku
i **nie należy do K6b**: osobny `issue_NNN` z badaniem higienicznym po zamknięciu kampanii.
Zgłoszone jako **K20** w `paper-arXiv/debs/research_plan.md`.

## 2026-07-30 — K6b: predeklaracja v2, rate wybierany per rodzina

Nowy katalog `results_20260730_K6b` z predeklaracją v2, zamrożoną **przed**
wygenerowaniem jakichkolwiek danych. `results_20260730_K6` zostaje zamknięty
i nietknięty (R3) jako zapis nieudanej kalibracji.

**Co nazwano wprost.** Predeklaracja v1 nie miała błędu w silniku, tylko
w modelu: drabina `{36, 24, 12, 6}` zakładała milcząco, że koszt pracy na slot
maleje razem z rate'em. Dla okna `@(1,30)` w rodzinie W4 to jest fałsz —
30 próbek na slot niezależnie od jego długości — więc `W4_Q32` ma `p99 ≈ 35 ms`
na każdym szczeblu i jedna komórka zablokowała całą kampanię.

**Cztery zmiany v2** (parametry zatwierdzone przez człowieka, wpisy 16:20
i 16:35): drabina rozszerzona o `3` i `1`; rate wybierany **per rodzina**, nie
globalnie; komórka niemieszcząca się przy `s = 1` wypada z Tier B i jest
raportowana jako **wykluczona** wraz z wymaganym `f_phi`; nowy warunek
unieważniający nr 6 — rate nieidentyczny w obrębie komórki. Budżet przebiegu
`slots = clamp(round(8 s / slot), 400, 6000)`.

**Rodzina, a nie komórka, jako jednostka rate'u** — bo rate per komórka
skaziłby porównanie skalowania w `Q` wewnątrz rodziny, a rate globalny wiąże
rodziny, między którymi żadne porównanie nie zachodzi.

**Zmiany w kodzie.** `calibrate.py` przemiata drabinę per rodzina i przestaje
mierzyć rodzinę rozstrzygniętą wyżej; reguła domykająca (wykluczenia + rate na
ocalałych komórkach) jest wydzielona jako funkcja czysta `resolve_rates`, żeby
dało się ją sprawdzić bez uruchamiania silnika. `matrix.tsv` dostaje kolumnę
`rate` (`calibration` albo `fixed:360`) zamiast globalnego `--scale`.
`run_ablation_study.sh` i `start_supervisor.sh` przestają przyjmować `--scale`
i `--samples` — rate rodziny, `f_phi` i budżet slotów czytają z `rate.json`,
a komórki wykluczone pomijają w planie i raportują imiennie. `runs.csv` niesie
kolumny `scale` i `f_phi_hz` przy każdym przebiegu, bo rate przestał być stałą
kampanii. Nowa regresja `tests/test_rate_guard.sh` (10 kontroli).

**Kalibracja mierzy teraz ten sam przebieg co kampania.** v1 kalibrowała bez
`RDB_BENCH_PLAN` i `RDB_BENCH_MATERIALIZE`, choć Tier B je włącza. v2 włącza
wszystkie trzy instrumenty; przy okazji daje to wektor cech każdej komórce
kalibracyjnej — również tej, która wypadnie z Tier B i inaczej nie miałaby
żadnych liczników dla modelu kosztu slotu.

**Przeniesione przez referencję, nie powtarzane** (obie niezależne od rate'u):
`results_20260730_K6/results/counters.md` (230 kompilacji, 0 niezgodności) oraz
`functional_matrix.md` (45/45). Warunek unieważniający nr 4 jest spełniony na
mocy tych plików.

Regresje po zmianie: 10 kontroli rate'u, 66 orkiestracji, 8 higieny artefaktów,
7 strażnika repozytorium kodu. Silnik bez zmian, drzewo kodu czyste.

## 2026-07-30T19:30:50+02:00 — results_20260730_K6b / krok calibrate

- wynik: sukces
- commit kodu: `bb3a5216b952432818b23a26365001fe4f7627f5`
- K6b.0 kalibracja: przebiegow=264, rate per rodzina: W2=s6, W3=s24, W4=s3, W5=s6, W7=s6, W8=szrodlo, W9=s6; komorki wykluczone: W4_Q32

## 2026-07-30T19:33:54+02:00 — results_20260730_K6b / krok tier-a

- wynik: sukces
- commit kodu: `bb3a5216b952432818b23a26365001fe4f7627f5`
- K6b.3 Tier A: 3450 kompilacji, scale=6, reps=15

## 2026-07-30 — K6b: kalibracja, Tier A i czwarty defekt klasy „milczenie instrumentu"

**K6b.0 — kalibracja przeszła.** 264 przebiegi, 11 komórek Tier B podlegających
drabinie, 3 powtórzenia na komórkę i profil. Rate per rodzina:

| Rodzina | `s` | `f_phi` | slotów |
|---|---:|---:|---:|
| W2 | 6 | 90 Hz | 720 |
| W3 | 24 | 360 Hz | 2880 |
| W4 | 3 | 45 Hz | 400 |
| W5 | 6 | 90 Hz | 720 |
| W7 | 6 | 90 Hz | 720 |
| W8 | — | 360 Hz (źródło) | 2880 |
| W9 | 6 | 90 Hz | 720 |

**`W4_Q32` wykluczona z Tier B**: 35 291 µs przy budżecie 33 333 µs na
najniższym szczeblu, wymaga `f_phi <= 14,17 Hz`. Przewidywanie człowieka
z 16:20 („wymaga `f_phi <= 14 Hz`") potwierdzone co do liczby.

Zmiana v2 zarabia na siebie w jednej liczbie: **W3 biegnie na 360 Hz, W4 na
45 Hz — osiem razy wolniej**. Rate globalny musiałby zejść do 45 Hz dla
wszystkich rodzin, a v1 nie potrafiła nawet tego, bo jedna komórka blokowała
drabinę w całości.

Wszystkie 44 obserwacje kalibracyjne mają liczniki planu i materializacji, więc
model kosztu ma wektor cech także dla `W4_Q32`, której Tier B już nie zmierzy.

Oszacowanie czasu kalibracji w predeklaracji (40–50 min) było zaniżone:
faktycznie 60 min. To była proza, nie zamrożony parametr — nic nie unieważnia,
ale zostaje odnotowane.

**K6b.3 — Tier A przeszedł.** 3450 kompilacji (46 przypadków × 5 profili ×
15 powtórzeń) w 95 sekund. Plan zakładał ~2,4 h; oszacowanie było zawyżone
o dwa rzędy wielkości, bo kompilacja jednego przypadku to ~30 ms.

**Dwa defekty wykryte przy pierwszym uruchomieniu Tier B.**

1. `validate_campaign_name` w `lib/common.sh` przyjmowała wyłącznie
   `rate*` i `clients`, choć `start_supervisor.sh` obsługuje `ablation` od K6.
   Rozjazd między `case` w skrypcie a walidatorem nigdy nie wyszedł, bo K6 padł
   na kalibracji, przed pierwszym badaniem Tier B. Naprawione, regresja
   wymusza teraz zgodność każdego rodzaju kampanii z walidatorem
   (`tests/test_orchestration.sh`, 69 kontroli).

2. **Czwarty defekt klasy „milczenie instrumentu".** Pętla przebiegów
   w `run_ablation_study.sh` miała postać `while read ... done < plan.tsv`, więc
   procesy potomne dziedziczyły **plik planu jako stdin**. Klient `xqry` czytał
   go do EOF i kończył się kodem 0, zanim skrypt sprawdził, czy żyje — badanie
   padało na „klient xqry nie uruchomil sie", z pustym `xqry.err` i bez żadnej
   wskazówki, co się stało.

   Głośny skutek był tym łagodniejszym. Cichszy: potomek **konsumował** plan,
   więc pętla gubiłaby przebiegi bez ani jednego komunikatu. Złapałaby to
   dopiero reguła zliczania (`executed == TOTAL_RUNS`) — i to jest dokładnie
   ten rodzaj sytuacji, dla którego ta reguła istnieje.

   Rozstrzygnięcie eksperymentalne w `/dev/shm`, poza repozytoriami: ten sam
   kod z `xqry ... < /dev/null` — klient żyje; bez tego — martwy, kod 0.
   Naprawa: plan czytany z deskryptora 9 (`read <&9` … `done 9< plan.tsv`),
   stdin odcięty każdemu procesowi potomnemu w pętli. Regresja:
   `tests/test_rate_guard.sh`, kontrole 11 i 12 (12 kontroli łącznie).

   Dowód zachowany jako
   `results/evidence/harness_defect_stdin_study_01_W2.tar.gz` — pod nazwą, która
   mówi wprost, że to defekt harnessu, nie dane kampanii. `results/evidence/README.md`
   ostrzega, że sonda ma 389 slotów z 719, bo silnik został zatrzymany
   w połowie przez sprzątanie po błędzie.

Żaden z tych dwóch defektów nie dotyczy silnika. Kod pozostaje zamrożony na
`bb3a521`, drzewo czyste na obu maszynach, żaden przebieg pomiarowy nie został
zatwierdzony na podstawie tych porażek.

## 2026-07-30T20:28:47+02:00 — results_20260730_K6b / ablation / study_1 (W2)

- wynik: sukces
- commit kodu: `bb3a5216b952432818b23a26365001fe4f7627f5`
- parametry: rodzina=W2, reps=15, slots=720, scale=6, f_phi=90 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 180
- dane: `results_20260730_K6b/ablation/study_01_W2`

## 2026-07-30T20:56:01+02:00 — results_20260730_K6b / ablation / study_1 (W2)

- wynik: sukces
- commit kodu: `bb3a5216b952432818b23a26365001fe4f7627f5`
- parametry: rodzina=W2, reps=15, slots=720, scale=6, f_phi=90 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 180
- dane: `results_20260730_K6b/ablation/study_01_W2`

## 2026-07-30 — K6b: kampania ZATRZYMANA przed werdyktem; klient ginie w rodzinie W8

Tier B zatrzymany po badaniu 1. Zapisane: `ablation/study_01_W2` (180
przebiegów, zatwierdzone i wypchnięte). Badanie 2 (W3) padło, a diagnostyka
odsłoniła dwie rzeczy, z których druga jest warunkiem unieważniającym nr 5.

**Zatrzymanie jest wykonaniem inwariantu, nie porażką procesu.** „Reakcją na
niespodziankę jest ZATRZYMANIE i nowy katalog wyników, nie korekta parametru."

### Trzy defekty harnessu, naprawione (żaden nie dotyczy silnika)

1. `validate_campaign_name` nie znała rodzaju `ablation`, choć
   `start_supervisor.sh` obsługuje go od K6.
2. Pętla przebiegów oddawała plan jako stdin procesom potomnym; `xqry` czytał go
   do EOF i wychodził zerem. Cichszy skutek: potomek konsumował plan, więc pętla
   gubiłaby przebiegi.
3. Ścieżka commitu nie przeżywała przesuniętego wierzchołka brancha. R4 trzyma
   jeden commit kampanii, więc push nadzorcy w trakcie badania unieważniał
   dzierżawę i 19 minut poprawnego pomiaru szło do kosza. Naprawa: worker
   odświeża branch tuż przed commitem, wpis do JOURNAL-a powstaje po odświeżeniu.

Wszystkie trzy leżały w ścieżkach, które **nigdy wcześniej nie wykonały się do
końca** — K6 padł na kalibracji, przed pierwszym badaniem Tier B.

### Ustalenie nr 4: `slot(phi)` nie opisuje rzeczywistego interwału W3 i W8

Predeklaracja definiuje `slot(phi) = 1/(15·s)`, czyli interwał przeplotu **dwóch**
strumieni `A#B`. Rodziny, których strumień wyjściowy jest zagnieżdżonym
przepłotem, tykają gęściej — częstotliwości się sumują. Przy `s = 24`:

| komórka | nominalny slot | rzeczywisty `phi` | rzeczywisty slot | `p99` | udział slotu |
|---|---:|---:|---:|---:|---:|
| `W3_d1` | 2778 µs | 360 Hz | 2778 µs | 886 µs | 32 % |
| `W3_d3` | 2778 µs | **810 Hz** | **1235 µs** | 1122 µs | **91 %** |

Reguła 50 % została zastosowana **dokładnie tak, jak zapisana**, i słusznie
uznała, że `W3_d3` się mieści. Ale jej intencja — „porównanie profili musi
zachodzić w reżimie nienasyconym" — dla tej komórki nie jest osiągnięta.

To jest ten sam rodzaj błędu co w v1: model rate'u nie opisuje pracy, którą
rodzina faktycznie wykonuje. W v1 chodziło o okno próbkowe (W4), tutaj
o zagnieżdżony przepłot (W3, i analogicznie `mon_j` w W8).

### Ustalenie nr 5: klient `xqry` kończy się przed silnikiem w rodzinie W8

**To jest warunek unieważniający nr 5** (defekt wykryty przez kampanię).

Pomiar w `results/evidence/client_early_exit_measurements.md`, dziewięć komórek,
sekwencja odtworzona jak w skrypcie badania, w `/dev/shm`:

- `W8_Q08` i `W8_Q32`: klient znika po ~3 s, gdy silnik pracuje jeszcze 3–9 s.
  Kod wyjścia raz 4 (`interrupted`), raz 0. `W8_Q01` przeżył. Niedeterministyczne
  i zależne od `Q`.
- `W3_d3`: to co innego — klient wychodzi kodem 10 razem z silnikiem, bo silnik
  kończy 2880 slotów w 3,05 s i zdejmuje pamięć współdzieloną. Koniec krótkiego
  przebiegu, nie awaria.

`xqry -s <stream> -r` **nie jest klientem krótkotrwałym**: `-r` to tryb wyjścia,
a limit elementów `-m` domyślnie wynosi 0, czyli brak limitu. Wyjście po trzech
sekundach przy serwerze pracującym dwanaście nie ma uzasadnienia w interfejsie.

**Dlaczego to blokuje kampanię, a nie tylko irytuje.** Predeklaracja wymaga
dokładnie jednego klienta na przebieg, a `e2e_ns` jest zdefiniowane jako
queue-emission latency **do tego klienta**. Klient znikający w jednej czwartej
przebiegu sprawia, że przez resztę mierzy się co innego niż zapisano. Dotyczy to
**W8** — jedynej rodziny umotywowanej zewnętrznie, tej, która zamyka lukę G7.

Nie ustalono, czy przyczyna leży w kliencie, w warstwie IPC silnika, czy
w środowisku. **Pełna diagnoza należy do osobnego `issue_NNN` z badaniem
higienicznym, nie do wnętrza kampanii** — dokładnie ścieżką K5 →
`issue_213-defect-interval` → K5 rerun.

### Stan po zatrzymaniu

- silnik: `bb3a521`, zero zmian, drzewa czyste na obu maszynach;
- governor przywrócony do `ondemand`, brak procesów silnika na workerze;
- `results_20260730_K6b` zawiera: predeklarację v2, `results/rate.json`
  (rate per rodzina, `W4_Q32` wykluczona), `results/calibration.md` (264
  przebiegi), `results/compile_runs.csv` (Tier A, 3450 kompilacji),
  `ablation/study_01_W2` (180 przebiegów) oraz dowody w `results/evidence/`;
- Tier B jest **niekompletny** (1 badanie z 7) i nie wolno go raportować jako
  wyniku kampanii;
- decyzja o dalszym postępowaniu należy do człowieka.

## 2026-07-31T09:09:29+02:00 — results_20260730_K6c / krok calibrate (przerwany)

- wynik: **zatrzymany po 8 s, zero pomiarów** — defekt harnessu, nie silnika
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`, drzewa czyste na obu
  maszynach; governor wrócił do `ondemand`, brak procesów silnika na workerze

Pierwsza komórka (`W2_Q01`, strumień `w2_out_000`) przerwała na
`silnik zakończył się przed odpowiedzią o strumień`. Silnik kończył się z
`FATAL: storage: path 'temp/' is not a directory`, kod 1. Odtworzone
deterministycznie: ta sama komórka bez `temp/` → kod 1, z `temp/` → kod 0.

Przyczyna: `measure_cell` podawało do `measure_interval` **surowy** katalog
z `generate.py`, a ten zostawia same wejścia. Nagłówek RQL to `STORAGE 'temp'`,
więc katalog przebiegu musi mieć `temp/` — czego wymagał zresztą wprost
docstring `measure_interval`. Wszyscy pozostali konsumenci stawiają katalog
sami (`run_once`, `saturation.py`, `check_counters.py`); ścieżka „slot
z silnika" była w v3 nowa i jako jedyna tego nie robiła.

Przy okazji wyszedł drugi, cichszy defekt tej samej ścieżki: `run_once`
pomijało `external_data.txt` zamiast je rozwiązywać, więc **W8** — w kalibracji
nowa w v3 — pracowałaby bez plików ECG. Silnik tego nie sygnalizuje: przebieg
kończy się kodem 0 i produkuje komplet slotów. Zmierzone na `W8_Q01`, 3000
slotów, profil OFF, rdzeń 3: p99 1 270 673 ns bez wejścia wobec 1 332 487 ns
z wejściem. Wartości nie interpretujemy — werdykt należy do K6c.6 — ale rate
W8 i budżet 50 % stoją na p99, więc kalibracja musi stawiać katalog tak samo
jak `check_counters.py`.

Naprawa: obie ścieżki używają teraz wspólnego `stage()` z `check_counters.py`
(`temp/` + dane + pliki rozwiązane z manifestu), `code_repo` doprowadzony do
`measure_cell` i `run_once`. Regresja `tests/test_slot_guard.sh` #11 uruchamia
`measure_cell` NAPRAWDĘ (podstawiony wyłącznie silnik) i sprawdza 11 rzeczy
w katalogu przebiegu; kontrola #3 przestała przypinać wadliwe wywołanie.
Oba defekty wstrzyknięte z osobna czerwienią zestaw. Całość: 123 kontrole,
0 błędów.

Kalibracja nie ma ani jednej liczby pomiarowej — nic nie zostało skażone,
katalog wyników pozostaje ten sam.

## 2026-07-31T10:09:48+02:00 — results_20260730_K6c / krok calibrate

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- K6c.0 kalibracja: przebiegow=258, rate per rodzina: W2=s12, W3=s12, W4=s1, W5=s12, W7=s6, W8=zrodlo, W9=s12; slotow per komorka (slot z silnika): W2_Q01=1440, W2_Q08=1440, W2_Q32=1440, W3_d1=1440, W3_d3=3240, W4_Q08=400, W4_Q32=400, W5_Q32=1440, W7_Q32=720, W8_Q01=5760, W8_Q08=5760, W8_Q32=5760, W9_Q08=960, W9_Q32=960; komorki wykluczone: brak

## 2026-07-31T10:30:09+02:00 — results_20260730_K6c / krok tier-a

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- K6c.3 Tier A: 3450 kompilacji, scale=6, reps=15

## 2026-07-31T10:51:58+02:00 — results_20260730_K6c / ablation / study_1 (W2)

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- parametry: rodzina=W2, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W2_Q01=1440 slotow@180 Hz; W2_Q08=1440 slotow@180 Hz; W2_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 180
- dane: `results_20260730_K6c/ablation/study_01_W2`

## 2026-07-31T11:11:51+02:00 — results_20260730_K6c / ablation / study_2 (W3)

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- parametry: rodzina=W3, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W3_d1=1440 slotow@180 Hz; W3_d3=3240 slotow@405 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 120
- dane: `results_20260730_K6c/ablation/study_02_W3`

## 2026-07-31T12:03:22+02:00 — results_20260730_K6c / ablation / study_3 (W4)

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- parametry: rodzina=W4, reps=15, scale=1, f_phi generatora=15 Hz
- budzet slotow per komorka: W4_Q08=400 slotow@15 Hz; W4_Q32=400 slotow@15 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 120
- dane: `results_20260730_K6c/ablation/study_03_W4`

## 2026-07-31T12:15:01+02:00 — results_20260730_K6c / ablation / study_4 (W5)

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- parametry: rodzina=W5, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W5_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 60
- dane: `results_20260730_K6c/ablation/study_04_W5`

## 2026-07-31T12:26:40+02:00 — results_20260730_K6c / ablation / study_5 (W7)

- wynik: sukces
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- parametry: rodzina=W7, reps=15, scale=6, f_phi generatora=90 Hz
- budzet slotow per komorka: W7_Q32=720 slotow@90 Hz
- komorki wykluczone przez kalibracje: brak
- przebiegow: 60
- dane: `results_20260730_K6c/ablation/study_05_W7`

## 2026-07-31T12:43:51+02:00 — results_20260730_K6c / badanie 6 (W8) — PRZERWANE

- wynik: **warunek unieważniający nr 5** — klient `xqry` zniknął w trakcie przebiegu
- commit kodu: `e1e5181141f96965da4a092f7e7191f8cb0b2748`
- Tier B zatrzymany na 5 z 7 badań; `study_06_W8` nie powstało, W9 nieuruchomione

```
[2026-07-31 12:31:58] BLAD: W8_Q32_ALGSTRUCT_r03: klient xqry zniknal, choc silnik nadal dziala
```

Fakty z dowodu (`results/evidence/ablation_study_06_W8.tar.gz`, 199 plików,
sha256 `a1bb6e46…`, indeks obok): `xqry.err` ma zero bajtów — klient zniknął
bez komunikatu; sonda złapała **1170 slotów z 5760** zaplanowanych, czyli
**20,3 %** przebiegu; log silnika bez śladu awarii, silnik pracował dalej.

To jest ten sam warunek i ta sama rodzina, na których zatrzymano K6b, gdzie
opisano go jako „klient znikający w jednej czwartej przebiegu". Tu jest jedna
piąta — sygnatura ta sama.

**Istotne dla przypięcia kampanii.** K6c została przypięta do `e1e5181`
właśnie dlatego, że ten commit naprawiał defekt klienta. Badanie higieniczne
tego commita (`results_20260731_hygiene`, `c836a60`) porównało 78 poleceń
klienta, w tym 70 razy `-t`, i orzekło „brak wpływu" — ale porównywało
ZGODNOŚĆ WYNIKÓW, a nie PRZEŻYWALNOŚĆ klienta pod obciążeniem, więc tego trybu
awarii wykryć nie mogło. Naprawa w `e1e5181` go nie usunęła.

Przyczyny nie diagnozowano: zgodnie z README pełna diagnoza należy do osobnego
`issue_NNN` z badaniem higienicznym, nie do wnętrza kampanii. Otwarty branch:
`issue_217-client-unexpected-close` w repozytorium kodu.

Stan po zatrzymaniu: governor przywrócony do `ondemand`, brak procesów silnika
i klienta, repozytorium kodu nietknięte, kampania na `b39d183` z kompletnym
materiałem dla W2, W3, W4, W5, W7 (540 przebiegów). Tier B jest niekompletny
i — jak w K6b — nie wolno go raportować jako wyniku kampanii.

### Odstępstwo operacyjne, świadome i zapisane

Między badaniami Tier B czekałem po reboocie na spadek `load1` poniżej 0,60
(mierzone co 20 s, limit 400 s). Protokół R8 wymaga reboota i `sync`, ale
czasu wystudzenia nie deklaruje. Powód: bez czekania badania 2–7 startowałyby
przy `load1` ~1,5–2,0, podczas gdy badanie 1 ruszyło przy 0,52. Osiągnięte
wartości startowe: W2 0,52, W3 0,57, W4 0,50, W5 0,54, W7 0,49, W8 0,59.
Pierwotny próg 0,30 był poniżej tła maszyny i dla W4 nie został osiągnięty
w 400 s — badanie ruszyło mimo to, co odnotowano.

## 2026-07-31 — K6c: diagnoza zatrzymania na W8; „cicha śmierć klienta" obalona

Diagnoza ustalenia nr 5 (K6b) i zatrzymania K6c, wykonana z materiału
dowodowego `ablation_study_06_W8.tar.gz` oraz z logu klienta na workerze.
Rozstrzygnięcie zapisane w `results_20260730_K6c/README.md`, sekcja
„Zatrzymanie na W8", **przed** jakimkolwiek ponownym pomiarem.

### Klient nie ginie — kończy się czysto, a komunikat jest wyrzucany

`xqry` woła `setupLoggerMain(argv[0], dual=true)`: console sink to **stdout**,
a nie stderr; wszystkie ścieżki błędu w `qryLauncher.cpp` używają `std::println`
— również stdout. Na stderr klient nie pisze **nigdy**. Harness uruchamia go
jako `>/dev/null 2>xqry.err`, więc `xqry.err` ma 0 bajtów w każdym przebiegu,
także w tych z `exit_code 0` (sprawdzone: 5 przebiegów w dowodzie, wszystkie 0).

**Puste `xqry.err` nie było objawem — było artefaktem konstrukcji harnessa.**
To ono utrzymywało przez dwie kampanie hipotezę o crashu klienta.

Prawdziwy komunikat leżał w `/tmp/xqry.log` na workerze (mtime 12:31, ta sama
minuta co wpis `BLAD`):

```
260731 12:31:57.879 ipc_transport.cpp:136 [E] server not found
260731 12:31:57.879 qry.cpp:67 [E] serwer nie odpowiedzial na komende 'get' ... (strumien: mon_000)
```

Klient wyszedł kodem 110 (`timed_out`) po ~100 ms, przy dołączaniu — a nie po
¼ przebiegu. Kontrola żywotności w harnessie stoi `sleep 1` po starcie klienta;
1170 slotów w sondzie to skutek ubicia silnika przez `die`, nie miara tego,
jak długo klient żył.

### Mechanizm

Wątek przetwarzania dostaje SCHED_FIFO 50 (`rtActivate` →
`sched_setscheduler(0,…)` — tylko wątek wołający). Wątek komunikacyjny
`commandProcessorLoop` powstaje wcześniej i zostaje SCHED_OTHER. `taskset`
przypina oba do jednego rdzenia. Budżet klienta na odpowiedź na `get` to
10 prób × 10 ms = 100 ms. Przy wysyceniu rdzenia wątek komunikacyjny dostaje
CPU dopiero w oknie throttlingu RT i w 100 ms się nie mieści.

Duty z sondy przebiegu, który padł, wobec slotu 1389 µs: `W8_Q32` 177 % średnio
(po rozgrzaniu 200–220 %), `W8_Q08` 72 %, `W8_Q01` 39 %. Zgadza się co do rzędu
z kalibracją, która zadeklarowała 243 % / 133 % / 61 % **przed** kampanią.

### Dlaczego to nie jest „niespodzianka" w sensie reguły o nowym katalogu

Warunek (W8 poza budżetem 50 %) był zadeklarowany w `calibration.md` przed
kampanią, z jawnym pozostawieniem decyzji człowiekowi. Pomiar go potwierdził,
nie zaskoczył. Nowy katalog wyników nie jest zakładany. Nieprzewidziane było
tylko to, że przy takim duty klient nie zdąży się dołączyć — i to jest defekt
kodu, naprawiany poza kampanią na `issue_217-client-unexpected-close`.

### Decyzja o zakresie powtórzeń

Tier A (3450 kompilacji), kalibracja (258 przebiegów) i Tier B (540 przebiegów:
W2, W3, W4, W5, W7) **zostają**. Uzasadnienie i warunek jego falsyfikacji —
w README. Skrót: naprawa rusza wyłącznie fazę przed dołączeniem klienta oraz
miejsce, gdzie ląduje komunikat błędu; obie ścieżki w zaliczonym przebiegu nie
wykonują się. Gdyby naprawa musiała ruszyć `producer()`, `boradcast()` albo
format rekordu, argument upada i 540 przebiegów wymaga powtórzenia.

Do zmierzenia zostaje W8 i W9, potem K6c.5, K6c.6, K6c.7 — na nowym przypięciu,
z przebudowanymi profilami i przebudowanym `xqry`.

## 2026-07-31 — K6c: naprawa issue_217 scalona; drugie przypięcie kampanii

Naprawa klienta scalona do `master` w repozytorium kodu jako **`e1c13bb`**
(„Klient xqry: diagnostyka na stderr i realny budzet czekania (issue_217) (#218)").
Zakres: diagnostyka klienta przeniesiona na STDERR oraz budżet oczekiwania na
pierwszą odpowiedź serwera liczony zegarem, domyślnie 3 s zamiast 100 ms.
Dwie regresje, obie wykazane jako czerwone przed naprawą:
`ut_ipc_transport.netClient_default_budget_survives_briefly_starved_server`
(101 ms zamiast 3 s) oraz `it_issue217_client_diag_stderr` (stderr pusty,
komunikat na stdout). `ctest` 172/172 w Debug i w Release.

### Kampania ma odtąd dwa przypięcia

| materiał | commit |
|---|---|
| kalibracja, Tier A, Tier B W2–W7 (540 przebiegów) | `e1e5181` |
| Tier B W8 i W9, K6c.5 | `e1c13bb` |

Uzasadnienie ważności już zebranego materiału i warunek jego falsyfikacji są
w README, sekcja „Zatrzymanie na W8". Argument, że `e1c13bb` nie rusza ścieżki
pomiarowej silnika, ma ten sam kształt co argument o `_kbhit` przy `e1e5181`:
zmiana w `uxSysTermTools.cpp` dotyczy wyłącznie gałęzi `dual`, do której silnik
nie wchodzi (`launcher.cpp:221` woła z `dual=false`; jedynym binarium z
`dual=true` jest `xqry`), a zmieniona domyślna wartość
`ipc.client_response_max_fails` jest przez silnik walidowana, lecz nieużywana.

Kontrola #8 w `tests/test_slot_guard.sh` wymaga teraz obu przypięć w README.

## 2026-07-31 — K6c: badanie 6 (W8) na `e1c13bb` — PRZERWANE PONOWNIE, przyczyna ustalona

Badanie uruchomione 13:45:44 na przypięciu `e1c13bb` (naprawa issue_217),
z aparaturą przebudowaną w całości: pięć profili, `xqry` z tego samego commita,
kontrola pochodzenia klienta przeszła (`klient xqry: e1c13bb (zgodny
z przypieciem)`). Reboot i wystudzenie wg protokołu: `load1 = 0,47` po 151 s.

Przerwane po 5 z 180 przebiegów, na **tej samej komórce co poprzednio**:
`W8_Q32_ALGSTRUCT_r03`. Dowód: `results/evidence/ablation_study_06_W8_proba2.tar.gz`,
199 plików, sha256 `e9b14e02…`, indeks obok. Dowód pierwszej próby
(`…_W8.tar.gz`, sha256 `a1bb6e46…`) zachowany bez zmian.

### Co naprawa dała, a czego nie dała

**Dała: awaria jest nazwana.** `xqry.err` ma teraz 159 bajtów zamiast zera:

```
server not found
serwer nie odpowiedzial na komende 'get' w wyznaczonym czasie (strumien: mon_000)
xqry: mon_000: serwer nie odpowiedzial w wyznaczonym czasie
```

Harness zgłasza `xqry zakonczyl sie kodem 110 przed kontrolowanym zatrzymaniem`
zamiast „klient zniknął". Silnik przeszedł **pełne 5759 slotów** (poprzednio
1170), bo klient przeżył kontrolę żywotności i `die` nie ubiło przebiegu
w trakcie. Cztery przebiegi przed feralnym zaliczyły się kodem 0 (`W8_Q01` ×3,
`W8_Q08` ×1).

**Nie dała: `W8_Q32` nadal się nie mierzy** — i nie da się tego naprawić po
stronie klienta. Klient odczekał pełne 3 s nowego budżetu i nie dostał nic.

### Przyczyna, ustalona i domknięta

Worker startuje z `isolcpus=3 nohz_full=3 rcu_nocbs=3` (`/proc/cmdline`);
`nproc` w normalnej powłoce to 3, bo rdzeń 3 jest wyjęty ze schedulera. Silnik
jest tam przypinany przez `taskset -c 3` **całym procesem**, więc na izolowanym
rdzeniu siedzą OBA jego wątki:

- wątek przetwarzania — SCHED_FIFO 50 po `rtActivate`,
- wątek komunikacyjny `commandProcessorLoop` — SCHED_OTHER, bo powstaje
  (`executorsm.cpp:579`) przed `rtActivate`, a `sched_setscheduler(0,…)`
  dotyczy wyłącznie wątku wołającego.

W `W8_Q32` duty wynosi **212 %** slotu (średnia z 5759 slotów; ostatnie 200 →
209,9 %), więc wątek RT jest **bez przerwy runnable** i nigdy nie oddaje rdzenia.
Throttling RT nie ratuje sytuacji: `sched_rt_runtime_us=950000` przy okresie
1 000 000 µs dawałby 5 % okna, ale kolejka RT izolowanego rdzenia pożycza
niewykorzystany budżet z rdzeni 0–2, na których nie ma zadań RT, więc dławienie
faktycznie nie zachodzi.

**Wniosek: przy duty ≥ 100 % wątek komunikacyjny silnika nie jest szeregowany
w ogóle, więc żaden budżet po stronie klienta nie wystarczy.** Komórki
o duty < 100 % (`W8_Q01` 39 %, `W8_Q08` 72 % średnio) dołączają klienta bez
problemu — i dołączyły.

To jest inny defekt niż naprawiony w issue_217 i wykracza poza klienta.
Decyzja o dalszym postępowaniu należy do człowieka; kampania zatrzymana,
parametrów nie ruszano.

## 2026-07-31T20:15:26+02:00 — results_20260730_K6c / ablation / study_6 (W8)

- wynik: sukces
- commit kodu: `1bb2d2ce8bec35cd0ab46d168249b706ccbaf303`
- parametry: rodzina=W8, reps=15, scale=6, f_phi generatora=90 Hz
- budzet slotow per komorka: W8_Q01=5760 slotow@720 Hz; W8_Q08=5760 slotow@720 Hz; W8_Q32=5760 slotow@720 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: W8_Q32
- przebiegow: 120
- dane: `results_20260730_K6c/ablation/study_06_W8`

## 2026-07-31T21:02:36+02:00 — results_20260730_K6c / ablation / study_7 (W9)

- wynik: sukces
- commit kodu: `1bb2d2ce8bec35cd0ab46d168249b706ccbaf303`
- parametry: rodzina=W9, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W9_Q08=960 slotow@120 Hz; W9_Q32=960 slotow@120 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20260730_K6c/ablation/study_07_W9`

## 2026-07-31T22:06:57+02:00 — results_20260730_K6c / krok saturation

- wynik: sukces
- commit kodu: `1bb2d2ce8bec35cd0ab46d168249b706ccbaf303`
- K6c.5 punkt saturacji zmierzony
## 2026-07-31 — Badanie higieniczne `e1e5181`: brak wpływu

`e1e5181` („Poprawka klienta po eksperymencie (#216)") naprawił defekt wykryty
przez zatrzymaną kampanię K6b: `xqry` kończył się przed silnikiem i meldował
przy tym sukces. Kampania K6c jest do tego commita przypięta, więc pytanie
brzmiało, czy naprawa zepsuła cokolwiek, co przedtem działało.

**Werdykt: BRAK WPŁYWU.** Korpus 81 plików RQL — zero różnic w zrzutach planu,
zero zmian statusu kompilacji, zero różnic w licznikach R1/R2 (oba drzewa: 76
skompilowanych, 5 odrzuconych, R1=8, R2=18). Trzy deterministyczne potoki
bajtowo identyczne (33, 116 i 11 artefaktów), `dsp` wyłączony jak zwykle.
Klient: 78 poleceń porównanych, zero niezgodnych, 6 wyłączonych z podaną
przyczyną.

Badanie dostało **trzecią warstwę**, której poprzednie nie miały. Rozkład zmian
był tu odwrotny niż wcześniej: 164 linie w kliencie wobec 7 w silniku. Warstwa
porównująca tylko silnik odpowiadałaby więc na pytanie, którego nikt nie zadaje,
i przeszłaby w ciszy. Warstwa 3 trzyma silnik stały i porównuje dwie wersje
`xqry`; najważniejszą jej pozycją jest `-t`, bo kalibracja K6c czyta z niego
pole `delta` — porównane 70 razy, za każdym razem identycznie.

**Pierwszy przebieg warstwy 3 był nieważny — wina instrumentu.** Wyciągał nazwy
strumieni z `xqry -d` przez podział po białych znakach, a tabela jest rozdzielana
pionowymi kreskami; porównał przez to 66 razy polecenie `-t |`, czyli 66 razy to
samo nic, i zaraportował 66 zgodności. Ten sam tryb porażki co w K5h/K5i, tylko
głośniejszy: instrument nie milczał, lecz liczył puste porównania. Wyniki
odrzucone w całości, badanie powtórzone w komplecie.

Druga wada pierwszego przebiegu: kod zawężał zadeklarowaną regułę „odstępstwem
jest przejście z zera na niezero" do samego kodu wyjścia i zgłaszał jako wpływ
zamierzony komunikat diagnostyczny na ścieżce, która już przedtem zawodziła.
Uzgodnione z regułą i doprecyzowane w predeklaracji tabelą: `rc = 0` przed
poprawką → porównanie ścisłe; `rc != 0` → zmiana kodu albo komunikatu jest
treścią poprawki i jest raportowana osobno.

Stąd reguła, ogólniejsza od obu: **kryterium zapisane słowami i kryterium
zapisane w kodzie muszą dać się zestawić.** Rozjazd między nimi nie zgłasza się
sam — wygląda jak wynik.

Dane: `results_20260731_hygiene/`.
## 2026-07-31 — audyt gałęzi: `experiment/20260731_hygiene` istniało tylko lokalnie

Przy pytaniu o konsolidację gałęzi wyszło, że `experiment/20260731_hygiene`
(`c836a60`, badanie higieniczne `e1e5181`) **nie było ani na origin, ani
w `main`** — istniało wyłącznie na dysku nadzorcy. README kampanii K6c powołuje
się na to badanie jako na uzasadnienie przypięcia do `e1e5181`, więc utrata
dysku odebrałaby kampanii jej własny dowód. Gałąź wypchnięta na origin.

Mechanizm ryzyka: `main` jest gałęzią integracyjną, skończone eksperymenty
wchodzą tam przez PR, a gałąź jest kasowana z origin. `git fetch --prune`
usunął już lokalne referencje do `20260729_hygiene`, `20260730_hygiene`,
`20260728_K18`, `K19`, `K4`, `extend` i `20260729_K5` — te przetrwały, bo
wcześniej weszły do `main`. `20260731_hygiene` do `main` nie weszło.

**Wniosek proceduralny:** gałąź eksperymentu wolno skasować dopiero po
potwierdzeniu, że jej wierzchołek jest przodkiem `main`. Kontrola:
`git merge-base --is-ancestor <branch> origin/main`.

Przy okazji ustalono, dlaczego kampania i badanie higieniczne nie mogą dzielić
gałęzi: `run_ablation_study.sh` robi `git commit --amend` na wierzchołku (R4,
jeden commit kampanii) i broni się wartownikiem `Experiment-Branch: <branch>`
w treści wierzchołkowego commita. Commity higieniczne tego markera nie mają,
więc na wspólnej gałęzi harness odmówiłby startu. Wartownik działa poprawnie —
to argument za osobnymi gałęziami, nie defekt.

## 2026-07-31 — korekta reguły kasowania gałęzi: `merge-base` nie wystarcza przy squashu

Reguła zapisana we wpisie wyżej („gałąź wolno skasować po
`git merge-base --is-ancestor <branch> origin/main`") jest poprawna dla
`rdb-experiment`, ale **zawodzi dla `retractordb`**. Powód: oba repozytoria
scalają inaczej.

| repozytorium | sposób scalenia | test |
|---|---|---|
| `rdb-experiment` | merge commit (PR do `main`) | `git merge-base --is-ancestor` |
| `retractordb` | **squash** (PR do `master`) | patrz niżej |

Przy squashu wierzchołek gałęzi nigdy nie jest przodkiem `master` — łatka wchodzi
pod nowym SHA. Test przodka daje wtedy fałszywe „niescalone" dla gałęzi, które
są wchłonięte w całości.

### Dlaczego `git cherry` też nie wystarcza

Przy sprzątaniu użyto `git cherry origin/master <branch>` (porównanie patch-id).
Zadziałał dla `issue_217-client-unexpected-close`, bo ta gałąź miała JEDEN
commit i squash dał identyczną łatkę. **Zawiódł dla `results_20260728_K4_IMPL`**,
która miała DWA commity (`cformat`, `K4: count optimizer rule applications`):
squash skleił je w jeden commit `7942b78` (PR #211), więc patch-id żadnego
z osobna nie pasował i oba zostały zgłoszone jako nieobecne w `master`.
Gałąź została na tej podstawie błędnie zachowana jako „ryzykowna".

`git cherry` jest więc wiarygodny tylko dla gałęzi JEDNOCOMMITOWYCH.

### Test odporny na squash, niezależnie od liczby commitów

Porównanie **skumulowanej** łatki gałęzi z łatką commita scalającego:

```bash
base=$(git merge-base origin/master BRANCH)
diff <(git diff "$base" BRANCH) <(git diff SQUASH^ SQUASH)
```

Dla `results_20260728_K4_IMPL` obie łatki mają 138 linii i są identyczne
bajtowo — gałąź była w całości wchłonięta przez `7942b78` i została skasowana.

### Stan po sprzątaniu

`retractordb`: wyłącznie `master`. `rdb-experiment`: `main`,
`experiment/20260730_K6`, `experiment/20260731_hygiene`,
`experiment/20260731_hygiene217`. Skasowano 13 gałęzi lokalnych, każdą po
weryfikacji; SHA-e w logu sesji, reflog trzyma je ~90 dni.

## 2026-07-31 — badanie higieniczne `1bb2d2c`: BRAK WPŁYWU, 540 przebiegów Tier B zostaje

240 przebiegów (2 komórki × 2 profile × 2 strony × 30 powtórzeń), zero błędów
klienta, zero niepełnych sond. Werdykt wg kryterium zamrożonego przed pomiarem:

| komórka | Δ | CI95 | margines | werdykt |
|---|---:|---|---:|---|
| `W2_Q32` | −0,0077 | (−0,0107; −0,0049) | ±0,02 | BRAK WPŁYWU |
| `W3_d3` | −0,0126 | (−0,0150; −0,0097) | ±0,02 | BRAK WPŁYWU |

**Efekt jest realny, tylko mały.** Oba CI nie zawierają zera, a profile poszły
w przeciwne strony (STRUCT +0,4 %, ALGSTRUCT −0,35…−0,76 %), więc nie jest to
przesunięcie wspólne skracające się w ilorazie. Zaszedł scenariusz, którego
predeklaracja się obawiała — nierówne dotknięcie profili o różnych zbiorach
roboczych — ale o rząd wielkości poniżej progu istotności kampanii (10 %).

**Skutek, zapisany przed pomiarem:** 540 przebiegów Tier B (W2, W3, W4, W5, W7)
zostaje ważne. Do domierzenia W8 (bez `Q32`) i W9 na `1bb2d2c`.

**Bias do zapamiętania przy zestawianiu rodzin:** na `1bb2d2c` iloraz wychodzi
0,8–1,3 % niżej niż na `e1c13bb`, czyli minimalnie korzystniej dla `ALGSTRUCT`.
Żadna komórka nie może przez to zmienić klasy (próg 10 %), ale różnica do 1,3
punktu procentowego między rodzinami z różnych przypięć może pochodzić
z aparatury.

Dwie rzeczy złapane w trakcie i naprawione przed właściwym pomiarem: pierwsze
uruchomienie biegło na governorze `ondemand` (kampania ustawia `performance`) —
`W2_Q32` STRUCT dawał 3,18 ms zamiast 2,39 ms; oraz uzasadnienie wyboru komórek
przez „rozpięcie częstotliwości slotu" okazało się błędne, bo ekspozycja zależy
od długości luki, nie od częstotliwości. Zestaw zostawiono decyzją człowieka,
słabość zapisana w predeklaracji.

## 2026-08-16 — łuk K26 → K26v2 → K26v3 scalony do `main`; H9 WSPARTA 3/3 w klasie `Q=8`

Trzy kampanie tej samej hipotezy zamknięte i scalone jedna po drugiej, w
kolejności powstania, osobnymi commitami scalającymi — żeby historia pomiarów
została czytelna, a każda kampania miała własny punkt zamknięcia z własnym
werdyktem.

| Kampania | Katalog | Co osiągnęła | Werdykt | Commit scalający |
|---|---|---|---|---|
| K26 | `results_20260809_K26/` | P6 21/21, P7 60/60, P8 9/480 | **brak — `apparatus`** | `f7abb89` |
| K26v2 | `results_20260810_K26v2/` | P6 21/21, P7 60/60, P8 1440/1440 | **BRAK WERDYKTU** | `ce2fbd7` |
| K26v3 | `results_20260814_K26v3/` | P6 21/21, P7 60/60, P8 1440/1440, P9 | **H9 WSPARTA, kod 0** | `d14b0a7` |

Dowód wchłonięcia wykonany przed jakimkolwiek sprzątaniem, dla każdej gałęzi
osobno: `git cherry main <branch>` pusty, `git diff <tip> main -- <katalog>`
pusty, `git merge-base --is-ancestor <branch> main` prawdziwy. Gałęzie
`experiment/20260809_K26`, `experiment/20260810_K26v2` i
`experiment/20260814_K26v3` wolno teraz skasować; zostały zachowane do decyzji.

### Co położyło dwie pierwsze kampanie

**K26 — cykl życia procesu.** Podczas pierwszej rodziny P8 długie połączenie
SSH zamknęło sesję workera po 4/4 warm-upach i 9/480 komórkach; na workerze nie
został ani runner, ani `xretractor`, natomiast hostowy klient i nadzorca wisiały
dalej. Wszystkie 13 `run.rc` miały kod 0, nie było OOM ani `STOP-8`. To nie jest
wynik pomiarowy, tylko defekt aparatury — klasyfikacja `apparatus`, zakaz
wznowienia, nowa wersja.

**K26v2 — procedura decyzyjna nietestowana na prawdziwych danych.** Naprawiła
cykl życia (odłączone sesje `screen`, krótkie SSH) i przeszła **cały** pomiar:
bramki, kalibracja, macierz 1440/1440. Przerwała się dopiero w P9, bo
`verdict.py` po raz pierwszy zobaczył prawdziwe liczby **po** 48 h macierzy i
wywrócił się na metryce zdegenerowanej (redukcja niezdefiniowana przy zerowym
odniesieniu, `0/0`). Werdykt brzmi **BRAK WERDYKTU** i taki zostaje; danych
K26v2 nie wolno łączyć z K26v3.

To jest właściwa lekcja tego łuku i była droga: **bramka aparatury musi objąć
także procedurę decyzyjną, nie tylko pomiar**. Samotest na danych syntetycznych
tego nie łapie.

### Co K26v3 zrobiła inaczej

Dziesięć napraw: D1–D8 z audytu K26v2 plus dwa wymagania własne.

* **N9 — próba generalna procedury decyzyjnej na danych pilota, przed
  związaniem kampanii.** Najważniejsza naprawa: D6, D7 i D8 zostałyby wykryte
  w P4 zamiast po macierzy. Próba miała zęby — pokazała ścieżkę §7.4 (`Q=1`,
  `substrate_bytes=0`) i ścieżkę §7.2 (`instances` 1 vs 2/3).
* **N10 — wznawialność na poziomie bloku i pętla pod `systemd` workera.**
  Komórka jest zrobiona dopiero, gdy `run.rc=0` **i** `summary.tsv` zgadza się
  z przeliczoną sondą; niekompletna jest kasowana w całości. Sprawdzone żywym
  `sysrq-b` w trakcie zapisu: jedna z uszkodzonych komórek miała wszystkie trzy
  pliki, ale `summary.tsv` 0 bajtów — naiwne „plik istnieje" wpuściłoby ją do
  macierzy.

### Przebieg P8 — 1440/1440, bez interwencji z hosta

| Rodzina | Start | Koniec | Czas | `rc` |
|---|---|---|---:|---|
| F9-R2 | 2026-08-14 17:29:52 | 2026-08-15 09:39:25 | 16 h 09 min | 0 |
| F9-R1 | 2026-08-15 09:41:07 | 2026-08-16 01:51:17 | 16 h 10 min | 0 |
| F9-X | 2026-08-16 01:52:58 | 2026-08-16 18:03:23 | 16 h 10 min | 0 |

48 h 34 min zegara, dwa zaplanowane restarty workera między rodzinami — usługa
wstała sama z bootu i podjęła następną rodzinę. Host był przez cały pomiar
zbędny; stan odczytywał bezstanowy `collect_p8_archives.sh`. Zero `STOP-8`,
zero `HALT`, unit skończył `disabled` z `Result=success`.

### Werdykt

`verdict.py` uruchomiony **raz**, na kompletnych wejściach (mechanism 108,
timing 1440, gates 21), kod wyjścia **0**.

| Rodzina | Redukcja / ablacja @`Q=8` | / `FLINK_NATURAL` | Cena czasowa, 95% CI | Rodzina |
|---|---:|---:|---|---|
| F9-R2 | 50,000% | 87,500% | 0,9170 [0,9150; 0,9274] | SUPPORT |
| F9-R1 | 50,000% | 87,497% | 0,9799 [0,9495; 0,9934] | SUPPORT |
| F9-X | 58,333% | 84,374% | 0,7399 [0,7207; 0,7437] | SUPPORT |

Progi zamrożone przed pomiarem: redukcja ≥ 40% wobec ablacji minimalnej **oraz**
wobec `FLINK_NATURAL`; górna granica sparowanego bootstrap 95% CI ilorazu
`DEFAULT/ablacja` ≤ 1,05. Spełnione w każdej rodzinie. **H9 WSPARTA w klasie
`Q=8`, 3/3 rodziny** przy regule 2/3.

### Co zostało potwierdzone, a co nie

Potwierdzone:

* mechanizm automatycznego współdzielenia materializacji **działa i jest
  praktycznie bezkosztowy czasowo** w zbadanej klasie — cena czasowa wyszła
  poniżej 1 we wszystkich trzech rodzinach;
* aparatura utrzymuje reżim czasu rzeczywistego: `lost_records` w całej macierzy
  **0**, najgorszy udział `p99` **34,5%** (F9-R1, `NO_R1_FACTOR`, `Q=32`,
  blok 20). Ogon, który w kalibracji dał dwa przekroczenia na 11 988 slotów,
  w macierzy nie wystąpił ani razu;
* wszystkie 21 bramek `PASS`/`clean`, kontrole negatywne czyste, identyczność
  wyników publicznych zachowana;
* `rate_scale=4` wyprowadzony od zera drugi raz niezależnie (K26v2 miała przy
  tej skali zapas 29,9%, K26v3 — 41,7%). Zgodność wyboru jest wynikiem, nie
  przeniesieniem.

**Nie** potwierdzone i nie do uogólniania:

* **nic o ogólnej szybkości.** „RetractorDB jest szybszy od Flinka", „zawsze
  zużywa mniej pamięci" i „Flink nie potrafi współdzielić" pozostają
  nieuprawnione. Rola Flinka w progu jest bajtowa i strukturalna; czasu
  RetractorDB z czasem JVM nie porównywano;
* **dwa przewidywania punktowe przy `Q=1` były chybione** — F9-R2 dała 100,000%
  wobec predeklarowanych 0,000%, F9-X −0,011% wobec −25,000%. `verdict.py`
  zaraportował je jako uwagi, bo metryka pierwotna jest zamrożona na `Q=8` i te
  punkty do niej nie wchodzą. Werdykt stoi, ale zapis zostaje niewygładzony;
* **K26v3 nie jest niezależną replikacją strony bajtowej.** Korpus i ziarna są
  te same co w K26v2, bo predeklaracja je zamraża, a strona planu jest
  deterministyczna. Świeży jest pomiar czasu;
* **identyczność `DEFAULT` i `FLINK_MANUAL` jest konstrukcyjna** — `MANUAL`
  zbudowano jako odtworzenie węzłów planu `DEFAULT`, więc nigdy nie wolno tego
  nazywać niezależnym potwierdzeniem;
* **motivational validity pozostaje osią ryzyka.** Pytanie „kto pisze to samo
  obliczenie w ośmiu postaciach?" nie zostało rozbrojone — zostało zapisane
  w predeklaracji przed wynikami i tak trzeba je cytować.

### Gdzie leżą dowody

Aparatura, predeklaracje i manifesty trzech kampanii są w `main`. Wejścia
werdyktu K26v3 wchodzą do git (`results_20260814_K26v3/matrix/`), żeby wynik
dał się przeliczyć po skasowaniu gałęzi. Surowe sondy P8 — trzy archiwa, 1440
komórek, 96 MB — zostają poza git zgodnie z polityką z 2026-07-31; audyt
integralności prowadzi `results_20260814_K26v3/K26v3-P8_raw.index.tsv`, kopia
w repozytorium: `artifacts/K26v3/k26v3_archives/` (przeniesione tam
2026-08-16 z katalogu domowego — wpis niżej). Pełny raport kampanii:
`results_20260814_K26v3/WERDYKT.md`. `README.md` kampanii został **nietknięty**
— jest w zamrożonym manifeście i jego zmiana wywróciłaby `freeze_check.sh`.

## 2026-08-16 — higienizacja workera i hosta po zamknięciu łuku H9; reguła „aparatura nie pisze do `~`"

Po wydaniu werdyktu K26v3 worker i host trzymały artefakty czterech kampanii
luzem w katalogach domowych. Porządkowanie przeprowadzone tego samego dnia,
po werdykcie i po scaleniu gałęzi, więc nic z tego nie mogło wpłynąć na wynik.

### Najpierw dowód, potem kasowanie

Kolejność była nienegocjowalna: **żaden katalog nie został skasowany, zanim nie
wykazano, że jego treść istnieje gdzie indziej.** Porównania robione sumą
sum (`find -type f | sort | xargs sha256sum | sha256sum`), nie po nazwach ani
rozmiarach.

Trzy rzeczy okazały się **jedynymi kopiami** i zostały odzyskane z workera
zanim cokolwiek zniknęło:

| Co | Ile | Dlaczego było jedyne |
|---|---|---|
| `k26v3_control/` — `chain.log`, `runner.log`, `started.tsv`, `runner.rc` ×3 rodziny | 10 plików | archiwa P8 zawierają wyłącznie `F9-*/raw/…` i `RUN_COMPLETE`; katalog kontrolny nigdy do nich nie wchodził |
| `k26_p8/` — 9/480 komórek K26 sprzed awarii SSH | 704 pliki, 4,4 MB | K26 unieważniona w P8, archiwum nigdy nie powstało |
| bramki i kalibracja K23v2 | 55 MB | host miał tylko bramki Flinka |

To jest znalezisko, nie formalność: **`chain.log` jest jedynym zapisem osi czasu
P8** i źródłem czasów 16 h 09 / 16 h 10 / 16 h 10, które `research_plan.md`
§14.21 cytuje przy prostowaniu nieprawdziwego „czas zmierzony, nie szacowany".
Gdyby worker został wyczyszczony bez tego kroku, liczba przeżyłaby w dokumencie,
a jej źródło nie.

### Co skasowano na workerze

Po wykazaniu redundancji — archiwa P8 zgadzały się w trzech miejscach naraz
(worker = host = indeks SHA w git), a `k26_*`, `k26v2_*` i `k26v3_*` bramki oraz
kalibracje zgadzały się z hostem co do sumy sum — usunięto 43 pozycje: dane
pomiarowe czterech kampanii oraz cztery klony aparatury z drzewami `build`
(`~/K23`, `~/K26`, `~/K26v2`, `~/K26v3`, po ~1,8 GB każdy). **Zwolniono 8 GiB**,
zajętość spadła z 23 GB do 15 GB.

Usunięto też `k26v3-p8.service` z `/etc/systemd/system/`. Jednostka była już
`inactive`/`disabled` i bez dowiązania w `multi-user.target.wants`, więc po
restarcie i tak by nie wstała; skasowanie zamyka drogę ręcznego
`systemctl start` na zamkniętej kampanii. Kolejna kampania generuje własną
jednostkę przez `install_worker_service.sh --print`.

Kontrola po restarcie: żadnego unitu `k26`, żadnego procesu kampanii, brak
`failed units`, `isolcpus=3` z wiersza poleceń jądra zachowane, 35 °C.
Governor wrócił do `ondemand` — to stan **poprawny dla workera bezczynnego**;
`performance` ustawiał łańcuch P8 po każdym boocie i ustawia go runner następnej
kampanii, nie boot.

### Co zmieniono na hoście

1,9 GB artefaktów zebrane z `~` w podziale na kampanie (`K23v2/`, `K26/`,
`K26v2/`, `K26v3/`) plus `NIEREJESTROWANE/` na `k26v2_explore` — eksplorację
spoza predeklaracji, której nie wolno cytować. Po decyzji z tego samego dnia
katalog wszedł **do repozytorium** jako `artifacts/`.

Wejście do repozytorium wymagało sprowadzenia 1,9 GB do rozmiaru, który git ma
sens wozić. Dwa kroki, oba z dowodem przed skasowaniem czegokolwiek:

* **1,3 GB odpadło jako odtwarzalne.** `k26v3_p9/raw/` i `k26v2_p9/raw/`
  (2 × 659 MB) to rozpakowane archiwa P8. Sprawdzone sumą sum, rodzina po
  rodzinie, sześć porównań, wszystkie zgodne — dopiero potem usunięte. Wejścia
  werdyktu (`*_p9/matrix/`) zostały, bo są małe i to one karmią `verdict.py`.
* **Drzewa katalogów spakowane, 14 sztuk.** Bramki i kalibracje kompresują się
  dwudziestokrotnie (27 MB → 1,3 MB). Każde archiwum przed usunięciem drzewa
  rozpakowano do katalogu tymczasowego i porównano sumą sum; 14/14 zgodnych.

Wynik: **1,9 GB → 260 MB**, z czego 185 MB to archiwa sond P8 obu kampanii,
już skompresowane. Największy pojedynczy plik ma 38 MB, więc limit 100 MB
GitHuba nie jest zagrożony. Całość opisuje `artifacts/README.md`, a spójność
kontroluje `artifacts/MANIFEST.sha256` — 139 pozycji, weryfikuje się w całości.

### Reguły, które to wymusiło

**1. Artefakty badań przechowuje repozytorium, nie maszyna.** Dowód istniejący
wyłącznie w katalogu domowym jednego komputera znika przy zmianie maszyny,
a kampanie kosztują doby pomiaru — K26v3 to 48 h 34 min zegara. Reguła zawęża,
nie uchyla, politykę z 2026-07-31: poza gitem zostaje wyłącznie plik powyżej
limitu 100 MB, jak 155-megabajtowy `raw.tar.gz` rodziny W8 z K6c.

**2. Aparatura nie pisze do katalogu domowego.** Skrypty klasy K26v3 czytają
ścieżki wyłącznie ze zmiennych środowiska, ale ich domyślne wartości to
`$HOME/k26v3_*` — i to one wyprodukowały bałagan po obu stronach. Wykaz
zmiennych oraz sposób poprawienia domyślnych wartości opisuje `README.md`
repozytorium, w sekcji „Artefakty kampanii — gdzie mają mieszkać".

Poprawka **nie została wykonana w `results_20260814_K26v3/`** i nie wolno jej
tam wykonać: te skrypty są w `manifest.sha256`, manifest weryfikuje się dziś
438/438, a zmiana domyślnej ścieżki po fakcie unieważniłaby dowód kampanii,
która wydała werdykt. Domyślne wartości poprawia się w kopii, przy zakładaniu
następnej kampanii, przed wygenerowaniem manifestu.

Uwaga na przyszłość: `freeze_check.sh predeklaracja` zwraca dziś błąd bramki
gałęzi, bo kampania jest w `main`, a nie na `experiment/20260814_K26v3`. To
oczekiwany skutek P10, nie regresja — bramka jest przeznaczona dla kampanii
żywej. Manifest, czyli właściwy dowód niezmienności, przechodzi w całości.

## 2026-09-13 — higiena artefaktów znów 8/8; wyjątki R14 i przepięcie manifestu K26v3

`tests/test_artifacts.sh` dawał 2/8 od kilku kampanii i nikt tego nie widział,
bo test ukrywa szczegóły porażki. Dwie przyczyny, obie w kontrolach liczących
pliki przez `find`, czyli razem z tym, czego w repozytorium nie ma:

* **Kontrola 7 (limit 300 plików).** K24, K24r, K24p i K23v2 przekraczały limit
  wyłącznie ignorowanym scratchem (`work/`, `calib/data/`, `calib/runs/`; do
  8865 plików na dysku). Ale pięć katalogów przekraczało go także w samym git:
  K22v5 (635), K23v2 (303), K26 (434), K26v2 (436), K26v3 (444).
* **Kontrola 8 (indeks obok archiwum).** Jedyne zgłoszenie dotyczyło
  `K23v2_kalibracja_raw.tar.gz` — pliku lokalnego, poza git; w świeżym klonie
  kontrola przechodziła.

### Decyzja: test liczy git, pięć katalogów dostaje sufit

Rozważono skompaktowanie pięciu katalogów. Odrzucone, bo to, co trzyma je
ponad limitem, nie jest surowym wyjściem silnika: w K23v2 i K26* to aparatura
przypięta po ścieżce w `manifest.sha256` (336 plików w każdej K26*), w K22v5 —
kod mierzonych zadań `tasks/` przypięty w `results/variant_sha256.tsv`
i wskazywany 1417 razy w CSV przeglądu. Spakowanie wymagałoby przepisania
zamrożonych zapisów, czego R3 nie dopuszcza.

Obie kontrole biorą teraz listę plików z `git ls-files`, więc wynik nie zależy
od dysku. Pięć katalogów ma w R14 zamkniętą listę wyjątków z sufitem równym
dzisiejszej liczbie plików — katalog nie może urosnąć ani o plik, a nowa
kampania wyjątku nie dostaje. Wersje obalone pokazane w świeżym klonie: bez
wyjątków test zgłasza dokładnie pięć katalogów; plik ponad sufit K23v2,
śledzone archiwum bez indeksu i katalog bez `.git` — każde oblewa; 400
nieśledzonych plików w `K26/work/` nie zmienia wyniku.

Pułapka warta zapisu: pierwsza wersja kontroli 8 oblała bez powodu. Przy
`set -o pipefail` potok `printf | grep -q` zwraca błąd, gdy `grep` kończy po
pierwszym trafieniu i `printf` dostaje SIGPIPE — trafienie wyglądało jak brak.
Stąd `grep -Fxq ... <<<"$tracked"`.

### Przepięcie wpisu `verdict.py` w manifeście K26v3

`freeze_check.sh` w K26v3 nie przechodził kontroli manifestu od `80acea1`
(„Translation”, 2026-09-02), który przetłumaczył komunikaty `verdict.py` na
angielski. Zmiana dotyczy wyłącznie literałów tekstowych: drzewa AST obu wersji
po wyzerowaniu stałych tekstowych są identyczne, a `--selftest` przechodzi.
Tekstu nie cofnięto, bo wyjście angielskie czyta artefakt i recenzent. Wpis
w `manifest.sha256` dostał nowe SHA, a nad nim komentarz z SHA zamrożonym przy
werdykcie (`81bf4be`) i powodem zmiany; `sha256sum --strict --check` pomija
komentarz i przechodzi 438/438. Werdykt kampanii bez zmian.

## 2026-10-02 — G3b: poprawiony most oracle'a shift-matching (retractordb #353)

Zamrożony most `results_20260726_G3/engine_check.py` daje 0/13 na każdym silniku od `5f310515`, w tym na pinie artykułu `40c28dbe`, przy zerowej liczbie rozbieżności wartości. Przyczyny leżą w aparaturze: parser czyta samo `tail=`, choć plan drukuje osobno `origin=` i `tail=`, a oracle zakłada równą ciszę trzech form, czyli regułę `W = W_src` dla `>N` sprzed `fcc5a444`. Werdykt H1 (poprawa dokładności silnika, nie regresja) jest w #353; w Lean rozstrzyga go `causal_shift_matching_declared`: nad źródłami deklarowanymi forma sfaktoryzowana ma ogon krótszy dokładnie o `min(W_hash, L) >= 1`.

Katalogu kampanii nie poprawiano. Nowy `results_20261002_G3b/` importuje z niego `run_case` bez zmian, a podmienia tylko ocenę: cisza `origin + tail` i oczekiwanie każdej formy z modelu K24-C1, sprawdzanego wobec twierdzenia. Wynik: 13/13 na `40c28dbe` i `1695ed8d`, 0/13 na `fcc5a444^` (kontrola dodatnia, wyłącznie cisza; liczby rekordów równe lipcowemu `engine.json`). Kontrola higieny artefaktów: 8/8.

Pin `rdb-experiment` w `rdb-artifact` (`d319e88`) zostaje; nota w `MAP.md` i `MANIFEST.md` odsyła do G3b po SHA.

## 2026-11-03 — R593: powtórka kontrolna K6c i H9 (Q=8) na przypięciu `dfcc42d2` (retractordb #593, wariant C)

Decyzja człowieka 2026-11-03: wyniki `tab:k6-primary` (K6c) i `tab:h9-primary` (K26v3) zostają wynikami kampanii historycznych z ich rewizjami, a na silniku `dfcc42d2`, który ma zostać nowym przypięciem artykułu, biegnie zapowiedziana powtórka kontrolna: cały Tier B K6c (13 komórek, 780 przebiegów) i H9 w rozstrzygającej klasie Q=8 (240 z 1440 przebiegów). Rate obu kampanii zamrożony (`rate.json` K6c, ANEKS-1 K26v3), bez nowej kalibracji. Plany w bieżącej składni po migracji M1/S1/S2 z dowodem (`migrate_corpus.py`, paper-arXiv `08bd80f`). Kryteria zapisane przed pomiarem w `results_20261103_R593_K6c/README.md` i `results_20261103_R593_H9/README.md`.

Przygotowanie na hoście: H9 - dowód korpusu 84/84 + 4/4 na profilach `R593-*`, P6 84/84, bramki bez Flinka czyste, redukcja przy Q=8 równa predykcji (50,000 / 50,000 / 58,333%), `freeze_check.sh preflight` zielony; K6c - nakładka na zamrożony generator (138 planów po migracji, sumy w `migration/migration.tsv`), próba 13/13 komórek z kodem 0, `analyze.py` odtwarza z zamrożonych `runs.csv` werdykt K6c A=0/B=12/C=1. Dwie usterki aparatury, które przerwałyby pomiar na nowym silniku, poprawione w kopiach z dowodem: `calib/gen_calib.py` (skaler rate nie rozpoznawał `TEXTFILE`) i `summarize_run.py` (licznik `r3` w `REWRITE_APPLIED`). Odziedziczone ograniczenie K26v3: historyczny mutant F9-X jest odrzucany błędem składni, nie granicą `#` (opis w README H9).

## 2026-11-03T16:45:26+01:00 — results_20261103_R593_K6c / ablation / study_1 (W2)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W2, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W2_Q01=1440 slotow@180 Hz; W2_Q08=1440 slotow@180 Hz; W2_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 180
- dane: `results_20261103_R593_K6c/ablation/study_01_W2`

## 2026-11-03T17:00:07+01:00 — results_20261103_R593_K6c / ablation / study_2 (W3)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W3, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W3_d1=1440 slotow@180 Hz; W3_d3=3240 slotow@405 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20261103_R593_K6c/ablation/study_02_W3`

## 2026-11-03T17:43:54+01:00 — results_20261103_R593_K6c / ablation / study_3 (W4)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W4, reps=15, scale=1, f_phi generatora=15 Hz
- budzet slotow per komorka: W4_Q08=400 slotow@15 Hz; W4_Q32=400 slotow@15 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20261103_R593_K6c/ablation/study_03_W4`

## 2026-11-03T17:53:00+01:00 — results_20261103_R593_K6c / ablation / study_4 (W5)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W5, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W5_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 60
- dane: `results_20261103_R593_K6c/ablation/study_04_W5`

## 2026-11-03T18:01:56+01:00 — results_20261103_R593_K6c / ablation / study_5 (W7)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W7, reps=15, scale=6, f_phi generatora=90 Hz
- budzet slotow per komorka: W7_Q32=720 slotow@90 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 60
- dane: `results_20261103_R593_K6c/ablation/study_05_W7`

## 2026-11-03T18:43:26+01:00 — results_20261103_R593_K6c / ablation / study_6 (W8)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W8, reps=15, scale=6, f_phi generatora=90 Hz
- budzet slotow per komorka: W8_Q01=5760 slotow@720 Hz; W8_Q08=5760 slotow@720 Hz; W8_Q32=5760 slotow@720 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: W8_Q32
- przebiegow: 120
- dane: `results_20261103_R593_K6c/ablation/study_06_W8`

## 2026-11-03T19:04:20+01:00 — results_20261103_R593_K6c / ablation / study_7 (W9)

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rodzina=W9, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W9_Q08=960 slotow@120 Hz; W9_Q32=960 slotow@120 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20261103_R593_K6c/ablation/study_07_W9`

## 2026-11-03 — R593 K6c: wynik i decyzja o fladze sum artefaktów

`analyze.py` na 780 przebiegach powtórki: A=0, B=12, C=1, regresja `W3_d3` 1.113 - rozkład K6c potwierdzony. Flaga `CAMPAIGN INVALID` wynika z różnych sum artefaktów R1-ON/R1-OFF w siedmiu komórkach z R1; `check_obs_r1.py` pokazuje Obs 7/7 (wartości identyczne, R1-ON o 2 rekordy dłuższy - krótszy ogon od `fcc5a444`). Decyzja człowieka: wynik potwierdzony wg def:observable, z zastrzeżeniem w `results_20261103_R593_K6c/README.md` (sekcja *Stan*). H9 (Q=8) w toku na workerze od 19:53 (`r593-p8.service`, związane przy `43377b5`).

## 2026-11-04 — R593 H9 (Q=8): wynik powtórki, 3/3 potwierdzone

Łańcuch P8 `r593-p8.service` zakończony bez HALT i STOP-8: F9-R2, F9-R1, F9-X po 80/80, każda rodzina ~2 h 48 min, ostatnia 04:22 (oś czasu `artifacts/R593/r593_control/chain.log`). `collect_p8_archives.sh`: `COLLECT_COMPLETE` 240/240, sumy archiwów host = worker. `analyze_r593.py` (kod 0): bramki P6 bez Flinka czyste w trzech rodzinach, redukcja przy Q=8 równa predykcji K26v3 (50,000 / 50,000 / 58,333%), cena [95% CI] F9-R2 0,9212 [0,9176; 0,9245], F9-R1 0,9921 [0,9897; 0,9945], F9-X 0,7510 [0,7303; 0,7526] - wszystkie górne granice poniżej 1,05. Wynik w `results_20261103_R593_H9/R593_H9.md` (README zostaje zamrożone w manifeście); raport odtwarza się bajt w bajt z `artifacts/R593/`. Razem z K6c z 2026-11-03 obie części powtórki #593 wariant C potwierdzają wyniki progowe artykułu na `dfcc42d2`. Surowe `raw.tar.gz` badań K6c przeniesione z workera na hosta (`artifacts/R593/k6c_raw/`, poza git, indeks `raw.sha256` w git).

Decyzja człowieka 2026-11-04 (wariant a): sześć surowych archiwów K6c powtórki R593 (W2, W3, W4, W5, W7, W9; razem ok. 37 MB) wchodzi do repozytorium jako wyjątki w `.gitignore`, jak archiwa K6c z 2026-07-30; W8 (162 MB) zostaje poza git na hoście, z sumą w `artifacts/R593/k6c_raw/raw.sha256`.

## 2026-11-04T10:06:14+01:00 — results_20261104_R593_K18 / rate_r593k18 / study_1

- wynik: sukces
- commit kodu: `dfcc42d2a5fee2efa0b531d682766e4b7b9b73bb`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20261104_R593_K18/rate_r593k18/study_01`

## 2026-11-04 - R593 K18: kotwica bieżącej rewizji na `dfcc42d2` potwierdzona

Ponowny pomiar K18 (#593 krok 6, decyzja człowieka 2026-11-04 wariant a) w `results_20261104_R593_K18/`. exactness/replay: 67 artefaktów, zero różnic; round-trip `a2 == a`, `b2 == b` bez rekordu zastępczego; 360 Hz: 19 999 interwałów, E1 mediana 885,7 µs, p99 1105,6 µs, max 1303,0 µs, queue-emission mediana 937,2 µs, p99 1211,1 µs, p99,9 1291,4 µs, max 1420,3 µs (51,1% budżetu slotu). Plan 360 Hz to `rec205-detect.rql` z drzewa `dfcc42d2`, inny tekst niż w K18, więc liczby czasowe nie są porównaniem tego samego obciążenia. Zmiany aparatury: `verify_probe_binary` wymaga `SIMPLIFY=ON`, gdy binarka go wypisuje (`3660df6`, decyzja człowieka); strażnik buildu nadzorcy nie zna `scripts/buildrdb/research.sh` - obejście ręczną instalacją i `--skip-build` (`25acde4`), strażnik niepoprawiony.

## 2026-11-04 - R593 K22v5: przebiegi semantyczne na `dfcc42d2` - 9/15 PASS, niepotwierdzone

#593 podpunkt 6c w `results_20261104_R593_K22v5/` (kryteria i aparatura przed pomiarem: `07c634c`). Część semantyczna K22v5 (15 komórek, oracle przy zerowej tolerancji, SPAN 2000) na kopii Debug `build/Debug` `dfcc42d2`. Rdzenie po migracji M1+S1+S2 z dowodem (`config/migration.tsv`, M1 i S `MIGRATED` 15/15), rekord 0 mapowany na zamrożony pierwszy indeks K22v5 (decyzja D1 ii), bez `base_must_fail` (D3). Wynik: 9/15 PASS (F1 bez M1, F3 bez M1, M4_F2), 6 FAIL klasy W (base/M1/M2/M3 × F2, M1_F1, M1_F3); `python.csv` i `flink.csv` bajtowo równe K22v5 w 15/15, `rql.csv` równe K22v5 w 9 komórkach PASS. Diagnoza opisowa: każde pole z osobna jest ciągiem odniesienia przesuniętym o stałe k (1 albo 4), ale pola jednego rekordu przesuwają się różnie - wyrównanie złączenia okna z innymi ścieżkami po `5f310515`; writer M1_F1 jawnie paruje okno z `samples2[n + 1]`. Warunek wstępny K22v5 nie zachodzi na `dfcc42d2` z zamrożonymi writerami; zostaje wynikiem historycznym na `dd733e3`. Dalsze kroki czekają na decyzję człowieka.

## 2026-11-05 - jądro realtime dla Raspberry Pi jest już na Ubuntu 26.04 (zmiana oceny z 2026-07-15)

Wpis z 2026-07-15 (dzień 0, *Ślepa uliczka 2*) odrzucił Ubuntu 26.04, bo `pro enable realtime-kernel --variant=raspi` nie miał wtedy wariantu dla tego wydania. Ten wpis zostaje bez zmian; poniżej stan z 2026-11-05, sprawdzony w archiwum pakietów i w dokumentacji Canonical, bez instalacji na workerze.

Archiwum 26.04 (Resolute Raccoon) ma pakiet `linux-raspi-realtime` w wersji `7.0.0-1020.20` (arm64, sekcja `main`, źródło `linux-meta-raspi`; zależy od `linux-image-raspi-realtime` i `linux-headers-raspi-realtime`, zaleca `linux-tools-7.0.0-1020-raspi-realtime`). Tabela wydań Real-time Ubuntu podaje dla 26.04 LTS jądro 7.0 w wariantach `generic` i `raspi`, dla 24.04 LTS jądro 6.8 w tych samych wariantach (24.04 HWE: 7.0 tylko `generic`). Instalacja według dokumentacji: `sudo apt install linux-raspi-realtime`; wariant `generic` na Raspberry Pi nadal jest odradzany. Według opisu Canonical od 26.04 jądro realtime jest dostępne bez Ubuntu Pro, bo PREEMPT_RT jest w jądrze głównym; strona instalacji nie mówi tego wprost.

Niesprawdzone: czy `7.0.0-*-raspi-realtime` uruchamia się na Pi 400 (BCM2711, ta sama rodzina co Pi 4, na której działa wariant 24.04) i czy daje `/sys/kernel/realtime = 1`. Dokumentacja nie wymienia modeli.

Skutek dla badań: worker zostaje na Ubuntu 24.04 z jądrem `6.8.0-2049-raspi-realtime` (rekomendacja: do zakończenia serii pomiarów #603, R376-R603D, żeby kampanie zostały porównywalne). Propozycja bez decyzji: pilot na drugiej karcie SD - obraz obecnej karty na hosta, klon i przebieg A/A (wpływ samej karty), potem 26.04 z `linux-raspi-realtime` i tymi samymi binarkami. Pytanie pilota: czy jądro 7.0 zmienia mechanizm z R603 (unieważnienie TLB całego ASID przy dużym `munmap`); Cortex-A72 nie ma sprzętowego TLBI range, więc zmienić się może tylko próg i obsługa zwalniania stron, nie sam brak instrukcji.

Źródła: https://packages.ubuntu.com/resolute/linux-raspi-realtime, https://ubuntu.com/real-time/docs/reference/releases/, https://ubuntu.com/real-time/docs/how-to/enable-real-time-ubuntu/

## 2026-11-07T21:14:14+01:00 — results_20261107_R593_K18b / rate_r593k18b / study_1

- wynik: sukces
- commit kodu: `e389edd3596e4b83b6f3f4a9e238905a91c667b4`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20261107_R593_K18b/rate_r593k18b/study_01`

## 2026-11-07 - R593 K18b: kotwica bieżącej rewizji na `e389edd3` potwierdzona

Powtórzenie R593 K18 na pinie silnika artefaktu `e389edd3` (#593 krok 8, decyzja człowieka 2026-11-07 wariant b) w `results_20261107_R593_K18b/`, gałąź `experiment/20261107_R593b`. exactness/replay: 67 artefaktów, zero różnic, artefakty bez `.meta` bajt w bajt równe R593 K18 na `dfcc42d2`; round-trip `a2 == a`, `b2 == b` bez rekordu zastępczego (a2=19 996, b2=19 997); 360 Hz: 19 999 interwałów, E1 mediana 916,4 µs, p99 1115,7 µs, max 1284,8 µs, queue-emission mediana 970,8 µs, p99 1215,0 µs, p99,9 1276,5 µs, max 1426,1 µs (51,3% budżetu slotu), wake_lag max 69,6 µs. Plan 360 Hz ten sam tekst co w R593 K18; jeden przebieg, więc różnic wobec R593 K18 (mediany +3-4%, maksima w granicach ±1,5%) nie przypisuję silnikowi. Odstępstwa: pierwsze podejście `run.sh` padło na brakującym katalogu `exactness/` (kopia aparatury bez `exactness/README.md`, dodane `8e749a8`, drugie podejście od zera); strażnik buildu nadzorcy nadal nie zna `scripts/buildrdb/research.sh` - build ręczny i `--skip-build`. Kontrola zgodności korpusu na tym silniku i drzewo `current/` (224 kopie w bieżącej składni) - `current/README.md`.

## 2026-11-11T12:23:28+01:00 — results_20261111_R618_K18c / rate_r618k18c / study_1

- wynik: sukces
- commit kodu: `16c516f9eb76c473d5ff8510a2a812b8c23a893d`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20261111_R618_K18c/rate_r618k18c/study_01`

## 2026-11-11 - R618 K18c: kotwica bieżącej rewizji na R = `16c516f9` potwierdzona

Powtórzenie R593 K18b na rewizji silnika R = `16c516f9` (#618 droga (b), etap 3, decyzja człowieka 2026-11-11 D2) w `results_20261111_R618_K18c/`, gałąź `experiment/20261111_R618`, protokół K18b bez zmian (plany exactness bajtowo równe K18b, dowód migracji na R bajtowo równy `migration.tsv` K18b, plan 360 Hz `8c03d005…` ten sam). exactness/replay: 67 artefaktów, zero różnic, artefakty bez `.meta` i `configuration.sha256` bajt w bajt równe R593 K18b na `e389edd3`; round-trip `a2 == a`, `b2 == b` bez rekordu zastępczego (a2=19 996, b2=19 997); 360 Hz: 19 999 interwałów, E1 mediana 851,6 µs, p99 1064,8 µs, max 1225,9 µs (44,1% budżetu slotu), queue-emission mediana 906,6 µs, p99 1168,8 µs, p99,9 1229,4 µs, max 1351,5 µs (48,7% budżetu slotu), wake_lag mediana 22,3 µs, max 106,0 µs. Jeden przebieg; różnic wobec R593 K18b (kwantyle E1 i queue-emission niższe o 3,7-7,1%, max wake_lag wyższy) nie przypisuję silnikowi - delta #617 to rachunek kompilatora. Odstępstwa: tylko znany strażnik buildu nadzorcy (build ręczny, `--skip-build`). Bez odpytywania workera w trakcie pomiaru.

## 2026-11-18 - K26v3: angielskie streszczenie dla recenzenta

Dodano `results_20260814_K26v3/SUMMARY_EN.md`: angielskie streszczenie `PREDEKLARACJA.md` i `WERDYKT.md` (klasa rozstrzygająca `Q=8`, progi, tabela werdyktu, granice twierdzenia, mapa plików, nazwy `F9_R2` w plikach wobec `F9-R2` w artykule). Plik leży poza `manifest.sha256` i nie czyta go żadna bramka; wiążące pozostają polskie oryginały. Prostuje też nieaktualną linię stanu w `README.md:10-11` („P6 nie rozpoczęte”, „nie wykonano pomiaru kosztowego”), której nie poprawiono w miejscu, bo `README.md` i `PREDEKLARACJA.md` są w zamrożonym manifeście sprawdzanym przez `freeze_check.sh`. Żadne dane ani aparatura kampanii się nie zmieniają; `sha256sum --check manifest.sha256` przechodzi.

## 2026-11-21 - R631: kontrola zgodności korpusu na R = `758be53b` - kryteria 1-3 potwierdzone

Kampania potwierdzająca przesunięcie pinu silnika artefaktu `16c516f9` -> R = `758be53b` (retractordb #632 etap 1, dowody złożenia planu z #630) w `results_20261121_R631/`, predeklaracja `6351fc1`. Iteracja 1 (`ZGODNY`, 0 rozbieżności) nieliczona: binarka odniesienia `run/bin/16c516f9…` ma wbudowaną rewizję `e389edd3`; iteracja 2 (`e50c041`) z czystą binarką `16c516f9` z R618 (`955fdc71…`): `WYNIK: ZGODNY`, kod 0, 0 rozbieżności w siedmiu grupach - plans 709 (673 zgodne, 36 odrzucane przez oba, 0 przyjętych dopiero teraz), kopie `current/` 170 + 54 modulo M1, runs 67/67, artifacts 48/48, g3 13/13, K24e i K24f oba ziarna bajt w bajt, `fig:qrs` 3/3 kanały z pikami MLII `x=122,365`. #626 i `ce2c65eb` nie zmieniają niczego w korpusie. Kryteria 4-6 (przykłady ON/OFF, tryb dowodowy, `doc_drift`) i kotwica K18d jeszcze nie biegły. Pozycja otwarta poza kampanią: pochodzenie binarki `paper-arXiv/measurment-tool/run/bin/16c516f9…` (`trend.py`).

## 2026-11-21 - R631: przykłady ON/OFF na R = `758be53b` - kryterium 4 potwierdzone

`results_20261121_R631/examples/`: binarki all-on `9d5950c6…` i all-off `573cd48b…` (dopisana przed przebiegiem, `07bdccc`), narzędzie R618 `tools/examples_census.sh` bez zmian. 27/27 programów z `examples/` kompiluje się w obu trybach (`-c -m -q`, `-c -q`) z kodem 0 i pustym stderr, stdout ON/OFF bajtowo identyczny dla 27/27; trzy kontrole pozytywne z #612 dają różne listingi ON/OFF. Wszystkie 120 zrzutów bajtowo równe R618 na `16c516f9`. Zostają kryteria 5-6 (tryb dowodowy, `doc_drift`) i kotwica K18d.

## 2026-11-21 - R631: tryb dowodowy na R = `758be53b` - kryterium 5 potwierdzone

Świeży katalog z `rdb-artifact/bin/checkout.sh` z pinem silnika R (jedyna zmiana kopii skryptu: `ENGINE_SNAPSHOT`), nowy `.lake`: `render.sh` -> `DOWODY: OK` bez ostrzeżeń, 9 rozdziałów tekstowych (z `startup-boundaries`, `plan-composition`, `plan-values`); `proof_manifest.tsv` 151 twierdzeń, 86 TEST, 65 poza zakresem, 0 niepokrytych; `proof_drift` i `ut_proofOracle` (54/54) zielone, wszystkie 52 testy wskazane przez manifest zaliczone. Pierwsze wywołanie ctest bez zbudowanej binarki testu (`Not Run`) - powtórzone po budowie celu `test_proofOracle`. Zostaje kryterium 6 (`doc_drift`) i kotwica K18d.

## 2026-11-21 - R631 POTWIERDZONY na R = `758be53b`: kryterium 6 (dokumentacja) zielone

`doc_drift_scalar_functions` i `proof_drift` w katalogu trybu dowodowego, przekonfigurowanym na `RDB_DOCS_EN` = `documentation-rdb` na pinie `00e5717` (domyślna ścieżka wskazywała żywy klon, nowszy o 1 commit): `ZGODNY: 21 funkcji, 2 dokumentacji`; 151 twierdzeń, 86 dotyczących silnika, 86 z testem, pokrycie 100%. Pin dokumentacji w artefakcie zostaje. Tym samym wszystkie sześć kryteriów R631 zachodzi: produkty artykułu przenoszą się z `16c516f9` na `758be53b` bez różnic. Zostaje kotwica czasowa K18d na pi400 (osobny katalog i werdykt).

## 2026-11-22T08:36:31+01:00 — results_20261122_R631_K18d / rate_r631k18d / study_1

- wynik: sukces
- commit kodu: `758be53b3b8339d176dc678f9a75a259b8926925`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20261122_R631_K18d/rate_r631k18d/study_01`

## 2026-11-22 - R631 K18d: kotwica bieżącej rewizji na R = `758be53b` potwierdzona

Powtórzenie R618 K18c na rewizji silnika R = `758be53b` (#632 etap 1, decyzja człowieka 2026-11-21: kotwica 360 Hz mierzona na nowo, wariant a) w `results_20261122_R631_K18d/`, gałąź `experiment/20261122_R631` (założona za zgodą człowieka 2026-11-22), protokół K18c bez zmian (plany exactness bajtowo równe K18c, dowód migracji na R bajtowo równy `migration.tsv` K18c, plan 360 Hz `8c03d005…` ten sam). exactness/replay: 67 artefaktów, zero różnic, lista artefaktów, artefakty bez `.meta` i `configuration.sha256` bajt w bajt równe R618 K18c na `16c516f9`; round-trip `a2 == a`, `b2 == b` bez rekordu zastępczego (a2=19 996, b2=19 997); 360 Hz: 19 999 interwałów, E1 mediana 870,6 µs, p99 1075,7 µs, max 1257,0 µs (45,3% budżetu slotu), queue-emission mediana 925,6 µs, p99 1177,7 µs, p99,9 1240,5 µs, max 1372,4 µs (49,4% budżetu slotu), wake_lag mediana 22,7 µs, max 73,6 µs. Jeden przebieg; kwantyle E1 i queue-emission leżą między R618 K18c (+0,8-2,5%) a R593 K18b (-2,2-5,0%), różnic nie przypisuję silnikowi - delta #626 i `ce2c65eb` to rachunek kompilatora. Odstępstwa: znany strażnik buildu nadzorcy (build ręczny, `--skip-build`) oraz pierwsze uruchomienie nadzorcy zatrzymane na wstępnym preflighcie przez nieśledzone kopie `exactness/` w klonie workera (porównane bajtowo z commitem, usunięte; pomiaru nie powtarzano). Bez odpytywania workera w trakcie pomiaru. Tym samym etap 1 #632 jest zakończony: R631 i R631 K18d potwierdzone.

## 2026-11-24 - R648: kontrola zgodności korpusu i przykłady ON/OFF na R = `7e5659f4` - kryteria 1-4 potwierdzone

Kampania potwierdzająca przesunięcie pinu silnika artefaktu `758be53b` -> R = `7e5659f4` (retractordb #649 etap 1, krok A5 z #634: warstwa A dowodów i poprawki zakresu arytmetyki #635, #636, #637, #640, #644, #647) w `results_20261124_R648/`, predeklaracja `75e8078`. Odniesienie: czysta binarka `758be53b` z R631 (`9d5950c6…`). Kontrola zgodności: `WYNIK: ZGODNY`, kod 0, 0 rozbieżności w siedmiu grupach - plans 712 (676 zgodnych, 36 odrzucanych przez oba, 0 przyjętych dopiero teraz; +3 plany K18d z pinu korpusu `b3ca436`), kopie `current/` 170 + 54 modulo M1, runs 67/67, artifacts 48/48, g3 13/13, K24e i K24f oba ziarna bajt w bajt, `fig:qrs` 3/3 kanały z pikami MLII `x=122,365`. Przykłady: 27/27 programów ON/OFF bajtowo identycznych w obu trybach, 3 kontrole pozytywne różne, wszystkie 120 zrzutów równe R631. Poprawki nie zmieniają niczego w korpusie. Kryteria 5-6 (tryb dowodowy, `doc_drift`) i kotwica K18e jeszcze nie biegły.

## 2026-11-24 - R648 POTWIERDZONY na R = `7e5659f4`: kryteria 5-6 (tryb dowodowy, dokumentacja) zielone

Świeży katalog z `rdb-artifact/bin/checkout.sh` (`c0647ff`) z jedyną zmianą `ENGINE_SNAPSHOT=7e5659f4`, nowy `.lake` (Lean `v4.33.0`, Mathlib `db584cd6`, Verso `3bdedf29`): `./render.sh` -> `AKSJOMATY: OK` (307 stałych-twierdzeń `Profs.*`) i `DOWODY: OK`, 0 ostrzeżeń, 10 rozdziałów tekstowych z nowym `engine-rules`. Manifest: 233 twierdzenia, 118 TEST, 115 poza zakresem, 0 niepokrytych; 70 testów `ProofOracle` wskazanych przez wiersze TEST, wszystkie zaliczone. `ctest -R 'doc_drift_scalar_functions|proof_drift|ut_proofOracle' -LE valgrind` po zbudowaniu `test_proofOracle`: 4/4 zielone, `ut_proofOracle` 72/72 (na `758be53b`: 54). `doc_drift_scalar_functions` przeciw `documentation-rdb` `00e5717`: `ZGODNY: 21 funkcji, 2 dokumentacji`; pin dokumentacji w artefakcie zostaje. Tym samym wszystkie sześć kryteriów R648 zachodzi: produkty artykułu przenoszą się z `758be53b` na `7e5659f4` bez różnic. Zostaje kotwica czasowa K18e na pi400 (osobny katalog i werdykt).

## 2026-11-24T09:05:07+01:00 — results_20261124_R648_K18e / rate_r648k18e / study_1

- wynik: sukces
- commit kodu: `7e5659f4c070b39f1c1a711217fb98548ca60cf4`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20261124_R648_K18e/rate_r648k18e/study_01`

## 2026-11-24 - R648 K18e: kotwica bieżącej rewizji na R = `7e5659f4` potwierdzona

Powtórzenie R631 K18d na rewizji silnika R = `7e5659f4` (#649 etap 1, decyzja człowieka D2 z 2026-11-23: kotwica 360 Hz mierzona na nowo) w `results_20261124_R648_K18e/`, gałąź `experiment/20261124_R648` (założona za zgodą człowieka 2026-11-24), protokół K18d bez zmian (plany exactness bajtowo równe K18d, dowód migracji na R bajtowo równy `migration.tsv` K18d, plan 360 Hz `8c03d005…` ten sam). exactness/replay: 67 artefaktów, zero różnic, `replay_artifacts.txt`, listy sum obu przebiegów i `configuration.sha256` bajt w bajt równe R631 K18d na `758be53b`; round-trip `a2 == a`, `b2 == b` bez rekordu zastępczego (a2=19 996, b2=19 997); 360 Hz: 19 999 interwałów, E1 mediana 864,4 µs, p99 1075,9 µs, max 1200,3 µs (43,2% budżetu slotu), queue-emission mediana 919,6 µs, p99 1182,9 µs, p99,9 1243,5 µs, max 1363,7 µs (49,1% budżetu slotu), wake_lag mediana 22,7 µs, max 122,9 µs (najwyższe w serii, ten sam interwał co max queue-emission). Jeden przebieg; kwantyle E1 i queue-emission w granicach -0,7% do +0,4% wobec R631 K18d, poza max E1 (-4,5%); różnic nie przypisuję silnikowi, choć #640 zmienił oś czasu i termin slotu. Odstępstwa jak w R631 K18d: znany strażnik buildu nadzorcy (build ręczny, `--skip-build`) oraz pierwsze uruchomienie nadzorcy zatrzymane na wstępnym preflighcie przez nieśledzone kopie `exactness/` w klonie workera (porównane sumami z commitem, usunięte; pomiaru nie powtarzano). Bez odpytywania workera w trakcie pomiaru. Tym samym etap 1 #649 jest zakończony: R648 i R648 K18e potwierdzone.

## 2026-11-28 - R651: kontrola zgodności korpusu i przykłady ON/OFF na R = `a11f1a1d` - kryteria 1-4 potwierdzone

Kampania potwierdzająca przesunięcie pinu silnika artefaktu `7e5659f4` -> R = `a11f1a1d` (retractordb #651 etap 1: dowód Θ i ~Θ nad każdym wejściem przyjętym przez kompilator, Lean v4.36.0) w `results_20261128_R651/`, predeklaracja `b25bd69`. Odniesienie: czysta binarka `7e5659f4` z R648 (`beab7385…`). Kontrola zgodności: `WYNIK: ZGODNY`, kod 0, 0 rozbieżności w siedmiu grupach - plans 715 (679 zgodnych, 36 odrzucanych przez oba, 0 przyjętych dopiero teraz; +3 plany K18e z pinu korpusu `0517298`), kopie `current/` 170 + 54 modulo M1, runs 67/67, artifacts 48/48, g3 13/13, K24e i K24f oba ziarna bajt w bajt, `fig:qrs` 3/3 kanały z pikami MLII `x=122,365`. Przykłady: 27/27 programów ON/OFF bajtowo identycznych w obu trybach, 3 kontrole pozytywne różne, wszystkie 120 zrzutów równe R648. Delta nie zmienia niczego w korpusie. Kryteria 5-6 (tryb dowodowy, `doc_drift`) jeszcze nie biegły; kotwica K18e przeniesiona bez pomiaru (D2).

## 2026-11-28 - R651 POTWIERDZONY na R = `a11f1a1d`: kryteria 5-6 (tryb dowodowy na Lean v4.36.0, dokumentacja) zielone

Świeży katalog z `rdb-artifact/bin/checkout.sh` (`5655500`) z jedyną zmianą `ENGINE_SNAPSHOT=a11f1a1d`, nowy `.lake` (Lean `v4.36.0`, Mathlib `fc4f59e5`, Verso `6674cf83`): `./render.sh` -> `AKSJOMATY: OK` (316 stałych-twierdzeń `Profs.*`) i `DOWODY: OK`, 0 ostrzeżeń, 10 rozdziałów tekstowych. Manifest: 242 twierdzenia, 126 TEST, 116 poza zakresem, 0 niepokrytych; 73 testy `ProofOracle` wskazane przez wiersze TEST, wszystkie zaliczone; `ut_proofOracle` 75/75 (na `7e5659f4`: 72). `doc_drift_scalar_functions` i `proof_drift` przeciw `documentation-rdb` `e433a8d` (poprawka akapitu o rozplocie, D3): `ZGODNY: 21 funkcji, 2 dokumentacji`, 242 / 126 / 126 `ZGODNY`; `e433a8d` będzie pinem dokumentacji artefaktu. Wszystkie sześć kryteriów R651 zachodzi: produkty artykułu przenoszą się z `7e5659f4` na `a11f1a1d` bez różnic. Kotwica K18e przeniesiona bez pomiaru (D2: kod mierzony przez kotwicę bez zmian w delcie).

## 2026-12-13 - K26v3: sprostowanie opisu pojedynczych przekroczeń slotu (retractordb #678, P0.2)

Wpis K26v3 powyżej oraz `results_20260814_K26v3/WERDYKT.md` stwierdzały, że ogon z kalibracji „w macierzy nie wystąpił ani razu”. To nieprawda, co wykryła wewnętrzna recenzja artykułu z 2026-12-12. Skrypt artefaktu `bin/check_k26v3_slots.py` (`rdb-artifact` `fd900ac`) na trzech niezmienionych archiwach P8 (SHA-256 zgodne z indeksem, mediana i `p99` 1 440/1 440 zgodne z `matrix/timing.tsv`) daje na 7 198 560 slotach: 264 pomiary `compute_ns` powyżej najkrótszego slotu rodziny, czyli miarą kalibracji (`calib/analyze_calib.py`), w 241 przebiegach, oraz 184 powyżej najdłuższego, czyli przekroczenia pewne, w 173 przebiegach (25 przy `Q=8` w 24 przebiegach, maks. 987,103 ms, F9-R1 `NO_R1_FACTOR` `Q=32` blok 20; profile 41/58/42/43). Lista 184 wierszy jest bajt w bajt równa liście recenzji. Kryterium STOP-8 (`lost_records` 0, maks. udział `p99` 34,545%) jest spełnione wszędzie, więc werdykt H9 stoi. Przyczyna opóźnień nie została ustalona. Datowane sprostowanie dopisano na końcu `WERDYKT.md` (z odsyłaczem w *Jakość pomiaru*), poprawiono wiersz macierzy w `SUMMARY_EN.md`. Wpisu K26v3 powyżej nie zmieniono. Archiwa, `manifest.sha256` (438/438 zgodnych), `PREDEKLARACJA.md` i `verdict.py` bez zmian.

## 2026-12-18 - H9 przy Q=8: nierówne podziały monitorów, analiza post hoc liczników zapisu

Metryka zgłoszenia z 2026-12-18 obniżyła ocenę metody, bo kampania K26v3 rozdzielała Q monitorów po równo między postacie zapytania i nie pokazywała, czy redukcja zapisu zależy od podziału. Decyzja człowieka (2026-12-18): sprawdzić to licznikami, bez pomiaru czasu. Katalog `results_20261218_H9_uneven/`: plany Q=8 z generatora H9 ze zmienionym wyłącznie przypisaniem monitorów (F9-R2 i F9-R1: 6+2, 7+1; F9-X: 3+3+1+1, 5+1+1+1), komórka P6 w czterech profilach przypiętych paczek `806a2cce`, redukcja funkcjami `verdict.py` H9. Kontrola: podziały równe odtwarzają wiersze Q=8 `results_20260814_K26v3/matrix/mechanism.tsv` co do bajtu. Wynik: redukcja względem ablacji minimalnej zależy od podziału w F9-R2 (7+1: 0,0%, poniżej progu 40%) i F9-X (5+1+1+1: 44,4%), a w F9-R1 nie (50,0%), bo jej ablacja zapisuje substrat także dla postaci pojedynczej. Liczba scaleń sum strumieni nie zależy od podziału. Przewidywanie zapisane przed przebiegiem („około 0% przy 7+1”) sprawdziło się tylko w F9-R2. Werdykty K26v3 i R593 bez zmian; to analiza poza predeklaracją.

## 2026-12-28 - H9: ile ceny czasowej pochodzi z zapisu `.meta` strumieni w pamięci, pomiar orientacyjny na x86-64

Do wydania 0.1.17 silnik przy każdym rekordzie strumienia w pamięci otwierał, dopisywał i zamykał plik z jego indeksem `NULL`. Substraty H9 są w pamięci, więc K26v3 i R593 mierzyły także ten zapis. Od 0.1.18 indeks istnieje tylko w pamięci (retractordb #711), a ten silnik wejdzie do artefaktu (retractordb #735). Katalog `results_20261228_H9_meta_index/`: silnik `9732a1c769f3e3c559930411af033ddc638df623` w czterech profilach H9, z indeksem w pliku i w pamięci; x86-64 pod WSL2, bez predeklaracji. Cena mediany `DEFAULT`/ablacja przy Q=8 w trybie szybkim (F9-R2, F9-R1, F9-X): 0,917 / 0,998 / 0,739 z plikiem i 0,981 / 0,994 / 0,948 bez pliku. Przy Q=1 cena F9-R1 spada z 1,716 do 1,034, a F9-X z 1,576 do 1,049. Większość zysku czasu i większość straty przy małym Q pochodziła więc z zapisu `.meta`, a nie z obliczeń. Liczniki `LOGICAL` i `WORK` w 84 komórkach P6 są równe archiwum R593 bajt w bajt, więc redukcje zapisu zostają. Wariant z plikiem daje na x86-64 ceny bliskie K26v3 z pi400, co czyni z trybu szybkiego użyteczną sondę przed kampanią. Werdykty K26v3 i R593 bez zmian: dotyczą silnika, który mierzyły. Czasy H9, K6c i 360 Hz wymagają na 0.1.18 powtórki na pi400 z kryteriami zapisanymi przed pomiarem.

## 2026-12-29T14:53:07+01:00 — results_20261229_R735_K18f / rate_r735k18f / study_1

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rate_hz=360, clients=1, samples=20000, sink=null
- dane: `results_20261229_R735_K18f/rate_r735k18f/study_01`

## 2026-12-29 - R735 K18f: kotwica 360 Hz na silniku 0.1.18 (`6d2fabdd`) potwierdzona

Powtórzenie R648 K18e na kandydacie wydania 0.1.18, `6d2fabdd43894f4a67e7e42e660a912016586b82` (retractordb #735), w `results_20261229_R735_K18f/`, gałąź `experiment/20261229_R735`, kryteria zapisane przed pomiarem. exactness/replay: 67 plików, zero różnic, listy sum bajt w bajt równe R648 K18e; round-trip `a2 == a`, `b2 == b` bez rekordu zastępczego (a2=19 996, b2=19 997). 360 Hz: 19 999 interwałów bez dziury, E1 mediana 265,9 µs, p99 424,7 µs, max 524,0 µs (18,9% budżetu slotu), queue-emission mediana 313,8 µs, p99 531,6 µs, p99,9 595,7 µs, max 686,8 µs (24,7%), wake_lag mediana 21,6 µs, max 68,7 µs. Mediana E1 jest o 69% niższa niż w R648 K18e. To jeden przebieg na każdej rewizji, więc różnicy nie przypisuję silnikowi. Bez powtórzeń i odstępstw; w trakcie pomiaru nikt nie odpytywał workera. Następny krok kampanii #735: K6c.

## 2026-12-29T15:36:49+01:00 — results_20261229_R735_K6c / krok calibrate

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- K6c.0 kalibracja: przebiegow=240, rate per rodzina: W2=s12, W3=s24, W4=s1, W5=s12, W7=s12, W8=zrodlo, W9=s12; slotow per komorka (slot z silnika): W2_Q01=1440, W2_Q08=1440, W2_Q32=1440, W3_d1=2880, W3_d3=6000, W4_Q08=400, W4_Q32=400, W5_Q32=1440, W7_Q32=1440, W8_Q01=5760, W8_Q08=5760, W8_Q32=5760, W9_Q08=960, W9_Q32=960; komorki wykluczone: brak

## 2026-12-29T15:40:22+01:00 — results_20261229_R735_K6c / krok tier-a

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- K6c.3 Tier A: 3450 kompilacji, scale=6, reps=15

## 2026-12-29T16:01:55+01:00 — results_20261229_R735_K6c / ablation / study_1 (W2)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W2, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W2_Q01=1440 slotow@180 Hz; W2_Q08=1440 slotow@180 Hz; W2_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 180
- dane: `results_20261229_R735_K6c/ablation/study_01_W2`

## 2026-12-29T16:15:19+01:00 — results_20261229_R735_K6c / ablation / study_2 (W3)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W3, reps=15, scale=24, f_phi generatora=360 Hz
- budzet slotow per komorka: W3_d1=2880 slotow@360 Hz; W3_d3=6000 slotow@810 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20261229_R735_K6c/ablation/study_02_W3`

## 2026-12-29T16:58:42+01:00 — results_20261229_R735_K6c / ablation / study_3 (W4)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W4, reps=15, scale=1, f_phi generatora=15 Hz
- budzet slotow per komorka: W4_Q08=400 slotow@15 Hz; W4_Q32=400 slotow@15 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20261229_R735_K6c/ablation/study_03_W4`

## 2026-12-29T17:07:22+01:00 — results_20261229_R735_K6c / ablation / study_4 (W5)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W5, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W5_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 60
- dane: `results_20261229_R735_K6c/ablation/study_04_W5`

## 2026-12-29T17:15:59+01:00 — results_20261229_R735_K6c / ablation / study_5 (W7)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W7, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W7_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 60
- dane: `results_20261229_R735_K6c/ablation/study_05_W7`

## 2026-12-29T17:56:56+01:00 — results_20261229_R735_K6c / ablation / study_6 (W8)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W8, reps=15, scale=6, f_phi generatora=90 Hz
- budzet slotow per komorka: W8_Q01=5760 slotow@720 Hz; W8_Q08=5760 slotow@720 Hz; W8_Q32=5760 slotow@720 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: W8_Q32
- przebiegow: 120
- dane: `results_20261229_R735_K6c/ablation/study_06_W8`

## 2026-12-29T18:16:27+01:00 — results_20261229_R735_K6c / ablation / study_7 (W9)

- wynik: sukces
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- parametry: rodzina=W9, reps=15, scale=12, f_phi generatora=180 Hz
- budzet slotow per komorka: W9_Q08=960 slotow@120 Hz; W9_Q32=960 slotow@120 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak
- przebiegow: 120
- dane: `results_20261229_R735_K6c/ablation/study_07_W9`

## 2026-12-29 - R735 K6c: na silniku 0.1.18 (`6d2fabdd`) A=0, B=13, C=0, regresja `W3_d3` zniknęła

Pełna powtórka K6c na kandydacie wydania 0.1.18, `6d2fabdd43894f4a67e7e42e660a912016586b82` (retractordb #735), w `results_20261229_R735_K6c/`, gałąź `experiment/20261229_R735`, kryteria zapisane przed pomiarem. Nowa kalibracja, Tier A (3450 kompilacji) i Tier B (13 komórek, 780 przebiegów). Kampania ważna: żaden z sześciu warunków unieważniających nie zaszedł, kontrole `W5_Q32` 1,001 i `W7_Q32` 0,994. Wszystkie komórki są neutralne, ilorazy od 0,980 do 1,046. `W3_d3`, regresja w K6c (1,103) i R593 (1,113), ma 1,006 (W3 i W7 biegły w tempie dwukrotnie wyższym niż wtedy, według nowej kalibracji); `W9_Q08`, najbliższa progu poprawy w K6c (0,913), ma 0,980. `W8_Q32` wypadła z Tier B według reguły zapisanej przed pomiarem: średnia 110% slotu. Największy koszt kompilacji: `W4_Q32`, 15,86 na 23,49 ms (1,482). Kampania nie rozdziela przyczyn różnicy wobec wcześniejszych silników. Hipoteza: zapis `.meta` strumieni w pamięci, usunięty w #711; dla planów K6c nie ma porównania dwóch budów tej samej rewizji. Bez zatrzymań, wznowień i odstępstw. Następny krok kampanii #735: H9.

## 2026-12-31 - R735 H9: na silniku 0.1.18 (`6d2fabdd`) wsparta w klasie `Q = 8` w 3 rodzinach z 3, zysk czasu w większości zniknął

Pełna powtórka H9 na kandydacie wydania 0.1.18, `6d2fabdd43894f4a67e7e42e660a912016586b82` (retractordb #735), w `results_20261229_R735_H9/`, gałąź `experiment/20261229_R735`, kryteria zapisane przed pomiarem. Pi400, 1440 z 1440 przebiegów od 2026-12-29 19:13:59 do 2026-12-31 19:48:13, zero utraconych rekordów, bez zatrzymań. Werdykt wydany raz, 2026-12-31 o 20:16: bramki 21 z 21, redukcja wobec minimalnej ablacji 50,000%, 50,000% i 58,333% (tabela mechanizmu równa K26v3 bajt po bajcie), ceny przy `Q = 8`: F9-R2 0,9934 [0,9702; 1,0157], F9-R1 0,9402 [0,9363; 1,0108], F9-X 0,9664 [0,9062; 0,9701]. W K26v3 były 0,917, 0,980 i 0,740.

Mediana czasu obliczeń w slocie spadła w każdej z 72 komórek, do 23-75% mediany z K26v3. Razem z nią zniknęła większość zysku przy `Q = 8` i większość straty przy `Q = 1` i `Q = 2` (F9-R1 1,029 i 1,013, F9-X 1,045 i 1,021, wcześniej 1,630, 1,299, 1,477 i 1,296). Kierunek i wielkość zgadzają się z pomiarem orientacyjnym `results_20261228_H9_meta_index/`, w którym różnicę dawał zapis `.meta` strumieni w pamięci, usunięty w retractordb #711; kampania sama tej przyczyny nie dowodzi.

Obserwacja po pomiarze, nieprzewidziana w predeklaracji: przy `Q = 8` mediany bloków leżą na dwóch poziomach odległych o 5-8%, także w profilach o identycznym planie. Zysku w F9-R2 i F9-R1 nie da się więc odróżnić od rozrzutu kontroli; punktowe 0,940 w F9-R1 nie jest dowodem zysku. Przyczyny dwóch poziomów nie ustalono.

Do poprawienia tam, gdzie cytowany jest K26v3: ceny przy `Q = 8`, zdanie o cenach poniżej 1 od `Q = 4`, koszt przy `Q = 1` i `Q = 2` oraz opis przesunięcia faz (na tym silniku go nie widać).

## 2026-12-31 - R735 meta: predeklaracja pomiaru przyczyny zmiany cen H9 i K6c

Pytanie: czy różnicę cen między K26v3 i K6c a kampaniami R735 powoduje zapis `.meta` strumieni w pamięci, usunięty w retractordb #711. Jedna rewizja silnika, `9732a1c769f3e3c559930411af033ddc638df623`, w dwóch wariantach przełącznika i czterech profilach, pi400: 300 przebiegów komórek K6c i 200 przebiegów komórek H9, katalog `results_20261231_R735_meta/`, gałąź `experiment/20261229_R735`. Kryteria, zasady użycia wyniku i czułość reguły są zapisane przed pierwszym przebiegiem.

## 2027-01-01 - R735 meta: start pomiaru przyczyny

Pomiar ruszył restartem workera 2027-01-01 o 00:10:37, na commicie `4bd63fb88588389e34758025ddf33f20246a924d`. Prowadzi go usługa `m735.service`: część K6c, restart, część H9.

Po predeklaracji, a przed startem, zmieniło się tylko pakowanie wyników: archiwum pomija kopie danych wejściowych części K6c (`3988033b055a3a8e0742021f249079d313004b2c`), bo z nimi miałoby ok. 101 MB. Sumy ośmiu wariantów i klienta oraz środowisko workera zapisują `ANEKS-1_binaria.tsv` i `ANEKS-2_srodowisko.tsv`.

Zapowiedziana próba na workerze, po jednym bloku każdej części na binarkach pomiaru, trwała od 00:05 do 00:10 i przeszła. W każdym z 20 ramion wynik zapytania był ten sam w obu wariantach; `FILE` zostawiał od 1 do 14 plików `.meta` strumieni w pamięci, a `RAM` żadnego. Czasów nie pokazano, a wynik próby skasowano.

## 2027-01-01 - R735 meta: zapis `.meta` potwierdzony jako przyczyna zmiany cen H9 i K6c

Werdykt wydany raz, 2027-01-01 o 08:00:59, według kryteriów z predeklaracji: **przyczyna potwierdzona w części H9 i w części K6c**, we wszystkich siedmiu komórkach rozstrzygających. 500 z 500 przebiegów, bez zatrzymań i wznowień, zero utraconych rekordów w części H9. Na jednej rewizji silnika (`9732a1c769f3e3c559930411af033ddc638df623`) zapis do pliku przywraca ceny bliskie wcześniejszym kampaniom, a bez niego ceny są takie jak w R735: F9-R1 przy `Q = 1` 1,629 i 1,028, F9-X przy `Q = 1` 1,523 i 1,032, F9-X przy `Q = 8` 0,747 i 0,964, W3_d3 1,130 i 1,008, W9_Q08 0,907 i 0,989. Pełna tabela i dowody: `results_20261231_R735_meta/README.md`.

Granice wyniku. Zapis tłumaczy zmianę cen, ale nie całe skrócenie slotu: także z zapisem mediany są o 22-28% krótsze niż w K26v3 i o 31-57% krótsze niż w K6c, z innych powodów, których pomiar nie rozdziela. W F9-R1 przy `Q = 8` wpływu zapisu na cenę nie widać. Dwa poziomy median przy `Q = 8` występują z zapisem i bez niego, więc to nie on je powoduje. Obserwacja po pomiarze: strata w medianie przy `Q = 1` oraz w W2 i W3 to przesunięcie zapisów do najczęstszego slotu, bo średni czas slotu prawie się nie zmienia (ilorazy średnich od 0,981 do 1,005).

Tekst predeklaracji nie mówił wprost, że reguła STOP-8 dotyczy tylko części H9; w części K6c przekracza ją komórka opisowa W8_Q08 z zapisem do pliku. README pomiaru opisuje to w sekcji „Jakość pomiaru”.

## 2027-01-01 - R735: liczniki nierównych podziałów na 0.1.18 bez zmian; nazwy kont w logach workera; lipcowe przebiegi w repozytorium

Trzy uzupełnienia przed przesunięciem pinu artefaktu na silnik 0.1.18 (retractordb #735). Żadne nie zmienia wyniku kampanii.

**Nierówne podziały H9.** 36 przebiegów na paczkach `6d2fabdd43894f4a67e7e42e660a912016586b82` dało te same liczniki co 2026-12-18 na `806a2cce24475acd0bb316af3b95b77cead90db0`, bajt w bajt. Redukcje przy `Q = 8`: F9-R2 50,0% przy 6+2 i 0,0% przy 7+1, F9-X 50,0% przy 3+3+1+1 i 44,4% przy 5+1+1+1, F9-R1 50,0% przy każdym podziale. Katalog: `results_20270101_R735_H9_uneven/`.

**Logi workera.** W `artifacts/R593/r593_worker_logs.tar.gz` i `artifacts/R735/r735_worker_logs.tar.gz` nazwy kont zastępuje `XXXX`, tak jak w tekstach na lustrze recenzenckim. Lustro podaje archiwa bez redakcji, więc logi trzeba przepisać przed spakowaniem. Poza nazwami nic się w nich nie zmieniło; stare i nowe sumy są w `artifacts/README.md`.

**Lipcowe przebiegi.** Cztery przebiegi z 17 i 18 lipca 2026, które wtedy powtórzono, są teraz w `results_20260717_przebiegi_zastapione/`. Dotąd dziennik odsyłał do commita, którego nie dało się pobrać. Żadna liczba artykułu od nich nie zależy.

## 2027-01-02 - R766: predeklaracja powtórki H9, K6c i kotwicy 360 Hz na silniku 0.1.19

Artykuł i artefakt przechodzą na wydanie 0.1.19 (`803599b27377e04c0ff7848330a44ca996a6cc04`), bo w 0.1.18 przepisanie R2 mogło oddać zapytaniu wartości innego zapytania (retractordb #766). Trzy katalogi: `results_20270102_R766_H9/`, `results_20270102_R766_K6c/` i `results_20270102_R766_K18g/`, gałąź `experiment/20270102_R766`. Kryteria, progi, bloki, plany i dane są takie jak w R735; wyniki R735 są znane i predeklaracje je podają. Planów tych kampanii błąd #766 nie dotyczy.

Przed pomiarem policzono, co zrobi sam rozrzut na niezmienionym silniku (`results_20270102_R766_H9/sensitivity.tsv`): H9 wychodzi wsparta w 94-96% symulowanych kampanii, ale trzy rodziny naraz tylko w 30-68%. Progów to nie zmienia.

## 2027-01-02 - R766: produkty artykułu bez czasu na silniku 0.1.19 potwierdzone

Sześć kryteriów zapisanych przed przebiegami zachodzi na `803599b27377e04c0ff7848330a44ca996a6cc04` (`results_20270102_R766/`). K24e i K24f dają na czterech ziarnach te same obserwacje bajt w bajt, 67 przebiegów i 48 drzew artefaktów ma te same pliki co na 0.1.18, a tryb dowodowy i zgodność z dokumentacją przechodzą. Z 757 planów korpusu 755 ma ten sam wydruk. Dwa różnią się samym numerem w nazwie pola z `SELECT *`, co zapowiadał opis wydania (retractordb #738). Żaden plan przyjmowany na 0.1.18 nie jest odrzucany na 0.1.19.

Poprawka #766 nie zmienia więc planów ani danych artykułu. Otwarte zostają tylko czasy, które mierzą kampanie R766 na pi400.

## 2027-01-02 - R766: nierówne podziały H9 i plany kampanii na silniku 0.1.19 bez zmian

**Nierówne podziały H9.** 36 przebiegów na paczkach `803599b27377e04c0ff7848330a44ca996a6cc04` dało te same liczniki co na `6d2fabdd43894f4a67e7e42e660a912016586b82`, bajt w bajt. Redukcje przy `Q = 8` zostają: F9-R2 50,0% przy 6+2 i 0,0% przy 7+1, F9-X 50,0% przy 3+3+1+1 i 44,4% przy 5+1+1+1, F9-R1 50,0% przy każdym podziale. Katalog: `results_20270102_R766_H9_uneven/`.

**Plany kampanii.** Naprawa #766 nie zmieniła żadnego planu H9, nierównych podziałów ani K6c: 1500 z 1500 par wydruków `-c` z 0.1.18 i 0.1.19 jest równych (`results_20270102_R766/plany-kampanii.txt`). Kampanie czasu R766 mierzą więc te same plany co R735.

Binarki obu sprawdzeń pochodzą z paczek w `rdb-binaries`; paczki 0.1.19 są tam od commita `483bb38e9d0255b2e85fd765e699d519e39c0db0`. Wyjątkiem jest profil OFF kampanii K6c, który nie ma paczki i został zbudowany lokalnie.
