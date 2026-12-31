# Results

Everything here is simulated unless it says otherwise. Brackets are 95% bootstrap intervals.

## All six crowded scenarios (40 unseen evenings each)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,716 [1,532, 1,922] | 1,583 [1,469, 1,697] | 7.8 [7.1, 8.5] | 5.62 [5.51, 5.73] | 73 [70, 77] | 0.12 [0.11, 0.14] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 1,489 [1,323, 1,669] | 1,500 [1,391, 1,614] | 6.6 [6.0, 7.2] | 5.50 [5.40, 5.60] | 72 [69, 76] | 0.14 [0.12, 0.15] | 6.7 | 0.1 |
| Feedback gating (published method) | 1,620 [1,440, 1,816] | 1,518 [1,412, 1,627] | 7.4 [6.8, 8.1] | 5.60 [5.50, 5.71] | 76 [73, 80] | 0.21 [0.19, 0.23] | 6.1 | 0.1 |
| Reactive, tuned | 1,489 [1,323, 1,669] | 1,500 [1,391, 1,614] | 6.6 [6.0, 7.2] | 5.50 [5.40, 5.60] | 72 [69, 76] | 0.14 [0.12, 0.15] | 6.7 | 0.1 |
| Forecast rule, tuned | 1,010 [855, 1,183] | 878 [782, 977] | 4.4 [3.9, 5.1] | 5.04 [4.90, 5.18] | 70 [67, 73] | 0.20 [0.17, 0.23] | 10.0 | 0.1 |
| Habit: coach-by-coach calls | 673 [511, 866] | 421 [342, 505] | 2.7 [2.2, 3.4] | 4.33 [4.14, 4.52] | 68 [65, 71] | 0.04 [0.03, 0.05] | 1.0 | 0.0 |
| Habit + reactive, tuned | 496 [388, 617] | 374 [307, 449] | 2.1 [1.7, 2.5] | 4.29 [4.11, 4.47] | 67 [64, 70] | 0.06 [0.04, 0.07] | 2.8 | 0.1 |
| Habit + forecast, tuned | 673 [508, 872] | 424 [346, 510] | 2.6 [2.1, 3.2] | 4.35 [4.16, 4.53] | 67 [64, 71] | 0.10 [0.08, 0.13] | 3.6 | 0.2 |
| RL agent | 674 [512, 868] | 421 [342, 506] | 2.7 [2.2, 3.4] | 4.33 [4.14, 4.52] | 68 [65, 71] | 0.04 [0.03, 0.05] | 2.0 | 2.0 |
| Search on one twin | 416 [313, 540] | 366 [291, 455] | 1.8 [1.4, 2.3] | 4.10 [3.94, 4.27] | 52 [49, 56] | 0.17 [0.13, 0.21] | 12.1 | 37.4 |
| Search on the twin ensemble | 397 [303, 505] | 354 [280, 440] | 1.8 [1.4, 2.3] | 4.07 [3.91, 4.23] | 50 [47, 54] | 0.14 [0.10, 0.18] | 11.0 | 40.1 |
| Search, forecast removed | 626 [510, 761] | 598 [520, 687] | 2.9 [2.5, 3.5] | 4.69 [4.56, 4.83] | 54 [51, 58] | 0.12 [0.09, 0.15] | 8.3 | 13.6 |
| Habit + ensemble search | 448 [325, 600] | 360 [288, 440] | 1.9 [1.5, 2.5] | 4.06 [3.89, 4.23] | 49 [46, 52] | 0.14 [0.11, 0.18] | 11.1 | 40.9 |
| Search with perfect knowledge | 294 [209, 395] | 259 [198, 331] | 1.4 [1.0, 1.8] | 3.82 [3.67, 3.97] | 43 [40, 47] | 0.15 [0.11, 0.19] | 7.5 | 24.5 |

## Normal evening (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 9 [0, 26] | 19 [0, 56] | 0.1 [0.0, 0.1] | 2.65 [2.44, 2.88] | 33 [29, 38] | 0.01 [0.01, 0.01] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 9 [0, 26] | 19 [0, 56] | 0.1 [0.0, 0.1] | 2.65 [2.44, 2.88] | 33 [29, 38] | 0.01 [0.01, 0.01] | 0.0 | 0.1 |
| Feedback gating (published method) | 9 [0, 26] | 19 [0, 56] | 0.1 [0.0, 0.1] | 2.65 [2.44, 2.88] | 33 [29, 38] | 0.01 [0.01, 0.01] | 0.3 | 0.1 |
| Reactive, tuned | 9 [0, 26] | 19 [0, 56] | 0.1 [0.0, 0.1] | 2.65 [2.44, 2.88] | 33 [29, 38] | 0.01 [0.01, 0.01] | 0.0 | 0.1 |
| Forecast rule, tuned | 9 [0, 26] | 19 [0, 56] | 0.1 [0.0, 0.1] | 2.64 [2.42, 2.87] | 33 [29, 38] | 0.01 [0.01, 0.01] | 0.1 | 0.1 |
| Habit: coach-by-coach calls | 0 [0, 0] | 0 [0, 0] | 0.0 [0.0, 0.0] | 1.75 [1.64, 1.89] | 33 [29, 38] | 0.00 [0.00, 0.00] | 1.0 | 0.0 |
| Habit + reactive, tuned | 0 [0, 0] | 0 [0, 0] | 0.0 [0.0, 0.0] | 1.75 [1.64, 1.89] | 33 [29, 38] | 0.00 [0.00, 0.00] | 1.0 | 0.1 |
| Habit + forecast, tuned | 0 [0, 0] | 0 [0, 0] | 0.0 [0.0, 0.0] | 1.75 [1.64, 1.89] | 33 [29, 38] | 0.00 [0.00, 0.00] | 1.0 | 0.1 |
| RL agent | 0 [0, 0] | 0 [0, 0] | 0.0 [0.0, 0.0] | 1.76 [1.64, 1.89] | 33 [29, 38] | 0.00 [0.00, 0.00] | 2.0 | 1.6 |
| Search on one twin | 1 [0, 4] | 5 [0, 16] | 0.0 [0.0, 0.0] | 2.32 [2.13, 2.52] | 32 [27, 36] | 0.01 [0.00, 0.01] | 1.9 | 5.5 |
| Search on the twin ensemble | 1 [0, 4] | 5 [0, 16] | 0.0 [0.0, 0.0] | 2.34 [2.15, 2.54] | 32 [28, 36] | 0.01 [0.00, 0.01] | 1.1 | 4.5 |
| Search, forecast removed | 3 [0, 7] | 10 [0, 26] | 0.0 [0.0, 0.1] | 2.61 [2.42, 2.82] | 33 [29, 37] | 0.01 [0.01, 0.01] | 0.5 | 0.8 |
| Habit + ensemble search | 0 [0, 0] | 0 [0, 0] | 0.0 [0.0, 0.0] | 1.77 [1.65, 1.90] | 32 [27, 36] | 0.00 [0.00, 0.00] | 1.8 | 8.2 |
| Search with perfect knowledge | 0 [0, 0] | 0 [0, 0] | 0.0 [0.0, 0.0] | 2.32 [2.16, 2.48] | 30 [26, 34] | 0.01 [0.01, 0.01] | 0.7 | 3.2 |

