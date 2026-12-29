# R735 K6c — ablation campaign result

- runs: 780
- cases: 13, profiles: 5
- primary metric: `compute_median_ns`, practical significance threshold: 10%
- bootstrap: 10000 replicates, seed 20260730
- rate control: 13 cases checked, 0 mismatches
- cells excluded by calibration: 0
- cells excluded by the predeclared saturation rule: 1
- cells whose artifacts differ between R1 states, confirmed by the Obs relation: 7 (W2_Q01, W2_Q08, W2_Q32, W3_d1, W3_d3, W4_Q08, W4_Q32)

## Primary metric — all cells

| Case | rate | `STRUCT` [µs] | `ALGSTRUCT` [µs] | ratio | 95% CI | class | control |
|---|---|---:|---:|---:|---|:--:|:--:|
| `W2_Q01` | s=12, generator f_phi=180 Hz, stream=180 Hz | 61.34 | 60.70 | 0.990 | [0.985; 1.002] | **B** |  |
| `W2_Q08` | s=12, generator f_phi=180 Hz, stream=180 Hz | 406.09 | 407.33 | 1.003 | [1.000; 1.007] | **B** |  |
| `W2_Q32` | s=12, generator f_phi=180 Hz, stream=180 Hz | 1617.43 | 1617.95 | 1.000 | [0.996; 1.006] | **B** |  |
| `W3_d1` | s=24, generator f_phi=360 Hz, stream=360 Hz | 404.45 | 405.33 | 1.002 | [0.999; 1.008] | **B** |  |
| `W3_d3` | s=24, generator f_phi=360 Hz, stream=810 Hz | 397.70 | 400.16 | 1.006 | [1.003; 1.009] | **B** |  |
| `W4_Q08` | s=1, generator f_phi=15 Hz, stream=15 Hz | 4625.48 | 4678.80 | 1.012 | [1.009; 1.014] | **B** |  |
| `W4_Q32` | s=1, generator f_phi=15 Hz, stream=15 Hz | 18273.88 | 18481.50 | 1.011 | [1.010; 1.015] | **B** |  |
| `W5_Q32` | s=12, generator f_phi=180 Hz, stream=180 Hz | 1675.17 | 1676.54 | 1.001 | [0.998; 1.008] | **B** | neg |
| `W7_Q32` | s=12, generator f_phi=180 Hz, stream=180 Hz | 2060.75 | 2048.87 | 0.994 | [0.991; 0.999] | **B** | neg |
| `W8_Q01` | s=6, generator f_phi=90 Hz, stream=720 Hz | 104.31 | 109.12 | 1.046 | [1.033; 1.061] | **B** |  |
| `W8_Q08` | s=6, generator f_phi=90 Hz, stream=720 Hz | 462.78 | 465.43 | 1.006 | [1.002; 1.011] | **B** |  |
| `W9_Q08` | s=12, generator f_phi=180 Hz, stream=120 Hz | 535.70 | 525.15 | 0.980 | [0.970; 0.989] | **B** |  |
| `W9_Q32` | s=12, generator f_phi=180 Hz, stream=120 Hz | 2005.32 | 2018.87 | 1.007 | [1.001; 1.011] | **B** |  |

## Cells excluded from Tier B by calibration

None.

## Cells excluded from Tier B by the predeclared saturation rule

The rate of a source family belongs to the source, so the cell cannot be slowed
down. Its mean compute time after warm-up exceeds the slot, so a run would measure
a saturated core. Its absence from the table above is part of the result, not an
omission.

| Case | family | reason |
|---|---|---|
| `W8_Q32` | W8 | predeclared rule: mean compute time 110% of the slot after warm-up |

## Saturation control (reported, not invalidating)

**6 cells** exceeded the `0.5 · slot` budget in `p99` despite
a rate chosen on the `OFF`/`STRUCT` profiles. Calibration assumed that profiles
with algebraic rewriting can only remove work; the cells below contradict that,
and their interpretation must take it into account.

