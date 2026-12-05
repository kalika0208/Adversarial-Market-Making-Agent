# Head-to-head tournament (held-out seeds)

profile=sample, steps/run=6000, runs=30, position limit=100 lots

## All scenarios pooled

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 4187 ± 269 | 4643 | 1485 | 17.9 | 116 | 67 | 1.57 | 13 | 0 | 1740 | 1.18 |
| VanillaAS | 2874 ± 170 | 2874 | 1458 | 13.6 | 111 | 0 | 2.53 | 12 | 0 | 920 | 1.52 |
| InventorySkew | 1098 ± 128 | 1029 | -42 | 3.1 | 295 | 0 | 3.93 | 21 | 0 | 232 | 2.21 |
| PennyJumper | 853 ± 1085 | 1550 | -9497 | 0.4 | 6052 | 30 | 3.00 | 100 | 0 | 1474 | 1.09 |
| FixedSpread | -2733 ± 1490 | 567 | -17451 | 0.0 | 8506 | 3 | 3.97 | 268 | 9 | 248 | 2.20 |

## baseline

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 4999 ± 128 | 5005 | 4736 | 28.8 | 60 | 100 | 1.00 | 10 | 0 | 2011 | 1.20 |
| VanillaAS | 3490 ± 110 | 3502 | 3249 | 18.6 | 56 | 0 | 2.50 | 10 | 0 | 1040 | 1.58 |
| PennyJumper | 2730 ± 1691 | 4174 | -1388 | 0.8 | 2901 | 0 | 3.00 | 100 | 0 | 1735 | 1.07 |
| InventorySkew | 1125 ± 58 | 1117 | 1008 | 4.5 | 118 | 0 | 4.00 | 19 | 0 | 230 | 2.08 |
| FixedSpread | 240 ± 1023 | 110 | -1826 | 0.1 | 4534 | 0 | 4.50 | 236 | 1 | 242 | 2.22 |

## toxic_heavy

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 5002 ± 163 | 5056 | 4628 | 23.9 | 69 | 75 | 1.25 | 10 | 0 | 2038 | 1.18 |
| VanillaAS | 3238 ± 169 | 3249 | 2877 | 19.6 | 63 | 0 | 2.25 | 9 | 0 | 1012 | 1.56 |
| PennyJumper | 1187 ± 2137 | 1672 | -3602 | 0.2 | 4755 | 25 | 3.00 | 100 | 0 | 1710 | 1.04 |
| InventorySkew | 955 ± 150 | 902 | 695 | 3.7 | 160 | 0 | 4.25 | 21 | 0 | 240 | 2.14 |
| FixedSpread | -2680 ± 3226 | -967 | -10231 | 0.2 | 8354 | 0 | 4.25 | 256 | 1 | 263 | 2.12 |

## volatile

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 4780 ± 320 | 4685 | 4201 | 11.4 | 133 | 50 | 1.75 | 11 | 0 | 2010 | 1.12 |
| VanillaAS | 3343 ± 217 | 3337 | 2919 | 11.8 | 92 | 0 | 3.00 | 10 | 0 | 1093 | 1.42 |
| InventorySkew | 2222 ± 233 | 2243 | 1720 | 3.0 | 403 | 0 | 4.00 | 19 | 0 | 376 | 2.21 |
| PennyJumper | 1798 ± 3098 | 2038 | -4536 | 0.6 | 6794 | 50 | 2.75 | 100 | 0 | 1335 | 1.11 |
| FixedSpread | -2474 ± 5896 | 1748 | -16763 | 0.4 | 13334 | 0 | 3.50 | 268 | 1 | 410 | 2.14 |

## trending

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 4707 ± 131 | 4787 | 4393 | 18.1 | 57 | 75 | 1.25 | 11 | 0 | 2006 | 1.21 |
| VanillaAS | 2780 ± 100 | 2807 | 2553 | 9.5 | 83 | 0 | 2.25 | 10 | 0 | 1016 | 1.57 |
| InventorySkew | 270 ± 223 | 230 | -168 | 0.5 | 646 | 0 | 3.25 | 19 | 0 | 246 | 2.10 |
| PennyJumper | -4866 ± 6395 | -9315 | -14119 | -0.4 | 16450 | 25 | 3.75 | 100 | 0 | 1730 | 1.07 |
| FixedSpread | -15225 ± 6328 | -13565 | -29563 | -2.1 | 20441 | 0 | 4.50 | 253 | 1 | 251 | 2.15 |

## flash

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PennyJumper | 2841 ± 2649 | 2547 | -2523 | 0.3 | 4955 | 50 | 2.50 | 100 | 0 | 838 | 1.27 |
| FixedSpread | 2415 ± 796 | 2620 | 753 | 0.8 | 3069 | 25 | 2.50 | 82 | 0 | 137 | 2.48 |
| AdaptiveMM | 1737 ± 333 | 1879 | 957 | 5.0 | 318 | 25 | 2.75 | 9 | 0 | 720 | 1.29 |
| VanillaAS | 1442 ± 123 | 1496 | 1152 | 4.2 | 351 | 0 | 3.25 | 10 | 0 | 430 | 1.42 |
| InventorySkew | 959 ± 510 | 835 | -16 | 1.0 | 414 | 0 | 4.00 | 14 | 0 | 124 | 2.57 |

## rand

| agent | PnL mean ± SE | median | p5 | block-Sharpe | max DD | win% | mean rank | max |pos| | limit breaches | fills/run | 5-step markout |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AdaptiveMM | 4071 ± 554 | 3774 | 1690 | 18.8 | 92 | 70 | 1.50 | 13 | 0 | 1705 | 1.14 |
| VanillaAS | 2906 ± 374 | 2544 | 1653 | 15.2 | 73 | 0 | 2.30 | 12 | 0 | 924 | 1.54 |
| PennyJumper | 1083 ± 937 | 1464 | -3282 | 0.6 | 3814 | 30 | 3.00 | 100 | 0 | 1482 | 1.04 |
| InventorySkew | 1081 ± 132 | 1007 | 588 | 4.1 | 188 | 0 | 4.00 | 21 | 0 | 211 | 2.17 |
| FixedSpread | -1111 ± 1040 | 567 | -5939 | 0.3 | 5625 | 0 | 4.20 | 268 | 5 | 224 | 2.16 |

## Paired bootstrap: AdaptiveMM minus competitor (PnL per run, 95% CI)

| vs | n | mean diff | 95% CI | P(AdaptiveMM higher) |
|---|---|---|---|---|
| FixedSpread | 30 | 6920 | [4205, 10248] | 0.87 |
| InventorySkew | 30 | 3089 | [2595, 3580] | 0.97 |
| PennyJumper | 30 | 3334 | [1175, 5574] | 0.67 |
| VanillaAS | 30 | 1313 | [1074, 1532] | 0.93 |