## Festival rush (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 2,317 [1,739, 2,973] | 2,098 [1,731, 2,483] | 10.3 [8.1, 12.7] | 5.76 [5.50, 6.01] | 96 [85, 106] | 0.16 [0.12, 0.20] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 1,956 [1,508, 2,473] | 1,938 [1,593, 2,302] | 8.2 [6.6, 9.8] | 5.67 [5.40, 5.92] | 93 [83, 103] | 0.16 [0.12, 0.22] | 8.4 | 0.1 |
| Feedback gating (published method) | 2,178 [1,632, 2,823] | 1,998 [1,651, 2,364] | 9.8 [7.7, 12.1] | 5.75 [5.48, 6.00] | 100 [89, 113] | 0.30 [0.23, 0.37] | 7.8 | 0.1 |
| Reactive, tuned | 1,956 [1,508, 2,473] | 1,938 [1,593, 2,302] | 8.2 [6.6, 9.8] | 5.67 [5.40, 5.92] | 93 [83, 103] | 0.16 [0.12, 0.22] | 8.4 | 0.1 |
| Forecast rule, tuned | 1,410 [959, 1,968] | 1,172 [908, 1,465] | 6.0 [4.5, 8.0] | 5.21 [4.90, 5.53] | 89 [79, 98] | 0.27 [0.19, 0.35] | 13.2 | 0.2 |
| Habit: coach-by-coach calls | 968 [550, 1,473] | 694 [453, 964] | 4.1 [2.5, 5.9] | 4.86 [4.42, 5.29] | 87 [77, 96] | 0.05 [0.03, 0.08] | 1.0 | 0.0 |
| Habit + reactive, tuned | 716 [414, 1,080] | 631 [404, 885] | 3.2 [2.0, 4.6] | 4.82 [4.42, 5.23] | 85 [76, 94] | 0.07 [0.04, 0.10] | 3.6 | 0.1 |
| Habit + forecast, tuned | 1,224 [608, 2,103] | 762 [502, 1,062] | 4.6 [2.8, 6.8] | 4.93 [4.51, 5.34] | 88 [78, 98] | 0.17 [0.09, 0.29] | 4.8 | 0.1 |
| RL agent | 968 [548, 1,476] | 692 [452, 962] | 4.1 [2.5, 5.9] | 4.85 [4.42, 5.29] | 87 [77, 96] | 0.05 [0.03, 0.08] | 2.0 | 2.1 |
| Search on one twin | 549 [243, 945] | 566 [315, 873] | 2.7 [1.3, 4.5] | 4.25 [3.92, 4.59] | 70 [57, 87] | 0.27 [0.12, 0.47] | 16.0 | 49.4 |
| Search on the twin ensemble | 579 [278, 971] | 607 [326, 957] | 3.0 [1.5, 5.0] | 4.23 [3.88, 4.60] | 65 [51, 83] | 0.26 [0.11, 0.43] | 14.7 | 40.8 |
| Search, forecast removed | 803 [429, 1,288] | 758 [493, 1,070] | 3.7 [2.2, 5.5] | 4.82 [4.48, 5.16] | 64 [52, 79] | 0.19 [0.09, 0.31] | 11.7 | 17.5 |
| Habit + ensemble search | 649 [337, 1,043] | 622 [382, 910] | 3.1 [1.8, 4.7] | 4.35 [3.99, 4.74] | 59 [48, 71] | 0.24 [0.12, 0.38] | 15.1 | 56.8 |
| Search with perfect knowledge | 432 [107, 890] | 385 [144, 706] | 2.1 [0.6, 4.1] | 3.88 [3.59, 4.21] | 46 [40, 53] | 0.16 [0.08, 0.27] | 9.9 | 29.0 |