- W2_Q32/STRUCT_R1: p99 = 2929.04 µs > budget 2777.78 µs (53 % of slot 5555.56 µs)
- W3_d3/OFF: p99 = 625.48 µs > budget 617.28 µs (51 % of slot 1234.57 µs)
- W8_Q08/ALGSTRUCT: p99 = 714.33 µs > budget 694.44 µs (51 % of slot 1388.89 µs)
- W8_Q08/OFF: p99 = 719.51 µs > budget 694.44 µs (52 % of slot 1388.89 µs)
- W8_Q08/STRUCT: p99 = 719.90 µs > budget 694.44 µs (52 % of slot 1388.89 µs)
- W8_Q08/STRUCT_R1: p99 = 715.02 µs > budget 694.44 µs (51 % of slot 1388.89 µs)

## Per-profile attribution (G14)

| Case | `ALGSTRUCT` [µs] | `OFF` [µs] | `STRUCT` [µs] | `STRUCT_R1` [µs] | `STRUCT_R2` [µs] |
|---|---:|---:|---:|---:|---:|
| `W2_Q01` | 60.70 | 60.92 | 61.34 | 60.22 | — |
| `W2_Q08` | 407.33 | 406.88 | 406.09 | 403.66 | — |
| `W2_Q32` | 1617.95 | 1625.22 | 1617.43 | 1603.59 | — |
| `W3_d1` | 405.33 | 405.46 | 404.45 | 401.97 | — |
| `W3_d3` | 400.16 | 399.24 | 397.70 | 397.47 | — |
| `W4_Q08` | 4678.80 | 4619.24 | 4625.48 | 4625.42 | — |
| `W4_Q32` | 18481.50 | 18221.01 | 18273.88 | 18261.31 | — |
| `W5_Q32` | 1676.54 | 1675.43 | 1675.17 | 1670.97 | — |
| `W7_Q32` | 2048.87 | 2073.92 | 2060.75 | 2064.27 | — |
| `W8_Q01` | 109.12 | 105.39 | 104.31 | 110.05 | — |
| `W8_Q08` | 465.43 | 462.19 | 462.78 | 466.71 | — |
| `W9_Q08` | 525.15 | 530.69 | 535.70 | — | 520.17 |
| `W9_Q32` | 2018.87 | 2101.97 | 2005.32 | — | 1993.48 |

## Verdict

- cells (A) improvement: **0**
- cells (B) neutral: **13**
- cells (C) regression: **0**

**No class (A) cell.** The benefit of R1/R2 is not visible in compute time at the 10% threshold. This is a result, not a failure of the campaign: the benefit remains structural (plan, tokens, buffers, materializations), and the paper is to describe it that way. The sentence 'the plan is smaller, but not faster' is publishable.

## Cost of normalization — compile time (Tier A)

