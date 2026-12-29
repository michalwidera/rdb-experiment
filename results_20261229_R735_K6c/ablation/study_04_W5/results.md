# Badanie 4 -- rodzina W5

- data: 2026-12-29T17:07:20+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 60 (plan: 60)
- powtorzen na komorke: 15, scale: 12, f_phi generatora: 180 Hz
- budzet slotow per komorka (slot z silnika): W5_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W5_Q32       ALGSTRUCT    n=15 mediana=   1676540 ns
W5_Q32       OFF          n=15 mediana=   1675427 ns
W5_Q32       STRUCT       n=15 mediana=   1675172 ns
W5_Q32       STRUCT_R1    n=15 mediana=   1670968 ns
```