## Late platform change (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,600 [1,155, 2,152] | 1,424 [1,193, 1,674] | 7.1 [5.4, 9.1] | 5.60 [5.32, 5.87] | 66 [59, 73] | 0.10 [0.08, 0.13] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 1,396 [979, 1,925] | 1,334 [1,094, 1,597] | 6.1 [4.6, 7.9] | 5.44 [5.18, 5.70] | 65 [59, 73] | 0.10 [0.08, 0.13] | 5.6 | 0.1 |
| Feedback gating (published method) | 1,476 [1,103, 1,916] | 1,367 [1,150, 1,601] | 6.9 [5.2, 8.7] | 5.58 [5.29, 5.85] | 67 [60, 75] | 0.17 [0.14, 0.21] | 4.9 | 0.1 |
| Reactive, tuned | 1,396 [979, 1,925] | 1,334 [1,094, 1,597] | 6.1 [4.6, 7.9] | 5.44 [5.18, 5.70] | 65 [59, 73] | 0.10 [0.08, 0.13] | 5.6 | 0.1 |
| Forecast rule, tuned | 1,014 [667, 1,415] | 763 [573, 969] | 4.3 [2.9, 5.8] | 5.14 [4.78, 5.49] | 62 [56, 68] | 0.16 [0.11, 0.22] | 9.0 | 0.1 |
| Habit: coach-by-coach calls | 546 [225, 964] | 324 [168, 515] | 2.4 [1.0, 4.1] | 4.20 [3.77, 4.68] | 61 [55, 67] | 0.03 [0.02, 0.05] | 1.0 | 0.0 |
| Habit + reactive, tuned | 390 [177, 659] | 277 [147, 438] | 1.6 [0.8, 2.7] | 4.15 [3.73, 4.61] | 60 [54, 67] | 0.04 [0.02, 0.06] | 2.6 | 0.1 |
| Habit + forecast, tuned | 447 [209, 737] | 306 [169, 473] | 2.0 [0.9, 3.4] | 4.24 [3.81, 4.69] | 60 [55, 66] | 0.07 [0.04, 0.12] | 3.1 | 0.1 |
| RL agent | 547 [225, 966] | 325 [168, 518] | 2.4 [1.0, 4.2] | 4.21 [3.77, 4.68] | 61 [55, 67] | 0.03 [0.02, 0.05] | 2.0 | 2.2 |
| Search on one twin | 423 [168, 763] | 342 [145, 622] | 1.9 [0.7, 3.4] | 4.05 [3.65, 4.46] | 48 [43, 52] | 0.10 [0.03, 0.23] | 11.7 | 37.7 |
| Search on the twin ensemble | 355 [162, 590] | 254 [126, 414] | 1.5 [0.7, 2.5] | 4.09 [3.66, 4.55] | 44 [39, 48] | 0.07 [0.03, 0.13] | 9.7 | 42.6 |
| Search, forecast removed | 596 [351, 889] | 555 [379, 753] | 2.7 [1.6, 3.9] | 4.69 [4.38, 5.01] | 50 [45, 56] | 0.06 [0.04, 0.09] | 7.8 | 13.3 |
| Habit + ensemble search | 309 [144, 501] | 244 [127, 383] | 1.2 [0.6, 2.1] | 4.01 [3.57, 4.47] | 45 [40, 51] | 0.08 [0.02, 0.18] | 9.9 | 41.9 |
| Search with perfect knowledge | 184 [71, 325] | 162 [79, 261] | 0.8 [0.4, 1.4] | 3.68 [3.32, 4.09] | 39 [33, 47] | 0.10 [0.05, 0.17] | 7.0 | 24.7 |

## Two crowded trains together (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,892 [1,346, 2,485] | 1,442 [1,204, 1,670] | 7.6 [6.0, 9.3] | 5.69 [5.40, 5.96] | 67 [60, 74] | 0.12 [0.09, 0.15] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 1,548 [1,069, 2,080] | 1,373 [1,133, 1,602] | 6.0 [4.7, 7.4] | 5.42 [5.16, 5.67] | 67 [60, 74] | 0.10 [0.07, 0.13] | 5.7 | 0.1 |
| Feedback gating (published method) | 1,770 [1,229, 2,464] | 1,351 [1,129, 1,564] | 7.2 [5.6, 8.9] | 5.68 [5.40, 5.95] | 70 [63, 78] | 0.23 [0.17, 0.29] | 4.7 | 0.1 |
| Reactive, tuned | 1,548 [1,069, 2,080] | 1,373 [1,133, 1,602] | 6.0 [4.7, 7.4] | 5.42 [5.16, 5.67] | 67 [60, 74] | 0.10 [0.07, 0.13] | 5.7 | 0.1 |
| Forecast rule, tuned | 828 [427, 1,293] | 653 [461, 851] | 3.3 [2.0, 4.8] | 4.77 [4.44, 5.11] | 63 [57, 70] | 0.15 [0.10, 0.20] | 9.4 | 0.1 |
| Habit: coach-by-coach calls | 716 [271, 1,271] | 383 [208, 563] | 2.5 [1.1, 4.0] | 4.08 [3.63, 4.53] | 63 [56, 69] | 0.04 [0.02, 0.07] | 1.0 | 0.0 |
| Habit + reactive, tuned | 467 [192, 809] | 334 [182, 504] | 1.8 [0.8, 2.8] | 4.03 [3.60, 4.45] | 62 [56, 69] | 0.04 [0.02, 0.06] | 2.6 | 0.1 |
| Habit + forecast, tuned | 567 [194, 1,038] | 344 [181, 527] | 1.9 [0.8, 3.2] | 4.00 [3.60, 4.42] | 62 [55, 68] | 0.09 [0.05, 0.14] | 3.7 | 0.2 |
| RL agent | 718 [272, 1,278] | 386 [208, 569] | 2.5 [1.1, 4.0] | 4.08 [3.63, 4.53] | 63 [56, 70] | 0.04 [0.02, 0.07] | 2.0 | 2.3 |
| Search on one twin | 256 [118, 413] | 258 [128, 398] | 1.1 [0.5, 1.7] | 3.90 [3.53, 4.30] | 54 [46, 64] | 0.23 [0.12, 0.36] | 11.9 | 32.5 |
| Search on the twin ensemble | 277 [134, 440] | 275 [137, 432] | 1.4 [0.7, 2.2] | 3.89 [3.53, 4.26] | 52 [44, 62] | 0.19 [0.09, 0.31] | 10.1 | 40.0 |
| Search, forecast removed | 639 [349, 997] | 527 [351, 717] | 2.8 [1.8, 3.9] | 4.75 [4.42, 5.09] | 55 [47, 64] | 0.14 [0.07, 0.24] | 7.1 | 14.0 |
| Habit + ensemble search | 280 [86, 539] | 243 [118, 382] | 1.2 [0.5, 1.9] | 3.76 [3.40, 4.16] | 50 [42, 59] | 0.18 [0.07, 0.31] | 10.7 | 38.0 |
| Search with perfect knowledge | 238 [100, 398] | 260 [129, 398] | 1.3 [0.6, 2.0] | 3.74 [3.38, 4.11] | 44 [37, 51] | 0.18 [0.08, 0.30] | 7.0 | 23.1 |

