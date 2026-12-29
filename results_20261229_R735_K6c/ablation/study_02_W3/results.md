# Badanie 2 -- rodzina W3

- data: 2026-12-29T16:15:17+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 120 (plan: 120)
- powtorzen na komorke: 15, scale: 24, f_phi generatora: 360 Hz
- budzet slotow per komorka (slot z silnika): W3_d1=2880 slotow@360 Hz; W3_d3=6000 slotow@810 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W3_d1        ALGSTRUCT    n=15 mediana=    405328 ns
W3_d1        OFF          n=15 mediana=    405461 ns
W3_d1        STRUCT       n=15 mediana=    404453 ns
W3_d1        STRUCT_R1    n=15 mediana=    401971 ns
W3_d3        ALGSTRUCT    n=15 mediana=    400157 ns
W3_d3        OFF          n=15 mediana=    399239 ns
W3_d3        STRUCT       n=15 mediana=    397705 ns
W3_d3        STRUCT_R1    n=15 mediana=    397471 ns
```
