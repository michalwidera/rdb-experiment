# Badanie 3 -- rodzina W4

- data: 2026-12-29T16:58:40+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 120 (plan: 120)
- powtorzen na komorke: 15, scale: 1, f_phi generatora: 15 Hz
- budzet slotow per komorka (slot z silnika): W4_Q08=400 slotow@15 Hz; W4_Q32=400 slotow@15 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W4_Q08       ALGSTRUCT    n=15 mediana=   4678802 ns
W4_Q08       OFF          n=15 mediana=   4619237 ns
W4_Q08       STRUCT       n=15 mediana=   4625482 ns
W4_Q08       STRUCT_R1    n=15 mediana=   4625418 ns
W4_Q32       ALGSTRUCT    n=15 mediana=  18481501 ns
W4_Q32       OFF          n=15 mediana=  18221012 ns
W4_Q32       STRUCT       n=15 mediana=  18273876 ns
W4_Q32       STRUCT_R1    n=15 mediana=  18261313 ns
```
