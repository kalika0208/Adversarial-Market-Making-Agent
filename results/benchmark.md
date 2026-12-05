# Full benchmark

## Tournament, held-out seeds (80 runs x 10000 steps)

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 7421 ± 310 | 8009 | 1531 | 22.3 | 187 | 45 | 1.91 | 22 | 0 | 3114 | 1.14 |
| PennyJumper | 6215 ± 1162 | 5077 | -8174 | 1.1 | 7608 | 32 | 2.58 | 100 | 0 | 2551 | 1.10 |
| VanillaAS | 5290 ± 217 | 5413 | 1994 | 16.9 | 139 | 2 | 2.76 | 21 | 0 | 1751 | 1.48 |
| FixedSpread | 4094 ± 2587 | 2212 | -17326 | 0.3 | 15116 | 19 | 3.60 | 592 | 60 | 517 | 2.20 |
| InventorySkew | 2129 ± 156 | 1820 | 204 | 3.9 | 428 | 1 | 4.15 | 31 | 0 | 463 | 2.14 |

### Per scenario


**baseline**

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 8329 ± 70 | 8401 | 7955 | 31.2 | 86 | 60 | 1.60 | 12 | 0 | 3381 | 1.19 |
| PennyJumper | 5804 ± 1275 | 4485 | 1330 | 1.3 | 4146 | 10 | 2.70 | 100 | 0 | 2803 | 1.06 |
| FixedSpread | 5709 ± 3268 | 1227 | -3572 | 0.4 | 7573 | 30 | 3.60 | 491 | 9 | 419 | 2.28 |
| VanillaAS | 5449 ± 63 | 5488 | 5102 | 22.1 | 79 | 0 | 2.70 | 12 | 0 | 1700 | 1.57 |
| InventorySkew | 1901 ± 109 | 1923 | 1412 | 5.3 | 186 | 0 | 4.40 | 21 | 0 | 367 | 2.18 |

**toxic_heavy**

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 8373 ± 96 | 8401 | 7956 | 30.5 | 70 | 60 | 1.60 | 12 | 0 | 3430 | 1.18 |
| VanillaAS | 5415 ± 106 | 5470 | 4967 | 20.1 | 77 | 0 | 2.80 | 13 | 0 | 1710 | 1.53 |
| PennyJumper | 4702 ± 1635 | 5077 | -3420 | 0.9 | 4994 | 10 | 3.10 | 100 | 0 | 2695 | 1.06 |
| FixedSpread | 4240 ± 3817 | 2422 | -12539 | 0.2 | 9988 | 30 | 3.20 | 481 | 9 | 464 | 2.26 |
| InventorySkew | 1969 ± 138 | 1783 | 1521 | 4.6 | 207 | 0 | 4.30 | 31 | 0 | 407 | 2.13 |

**volatile**

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FixedSpread | 9673 ± 7198 | 1758 | -13629 | 0.1 | 16609 | 40 | 3.40 | 592 | 10 | 672 | 2.26 |
| AdaptiveMM | 7636 ± 152 | 7594 | 7054 | 17.1 | 149 | 30 | 2.00 | 13 | 0 | 3335 | 1.11 |
| VanillaAS | 5602 ± 111 | 5683 | 5058 | 15.2 | 122 | 0 | 3.00 | 12 | 0 | 1853 | 1.47 |
| PennyJumper | 5277 ± 2302 | 8101 | -5679 | 0.6 | 9519 | 30 | 2.60 | 100 | 0 | 2161 | 1.18 |
| InventorySkew | 3054 ± 167 | 3000 | 2500 | 4.0 | 502 | 0 | 4.00 | 25 | 0 | 607 | 2.09 |

**trending**

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FixedSpread | 14747 ± 13313 | 2524 | -24686 | 0.2 | 26740 | 30 | 3.20 | 495 | 9 | 470 | 2.20 |
| PennyJumper | 14181 ± 5442 | 13676 | -4518 | 1.2 | 14399 | 40 | 2.30 | 100 | 0 | 2725 | 1.09 |
| AdaptiveMM | 8150 ± 155 | 7970 | 7599 | 22.1 | 92 | 30 | 2.00 | 11 | 0 | 3360 | 1.19 |
| VanillaAS | 4949 ± 132 | 4870 | 4364 | 13.3 | 114 | 0 | 3.00 | 12 | 0 | 1713 | 1.58 |
| InventorySkew | 1142 ± 389 | 1369 | -849 | 1.4 | 792 | 0 | 4.50 | 24 | 0 | 389 | 2.19 |

