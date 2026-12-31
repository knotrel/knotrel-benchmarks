### Median latency, µs

| Case | Arm | Pairs | Value | Added by TLS |
| --- | --- | --- | --- | --- |
| kept-1000 | plain | 10 | 243 (237 to 272) | — |
| kept-1000 | tls | 10 | 255 (244 to 289) | 10 (1 to 20) |
| kept-8000 | plain | 10 | 544 (520 to 555) | — |
| kept-8000 | tls | 10 | 590 (575 to 598) | 46 (34 to 55) |
| kept-large | plain | 10 | 998 (961 to 1401) | — |
| kept-large | tls | 10 | 1145 (1100 to 1400) | 149 (123 to 210) |
| new-200 | plain | 10 | 542 (506 to 709) | — |
| new-200 | tls-full | 10 | 2586 (2463 to 2636) | 2017 (1828 to 2114) |
| new-200 | tls-resumed | 10 | 2509 (2506 to 2548) | 1967 (1835 to 1998) |
| new-400 | plain | 10 | 529 (499 to 641) | — |
| new-400 | tls-full | 10 | 1507 (1504 to 1510) | 995 (863 to 1032) |
| new-400 | tls-resumed | 10 | 1504 (1501 to 1569) | 991 (861 to 1056) |

### P99 latency, µs

| Case | Arm | Pairs | Value | Added by TLS |
| --- | --- | --- | --- | --- |
| kept-1000 | plain | 10 | 424 (401 to 590) | — |
| kept-1000 | tls | 10 | 474 (434 to 583) | 25 (-100 to 69) |
| kept-8000 | plain | 10 | 1243 (1201 to 2139) | — |
| kept-8000 | tls | 10 | 1516 (1314 to 2224) | 112 (26 to 394) |
| kept-large | plain | 10 | 2034 (1824 to 2296) | — |
| kept-large | tls | 10 | 2114 (2058 to 2428) | 138 (68 to 297) |
| new-200 | plain | 10 | 1041 (859 to 1344) | — |
| new-200 | tls-full | 10 | 2851 (2776 to 2898) | 1795 (1532 to 1975) |
| new-200 | tls-resumed | 10 | 2922 (2915 to 2957) | 1902 (1607 to 2050) |
| new-400 | plain | 10 | 1056 (875 to 1198) | — |
| new-400 | tls-full | 10 | 1607 (1577 to 1686) | 638 (484 to 708) |
| new-400 | tls-resumed | 10 | 1642 (1596 to 1709) | 584 (520 to 721) |

### Server CPU per request, µs

| Case | Arm | Pairs | Value | Added by TLS |
| --- | --- | --- | --- | --- |
| kept-1000 | plain | 10 | 175 (172 to 201) | — |
| kept-1000 | tls | 10 | 185 (174 to 211) | 9 (-0 to 12) |
| kept-8000 | plain | 10 | 118 (112 to 123) | — |
| kept-8000 | tls | 10 | 123 (116 to 127) | 4 (1 to 7) |
| kept-large | plain | 10 | 895 (878 to 1217) | — |
| kept-large | tls | 10 | 1000 (975 to 1199) | 117 (88 to 137) |
| new-200 | plain | 10 | 306 (290 to 387) | — |
| new-200 | tls-full | 10 | 1142 (1123 to 1156) | 832 (750 to 858) |
| new-200 | tls-resumed | 10 | 1217 (1189 to 1224) | 898 (825 to 920) |
| new-400 | plain | 10 | 303 (288 to 350) | — |
| new-400 | tls-full | 10 | 667 (661 to 669) | 369 (318 to 389) |
| new-400 | tls-resumed | 10 | 696 (690 to 733) | 398 (343 to 432) |