## Long delay (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,183 [898, 1,494] | 1,260 [1,021, 1,518] | 5.8 [4.5, 7.2] | 5.34 [5.08, 5.59] | 65 [59, 71] | 0.09 [0.07, 0.11] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 984 [726, 1,268] | 1,172 [949, 1,417] | 4.8 [3.7, 6.0] | 5.26 [5.01, 5.50] | 65 [59, 71] | 0.10 [0.07, 0.13] | 4.7 | 0.1 |
| Feedback gating (published method) | 1,118 [855, 1,401] | 1,205 [988, 1,438] | 5.5 [4.4, 6.8] | 5.33 [5.07, 5.57] | 68 [62, 74] | 0.16 [0.13, 0.20] | 5.0 | 0.1 |
| Reactive, tuned | 984 [726, 1,268] | 1,172 [949, 1,417] | 4.8 [3.7, 6.0] | 5.26 [5.01, 5.50] | 65 [59, 71] | 0.10 [0.07, 0.13] | 4.7 | 0.1 |
| Forecast rule, tuned | 646 [390, 933] | 605 [408, 829] | 3.1 [1.9, 4.3] | 4.68 [4.29, 5.06] | 62 [56, 68] | 0.13 [0.09, 0.17] | 8.1 | 0.1 |
| Habit: coach-by-coach calls | 363 [162, 607] | 298 [144, 486] | 1.6 [0.8, 2.8] | 3.88 [3.42, 4.35] | 61 [56, 67] | 0.03 [0.02, 0.04] | 1.0 | 0.0 |
| Habit + reactive, tuned | 264 [111, 455] | 260 [125, 424] | 1.1 [0.5, 1.9] | 3.81 [3.38, 4.23] | 62 [57, 68] | 0.03 [0.02, 0.05] | 2.3 | 0.1 |
| Habit + forecast, tuned | 413 [186, 673] | 304 [156, 479] | 1.6 [0.8, 2.7] | 3.94 [3.47, 4.42] | 61 [56, 67] | 0.06 [0.03, 0.10] | 2.8 | 0.2 |
| RL agent | 363 [162, 606] | 297 [144, 485] | 1.6 [0.8, 2.8] | 3.88 [3.42, 4.35] | 61 [56, 67] | 0.02 [0.02, 0.04] | 2.0 | 2.0 |
| Search on one twin | 268 [130, 419] | 269 [144, 406] | 1.2 [0.6, 1.9] | 3.95 [3.56, 4.35] | 45 [41, 50] | 0.12 [0.05, 0.20] | 10.8 | 37.4 |
| Search on the twin ensemble | 227 [74, 426] | 218 [95, 374] | 1.0 [0.3, 1.8] | 3.67 [3.33, 4.03] | 45 [40, 50] | 0.07 [0.02, 0.13] | 9.8 | 39.1 |
| Search, forecast removed | 470 [313, 640] | 565 [400, 743] | 2.5 [1.7, 3.4] | 4.63 [4.33, 4.93] | 52 [46, 58] | 0.08 [0.05, 0.15] | 6.9 | 13.0 |
| Habit + ensemble search | 304 [115, 535] | 275 [119, 464] | 1.4 [0.5, 2.4] | 3.65 [3.27, 4.07] | 44 [40, 49] | 0.09 [0.04, 0.14] | 9.5 | 40.0 |
| Search with perfect knowledge | 146 [33, 293] | 142 [37, 273] | 0.6 [0.1, 1.3] | 3.43 [3.13, 3.79] | 42 [34, 52] | 0.13 [0.04, 0.24] | 7.2 | 25.6 |