| Case | `STRUCT` [µs] | `ALGSTRUCT` [µs] | ratio | 95% CI | class |
|---|---:|---:|---:|---|:--:|
| `W1` | 435.95 | 433.32 | 0.994 | [0.985; 1.016] | B |
| `W2_Q01` | 439.38 | 434.66 | 0.989 | [0.979; 0.998] | B |
| `W2_Q02` | 547.33 | 520.73 | 0.951 | [0.946; 0.956] | B |
| `W2_Q04` | 717.52 | 637.83 | 0.889 | [0.882; 0.897] | A |
| `W2_Q08` | 1059.69 | 926.84 | 0.875 | [0.868; 0.883] | A |
| `W2_Q16` | 1856.00 | 1627.45 | 0.877 | [0.874; 0.883] | A |
| `W2_Q32` | 3160.19 | 2913.97 | 0.922 | [0.917; 0.932] | B |
| `W3_d1` | 1063.53 | 924.26 | 0.869 | [0.865; 0.876] | A |
| `W3_d2` | 1763.76 | 1581.00 | 0.896 | [0.894; 0.901] | A |
| `W3_d3` | 2382.92 | 2132.73 | 0.895 | [0.885; 0.898] | A |
| `W4_Q01` | 831.54 | 855.67 | 1.029 | [1.025; 1.034] | B |
| `W4_Q02` | 1258.05 | 1300.21 | 1.034 | [1.029; 1.039] | B |
| `W4_Q04` | 2088.71 | 2257.58 | 1.081 | [1.072; 1.084] | B |
| `W4_Q08` | 3835.70 | 4381.72 | 1.142 | [1.141; 1.146] | C |
| `W4_Q16` | 7525.24 | 9525.26 | 1.266 | [1.261; 1.268] | C |
| `W4_Q32` | 15856.67 | 23492.42 | 1.482 | [1.475; 1.490] | C |
| `W5_Q01` | 313.07 | 318.20 | 1.016 | [1.003; 1.024] | B |
| `W5_Q02` | 408.49 | 419.59 | 1.027 | [1.017; 1.052] | B |
| `W5_Q04` | 599.36 | 608.75 | 1.016 | [1.008; 1.028] | B |
| `W5_Q08` | 939.96 | 968.00 | 1.030 | [1.023; 1.035] | B |
| `W5_Q16` | 1776.42 | 1855.24 | 1.044 | [1.039; 1.063] | B |
| `W5_Q32` | 3695.76 | 3929.03 | 1.063 | [1.053; 1.068] | B |
| `W6_Q01` | 435.81 | 442.55 | 1.015 | [1.008; 1.024] | B |
| `W6_Q02` | 545.91 | 554.22 | 1.015 | [1.008; 1.023] | B |
| `W6_Q04` | 713.65 | 731.40 | 1.025 | [1.017; 1.034] | B |
| `W6_Q08` | 1052.92 | 1083.05 | 1.029 | [1.024; 1.034] | B |
| `W6_Q16` | 1758.80 | 1793.87 | 1.020 | [1.016; 1.025] | B |
| `W6_Q32` | 3143.91 | 3231.11 | 1.028 | [1.021; 1.033] | B |
| `W7_Q01` | 401.88 | 409.55 | 1.019 | [1.003; 1.030] | B |
| `W7_Q02` | 454.96 | 463.46 | 1.019 | [1.008; 1.034] | B |
| `W7_Q04` | 536.26 | 550.80 | 1.027 | [1.017; 1.031] | B |
| `W7_Q08` | 745.85 | 769.36 | 1.032 | [1.022; 1.035] | B |
| `W7_Q16` | 1163.56 | 1207.96 | 1.038 | [1.031; 1.043] | B |
| `W7_Q32` | 1986.49 | 2056.47 | 1.035 | [1.032; 1.042] | B |
| `W8_Q01` | 2094.01 | 2165.67 | 1.034 | [1.028; 1.038] | B |
| `W8_Q02` | 2148.76 | 2285.98 | 1.064 | [1.059; 1.067] | B |
| `W8_Q04` | 2381.07 | 2492.40 | 1.047 | [1.041; 1.051] | B |
| `W8_Q08` | 2722.76 | 2835.07 | 1.041 | [1.037; 1.045] | B |
| `W8_Q16` | 3509.74 | 3701.95 | 1.055 | [1.051; 1.060] | B |
| `W8_Q32` | 5141.93 | 5699.29 | 1.108 | [1.104; 1.111] | C |
| `W9_Q01` | 643.08 | 653.11 | 1.016 | [1.008; 1.034] | B |
| `W9_Q02` | 858.79 | 1048.89 | 1.221 | [1.214; 1.230] | C |
| `W9_Q04` | 1673.39 | 1574.97 | 0.941 | [0.937; 0.945] | B |
| `W9_Q08` | 2694.16 | 2586.30 | 0.960 | [0.957; 0.964] | B |
| `W9_Q16` | 4738.34 | 4658.54 | 0.983 | [0.980; 0.987] | B |
| `W9_Q32` | 8986.86 | 9007.27 | 1.002 | [0.999; 1.005] | B |

Class (C) in this table is the **cost** of normalization, not a benefit.

## Secondary metrics

- `compute_p99_ns`: A=0, B=13, C=0
- `compute_sum_ns`: A=0, B=13, C=0
- `e2e_p50_ns`: A=0, B=13, C=0
- `e2e_p999_ns`: A=0, B=13, C=0
- `vmhwm_kb`: A=0, B=13, C=0
- `cpu_ticks`: A=0, B=13, C=0
- `capacity_sum`: A=5, B=8, C=0
- `mat_bytes`: A=0, B=13, C=0
- `mat_mem_bytes`: A=2, B=9, C=0
