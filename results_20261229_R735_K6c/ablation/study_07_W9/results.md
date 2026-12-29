# Badanie 7 -- rodzina W9

- data: 2026-12-29T18:16:25+01:00
- commit kodu: `6d2fabdd43894f4a67e7e42e660a912016586b82`
- przebiegow: 120 (plan: 120)
- powtorzen na komorke: 15, scale: 12, f_phi generatora: 180 Hz
- budzet slotow per komorka (slot z silnika): W9_Q08=960 slotow@120 Hz; W9_Q32=960 slotow@120 Hz
- komorki wykluczone przez kalibracje: brak
- komorki wykluczone decyzja: brak

Metryka konczy sie na emisji do kolejki klienta. Nie jest pelnym application E2E.

## Mediany compute_ns na komorke

```
W9_Q08       ALGSTRUCT    n=15 mediana=    525155 ns
W9_Q08       OFF          n=15 mediana=    530689 ns
W9_Q08       STRUCT       n=15 mediana=    535703 ns
W9_Q08       STRUCT_R2    n=15 mediana=    520174 ns
W9_Q32       ALGSTRUCT    n=15 mediana=   2018866 ns
W9_Q32       OFF          n=15 mediana=   2101969 ns
W9_Q32       STRUCT       n=15 mediana=   2005315 ns
W9_Q32       STRUCT_R2    n=15 mediana=   1993483 ns
```
