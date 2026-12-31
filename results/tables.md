# Results

All values are simulated. Brackets are 95% bootstrap confidence intervals.

## Normal evening (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 2.75 [2.44, 3.10] | 0.3 [0.0, 0.7] | 72 [0, 185] | 34 [0, 76] | 0.01 [0.01, 0.01] | 36 [30, 40] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 2.74 [2.44, 3.08] | 0.3 [0.0, 0.7] | 59 [0, 155] | 31 [0, 70] | 0.01 [0.01, 0.01] | 36 [30, 40] | 0.4 | 0.0 |
| Reactive, tuned early trigger | 2.76 [2.42, 3.14] | 0.4 [0.0, 1.1] | 88 [0, 223] | 45 [0, 106] | 0.01 [0.01, 0.02] | 36 [31, 42] | 3.3 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 2.75 [2.44, 3.11] | 0.3 [0.0, 0.6] | 66 [0, 167] | 32 [0, 73] | 0.01 [0.01, 0.01] | 36 [30, 40] | 0.5 | 0.1 |
| Forecast, tuned trigger | 2.75 [2.44, 3.09] | 0.3 [0.0, 0.7] | 70 [0, 182] | 33 [0, 75] | 0.01 [0.01, 0.03] | 36 [30, 40] | 0.5 | 0.1 |
| Forecast, tuned, uncertainty removed | 3.13 [2.69, 3.62] | 0.8 [0.2, 1.6] | 190 [48, 370] | 87 [18, 168] | 0.03 [0.01, 0.07] | 36 [30, 40] | 2.1 | 0.1 |
| Same rule, perfect foresight | 2.25 [2.11, 2.41] | 0.0 [0.0, 0.0] | 0 [0, 0] | 0 [0, 0] | 0.01 [0.01, 0.03] | 36 [31, 41] | 2.5 | 0.1 |
| Fixed: always announce coach by coach | 1.77 [1.61, 1.95] | 0.0 [0.0, 0.0] | 0 [0, 0] | 0 [0, 0] | 0.00 [0.00, 0.00] | 35 [30, 40] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 1.79 [1.62, 1.97] | 0.0 [0.0, 0.0] | 0 [0, 0] | 0 [0, 0] | 0.00 [0.00, 0.00] | 35 [30, 40] | 2.0 | 0.0 |
| Fixed measure + forecast, tuned | 1.77 [1.61, 1.95] | 0.0 [0.0, 0.0] | 0 [0, 0] | 0 [0, 0] | 0.00 [0.00, 0.00] | 35 [30, 40] | 1.1 | 0.1 |
| RL agent | 1.77 [1.61, 1.95] | 0.0 [0.0, 0.0] | 0 [0, 0] | 0 [0, 0] | 0.00 [0.00, 0.00] | 26 [21, 31] | 8.2 | 1.4 |
| RL agent, forecast removed | 2.05 [1.88, 2.22] | 0.0 [0.0, 0.0] | 0 [0, 0] | 0 [0, 0] | 0.00 [0.00, 0.00] | 35 [30, 40] | 1.0 | 1.6 |
| Simulation search | 2.42 [2.17, 2.70] | 0.1 [0.0, 0.2] | 10 [0, 31] | 8 [0, 24] | 0.01 [0.00, 0.01] | 34 [29, 39] | 1.6 | 19.0 |
| Simulation search, uncertainty removed | 2.45 [2.19, 2.75] | 0.1 [0.0, 0.2] | 10 [0, 31] | 8 [0, 24] | 0.01 [0.00, 0.01] | 34 [29, 39] | 1.9 | 10.5 |

