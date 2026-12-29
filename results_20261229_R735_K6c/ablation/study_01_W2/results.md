# Badanie 1 -- rodzina W2

- data: 2026-12-29T16:01:53+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 180 (plan: 180)
- powtorzen na komorke: 15, scale: 12, f_phi generatora: 180 Hz
- budzet slotow per komorka (slot z silnika): W2_Q01=1440 slotow@180 Hz; W2_Q08=1440 slotow@180 Hz; W2_Q32=1440 slotow@180 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W2_Q01       ALGSTRUCT    n=15 mediana=     60704 ns
W2_Q01       OFF          n=15 mediana=     60916 ns
W2_Q01       STRUCT       n=15 mediana=     61342 ns
W2_Q01       STRUCT_R1    n=15 mediana=     60222 ns
W2_Q08       ALGSTRUCT    n=15 mediana=    407330 ns
W2_Q08       OFF          n=15 mediana=    406880 ns
W2_Q08       STRUCT       n=15 mediana=    406087 ns
W2_Q08       STRUCT_R1    n=15 mediana=    403656 ns
W2_Q32       ALGSTRUCT    n=15 mediana=   1617954 ns
W2_Q32       OFF          n=15 mediana=   1625221 ns
W2_Q32       STRUCT       n=15 mediana=   1617426 ns
W2_Q32       STRUCT_R1    n=15 mediana=   1603587 ns
```
