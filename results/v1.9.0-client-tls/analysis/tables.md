### Median latency, µs

| Case | Arm | Pairs | Value | Added by TLS |
| --- | --- | --- | --- | --- |
| kept-1000 | plain | 10 | 243 (237 to 272) | — |
| kept-1000 | tls | 10 | 261 (244 to 291) | 11 (8 to 20) |
| kept-8000 | plain | 10 | 544 (520 to 555) | — |
| kept-8000 | tls | 10 | 590 (575 to 598) | 46 (34 to 55) |
| kept-large | plain | 10 | 998 (961 to 1401) | — |
| kept-large | tls | 10 | 1145 (1100 to 1400) | 149 (123 to 210) |
| new-200 | plain | 10 | 546 (526 to 737) | — |
| new-200 | tls-full | 10 | 2489 (2442 to 2636) | 1892 (1744 to 2096) |
| new-200 | tls-resumed | 10 | 2527 (2506 to 2554) | 1962 (1809 to 1977) |
| new-400 | plain | 10 | 554 (510 to 651) | — |
| new-400 | tls-full | 10 | 1506 (1504 to 1510) | 979 (852 to 1008) |
| new-400 | tls-resumed | 10 | 1503 (1500 to 1569) | 977 (849 to 1030) |

### P99 latency, µs

| Case | Arm | Pairs | Value | Added by TLS |
| --- | --- | --- | --- | --- |
| kept-1000 | plain | 10 | 424 (401 to 590) | — |
| kept-1000 | tls | 10 | 483 (452 to 586) | 25 (-52 to 69) |
| kept-8000 | plain | 10 | 1243 (1201 to 2139) | — |
| kept-8000 | tls | 10 | 1516 (1314 to 2224) | 112 (26 to 394) |
| kept-large | plain | 10 | 2034 (1824 to 2296) | — |
| kept-large | tls | 10 | 2114 (2058 to 2428) | 138 (68 to 297) |
| new-200 | plain | 10 | 1214 (875 to 1344) | — |
| new-200 | tls-full | 10 | 2860 (2776 to 2906) | 1713 (1532 to 1906) |
| new-200 | tls-resumed | 10 | 2925 (2917 to 2995) | 1792 (1607 to 2050) |
| new-400 | plain | 10 | 1122 (945 to 1411) | — |
| new-400 | tls-full | 10 | 1635 (1584 to 1699) | 570 (304 to 694) |
| new-400 | tls-resumed | 10 | 1642 (1619 to 1718) | 539 (305 to 664) |

### Server CPU per request, µs

| Case | Arm | Pairs | Value | Added by TLS |
| --- | --- | --- | --- | --- |
| kept-1000 | plain | 10 | 175 (172 to 201) | — |
| kept-1000 | tls | 10 | 187 (174 to 212) | 9 (3 to 12) |
| kept-8000 | plain | 10 | 118 (112 to 123) | — |
| kept-8000 | tls | 10 | 123 (116 to 127) | 4 (1 to 7) |
| kept-large | plain | 10 | 895 (878 to 1217) | — |
| kept-large | tls | 10 | 1000 (975 to 1199) | 117 (88 to 137) |
| new-200 | plain | 10 | 311 (297 to 393) | — |
| new-200 | tls-full | 10 | 1136 (1122 to 1156) | 804 (742 to 855) |
| new-200 | tls-resumed | 10 | 1220 (1191 to 1225) | 872 (825 to 915) |
| new-400 | plain | 10 | 315 (293 to 357) | — |
| new-400 | tls-full | 10 | 664 (657 to 669) | 357 (300 to 380) |
| new-400 | tls-resumed | 10 | 693 (685 to 733) | 390 (327 to 423) |