## Festival rush (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.89 [5.63, 6.09] | 26.4 [20.7, 31.8] | 7,613 [5,373, 10,053] | 2,109 [1,719, 2,474] | 0.64 [0.39, 0.91] | 209 [136, 294] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.73 [5.49, 5.94] | 13.2 [9.7, 17.0] | 4,307 [2,753, 6,154] | 1,613 [1,229, 2,035] | 0.33 [0.18, 0.54] | 95 [77, 120] | 11.8 | 0.1 |
| Reactive, tuned early trigger | 5.69 [5.40, 5.94] | 12.7 [9.4, 16.1] | 4,092 [2,751, 5,606] | 1,334 [1,018, 1,686] | 0.94 [0.53, 1.43] | 98 [81, 123] | 21.5 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.57 [5.20, 5.88] | 15.6 [10.9, 20.6] | 5,188 [3,225, 7,285] | 1,488 [1,106, 1,899] | 1.11 [0.79, 1.48] | 96 [78, 116] | 21.1 | 0.1 |
| Forecast, tuned trigger | 5.12 [4.75, 5.46] | 9.3 [5.6, 13.4] | 3,051 [1,428, 5,184] | 880 [598, 1,195] | 0.42 [0.23, 0.64] | 98 [75, 128] | 16.5 | 0.1 |
| Forecast, tuned, uncertainty removed | 5.49 [5.14, 5.81] | 15.8 [9.8, 22.6] | 6,297 [3,122, 9,976] | 1,337 [861, 1,867] | 1.53 [1.05, 2.01] | 131 [86, 191] | 25.1 | 0.1 |
| Same rule, perfect foresight | 5.01 [4.43, 5.52] | 11.1 [7.1, 15.2] | 3,921 [2,179, 5,919] | 941 [589, 1,316] | 1.47 [0.97, 2.09] | 103 [82, 130] | 26.4 | 0.1 |
| Fixed: always announce coach by coach | 3.85 [3.23, 4.49] | 6.5 [2.5, 11.3] | 2,284 [658, 4,431] | 450 [193, 761] | 0.15 [0.03, 0.31] | 106 [73, 158] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 4.34 [3.75, 4.91] | 8.5 [4.2, 13.0] | 3,240 [1,300, 5,391] | 632 [321, 989] | 0.89 [0.47, 1.38] | 94 [76, 119] | 14.2 | 0.0 |
| Fixed measure + forecast, tuned | 4.01 [3.39, 4.65] | 6.6 [2.8, 11.1] | 3,234 [1,030, 6,051] | 495 [224, 822] | 0.37 [0.13, 0.68] | 105 [73, 147] | 7.1 | 0.1 |
| RL agent | 3.85 [3.23, 4.49] | 6.4 [2.5, 11.2] | 2,282 [658, 4,427] | 450 [193, 761] | 0.15 [0.03, 0.31] | 97 [64, 149] | 5.3 | 1.6 |
| RL agent, forecast removed | 4.24 [3.61, 4.89] | 10.1 [4.5, 16.3] | 3,493 [1,287, 6,147] | 632 [305, 1,018] | 0.27 [0.09, 0.49] | 145 [86, 218] | 1.0 | 2.0 |
| Simulation search | 4.52 [4.04, 4.97] | 9.0 [4.6, 14.3] | 2,909 [1,310, 4,940] | 759 [417, 1,163] | 0.51 [0.21, 0.92] | 143 [59, 271] | 14.3 | 68.0 |
| Simulation search, uncertainty removed | 4.42 [3.87, 4.95] | 9.6 [5.1, 14.8] | 2,859 [1,382, 4,760] | 747 [425, 1,107] | 0.53 [0.22, 0.96] | 133 [61, 261] | 15.6 | 46.1 |

## Late platform change (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.68 [5.40, 5.91] | 17.0 [13.0, 21.1] | 3,777 [2,862, 4,703] | 1,347 [1,093, 1,590] | 0.20 [0.12, 0.30] | 79 [61, 104] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.61 [5.33, 5.84] | 10.2 [7.5, 13.1] | 2,485 [1,735, 3,291] | 1,051 [807, 1,311] | 0.16 [0.11, 0.22] | 63 [55, 70] | 10.0 | 0.0 |
| Reactive, tuned early trigger | 5.61 [5.36, 5.83] | 9.1 [6.3, 12.2] | 2,277 [1,331, 3,587] | 859 [666, 1,064] | 0.56 [0.35, 0.80] | 70 [58, 86] | 19.0 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.61 [5.30, 5.87] | 10.5 [7.9, 13.3] | 2,625 [1,865, 3,490] | 968 [766, 1,170] | 0.53 [0.37, 0.71] | 61 [53, 70] | 16.4 | 0.1 |
| Forecast, tuned trigger | 4.99 [4.56, 5.44] | 7.3 [4.0, 11.5] | 1,837 [907, 3,022] | 535 [349, 747] | 0.23 [0.13, 0.35] | 59 [51, 67] | 12.2 | 0.1 |
| Forecast, tuned, uncertainty removed | 5.37 [4.99, 5.70] | 7.8 [5.5, 10.2] | 1,915 [1,248, 2,619] | 705 [492, 932] | 0.60 [0.42, 0.79] | 58 [50, 65] | 17.4 | 0.1 |
| Same rule, perfect foresight | 4.50 [3.98, 5.01] | 5.6 [3.0, 8.4] | 1,605 [731, 2,607] | 402 [235, 589] | 0.75 [0.46, 1.09] | 63 [56, 71] | 23.9 | 0.1 |
| Fixed: always announce coach by coach | 3.66 [3.12, 4.22] | 2.7 [0.9, 4.9] | 787 [165, 1,780] | 184 [67, 328] | 0.03 [0.01, 0.06] | 66 [54, 81] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 3.98 [3.49, 4.48] | 2.7 [1.2, 4.4] | 728 [223, 1,423] | 245 [116, 400] | 0.33 [0.18, 0.50] | 60 [54, 67] | 11.5 | 0.0 |
| Fixed measure + forecast, tuned | 3.70 [3.17, 4.26] | 2.5 [0.9, 4.3] | 703 [174, 1,507] | 188 [72, 330] | 0.06 [0.03, 0.11] | 59 [52, 66] | 4.0 | 0.1 |
| RL agent | 3.53 [3.03, 4.05] | 2.3 [0.7, 4.5] | 717 [124, 1,704] | 166 [54, 308] | 0.03 [0.01, 0.06] | 60 [48, 75] | 6.2 | 1.6 |
| RL agent, forecast removed | 3.80 [3.28, 4.37] | 3.4 [1.3, 5.9] | 925 [244, 1,940] | 240 [97, 406] | 0.04 [0.01, 0.07] | 66 [53, 81] | 2.0 | 2.0 |
| Simulation search | 3.87 [3.43, 4.33] | 3.4 [1.3, 6.0] | 809 [261, 1,535] | 281 [119, 486] | 0.16 [0.07, 0.27] | 58 [47, 71] | 10.0 | 94.8 |
| Simulation search, uncertainty removed | 3.89 [3.43, 4.40] | 2.9 [1.0, 5.5] | 855 [214, 1,862] | 207 [93, 348] | 0.11 [0.06, 0.17] | 52 [43, 61] | 11.0 | 37.2 |

