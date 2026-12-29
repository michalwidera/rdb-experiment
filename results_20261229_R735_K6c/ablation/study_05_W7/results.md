# Badanie 5 -- rodzina W7

- data: 2026-12-29T17:15:57+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 60 (plan: 60)
- powtorzen na komorke: 15, scale: 12, f_phi generatora: 180 Hz
- budzet slotow per komorka (slot z silnika): W7_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W7_Q32       ALGSTRUCT    n=15 mediana=   2048872 ns
W7_Q32       OFF          n=15 mediana=   2073917 ns
W7_Q32       STRUCT       n=15 mediana=   2060752 ns
W7_Q32       STRUCT_R1    n=15 mediana=   2064269 ns
```
