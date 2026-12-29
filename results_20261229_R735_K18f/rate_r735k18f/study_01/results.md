# Wyniki badania 1 -- kampania rate_r735k18f

- data: 2026-12-29T14:53:07+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- częstosc naplywu: 360 Hz
- liczba klientow xqry: 1 (sink=null)
- liczba probek: 20000

## Compute, wake-up i queue-emission latency

```
plik           : /dev/shm/rdb-experiment/results_20261229_R735_K18f_rate_r735k18f_study_1/e1_probe.csv
interwałów (N) : 19999
--- E1: rdzeń obliczeń (processRows) ---
mediana        : 265.9 us
p99            : 424.7 us
max            : 524.0 us
budżet (1/360s): 2777.8 us
max / budżet   : 18.9 %   (MIEŚCI SIĘ)
przepustowość  : 3,572 próbek/s (unpaced)
--- E2E: krotka wejściowa -> emisja wyniku (deadline -> boradcast) ---
mediana        : 313.8 us
p99            : 531.6 us
p99,9          : 595.7 us
max            : 686.8 us
max / budżet   : 24.7 %   (MIEŚCI SIĘ)
--- jitter pobudki (wake_lag) ---
mediana        : 21.6 us
p99            : 32.5 us
p99,9          : 42.5 us
max            : 68.7 us
```

Metryka kończy się na emisji do kolejki klienta. Nie jest pełnym application E2E.

## Metryki systemowe

```
srednie load1=0.48 mem_used_kb=348262 temp_mC=34627
```