## Two crowded trains together (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.57 [5.25, 5.82] | 16.8 [12.2, 21.8] | 4,438 [2,923, 6,163] | 1,372 [1,075, 1,677] | 0.34 [0.18, 0.53] | 95 [70, 125] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.43 [5.11, 5.70] | 7.6 [5.5, 9.9] | 2,008 [1,338, 2,807] | 920 [686, 1,175] | 0.15 [0.09, 0.23] | 62 [55, 70] | 6.6 | 0.0 |
| Reactive, tuned early trigger | 5.46 [5.09, 5.76] | 8.4 [6.2, 10.7] | 2,254 [1,556, 3,001] | 848 [637, 1,065] | 0.63 [0.42, 0.84] | 70 [60, 83] | 18.7 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.48 [5.15, 5.78] | 9.1 [6.4, 12.1] | 2,397 [1,476, 3,659] | 821 [618, 1,025] | 0.49 [0.34, 0.67] | 69 [53, 95] | 16.3 | 0.1 |
| Forecast, tuned trigger | 5.08 [4.65, 5.46] | 6.6 [4.3, 9.1] | 1,829 [1,037, 2,752] | 583 [404, 784] | 0.26 [0.15, 0.41] | 60 [52, 70] | 12.3 | 0.1 |
| Forecast, tuned, uncertainty removed | 4.98 [4.46, 5.48] | 8.6 [5.7, 11.8] | 2,045 [1,293, 2,831] | 766 [517, 1,050] | 0.71 [0.50, 0.96] | 59 [52, 67] | 18.5 | 0.1 |
| Same rule, perfect foresight | 5.16 [4.68, 5.59] | 7.4 [4.8, 10.6] | 2,205 [1,280, 3,307] | 656 [452, 880] | 0.74 [0.46, 1.12] | 69 [58, 80] | 22.9 | 0.1 |
| Fixed: always announce coach by coach | 3.81 [3.27, 4.37] | 3.8 [1.3, 6.9] | 1,015 [268, 2,134] | 243 [93, 435] | 0.05 [0.01, 0.12] | 61 [53, 71] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 4.20 [3.67, 4.72] | 4.7 [2.3, 7.6] | 1,622 [607, 2,960] | 410 [199, 653] | 0.45 [0.23, 0.71] | 68 [55, 87] | 10.7 | 0.0 |
| Fixed measure + forecast, tuned | 4.13 [3.60, 4.69] | 3.6 [2.0, 5.2] | 838 [477, 1,230] | 296 [166, 441] | 0.13 [0.08, 0.18] | 57 [50, 64] | 6.2 | 0.1 |
| RL agent | 3.81 [3.27, 4.38] | 3.8 [1.3, 6.9] | 1,016 [269, 2,134] | 248 [97, 441] | 0.05 [0.01, 0.12] | 51 [43, 61] | 6.4 | 1.5 |
| RL agent, forecast removed | 4.14 [3.60, 4.69] | 4.3 [1.9, 7.5] | 1,138 [387, 2,242] | 310 [155, 504] | 0.06 [0.02, 0.13] | 61 [53, 71] | 1.0 | 1.9 |
| Simulation search | 4.16 [3.68, 4.63] | 5.0 [2.2, 8.7] | 1,420 [551, 2,433] | 455 [205, 766] | 0.30 [0.12, 0.55] | 69 [46, 108] | 10.7 | 59.0 |
| Simulation search, uncertainty removed | 4.15 [3.67, 4.63] | 4.6 [2.0, 8.0] | 1,093 [400, 1,965] | 406 [181, 692] | 0.26 [0.10, 0.44] | 58 [43, 81] | 11.5 | 28.6 |