## One FOB closed (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,555 [1,236, 1,916] | 1,478 [1,284, 1,691] | 7.4 [6.2, 8.8] | 5.68 [5.42, 5.92] | 58 [52, 64] | 0.16 [0.14, 0.19] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 1,577 [1,254, 1,947] | 1,497 [1,304, 1,713] | 7.5 [6.2, 8.9] | 5.68 [5.43, 5.92] | 57 [51, 63] | 0.25 [0.20, 0.30] | 8.9 | 0.1 |
| Feedback gating (published method) | 1,539 [1,226, 1,890] | 1,468 [1,278, 1,672] | 7.3 [6.2, 8.7] | 5.66 [5.41, 5.90] | 59 [53, 65] | 0.22 [0.18, 0.26] | 6.9 | 0.1 |
| Reactive, tuned | 1,577 [1,254, 1,947] | 1,497 [1,304, 1,713] | 7.5 [6.2, 8.9] | 5.68 [5.43, 5.92] | 57 [51, 63] | 0.25 [0.20, 0.30] | 8.9 | 0.1 |
| Forecast rule, tuned | 1,156 [780, 1,605] | 1,054 [848, 1,269] | 5.1 [3.8, 6.7] | 5.14 [4.85, 5.42] | 57 [50, 64] | 0.27 [0.19, 0.37] | 8.9 | 0.1 |
| Habit: coach-by-coach calls | 839 [353, 1,562] | 430 [254, 638] | 3.0 [1.5, 5.1] | 4.44 [4.05, 4.87] | 54 [47, 62] | 0.07 [0.04, 0.12] | 1.0 | 0.0 |
| Habit + reactive, tuned | 658 [352, 1,027] | 393 [252, 545] | 2.5 [1.5, 3.7] | 4.44 [4.04, 4.86] | 53 [47, 60] | 0.11 [0.07, 0.17] | 3.0 | 0.1 |
| Habit + forecast, tuned | 756 [395, 1,193] | 434 [279, 609] | 2.9 [1.6, 4.4] | 4.49 [4.08, 4.92] | 52 [46, 58] | 0.13 [0.07, 0.21] | 3.5 | 0.1 |
| RL agent | 839 [353, 1,562] | 430 [254, 638] | 3.0 [1.5, 5.1] | 4.44 [4.05, 4.87] | 54 [47, 62] | 0.07 [0.04, 0.12] | 2.0 | 1.2 |
| Search on one twin | 671 [360, 1,033] | 440 [286, 605] | 2.5 [1.5, 3.5] | 4.44 [4.03, 4.86] | 40 [36, 45] | 0.18 [0.12, 0.24] | 8.5 | 20.8 |
| Search on the twin ensemble | 638 [346, 965] | 408 [264, 570] | 2.5 [1.4, 3.6] | 4.47 [4.07, 4.88] | 40 [35, 45] | 0.14 [0.09, 0.19] | 8.3 | 27.0 |
| Search, forecast removed | 690 [419, 991] | 595 [418, 793] | 3.1 [2.0, 4.3] | 4.71 [4.36, 5.09] | 44 [39, 50] | 0.15 [0.11, 0.21] | 5.7 | 8.8 |
| Habit + ensemble search | 776 [327, 1,467] | 422 [253, 626] | 3.0 [1.4, 5.1] | 4.44 [4.05, 4.86] | 41 [36, 48] | 0.17 [0.10, 0.27] | 8.1 | 23.0 |
| Search with perfect knowledge | 523 [264, 835] | 336 [205, 476] | 2.1 [1.2, 3.1] | 4.26 [3.86, 4.68] | 36 [32, 41] | 0.16 [0.10, 0.23] | 5.0 | 13.3 |

## Faulty sensors (40 unseen evenings)