**flash**

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| VanillaAS | 2372 ± 274 | 2279 | 1253 | 4.6 | 365 | 20 | 2.30 | 10 | 0 | 844 | 1.18 |
| AdaptiveMM | 1993 ± 455 | 1639 | 18 | 3.5 | 634 | 30 | 2.80 | 11 | 0 | 1012 | 0.87 |
| InventorySkew | 1278 ± 312 | 1084 | 34 | 1.3 | 850 | 0 | 3.40 | 27 | 0 | 228 | 2.28 |
| PennyJumper | 453 ± 2923 | 3072 | -11736 | 0.5 | 9830 | 50 | 2.60 | 100 | 0 | 1354 | 1.18 |
| FixedSpread | -3474 ± 2566 | -874 | -16483 | -0.1 | 12042 | 0 | 3.90 | 363 | 2 | 253 | 2.10 |

**rand**

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 8295 ± 529 | 8047 | 4167 | 24.8 | 155 | 50 | 1.77 | 22 | 0 | 3463 | 1.18 |
| PennyJumper | 6434 ± 1928 | 5638 | -9252 | 1.4 | 5991 | 40 | 2.43 | 100 | 0 | 2890 | 1.08 |
| VanillaAS | 6178 ± 448 | 5886 | 3121 | 19.9 | 118 | 0 | 2.77 | 21 | 0 | 2064 | 1.51 |
| InventorySkew | 2562 ± 331 | 2007 | 870 | 4.9 | 295 | 3 | 4.20 | 23 | 0 | 569 | 2.07 |
| FixedSpread | 619 ± 4344 | 4073 | -14952 | 0.5 | 15992 | 7 | 3.83 | 540 | 21 | 619 | 2.18 |

### Paired bootstrap (AdaptiveMM - competitor)

| vs | n | mean diff | 95% CI | P(AdaptiveMM higher) |
|---|---|---|---|---|
| FixedSpread | 80 | 3327 | [-1655, 8200] | 0.71 |
| InventorySkew | 80 | 5292 | [4702, 5860] | 0.93 |
| PennyJumper | 80 | 1206 | [-1101, 3333] | 0.54 |
| VanillaAS | 80 | 2130 | [1781, 2455] | 0.91 |

## Decision latency per `act()` call (microseconds, pooled)

| agent | calls | p50 | p99 | p99.9 | max |
|---|---|---|---|---|---|
| AdaptiveMM | 800000 | 99.7 | 568.2 | 7501.7 | 107725 |
| FixedSpread | 800000 | 5.1 | 14.5 | 193.7 | 42789 |
| InventorySkew | 800000 | 6.2 | 15.9 | 238.5 | 44626 |
| PennyJumper | 800000 | 5.4 | 13.3 | 201.8 | 65644 |
| VanillaAS | 800000 | 69.5 | 360.1 | 5078.7 | 84482 |

## Ablations (variant vs FixedSpread/InventorySkew/PennyJumper, same seeds)

| variant | PnL mean ± SE | block-Sharpe | max DD | max |pos| | paired Δ PnL vs Full (95% CI) |
|---|---|---|---|---|---|
| -Kalman level | 10007 ± 431 | 25.8 | 186 | 38 | 92 [-42, 227] |
| -learned k | 9962 ± 412 | 25.3 | 178 | 33 | 46 [-105, 186] |
| -RLS fair value | 9931 ± 440 | 25.5 | 211 | 32 | 15 [-200, 176] |
| Full | 9915 ± 416 | 25.2 | 190 | 35 | 0 [0, 0] |
| -breaker | 9853 ± 431 | 25.1 | 214 | 35 | -62 [-183, 13] |
| -flow/jump guard | 9821 ± 418 | 24.7 | 213 | 46 | -94 [-249, 40] |
| -inventory skew | 9167 ± 704 | 4.9 | 2690 | 80 | -748 [-1813, 318] |
| -markout control | 7950 ± 293 | 23.2 | 127 | 21 | -1965 [-2249, -1666] |

### Ablation PnL by scenario (mean over held-out seeds)

| variant | baseline | toxic_heavy | volatile | trending | flash | rand |
|---|---|---|---|---|---|---|
| Full | 10697 | 10819 | 9767 | 10706 | 3132 | 11401 |
| -RLS fair value | 10747 | 10868 | 9965 | 10733 | 2345 | 11595 |
| -markout control | 8797 | 8630 | 7503 | 8043 | 3390 | 9080 |
| -flow/jump guard | 10357 | 10896 | 9928 | 10707 | 2883 | 11266 |
| -breaker | 10697 | 10819 | 9767 | 10706 | 2798 | 11347 |
| -inventory skew | 12406 | 12218 | 9679 | 7526 | 2429 | 9693 |
| -learned k | 10985 | 10927 | 9819 | 10745 | 3284 | 11311 |
| -Kalman level | 11043 | 10961 | 9870 | 10917 | 2694 | 11524 |

## Throughput vs number of agents (single process, 3000 steps)

| agents | steps/s |
|---|---|
| 4 | 3185 |
| 10 | 2556 |
| 20 | 1907 |
| 40 | 1183 |

_Environment: Python 3.13.3, numpy 2.5.3, 12 CPU(s). Total wall time 368s._