## Long delay (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.55 [5.25, 5.81] | 18.0 [13.0, 23.2] | 4,587 [3,113, 6,323] | 1,535 [1,188, 1,877] | 0.30 [0.16, 0.49] | 91 [61, 132] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.33 [4.98, 5.65] | 9.8 [6.7, 13.1] | 2,659 [1,689, 3,860] | 1,128 [831, 1,426] | 0.20 [0.08, 0.37] | 57 [50, 64] | 8.9 | 0.1 |
| Reactive, tuned early trigger | 5.61 [5.35, 5.81] | 9.3 [6.9, 11.8] | 2,060 [1,485, 2,667] | 919 [720, 1,119] | 1.47 [0.84, 2.18] | 61 [51, 73] | 18.3 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.52 [5.19, 5.81] | 10.0 [7.0, 13.2] | 2,559 [1,672, 3,706] | 971 [714, 1,237] | 0.70 [0.49, 0.94] | 54 [46, 62] | 16.6 | 0.1 |
| Forecast, tuned trigger | 4.96 [4.47, 5.43] | 6.4 [4.1, 9.0] | 1,479 [933, 2,098] | 622 [424, 837] | 0.17 [0.11, 0.23] | 56 [49, 64] | 12.1 | 0.1 |
| Forecast, tuned, uncertainty removed | 5.21 [4.79, 5.59] | 7.3 [4.4, 10.5] | 2,068 [1,012, 3,270] | 637 [400, 914] | 0.87 [0.58, 1.18] | 58 [48, 69] | 17.9 | 0.1 |
| Same rule, perfect foresight | 4.50 [3.94, 5.05] | 6.4 [3.7, 9.5] | 1,783 [902, 2,799] | 565 [332, 825] | 1.09 [0.72, 1.53] | 58 [50, 66] | 24.0 | 0.1 |
| Fixed: always announce coach by coach | 3.52 [3.01, 4.07] | 2.9 [0.9, 5.3] | 560 [163, 1,064] | 221 [85, 392] | 0.05 [0.01, 0.11] | 58 [48, 71] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 4.19 [3.66, 4.74] | 4.3 [2.1, 7.0] | 1,463 [528, 2,784] | 392 [196, 615] | 1.14 [0.64, 1.73] | 61 [50, 75] | 11.2 | 0.0 |
| Fixed measure + forecast, tuned | 3.64 [3.09, 4.22] | 3.2 [1.3, 5.5] | 789 [290, 1,366] | 258 [104, 433] | 0.12 [0.05, 0.19] | 56 [49, 65] | 4.6 | 0.1 |
| RL agent | 3.51 [3.01, 4.07] | 2.9 [0.9, 5.3] | 560 [163, 1,064] | 221 [85, 392] | 0.05 [0.01, 0.11] | 54 [44, 66] | 4.5 | 1.7 |
| RL agent, forecast removed | 3.75 [3.23, 4.32] | 3.8 [1.4, 6.6] | 749 [275, 1,320] | 282 [122, 469] | 0.06 [0.02, 0.13] | 58 [48, 71] | 1.0 | 1.9 |
| Simulation search | 3.53 [3.11, 4.00] | 2.2 [0.4, 4.5] | 438 [85, 926] | 186 [57, 357] | 0.19 [0.06, 0.37] | 55 [40, 77] | 10.4 | 72.0 |
| Simulation search, uncertainty removed | 3.82 [3.33, 4.33] | 4.4 [1.1, 8.4] | 964 [235, 1,869] | 389 [131, 707] | 0.28 [0.08, 0.58] | 72 [42, 118] | 11.4 | 45.3 |

## One FOB closed (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.77 [5.50, 5.98] | 19.1 [14.5, 24.1] | 5,119 [3,443, 7,074] | 1,496 [1,222, 1,772] | 0.58 [0.31, 0.94] | 125 [63, 225] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.76 [5.50, 5.98] | 17.7 [13.3, 22.5] | 4,672 [3,086, 6,627] | 1,389 [1,123, 1,655] | 0.77 [0.45, 1.18] | 117 [60, 211] | 12.6 | 0.1 |
| Reactive, tuned early trigger | 5.45 [5.13, 5.74] | 9.2 [6.4, 12.4] | 2,213 [1,351, 3,405] | 761 [587, 943] | 0.83 [0.64, 1.05] | 68 [50, 98] | 21.9 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.64 [5.44, 5.82] | 12.3 [9.1, 16.0] | 3,104 [2,019, 4,562] | 1,053 [860, 1,258] | 0.69 [0.50, 0.91] | 69 [53, 92] | 17.2 | 0.1 |
| Forecast, tuned trigger | 5.18 [4.73, 5.59] | 11.3 [6.8, 16.3] | 3,630 [1,776, 5,756] | 821 [547, 1,123] | 0.51 [0.25, 0.83] | 91 [53, 139] | 12.6 | 0.1 |
| Forecast, tuned, uncertainty removed | 5.01 [4.63, 5.38] | 8.4 [4.9, 12.8] | 2,189 [1,055, 3,704] | 686 [472, 933] | 0.70 [0.49, 0.94] | 70 [49, 104] | 17.6 | 0.1 |
| Same rule, perfect foresight | 4.11 [3.69, 4.55] | 3.7 [1.1, 7.1] | 1,114 [211, 2,372] | 202 [103, 313] | 0.80 [0.51, 1.12] | 54 [42, 74] | 16.9 | 0.1 |
| Fixed: always announce coach by coach | 3.49 [3.00, 4.02] | 2.8 [0.5, 6.0] | 1,001 [86, 2,342] | 143 [48, 269] | 0.07 [0.01, 0.16] | 60 [46, 84] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 3.71 [3.21, 4.25] | 3.2 [0.8, 6.5] | 1,116 [142, 2,611] | 173 [67, 321] | 0.35 [0.19, 0.55] | 63 [44, 96] | 7.7 | 0.0 |
| Fixed measure + forecast, tuned | 3.63 [3.11, 4.20] | 3.4 [0.9, 6.7] | 1,107 [163, 2,512] | 169 [67, 297] | 0.14 [0.03, 0.31] | 62 [44, 95] | 3.8 | 0.1 |
| RL agent | 3.49 [3.00, 4.02] | 2.8 [0.5, 6.0] | 1,001 [86, 2,342] | 143 [48, 269] | 0.07 [0.01, 0.16] | 45 [31, 68] | 10.0 | 0.9 |
| RL agent, forecast removed | 3.49 [3.00, 4.02] | 2.8 [0.5, 6.0] | 1,001 [86, 2,342] | 143 [48, 269] | 0.07 [0.01, 0.16] | 60 [46, 84] | 1.0 | 0.8 |
| Simulation search | 3.92 [3.43, 4.44] | 3.9 [1.3, 7.2] | 1,241 [266, 2,545] | 236 [108, 390] | 0.16 [0.07, 0.28] | 55 [41, 80] | 5.9 | 41.1 |
| Simulation search, uncertainty removed | 4.00 [3.50, 4.52] | 4.1 [1.5, 7.3] | 1,282 [312, 2,589] | 257 [129, 418] | 0.20 [0.09, 0.34] | 56 [41, 80] | 6.2 | 17.1 |