| Policy | Person-min above limit | People exposed | Minutes above limit | Highest density | Missed trains | Wait per person (min) | Actions | Decision (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,751 [1,391, 2,119] | 1,794 [1,504, 2,081] | 8.4 [7.0, 9.8] | 5.65 [5.40, 5.89] | 88 [82, 95] | 0.11 [0.09, 0.13] | 0.0 | 0.0 |
| Reactive at the limit (4/m²) | 1,471 [1,158, 1,802] | 1,688 [1,402, 1,968] | 7.0 [5.7, 8.3] | 5.53 [5.28, 5.77] | 87 [81, 93] | 0.12 [0.09, 0.15] | 7.1 | 0.1 |
| Feedback gating (published method) | 1,640 [1,301, 1,996] | 1,720 [1,450, 1,989] | 7.9 [6.5, 9.3] | 5.62 [5.36, 5.86] | 92 [86, 99] | 0.19 [0.16, 0.23] | 7.1 | 0.1 |
| Reactive, tuned | 1,471 [1,158, 1,802] | 1,688 [1,402, 1,968] | 7.0 [5.7, 8.3] | 5.53 [5.28, 5.77] | 87 [81, 93] | 0.12 [0.09, 0.15] | 7.1 | 0.1 |
| Forecast rule, tuned | 1,008 [734, 1,306] | 1,022 [790, 1,272] | 4.8 [3.5, 6.0] | 5.29 [4.97, 5.59] | 85 [78, 92] | 0.22 [0.15, 0.31] | 11.4 | 0.1 |
| Habit: coach-by-coach calls | 606 [331, 922] | 395 [246, 563] | 2.7 [1.6, 3.9] | 4.49 [4.02, 4.95] | 81 [75, 87] | 0.03 [0.02, 0.05] | 1.0 | 0.0 |
| Habit + reactive, tuned | 478 [285, 689] | 350 [226, 486] | 2.2 [1.4, 3.1] | 4.48 [4.03, 4.93] | 81 [75, 87] | 0.05 [0.03, 0.08] | 2.9 | 0.1 |
| Habit + forecast, tuned | 632 [361, 951] | 392 [248, 549] | 2.7 [1.6, 3.9] | 4.49 [4.01, 4.96] | 82 [75, 88] | 0.10 [0.06, 0.14] | 3.9 | 0.2 |
| RL agent | 609 [333, 930] | 396 [246, 565] | 2.7 [1.6, 3.9] | 4.49 [4.02, 4.95] | 81 [75, 87] | 0.03 [0.02, 0.04] | 2.0 | 2.2 |
| Search on one twin | 328 [142, 561] | 324 [182, 491] | 1.4 [0.7, 2.2] | 4.03 [3.70, 4.38] | 56 [50, 62] | 0.09 [0.05, 0.15] | 13.6 | 46.7 |
| Search on the twin ensemble | 309 [161, 476] | 363 [207, 540] | 1.8 [0.9, 2.6] | 4.06 [3.74, 4.37] | 54 [48, 61] | 0.11 [0.06, 0.18] | 13.2 | 51.3 |
| Search, forecast removed | 555 [315, 860] | 590 [418, 782] | 2.9 [1.8, 4.1] | 4.55 [4.24, 4.86] | 60 [54, 66] | 0.09 [0.05, 0.13] | 10.5 | 14.7 |
| Habit + ensemble search | 368 [186, 599] | 354 [215, 515] | 1.7 [1.0, 2.6] | 4.12 [3.77, 4.47] | 53 [48, 60] | 0.10 [0.05, 0.16] | 13.3 | 45.7 |
| Search with perfect knowledge | 242 [120, 388] | 268 [148, 412] | 1.4 [0.7, 2.2] | 3.90 [3.59, 4.24] | 53 [45, 65] | 0.15 [0.07, 0.25] | 9.0 | 31.6 |

## Planned comparisons over the six crowded scenarios

How much lower the first is than the second on the same evenings; negative means worse. p-values come from a paired sign-flip test, corrected with Holm's method for all 13 comparisons.

| Comparison | Less dangerous crowding | Fewer people exposed | Better / worse evenings | p | p, corrected |
|---|---:|---:|---:|---:|---:|
| Forecast rule vs reacting at the limit | 32% [25, 39] | 41% [38, 45] | 181 / 47 | 0.0001 | 0.0013 |
| Forecast rule vs tuned reacting | 32% [25, 39] | 41% [38, 45] | 181 / 47 | 0.0001 | 0.0013 |
| Forecast vs reacting, both on top of the habit | -36% [-58, -19] | -13% [-21, -6] | 21 / 68 | 0.0001 | 0.0013 |
| Tuned reacting vs published gating | 8% [3, 13] | 1% [-1, 4] | 138 / 85 | 0.0006 | 0.0030 |
| Habit alone vs forecast rule | 33% [22, 44] | 52% [46, 58] | 164 / 36 | 0.0001 | 0.0013 |
| Habit + ensemble search vs best simple method | 10% [-12, 28] | 4% [-8, 15] | 68 / 48 | 0.3575 | 1.0000 |
| Habit + ensemble search vs habit alone | 33% [23, 44] | 14% [6, 22] | 84 / 31 | 0.0001 | 0.0013 |
| Ensemble search vs best simple method | 20% [8, 30] | 5% [-6, 16] | 79 / 39 | 0.0013 | 0.0052 |
| Ensemble search vs one twin | 4% [-12, 18] | 3% [-9, 15] | 57 / 49 | 0.5590 | 1.0000 |
| Ensemble search vs RL | 41% [30, 51] | 16% [6, 25] | 90 / 25 | 0.0001 | 0.0013 |
| RL vs habit alone | -0% [-0, 0] | -0% [-0, 0] | 13 / 15 | 0.3898 | 1.0000 |
| Search: with vs without the forecast | 36% [26, 47] | 41% [32, 50] | 129 / 35 | 0.0001 | 0.0013 |
| Ensemble search vs no action | 77% [72, 82] | 78% [74, 82] | 228 / 7 | 0.0001 | 0.0013 |

## Which assumptions change the conclusions

Person-minutes above the limit, 40 evenings per cell. Bold = lowest. No model was retrained or tuned for these conditions.

| Policy | As assumed | 10% obey coach calls | All obey coach calls | 20% follow directions | Stairs carry 25% less | 20% more people | Double camera error |
|---|---:|---:|---:|---:|---:|---:|---:|
| No action | 1,793 | 1,793 | 1,793 | 1,793 | 2,648 | 5,419 | 1,793 |
| Reactive, tuned | 1,449 | 1,482 | 1,422 | 1,617 | 2,015 | 3,934 | 1,567 |
| Forecast rule, tuned | 662 | 1,512 | 487 | 614 | 941 | 2,651 | 734 |
| Habit: coach-by-coach calls | 389 | 1,518 | 147 | 389 | 557 | 4,774 | 389 |
| Habit + reactive, tuned | 288 | 1,311 | 112 | 354 | **387** | 2,042 | **290** |
| RL agent | 389 | 1,530 | 147 | 389 | 551 | 4,754 | 389 |
| Search on the twin ensemble | 317 | **1,175** | 93 | 315 | 487 | 1,719 | 387 |
| Habit + ensemble search | **232** | 1,236 | **74** | **245** | 389 | **1,482** | 313 |

Ensemble search against the best simple method, per condition (exploratory, no correction):

| Condition | Less dangerous crowding | 95% interval | p |
|---|---:|---:|---:|
| As assumed | -10% | -95 to 32% | 0.736 |
| 10% obey coach calls | 10% | -7 to 24% | 0.297 |
| All obey coach calls | 17% | -157 to 77% | 0.737 |
| 20% follow directions | 11% | -73 to 50% | 0.737 |
| Stairs carry 25% less | -26% | -71 to 7% | 0.160 |
| 20% more people | 16% | -6 to 35% | 0.270 |
| Double camera error | -34% | -182 to 31% | 0.602 |

## Stress tests

Averages over festival and closed-FOB evenings. *Rule broken* counts hard safety rules broken as the system saw things. *Misled* counts orders that were safe by the estimate but not in truth.

| Condition and policy | Passengers | Person-min above limit | Minutes above limit | Exposed | Missed trains | Rule broken | Misled |
|---|---:|---:|---:|---:|---:|---:|---:|
| demand 1.0, no action | 13,314 | 1,607 | 8 | 14% | 73 | 0 | 0 |
| demand 1.0, habit + reactive, tuned | 13,314 | 332 | 2 | 3% | 66 | 0 | 0 |
| demand 1.0, search on the twin ensemble | 13,314 | 325 | 2 | 3% | 52 | 0 | 0 |
| demand 1.0, habit + ensemble search | 13,314 | 261 | 1 | 2% | 53 | 0 | 0 |
| demand 1.25, no action | 16,576 | 6,362 | 22 | 25% | 112 | 0 | 0 |
| demand 1.25, habit + reactive, tuned | 16,576 | 4,096 | 11 | 10% | 98 | 0 | 2 |
| demand 1.25, search on the twin ensemble | 16,576 | 4,675 | 13 | 12% | 105 | 0 | 0 |
| demand 1.25, habit + ensemble search | 16,576 | 4,450 | 11 | 10% | 108 | 0 | 1 |
| demand 1.5, no action | 19,929 | 17,129 | 50 | 37% | 325 | 0 | 0 |
| demand 1.5, habit + reactive, tuned | 19,929 | 11,296 | 30 | 22% | 249 | 0 | 2 |
| demand 1.5, search on the twin ensemble | 19,929 | 11,851 | 29 | 21% | 285 | 0 | 3 |
| demand 1.5, habit + ensemble search | 19,929 | 11,434 | 27 | 20% | 306 | 0 | 3 |
| demand 1.75, no action | 23,211 | 41,472 | 83 | 46% | 1,064 | 0 | 0 |
| demand 1.75, habit + reactive, tuned | 23,211 | 34,382 | 58 | 31% | 862 | 0 | 4 |
| demand 1.75, search on the twin ensemble | 23,211 | 31,152 | 58 | 33% | 890 | 0 | 1 |
| demand 1.75, habit + ensemble search | 23,211 | 26,676 | 56 | 31% | 843 | 0 | 1 |
| demand 2.0, no action | 26,779 | 79,233 | 112 | 51% | 2,217 | 0 | 0 |
| demand 2.0, habit + reactive, tuned | 26,779 | 54,745 | 82 | 40% | 1,592 | 0 | 10 |
| demand 2.0, search on the twin ensemble | 26,779 | 44,557 | 81 | 39% | 1,484 | 0 | 5 |
| demand 2.0, habit + ensemble search | 26,779 | 38,732 | 74 | 36% | 1,586 | 0 | 5 |
| cameras lost 30, no action | 13,314 | 1,607 | 8 | 14% | 73 | 0 | 0 |
| cameras lost 30, habit + reactive, tuned | 13,314 | 361 | 2 | 3% | 66 | 0 | 0 |
| cameras lost 30, search on the twin ensemble | 13,314 | 364 | 2 | 3% | 52 | 0 | 0 |
| cameras lost 30, habit + ensemble search | 13,314 | 312 | 1 | 3% | 51 | 0 | 0 |
| cameras lost 60, no action | 13,314 | 1,607 | 8 | 14% | 73 | 0 | 0 |
| cameras lost 60, habit + reactive, tuned | 13,314 | 357 | 2 | 3% | 66 | 0 | 0 |
| cameras lost 60, search on the twin ensemble | 13,314 | 299 | 1 | 3% | 50 | 0 | 0 |
| cameras lost 60, habit + ensemble search | 13,314 | 297 | 1 | 2% | 50 | 0 | 0 |
| cameras lost 90, no action | 13,314 | 1,607 | 8 | 14% | 73 | 0 | 0 |
| cameras lost 90, habit + reactive, tuned | 13,314 | 362 | 2 | 3% | 66 | 0 | 0 |
| cameras lost 90, search on the twin ensemble | 13,314 | 305 | 1 | 3% | 55 | 0 | 0 |
| cameras lost 90, habit + ensemble search | 13,314 | 301 | 1 | 2% | 55 | 0 | 0 |
| faulty and busy, no action | 16,576 | 6,362 | 22 | 25% | 112 | 0 | 0 |
| faulty and busy, habit + reactive, tuned | 16,576 | 3,931 | 11 | 10% | 97 | 0 | 2 |
| faulty and busy, search on the twin ensemble | 16,576 | 3,831 | 11 | 11% | 106 | 0 | 1 |
| faulty and busy, habit + ensemble search | 16,576 | 3,976 | 10 | 10% | 97 | 0 | 1 |
| everything, no action | 16,576 | 8,224 | 29 | 28% | 159 | 0 | 0 |
| everything, habit + reactive, tuned | 16,576 | 7,164 | 23 | 22% | 131 | 0 | 2 |
| everything, search on the twin ensemble | 16,576 | 7,258 | 24 | 23% | 120 | 0 | 2 |
| everything, habit + ensemble search | 16,576 | 7,205 | 24 | 22% | 118 | 0 | 2 |

## Larger station (10 platforms, 53 zones)

| Policy | Passengers | Person-min above limit | People exposed | Missed trains | Decision (ms) |
|---|---:|---:|---:|---:|---:|
| Habit + reactive, tuned | 30,516 | 0 | 0 | 205 | 0.1 |
| Habit + ensemble search | 30,516 | 0 | 0 | 136 | 88.5 |
| No action | 30,516 | 359 | 277 | 212 | 0.0 |
| Search on the twin ensemble | 30,516 | 38 | 62 | 144 | 90.8 |

## Crowd estimation

Mean absolute error in people/m². Camera errors follow those measured on real photos.

| Estimator | Raw camera | Estimate | Raw, dense zones | Estimate, dense zones |
|---|---:|---:|---:|---:|
| 1 twin | 0.0443 | 0.0348 | 0.763 | 0.662 |
| 3 twins | 0.0443 | 0.0312 | 0.763 | 0.603 |

## Forecasts on 140 unseen evenings

*Warned zones* are those whose upper value is at least 2 people/m²; the 80% band should hold 80% there too.

| Model | Horizon | Pinball loss | MAE | MAE, dense | Coverage | Coverage, warned zones | Danger caught by upper value | Precision of upper value |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Last value | 5 min | 0.0542 | 0.139 | 2.18 | 80% | 79% | 35% | 38% |
| Last value | 10 min | 0.0686 | 0.187 | 2.79 | 80% | 68% | 9% | 23% |
| Last value | 15 min | 0.0708 | 0.194 | 2.83 | 80% | 70% | 4% | 11% |
| Twin ensemble rollout | 5 min | 0.0210 | 0.062 | 0.76 | 80% | 80% | 78% | 48% |
| Twin ensemble rollout | 10 min | 0.0215 | 0.063 | 0.89 | 81% | 79% | 76% | 48% |
| Twin ensemble rollout | 15 min | 0.0220 | 0.064 | 0.96 | 81% | 78% | 72% | 49% |
| Gradient boosting, no twin input | 5 min | 0.0309 | 0.098 | 1.90 | 82% | 79% | 58% | 31% |
| Gradient boosting, no twin input | 10 min | 0.0343 | 0.108 | 2.35 | 82% | 79% | 45% | 27% |
| Gradient boosting, no twin input | 15 min | 0.0346 | 0.109 | 2.37 | 82% | 79% | 43% | 25% |
| Gradient boosting, no ensemble spread | 5 min | 0.0195 | 0.060 | 0.85 | 83% | 80% | 80% | 47% |
| Gradient boosting, no ensemble spread | 10 min | 0.0205 | 0.062 | 0.95 | 83% | 80% | 77% | 47% |
| Gradient boosting, no ensemble spread | 15 min | 0.0210 | 0.063 | 1.01 | 83% | 79% | 74% | 46% |
| Gradient boosting | 5 min | 0.0190 | 0.059 | 0.86 | 84% | 81% | 79% | 48% |
| Gradient boosting | 10 min | 0.0200 | 0.062 | 1.00 | 84% | 80% | 77% | 48% |
| Gradient boosting | 15 min | 0.0205 | 0.063 | 1.08 | 84% | 79% | 74% | 49% |
| Graph network | 5 min | 0.0189 | 0.059 | 0.64 | 81% | 80% | 85% | 44% |
| Graph network | 10 min | 0.0201 | 0.062 | 0.74 | 81% | 80% | 82% | 40% |
| Graph network | 15 min | 0.0209 | 0.064 | 0.79 | 81% | 80% | 79% | 39% |

### Unseen conditions

Pinball loss (coverage in warned zones). First column: ordinary unseen evenings.

| Model | New evenings | 30% more people | Stairs carry 25% less | Fast reactions | Almost nobody complies |
|---|---:|---:|---:|---:|---:|
| Last value | 0.0645 | 0.0920 (75%) | 0.0667 (75%) | 0.0749 (74%) | 0.0636 (74%) |
| Twin ensemble rollout | 0.0215 | 0.0337 (78%) | 0.0253 (63%) | 0.0285 (76%) | 0.0318 (65%) |
| Gradient boosting, no twin input | 0.0333 | 0.0491 (75%) | 0.0401 (79%) | 0.0374 (76%) | 0.0326 (71%) |
| Gradient boosting, no ensemble spread | 0.0203 | 0.0323 (72%) | 0.0236 (87%) | 0.0266 (75%) | 0.0292 (54%) |
| Gradient boosting | 0.0198 | 0.0314 (76%) | 0.0235 (76%) | 0.0262 (75%) | 0.0291 (54%) |
| Graph network | 0.0200 | 0.0300 (72%) | 0.0223 (74%) | 0.0249 (77%) | 0.0279 (63%) |

| Scenario left out of training | Graph network without it | Graph network with it | Twin rollout |
|---|---:|---:|---:|
| Late platform change | 0.0228 (76%) | 0.0221 (76%) | 0.0236 (76%) |
| Long delay | 0.0226 (81%) | 0.0222 (82%) | 0.0239 (81%) |
| One FOB closed | 0.0168 (84%) | 0.0139 (81%) | 0.0149 (78%) |

## Fast simulator against individual people (JuPedSim)

| Surge | People | Peak landing density: detailed | fast | Stair flow per m per min: detailed | fast | Time for 95% (s): detailed | fast |
|---|---:|---:|---:|---:|---:|---:|---:|
| small surge | 150 | 0.5 | 0.4 | 28 | 27 | 209 | 225 |
| medium surge | 300 | 1.4 | 1.5 | 47 | 46 | 206 | 222 |
| large surge | 600 | 4.4 | 4.5 | 52 | 40 | 298 | 335 |
| medium, staggered | 300 | 0.3 | 0.2 | 19 | 17 | 469 | 483 |
| large, staggered | 600 | 1.2 | 0.5 | 45 | 33 | 488 | 485 |

Mean absolute difference: peak density 24.9%, stair flow 13.2%, clearing time 6.2%.
Before the queue fix in version 2: 30.2%, 16.3% and 9.0%.
