# Badanie 6 -- rodzina W8

- data: 2026-12-29T17:56:54+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 120 (plan: 120)
- powtorzen na komorke: 15, scale: 6, f_phi generatora: 90 Hz
- budzet slotow per komorka (slot z silnika): W8_Q01=5760 slotow@720 Hz; W8_Q08=5760 slotow@720 Hz; W8_Q32=5760 slotow@720 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: W8_Q32

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W8_Q01       ALGSTRUCT    n=15 mediana=    109119 ns
W8_Q01       OFF          n=15 mediana=    105387 ns
W8_Q01       STRUCT       n=15 mediana=    104313 ns
W8_Q01       STRUCT_R1    n=15 mediana=    110045 ns
W8_Q08       ALGSTRUCT    n=15 mediana=    465431 ns
W8_Q08       OFF          n=15 mediana=    462191 ns
W8_Q08       STRUCT       n=15 mediana=    462783 ns
W8_Q08       STRUCT_R1    n=15 mediana=    466707 ns
```