## Faulty sensors (30 unseen runs)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.89 [5.63, 6.09] | 26.4 [20.7, 31.8] | 7,613 [5,373, 10,053] | 2,109 [1,719, 2,474] | 0.64 [0.39, 0.91] | 209 [136, 294] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.70 [5.45, 5.91] | 14.0 [10.5, 17.8] | 4,413 [3,006, 6,072] | 1,657 [1,274, 2,057] | 0.37 [0.20, 0.62] | 95 [78, 119] | 12.1 | 0.0 |
| Reactive, tuned early trigger | 5.51 [5.13, 5.84] | 12.5 [8.8, 16.5] | 4,132 [2,508, 6,216] | 1,231 [894, 1,591] | 1.27 [0.79, 1.83] | 115 [89, 150] | 22.3 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.60 [5.22, 5.92] | 15.7 [11.0, 20.7] | 5,154 [2,897, 7,937] | 1,332 [980, 1,677] | 1.16 [0.81, 1.56] | 126 [78, 210] | 22.2 | 0.1 |
| Forecast, tuned trigger | 4.87 [4.43, 5.30] | 7.9 [4.8, 11.6] | 2,194 [1,154, 3,514] | 711 [472, 989] | 0.36 [0.21, 0.57] | 84 [71, 99] | 16.9 | 0.1 |
| Forecast, tuned, uncertainty removed | 5.48 [5.06, 5.85] | 15.1 [9.8, 20.9] | 5,738 [3,007, 9,088] | 1,265 [864, 1,711] | 1.58 [1.13, 2.08] | 127 [79, 206] | 25.6 | 0.1 |
| Same rule, perfect foresight | 4.98 [4.41, 5.53] | 12.4 [7.3, 18.2] | 4,578 [2,291, 7,404] | 1,008 [598, 1,469] | 1.79 [1.18, 2.49] | 124 [88, 168] | 29.4 | 0.1 |
| Fixed: always announce coach by coach | 3.85 [3.23, 4.49] | 6.5 [2.5, 11.3] | 2,284 [658, 4,431] | 450 [193, 761] | 0.15 [0.03, 0.31] | 106 [73, 158] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 4.42 [3.82, 4.99] | 7.4 [4.0, 11.5] | 2,554 [1,072, 4,787] | 698 [380, 1,075] | 1.02 [0.58, 1.56] | 99 [78, 126] | 14.6 | 0.0 |
| Fixed measure + forecast, tuned | 4.10 [3.46, 4.75] | 5.8 [2.7, 9.5] | 2,011 [654, 3,793] | 509 [224, 864] | 0.25 [0.12, 0.40] | 79 [67, 95] | 8.1 | 0.1 |
| RL agent | 3.85 [3.23, 4.49] | 6.4 [2.5, 11.2] | 2,282 [658, 4,427] | 450 [193, 761] | 0.15 [0.03, 0.31] | 97 [64, 149] | 5.5 | 1.9 |
| RL agent, forecast removed | 4.22 [3.60, 4.87] | 9.8 [4.3, 16.0] | 3,312 [1,175, 5,948] | 633 [305, 1,006] | 0.27 [0.08, 0.48] | 143 [83, 216] | 1.0 | 1.9 |
| Simulation search | 4.12 [3.58, 4.65] | 11.2 [5.1, 18.6] | 3,634 [1,598, 6,146] | 884 [423, 1,439] | 0.60 [0.28, 1.02] | 171 [90, 291] | 15.0 | 67.7 |
| Simulation search, uncertainty removed | 4.29 [3.72, 4.89] | 11.2 [6.0, 16.9] | 3,416 [1,782, 5,218] | 837 [452, 1,267] | 0.59 [0.29, 1.00] | 154 [83, 266] | 16.3 | 43.4 |

## All six crowded scenarios together (30 unseen runs each)

| Policy | Highest density (people/m²) | Minutes above the limit | Person-minutes above the limit | People exposed | Waiting per passenger (min) | Missed trains | Actions taken | Decision time (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 5.72 [5.61, 5.82] | 20.6 [18.5, 22.8] | 5,524 [4,758, 6,336] | 1,661 [1,518, 1,804] | 0.45 [0.36, 0.55] | 135 [110, 162] | 0.0 | 0.0 |
| Reactive, at the limit (4/m²) | 5.59 [5.48, 5.71] | 12.1 [10.6, 13.7] | 3,424 [2,888, 4,061] | 1,293 [1,161, 1,437] | 0.33 [0.25, 0.43] | 81 [69, 99] | 10.3 | 0.0 |
| Reactive, tuned early trigger | 5.56 [5.43, 5.67] | 10.2 [8.9, 11.5] | 2,838 [2,345, 3,359] | 992 [883, 1,102] | 0.95 [0.78, 1.14] | 80 [72, 90] | 20.3 | 0.0 |
| Forecast, at the limit (4/m² within 10 min) | 5.57 [5.44, 5.69] | 12.2 [10.7, 13.8] | 3,504 [2,864, 4,199] | 1,105 [988, 1,224] | 0.78 [0.67, 0.90] | 79 [68, 95] | 18.3 | 0.1 |
| Forecast, tuned trigger | 5.04 [4.86, 5.21] | 8.1 [6.8, 9.7] | 2,337 [1,800, 2,951] | 692 [596, 797] | 0.32 [0.25, 0.41] | 75 [66, 85] | 13.8 | 0.1 |
| Forecast, tuned, uncertainty removed | 5.26 [5.09, 5.43] | 10.5 [8.8, 12.4] | 3,375 [2,574, 4,285] | 899 [764, 1,046] | 1.00 [0.85, 1.15] | 84 [70, 102] | 20.3 | 0.1 |
| Same rule, perfect foresight | 4.71 [4.48, 4.93] | 7.8 [6.3, 9.4] | 2,534 [1,931, 3,194] | 629 [514, 756] | 1.10 [0.92, 1.31] | 79 [70, 89] | 23.9 | 0.1 |
| Fixed: always announce coach by coach | 3.70 [3.46, 3.92] | 4.2 [2.9, 5.6] | 1,322 [822, 1,898] | 282 [205, 368] | 0.08 [0.05, 0.12] | 76 [66, 89] | 1.0 | 0.0 |
| Fixed measure + reactive, tuned | 4.14 [3.91, 4.36] | 5.1 [3.9, 6.5] | 1,787 [1,225, 2,434] | 425 [324, 533] | 0.70 [0.54, 0.86] | 74 [66, 83] | 11.7 | 0.0 |
| Fixed measure + forecast, tuned | 3.87 [3.63, 4.11] | 4.2 [3.1, 5.4] | 1,447 [934, 2,070] | 319 [237, 411] | 0.18 [0.13, 0.25] | 70 [62, 79] | 5.6 | 0.1 |
| RL agent | 3.67 [3.44, 3.90] | 4.1 [2.9, 5.5] | 1,310 [810, 1,883] | 279 [202, 367] | 0.08 [0.05, 0.12] | 67 [57, 80] | 6.3 | 1.5 |
| RL agent, forecast removed | 3.94 [3.70, 4.17] | 5.7 [4.1, 7.4] | 1,770 [1,161, 2,471] | 373 [279, 474] | 0.13 [0.08, 0.18] | 89 [73, 107] | 1.2 | 1.8 |
| Simulation search | 4.02 [3.81, 4.22] | 5.8 [4.1, 7.6] | 1,742 [1,203, 2,361] | 467 [344, 602] | 0.32 [0.22, 0.43] | 92 [68, 122] | 11.0 | 67.1 |
| Simulation search, uncertainty removed | 4.09 [3.88, 4.31] | 6.1 [4.6, 7.8] | 1,745 [1,249, 2,297] | 474 [361, 596] | 0.33 [0.24, 0.45] | 88 [65, 117] | 12.0 | 36.3 |

## Paired comparisons over the six crowded scenarios

How much lower the first policy is than the second on the same evenings. Negative means worse.

| Comparison | Person-minutes above limit | People exposed | Minutes above limit |
|---|---:|---:|---:|
| Forecast, tuned trigger vs reactive, at the limit (4/m²) | 32% [18, 44] | 46% [39, 53] | 33% [22, 42] |
| Forecast, tuned trigger vs reactive, tuned early trigger | 18% [-1, 34] | 30% [20, 39] | 20% [6, 32] |
| Forecast, at the limit (4/m² within 10 min) vs reactive, at the limit (4/m²) | -2% [-19, 13] | 15% [8, 21] | -1% [-11, 9] |
| Forecast, tuned trigger vs forecast, tuned, uncertainty removed | 31% [11, 46] | 23% [9, 35] | 23% [7, 36] |
| Same rule, perfect foresight vs reactive, at the limit (4/m²) | 26% [9, 42] | 51% [44, 59] | 36% [25, 46] |
| Reactive, at the limit (4/m²) vs no action | 38% [31, 45] | 22% [18, 27] | 41% [37, 46] |
| Reactive, tuned early trigger vs reactive, at the limit (4/m²) | 17% [2, 31] | 23% [16, 30] | 16% [6, 25] |
| Forecast, tuned trigger vs no action | 58% [49, 66] | 58% [53, 63] | 61% [55, 66] |
| Simulation search vs reactive, at the limit (4/m²) | 49% [32, 63] | 64% [54, 72] | 52% [39, 64] |
| Simulation search vs reactive, tuned early trigger | 39% [22, 54] | 53% [42, 63] | 43% [29, 56] |
| Simulation search vs forecast, tuned trigger | 25% [-0, 46] | 33% [15, 48] | 29% [9, 46] |
| Simulation search vs simulation search, uncertainty removed | 0% [-33, 27] | 2% [-19, 19] | 6% [-16, 25] |
| Fixed: always announce coach by coach vs forecast, tuned trigger | 43% [22, 62] | 59% [49, 70] | 49% [34, 63] |
| Fixed measure + forecast, tuned vs fixed measure + reactive, tuned | 19% [-9, 42] | 25% [12, 38] | 19% [3, 34] |
| Fixed measure + forecast, tuned vs fixed: always announce coach by coach | -9% [-54, 22] | -13% [-31, 1] | -0% [-24, 17] |
| RL agent vs fixed: always announce coach by coach | 1% [-0, 3] | 1% [-1, 4] | 2% [-0, 5] |
| Simulation search vs fixed: always announce coach by coach | -32% [-94, 7] | -66% [-113, -32] | -38% [-83, -6] |
| Simulation search vs rl agent | -33% [-97, 6] | -67% [-115, -32] | -41% [-86, -8] |
| RL agent vs reactive, at the limit (4/m²) | 62% [47, 75] | 78% [73, 84] | 66% [57, 75] |
| RL agent vs reactive, tuned early trigger | 54% [39, 68] | 72% [65, 79] | 60% [49, 70] |
| RL agent vs rl agent, forecast removed | 26% [8, 45] | 25% [14, 36] | 28% [13, 42] |
| RL agent vs forecast, tuned trigger | 44% [23, 63] | 60% [49, 70] | 49% [35, 63] |
| Simulation search vs no action | 68% [58, 77] | 72% [65, 78] | 72% [64, 79] |
| RL agent vs no action | 76% [67, 85] | 83% [79, 88] | 80% [74, 86] |

## Crowd estimation (step 6)

Mean absolute error in people/m². Dense = zones truly at or above 2/m².

| Scenario | Raw camera count | Twin estimate | Raw, dense zones | Twin estimate, dense zones |
|---|---:|---:|---:|---:|
| Normal evening | 0.026 | 0.023 | 0.74 | 0.61 |
| Festival rush | 0.049 | 0.041 | 0.98 | 0.70 |
| Late platform change | 0.045 | 0.039 | 0.94 | 0.71 |
| Two crowded trains together | 0.042 | 0.036 | 0.89 | 0.72 |
| Long delay | 0.045 | 0.040 | 1.00 | 0.79 |
| One FOB closed | 0.031 | 0.025 | 1.00 | 0.60 |
| Faulty sensors | 0.068 | 0.050 | 1.44 | 1.06 |

Overall error reduction 17% [15, 18]; in dense zones 26% [21, 31].

## Forecasts on 210 unseen runs (step 7)

Target: highest density in the five minutes ending at the horizon, if controls stay as they are.

| Model | Horizon | Pinball loss | MAE | MAE, dense zones | 80% band coverage | Coverage, dense zones | Danger caught by upper bound | Precision of upper bound |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Last value | 5 min | 0.0512 | 0.131 | 2.09 | 80% | 25% | 61% | 66% |
| Last value | 10 min | 0.0640 | 0.170 | 2.69 | 80% | 11% | 34% | 48% |
| Last value | 15 min | 0.0672 | 0.181 | 2.85 | 80% | 8% | 24% | 35% |
| Twin rollout (physics only) | 5 min | 0.0275 | 0.076 | 0.95 | 80% | 59% | 75% | 65% |
| Twin rollout (physics only) | 10 min | 0.0283 | 0.078 | 1.08 | 81% | 57% | 69% | 59% |
| Twin rollout (physics only) | 15 min | 0.0287 | 0.078 | 1.18 | 81% | 56% | 64% | 57% |
| Gradient boosting, no twin input | 5 min | 0.0285 | 0.090 | 1.85 | 83% | 48% | 73% | 60% |
| Gradient boosting, no twin input | 10 min | 0.0319 | 0.101 | 2.57 | 82% | 40% | 57% | 46% |
| Gradient boosting, no twin input | 15 min | 0.0331 | 0.104 | 2.83 | 83% | 40% | 51% | 43% |
| Gradient boosting | 5 min | 0.0215 | 0.066 | 1.22 | 83% | 63% | 81% | 61% |
| Gradient boosting | 10 min | 0.0229 | 0.070 | 1.44 | 83% | 60% | 74% | 52% |
| Gradient boosting | 15 min | 0.0234 | 0.071 | 1.44 | 83% | 59% | 70% | 50% |
| Spatio-temporal GNN | 5 min | 0.0197 | 0.061 | 0.78 | 81% | 70% | 89% | 52% |
| Spatio-temporal GNN | 10 min | 0.0211 | 0.066 | 0.90 | 82% | 70% | 88% | 40% |
| Spatio-temporal GNN | 15 min | 0.0223 | 0.070 | 0.96 | 82% | 69% | 87% | 37% |

## Warning time and alarms

Measured on evenings where nobody acts, so that a prevented crush is not counted as a false alarm. An event is a zone reaching 4/m² after 10 quiet minutes.

| Alarm | Events | Missed or no warning | Mean warning time (min) | Alarms | False alarms |
|---|---:|---:|---:|---:|---:|
| Current estimate at 4/m² | 454 | 96% | 3.0 | 502 | 20% |
| Current estimate at 3/m² | 454 | 82% | 1.7 | 785 | 45% |
| Current estimate at 2/m² | 454 | 52% | 1.5 | 2203 | 78% |
| Last value, upper bound | 454 | 69% | 1.5 | 1241 | 64% |
| Twin rollout, upper bound | 454 | 26% | 12.0 | 1195 | 69% |
| Gradient boosting, upper bound | 454 | 19% | 12.5 | 1534 | 77% |
| Gradient boosting, median | 454 | 57% | 10.4 | 703 | 43% |
| GNN, upper bound | 454 | 9% | 13.8 | 1762 | 82% |
| GNN, median | 454 | 27% | 12.8 | 774 | 55% |

## Changed passenger behaviour

Person-minutes above the limit when the station behaves differently from what every model was trained on.

| Policy | Only 30% follow directions | Stairs carry 25% fewer people | 25% more passengers | People react much faster | 60% ignore coach-by-coach calls |
|---|---:|---:|---:|---:|---:|
| No action | 4,309 [3,440, 5,229] | 4,667 [3,524, 5,981] | 19,898 [15,278, 25,503] | 5,202 [4,219, 6,200] | 4,309 [3,440, 5,229] |
| Reactive, at the limit (4/m²) | 2,886 [2,307, 3,521] | 2,649 [1,935, 3,440] | 11,666 [7,859, 16,443] | 3,643 [2,977, 4,368] | 2,777 [2,132, 3,506] |
| Reactive, tuned early trigger | 1,806 [1,264, 2,433] | 1,834 [1,219, 2,577] | 10,655 [7,354, 14,719] | 2,555 [1,960, 3,262] | 3,064 [2,209, 4,142] |
| Forecast, tuned trigger | 1,332 [831, 1,934] | 1,060 [611, 1,597] | 7,644 [5,000, 10,736] | 1,632 [1,134, 2,192] | 2,332 [1,646, 3,105] |
| Fixed: always announce coach by coach | 1,875 [794, 3,166] | 1,532 [572, 2,676] | 8,030 [4,793, 11,583] | 1,849 [728, 3,171] | 3,040 [1,740, 4,606] |
| RL agent | 1,880 [797, 3,177] | 1,529 [572, 2,672] | 8,062 [4,801, 11,627] | 1,845 [728, 3,166] | 3,033 [1,729, 4,599] |
| Simulation search | 1,235 [502, 2,222] | 836 [409, 1,355] | 7,109 [4,094, 11,273] | 1,410 [809, 2,148] | 1,924 [1,151, 2,827] |

## Fast simulator against individual people (JuPedSim, step 10)

| Surge | People | Peak landing density, detailed | fast | Stair flow per m per min, detailed | fast | Time for 95% to cross (s), detailed | fast |
|---|---:|---:|---:|---:|---:|---:|---:|
| small surge | 150 | 0.51 | 0.4 | 27.96 | 27.59 | 209 | 220 |
| medium surge | 300 | 1.39 | 1.59 | 47.32 | 45.66 | 206 | 218 |
| large surge | 600 | 4.38 | 5.33 | 51.92 | 32.04 | 298 | 388 |
| medium, staggered | 300 | 0.34 | 0.24 | 18.73 | 16.46 | 469 | 478 |
| large, staggered | 600 | 1.19 | 0.43 | 44.79 | 32.95 | 488 | 479 |

Mean absolute difference: peak density 30.2%, stair flow 16.3%, clearing time 9.0%.
