# Every paired cell of the 1.9.0 comparison (generated)

Written by `scripts/xcomp_v190_report.py` from the analysis named in `ANALYSES.json`. Classes as the analyzer gave them, from the point of view of X.

## G1, 1.9.0

| Cell | X | Y | Unit | X median [interval] | Y median [interval] | Change X vs Y | Interval | Rounds | Coverage | Class | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 M1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.486 [0.469, 0.496] | 0.173 [0.172, 0.174] | +182 % | [+172 %, +186 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 1.27 [1.27, 1.28] | 0.173 [0.172, 0.174] | +640 % | [+632 %, +640 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.715 [0.708, 0.717] | 0.173 [0.172, 0.174] | +313 % | [+311 %, +314 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 9.78e-05 [9.44e-05, 0.0001] | 3.48e-05 [3.46e-05, 3.5e-05] | +182 % | [+172 %, +186 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000257 [0.000256, 0.000257] | 3.48e-05 [3.46e-05, 3.5e-05] | +639 % | [+632 %, +640 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000144 [0.000143, 0.000145] | 3.48e-05 [3.46e-05, 3.5e-05] | +313 % | [+311 %, +314 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,850,000,000] | 66,900,000 [65,600,000, 69,500,000] | +4.14e+03 % | [+3.97e+03 %, +4.23e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 2,880,000,000 [2,860,000,000, 2,950,000,000] | 66,900,000 [65,600,000, 69,500,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 M1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 2,870,000,000 [2,800,000,000, 2,890,000,000] | 66,900,000 [65,600,000, 69,500,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 M1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 4,910 [4,910, 4,910] | 4,910 [4,910, 4,910] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 M1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 4,910 [4,910, 4,910] | 4,910 [4,910, 4,910] | 0 % | [0 %, 0 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 4,910 [4,910, 4,910] | 4,910 [4,910, 4,910] | 0 % | [0 %, 0 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 98 [97, 98] | 57 [56, 57] | +71.9 % | [+70.2 %, +75 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 174 [173, 174] | 57 [56, 57] | +205 % | [+204 %, +209 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 176 [174, 176] | 57 [56, 57] | +209 % | [+205 %, +212 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 136 [134, 136] | 81 [80, 82] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 250 [247, 251] | 81 [80, 82] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 253 [251, 254] | 81 [80, 82] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 170 [163, 176] | 95.5 [95, 99] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 367 [363, 370] | 95.5 [95, 99] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 291 [287, 295] | 95.5 [95, 99] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 96 [95, 96] | 58 [58, 59] | +63.8 % | [+62.7 %, +65.5 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 133 [133, 134] | 58 [58, 59] | +129 % | [+125 %, +131 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 102 [101, 102] | 58 [58, 59] | +74.1 % | [+72.9 %, +75.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 134 [132, 135] | 83 [82, 84] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 203 [202, 204] | 83 [82, 84] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 184 [182, 185] | 83 [82, 84] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 169 [162, 170] | 98 [97, 101] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 287 [284, 294] | 98 [97, 101] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 240 [237, 243] | 98 [97, 101] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 94 [92, 94] | 57.5 [57, 58] | +62.6 % | [+58.6 %, +64.9 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M1 Q-br latency_p50_us | PG-BFS | K-CF-D | µs | 88 [88, 89] | 57.5 [57, 58] | +54.4 % | [+51.7 %, +56.1 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 66 [65, 67] | 57.5 [57, 58] | +14 % | [+13.8 %, +17.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 132 [131, 134] | 81 [81, 82] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p95_us | PG-BFS | K-CF-D | µs | 140 [139, 143] | 81 [81, 82] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 94 [93, 94] | 81 [81, 82] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 163 [159, 176] | 96 [93, 99] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p99_us | PG-BFS | K-CF-D | µs | 183 [181, 186] | 96 [93, 99] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 143 [138, 147] | 96 [93, 99] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p50_us | N4J-CY | K-CF-D | µs | 143 [142, 144] | 59 [58, 59] | +144 % | [+141 %, +147 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M1 Q-ss latency_p50_us | PG-BFS | K-CF-D | µs | 688 [687, 690] | 59 [58, 59] | +1.07e+03 % | [+1.06e+03 %, +1.09e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q-ss latency_p50_us | PG-CTE | K-CF-D | µs | 328 [326, 329] | 59 [58, 59] | +458 % | [+456 %, +466 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 Q-ss latency_p95_us | N4J-CY | K-CF-D | µs | 178 [176, 180] | 83 [82, 84] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p95_us | PG-BFS | K-CF-D | µs | 806 [806, 810] | 83 [82, 84] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p95_us | PG-CTE | K-CF-D | µs | 392 [389, 397] | 83 [82, 84] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p99_us | N4J-CY | K-CF-D | µs | 217 [209, 219] | 99 [98, 101] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p99_us | PG-BFS | K-CF-D | µs | 984 [975, 1,000] | 99 [98, 101] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p99_us | PG-CTE | K-CF-D | µs | 460 [454, 480] | 99 [98, 101] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,990 [3,970, 4,010] | 3,590 [3,550, 3,680] | +11.3 % | [+7.77 %, +12.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 M1 update latency_p50_us | PG-BFS | K-CF-D | µs | 3,990 [2,850, 4,140] | 3,590 [3,550, 3,680] | +8.42 % | [-19.7 %, +15.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,940 [2,990, 4,010] | 3,590 [3,550, 3,680] | +9.07 % | [-15.9 %, +11.7 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M1 update latency_p95_us | N4J-CY | K-CF-D | µs | 9,690 [9,610, 9,860] | 6,560 [6,440, 6,810] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p95_us | PG-BFS | K-CF-D | µs | 9,780 [6,410, 10,000] | 6,560 [6,440, 6,810] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p95_us | PG-CTE | K-CF-D | µs | 9,710 [6,630, 9,750] | 6,560 [6,440, 6,810] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p99_us | N4J-CY | K-CF-D | µs | 13,400 [13,200, 14,300] | 8,480 [8,380, 8,740] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p99_us | PG-BFS | K-CF-D | µs | 14,000 [9,780, 15,000] | 8,480 [8,380, 8,740] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p99_us | PG-CTE | K-CF-D | µs | 13,700 [9,600, 14,400] | 8,480 [8,380, 8,740] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0522 [0.05, 0.0618] | 0.0215 [0.0211, 0.0221] | +144 % | [+134 %, +193 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M2 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0502 [0.0496, 0.0504] | 0.0215 [0.0211, 0.0221] | +133 % | [+133 %, +139 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000137 [0.000131, 0.000162] | 5.63e-05 [5.54e-05, 5.79e-05] | +144 % | [+134 %, +193 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M2 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000132 [0.00013, 0.000132] | 5.63e-05 [5.54e-05, 5.79e-05] | +133 % | [+133 %, +139 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,850,000,000] | 67,100,000 [66,200,000, 69,600,000] | +4.13e+03 % | [+3.97e+03 %, +4.19e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M2 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 2,550,000,000 [2,540,000,000, 2,550,000,000] | 67,100,000 [66,200,000, 69,600,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 M2 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 378 [378, 378] | 378 [378, 378] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 M2 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 378 [378, 378] | 378 [378, 378] | 0 % | [0 %, 0 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 136 [135, 137] | 86.5 [86, 88] | +57.2 % | [+54.5 %, +59.3 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M2 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 227 [225, 229] | 86.5 [86, 88] | +160 % | [+159 %, +166 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 168 [166, 175] | 110 [109, 114] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 386 [380, 408] | 110 [109, 114] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 208 [190, 237] | 123 [119, 129] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 575 [562, 608] | 123 [119, 129] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 134 [133, 134] | 87 [86, 89] | +53.4 % | [+50.6 %, +55.8 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M2 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 146 [146, 147] | 87 [86, 89] | +67.8 % | [+64 %, +70.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 166 [162, 167] | 112 [111, 115] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 291 [289, 294] | 112 [111, 115] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 198 [187, 251] | 124 [121, 128] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 437 [434, 450] | 124 [121, 128] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 132 [130, 133] | 87 [86, 88] | +50.9 % | [+49.4 %, +52.9 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M2 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 100 [100, 101] | 87 [86, 88] | +14.9 % | [+14.8 %, +16.3 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 166 [159, 173] | 112 [110, 114] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 145 [139, 153] | 112 [110, 114] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 204 [181, 224] | 125 [121, 129] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 293 [268, 325] | 125 [121, 129] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-ss latency_p50_us | N4J-CY | K-CF-D | µs | 181 [180, 182] | 87 [87, 89] | +107 % | [+103 %, +109 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M2 Q-ss latency_p50_us | PG-CTE | K-CF-D | µs | 442 [438, 442] | 87 [87, 89] | +407 % | [+397 %, +408 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 Q-ss latency_p95_us | N4J-CY | K-CF-D | µs | 222 [219, 227] | 111 [110, 113] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-ss latency_p95_us | PG-CTE | K-CF-D | µs | 604 [601, 613] | 111 [110, 113] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-ss latency_p99_us | N4J-CY | K-CF-D | µs | 268 [259, 292] | 121 [119, 126] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-ss latency_p99_us | PG-CTE | K-CF-D | µs | 848 [834, 872] | 121 [119, 126] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,440 [3,400, 3,480] | 3,460 [3,440, 3,500] | -1.01 % | [-2.06 %, +0.871 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 M2 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,500 [2,920, 3,540] | 3,460 [3,440, 3,500] | +0.748 % | [-15.6 %, +2.02 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M2 update latency_p95_us | N4J-CY | K-CF-D | µs | 8,040 [7,910, 8,080] | 6,560 [6,210, 6,720] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 update latency_p95_us | PG-CTE | K-CF-D | µs | 8,060 [5,800, 8,210] | 6,560 [6,210, 6,720] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 update latency_p99_us | N4J-CY | K-CF-D | µs | 11,000 [10,800, 11,200] | 8,220 [7,780, 8,890] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 update latency_p99_us | PG-CTE | K-CF-D | µs | 11,000 [7,930, 11,500] | 8,220 [7,780, 8,890] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.05 [0.0451, 0.0542] | 0.0213 [0.0209, 0.0218] | +134 % | [+108 %, +155 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M3 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0261 [0.0261, 0.0264] | 0.0213 [0.0209, 0.0218] | +24.1 % | [+20.2 %, +24.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000157 [0.000141, 0.00017] | 6.67e-05 [6.55e-05, 6.84e-05] | +134 % | [+108 %, +155 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M3 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 8.18e-05 [8.17e-05, 8.25e-05] | 6.67e-05 [6.55e-05, 6.84e-05] | +24.1 % | [+20.3 %, +24.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,850,000,000] | 67,000,000 [65,900,000, 69,600,000] | +4.14e+03 % | [+3.97e+03 %, +4.19e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 M3 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 1,600,000,000 [1,600,000,000, 1,610,000,000] | 67,000,000 [65,900,000, 69,600,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 M3 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 316 [316, 316] | 316 [316, 316] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 M3 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 316 [316, 316] | 316 [316, 316] | 0 % | [0 %, 0 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 154 [153, 158] | 98 [95, 100] | +58.6 % | [+54.5 %, +64.6 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M3 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 336 [333, 342] | 98 [95, 100] | +242 % | [+236 %, +256 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 210 [204, 225] | 120 [118, 130] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 625 [602, 668] | 120 [118, 130] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 234 [231, 339] | 138 [130, 148] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 843 [787, 864] | 138 [130, 148] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 152 [150, 154] | 97.5 [95, 100] | +54.3 % | [+52.5 %, +60 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M3 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 202 [197, 208] | 97.5 [95, 100] | +104 % | [+101 %, +114 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 212 [205, 216] | 122 [120, 127] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 483 [461, 497] | 122 [120, 127] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 241 [223, 291] | 135 [129, 140] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 585 [580, 661] | 135 [129, 140] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 148 [140, 156] | 95.5 [87, 97] | +53.9 % | [+45.8 %, +73.6 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M3 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 132 [129, 134] | 95.5 [87, 97] | +38.1 % | [+34.4 %, +52.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 205 [199, 242] | 115 [114, 116] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 357 [349, 417] | 115 [114, 116] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 265 [219, 383] | 127 [116, 131] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 488 [480, 503] | 127 [116, 131] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-ss latency_p50_us | N4J-CY | K-CF-D | µs | 207 [204, 212] | 99 [99, 102] | +108 % | [+102 %, +110 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 M3 Q-ss latency_p50_us | PG-CTE | K-CF-D | µs | 608 [601, 614] | 99 [99, 102] | +511 % | [+496 %, +520 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 Q-ss latency_p95_us | N4J-CY | K-CF-D | µs | 276 [262, 290] | 121 [116, 128] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-ss latency_p95_us | PG-CTE | K-CF-D | µs | 931 [902, 941] | 121 [116, 128] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-ss latency_p99_us | N4J-CY | K-CF-D | µs | 400 [366, 453] | 140 [131, 144] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-ss latency_p99_us | PG-CTE | K-CF-D | µs | 1,080 [1,050, 1,140] | 140 [131, 144] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 update latency_p50_us | N4J-CY | K-CF-D | µs | 4,490 [4,470, 4,520] | 4,080 [3,960, 4,180] | +10.1 % | [+7.56 %, +13 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 M3 update latency_p50_us | PG-CTE | K-CF-D | µs | 4,410 [3,390, 4,520] | 4,080 [3,960, 4,180] | +8.04 % | [-15.7 %, +11.2 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 M3 update latency_p95_us | N4J-CY | K-CF-D | µs | 11,300 [11,100, 11,300] | 7,390 [7,280, 7,480] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 update latency_p95_us | PG-CTE | K-CF-D | µs | 11,100 [10,200, 11,400] | 7,390 [7,280, 7,480] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 update latency_p99_us | N4J-CY | K-CF-D | µs | 17,000 [16,500, 17,300] | 9,750 [9,660, 10,100] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 update latency_p99_us | PG-CTE | K-CF-D | µs | 17,100 [15,900, 26,600] | 9,750 [9,660, 10,100] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.27 [1.23, 1.27] | 0.347 [0.344, 0.353] | +265 % | [+249 %, +269 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 MH - stack_cores_mean | PG-CTE | K-CF-D | cores | 1.94 [1.93, 1.95] | 0.347 [0.344, 0.353] | +461 % | [+453 %, +466 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 9.6e-05 [9.35e-05, 9.64e-05] | 2.63e-05 [2.61e-05, 2.68e-05] | +265 % | [+249 %, +269 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 MH - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000147 [0.000147, 0.000148] | 2.63e-05 [2.61e-05, 2.68e-05] | +461 % | [+448 %, +466 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,840,000,000 [2,820,000,000, 2,860,000,000] | 67,700,000 [66,900,000, 70,200,000] | +4.1e+03 % | [+3.95e+03 %, +4.15e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 MH - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 2,850,000,000 [2,840,000,000, 2,860,000,000] | 67,700,000 [66,900,000, 70,200,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 MH - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 13,100 [13,100, 13,100] | 13,100 [13,100, 13,100] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 MH - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 13,100 [13,100, 13,100] | 13,100 [13,100, 13,100] | 0 % | [0 %, 0 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 86.5 [85, 88] | 33 [33, 34] | +160 % | [+153 %, +164 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 MH Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 176 [175, 176] | 33 [33, 34] | +433 % | [+415 %, +433 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 198 [197, 201] | 93.5 [91, 98] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 345 [344, 347] | 93.5 [91, 98] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 294 [288, 298] | 120 [119, 141] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 497 [491, 505] | 120 [119, 141] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 84.5 [82, 86] | 34 [34, 35] | +146 % | [+140 %, +150 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 MH Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 98 [97, 98] | 34 [34, 35] | +188 % | [+177 %, +188 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 196 [195, 198] | 94.5 [93, 98] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 233 [232, 235] | 94.5 [93, 98] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 294 [288, 299] | 121 [120, 143] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 335 [331, 336] | 121 [120, 143] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 82 [80, 84] | 34 [33, 35] | +144 % | [+131 %, +148 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 MH Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 47 [47, 47] | 34 [33, 35] | +38.2 % | [+34.3 %, +42.4 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 194 [190, 196] | 93.5 [92, 98] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 137 [136, 138] | 93.5 [92, 98] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 295 [284, 300] | 121 [119, 140] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 217 [209, 223] | 121 [119, 140] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-ss latency_p50_us | N4J-CY | K-CF-D | µs | 136 [133, 136] | 34.5 [34, 35] | +294 % | [+280 %, +300 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 MH Q-ss latency_p50_us | PG-CTE | K-CF-D | µs | 308 [307, 310] | 34.5 [34, 35] | +803 % | [+777 %, +812 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH Q-ss latency_p95_us | N4J-CY | K-CF-D | µs | 250 [246, 250] | 93.5 [92, 98] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-ss latency_p95_us | PG-CTE | K-CF-D | µs | 511 [506, 517] | 93.5 [92, 98] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-ss latency_p99_us | N4J-CY | K-CF-D | µs | 356 [350, 365] | 120 [119, 142] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-ss latency_p99_us | PG-CTE | K-CF-D | µs | 730 [713, 732] | 120 [119, 142] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH update latency_p50_us | N4J-CY | K-CF-D | µs | 89,900 [77,600, 95,300] | 5,160 [5,120, 5,210] | +1.64e+03 % | [+1.4e+03 %, +1.74e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 MH update latency_p50_us | PG-CTE | K-CF-D | µs | 87,600 [77,400, 116,000] | 5,160 [5,120, 5,210] | +1.59e+03 % | [+1.4e+03 %, +2.15e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 MH update latency_p95_us | N4J-CY | K-CF-D | µs | 238,000 [218,000, 262,000] | 11,500 [11,300, 11,600] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH update latency_p95_us | PG-CTE | K-CF-D | µs | 237,000 [212,000, 283,000] | 11,500 [11,300, 11,600] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH update latency_p99_us | N4J-CY | K-CF-D | µs | 293,000 [265,000, 325,000] | 16,000 [15,800, 16,100] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH update latency_p99_us | PG-CTE | K-CF-D | µs | 292,000 [255,000, 335,000] | 16,000 [15,800, 16,100] | - | - | 5/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 R1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.36 [1.31, 1.42] | 0.806 [0.805, 0.811] | +68 % | [+61.5 %, +76.5 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 R1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.784 [0.782, 0.784] | 0.806 [0.805, 0.811] | -2.79 % | [-3.39 %, -2.67 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.906 [0.904, 0.907] | 0.806 [0.805, 0.811] | +12.2 % | [+11.7 %, +12.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000137 [0.000128, 0.000159] | 2.57e-05 [2.57e-05, 2.59e-05] | +432 % | [+396 %, +514 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 R1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000196 [0.000195, 0.000196] | 2.57e-05 [2.57e-05, 2.59e-05] | +659 % | [+656 %, +661 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 9.5e-05 [9.48e-05, 9.57e-05] | 2.57e-05 [2.57e-05, 2.59e-05] | +269 % | [+268 %, +270 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,770,000,000 [2,760,000,000, 2,800,000,000] | 38,700,000 [36,200,000, 41,100,000] | +7.04e+03 % | [+6.72e+03 %, +7.59e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 R1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 135,000,000 [133,000,000, 136,000,000] | 38,700,000 [36,200,000, 41,100,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 R1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 132,000,000 [132,000,000, 135,000,000] | 38,700,000 [36,200,000, 41,100,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 R1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 9,710 [8,840, 10,100] | 30,900 [30,800, 31,000] | -68.6 % | [-71.2 %, -67.4 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 3,950 [3,950, 3,960] | 30,900 [30,800, 31,000] | -87.2 % | [-87.2 %, -87.1 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 9,390 [9,350, 9,410] | 30,900 [30,800, 31,000] | -69.6 % | [-69.6 %, -69.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 80.5 [80, 82] | 31 [31, 31] | +160 % | [+158 %, +165 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 148 [147, 148] | 31 [31, 31] | +377 % | [+374 %, +377 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 106 [106, 106] | 31 [31, 31] | +242 % | [+242 %, +242 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 133 [117, 146] | 37 [37, 37] | +259 % | [+216 %, +295 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 175 [175, 175] | 37 [37, 37] | +373 % | [+373 %, +373 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 158 [157, 159] | 37 [37, 37] | +327 % | [+324 %, +330 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 152 [143, 170] | 47 [47, 47] | +224 % | [+204 %, +262 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 189 [189, 191] | 47 [47, 47] | +302 % | [+302 %, +306 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 169 [168, 170] | 47 [47, 47] | +260 % | [+257 %, +262 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 78 [78, 79] | 31 [31, 32] | +152 % | [+147 %, +155 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 114 [114, 114] | 31 [31, 32] | +268 % | [+256 %, +268 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 46 [45, 46] | 31 [31, 32] | +45.2 % | [+43.8 %, +48.4 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 131 [114, 142] | 38 [37, 38] | +245 % | [+208 %, +274 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 134 [134, 134] | 38 [37, 38] | +253 % | [+253 %, +262 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 85 [85, 85] | 38 [37, 38] | +124 % | [+124 %, +130 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 150 [139, 165] | 48 [48, 48] | +212 % | [+190 %, +244 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 141 [141, 142] | 48 [48, 48] | +194 % | [+194 %, +196 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 104 [104, 105] | 48 [48, 48] | +117 % | [+117 %, +119 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q-ss latency_p50_us | N4J-CY | K-CF-D | µs | 126 [124, 130] | 32 [31, 32] | +294 % | [+294 %, +306 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q-ss latency_p50_us | PG-BFS | K-CF-D | µs | 507 [506, 508] | 32 [31, 32] | +1.48e+03 % | [+1.48e+03 %, +1.49e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q-ss latency_p50_us | PG-CTE | K-CF-D | µs | 179 [178, 180] | 32 [31, 32] | +459 % | [+456 %, +462 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q-ss latency_p95_us | N4J-CY | K-CF-D | µs | 178 [167, 237] | 38 [37, 38] | +370 % | [+339 %, +524 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q-ss latency_p95_us | PG-BFS | K-CF-D | µs | 564 [564, 566] | 38 [37, 38] | +1.39e+03 % | [+1.38e+03 %, +1.42e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q-ss latency_p95_us | PG-CTE | K-CF-D | µs | 198 [197, 199] | 38 [37, 38] | +421 % | [+418 %, +438 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q-ss latency_p99_us | N4J-CY | K-CF-D | µs | 200 [193, 266] | 48 [48, 48] | +317 % | [+302 %, +454 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R1 Q-ss latency_p99_us | PG-BFS | K-CF-D | µs | 597 [596, 603] | 48 [48, 48] | +1.14e+03 % | [+1.14e+03 %, +1.16e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R1 Q-ss latency_p99_us | PG-CTE | K-CF-D | µs | 215 [212, 218] | 48 [48, 48] | +348 % | [+342 %, +354 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 6.1 [6.04, 6.14] | 4.47 [4.46, 4.52] | +35.8 % | [+34.9 %, +37.6 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 R16 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.42 [7.41, 7.43] | 4.47 [4.46, 4.52] | +65.9 % | [+64.2 %, +66.2 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.24 [7.23, 7.26] | 4.47 [4.46, 4.52] | +61.9 % | [+60.1 %, +62.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000134 [0.000132, 0.000137] | 4.15e-05 [4.14e-05, 4.19e-05] | +223 % | [+215 %, +230 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 R16 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000346 [0.000336, 0.00035] | 4.15e-05 [4.14e-05, 4.19e-05] | +736 % | [+705 %, +743 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00021 [0.000208, 0.000212] | 4.15e-05 [4.14e-05, 4.19e-05] | +407 % | [+400 %, +408 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,780,000,000 [2,770,000,000, 2,810,000,000] | 39,700,000 [37,300,000, 42,100,000] | +6.88e+03 % | [+6.58e+03 %, +7.36e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 R16 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 453,000,000 [450,000,000, 454,000,000] | 39,700,000 [37,300,000, 42,100,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 R16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 438,000,000 [437,000,000, 440,000,000] | 39,700,000 [37,300,000, 42,100,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 R16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 45,000 [44,200, 45,100] | 106,000 [106,000, 107,000] | -57.8 % | [-58.5 %, -57.5 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 21,100 [20,900, 21,800] | 106,000 [106,000, 107,000] | -80.1 % | [-80.3 %, -79.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 34,000 [33,600, 34,400] | 106,000 [106,000, 107,000] | -68 % | [-68.5 %, -67.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 287 [283, 293] | 144 [143, 145] | +99.3 % | [+95.9 %, +103 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 165 [155, 169] | 144 [143, 145] | +14.6 % | [+8.33 %, +16.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 234 [231, 237] | 144 [143, 145] | +62.5 % | [+60 %, +64.3 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 642 [629, 683] | 240 [240, 241] | +167 % | [+161 %, +185 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 571 [512, 640] | 240 [240, 241] | +138 % | [+113 %, +167 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 585 [524, 609] | 240 [240, 241] | +144 % | [+118 %, +154 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,310 [1,180, 1,440] | 302 [298, 306] | +331 % | [+291 %, +385 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 7,170 [3,290, 7,900] | 302 [298, 306] | +2.27e+03 % | [+989 %, +2.52e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 5,910 [5,530, 6,090] | 302 [298, 306] | +1.87e+03 % | [+1.73e+03 %, +1.94e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 286 [282, 291] | 144 [144, 145] | +98.3 % | [+94.5 %, +102 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 104 [98, 106] | 144 [144, 145] | -28.3 % | [-31.9 %, -26.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 91 [88, 92] | 144 [144, 145] | -36.8 % | [-38.9 %, -36.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 634 [625, 678] | 240 [240, 242] | +164 % | [+160 %, +183 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 478 [420, 544] | 240 [240, 242] | +99.2 % | [+75 %, +127 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 366 [324, 398] | 240 [240, 242] | +52.5 % | [+35 %, +65.8 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 1,310 [1,180, 1,460] | 302 [299, 305] | +332 % | [+292 %, +389 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 6,280 [3,150, 7,380] | 302 [299, 305] | +1.98e+03 % | [+943 %, +2.34e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 5,410 [5,080, 5,660] | 302 [299, 305] | +1.69e+03 % | [+1.58e+03 %, +1.79e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q-ss latency_p50_us | N4J-CY | K-CF-D | µs | 332 [331, 341] | 145 [144, 145] | +131 % | [+129 %, +135 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q-ss latency_p50_us | PG-BFS | K-CF-D | µs | 869 [790, 881] | 145 [144, 145] | +499 % | [+449 %, +508 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q-ss latency_p50_us | PG-CTE | K-CF-D | µs | 453 [442, 463] | 145 [144, 145] | +215 % | [+205 %, +219 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q-ss latency_p95_us | N4J-CY | K-CF-D | µs | 748 [736, 793] | 240 [240, 242] | +211 % | [+204 %, +230 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q-ss latency_p95_us | PG-BFS | K-CF-D | µs | 1,520 [1,470, 1,590] | 240 [240, 242] | +531 % | [+512 %, +561 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q-ss latency_p95_us | PG-CTE | K-CF-D | µs | 810 [754, 854] | 240 [240, 242] | +236 % | [+214 %, +256 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q-ss latency_p99_us | N4J-CY | K-CF-D | µs | 1,480 [1,380, 1,620] | 302 [299, 305] | +389 % | [+354 %, +441 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 R16 Q-ss latency_p99_us | PG-BFS | K-CF-D | µs | 11,000 [9,400, 12,100] | 302 [299, 305] | +3.58e+03 % | [+3.02e+03 %, +3.9e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 R16 Q-ss latency_p99_us | PG-CTE | K-CF-D | µs | 6,340 [5,740, 6,610] | 302 [299, 305] | +2e+03 % | [+1.8e+03 %, +2.11e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.39 [0.387, 0.401] | 0.0581 [0.0537, 0.0598] | +578 % | [+550 %, +621 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0623 [0.0607, 0.0753] | 0.0581 [0.0537, 0.0598] | +8.88 % | [+1.87 %, +25.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00124 [0.00121, 0.00127] | 0.000164 [0.000153, 0.00017] | +661 % | [+617 %, +691 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000188 [0.000181, 0.000225] | 0.000164 [0.000153, 0.00017] | +16.4 % | [+8.67 %, +32.2 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,810,000,000 [2,790,000,000, 2,830,000,000] | 46,800,000 [41,400,000, 51,100,000] | +5.89e+03 % | [+5.44e+03 %, +6.69e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 165,000,000 [165,000,000, 166,000,000] | 46,800,000 [41,400,000, 51,100,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 U-B1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 311 [302, 314] | 346 [344, 350] | -10.6 % | [-12.2 %, -9.06 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 U-B1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 327 [322, 328] | 346 [344, 350] | -6.33 % | [-6.39 %, -4.79 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 311 [302, 314] | 346 [344, 350] | -10.6 % | [-12.2 %, -9.06 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 U-B1 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 327 [322, 328] | 346 [344, 350] | -6.33 % | [-6.39 %, -4.79 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,020 [3,010, 3,030] | 2,990 [2,990, 3,000] | +0.869 % | [+0.601 %, +1.14 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B1 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,000 [2,980, 3,000] | 2,990 [2,990, 3,000] | +0.267 % | [-0.267 %, +0.334 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 update latency_p95_us | N4J-CY | K-CF-D | µs | 4,050 [4,030, 4,080] | 3,130 [3,110, 3,180] | +29 % | [+28.2 %, +30.2 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 U-B1 update latency_p95_us | PG-CTE | K-CF-D | µs | 4,020 [4,020, 4,840] | 3,130 [3,110, 3,180] | +29.4 % | [+26.8 %, +53 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B1 update latency_p99_us | N4J-CY | K-CF-D | µs | 4,300 [4,210, 4,620] | 4,030 [3,890, 4,040] | +8.15 % | [+4.63 %, +14.3 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B1 update latency_p99_us | PG-CTE | K-CF-D | µs | 4,270 [4,130, 5,080] | 4,030 [3,890, 4,040] | +9.61 % | [+4.98 %, +25.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.536 [0.509, 0.554] | 0.0825 [0.0813, 0.0838] | +554 % | [+516 %, +562 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.125 [0.118, 0.147] | 0.0825 [0.0813, 0.0838] | +52 % | [+43.3 %, +79.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00169 [0.00163, 0.00178] | 0.000265 [0.000253, 0.000272] | +550 % | [+509 %, +565 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000448 [0.000429, 0.000452] | 0.000265 [0.000253, 0.000272] | +67.3 % | [+63.1 %, +73.3 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,820,000,000 [2,800,000,000, 2,850,000,000] | 54,000,000 [52,500,000, 56,700,000] | +5.11e+03 % | [+4.92e+03 %, +5.29e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 162,000,000 [161,000,000, 163,000,000] | 54,000,000 [52,500,000, 56,700,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 U-B16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 308 [299, 314] | 304 [302, 315] | +1.07 % | [-1.21 %, +1.34 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 271 [259, 336] | 304 [302, 315] | -12.4 % | [-14.5 %, +10.1 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 4,920 [4,780, 5,020] | 4,860 [4,830, 5,040] | +1.07 % | [-1.21 %, +1.34 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B16 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 4,340 [4,140, 5,370] | 4,860 [4,830, 5,040] | -12.4 % | [-14.5 %, +10.1 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 batch latency_p50_us | N4J-CY | K-CF-D | µs | 3,020 [3,010, 3,040] | 3,040 [3,020, 3,050] | -0.592 % | [-0.854 %, -0.265 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B16 batch latency_p50_us | PG-CTE | K-CF-D | µs | 3,980 [2,650, 3,990] | 3,040 [3,020, 3,050] | +30.9 % | [-13.1 %, +31.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 batch latency_p95_us | N4J-CY | K-CF-D | µs | 4,040 [4,020, 4,040] | 4,060 [4,040, 4,070] | -0.614 % | [-0.741 %, -0.297 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B16 batch latency_p95_us | PG-CTE | K-CF-D | µs | 4,100 [4,080, 4,420] | 4,060 [4,040, 4,070] | +1.14 % | [+0.393 %, +8.66 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B16 batch latency_p99_us | N4J-CY | K-CF-D | µs | 4,500 [4,110, 4,940] | 4,180 [4,160, 4,200] | +7.69 % | [-1.34 %, +18 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B16 batch latency_p99_us | PG-CTE | K-CF-D | µs | 4,990 [4,960, 5,350] | 4,180 [4,160, 4,200] | +19.6 % | [+19 %, +27.9 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.548 [0.521, 0.564] | 0.202 [0.199, 0.211] | +168 % | [+159 %, +177 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B256 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.374 [0.368, 0.393] | 0.202 [0.199, 0.211] | +88.1 % | [+74.8 %, +90.3 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00301 [0.00287, 0.0031] | 0.000851 [0.000834, 0.000899] | +251 % | [+236 %, +262 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B256 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00192 [0.00188, 0.00195] | 0.000851 [0.000834, 0.000899] | +122 % | [+109 %, +133 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,850,000,000] | 66,600,000 [64,800,000, 70,000,000] | +4.13e+03 % | [+3.93e+03 %, +4.3e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 U-B256 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 189,000,000 [188,000,000, 189,000,000] | 66,600,000 [64,800,000, 70,000,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| fragmented-100000 U-B256 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 178 [177, 179] | 232 [230, 235] | -23.2 % | [-24 %, -22.8 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 U-B256 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 192 [190, 200] | 232 [230, 235] | -16.7 % | [-18.7 %, -13.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 45,600 [45,200, 45,900] | 59,300 [58,800, 60,100] | -23.2 % | [-24 %, -22.8 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 U-B256 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 49,200 [48,700, 51,200] | 59,300 [58,800, 60,100] | -16.7 % | [-18.7 %, -13.5 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 batch latency_p50_us | N4J-CY | K-CF-D | µs | 5,940 [5,920, 5,950] | 4,040 [4,040, 4,050] | +46.8 % | [+46.4 %, +47.2 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 U-B256 batch latency_p50_us | PG-CTE | K-CF-D | µs | 5,010 [5,000, 5,010] | 4,040 [4,040, 4,050] | +23.9 % | [+23.3 %, +24.2 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 batch latency_p95_us | N4J-CY | K-CF-D | µs | 6,120 [6,120, 6,130] | 5,180 [5,150, 5,190] | +18.3 % | [+18 %, +18.9 %] | 6/6 | 96.9 % | SLOWER | - |
| fragmented-100000 U-B256 batch latency_p95_us | PG-CTE | K-CF-D | µs | 6,020 [6,000, 6,030] | 5,180 [5,150, 5,190] | +16.1 % | [+15.8 %, +16.6 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-B256 batch latency_p99_us | N4J-CY | K-CF-D | µs | 6,270 [6,240, 6,360] | 5,760 [5,660, 5,950] | +8.72 % | [+5.98 %, +11 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-B256 batch latency_p99_us | PG-CTE | K-CF-D | µs | 6,970 [6,260, 7,040] | 5,760 [5,660, 5,950] | +19 % | [+8.98 %, +23 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge - rw_after_cut_us | N4J-CY | K-CF-D | µs | 135 [115, 154] | 90 [62, 114] | +58.1 % | [+8.73 %, +110 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 U-bridge - rw_after_cut_us | PG-CTE | K-CF-D | µs | 713 [671, 722] | 90 [62, 114] | +694 % | [+643 %, +1.02e+03 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge - rw_after_link_us | N4J-CY | K-CF-D | µs | 133 [116, 154] | 88.4 [63.4, 111] | +62.8 % | [+7.67 %, +93.7 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 U-bridge - rw_after_link_us | PG-CTE | K-CF-D | µs | 85.1 [79.8, 91] | 88.4 [63.4, 111] | -2.96 % | [-11.4 %, +34.2 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge - stack_cores_mean | N4J-CY | K-CF-D | cores | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| fragmented-100000 U-bridge - stack_cores_mean | PG-CTE | K-CF-D | cores | - - | - - | - | - | 0/6 | - | INVALID | - |
| fragmented-100000 U-bridge - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| fragmented-100000 U-bridge - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | - - | - - | - | - | 0/6 | - | INVALID | - |
| fragmented-100000 U-bridge - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| fragmented-100000 U-bridge - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | - - | - - | - | - | 0/6 | - | INVALID | - |
| fragmented-100000 U-bridge - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 653 [652, 674] | 673 [661, 699] | -2.7 % | [-6.74 %, +0.0574 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-bridge - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 615 [594, 635] | 673 [661, 699] | -8.92 % | [-12 %, -6.04 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 326 [326, 337] | 337 [330, 350] | -2.7 % | [-6.74 %, +0.0574 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-bridge - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 308 [297, 318] | 337 [330, 350] | -8.92 % | [-12 %, -6.04 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 132 [115, 153] | 88 [62, 111] | +63.6 % | [+8.11 %, +98.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| fragmented-100000 U-bridge Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 91 [89, 99] | 88 [62, 111] | +5.62 % | [+1.12 %, +46.8 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 192 [171, 237] | 107 [78, 162] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 864 [746, 1,010] | 107 [78, 162] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 753 [683, 797] | 132 [92, 165] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,080 [969, 1,390] | 132 [92, 165] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge update latency_p50_us | N4J-CY | K-CF-D | µs | 2,860 [2,840, 2,880] | 2,910 [2,880, 2,940] | -1.64 % | [-2.13 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| fragmented-100000 U-bridge update latency_p50_us | PG-CTE | K-CF-D | µs | 2,930 [2,810, 2,930] | 2,910 [2,880, 2,940] | +0.894 % | [-3.43 %, +0.967 %] | 5/6 | 93.8 % | INCOMPLETE | - |
| fragmented-100000 U-bridge update latency_p95_us | N4J-CY | K-CF-D | µs | 3,390 [3,220, 3,730] | 3,000 [2,970, 3,020] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge update latency_p95_us | PG-CTE | K-CF-D | µs | 3,520 [3,300, 3,920] | 3,000 [2,970, 3,020] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge update latency_p99_us | N4J-CY | K-CF-D | µs | 3,860 [3,630, 3,960] | 3,320 [3,000, 3,940] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge update latency_p99_us | PG-CTE | K-CF-D | µs | 4,270 [3,620, 8,700] | 3,320 [3,000, 3,940] | - | - | 5/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 observation - stack_total_peak_bytes | N4J-CY | K-CF-D | bytes | 2,850,000,000 [2,830,000,000, 2,870,000,000] | 71,100,000 [68,900,000, 77,000,000] | +3.89e+03 % | [+3.6e+03 %, +4.04e+03 %] | 6/6 | 96.9 % | LARGER | - |
| fragmented-100000 observation - stack_total_peak_bytes | PG-CTE | K-CF-D | bytes | 2,900,000,000 [2,880,000,000, 2,970,000,000] | 71,100,000 [68,900,000, 77,000,000] | - | - | 5/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| hub-100000 M1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0113 [0.00811, 0.0154] | 0.000848 [0.000835, 0.000979] | +1.22e+03 % | [+729 %, +1.73e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.0151 [0.0148, 0.0157] | 0.000848 [0.000835, 0.000979] | +1.69e+03 % | [+1.44e+03 %, +1.78e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1.55 [1.54, 1.57] | 0.000848 [0.000835, 0.000979] | +1.83e+05 % | [+1.58e+05 %, +1.86e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000949 [0.000683, 0.0013] | 7.15e-05 [7.03e-05, 8.25e-05] | +1.22e+03 % | [+728 %, +1.73e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.00127 [0.00125, 0.00132] | 7.15e-05 [7.03e-05, 8.25e-05] | +1.69e+03 % | [+1.44e+03 %, +1.78e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.13 [0.129, 0.132] | 7.15e-05 [7.03e-05, 8.25e-05] | +1.83e+05 % | [+1.58e+05 %, +1.86e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,860,000,000] | 78,300,000 [76,500,000, 80,900,000] | +3.5e+03 % | [+3.4e+03 %, +3.6e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 1,720,000,000 [1,710,000,000, 1,730,000,000] | 78,300,000 [76,500,000, 80,900,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 5,300,000,000 [5,200,000,000, 5,310,000,000] | 78,300,000 [76,500,000, 80,900,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 11.8 [11.8, 11.8] | 11.8 [11.8, 11.8] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| hub-100000 M1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 11.8 [11.8, 11.8] | 11.8 [11.8, 11.8] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 11.8 [11.8, 11.8] | 11.8 [11.8, 11.8] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 370 [334, 415] | 144 [139, 149] | +159 % | [+127 %, +181 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 1,980 [1,950, 1,990] | 144 [139, 149] | +1.27e+03 % | [+1.24e+03 %, +1.31e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 284,000 [280,000, 288,000] | 144 [139, 149] | +1.96e+05 % | [+1.91e+05 %, +2.03e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 612 [561, 627] | 209 [200, 219] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 4,520 [4,470, 4,760] | 209 [200, 219] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 406,000 [393,000, 415,000] | 209 [200, 219] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 672 [652, 697] | 238 [210, 264] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 4,860 [4,590, 5,040] | 238 [210, 264] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 433,000 [430,000, 495,000] | 238 [210, 264] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 306 [290, 338] | 146 [142, 148] | +110 % | [+98.6 %, +138 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 1,520 [1,510, 1,550] | 146 [142, 148] | +949 % | [+934 %, +979 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 28,800 [28,100, 29,700] | 146 [142, 148] | +1.99e+04 % | [+1.89e+04 %, +2.04e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 625 [598, 735] | 210 [199, 225] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 3,380 [3,180, 3,530] | 210 [199, 225] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 139,000 [137,000, 143,000] | 210 [199, 225] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 732 [676, 847] | 222 [212, 246] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 4,180 [3,830, 4,720] | 222 [212, 246] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 217,000 [215,000, 217,000] | 222 [212, 246] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 280 [230, 383] | 154 [138, 182] | +77.3 % | [+42.9 %, +178 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M1 Q-br latency_p50_us | PG-BFS | K-CF-D | µs | 274 [258, 292] | 154 [138, 182] | +78.8 % | [+50.5 %, +98.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 271 [267, 284] | 154 [138, 182] | +75.6 % | [+56 %, +96.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 916 [883, 1,010] | 352 [247, 401] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q-br latency_p95_us | PG-BFS | K-CF-D | µs | 1,420 [534, 2,300] | 352 [247, 401] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 390,000 [383,000, 392,000] | 352 [247, 401] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 916 [883, 1,010] | 352 [247, 401] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q-br latency_p99_us | PG-BFS | K-CF-D | µs | 1,420 [534, 2,300] | 352 [247, 401] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 390,000 [383,000, 392,000] | 352 [247, 401] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 286 [270, 307] | 147 [135, 158] | +95.6 % | [+81.7 %, +113 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 340 [333, 360] | 147 [135, 158] | +134 % | [+113 %, +154 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 396,000 [388,000, 401,000] | 147 [135, 158] | +2.68e+05 % | [+2.54e+05 %, +2.88e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 572 [514, 676] | 208 [190, 240] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 1,590 [1,490, 1,680] | 208 [190, 240] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 506,000 [497,000, 514,000] | 208 [190, 240] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 652 [560, 743] | 221 [200, 252] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 1,760 [1,610, 1,830] | 221 [200, 252] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 512,000 [505,000, 518,000] | 221 [200, 252] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 289 [257, 388] | 146 [142, 156] | +92.2 % | [+68.6 %, +166 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 295 [278, 309] | 146 [142, 156] | +97.2 % | [+89.7 %, +112 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 270 [252, 280] | 146 [142, 156] | +78.1 % | [+72.6 %, +97.2 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 550 [505, 626] | 218 [211, 230] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 1,450 [1,320, 1,500] | 218 [211, 230] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 638 [605, 642] | 218 [211, 230] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 558 [531, 696] | 238 [218, 274] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 1,470 [1,400, 1,530] | 238 [218, 274] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,010 [995, 1,060] | 238 [218, 274] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 update latency_p50_us | N4J-CY | K-CF-D | µs | 4,990 [4,130, 5,760] | 4,040 [3,420, 4,690] | +23.6 % | [+5.03 %, +67.5 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 M1 update latency_p50_us | PG-BFS | K-CF-D | µs | 5,140 [3,480, 5,700] | 4,040 [3,420, 4,690] | +21.9 % | [-4.13 %, +62.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 update latency_p50_us | PG-CTE | K-CF-D | µs | 5,070 [3,580, 5,480] | 4,040 [3,420, 4,690] | +18.1 % | [-1.21 %, +59.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 update latency_p95_us | N4J-CY | K-CF-D | µs | 6,320 [5,010, 6,980] | 5,120 [4,530, 7,320] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 update latency_p95_us | PG-BFS | K-CF-D | µs | 6,010 [4,820, 9,880] | 5,120 [4,530, 7,320] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 update latency_p95_us | PG-CTE | K-CF-D | µs | 6,560 [4,860, 10,900] | 5,120 [4,530, 7,320] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M1 update latency_p99_us | N4J-CY | K-CF-D | µs | 6,320 [5,010, 6,980] | 5,120 [4,530, 7,320] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M1 update latency_p99_us | PG-BFS | K-CF-D | µs | 6,010 [4,820, 9,880] | 5,120 [4,530, 7,320] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 M1 update latency_p99_us | PG-CTE | K-CF-D | µs | 6,560 [4,860, 10,900] | 5,120 [4,530, 7,320] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0177 [0.0145, 0.0209] | 0.00205 [0.002, 0.00207] | +766 % | [+622 %, +920 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M2 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1.15 [1.14, 1.16] | 0.00205 [0.002, 0.00207] | +5.6e+04 % | [+5.5e+04 %, +5.79e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000808 [0.000661, 0.000956] | 9.36e-05 [9.17e-05, 9.44e-05] | +766 % | [+621 %, +920 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M2 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0525 [0.0521, 0.0531] | 9.36e-05 [9.17e-05, 9.44e-05] | +5.6e+04 % | [+5.5e+04 %, +5.79e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,860,000,000] | 78,900,000 [76,800,000, 81,400,000] | +3.48e+03 % | [+3.38e+03 %, +3.58e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M2 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 4,860,000,000 [4,830,000,000, 4,920,000,000] | 78,900,000 [76,800,000, 81,400,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 21.6 [21.6, 21.6] | 21.6 [21.6, 21.6] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| hub-100000 M2 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 21.6 [21.6, 21.6] | 21.6 [21.6, 21.6] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 319 [304, 321] | 134 [129, 137] | +137 % | [+125 %, +147 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M2 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 202,000 [200,000, 207,000] | 134 [129, 137] | +1.52e+05 % | [+1.48e+05 %, +1.55e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 558 [512, 571] | 182 [176, 201] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 366,000 [363,000, 371,000] | 182 [176, 201] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 744 [669, 892] | 206 [185, 253] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 434,000 [416,000, 449,000] | 206 [185, 253] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 282 [264, 289] | 134 [133, 136] | +110 % | [+98.5 %, +115 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M2 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 14,900 [14,200, 17,500] | 134 [133, 136] | +1.1e+04 % | [+1.04e+04 %, +1.3e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 506 [471, 521] | 185 [173, 192] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 151,000 [145,000, 159,000] | 185 [173, 192] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 604 [577, 694] | 206 [189, 216] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 293,000 [287,000, 306,000] | 206 [189, 216] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 232 [204, 298] | 131 [123, 138] | +75.8 % | [+52.2 %, +142 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M2 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 431 [411, 472] | 131 [123, 138] | +234 % | [+214 %, +260 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 516 [453, 631] | 210 [176, 223] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 267,000 [258,000, 284,000] | 210 [176, 223] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 516 [453, 631] | 210 [176, 223] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 267,000 [258,000, 284,000] | 210 [176, 223] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 252 [238, 272] | 134 [125, 141] | +94.2 % | [+70 %, +102 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M2 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 251,000 [250,000, 254,000] | 134 [125, 141] | +1.87e+05 % | [+1.78e+05 %, +2.02e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 551 [504, 562] | 208 [198, 221] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 445,000 [441,000, 458,000] | 208 [198, 221] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 996 [853, 1,290] | 424 [375, 562] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 465,000 [460,000, 478,000] | 424 [375, 562] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 220 [209, 231] | 130 [128, 138] | +67.7 % | [+52.9 %, +77.7 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M2 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 406 [393, 417] | 130 [128, 138] | +209 % | [+186 %, +221 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 464 [406, 497] | 172 [165, 196] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 652 [589, 707] | 172 [165, 196] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 481 [412, 539] | 183 [176, 198] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 666 [645, 766] | 183 [176, 198] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 update latency_p50_us | N4J-CY | K-CF-D | µs | 4,550 [3,420, 4,660] | 3,910 [3,120, 4,430] | +4.34 % | [+0.648 %, +34.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 M2 update latency_p50_us | PG-CTE | K-CF-D | µs | 4,400 [3,330, 4,480] | 3,910 [3,120, 4,430] | +0.449 % | [-1.94 %, +31.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 update latency_p95_us | N4J-CY | K-CF-D | µs | 5,660 [4,010, 5,810] | 4,600 [3,680, 6,430] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 M2 update latency_p95_us | PG-CTE | K-CF-D | µs | 5,350 [3,880, 5,750] | 4,600 [3,680, 6,430] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M2 update latency_p99_us | N4J-CY | K-CF-D | µs | 7,510 [4,820, 10,600] | 6,620 [5,340, 9,420] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M2 update latency_p99_us | PG-CTE | K-CF-D | µs | 7,220 [4,470, 11,700] | 6,620 [5,340, 9,420] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0424 [0.0364, 0.0519] | 0.00784 [0.0078, 0.00799] | +440 % | [+364 %, +562 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M3 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1.1 [1.08, 1.13] | 0.00784 [0.0078, 0.00799] | +1.39e+04 % | [+1.37e+04 %, +1.44e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000432 [0.000371, 0.000529] | 7.99e-05 [7.95e-05, 8.14e-05] | +440 % | [+364 %, +562 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M3 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0113 [0.0111, 0.0115] | 7.99e-05 [7.95e-05, 8.14e-05] | +1.39e+04 % | [+1.37e+04 %, +1.44e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,860,000,000] | 79,300,000 [76,600,000, 81,300,000] | +3.47e+03 % | [+3.38e+03 %, +3.59e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 M3 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 4,390,000,000 [4,390,000,000, 4,410,000,000] | 79,300,000 [76,600,000, 81,300,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 97.2 [97.2, 97.2] | 97.2 [97.2, 97.2] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| hub-100000 M3 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 97.2 [97.2, 97.2] | 97.2 [97.2, 97.2] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 254 [249, 272] | 119 [116, 120] | +116 % | [+111 %, +127 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M3 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 179,000 [176,000, 181,000] | 119 [116, 120] | +1.51e+05 % | [+1.48e+05 %, +1.55e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 345 [336, 445] | 147 [144, 181] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 306,000 [294,000, 315,000] | 147 [144, 181] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 432 [357, 511] | 154 [148, 207] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 347,000 [330,000, 371,000] | 154 [148, 207] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 242 [236, 256] | 118 [116, 120] | +105 % | [+100 %, +121 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M3 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 19,500 [19,100, 20,400] | 118 [116, 120] | +1.64e+04 % | [+1.58e+04 %, +1.75e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 395 [369, 420] | 142 [136, 147] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 80,800 [78,900, 82,600] | 142 [136, 147] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 500 [447, 534] | 155 [150, 167] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 161,000 [158,000, 163,000] | 155 [150, 167] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 206 [201, 227] | 114 [113, 119] | +81 % | [+73.1 %, +97.4 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M3 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 251,000 [246,000, 258,000] | 114 [113, 119] | +2.19e+05 % | [+2.11e+05 %, +2.26e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 332 [298, 368] | 140 [131, 177] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 358,000 [352,000, 370,000] | 140 [131, 177] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 332 [298, 368] | 140 [131, 177] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 358,000 [352,000, 370,000] | 140 [131, 177] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 203 [186, 215] | 116 [114, 121] | +73 % | [+60.3 %, +87 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M3 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 278,000 [276,000, 284,000] | 116 [114, 121] | +2.4e+05 % | [+2.31e+05 %, +2.44e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 313 [260, 454] | 142 [136, 167] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 315,000 [311,000, 316,000] | 142 [136, 167] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 335 [312, 492] | 156 [145, 181] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 347,000 [337,000, 366,000] | 156 [145, 181] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 218 [208, 221] | 116 [113, 119] | +87.8 % | [+80.9 %, +92.1 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 M3 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 230 [225, 235] | 116 [113, 119] | +99.6 % | [+92.3 %, +106 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 282 [241, 321] | 136 [132, 144] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 556 [522, 571] | 136 [132, 144] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 327 [263, 438] | 150 [143, 182] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| hub-100000 M3 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 571 [559, 607] | 150 [143, 182] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 update latency_p50_us | N4J-CY | K-CF-D | µs | 4,440 [2,830, 4,510] | 3,810 [3,230, 4,380] | +2.11 % | [-13.6 %, +37.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 M3 update latency_p50_us | PG-CTE | K-CF-D | µs | 4,330 [2,920, 4,420] | 3,810 [3,230, 4,380] | -0.663 % | [-10.9 %, +35.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 update latency_p95_us | N4J-CY | K-CF-D | µs | 8,780 [5,080, 9,090] | 7,420 [5,960, 8,910] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 M3 update latency_p95_us | PG-CTE | K-CF-D | µs | 8,540 [4,730, 8,980] | 7,420 [5,960, 8,910] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 M3 update latency_p99_us | N4J-CY | K-CF-D | µs | 13,600 [7,070, 13,900] | 9,350 [7,220, 12,100] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 M3 update latency_p99_us | PG-CTE | K-CF-D | µs | 13,700 [6,160, 15,200] | 9,350 [7,220, 12,100] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.16 [1.07, 1.27] | 0.372 [0.366, 0.38] | +213 % | [+181 %, +247 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 MH - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.63 [7.59, 7.64] | 0.372 [0.366, 0.38] | +1.95e+03 % | [+1.91e+03 %, +1.97e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000107 [0.000106, 0.000112] | 3.14e-05 [3.1e-05, 3.21e-05] | +244 % | [+230 %, +253 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 MH - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0707 [0.066, 0.0726] | 3.14e-05 [3.1e-05, 3.21e-05] | +2.26e+05 % | [+2.11e+05 %, +2.29e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,840,000,000 [2,830,000,000, 2,870,000,000] | 79,400,000 [77,500,000, 81,300,000] | +3.48e+03 % | [+3.39e+03 %, +3.56e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 MH - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 5,490,000,000 [5,460,000,000, 5,560,000,000] | 79,400,000 [77,500,000, 81,300,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 10,500 [9,930, 11,700] | 11,700 [11,700, 11,700] | -10.7 % | [-15.1 %, 0 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 MH - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 106 [103, 114] | 11,700 [11,700, 11,700] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 133 [128, 136] | 52.5 [51, 53] | +152 % | [+143 %, +165 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 MH Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,670,000 [1,630,000, 1,730,000] | 52.5 [51, 53] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 270 [262, 280] | 75 [74, 76] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,970,000 [1,950,000, 1,980,000] | 75 [74, 76] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 370 [351, 423] | 102 [100, 109] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 2,000,000 [1,980,000, 2,000,000] | 102 [100, 109] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 120 [116, 123] | 53 [51, 53] | +127 % | [+119 %, +139 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 MH Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 1,400,000 [1,390,000, 1,450,000] | 53 [51, 53] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 243 [234, 256] | 75 [74, 76] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,910,000 [1,900,000, 1,930,000] | 75 [74, 76] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 332 [314, 396] | 102 [100, 109] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,980,000 [1,980,000, 1,990,000] | 102 [100, 109] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 86 [82, 89] | 51 [49, 51] | +70.5 % | [+60.8 %, +77.6 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 MH Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,270,000 [1,240,000, 1,370,000] | 51 [49, 51] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 198 [188, 212] | 74 [73, 75] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,800,000 [1,600,000, 1,870,000] | 74 [73, 75] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 279 [262, 335] | 100 [96, 107] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,920,000, 1,960,000] | 100 [96, 107] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 84.5 [80, 86] | 52 [51, 53] | +61.9 % | [+53.8 %, +66.7 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 MH Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 52 [51, 53] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 194 [184, 209] | 75 [74, 75] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 75 [74, 75] | - | - | 0/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 272 [259, 332] | 102 [99, 109] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 102 [99, 109] | - | - | 0/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 82 [78, 83] | 52 [51, 53] | +55.7 % | [+50 %, +60.8 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 MH Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 1,240,000 [1,200,000, 1,290,000] | 52 [51, 53] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 186 [178, 201] | 74.5 [74, 75] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,800,000 [1,710,000, 1,870,000] | 74.5 [74, 75] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 264 [250, 331] | 102 [96, 108] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,880,000, 1,950,000] | 102 [96, 108] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH update latency_p50_us | N4J-CY | K-CF-D | µs | 257,000 [3,580, 517,000] | 6,230 [4,910, 7,900] | +1.42e+03 % | [-27.4 %, +6.76e+03 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 MH update latency_p50_us | PG-CTE | K-CF-D | µs | 14,400 [13,000, 14,400] | 6,230 [4,910, 7,900] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH update latency_p95_us | N4J-CY | K-CF-D | µs | 704,000 [23,200, 809,000] | 14,200 [9,820, 20,200] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH update latency_p95_us | PG-CTE | K-CF-D | µs | 130,000 [73,300, 169,000] | 14,200 [9,820, 20,200] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 MH update latency_p99_us | N4J-CY | K-CF-D | µs | 797,000 [76,700, 908,000] | 19,800 [13,400, 29,600] | - | - | 6/6 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| hub-100000 MH update latency_p99_us | PG-CTE | K-CF-D | µs | 141,000 [107,000, 189,000] | 19,800 [13,400, 29,600] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, TAIL_DESCRIPTIVE, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.33 [1.28, 1.39] | 0.813 [0.811, 0.818] | +64 % | [+56 %, +71.2 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 R1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.887 [0.886, 0.888] | 0.813 [0.811, 0.818] | +9.18 % | [+8.35 %, +9.38 %] | 6/6 | 96.9 % | SIMILAR | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.999 [0.999, 1] | 0.813 [0.811, 0.818] | +23 % | [+22.2 %, +23.4 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000146 [0.000132, 0.000159] | 2.64e-05 [2.62e-05, 2.65e-05] | +453 % | [+400 %, +506 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 R1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000412 [0.000412, 0.000413] | 2.64e-05 [2.62e-05, 2.65e-05] | +1.46e+03 % | [+1.45e+03 %, +1.47e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0799 [0.0799, 0.0809] | 2.64e-05 [2.62e-05, 2.65e-05] | +3.04e+05 % | [+3.02e+05 %, +3.09e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,770,000,000 [2,760,000,000, 2,810,000,000] | 49,100,000 [48,800,000, 49,800,000] | +5.54e+03 % | [+5.5e+03 %, +5.64e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 R1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 155,000,000 [153,000,000, 156,000,000] | 49,100,000 [48,800,000, 49,800,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 172,000,000 [170,000,000, 173,000,000] | 49,100,000 [48,800,000, 49,800,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 8,970 [8,630, 9,510] | 30,400 [30,300, 30,500] | -70.5 % | [-71.7 %, -68.8 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 2,120 [2,120, 2,130] | 30,400 [30,300, 30,500] | -93 % | [-93 %, -93 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 12.3 [12.2, 12.3] | 30,400 [30,300, 30,500] | -100 % | [-100 %, -100 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 116 [109, 121] | 32 [32, 32] | +264 % | [+241 %, +278 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 828 [826, 829] | 32 [32, 32] | +2.49e+03 % | [+2.48e+03 %, +2.49e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 134,000 [131,000, 138,000] | 32 [32, 32] | +4.19e+05 % | [+4.09e+05 %, +4.3e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 222 [214, 234] | 38 [38, 38] | +485 % | [+463 %, +516 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 2,140 [2,130, 2,150] | 38 [38, 38] | +5.53e+03 % | [+5.51e+03 %, +5.56e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 194,000 [189,000, 198,000] | 38 [38, 38] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 279 [268, 296] | 48 [48, 49] | +481 % | [+458 %, +512 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 3,070 [3,060, 3,080] | 48 [48, 49] | +6.28e+03 % | [+6.17e+03 %, +6.32e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 207,000 [202,000, 212,000] | 48 [48, 49] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 106 [99, 111] | 32 [32, 32] | +233 % | [+209 %, +247 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 449 [448, 449] | 32 [32, 32] | +1.3e+03 % | [+1.3e+03 %, +1.3e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 15,500 [13,400, 16,200] | 32 [32, 32] | +4.84e+04 % | [+4.18e+04 %, +5.05e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 193 [183, 203] | 38 [38, 38] | +408 % | [+382 %, +434 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 1,090 [1,080, 1,090] | 38 [38, 38] | +2.76e+03 % | [+2.75e+03 %, +2.77e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 71,600 [67,800, 72,300] | 38 [38, 38] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 242 [232, 255] | 48 [48, 48] | +403 % | [+383 %, +431 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 1,550 [1,540, 1,560] | 48 [48, 48] | +3.13e+03 % | [+3.12e+03 %, +3.14e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 110,000 [107,000, 121,000] | 48 [48, 48] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 78.5 [76, 81] | 31 [31, 32] | +152 % | [+145 %, +158 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 99 [99, 99] | 31 [31, 32] | +219 % | [+209 %, +219 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 209,000 [208,000, 210,000] | 31 [31, 32] | +6.74e+05 % | [+6.53e+05 %, +6.78e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 130 [117, 143] | 38 [37, 38] | +243 % | [+208 %, +286 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 133 [132, 134] | 38 [37, 38] | +251 % | [+247 %, +259 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 220,000 [218,000, 223,000] | 38 [37, 38] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 166 [159, 172] | 48 [47, 48] | +246 % | [+231 %, +266 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 350 [345, 354] | 48 [47, 48] | +628 % | [+619 %, +653 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 223,000 [222,000, 226,000] | 48 [47, 48] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 77.5 [75, 80] | 32 [32, 32] | +142 % | [+134 %, +150 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 63 [63, 64] | 32 [32, 32] | +96.9 % | [+96.9 %, +100 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 87.5 [86, 89] | 32 [32, 32] | +173 % | [+169 %, +178 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 123 [109, 137] | 38 [37, 39] | +223 % | [+187 %, +261 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 87 [86, 88] | 38 [37, 39] | +129 % | [+126 %, +132 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 162 [159, 193] | 38 [37, 39] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 145 [132, 159] | 48 [48, 48] | +202 % | [+175 %, +231 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 100 [99, 100] | 48 [48, 48] | +108 % | [+106 %, +108 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 190 [175, 197] | 48 [48, 48] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 6.23 [6.2, 6.26] | 4.47 [4.44, 4.54] | +39.1 % | [+37.1 %, +40.7 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 R16 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.34 [7.25, 7.37] | 4.47 [4.44, 4.54] | +64.3 % | [+59.4 %, +65.7 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.72 [7.7, 7.74] | 4.47 [4.44, 4.54] | +72.5 % | [+69.4 %, +74 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000148 [0.000144, 0.000152] | 4.2e-05 [4.16e-05, 4.23e-05] | +251 % | [+244 %, +259 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 R16 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000668 [0.000655, 0.000691] | 4.2e-05 [4.16e-05, 4.23e-05] | +1.49e+03 % | [+1.47e+03 %, +1.55e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.136 [0.135, 0.137] | 4.2e-05 [4.16e-05, 4.23e-05] | +3.23e+05 % | [+3.2e+05 %, +3.27e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,780,000,000 [2,760,000,000, 2,820,000,000] | 50,000,000 [49,600,000, 50,400,000] | +5.47e+03 % | [+5.42e+03 %, +5.54e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 R16 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 802,000,000 [797,000,000, 804,000,000] | 50,000,000 [49,600,000, 50,400,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 1,130,000,000 [1,120,000,000, 1,140,000,000] | 50,000,000 [49,600,000, 50,400,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 41,500 [40,600, 42,300] | 105,000 [105,000, 106,000] | -60.5 % | [-61.8 %, -59.8 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 10,800 [10,400, 11,100] | 105,000 [105,000, 106,000] | -89.8 % | [-90.2 %, -89.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 55.7 [55.5, 56.5] | 105,000 [105,000, 106,000] | -99.9 % | [-99.9 %, -99.9 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 340 [332, 344] | 146 [145, 147] | +132 % | [+126 %, +137 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 1,480 [1,450, 1,530] | 146 [145, 147] | +919 % | [+884 %, +950 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 542,000 [524,000, 549,000] | 146 [145, 147] | +3.71e+05 % | [+3.56e+05 %, +3.78e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 786 [771, 803] | 242 [241, 245] | +224 % | [+216 %, +233 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 4,700 [4,670, 4,790] | 242 [241, 245] | +1.84e+03 % | [+1.82e+03 %, +1.87e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 904,000 [880,000, 916,000] | 242 [241, 245] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,590 [1,490, 1,780] | 302 [301, 312] | +423 % | [+377 %, +493 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 12,400 [9,800, 14,000] | 302 [301, 312] | +3.89e+03 % | [+3.16e+03 %, +4.55e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 952,000 [927,000, 969,000] | 302 [301, 312] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 324 [316, 328] | 146 [145, 147] | +121 % | [+116 %, +126 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 874 [855, 894] | 146 [145, 147] | +501 % | [+482 %, +513 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 38,700 [37,300, 41,000] | 146 [145, 147] | +2.64e+04 % | [+2.53e+04 %, +2.81e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 741 [729, 760] | 243 [241, 245] | +204 % | [+198 %, +215 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 3,280 [3,140, 3,550] | 243 [241, 245] | +1.26e+03 % | [+1.18e+03 %, +1.35e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 254,000 [239,000, 263,000] | 243 [241, 245] | +1.04e+05 % | [+9.85e+04 %, +1.09e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 1,540 [1,440, 1,740] | 304 [301, 314] | +406 % | [+359 %, +477 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 8,620 [8,350, 10,600] | 304 [301, 314] | +2.73e+03 % | [+2.64e+03 %, +3.4e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 395,000 [387,000, 420,000] | 304 [301, 314] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 293 [288, 300] | 146 [145, 147] | +101 % | [+97.3 %, +107 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 185 [182, 193] | 146 [145, 147] | +27.6 % | [+24.7 %, +32.2 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 927,000 [902,000, 940,000] | 146 [145, 147] | +6.34e+05 % | [+6.18e+05 %, +6.48e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 660 [638, 675] | 242 [241, 245] | +172 % | [+160 %, +179 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 2,300 [2,090, 2,690] | 242 [241, 245] | +848 % | [+768 %, +1.01e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 996,000 [978,000, 1,000,000] | 242 [241, 245] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 1,400 [1,320, 1,590] | 302 [300, 313] | +367 % | [+322 %, +429 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 6,940 [6,640, 7,850] | 302 [300, 313] | +2.18e+03 % | [+2.11e+03 %, +2.51e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 1,020,000 [992,000, 1,040,000] | 302 [300, 313] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 291 [286, 297] | 146 [145, 147] | +100 % | [+95.9 %, +105 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 130 [124, 134] | 146 [145, 147] | -11 % | [-15.1 %, -7.59 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 2,810 [1,040, 3,200] | 146 [145, 147] | +1.82e+03 % | [+612 %, +2.11e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 648 [636, 669] | 244 [241, 245] | +166 % | [+160 %, +175 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 2,270 [2,030, 2,870] | 244 [241, 245] | +837 % | [+742 %, +1.08e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 16,900 [15,300, 20,000] | 244 [241, 245] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 R16 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 1,400 [1,300, 1,550] | 304 [300, 311] | +367 % | [+319 %, +417 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 R16 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 7,180 [6,720, 7,770] | 304 [300, 311] | +2.25e+03 % | [+2.12e+03 %, +2.49e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| hub-100000 R16 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 23,200 [20,100, 26,000] | 304 [300, 311] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.377 [0.36, 0.386] | 0.0509 [0.0435, 0.0594] | +642 % | [+514 %, +752 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0667 [0.0623, 0.0787] | 0.0509 [0.0435, 0.0594] | +38.4 % | [+8.03 %, +54.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00168 [0.00121, 0.00179] | 0.000175 [0.00016, 0.000191] | +820 % | [+632 %, +922 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0003 [0.000244, 0.000332] | 0.000175 [0.00016, 0.000191] | +63.2 % | [+47.7 %, +86 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,810,000,000 [2,790,000,000, 2,840,000,000] | 61,600,000 [59,900,000, 62,900,000] | +4.47e+03 % | [+4.38e+03 %, +4.58e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 171,000,000 [170,000,000, 180,000,000] | 61,600,000 [59,900,000, 62,900,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 212 [209, 309] | 291 [233, 347] | -10.7 % | [-38.4 %, -9.98 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 208 [196, 317] | 291 [233, 347] | -12.8 % | [-41.8 %, -8.07 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 212 [209, 309] | 291 [233, 347] | -10.7 % | [-38.4 %, -9.98 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B1 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 208 [196, 317] | 291 [233, 347] | -12.8 % | [-41.8 %, -8.07 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 update latency_p50_us | N4J-CY | K-CF-D | µs | 4,760 [3,020, 4,880] | 3,500 [2,990, 4,030] | +19.1 % | [+0.735 %, +58.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B1 update latency_p50_us | PG-CTE | K-CF-D | µs | 4,970 [3,040, 5,000] | 3,500 [2,990, 4,030] | +23.4 % | [+1.34 %, +66.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 update latency_p95_us | N4J-CY | K-CF-D | µs | 5,260 [4,070, 5,560] | 4,100 [3,120, 5,060] | +17.6 % | [+4.32 %, +69.2 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B1 update latency_p95_us | PG-CTE | K-CF-D | µs | 5,880 [4,090, 6,080] | 4,100 [3,120, 5,060] | +24.3 % | [+16.1 %, +91 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B1 update latency_p99_us | N4J-CY | K-CF-D | µs | 7,970 [4,450, 8,690] | 4,990 [3,940, 6,990] | +23.1 % | [+10.3 %, +116 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B1 update latency_p99_us | PG-CTE | K-CF-D | µs | 8,270 [4,560, 9,540] | 4,990 [3,940, 6,990] | +34.3 % | [+13.1 %, +137 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.476 [0.443, 0.553] | 0.0748 [0.0653, 0.0854] | +581 % | [+419 %, +633 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.102 [0.101, 0.117] | 0.0748 [0.0653, 0.0854] | +44.7 % | [+18 %, +56 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00221 [0.00171, 0.00234] | 0.000281 [0.000264, 0.000295] | +677 % | [+528 %, +702 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000513 [0.000425, 0.00052] | 0.000281 [0.000264, 0.000295] | +74.1 % | [+60.8 %, +90.3 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,820,000,000 [2,810,000,000, 2,860,000,000] | 70,700,000 [69,100,000, 72,600,000] | +3.9e+03 % | [+3.8e+03 %, +3.99e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 200,000,000 [200,000,000, 201,000,000] | 70,700,000 [69,100,000, 72,600,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 204 [200, 299] | 264 [222, 306] | -9.1 % | [-34.6 %, -1.42 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 195 [190, 261] | 264 [222, 306] | -13.7 % | [-37.9 %, -12.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 3,270 [3,200, 4,780] | 4,220 [3,560, 4,890] | -9.1 % | [-34.6 %, -1.42 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B16 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 3,120 [3,040, 4,180] | 4,220 [3,560, 4,890] | -13.7 % | [-37.9 %, -12.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 batch latency_p50_us | N4J-CY | K-CF-D | µs | 4,970 [3,130, 4,980] | 3,570 [3,040, 4,130] | +21.5 % | [+2.82 %, +63.7 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B16 batch latency_p50_us | PG-CTE | K-CF-D | µs | 5,000 [3,980, 5,010] | 3,570 [3,040, 4,130] | +26.4 % | [+21.3 %, +64.8 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 batch latency_p95_us | N4J-CY | K-CF-D | µs | 5,690 [4,080, 6,110] | 4,600 [4,070, 5,150] | +10.6 % | [+0.295 %, +49.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B16 batch latency_p95_us | PG-CTE | K-CF-D | µs | 5,960 [4,080, 6,100] | 4,600 [4,070, 5,150] | +15.8 % | [-0.196 %, +49.5 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B16 batch latency_p99_us | N4J-CY | K-CF-D | µs | 7,460 [5,010, 8,970] | 5,040 [4,230, 6,020] | +29.2 % | [+18.1 %, +77.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-B16 batch latency_p99_us | PG-CTE | K-CF-D | µs | 7,570 [4,950, 8,060] | 5,040 [4,230, 6,020] | +28.1 % | [+16.2 %, +85 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.577 [0.552, 0.651] | 0.186 [0.177, 0.196] | +213 % | [+190 %, +242 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B256 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.341 [0.338, 0.395] | 0.186 [0.177, 0.196] | +91.7 % | [+72.8 %, +108 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.0044 [0.0035, 0.00447] | 0.000893 [0.000789, 0.000985] | +359 % | [+330 %, +442 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B256 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00231 [0.00209, 0.00236] | 0.000893 [0.000789, 0.000985] | +149 % | [+134 %, +188 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,830,000,000 [2,810,000,000, 2,860,000,000] | 77,000,000 [75,400,000, 80,100,000] | +3.56e+03 % | [+3.43e+03 %, +3.65e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 U-B256 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 217,000,000 [217,000,000, 219,000,000] | 77,000,000 [75,400,000, 80,100,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 127 [124, 172] | 207 [179, 237] | -29.3 % | [-46.5 %, -27.1 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B256 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 144 [140, 185] | 207 [179, 237] | -20.8 % | [-40 %, -19.7 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 32,600 [31,700, 44,200] | 53,000 [45,900, 60,600] | -29.3 % | [-46.5 %, -27.1 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B256 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 36,800 [35,900, 47,400] | 53,000 [45,900, 60,600] | -20.8 % | [-40 %, -19.7 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 batch latency_p50_us | N4J-CY | K-CF-D | µs | 7,960 [5,970, 8,000] | 4,600 [4,040, 5,270] | +52.6 % | [+47.7 %, +97.5 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B256 batch latency_p50_us | PG-CTE | K-CF-D | µs | 6,930 [5,030, 6,980] | 4,600 [4,040, 5,270] | +32.6 % | [+24.5 %, +73.1 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 batch latency_p95_us | N4J-CY | K-CF-D | µs | 8,780 [7,050, 9,260] | 5,880 [5,120, 6,660] | +36.1 % | [+31.4 %, +79.5 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B256 batch latency_p95_us | PG-CTE | K-CF-D | µs | 7,990 [6,050, 8,030] | 5,880 [5,120, 6,660] | +20.4 % | [+18 %, +55.8 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-B256 batch latency_p99_us | N4J-CY | K-CF-D | µs | 10,600 [7,340, 11,200] | 6,470 [5,490, 7,610] | +46.5 % | [+32.7 %, +103 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-B256 batch latency_p99_us | PG-CTE | K-CF-D | µs | 11,700 [6,930, 12,700] | 6,470 [5,490, 7,610] | +55.7 % | [+24.9 %, +130 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - rw_after_cut_us | N4J-CY | K-CF-D | µs | 151 [129, 217] | 83.7 [71.4, 105] | +92.8 % | [+37.1 %, +116 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-bridge - rw_after_cut_us | PG-CTE | K-CF-D | µs | 336,000 [335,000, 337,000] | 83.7 [71.4, 105] | +4.02e+05 % | [+3.18e+05 %, +4.69e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - rw_after_link_us | N4J-CY | K-CF-D | µs | 146 [127, 205] | 83 [73.2, 105] | +80.1 % | [+26.5 %, +100 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-bridge - rw_after_link_us | PG-CTE | K-CF-D | µs | 99.4 [95.6, 105] | 83 [73.2, 105] | +16.6 % | [-4.74 %, +43.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - stack_cores_mean | N4J-CY | K-CF-D | cores | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| hub-100000 U-bridge - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.959 [0.954, 0.974] | - - | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| hub-100000 U-bridge - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0527 [0.0525, 0.0559] | - - | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| hub-100000 U-bridge - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 218,000,000 [218,000,000, 218,000,000] | - - | - | - | 0/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 441 [401, 671] | 575 [490, 670] | -11.1 % | [-38.3 %, +2.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-bridge - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 17.3 [17, 17.3] | 575 [490, 670] | -97 % | [-97.4 %, -96.5 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 221 [201, 335] | 287 [245, 335] | -11.1 % | [-38.3 %, +2.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-bridge - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 8.63 [8.52, 8.66] | 287 [245, 335] | -97 % | [-97.4 %, -96.5 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 146 [127, 200] | 83 [72, 102] | +88.2 % | [+30.4 %, +102 %] | 6/6 | 96.9 % | SLOWER | - |
| hub-100000 U-bridge Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 108 [101, 122] | 83 [72, 102] | +25.2 % | [+3.92 %, +69.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 258 [228, 322] | 122 [85, 169] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| hub-100000 U-bridge Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 346,000 [346,000, 349,000] | 122 [85, 169] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 782 [647, 837] | 140 [98, 171] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| hub-100000 U-bridge Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 385,000 [367,000, 414,000] | 140 [98, 171] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge update latency_p50_us | N4J-CY | K-CF-D | µs | 4,350 [2,220, 4,840] | 3,410 [2,890, 3,940] | +10.5 % | [-23.6 %, +65.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| hub-100000 U-bridge update latency_p50_us | PG-CTE | K-CF-D | µs | 4,420 [2,950, 4,760] | 3,410 [2,890, 3,940] | +12.6 % | [+1.94 %, +64.5 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge update latency_p95_us | N4J-CY | K-CF-D | µs | 4,920 [3,890, 4,980] | 3,830 [2,960, 4,890] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| hub-100000 U-bridge update latency_p95_us | PG-CTE | K-CF-D | µs | 6,200 [4,260, 7,230] | 3,830 [2,960, 4,890] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 U-bridge update latency_p99_us | N4J-CY | K-CF-D | µs | 5,070 [3,920, 5,220] | 4,350 [3,320, 5,020] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| hub-100000 U-bridge update latency_p99_us | PG-CTE | K-CF-D | µs | 12,300 [4,430, 19,000] | 4,350 [3,320, 5,020] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| hub-100000 observation - stack_total_peak_bytes | N4J-CY | K-CF-D | bytes | 2,870,000,000 [2,860,000,000, 2,900,000,000] | 80,400,000 [78,100,000, 84,900,000] | +3.49e+03 % | [+3.28e+03 %, +3.58e+03 %] | 6/6 | 96.9 % | LARGER | - |
| hub-100000 observation - stack_total_peak_bytes | PG-CTE | K-CF-D | bytes | 5,570,000,000 [5,540,000,000, 5,650,000,000] | 80,400,000 [78,100,000, 84,900,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-10000 M1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0346 [0.0315, 0.0362] | 0.00798 [0.00794, 0.00802] | +334 % | [+295 %, +354 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.0548 [0.0544, 0.0565] | 0.00798 [0.00794, 0.00802] | +584 % | [+583 %, +608 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1.06 [1.05, 1.06] | 0.00798 [0.00794, 0.00802] | +1.31e+04 % | [+1.31e+04 %, +1.32e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000201 [0.000183, 0.00021] | 4.63e-05 [4.61e-05, 4.66e-05] | +334 % | [+295 %, +354 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000318 [0.000316, 0.000328] | 4.63e-05 [4.61e-05, 4.66e-05] | +584 % | [+583 %, +608 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00615 [0.0061, 0.00618] | 4.63e-05 [4.61e-05, 4.66e-05] | +1.31e+04 % | [+1.31e+04 %, +1.32e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,810,000,000 [2,790,000,000, 2,840,000,000] | 28,600,000 [27,300,000, 30,200,000] | +9.75e+03 % | [+9.18e+03 %, +1.01e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 1,320,000,000 [1,310,000,000, 1,330,000,000] | 28,600,000 [27,300,000, 30,200,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 M1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 1,380,000,000 [1,370,000,000, 1,390,000,000] | 28,600,000 [27,300,000, 30,200,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 M1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 170 [170, 170] | 170 [170, 170] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 170 [170, 170] | 170 [170, 170] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 170 [170, 170] | 170 [170, 170] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 202 [200, 207] | 101 [100, 101] | +101 % | [+98 %, +105 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 1,140 [1,110, 1,160] | 101 [100, 101] | +1.02e+03 % | [+1e+03 %, +1.06e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 12,700 [12,600, 12,900] | 101 [100, 101] | +1.25e+04 % | [+1.24e+04 %, +1.27e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 250 [246, 253] | 124 [121, 128] | +102 % | [+92.2 %, +107 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 2,070 [2,040, 2,200] | 124 [121, 128] | +1.59e+03 % | [+1.49e+03 %, +1.66e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 19,100 [19,000, 19,300] | 124 [121, 128] | +1.53e+04 % | [+1.49e+04 %, +1.57e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 352 [338, 370] | 148 [143, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 2,550 [2,480, 2,610] | 148 [143, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 20,900 [20,500, 21,200] | 148 [143, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 153 [152, 155] | 101 [100, 102] | +51.5 % | [+50 %, +53.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 203 [202, 205] | 101 [100, 102] | +100 % | [+98 %, +105 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 208 [207, 210] | 101 [100, 102] | +105 % | [+103 %, +110 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 202 [196, 212] | 124 [122, 128] | +61.8 % | [+58.6 %, +72.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 408 [402, 412] | 124 [122, 128] | +227 % | [+222 %, +238 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 510 [497, 526] | 124 [122, 128] | +313 % | [+296 %, +323 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 318 [289, 354] | 149 [146, 150] | +113 % | [+96.6 %, +142 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 1,290 [1,280, 1,300] | 149 [146, 150] | +770 % | [+760 %, +785 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 962 [904, 1,070] | 149 [146, 150] | +556 % | [+507 %, +616 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 146 [144, 147] | 98.5 [96, 100] | +48 % | [+46.5 %, +51 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p50_us | PG-BFS | K-CF-D | µs | 130 [130, 133] | 98.5 [96, 100] | +34.3 % | [+30 %, +35.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 162 [154, 181] | 98.5 [96, 100] | +63.5 % | [+55.6 %, +88.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 203 [177, 230] | 124 [117, 129] | +69.9 % | [+37.2 %, +82.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p95_us | PG-BFS | K-CF-D | µs | 163 [158, 171] | 124 [117, 129] | +31.6 % | [+25.6 %, +43.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 22,300 [21,600, 22,900] | 124 [117, 129] | +1.79e+04 % | [+1.73e+04 %, +1.92e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 317 [267, 1,030] | 144 [126, 155] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-br latency_p99_us | PG-BFS | K-CF-D | µs | 213 [197, 217] | 144 [126, 155] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 24,700 [23,900, 28,500] | 144 [126, 155] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 147 [145, 148] | 100 [99, 101] | +47 % | [+44.6 %, +49.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 144 [144, 144] | 100 [99, 101] | +44 % | [+42.6 %, +45.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 20,200 [20,100, 20,300] | 100 [99, 101] | +2.02e+04 % | [+1.99e+04 %, +2.04e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 200 [193, 213] | 123 [120, 128] | +60.8 % | [+56.2 %, +73.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 252 [244, 259] | 123 [120, 128] | +106 % | [+94.5 %, +112 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 22,500 [22,200, 22,600] | 123 [120, 128] | +1.82e+04 % | [+1.75e+04 %, +1.86e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 300 [262, 337] | 144 [136, 152] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 1,120 [1,100, 1,170] | 144 [136, 152] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 25,900 [24,800, 26,600] | 144 [136, 152] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 146 [144, 147] | 101 [100, 103] | +44 % | [+41.7 %, +45.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 126 [125, 126] | 101 [100, 103] | +24.3 % | [+22.3 %, +26 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 106 [104, 107] | 101 [100, 103] | +5.44 % | [+0.971 %, +7 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 201 [193, 214] | 124 [119, 126] | +62.7 % | [+54.8 %, +73.9 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 684 [665, 685] | 124 [119, 126] | +450 % | [+432 %, +476 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 354 [329, 373] | 124 [119, 126] | +185 % | [+165 %, +209 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 307 [253, 369] | 146 [139, 150] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 1,060 [1,040, 1,090] | 146 [139, 150] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 8,150 [7,950, 8,220] | 146 [139, 150] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,440 [3,340, 4,430] | 3,340 [2,980, 4,450] | +3.35 % | [-0.449 %, +12.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M1 update latency_p50_us | PG-BFS | K-CF-D | µs | 3,340 [3,320, 3,360] | 3,340 [2,980, 4,450] | +0.0598 % | [-25.2 %, +12 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M1 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,350 [3,080, 3,370] | 3,340 [2,980, 4,450] | +0.389 % | [-28.6 %, +9.71 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M1 update latency_p95_us | N4J-CY | K-CF-D | µs | 3,940 [3,690, 5,640] | 3,700 [3,510, 5,920] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 update latency_p95_us | PG-BFS | K-CF-D | µs | 4,320 [3,950, 4,470] | 3,700 [3,510, 5,920] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 update latency_p95_us | PG-CTE | K-CF-D | µs | 3,950 [3,790, 4,390] | 3,700 [3,510, 5,920] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 update latency_p99_us | N4J-CY | K-CF-D | µs | 5,480 [4,510, 9,560] | 5,320 [4,360, 20,300] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 update latency_p99_us | PG-BFS | K-CF-D | µs | 5,100 [4,450, 9,830] | 5,320 [4,360, 20,300] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M1 update latency_p99_us | PG-CTE | K-CF-D | µs | 4,760 [4,090, 5,380] | 5,320 [4,360, 20,300] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0739 [0.0634, 0.0885] | 0.0211 [0.0206, 0.0213] | +255 % | [+198 %, +316 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M2 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1.13 [1.13, 1.13] | 0.0211 [0.0206, 0.0213] | +5.25e+03 % | [+5.19e+03 %, +5.38e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M2 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000199 [0.000171, 0.000238] | 5.71e-05 [5.53e-05, 5.72e-05] | +253 % | [+198 %, +316 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M2 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00303 [0.00303, 0.00305] | 5.71e-05 [5.53e-05, 5.72e-05] | +5.23e+03 % | [+5.19e+03 %, +5.38e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M2 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,810,000,000 [2,790,000,000, 2,840,000,000] | 28,900,000 [27,700,000, 30,500,000] | +9.66e+03 % | [+9.07e+03 %, +9.95e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M2 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 1,440,000,000 [1,440,000,000, 1,450,000,000] | 28,900,000 [27,700,000, 30,500,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 M2 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 368 [368, 368] | 368 [368, 368] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M2 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 368 [368, 368] | 368 [368, 368] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M2 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 174 [171, 178] | 87 [86, 87] | +101 % | [+96.6 %, +105 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 10,500 [10,400, 10,600] | 87 [86, 87] | +1.2e+04 % | [+1.19e+04 %, +1.21e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 222 [218, 232] | 112 [111, 112] | +97.8 % | [+96.4 %, +109 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 18,200 [18,000, 18,300] | 112 [111, 112] | +1.62e+04 % | [+1.61e+04 %, +1.64e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 254 [239, 303] | 124 [119, 126] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 20,000 [19,800, 20,200] | 124 [119, 126] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 140 [137, 141] | 87 [87, 87] | +60.3 % | [+57.5 %, +62.1 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 218 [213, 218] | 87 [87, 87] | +150 % | [+145 %, +151 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 187 [185, 196] | 111 [110, 111] | +68.5 % | [+66.7 %, +78.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 6,400 [6,380, 6,460] | 111 [110, 111] | +5.67e+03 % | [+5.65e+03 %, +5.75e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 222 [214, 250] | 122 [119, 124] | +81.6 % | [+72.6 %, +110 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 12,400 [11,800, 12,500] | 122 [119, 124] | +9.98e+03 % | [+9.61e+03 %, +1.04e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 136 [132, 137] | 87 [86, 87] | +56.9 % | [+51.7 %, +58.1 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,540 [1,510, 1,760] | 87 [86, 87] | +1.68e+03 % | [+1.63e+03 %, +1.93e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 176 [172, 182] | 110 [109, 113] | +58.8 % | [+52.2 %, +66.1 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 21,500 [21,100, 21,700] | 110 [109, 113] | +1.94e+04 % | [+1.88e+04 %, +1.98e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 212 [201, 256] | 121 [115, 141] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 24,300 [23,400, 25,200] | 121 [115, 141] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 136 [133, 138] | 87 [86, 87] | +56.1 % | [+52.9 %, +60.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 19,400 [19,400, 19,500] | 87 [86, 87] | +2.23e+04 % | [+2.22e+04 %, +2.25e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 186 [181, 194] | 111 [109, 113] | +66.4 % | [+61.9 %, +78 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 22,300 [22,300, 22,900] | 111 [109, 113] | +2e+04 % | [+1.96e+04 %, +2.09e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 230 [214, 245] | 122 [120, 125] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 25,800 [24,500, 27,000] | 122 [120, 125] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 135 [134, 138] | 86.5 [86, 87] | +56.6 % | [+54 %, +58.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 102 [102, 103] | 86.5 [86, 87] | +18.5 % | [+17.2 %, +19.8 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 184 [179, 194] | 110 [109, 113] | +68 % | [+58.4 %, +78 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 7,760 [7,540, 7,990] | 110 [109, 113] | +6.96e+03 % | [+6.82e+03 %, +7.01e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M2 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 225 [211, 275] | 123 [116, 126] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 13,000 [12,500, 13,400] | 123 [116, 126] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M2 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,430 [2,820, 5,530] | 3,420 [3,360, 5,430] | +0.0872 % | [-16.9 %, +1.92 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M2 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,450 [3,340, 3,470] | 3,420 [3,360, 5,430] | +1.11 % | [-38.5 %, +2.56 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M2 update latency_p95_us | N4J-CY | K-CF-D | µs | 7,690 [5,470, 13,700] | 6,410 [6,190, 9,870] | +19.7 % | [-14.2 %, +38.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M2 update latency_p95_us | PG-CTE | K-CF-D | µs | 7,790 [7,070, 8,260] | 6,410 [6,190, 9,870] | +22.4 % | [-28.4 %, +29.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M2 update latency_p99_us | N4J-CY | K-CF-D | µs | 11,200 [7,700, 20,100] | 8,340 [8,100, 13,600] | +33.7 % | [-7.59 %, +47.7 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M2 update latency_p99_us | PG-CTE | K-CF-D | µs | 11,300 [10,200, 13,000] | 8,340 [8,100, 13,600] | +37.2 % | [-25.2 %, +55.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M3 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0422 [0.0354, 0.0476] | 0.0162 [0.0156, 0.0163] | +162 % | [+118 %, +193 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M3 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.157 [0.157, 0.159] | 0.0162 [0.0156, 0.0163] | +875 % | [+861 %, +904 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M3 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000186 [0.000156, 0.00021] | 7.13e-05 [6.88e-05, 7.18e-05] | +162 % | [+118 %, +193 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M3 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000691 [0.000689, 0.0007] | 7.13e-05 [6.88e-05, 7.18e-05] | +875 % | [+860 %, +904 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M3 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,810,000,000 [2,790,000,000, 2,840,000,000] | 29,100,000 [28,000,000, 31,300,000] | +9.6e+03 % | [+8.83e+03 %, +9.85e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 M3 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 1,380,000,000 [1,380,000,000, 1,400,000,000] | 29,100,000 [28,000,000, 31,300,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 M3 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 225 [225, 225] | 225 [225, 225] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M3 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 225 [225, 225] | 225 [225, 225] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 M3 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 202 [197, 208] | 104 [104, 106] | +93.3 % | [+89.4 %, +100 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 10,900 [10,800, 11,100] | 104 [104, 106] | +1.04e+04 % | [+1.01e+04 %, +1.06e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 278 [264, 317] | 128 [124, 129] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 17,600 [17,500, 18,100] | 128 [124, 129] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 358 [278, 402] | 140 [133, 150] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 20,000 [19,600, 20,500] | 140 [133, 150] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 166 [164, 167] | 104 [102, 106] | +58.7 % | [+54.7 %, +63.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 339 [329, 349] | 104 [102, 106] | +226 % | [+213 %, +236 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 240 [234, 258] | 124 [122, 128] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 5,440 [5,390, 5,520] | 124 [122, 128] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 338 [321, 366] | 139 [131, 152] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 10,000 [9,850, 10,200] | 139 [131, 152] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 152 [146, 160] | 100 [96, 104] | +50.8 % | [+44.6 %, +66.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 193 [173, 220] | 100 [96, 104] | +96.4 % | [+71.3 %, +122 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 213 [194, 270] | 122 [119, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 19,400 [19,100, 19,900] | 122 [119, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 275 [255, 366] | 135 [130, 172] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 19,900 [19,600, 20,300] | 135 [130, 172] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 161 [154, 164] | 102 [99, 107] | +55.3 % | [+47.2 %, +61.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 18,400 [18,300, 18,800] | 102 [99, 107] | +1.79e+04 % | [+1.71e+04 %, +1.85e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 229 [222, 273] | 126 [119, 129] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 20,000 [19,900, 20,100] | 126 [119, 129] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 382 [252, 427] | 148 [135, 176] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 20,800 [20,400, 21,800] | 148 [135, 176] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 162 [159, 169] | 106 [104, 108] | +53.8 % | [+48.1 %, +57.9 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 156 [155, 162] | 106 [104, 108] | +48.3 % | [+45.8 %, +51 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 M3 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 230 [210, 259] | 126 [121, 136] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 4,980 [4,870, 5,120] | 126 [121, 136] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 295 [248, 401] | 138 [126, 183] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 15,500 [15,000, 16,000] | 138 [126, 183] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 M3 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,510 [2,700, 6,150] | 3,560 [3,550, 5,780] | -1.77 % | [-24.1 %, +6.51 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M3 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,560 [3,550, 3,560] | 3,560 [3,550, 5,780] | -0.169 % | [-38.4 %, +0.451 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M3 update latency_p95_us | N4J-CY | K-CF-D | µs | 8,290 [5,470, 15,400] | 6,860 [6,800, 10,700] | +20.8 % | [-21.1 %, +44.2 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M3 update latency_p95_us | PG-CTE | K-CF-D | µs | 8,370 [8,310, 8,520] | 6,860 [6,800, 10,700] | +21.8 % | [-20.3 %, +22.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M3 update latency_p99_us | N4J-CY | K-CF-D | µs | 12,100 [7,580, 23,600] | 8,850 [8,440, 15,500] | +37.1 % | [-19.1 %, +52.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 M3 update latency_p99_us | PG-CTE | K-CF-D | µs | 12,200 [12,000, 12,600] | 8,850 [8,440, 15,500] | +38.7 % | [-22.2 %, +44.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 MH - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.05 [0.905, 1.1] | 0.349 [0.346, 0.351] | +202 % | [+158 %, +216 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 MH - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.69 [7.67, 7.74] | 0.349 [0.346, 0.351] | +2.11e+03 % | [+2.09e+03 %, +2.12e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 MH - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 9.18e-05 [9.02e-05, 9.57e-05] | 3.04e-05 [3.02e-05, 3.06e-05] | +202 % | [+195 %, +216 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 MH - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00946 [0.00934, 0.00961] | 3.04e-05 [3.02e-05, 3.06e-05] | +3.1e+04 % | [+3.07e+04 %, +3.14e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 MH - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,820,000,000 [2,800,000,000, 2,840,000,000] | 30,600,000 [29,500,000, 32,500,000] | +9.16e+03 % | [+8.54e+03 %, +9.47e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 MH - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 1,480,000,000 [1,470,000,000, 1,490,000,000] | 30,600,000 [29,500,000, 32,500,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 MH - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 11,400 [9,930, 11,400] | 11,400 [11,400, 11,400] | 0 % | [-12.6 %, 0 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 MH - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 798 [794, 815] | 11,400 [11,400, 11,400] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 119 [116, 122] | 51 [50, 52] | +134 % | [+127 %, +142 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 425,000 [417,000, 427,000] | 51 [50, 52] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 213 [198, 216] | 73.5 [73, 75] | +191 % | [+164 %, +195 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 561,000 [554,000, 568,000] | 73.5 [73, 75] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 308 [276, 322] | 97.5 [95, 101] | +214 % | [+185 %, +239 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 618,000 [608,000, 625,000] | 97.5 [95, 101] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 96 [90, 100] | 51 [50, 52] | +90.1 % | [+76.5 %, +98 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 272,000 [266,000, 274,000] | 51 [50, 52] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 192 [177, 197] | 74 [73, 75] | +161 % | [+136 %, +166 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 329,000 [322,000, 339,000] | 74 [73, 75] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 286 [244, 293] | 97 [96, 100] | +196 % | [+152 %, +205 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 385,000 [364,000, 389,000] | 97 [96, 100] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 84 [79, 88] | 50 [50, 51] | +67 % | [+54.9 %, +76 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 275,000 [269,000, 276,000] | 50 [50, 51] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 181 [164, 186] | 73.5 [72, 74] | +149 % | [+122 %, +153 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 473,000 [456,000, 508,000] | 73.5 [72, 74] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 272 [233, 274] | 96.5 [93, 101] | +177 % | [+140 %, +194 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 594,000 [588,000, 613,000] | 96.5 [93, 101] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 95 [90, 99] | 50 [50, 51] | +90 % | [+76.5 %, +98 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 535,000 [528,000, 539,000] | 50 [50, 51] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 190 [173, 195] | 73.5 [73, 75] | +160 % | [+131 %, +164 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 640,000 [628,000, 646,000] | 73.5 [73, 75] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 282 [240, 293] | 97 [93, 100] | +196 % | [+145 %, +210 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 685,000 [668,000, 694,000] | 97 [93, 100] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 94 [88, 98] | 50 [50, 51] | +88 % | [+72.5 %, +96 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 271,000 [266,000, 274,000] | 50 [50, 51] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 192 [174, 196] | 73.5 [73, 74] | +162 % | [+135 %, +167 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 330,000 [325,000, 337,000] | 73.5 [73, 74] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 283 [239, 294] | 95.5 [94, 101] | +198 % | [+144 %, +213 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 403,000 [368,000, 429,000] | 95.5 [94, 101] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH update latency_p50_us | N4J-CY | K-CF-D | µs | 14,800 [3,440, 477,000] | 4,880 [4,840, 7,760] | +202 % | [-29.4 %, +6.05e+03 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 MH update latency_p50_us | PG-CTE | K-CF-D | µs | 12,900 [12,800, 12,900] | 4,880 [4,840, 7,760] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH update latency_p95_us | N4J-CY | K-CF-D | µs | 63,100 [12,600, 772,000] | 9,690 [9,540, 19,100] | +548 % | [+30.1 %, +3.95e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH update latency_p95_us | PG-CTE | K-CF-D | µs | 43,000 [32,200, 72,800] | 9,690 [9,540, 19,100] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED |
| sparse-d4-10000 MH update latency_p99_us | N4J-CY | K-CF-D | µs | 94,400 [23,200, 846,000] | 13,200 [13,000, 29,500] | +616 % | [+78 %, +2.77e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 MH update latency_p99_us | PG-CTE | K-CF-D | µs | 151,000 [108,000, 191,000] | 13,200 [13,000, 29,500] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED |
| sparse-d4-10000 R1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.36 [1.27, 1.39] | 0.795 [0.792, 0.799] | +71.3 % | [+59 %, +74.9 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.803 [0.801, 0.807] | 0.795 [0.792, 0.799] | +1.03 % | [+0.326 %, +1.39 %] | 6/6 | 96.9 % | SIMILAR | - |
| sparse-d4-10000 R1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.986 [0.985, 0.987] | 0.795 [0.792, 0.799] | +24 % | [+23.4 %, +24.4 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000131 [0.000113, 0.000135] | 2.51e-05 [2.5e-05, 2.53e-05] | +418 % | [+348 %, +442 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000212 [0.000211, 0.00022] | 2.51e-05 [2.5e-05, 2.53e-05] | +746 % | [+737 %, +775 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00389 [0.00383, 0.0039] | 2.51e-05 [2.5e-05, 2.53e-05] | +1.54e+04 % | [+1.52e+04 %, +1.55e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,760,000,000 [2,740,000,000, 2,790,000,000] | 15,700,000 [14,900,000, 16,400,000] | +1.75e+04 % | [+1.67e+04 %, +1.84e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 125,000,000 [123,000,000, 126,000,000] | 15,700,000 [14,900,000, 16,400,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 R1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 125,000,000 [124,000,000, 126,000,000] | 15,700,000 [14,900,000, 16,400,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 R1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 10,300 [10,000, 11,100] | 31,200 [31,100, 31,300] | -66.9 % | [-67.9 %, -64.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 3,730 [3,620, 3,750] | 31,200 [31,100, 31,300] | -88 % | [-88.4 %, -88 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 250 [249, 253] | 31,200 [31,100, 31,300] | -99.2 % | [-99.2 %, -99.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 123 [117, 126] | 31 [31, 31] | +297 % | [+277 %, +306 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 774 [771, 798] | 31 [31, 31] | +2.4e+03 % | [+2.39e+03 %, +2.47e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 8,050 [7,990, 8,090] | 31 [31, 31] | +2.59e+04 % | [+2.57e+04 %, +2.6e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 174 [157, 179] | 37 [37, 37] | +370 % | [+324 %, +384 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 1,440 [1,430, 1,550] | 37 [37, 37] | +3.79e+03 % | [+3.77e+03 %, +4.08e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 12,300 [12,300, 12,400] | 37 [37, 37] | +3.33e+04 % | [+3.31e+04 %, +3.34e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 200 [187, 212] | 47 [47, 48] | +321 % | [+290 %, +351 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 1,800 [1,790, 2,010] | 47 [47, 48] | +3.72e+03 % | [+3.64e+03 %, +4.17e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 13,000 [12,900, 13,100] | 47 [47, 48] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 R1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 81 [78, 84] | 31 [31, 31] | +161 % | [+152 %, +171 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 129 [129, 130] | 31 [31, 31] | +316 % | [+316 %, +319 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 133 [132, 134] | 31 [31, 31] | +329 % | [+326 %, +332 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 131 [112, 135] | 37 [37, 37] | +254 % | [+203 %, +265 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 154 [153, 156] | 37 [37, 37] | +316 % | [+314 %, +322 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 274 [269, 276] | 37 [37, 37] | +642 % | [+627 %, +646 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 149 [135, 158] | 47.5 [47, 48] | +214 % | [+181 %, +236 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 166 [166, 169] | 47.5 [47, 48] | +251 % | [+246 %, +260 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 338 [338, 345] | 47.5 [47, 48] | +619 % | [+604 %, +621 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 77.5 [76, 80] | 31 [31, 31] | +150 % | [+145 %, +158 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 91 [91, 91] | 31 [31, 31] | +194 % | [+194 %, +194 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 13,100 [13,000, 13,200] | 31 [31, 31] | +4.22e+04 % | [+4.18e+04 %, +4.25e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 128 [109, 131] | 37 [37, 37] | +245 % | [+195 %, +254 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 102 [102, 102] | 37 [37, 37] | +176 % | [+176 %, +176 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 13,600 [13,400, 13,600] | 37 [37, 37] | +3.67e+04 % | [+3.61e+04 %, +3.67e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 145 [131, 154] | 47 [47, 48] | +206 % | [+173 %, +228 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 111 [110, 111] | 47 [47, 48] | +135 % | [+131 %, +136 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 13,800 [13,700, 14,000] | 47 [47, 48] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 R1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 77.5 [75, 80] | 31 [31, 31] | +150 % | [+142 %, +158 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 65 [65, 65] | 31 [31, 31] | +110 % | [+110 %, +110 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 66 [66, 67] | 31 [31, 31] | +113 % | [+113 %, +116 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 128 [109, 131] | 37 [37, 37] | +245 % | [+195 %, +254 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 83 [82, 83] | 37 [37, 37] | +124 % | [+122 %, +124 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 74 [74, 74] | 37 [37, 37] | +100 % | [+100 %, +100 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 145 [132, 153] | 47.5 [47, 48] | +205 % | [+175 %, +226 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 91.5 [91, 92] | 47.5 [47, 48] | +92.6 % | [+89.6 %, +95.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 86.5 [80, 93] | 47.5 [47, 48] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 R16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 6 [5.96, 6.02] | 4.46 [4.43, 4.53] | +34.7 % | [+31.5 %, +35.5 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.44 [7.44, 7.45] | 4.46 [4.43, 4.53] | +67 % | [+64.2 %, +67.8 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.71 [7.7, 7.72] | 4.46 [4.43, 4.53] | +72.8 % | [+69.8 %, +74.1 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000127 [0.000125, 0.000129] | 4.13e-05 [4.11e-05, 4.18e-05] | +207 % | [+198 %, +214 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.000352 [0.000343, 0.000366] | 4.13e-05 [4.11e-05, 4.18e-05] | +753 % | [+721 %, +784 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00908 [0.0089, 0.00924] | 4.13e-05 [4.11e-05, 4.18e-05] | +2.18e+04 % | [+2.15e+04 %, +2.22e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,760,000,000 [2,750,000,000, 2,800,000,000] | 16,500,000 [15,800,000, 17,100,000] | +1.67e+04 % | [+1.6e+04 %, +1.74e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 R16 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 306,000,000 [304,000,000, 307,000,000] | 16,500,000 [15,800,000, 17,100,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 R16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 340,000,000 [338,000,000, 341,000,000] | 16,500,000 [15,800,000, 17,100,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 R16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 46,600 [46,000, 46,900] | 107,000 [106,000, 107,000] | -56.3 % | [-57.1 %, -55.9 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 20,800 [20,100, 21,400] | 107,000 [106,000, 107,000] | -80.5 % | [-81 %, -80 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 837 [822, 850] | 107,000 [106,000, 107,000] | -99.2 % | [-99.2 %, -99.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 342 [334, 347] | 144 [143, 146] | +138 % | [+129 %, +140 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 1,230 [1,180, 1,300] | 144 [143, 146] | +754 % | [+723 %, +789 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 31,800 [30,600, 32,800] | 144 [143, 146] | +2.19e+04 % | [+2.09e+04 %, +2.27e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 693 [680, 701] | 240 [238, 241] | +189 % | [+182 %, +194 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 3,360 [3,290, 3,400] | 240 [238, 241] | +1.3e+03 % | [+1.28e+03 %, +1.31e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 63,700 [62,300, 66,600] | 240 [238, 241] | +2.64e+04 % | [+2.58e+04 %, +2.79e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,150 [1,090, 1,320] | 299 [296, 302] | +284 % | [+262 %, +343 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 14,200 [13,100, 15,800] | 299 [296, 302] | +4.69e+03 % | [+4.24e+03 %, +5.2e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 78,000 [76,000, 79,300] | 299 [296, 302] | +2.59e+04 % | [+2.51e+04 %, +2.67e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 297 [289, 299] | 144 [143, 146] | +106 % | [+97.9 %, +109 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 120 [115, 125] | 144 [143, 146] | -16.7 % | [-20.1 %, -13.8 %] | 6/6 | 96.9 % | FASTER | - |
| sparse-d4-10000 R16 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 983 [887, 1,090] | 144 [143, 146] | +577 % | [+520 %, +658 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 595 [586, 604] | 240 [238, 241] | +148 % | [+143 %, +154 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 398 [368, 436] | 240 [238, 241] | +65.8 % | [+54.6 %, +80.9 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 14,700 [14,500, 15,000] | 240 [238, 241] | +6.03e+03 % | [+5.93e+03 %, +6.18e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 1,020 [956, 1,140] | 300 [297, 302] | +239 % | [+218 %, +281 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 3,530 [3,010, 3,760] | 300 [297, 302] | +1.08e+03 % | [+900 %, +1.15e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 22,800 [22,200, 23,900] | 300 [297, 302] | +7.5e+03 % | [+7.31e+03 %, +7.95e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 294 [285, 297] | 144 [143, 146] | +104 % | [+95.2 %, +108 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 64 [62, 67] | 144 [143, 146] | -55.6 % | [-56.6 %, -53.8 %] | 6/6 | 96.9 % | FASTER | - |
| sparse-d4-10000 R16 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | 55,000 [53,900, 56,500] | 144 [143, 146] | +3.81e+04 % | [+3.7e+04 %, +3.94e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 589 [579, 598] | 240 [238, 241] | +145 % | [+140 %, +151 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 302 [277, 345] | 240 [238, 241] | +26 % | [+15.4 %, +43.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | 82,600 [81,300, 83,800] | 240 [238, 241] | +3.45e+04 % | [+3.36e+04 %, +3.48e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 1,020 [945, 1,120] | 300 [297, 304] | +240 % | [+211 %, +273 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 2,570 [2,180, 3,430] | 300 [297, 304] | +760 % | [+636 %, +1.04e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | 95,900 [93,600, 100,000] | 300 [297, 304] | +3.17e+04 % | [+3.11e+04 %, +3.32e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 293 [285, 296] | 144 [143, 146] | +103 % | [+95.2 %, +107 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 45.5 [44, 48] | 144 [143, 146] | -68.4 % | [-69.4 %, -67.1 %] | 6/6 | 96.9 % | FASTER | - |
| sparse-d4-10000 R16 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 708 [602, 1,060] | 144 [143, 146] | +387 % | [+321 %, +632 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 588 [574, 596] | 240 [238, 241] | +145 % | [+139 %, +150 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 266 [251, 285] | 240 [238, 241] | +11.1 % | [+4.58 %, +18.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 R16 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 14,900 [13,500, 15,700] | 240 [238, 241] | +6.11e+03 % | [+5.51e+03 %, +6.48e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 998 [963, 1,100] | 299 [295, 303] | +234 % | [+219 %, +267 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 2,460 [1,830, 3,260] | 299 [295, 303] | +725 % | [+518 %, +988 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 R16 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 23,300 [20,300, 24,300] | 299 [295, 303] | +7.63e+03 % | [+6.72e+03 %, +8.15e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-B1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.368 [0.353, 0.378] | 0.0572 [0.0418, 0.0638] | +553 % | [+470 %, +743 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0394 [0.0381, 0.041] | 0.0572 [0.0418, 0.0638] | -29.8 % | [-38.6 %, -8.85 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00117 [0.00112, 0.00134] | 0.000163 [0.00016, 0.000183] | +621 % | [+515 %, +675 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000118 [0.000114, 0.000122] | 0.000163 [0.00016, 0.000183] | -27.2 % | [-35.4 %, -24.2 %] | 6/6 | 96.9 % | SMALLER | - |
| sparse-d4-10000 U-B1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,790,000,000 [2,770,000,000, 2,820,000,000] | 21,000,000 [20,300,000, 22,200,000] | +1.32e+04 % | [+1.24e+04 %, +1.36e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 136,000,000 [136,000,000, 136,000,000] | 21,000,000 [20,300,000, 22,200,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 U-B1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 315 [258, 318] | 346 [237, 348] | -8.74 % | [-10.8 %, +8.87 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 327 [324, 332] | 346 [237, 348] | -5.09 % | [-6.51 %, +38 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 315 [258, 318] | 346 [237, 348] | -8.74 % | [-10.8 %, +8.87 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 327 [324, 332] | 346 [237, 348] | -5.09 % | [-6.51 %, +38 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,010 [3,000, 3,970] | 2,990 [2,990, 4,020] | +0.601 % | [-1.1 %, +0.802 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 U-B1 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,000 [3,000, 3,010] | 2,990 [2,990, 4,020] | +0.234 % | [-25.2 %, +0.468 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 update latency_p95_us | N4J-CY | K-CF-D | µs | 4,030 [4,020, 5,070] | 3,150 [3,100, 4,980] | +28.2 % | [+1.69 %, +29.8 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 update latency_p95_us | PG-CTE | K-CF-D | µs | 3,710 [3,150, 3,970] | 3,150 [3,100, 4,980] | +1.89 % | [-21.3 %, +27.2 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B1 update latency_p99_us | N4J-CY | K-CF-D | µs | 4,210 [4,130, 5,940] | 4,000 [3,930, 5,190] | +6.74 % | [+1.32 %, +14.5 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 U-B1 update latency_p99_us | PG-CTE | K-CF-D | µs | 4,040 [4,020, 5,080] | 4,000 [3,930, 5,190] | +2.02 % | [-22 %, +24.5 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 U-B16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.487 [0.421, 0.499] | 0.0746 [0.0609, 0.078] | +561 % | [+499 %, +591 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.102 [0.102, 0.106] | 0.0746 [0.0609, 0.078] | +39.6 % | [+30.3 %, +67.1 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00157 [0.0015, 0.00192] | 0.000235 [0.000221, 0.000267] | +590 % | [+533 %, +619 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000375 [0.000365, 0.000384] | 0.000235 [0.000221, 0.000267] | +57.5 % | [+41.7 %, +71.5 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,800,000,000 [2,780,000,000, 2,840,000,000] | 24,700,000 [24,000,000, 26,400,000] | +1.13e+04 % | [+1.05e+04 %, +1.15e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 141,000,000 [141,000,000, 142,000,000] | 24,700,000 [24,000,000, 26,400,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 U-B16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 305 [216, 309] | 323 [223, 325] | -4.73 % | [-6.38 %, -2.25 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 U-B16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 271 [263, 275] | 323 [223, 325] | -15.4 % | [-18.6 %, +18.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 4,880 [3,450, 4,940] | 5,160 [3,570, 5,190] | -4.73 % | [-6.38 %, -2.25 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 U-B16 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 4,340 [4,210, 4,400] | 5,160 [3,570, 5,190] | -15.4 % | [-18.6 %, +18.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 batch latency_p50_us | N4J-CY | K-CF-D | µs | 3,020 [3,010, 4,740] | 3,010 [3,010, 4,130] | +0.266 % | [-0.395 %, +14.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 batch latency_p50_us | PG-CTE | K-CF-D | µs | 3,980 [3,970, 3,980] | 3,010 [3,010, 4,130] | +31.9 % | [-3.63 %, +32.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 batch latency_p95_us | N4J-CY | K-CF-D | µs | 4,040 [4,040, 5,700] | 4,000 [3,990, 5,120] | +1.2 % | [-0.0493 %, +11.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 batch latency_p95_us | PG-CTE | K-CF-D | µs | 4,060 [4,060, 4,080] | 4,000 [3,990, 5,120] | +1.47 % | [-20.4 %, +2.11 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 batch latency_p99_us | N4J-CY | K-CF-D | µs | 4,710 [4,390, 7,010] | 4,140 [4,120, 5,350] | +13.9 % | [+6.6 %, +30.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B16 batch latency_p99_us | PG-CTE | K-CF-D | µs | 4,170 [4,140, 4,210] | 4,140 [4,120, 5,350] | +0.872 % | [-22.6 %, +1.64 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-10000 U-B256 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.521 [0.51, 0.546] | 0.181 [0.157, 0.183] | +199 % | [+180 %, +231 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B256 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.354 [0.349, 0.366] | 0.181 [0.157, 0.183] | +98.3 % | [+92.4 %, +123 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B256 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.0028 [0.00275, 0.00345] | 0.000749 [0.000718, 0.000837] | +274 % | [+265 %, +312 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B256 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0018 [0.00178, 0.00181] | 0.000749 [0.000718, 0.000837] | +140 % | [+113 %, +152 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B256 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,800,000,000 [2,790,000,000, 2,840,000,000] | 27,300,000 [25,900,000, 28,700,000] | +1.02e+04 % | [+9.65e+03 %, +1.07e+04 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 U-B256 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 162,000,000 [162,000,000, 163,000,000] | 27,300,000 [25,900,000, 28,700,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 U-B256 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 182 [148, 194] | 238 [183, 240] | -21.6 % | [-24.4 %, -19.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-B256 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 193 [190, 200] | 238 [183, 240] | -18.8 % | [-20.1 %, +4.58 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B256 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 46,500 [37,800, 49,600] | 60,800 [47,000, 61,500] | -21.6 % | [-24.4 %, -19.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-B256 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 49,300 [48,600, 51,100] | 60,800 [47,000, 61,500] | -18.8 % | [-20.1 %, +4.58 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B256 batch latency_p50_us | N4J-CY | K-CF-D | µs | 5,900 [5,030, 6,940] | 4,030 [4,020, 5,080] | +41.4 % | [+24.8 %, +47.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-B256 batch latency_p50_us | PG-CTE | K-CF-D | µs | 5,000 [5,000, 5,010] | 4,030 [4,020, 5,080] | +24.3 % | [-1.5 %, +24.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B256 batch latency_p95_us | N4J-CY | K-CF-D | µs | 6,100 [6,090, 7,970] | 5,140 [5,100, 6,560] | +18.9 % | [+18.4 %, +21.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-B256 batch latency_p95_us | PG-CTE | K-CF-D | µs | 6,020 [6,010, 6,060] | 5,140 [5,100, 6,560] | +17.1 % | [-8.29 %, +18.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B256 batch latency_p99_us | N4J-CY | K-CF-D | µs | 6,480 [6,210, 10,100] | 5,550 [5,400, 7,790] | +18.8 % | [+10.9 %, +29.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-B256 batch latency_p99_us | PG-CTE | K-CF-D | µs | 6,980 [6,120, 8,580] | 5,550 [5,400, 7,790] | +26.8 % | [-14 %, +54.2 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-bridge - rw_after_cut_us | N4J-CY | K-CF-D | µs | 144 [136, 155] | 107 [74.9, 123] | +33.6 % | [+16.6 %, +108 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-bridge - rw_after_cut_us | PG-CTE | K-CF-D | µs | 18,000 [17,900, 18,000] | 107 [74.9, 123] | +1.67e+04 % | [+1.44e+04 %, +2.4e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-bridge - rw_after_link_us | N4J-CY | K-CF-D | µs | 140 [132, 156] | 106 [74.2, 121] | +28.1 % | [+16 %, +110 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-bridge - rw_after_link_us | PG-CTE | K-CF-D | µs | 64.4 [55.7, 66.1] | 106 [74.2, 121] | -40 % | [-50.5 %, -12.9 %] | 6/6 | 96.9 % | FASTER | - |
| sparse-d4-10000 U-bridge - stack_cores_mean | N4J-CY | K-CF-D | cores | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-10000 U-bridge - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.697 [0.579, 0.702] | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-10000 U-bridge - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-10000 U-bridge - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0017 [0.00144, 0.00174] | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-10000 U-bridge - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-10000 U-bridge - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 146,000,000 [135,000,000, 148,000,000] | - - | - | - | 0/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-10000 U-bridge - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 660 [429, 732] | 636 [413, 665] | +2.6 % | [-10.9 %, +22.5 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-bridge - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 238 [232, 241] | 636 [413, 665] | -63 % | [-64.3 %, -41.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-bridge - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 330 [215, 366] | 318 [207, 333] | +2.6 % | [-10.9 %, +22.5 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-bridge - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 119 [116, 121] | 318 [207, 333] | -63 % | [-64.3 %, -41.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-bridge Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 142 [131, 154] | 105 [74, 120] | +29.4 % | [+18.3 %, +108 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-10000 U-bridge Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 68.5 [63, 70] | 105 [74, 120] | -34.8 % | [-43.3 %, -6.76 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-bridge Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 218 [179, 235] | 165 [81, 187] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 19,200 [18,400, 19,900] | 165 [81, 187] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 779 [731, 898] | 170 [83, 274] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 30,800 [27,900, 35,300] | 170 [83, 274] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge update latency_p50_us | N4J-CY | K-CF-D | µs | 2,860 [2,460, 4,070] | 2,920 [2,900, 4,810] | -2.33 % | [-15.9 %, -1.45 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-bridge update latency_p50_us | PG-CTE | K-CF-D | µs | 2,950 [2,920, 2,960] | 2,920 [2,900, 4,810] | +0.96 % | [-38.5 %, +1.65 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-10000 U-bridge update latency_p95_us | N4J-CY | K-CF-D | µs | 3,840 [2,960, 4,980] | 3,820 [2,980, 4,940] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge update latency_p95_us | PG-CTE | K-CF-D | µs | 3,650 [3,320, 3,850] | 3,820 [2,980, 4,940] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge update latency_p99_us | N4J-CY | K-CF-D | µs | 3,960 [3,780, 11,100] | 3,910 [3,200, 12,000] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 U-bridge update latency_p99_us | PG-CTE | K-CF-D | µs | 3,900 [3,820, 4,440] | 3,910 [3,200, 12,000] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-10000 observation - stack_total_peak_bytes | N4J-CY | K-CF-D | bytes | 2,820,000,000 [2,800,000,000, 2,840,000,000] | 30,900,000 [29,900,000, 32,700,000] | +9.05e+03 % | [+8.48e+03 %, +9.27e+03 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-10000 observation - stack_total_peak_bytes | PG-CTE | K-CF-D | bytes | 1,480,000,000 [1,480,000,000, 1,490,000,000] | 30,900,000 [29,900,000, 32,700,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED |
| sparse-d4-1000000 M1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.658 [0.633, 0.677] | 0.137 [0.136, 0.137] | +382 % | [+361 %, +394 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.71 [7.7, 7.75] | 0.137 [0.136, 0.137] | +5.54e+03 % | [+5.51e+03 %, +5.55e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.62 [7.6, 7.65] | 0.137 [0.136, 0.137] | +5.47e+03 % | [+5.44e+03 %, +5.48e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000185 [0.000178, 0.000191] | 3.87e-05 [3.84e-05, 3.9e-05] | +379 % | [+361 %, +394 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.0123 [0.0117, 0.0131] | 3.87e-05 [3.84e-05, 3.9e-05] | +3.16e+04 % | [+3.03e+04 %, +3.39e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0542 [0.0522, 0.0559] | 3.87e-05 [3.84e-05, 3.9e-05] | +1.4e+05 % | [+1.34e+05 %, +1.45e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,990,000,000 [2,980,000,000, 3,000,000,000] | 434,000,000 [418,000,000, 436,000,000] | +588 % | [+588 %, +616 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 14,300,000,000 [14,300,000,000, 14,300,000,000] | 434,000,000 [418,000,000, 436,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 16,200,000,000 [16,100,000,000, 16,200,000,000] | 434,000,000 [418,000,000, 436,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 3,500 [3,500, 3,500] | 3,500 [3,500, 3,500] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 M1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 614 [571, 639] | 3,500 [3,500, 3,500] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 138 [134, 143] | 3,500 [3,500, 3,500] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 554 [548, 556] | 66 [65, 67] | +740 % | [+718 %, +752 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 808,000 [767,000, 847,000] | 66 [65, 67] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,180,000 [1,120,000, 1,240,000] | 66 [65, 67] | - | - | 2/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 837 [827, 847] | 89 [88, 89] | +843 % | [+829 %, +852 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 1,440,000 [1,370,000, 1,520,000] | 89 [88, 89] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,180,000 [1,120,000, 1,240,000] | 89 [88, 89] | - | - | 2/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,000 [989, 1,040] | 104 [103, 105] | +866 % | [+842 %, +892 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 1,760,000 [1,700,000, 1,810,000] | 104 [103, 105] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,180,000 [1,120,000, 1,240,000] | 104 [103, 105] | - | - | 2/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 105 [104, 107] | 66 [65, 67] | +59.5 % | [+56.7 %, +62.1 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 353,000 [338,000, 375,000] | 66 [65, 67] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 278,000 [246,000, 1,810,000] | 66 [65, 67] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 155 [152, 158] | 89 [89, 90] | +74.1 % | [+68.9 %, +77.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 476,000 [446,000, 505,000] | 89 [89, 90] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,940,000 [1,930,000, 1,970,000] | 89 [89, 90] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 241 [230, 281] | 105 [103, 107] | +131 % | [+119 %, +163 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 523,000 [489,000, 544,000] | 105 [103, 107] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,990,000 [1,990,000, 2,000,000] | 105 [103, 107] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 100 [99, 103] | 60 [60, 60] | +66.7 % | [+65 %, +71.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-br latency_p50_us | PG-BFS | K-CF-D | µs | 362,000 [334,000, 378,000] | 60 [60, 60] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,800,000 [228,000, 1,860,000] | 60 [60, 60] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 149 [144, 153] | 86.5 [85, 88] | +70.8 % | [+63.6 %, +80 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-br latency_p95_us | PG-BFS | K-CF-D | µs | 482,000 [444,000, 511,000] | 86.5 [85, 88] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,910,000, 1,940,000] | 86.5 [85, 88] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 236 [213, 259] | 104 [101, 105] | +131 % | [+103 %, +149 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-br latency_p99_us | PG-BFS | K-CF-D | µs | 520,000 [483,000, 550,000] | 104 [101, 105] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,950,000 [1,930,000, 1,960,000] | 104 [101, 105] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 100 [99, 102] | 64 [64, 66] | +57 % | [+51.5 %, +59.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 354,000 [337,000, 378,000] | 64 [64, 66] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 64 [64, 66] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 149 [144, 152] | 87.5 [87, 89] | +70.3 % | [+64 %, +73.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 477,000 [447,000, 502,000] | 87.5 [87, 89] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 87.5 [87, 89] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 233 [210, 250] | 103 [102, 106] | +124 % | [+106 %, +145 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 525,000 [484,000, 543,000] | 103 [102, 106] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 103 [102, 106] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 99.5 [99, 102] | 64.5 [64, 66] | +54.7 % | [+50 %, +59.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 352,000 [339,000, 379,000] | 64.5 [64, 66] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 1,040,000 [232,000, 1,840,000] | 64.5 [64, 66] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 148 [144, 153] | 87.5 [87, 88] | +69.1 % | [+63.6 %, +75.9 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 476,000 [445,000, 505,000] | 87.5 [87, 88] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,910,000, 1,970,000] | 87.5 [87, 88] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 231 [205, 254] | 104 [102, 105] | +126 % | [+97.1 %, +142 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 525,000 [489,000, 541,000] | 104 [102, 105] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 2,000,000 [1,980,000, 2,000,000] | 104 [102, 105] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,340 [3,320, 3,380] | 3,260 [3,240, 3,340] | +2.17 % | [-0.0598 %, +4.25 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 M1 update latency_p50_us | PG-BFS | K-CF-D | µs | 12,100 [11,900, 12,200] | 3,260 [3,240, 3,340] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 update latency_p50_us | PG-CTE | K-CF-D | µs | 12,200 [11,300, 12,400] | 3,260 [3,240, 3,340] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 update latency_p95_us | N4J-CY | K-CF-D | µs | 7,750 [7,590, 7,860] | 6,020 [5,930, 6,500] | +28 % | [+18.6 %, +32.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 update latency_p95_us | PG-BFS | K-CF-D | µs | 51,300 [21,400, 59,000] | 6,020 [5,930, 6,500] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 update latency_p95_us | PG-CTE | K-CF-D | µs | 98,800 [65,100, 156,000] | 6,020 [5,930, 6,500] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M1 update latency_p99_us | N4J-CY | K-CF-D | µs | 11,000 [10,900, 11,300] | 7,850 [7,650, 8,480] | +39.3 % | [+31.9 %, +47.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M1 update latency_p99_us | PG-BFS | K-CF-D | µs | 112,000 [72,900, 146,000] | 7,850 [7,650, 8,480] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 M1 update latency_p99_us | PG-CTE | K-CF-D | µs | 122,000 [84,700, 175,000] | 7,850 [7,650, 8,480] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0599 [0.055, 0.0768] | 0.0198 [0.0196, 0.0204] | +196 % | [+178 %, +290 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M2 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.54 [7.52, 7.57] | 0.0198 [0.0196, 0.0204] | +3.8e+04 % | [+3.68e+04 %, +3.84e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00019 [0.000172, 0.000243] | 6.25e-05 [6.21e-05, 6.45e-05] | +196 % | [+174 %, +290 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M2 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0297 [0.0294, 0.0297] | 6.25e-05 [6.21e-05, 6.45e-05] | +4.71e+04 % | [+4.59e+04 %, +4.78e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,990,000,000 [2,980,000,000, 3,000,000,000] | 435,000,000 [418,000,000, 437,000,000] | +587 % | [+585 %, +616 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M2 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 16,200,000,000 [16,200,000,000, 16,200,000,000] | 435,000,000 [418,000,000, 437,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 312 [312, 312] | 312 [312, 312] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 M2 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 251 [251, 252] | 312 [312, 312] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 624 [617, 631] | 94.5 [94, 96] | +563 % | [+543 %, +568 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,190,000 [1,130,000, 1,330,000] | 94.5 [94, 96] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 918 [906, 939] | 119 [117, 122] | +674 % | [+644 %, +689 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,190,000 [1,130,000, 1,330,000] | 119 [117, 122] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,040 [1,000, 1,060] | 138 [132, 144] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,190,000 [1,130,000, 1,330,000] | 138 [132, 144] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 142 [141, 143] | 94.5 [94, 96] | +50.3 % | [+47.9 %, +51.1 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 977,000 [964,000, 986,000] | 94.5 [94, 96] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 179 [176, 181] | 118 [115, 121] | +53.2 % | [+45.5 %, +56 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,230,000 [1,230,000, 1,240,000] | 118 [115, 121] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 219 [209, 244] | 134 [129, 137] | +62.9 % | [+55.5 %, +83.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,290,000 [1,280,000, 1,300,000] | 134 [129, 137] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 138 [137, 140] | 94.5 [92, 96] | +46.6 % | [+42.7 %, +52.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 961,000 [938,000, 972,000] | 94.5 [92, 96] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 174 [165, 180] | 116 [114, 119] | +48.1 % | [+44.7 %, +55.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,220,000 [1,200,000, 1,230,000] | 116 [114, 119] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 205 [188, 309] | 133 [132, 142] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,250,000 [1,230,000, 1,250,000] | 133 [132, 142] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 138 [137, 140] | 92 [91, 93] | +49.7 % | [+48.4 %, +52.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 92 [91, 93] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 182 [170, 191] | 118 [114, 123] | +51.9 % | [+41.7 %, +63.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 118 [114, 123] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 332 [254, 372] | 136 [130, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 136 [130, 151] | - | - | 0/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 137 [136, 138] | 91.5 [90, 93] | +49.7 % | [+46.2 %, +53.3 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 978,000 [964,000, 992,000] | 91.5 [90, 93] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 176 [163, 180] | 116 [113, 119] | +50.4 % | [+44.2 %, +55.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,230,000 [1,230,000, 1,250,000] | 116 [113, 119] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 242 [218, 263] | 131 [124, 140] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,280,000 [1,280,000, 1,290,000] | 131 [124, 140] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,340 [3,320, 3,340] | 3,370 [3,360, 3,440] | -1.1 % | [-3.08 %, -0.594 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 M2 update latency_p50_us | PG-CTE | K-CF-D | µs | 9,390 [9,060, 9,660] | 3,370 [3,360, 3,440] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 update latency_p95_us | N4J-CY | K-CF-D | µs | 6,900 [6,480, 7,160] | 6,400 [5,820, 6,710] | +7.82 % | [-3.46 %, +15.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M2 update latency_p95_us | PG-CTE | K-CF-D | µs | 15,000 [14,800, 15,600] | 6,400 [5,820, 6,710] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M2 update latency_p99_us | N4J-CY | K-CF-D | µs | 10,200 [9,940, 10,400] | 8,380 [7,820, 8,850] | +22.4 % | [+12.4 %, +29.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M2 update latency_p99_us | PG-CTE | K-CF-D | µs | 18,700 [18,100, 21,700] | 8,380 [7,820, 8,850] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0461 [0.0382, 0.0534] | 0.015 [0.0149, 0.0156] | +207 % | [+156 %, +256 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M3 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.29 [7.21, 7.33] | 0.015 [0.0149, 0.0156] | +4.8e+04 % | [+4.69e+04 %, +4.86e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000241 [0.000199, 0.000279] | 7.84e-05 [7.8e-05, 8.13e-05] | +207 % | [+156 %, +256 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M3 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0396 [0.0393, 0.0398] | 7.84e-05 [7.8e-05, 8.13e-05] | +5.02e+04 % | [+4.84e+04 %, +5.08e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,990,000,000 [2,980,000,000, 3,000,000,000] | 436,000,000 [419,000,000, 438,000,000] | +586 % | [+584 %, +615 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 M3 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 16,800,000,000 [16,500,000,000, 17,100,000,000] | 436,000,000 [419,000,000, 438,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 189 [189, 189] | 189 [189, 189] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 M3 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 181 [181, 181] | 189 [189, 189] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 724 [712, 728] | 110 [106, 112] | +553 % | [+546 %, +585 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M3 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,180,000 [1,040,000, 1,210,000] | 110 [106, 112] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 995 [954, 1,030] | 130 [125, 137] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,380,000 [1,380,000, 1,480,000] | 130 [125, 137] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,150 [1,130, 1,280] | 143 [136, 164] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,380,000 [1,380,000, 1,480,000] | 143 [136, 164] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 172 [169, 179] | 109 [107, 111] | +57.5 % | [+52.3 %, +67.3 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M3 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 3,410 [3,030, 4,660] | 109 [107, 111] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 244 [234, 301] | 134 [130, 136] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 10,100 [9,620, 10,600] | 134 [130, 136] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 316 [255, 345] | 149 [137, 153] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 10,900 [10,600, 11,300] | 149 [137, 153] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 165 [157, 178] | 106 [102, 111] | +59.5 % | [+48.1 %, +61.8 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M3 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 3,200 [1,810, 6,650] | 106 [102, 111] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 222 [215, 239] | 131 [121, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 10,100 [8,390, 10,300] | 131 [121, 151] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 236 [216, 382] | 134 [128, 155] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 10,100 [8,390, 10,300] | 134 [128, 155] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 172 [159, 179] | 110 [108, 113] | +56.7 % | [+43.2 %, +62.7 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M3 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 110 [108, 113] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 234 [212, 299] | 132 [122, 134] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 132 [122, 134] | - | - | 0/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 400 [372, 476] | 156 [132, 214] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 156 [132, 214] | - | - | 0/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 165 [158, 181] | 110 [107, 112] | +50.2 % | [+41.1 %, +67.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 M3 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 3,760 [2,780, 5,600] | 110 [107, 112] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 240 [216, 335] | 130 [121, 151] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 8,970 [8,090, 10,100] | 130 [121, 151] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 289 [235, 462] | 159 [143, 200] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 10,300 [9,020, 10,800] | 159 [143, 200] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,410 [3,370, 3,420] | 3,440 [3,390, 3,460] | -0.761 % | [-1.79 %, -0.409 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 M3 update latency_p50_us | PG-CTE | K-CF-D | µs | 7,910 [7,430, 8,060] | 3,440 [3,390, 3,460] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 update latency_p95_us | N4J-CY | K-CF-D | µs | 7,270 [7,180, 7,370] | 6,610 [6,200, 6,690] | +10.7 % | [+9.03 %, +15.7 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M3 update latency_p95_us | PG-CTE | K-CF-D | µs | 14,700 [13,900, 15,100] | 6,610 [6,200, 6,690] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 M3 update latency_p99_us | N4J-CY | K-CF-D | µs | 10,600 [10,200, 10,800] | 8,190 [7,800, 8,480] | +28.1 % | [+24.2 %, +36.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M3 update latency_p99_us | PG-CTE | K-CF-D | µs | 17,500 [16,300, 18,700] | 8,190 [7,800, 8,480] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.3 [1.29, 1.33] | 0.262 [0.261, 0.262] | +395 % | [+392 %, +409 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 MH - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.63 [7.6, 7.65] | 0.262 [0.261, 0.262] | +2.81e+03 % | [+2.81e+03 %, +2.83e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000176 [0.000175, 0.000181] | 3.55e-05 [3.55e-05, 3.56e-05] | +395 % | [+392 %, +409 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 MH - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0549 [0.0538, 0.0574] | 3.55e-05 [3.55e-05, 3.56e-05] | +1.54e+05 % | [+1.51e+05 %, +1.62e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,000,000,000 [2,990,000,000, 3,010,000,000] | 436,000,000 [421,000,000, 438,000,000] | +586 % | [+586 %, +613 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 MH - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 16,300,000,000 [16,200,000,000, 16,300,000,000] | 436,000,000 [421,000,000, 438,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 7,270 [7,270, 7,270] | 7,270 [7,270, 7,270] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 MH - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 136 [131, 137] | 7,270 [7,270, 7,270] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 560 [557, 566] | 56 [56, 56] | +900 % | [+895 %, +911 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,550,000 [1,500,000, 1,600,000] | 56 [56, 56] | - | - | 2/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 858 [854, 866] | 82 [82, 83] | +942 % | [+934 %, +949 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,550,000 [1,500,000, 1,600,000] | 82 [82, 83] | - | - | 2/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 1,080 [1,050, 1,100] | 102 [100, 103] | +958 % | [+940 %, +1e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,550,000 [1,500,000, 1,600,000] | 102 [100, 103] | - | - | 2/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 103 [102, 106] | 56 [56, 56] | +83.9 % | [+82.1 %, +89.3 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 267,000 [248,000, 1,750,000] | 56 [56, 56] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 200 [196, 208] | 83 [82, 83] | +142 % | [+136 %, +151 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,940,000 [1,900,000, 1,970,000] | 83 [82, 83] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 366 [359, 378] | 102 [101, 103] | +261 % | [+252 %, +269 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,970,000 [1,930,000, 1,990,000] | 102 [101, 103] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 98.5 [98, 101] | 54 [54, 55] | +81.5 % | [+78.2 %, +87 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,810,000 [1,790,000, 1,850,000] | 54 [54, 55] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 196 [194, 203] | 80 [79, 80] | +147 % | [+142 %, +154 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,910,000, 1,960,000] | 80 [79, 80] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 348 [342, 356] | 99 [97, 103] | +251 % | [+239 %, +267 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,950,000 [1,920,000, 1,990,000] | 99 [97, 103] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 99 [99, 102] | 56 [55, 56] | +76.8 % | [+76.8 %, +83.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 56 [55, 56] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 196 [194, 202] | 81 [81, 82] | +141 % | [+140 %, +149 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 81 [81, 82] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 370 [348, 381] | 100 [99, 102] | +268 % | [+241 %, +285 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 100 [99, 102] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 98.5 [98, 101] | 56 [56, 56] | +75.9 % | [+75 %, +80.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 254,000 [221,000, 1,730,000] | 56 [56, 56] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 198 [196, 209] | 81.5 [81, 82] | +145 % | [+139 %, +155 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,920,000 [1,910,000, 1,970,000] | 81.5 [81, 82] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 361 [347, 370] | 100 [100, 103] | +258 % | [+247 %, +266 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,950,000 [1,920,000, 1,990,000] | 100 [100, 103] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH update latency_p50_us | N4J-CY | K-CF-D | µs | 5,280 [5,260, 5,400] | 4,210 [4,130, 4,290] | +25.6 % | [+22.8 %, +29.4 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH update latency_p50_us | PG-CTE | K-CF-D | µs | 12,800 [11,900, 12,900] | 4,210 [4,130, 4,290] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH update latency_p95_us | N4J-CY | K-CF-D | µs | 15,900 [15,800, 16,200] | 7,570 [7,540, 7,670] | +110 % | [+108 %, +112 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH update latency_p95_us | PG-CTE | K-CF-D | µs | 133,000 [110,000, 212,000] | 7,570 [7,540, 7,670] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 MH update latency_p99_us | N4J-CY | K-CF-D | µs | 25,400 [24,900, 26,000] | 9,930 [9,630, 10,100] | +158 % | [+156 %, +162 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 MH update latency_p99_us | PG-CTE | K-CF-D | µs | 140,000 [119,000, 222,000] | 9,930 [9,630, 10,100] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.06 [1.02, 1.1] | 0.818 [0.817, 0.819] | +29.2 % | [+24.7 %, +34.5 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 R1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.993 [0.993, 0.993] | 0.818 [0.817, 0.819] | +21.4 % | [+21.2 %, +21.5 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1 [1, 1] | 0.818 [0.817, 0.819] | +22.2 % | [+22.1 %, +22.3 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000232 [0.000224, 0.000241] | 2.73e-05 [2.72e-05, 2.74e-05] | +753 % | [+724 %, +786 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 R1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.00841 [0.0084, 0.00874] | 2.73e-05 [2.72e-05, 2.74e-05] | +3.08e+04 % | [+3.05e+04 %, +3.2e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.617 [0.616, 0.644] | 2.73e-05 [2.72e-05, 2.74e-05] | +2.26e+06 % | [+2.25e+06 %, +2.37e+06 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,940,000,000 [2,920,000,000, 2,960,000,000] | 307,000,000 [306,000,000, 308,000,000] | +857 % | [+854 %, +863 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 R1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 262,000,000 [261,000,000, 264,000,000] | 307,000,000 [306,000,000, 308,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 432,000,000 [430,000,000, 433,000,000] | 307,000,000 [306,000,000, 308,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 4,490 [4,480, 4,500] | 29,600 [29,400, 29,700] | -84.8 % | [-84.9 %, -84.8 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 117 [112, 117] | 29,600 [29,400, 29,700] | -99.6 % | [-99.6 %, -99.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 1.6 [1.53, 1.6] | 29,600 [29,400, 29,700] | -100 % | [-100 %, -100 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 554 [550, 554] | 33 [33, 33] | +1.58e+03 % | [+1.57e+03 %, +1.58e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 33,900 [33,600, 34,800] | 33 [33, 33] | +1.03e+05 % | [+1.02e+05 %, +1.05e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 872,000 [862,000, 898,000] | 33 [33, 33] | +2.64e+06 % | [+2.61e+06 %, +2.72e+06 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 826 [817, 830] | 41 [41, 43] | +1.9e+03 % | [+1.83e+03 %, +1.92e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 85,400 [85,000, 86,700] | 41 [41, 43] | +2.08e+05 % | [+1.98e+05 %, +2.11e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,470,000 [1,460,000, 1,480,000] | 41 [41, 43] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 996 [980, 1,010] | 51 [51, 52] | +1.83e+03 % | [+1.82e+03 %, +1.88e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 122,000 [121,000, 128,000] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,470,000 [1,460,000, 1,480,000] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 127 [125, 129] | 33 [33, 33] | +285 % | [+279 %, +291 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 151 [150, 152] | 33 [33, 33] | +358 % | [+355 %, +361 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 184 [135, 198] | 33 [33, 33] | +459 % | [+309 %, +500 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 138 [138, 141] | 41.5 [40, 42] | +236 % | [+229 %, +245 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 190 [188, 191] | 41.5 [40, 42] | +358 % | [+348 %, +378 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 512 [379, 518] | 41.5 [40, 42] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 194 [186, 218] | 51 [51, 52] | +279 % | [+265 %, +319 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 214 [209, 224] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 512 [379, 518] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 115 [114, 116] | 32 [32, 33] | +259 % | [+248 %, +263 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 97 [96, 98] | 32 [32, 33] | +203 % | [+194 %, +206 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 32 [32, 33] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 134 [133, 137] | 41 [40, 42] | +227 % | [+224 %, +238 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 122 [120, 123] | 41 [40, 42] | +199 % | [+190 %, +200 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 41 [40, 42] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 192 [180, 213] | 51 [51, 52] | +275 % | [+253 %, +310 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 138 [136, 148] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 51 [51, 52] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 115 [115, 116] | 33 [32, 33] | +250 % | [+248 %, +263 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 66 [66, 66] | 33 [32, 33] | +100 % | [+100 %, +106 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 90.5 [85, 102] | 33 [32, 33] | +178 % | [+158 %, +209 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 132 [131, 136] | 41 [40, 42] | +223 % | [+212 %, +230 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 102 [100, 107] | 41 [40, 42] | +147 % | [+143 %, +161 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 193 [183, 197] | 41 [40, 42] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 190 [180, 206] | 51 [51, 52] | +272 % | [+253 %, +304 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 124 [121, 127] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 193 [183, 197] | 51 [51, 52] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 6.76 [6.71, 6.77] | 4.53 [4.5, 4.55] | +49 % | [+48.4 %, +50.3 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 R16 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.73 [7.72, 7.75] | 4.53 [4.5, 4.55] | +70.6 % | [+69.8 %, +72 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.72 [7.71, 7.72] | 4.53 [4.5, 4.55] | +70.4 % | [+69.8 %, +71.4 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000245 [0.000244, 0.000254] | 4.31e-05 [4.27e-05, 4.37e-05] | +469 % | [+463 %, +489 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 R16 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.0145 [0.014, 0.0151] | 4.31e-05 [4.27e-05, 4.37e-05] | +3.37e+04 % | [+3.22e+04 %, +3.5e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.395 [0.381, 0.409] | 4.31e-05 [4.27e-05, 4.37e-05] | +9.24e+05 % | [+8.71e+05 %, +9.47e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,940,000,000 [2,930,000,000, 2,960,000,000] | 308,000,000 [307,000,000, 310,000,000] | +856 % | [+850 %, +859 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 R16 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 2,400,000,000 [2,400,000,000, 2,400,000,000] | 308,000,000 [307,000,000, 310,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 4,050,000,000 [4,030,000,000, 4,110,000,000] | 308,000,000 [307,000,000, 310,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 27,200 [26,600, 27,300] | 104,000 [102,000, 104,000] | -73.7 % | [-74.4 %, -73.5 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 522 [507, 545] | 104,000 [102,000, 104,000] | -99.5 % | [-99.5 %, -99.5 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 19 [18.6, 19.8] | 104,000 [102,000, 104,000] | -100 % | [-100 %, -100 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 842 [834, 855] | 148 [148, 151] | +464 % | [+460 %, +478 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 113,000 [108,000, 117,000] | 148 [148, 151] | +7.63e+04 % | [+7.25e+04 %, +7.85e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,700,000 [818,000, 1,760,000] | 148 [148, 151] | +1.14e+06 % | [+5.41e+05 %, +1.19e+06 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 1,790 [1,780, 1,840] | 246 [245, 251] | +631 % | [+614 %, +642 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 280,000 [271,000, 289,000] | 246 [245, 251] | +1.14e+05 % | [+1.1e+05 %, +1.17e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,880,000 [818,000, 1,930,000] | 246 [245, 251] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 6,200 [5,620, 6,970] | 310 [304, 317] | +1.88e+03 % | [+1.75e+03 %, +2.16e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 378,000 [364,000, 406,000] | 310 [304, 317] | +1.21e+05 % | [+1.17e+05 %, +1.33e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,880,000 [818,000, 1,930,000] | 310 [304, 317] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 144 [142, 147] | 148 [148, 151] | -3.34 % | [-4.05 %, -1.35 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 287 [280, 297] | 148 [148, 151] | +93.3 % | [+89.2 %, +99.3 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 746 [629, 985] | 148 [148, 151] | +402 % | [+325 %, +566 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 642 [607, 679] | 246 [245, 251] | +160 % | [+147 %, +171 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 13,000 [12,000, 13,600] | 246 [245, 251] | +5.17e+03 % | [+4.78e+03 %, +5.35e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 12,600 [11,800, 16,400] | 246 [245, 251] | +4.95e+03 % | [+4.68e+03 %, +6.57e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 3,430 [3,030, 3,540] | 308 [303, 316] | +1e+03 % | [+901 %, +1.05e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 21,000 [19,000, 21,900] | 308 [303, 316] | +6.63e+03 % | [+6.17e+03 %, +6.96e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 19,900 [18,000, 22,700] | 308 [303, 316] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 140 [137, 142] | 148 [147, 150] | -5.71 % | [-7.43 %, -4.08 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 162 [144, 172] | 148 [147, 150] | +9.46 % | [-2.7 %, +17 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 148 [147, 150] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 622 [587, 661] | 246 [244, 250] | +153 % | [+139 %, +164 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 12,100 [10,400, 12,700] | 246 [244, 250] | +4.82e+03 % | [+4.11e+03 %, +5.1e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 246 [244, 250] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 3,380 [2,880, 3,790] | 308 [303, 314] | +988 % | [+850 %, +1.15e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 21,000 [19,800, 24,100] | 308 [303, 314] | +6.8e+03 % | [+6.22e+03 %, +7.82e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 308 [303, 314] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 138 [136, 141] | 148 [147, 150] | -6.72 % | [-8.11 %, -5.41 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 119 [111, 130] | 148 [147, 150] | -19.6 % | [-26 %, -12.2 %] | 6/6 | 96.9 % | FASTER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 147 [125, 189] | 148 [147, 150] | -0.788 % | [-15.5 %, +27.7 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 616 [593, 663] | 246 [244, 250] | +150 % | [+141 %, +165 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 12,600 [12,200, 13,000] | 246 [244, 250] | +5.03e+03 % | [+4.8e+03 %, +5.22e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 11,300 [10,600, 18,400] | 246 [244, 250] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 R16 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 3,230 [2,920, 3,530] | 307 [302, 315] | +936 % | [+867 %, +1.06e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 R16 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 21,100 [20,100, 22,400] | 307 [302, 315] | +6.82e+03 % | [+6.39e+03 %, +7.02e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| sparse-d4-1000000 R16 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 19,600 [12,400, 41,600] | 307 [302, 315] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.416 [0.404, 0.447] | 0.101 [0.0986, 0.103] | +317 % | [+293 %, +343 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0886 [0.0846, 0.0908] | 0.101 [0.0986, 0.103] | -12.7 % | [-17 %, -7.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00135 [0.0013, 0.00143] | 0.000309 [0.000301, 0.00031] | +337 % | [+320 %, +360 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000318 [0.000301, 0.000328] | 0.000309 [0.000301, 0.00031] | +3.03 % | [-2.75 %, +7.6 %] | 6/6 | 96.9 % | SIMILAR | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,970,000,000 [2,960,000,000, 2,990,000,000] | 372,000,000 [337,000,000, 375,000,000] | +697 % | [+690 %, +785 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 208,000,000 [207,000,000, 209,000,000] | 372,000,000 [337,000,000, 375,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 307 [300, 312] | 322 [319, 325] | -4.38 % | [-6.55 %, -3.35 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 271 [268, 279] | 322 [319, 325] | -15 % | [-17 %, -13.3 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 307 [300, 312] | 322 [319, 325] | -4.38 % | [-6.55 %, -3.35 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 271 [268, 279] | 322 [319, 325] | -15 % | [-17 %, -13.3 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,020 [3,010, 3,030] | 3,040 [3,030, 3,060] | -0.788 % | [-1.18 %, -0.198 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,970 [3,950, 3,980] | 3,040 [3,030, 3,060] | +30.4 % | [+29.8 %, +31.1 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 update latency_p95_us | N4J-CY | K-CF-D | µs | 4,060 [4,050, 4,090] | 4,020 [3,960, 4,060] | +1.34 % | [-0.148 %, +2.62 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 update latency_p95_us | PG-CTE | K-CF-D | µs | 4,980 [4,960, 4,990] | 4,020 [3,960, 4,060] | +23.8 % | [+22.7 %, +25.5 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B1 update latency_p99_us | N4J-CY | K-CF-D | µs | 4,860 [4,560, 4,930] | 4,700 [4,670, 4,740] | +3.04 % | [-2.31 %, +4.44 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 update latency_p99_us | PG-CTE | K-CF-D | µs | 5,070 [5,070, 5,120] | 4,700 [4,670, 4,740] | +7.93 % | [+7.17 %, +8.74 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.433 [0.404, 0.48] | 0.182 [0.179, 0.184] | +136 % | [+123 %, +162 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.155 [0.154, 0.161] | 0.182 [0.179, 0.184] | -14.2 % | [-16.7 %, -12 %] | 6/6 | 96.9 % | SMALLER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00146 [0.00138, 0.0016] | 0.000666 [0.000648, 0.000682] | +121 % | [+106 %, +141 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000682 [0.000637, 0.00076] | 0.000666 [0.000648, 0.000682] | +3.57 % | [-4.67 %, +17.2 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,990,000,000 [2,980,000,000, 3,000,000,000] | 404,000,000 [371,000,000, 407,000,000] | +638 % | [+633 %, +708 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 387,000,000 [383,000,000, 387,000,000] | 404,000,000 [371,000,000, 407,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 290 [278, 294] | 270 [265, 273] | +8.36 % | [+1.72 %, +10.2 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 221 [202, 237] | 270 [265, 273] | -17.5 % | [-26.1 %, -11.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 4,650 [4,440, 4,710] | 4,310 [4,250, 4,360] | +8.36 % | [+1.72 %, +10.2 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 3,540 [3,230, 3,790] | 4,310 [4,250, 4,360] | -17.5 % | [-26.1 %, -11.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 batch latency_p50_us | N4J-CY | K-CF-D | µs | 3,070 [3,050, 3,940] | 3,840 [3,820, 3,890] | -20.2 % | [-21.5 %, +3.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-B16 batch latency_p50_us | PG-CTE | K-CF-D | µs | 4,920 [4,030, 5,000] | 3,840 [3,820, 3,890] | +27.6 % | [+4.4 %, +31 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 batch latency_p95_us | N4J-CY | K-CF-D | µs | 4,100 [4,090, 4,130] | 4,680 [4,620, 4,720] | -12.2 % | [-12.9 %, -10.7 %] | 6/6 | 96.9 % | FASTER | - |
| sparse-d4-1000000 U-B16 batch latency_p95_us | PG-CTE | K-CF-D | µs | 6,000 [5,220, 6,060] | 4,680 [4,620, 4,720] | +28.9 % | [+10.6 %, +31 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B16 batch latency_p99_us | N4J-CY | K-CF-D | µs | 5,020 [4,940, 5,060] | 5,680 [5,380, 5,880] | -12.2 % | [-14.4 %, -6.25 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 batch latency_p99_us | PG-CTE | K-CF-D | µs | 7,140 [6,090, 8,000] | 5,680 [5,380, 5,880] | +24.6 % | [+7.34 %, +42.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.561 [0.539, 0.583] | 0.324 [0.32, 0.328] | +74.1 % | [+66.3 %, +79.7 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B256 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.409 [0.406, 0.415] | 0.324 [0.32, 0.328] | +27.2 % | [+25.1 %, +27.7 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00319 [0.0031, 0.00332] | 0.00161 [0.00156, 0.00162] | +101 % | [+92.3 %, +107 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B256 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00238 [0.00234, 0.0024] | 0.00161 [0.00156, 0.00162] | +47.9 % | [+46.2 %, +52.2 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,990,000,000 [2,980,000,000, 3,000,000,000] | 431,000,000 [419,000,000, 433,000,000] | +592 % | [+591 %, +617 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 U-B256 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 426,000,000 [425,000,000, 426,000,000] | 431,000,000 [419,000,000, 433,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 172 [170, 174] | 198 [197, 201] | -13.4 % | [-14.7 %, -12.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 U-B256 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 170 [168, 171] | 198 [197, 201] | -14.2 % | [-16.4 %, -13.1 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 44,000 [43,600, 44,400] | 50,700 [50,500, 51,400] | -13.4 % | [-14.7 %, -12.2 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 U-B256 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 43,500 [43,000, 43,900] | 50,700 [50,500, 51,400] | -14.2 % | [-16.4 %, -13.1 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 batch latency_p50_us | N4J-CY | K-CF-D | µs | 5,980 [5,980, 5,990] | 5,000 [4,950, 5,030] | +19.7 % | [+18.9 %, +20.9 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 U-B256 batch latency_p50_us | PG-CTE | K-CF-D | µs | 5,940 [5,940, 5,960] | 5,000 [4,950, 5,030] | +18.8 % | [+18.4 %, +20 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 batch latency_p95_us | N4J-CY | K-CF-D | µs | 6,120 [6,110, 6,140] | 6,500 [6,390, 6,620] | -5.84 % | [-7.32 %, -4.36 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 batch latency_p95_us | PG-CTE | K-CF-D | µs | 6,540 [6,380, 6,870] | 6,500 [6,390, 6,620] | +0.866 % | [-1.54 %, +4.76 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-B256 batch latency_p99_us | N4J-CY | K-CF-D | µs | 6,620 [6,540, 6,890] | 7,460 [7,280, 7,620] | -10.2 % | [-12 %, -8.63 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 batch latency_p99_us | PG-CTE | K-CF-D | µs | 9,330 [8,650, 10,400] | 7,460 [7,280, 7,620] | +25.2 % | [+15.6 %, +40.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - rw_after_cut_us | N4J-CY | K-CF-D | µs | 143 [133, 157] | 91.9 [86.6, 101] | +52 % | [+42.2 %, +79.1 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 U-bridge - rw_after_cut_us | PG-CTE | K-CF-D | µs | 83.2 [78.1, 92.9] | 91.9 [86.6, 101] | -8.56 % | [-13.2 %, -3.92 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - rw_after_link_us | N4J-CY | K-CF-D | µs | 136 [130, 158] | 93.3 [83.2, 102] | +47.9 % | [+32.7 %, +89.3 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 U-bridge - rw_after_link_us | PG-CTE | K-CF-D | µs | 83.7 [77.7, 88.7] | 93.3 [83.2, 102] | -5.86 % | [-17.2 %, -3.06 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - stack_cores_mean | N4J-CY | K-CF-D | cores | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-1000000 U-bridge - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.994 [0.994, 0.995] | - - | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-1000000 U-bridge - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.191 [0.191, 0.191] | - - | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| sparse-d4-1000000 U-bridge - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 538,000,000 [537,000,000, 542,000,000] | - - | - | - | 0/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 658 [648, 670] | 663 [657, 673] | -0.629 % | [-3.08 %, +1.87 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 5.16 [5.16, 5.16] | 663 [657, 673] | -99.2 % | [-99.2 %, -99.2 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 329 [324, 335] | 331 [329, 336] | -0.629 % | [-3.08 %, +1.87 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 2.83 [2.83, 2.83] | 331 [329, 336] | -99.1 % | [-99.2 %, -99.1 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 136 [131, 157] | 91.5 [84, 100] | +50.2 % | [+36 %, +82.6 %] | 6/6 | 96.9 % | SLOWER | - |
| sparse-d4-1000000 U-bridge Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 82.5 [78, 92] | 91.5 [84, 100] | -7.49 % | [-14 %, -1.08 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 186 [176, 229] | 110 [98, 158] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 150 [128, 165] | 110 [98, 158] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 763 [725, 831] | 128 [121, 188] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 257 [214, 287] | 128 [121, 188] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge update latency_p50_us | N4J-CY | K-CF-D | µs | 2,860 [2,850, 2,870] | 2,910 [2,900, 2,910] | -1.58 % | [-2.13 %, -1.24 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge update latency_p50_us | PG-CTE | K-CF-D | µs | 2,980 [2,960, 3,140] | 2,910 [2,900, 2,910] | +2.69 % | [+1.58 %, +7.99 %] | 6/6 | 96.9 % | EQUIVALENT | BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge update latency_p95_us | N4J-CY | K-CF-D | µs | 3,170 [2,940, 3,810] | 3,010 [2,980, 3,200] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge update latency_p95_us | PG-CTE | K-CF-D | µs | 4,520 [4,470, 5,440] | 3,010 [2,980, 3,200] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 U-bridge update latency_p99_us | N4J-CY | K-CF-D | µs | 3,840 [3,500, 4,180] | 3,790 [3,490, 3,910] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge update latency_p99_us | PG-CTE | K-CF-D | µs | 6,420 [4,920, 7,940] | 3,790 [3,490, 3,910] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| sparse-d4-1000000 observation - stack_total_peak_bytes | N4J-CY | K-CF-D | bytes | 3,400,000,000 [3,370,000,000, 3,420,000,000] | 437,000,000 [423,000,000, 439,000,000] | +679 % | [+673 %, +696 %] | 6/6 | 96.9 % | LARGER | - |
| sparse-d4-1000000 observation - stack_total_peak_bytes | PG-CTE | K-CF-D | bytes | 18,100,000,000 [18,000,000,000, 18,300,000,000] | 437,000,000 [423,000,000, 439,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |

## G1-R, 1.9.0

| Cell | X | Y | Unit | X median [interval] | Y median [interval] | Change X vs Y | Interval | Rounds | Coverage | Class | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| snap-webgoogle M1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.19 [1.18, 1.21] | 0.117 [0.116, 0.117] | +918 % | [+909 %, +940 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.7 [7.69, 7.71] | 0.117 [0.116, 0.117] | +6.49e+03 % | [+6.46e+03 %, +6.53e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.63 [7.6, 7.63] | 0.117 [0.116, 0.117] | +6.42e+03 % | [+6.4e+03 %, +6.46e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000396 [0.000391, 0.000401] | 3.88e-05 [3.86e-05, 3.89e-05] | +918 % | [+908 %, +940 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.0218 [0.0204, 0.0231] | 3.88e-05 [3.86e-05, 3.89e-05] | +5.61e+04 % | [+5.25e+04 %, +5.93e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0765 [0.073, 0.0783] | 3.88e-05 [3.86e-05, 3.89e-05] | +1.97e+05 % | [+1.89e+05 %, +2.02e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,040,000,000 [3,020,000,000, 3,080,000,000] | 475,000,000 [464,000,000, 499,000,000] | +538 % | [+512 %, +564 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 18,400,000,000 [18,000,000,000, 18,700,000,000] | 475,000,000 [464,000,000, 499,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 29,900,000,000 [29,800,000,000, 29,900,000,000] | 475,000,000 [464,000,000, 499,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 2,970 [2,970, 2,970] | 2,970 [2,970, 2,970] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle M1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 343 [327, 369] | 2,970 [2,970, 2,970] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 97.4 [95.7, 102] | 2,970 [2,970, 2,970] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 765 [759, 772] | 68 [67, 68] | +1.03e+03 % | [+1.02e+03 %, +1.05e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 1,040,000 [968,000, 1,080,000] | 68 [67, 68] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,330,000 [1,160,000, 1,640,000] | 68 [67, 68] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 1,700 [1,670, 1,730] | 91 [90, 91] | +1.76e+03 % | [+1.74e+03 %, +1.82e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 1,800,000 [1,780,000, 1,830,000] | 91 [90, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,960,000 [1,840,000, 2,000,000] | 91 [90, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 4,400 [3,940, 5,000] | 106 [105, 106] | +4.07e+03 % | [+3.61e+03 %, +4.61e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 1,960,000 [1,950,000, 1,970,000] | 106 [105, 106] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,960,000 [1,840,000, 2,000,000] | 106 [105, 106] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 267 [264, 268] | 67.5 [67, 68] | +293 % | [+288 %, +300 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 657,000 [628,000, 680,000] | 67.5 [67, 68] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 1,330,000 [1,300,000, 1,370,000] | 67.5 [67, 68] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 840 [838, 850] | 91 [91, 91] | +824 % | [+821 %, +834 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 1,090,000 [1,020,000, 1,140,000] | 91 [91, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,940,000 [1,920,000, 1,950,000] | 91 [91, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 2,850 [1,870, 3,100] | 106 [105, 110] | +2.62e+03 % | [+1.68e+03 %, +2.83e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 1,460,000 [1,420,000, 1,580,000] | 106 [105, 110] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,990,000 [1,980,000, 2,000,000] | 106 [105, 110] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 110 [109, 112] | 63 [62, 63] | +76.2 % | [+73 %, +77.8 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-br latency_p50_us | PG-BFS | K-CF-D | µs | 606,000 [571,000, 635,000] | 63 [62, 63] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,280,000 [1,230,000, 1,340,000] | 63 [62, 63] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 244 [240, 251] | 89 [88, 89] | +175 % | [+170 %, +185 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-br latency_p95_us | PG-BFS | K-CF-D | µs | 788,000 [733,000, 817,000] | 89 [88, 89] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,920,000 [1,870,000, 1,940,000] | 89 [88, 89] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 2,050 [724, 3,130] | 105 [104, 107] | +1.86e+03 % | [+583 %, +2.88e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-br latency_p99_us | PG-BFS | K-CF-D | µs | 868,000 [796,000, 894,000] | 105 [104, 107] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,990,000 [1,910,000, 2,000,000] | 105 [104, 107] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 137 [136, 140] | 67 [66, 67] | +106 % | [+104 %, +109 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 623,000 [582,000, 651,000] | 67 [66, 67] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 67 [66, 67] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 762 [759, 776] | 90 [89, 90] | +752 % | [+743 %, +764 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 870,000 [793,000, 937,000] | 90 [89, 90] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 90 [89, 90] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 2,940 [2,060, 3,580] | 106 [104, 109] | +2.7e+03 % | [+1.85e+03 %, +3.28e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 1,120,000 [1,090,000, 1,240,000] | 106 [104, 109] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 106 [104, 109] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 134 [133, 137] | 67 [66, 67] | +102 % | [+100 %, +104 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 618,000 [578,000, 649,000] | 67 [66, 67] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 1,230,000 [1,140,000, 1,270,000] | 67 [66, 67] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 776 [760, 779] | 90 [89, 91] | +759 % | [+744 %, +775 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 858,000 [850,000, 946,000] | 90 [89, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,890,000, 1,940,000] | 90 [89, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 2,840 [2,450, 3,390] | 105 [103, 106] | +2.63e+03 % | [+2.24e+03 %, +3.13e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 1,120,000 [1,090,000, 1,180,000] | 105 [103, 106] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,990,000 [1,960,000, 1,990,000] | 105 [103, 106] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,270 [3,260, 3,310] | 3,260 [3,220, 3,300] | +0.338 % | [-0.909 %, +1.91 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle M1 update latency_p50_us | PG-BFS | K-CF-D | µs | 12,500 [12,000, 12,700] | 3,260 [3,220, 3,300] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 update latency_p50_us | PG-CTE | K-CF-D | µs | 13,000 [12,600, 13,100] | 3,260 [3,220, 3,300] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 update latency_p95_us | N4J-CY | K-CF-D | µs | 7,180 [6,780, 7,400] | 6,220 [5,970, 6,340] | +15.4 % | [+7.01 %, +20.4 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| snap-webgoogle M1 update latency_p95_us | PG-BFS | K-CF-D | µs | 145,000 [112,000, 177,000] | 6,220 [5,970, 6,340] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 update latency_p95_us | PG-CTE | K-CF-D | µs | 137,000 [108,000, 173,000] | 6,220 [5,970, 6,340] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M1 update latency_p99_us | N4J-CY | K-CF-D | µs | 11,200 [11,000, 11,500] | 8,280 [8,010, 8,670] | +34.8 % | [+32.1 %, +40.3 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M1 update latency_p99_us | PG-BFS | K-CF-D | µs | 183,000 [139,000, 222,000] | 8,280 [8,010, 8,670] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle M1 update latency_p99_us | PG-CTE | K-CF-D | µs | 144,000 [114,000, 176,000] | 8,280 [8,010, 8,670] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.144 [0.134, 0.171] | 0.0258 [0.0254, 0.0263] | +465 % | [+418 %, +552 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M2 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.56 [7.55, 7.59] | 0.0258 [0.0254, 0.0263] | +2.93e+04 % | [+2.87e+04 %, +2.96e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000326 [0.000303, 0.000389] | 5.86e-05 [5.77e-05, 5.97e-05] | +465 % | [+418 %, +552 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M2 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0322 [0.0311, 0.0323] | 5.86e-05 [5.77e-05, 5.97e-05] | +5.43e+04 % | [+5.3e+04 %, +5.58e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,040,000,000 [3,030,000,000, 3,080,000,000] | 474,000,000 [464,000,000, 499,000,000] | +539 % | [+513 %, +564 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M2 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 29,800,000,000 [29,800,000,000, 29,900,000,000] | 474,000,000 [464,000,000, 499,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 435 [435, 435] | 435 [435, 435] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle M2 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 232 [231, 236] | 435 [435, 435] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 801 [790, 808] | 88 [88, 89] | +810 % | [+788 %, +818 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,660,000 [1,550,000, 1,760,000] | 88 [88, 89] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 1,660 [1,640, 1,690] | 114 [111, 114] | +1.37e+03 % | [+1.34e+03 %, +1.4e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,870,000 [1,770,000, 1,970,000] | 114 [111, 114] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 2,500 [2,390, 2,580] | 125 [121, 131] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M2 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,870,000 [1,770,000, 1,970,000] | 125 [121, 131] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 277 [267, 278] | 88 [87, 88] | +215 % | [+203 %, +220 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 1,330,000 [1,310,000, 1,340,000] | 88 [87, 88] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 832 [825, 836] | 112 [111, 114] | +643 % | [+631 %, +653 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,860,000 [1,860,000, 1,880,000] | 112 [111, 114] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 986 [975, 1,020] | 124 [120, 126] | +701 % | [+683 %, +712 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,970,000 [1,950,000, 1,980,000] | 124 [120, 126] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 134 [133, 136] | 88 [87, 91] | +51.7 % | [+48.4 %, +54.5 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,280,000 [1,260,000, 1,290,000] | 88 [87, 91] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 171 [166, 178] | 112 [109, 112] | +54.3 % | [+48.2 %, +58.9 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,440,000 [1,440,000, 1,470,000] | 112 [109, 112] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 300 [285, 316] | 124 [118, 143] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M2 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,520,000 [1,460,000, 1,590,000] | 124 [118, 143] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 158 [154, 162] | 87 [86, 88] | +82.2 % | [+75 %, +88.4 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 87 [86, 88] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 740 [726, 758] | 112 [110, 115] | +562 % | [+558 %, +576 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 112 [110, 115] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 1,010 [912, 1,230] | 132 [120, 136] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M2 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 132 [120, 136] | - | - | 0/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 150 [149, 153] | 86.5 [86, 87] | +74.4 % | [+71.3 %, +77.9 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 1,260,000 [1,250,000, 1,280,000] | 86.5 [86, 87] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 763 [751, 790] | 111 [110, 114] | +583 % | [+577 %, +605 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,460,000 [1,420,000, 1,480,000] | 111 [110, 114] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 1,100 [1,060, 1,240] | 121 [117, 126] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M2 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,520,000 [1,480,000, 1,600,000] | 121 [117, 126] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,660 [3,620, 3,760] | 3,580 [3,520, 3,590] | +2.21 % | [+1 %, +5.44 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle M2 update latency_p50_us | PG-CTE | K-CF-D | µs | 9,740 [9,460, 10,100] | 3,580 [3,520, 3,590] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 update latency_p95_us | N4J-CY | K-CF-D | µs | 8,780 [8,640, 8,970] | 6,840 [6,760, 6,980] | +28 % | [+24.1 %, +32.7 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 update latency_p95_us | PG-CTE | K-CF-D | µs | 15,800 [15,100, 16,700] | 6,840 [6,760, 6,980] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M2 update latency_p99_us | N4J-CY | K-CF-D | µs | 12,400 [11,800, 12,800] | 8,790 [8,670, 9,370] | +38.4 % | [+32.4 %, +47.9 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M2 update latency_p99_us | PG-CTE | K-CF-D | µs | 36,800 [29,200, 61,100] | 8,790 [8,670, 9,370] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.0577 [0.0452, 0.0622] | 0.0166 [0.0165, 0.0171] | +243 % | [+172 %, +276 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M3 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.19 [7.15, 7.2] | 0.0166 [0.0165, 0.0171] | +4.31e+04 % | [+4.17e+04 %, +4.36e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000257 [0.000202, 0.000277] | 7.4e-05 [7.34e-05, 7.62e-05] | +244 % | [+172 %, +276 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M3 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0329 [0.0326, 0.0331] | 7.4e-05 [7.34e-05, 7.62e-05] | +4.43e+04 % | [+4.3e+04 %, +4.49e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,050,000,000 [3,030,000,000, 3,080,000,000] | 471,000,000 [461,000,000, 495,000,000] | +544 % | [+517 %, +569 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle M3 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 28,100,000,000 [27,900,000,000, 28,300,000,000] | 471,000,000 [461,000,000, 495,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 221 [221, 221] | 221 [221, 221] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle M3 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 215 [215, 215] | 221 [221, 221] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 850 [832, 860] | 108 [106, 111] | +686 % | [+650 %, +708 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M3 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 525,000 [488,000, 539,000] | 108 [106, 111] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 1,850 [1,820, 1,950] | 128 [124, 131] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 876,000 [834,000, 887,000] | 128 [124, 131] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 3,120 [3,080, 3,180] | 145 [133, 155] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 876,000 [834,000, 887,000] | 145 [133, 155] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 366 [346, 383] | 107 [105, 109] | +246 % | [+223 %, +258 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M3 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 16,100 [15,400, 18,400] | 107 [105, 109] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 906 [895, 920] | 130 [123, 138] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 187,000 [177,000, 205,000] | 130 [123, 138] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 1,210 [1,190, 1,610] | 144 [136, 162] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 323,000 [307,000, 337,000] | 144 [136, 162] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 167 [163, 171] | 109 [107, 113] | +52.7 % | [+44.2 %, +57.9 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M3 Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 3,060 [2,120, 5,550] | 109 [107, 113] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 247 [213, 292] | 126 [121, 131] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 9,830 [8,660, 18,000] | 126 [121, 131] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 259 [215, 321] | 138 [124, 155] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 10,800 [9,260, 25,900] | 138 [124, 155] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 207 [195, 216] | 104 [102, 108] | +98.1 % | [+90.7 %, +110 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M3 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 104 [102, 108] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 767 [731, 870] | 128 [118, 146] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 128 [118, 146] | - | - | 0/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 1,090 [1,030, 1,150] | 144 [129, 150] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 144 [129, 150] | - | - | 0/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 180 [171, 185] | 108 [104, 109] | +68.9 % | [+58.3 %, +74.5 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M3 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 3,230 [2,770, 3,590] | 108 [104, 109] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 576 [543, 646] | 129 [125, 130] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 10,200 [9,700, 12,200] | 129 [125, 130] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 838 [804, 879] | 145 [129, 157] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle M3 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 12,800 [10,300, 17,100] | 145 [129, 157] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,540 [3,510, 3,560] | 3,570 [3,510, 3,590] | -0.42 % | [-2.17 %, +0.684 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle M3 update latency_p50_us | PG-CTE | K-CF-D | µs | 7,120 [6,800, 8,220] | 3,570 [3,510, 3,590] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 update latency_p95_us | N4J-CY | K-CF-D | µs | 8,100 [8,040, 8,260] | 6,840 [6,720, 7,010] | +19 % | [+15.6 %, +20.4 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle M3 update latency_p95_us | PG-CTE | K-CF-D | µs | 14,700 [13,500, 16,600] | 6,840 [6,720, 7,010] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle M3 update latency_p99_us | N4J-CY | K-CF-D | µs | 11,100 [10,900, 11,500] | 8,860 [8,360, 9,500] | +26.4 % | [+18.5 %, +36.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| snap-webgoogle M3 update latency_p99_us | PG-CTE | K-CF-D | µs | 36,800 [21,900, 40,800] | 8,860 [8,360, 9,500] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH - stack_cores_mean | N4J-CY | K-CF-D | cores | 2.17 [2.17, 2.22] | 0.199 [0.199, 0.2] | +989 % | [+986 %, +1.01e+03 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle MH - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.6 [7.57, 7.62] | 0.199 [0.199, 0.2] | +3.72e+03 % | [+3.69e+03 %, +3.72e+03 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000397 [0.000396, 0.000405] | 3.64e-05 [3.63e-05, 3.65e-05] | +989 % | [+986 %, +1.01e+03 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle MH - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.0768 [0.075, 0.0802] | 3.64e-05 [3.63e-05, 3.65e-05] | +2.11e+05 % | [+2.06e+05 %, +2.21e+05 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,060,000,000 [3,040,000,000, 3,090,000,000] | 462,000,000 [453,000,000, 487,000,000] | +558 % | [+530 %, +583 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle MH - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 30,200,000,000 [30,100,000,000, 30,200,000,000] | 462,000,000 [453,000,000, 487,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 5,400 [5,400, 5,400] | 5,400 [5,400, 5,400] | 0 % | [0 %, 0 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle MH - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 97 [92.9, 98.9] | 5,400 [5,400, 5,400] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 797 [793, 808] | 59 [58, 59] | +1.25e+03 % | [+1.24e+03 %, +1.29e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,470,000 [1,150,000, 1,650,000] | 59 [58, 59] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 2,080 [2,030, 2,130] | 83.5 [83, 84] | +2.39e+03 % | [+2.33e+03 %, +2.45e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,920,000 [1,750,000, 1,970,000] | 83.5 [83, 84] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 10,900 [10,500, 11,400] | 99 [98, 100] | +1.09e+04 % | [+1.05e+04 %, +1.14e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,920,000 [1,750,000, 1,970,000] | 99 [98, 100] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 321 [317, 324] | 59 [59, 59] | +444 % | [+437 %, +449 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 1,310,000 [1,280,000, 1,350,000] | 59 [59, 59] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 1,040 [996, 1,060] | 84 [84, 84] | +1.14e+03 % | [+1.09e+03 %, +1.16e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 1,920,000 [1,910,000, 1,930,000] | 84 [84, 84] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 9,550 [9,070, 10,200] | 99.5 [99, 101] | +9.45e+03 % | [+8.88e+03 %, +1.02e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 1,980,000 [1,970,000, 1,990,000] | 99.5 [99, 101] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 118 [117, 119] | 57 [56, 57] | +107 % | [+105 %, +109 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 1,260,000 [1,170,000, 1,330,000] | 57 [56, 57] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 375 [365, 381] | 81.5 [81, 82] | +357 % | [+345 %, +370 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 1,900,000 [1,880,000, 1,910,000] | 81.5 [81, 82] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 8,900 [8,690, 9,680] | 96 [95, 98] | +9.13e+03 % | [+8.95e+03 %, +9.98e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,910,000, 1,950,000] | 96 [95, 98] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 168 [165, 170] | 58 [58, 58] | +190 % | [+184 %, +193 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 58 [58, 58] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 990 [925, 1,020] | 83 [83, 83] | +1.09e+03 % | [+1.01e+03 %, +1.13e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 83 [83, 83] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 9,700 [8,490, 10,200] | 100 [97, 101] | +9.55e+03 % | [+8.47e+03 %, +1.01e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 100 [97, 101] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 160 [159, 163] | 59 [59, 59] | +171 % | [+169 %, +176 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 1,240,000 [1,180,000, 1,350,000] | 59 [59, 59] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 964 [919, 995] | 83 [82, 83] | +1.06e+03 % | [+1.01e+03 %, +1.1e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 1,910,000 [1,880,000, 1,920,000] | 83 [82, 83] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 9,280 [8,160, 9,940] | 98 [97, 100] | +9.32e+03 % | [+8.06e+03 %, +1e+04 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 1,930,000 [1,920,000, 1,970,000] | 98 [97, 100] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH update latency_p50_us | N4J-CY | K-CF-D | µs | 4,380 [4,280, 4,500] | 3,640 [3,600, 3,690] | +19.8 % | [+17.7 %, +25 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH update latency_p50_us | PG-CTE | K-CF-D | µs | 13,200 [13,100, 13,300] | 3,640 [3,600, 3,690] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH update latency_p95_us | N4J-CY | K-CF-D | µs | 12,800 [12,600, 13,100] | 6,860 [6,650, 7,070] | +89.2 % | [+81.3 %, +91.1 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH update latency_p95_us | PG-CTE | K-CF-D | µs | 148,000 [136,000, 185,000] | 6,860 [6,650, 7,070] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle MH update latency_p99_us | N4J-CY | K-CF-D | µs | 19,600 [19,000, 20,600] | 9,440 [9,100, 10,200] | +110 % | [+85.8 %, +121 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle MH update latency_p99_us | PG-CTE | K-CF-D | µs | 152,000 [139,000, 191,000] | 9,440 [9,100, 10,200] | - | - | 6/6 | - | CLIENT_LIMITED | CLIENT_LIMITED, TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 1.05 [1, 1.08] | 0.818 [0.815, 0.818] | +28.2 % | [+22.5 %, +32.5 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle R1 - stack_cores_mean | PG-BFS | K-CF-D | cores | 0.997 [0.996, 0.997] | 0.818 [0.815, 0.818] | +21.9 % | [+21.8 %, +22.2 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 1 [1, 1] | 0.818 [0.815, 0.818] | +22.3 % | [+22.2 %, +22.7 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000442 [0.000422, 0.000453] | 2.72e-05 [2.71e-05, 2.73e-05] | +1.53e+03 % | [+1.45e+03 %, +1.57e+03 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle R1 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.0203 [0.0203, 0.0204] | 2.72e-05 [2.71e-05, 2.73e-05] | +7.47e+04 % | [+7.45e+04 %, +7.5e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 1.48 [1.35, 1.65] | 2.72e-05 [2.71e-05, 2.73e-05] | +5.44e+06 % | [+4.94e+06 %, +6.08e+06 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,980,000,000 [2,960,000,000, 3,010,000,000] | 408,000,000 [406,000,000, 409,000,000] | +629 % | [+625 %, +641 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle R1 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 426,000,000 [425,000,000, 430,000,000] | 408,000,000 [406,000,000, 409,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 524,000,000 [520,000,000, 529,000,000] | 408,000,000 [406,000,000, 409,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 2,350 [2,320, 2,350] | 29,700 [29,600, 29,700] | -92.1 % | [-92.2 %, -92 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 48.3 [48.3, 48.3] | 29,700 [29,600, 29,700] | -99.8 % | [-99.8 %, -99.8 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 0.667 [0.6, 0.733] | 29,700 [29,600, 29,700] | -100 % | [-100 %, -100 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 738 [734, 749] | 33 [33, 33] | +2.13e+03 % | [+2.12e+03 %, +2.17e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 42,700 [42,400, 42,700] | 33 [33, 33] | +1.29e+05 % | [+1.28e+05 %, +1.29e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 1,840,000 [1,800,000, 1,870,000] | 33 [33, 33] | +5.57e+06 % | [+5.45e+06 %, +5.67e+06 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 1,510 [1,500, 1,530] | 41 [40, 41] | +3.58e+03 % | [+3.55e+03 %, +3.68e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 249,000 [249,000, 250,000] | 41 [40, 41] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,860,000 [1,830,000, 1,990,000] | 41 [40, 41] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 2,290 [2,250, 2,380] | 51 [51, 51] | +4.38e+03 % | [+4.32e+03 %, +4.57e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 362,000 [361,000, 364,000] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,860,000 [1,830,000, 1,990,000] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 256 [255, 257] | 33 [33, 33] | +674 % | [+673 %, +679 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 2,140 [2,120, 2,210] | 33 [33, 33] | +6.4e+03 % | [+6.32e+03 %, +6.61e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 16,700 [16,500, 17,300] | 33 [33, 33] | +5.06e+04 % | [+4.99e+04 %, +5.24e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 790 [785, 805] | 41 [40, 41] | +1.84e+03 % | [+1.81e+03 %, +1.87e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 37,800 [37,700, 37,900] | 41 [40, 41] | +9.22e+04 % | [+9.18e+04 %, +9.44e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 66,500 [64,600, 68,000] | 41 [40, 41] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 986 [983, 1,010] | 51 [51, 51] | +1.83e+03 % | [+1.83e+03 %, +1.88e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 67,400 [67,100, 67,700] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 66,500 [64,600, 68,000] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 136 [135, 136] | 32.5 [32, 33] | +319 % | [+309 %, +325 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 273 [270, 279] | 32.5 [32, 33] | +744 % | [+724 %, +756 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 32.5 [32, 33] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 700 [695, 710] | 41 [40, 41] | +1.62e+03 % | [+1.6e+03 %, +1.66e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 7,030 [7,010, 7,300] | 41 [40, 41] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 41 [40, 41] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 956 [938, 959] | 51 [51, 51] | +1.77e+03 % | [+1.74e+03 %, +1.78e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 36,700 [36,500, 37,100] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 51 [51, 51] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 135 [135, 135] | 33 [33, 33] | +309 % | [+309 %, +309 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 207 [206, 212] | 33 [33, 33] | +527 % | [+524 %, +542 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 108 [104, 111] | 33 [33, 33] | +227 % | [+215 %, +236 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 706 [701, 717] | 41 [40, 41] | +1.63e+03 % | [+1.61e+03 %, +1.69e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 7,980 [7,930, 8,220] | 41 [40, 41] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 206 [195, 229] | 41 [40, 41] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R1 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 968 [958, 978] | 51 [51, 51] | +1.8e+03 % | [+1.78e+03 %, +1.82e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R1 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 36,400 [36,200, 36,800] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R1 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 206 [195, 229] | 51 [51, 51] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 7.3 [7.17, 7.31] | 4.53 [4.46, 4.57] | +61.2 % | [+57.5 %, +64 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle R16 - stack_cores_mean | PG-BFS | K-CF-D | cores | 7.74 [7.68, 7.75] | 4.53 [4.46, 4.57] | +70.8 % | [+69.1 %, +73.7 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 7.71 [7.7, 7.73] | 4.53 [4.46, 4.57] | +70.7 % | [+68.7 %, +72.8 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.000547 [0.00054, 0.000559] | 4.3e-05 [4.24e-05, 4.38e-05] | +1.18e+03 % | [+1.14e+03 %, +1.2e+03 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle R16 - stack_cpu_s_per_ok | PG-BFS | K-CF-D | CPU s/request | 0.0325 [0.0309, 0.0342] | 4.3e-05 [4.24e-05, 4.38e-05] | +7.56e+04 % | [+7.12e+04 %, +7.96e+04 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.503 [0.491, 0.513] | 4.3e-05 [4.24e-05, 4.38e-05] | +1.16e+06 % | [+1.15e+06 %, +1.21e+06 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 2,980,000,000 [2,960,000,000, 3,020,000,000] | 409,000,000 [407,000,000, 409,000,000] | +629 % | [+625 %, +641 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle R16 - stack_total_steady_bytes | PG-BFS | K-CF-D | bytes | 4,670,000,000 [4,640,000,000, 4,710,000,000] | 409,000,000 [407,000,000, 409,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 6,370,000,000 [6,340,000,000, 6,390,000,000] | 409,000,000 [407,000,000, 409,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 13,100 [12,900, 13,400] | 104,000 [102,000, 104,000] | -87.4 % | [-87.6 %, -87.2 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 - throughput_ok_per_s | PG-BFS | K-CF-D | requests/s | 234 [223, 247] | 104,000 [102,000, 104,000] | -99.8 % | [-99.8 %, -99.8 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 15.1 [14.8, 15.5] | 104,000 [102,000, 104,000] | -100 % | [-100 %, -100 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q+l latency_p50_us | N4J-CY | K-CF-D | µs | 1,120 [1,110, 1,130] | 148 [147, 151] | +655 % | [+644 %, +664 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q+l latency_p50_us | PG-BFS | K-CF-D | µs | 135,000 [123,000, 141,000] | 148 [147, 151] | +9.05e+04 % | [+8.37e+04 %, +9.42e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q+l latency_p50_us | PG-CTE | K-CF-D | µs | 497,000 [457,000, 519,000] | 148 [147, 151] | +3.32e+05 % | [+3.09e+05 %, +3.49e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q+l latency_p95_us | N4J-CY | K-CF-D | µs | 3,320 [3,260, 3,380] | 246 [244, 252] | +1.24e+03 % | [+1.21e+03 %, +1.28e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q+l latency_p95_us | PG-BFS | K-CF-D | µs | 732,000 [675,000, 785,000] | 246 [244, 252] | +2.95e+05 % | [+2.73e+05 %, +3.2e+05 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q+l latency_p95_us | PG-CTE | K-CF-D | µs | 1,660,000 [1,300,000, 1,980,000] | 246 [244, 252] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q+l latency_p99_us | N4J-CY | K-CF-D | µs | 15,300 [14,500, 16,800] | 310 [302, 319] | +4.88e+03 % | [+4.51e+03 %, +5.34e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q+l latency_p99_us | PG-BFS | K-CF-D | µs | 1,360,000 [1,260,000, 1,510,000] | 310 [302, 319] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q+l latency_p99_us | PG-CTE | K-CF-D | µs | 1,660,000 [1,300,000, 1,980,000] | 310 [302, 319] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q+s latency_p50_us | N4J-CY | K-CF-D | µs | 379 [375, 392] | 148 [147, 151] | +157 % | [+150 %, +165 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q+s latency_p50_us | PG-BFS | K-CF-D | µs | 9,530 [9,020, 9,890] | 148 [147, 151] | +6.29e+03 % | [+5.91e+03 %, +6.58e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q+s latency_p50_us | PG-CTE | K-CF-D | µs | 15,300 [13,100, 18,200] | 148 [147, 151] | +1.03e+04 % | [+8.7e+03 %, +1.2e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q+s latency_p95_us | N4J-CY | K-CF-D | µs | 1,620 [1,580, 1,650] | 246 [245, 252] | +550 % | [+541 %, +572 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q+s latency_p95_us | PG-BFS | K-CF-D | µs | 127,000 [121,000, 129,000] | 246 [245, 252] | +5.13e+04 % | [+4.89e+04 %, +5.26e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q+s latency_p95_us | PG-CTE | K-CF-D | µs | 227,000 [197,000, 237,000] | 246 [245, 252] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q+s latency_p99_us | N4J-CY | K-CF-D | µs | 6,720 [5,870, 7,050] | 310 [303, 318] | +2.08e+03 % | [+1.74e+03 %, +2.19e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q+s latency_p99_us | PG-BFS | K-CF-D | µs | 251,000 [235,000, 265,000] | 310 [303, 318] | +8.2e+04 % | [+7.47e+04 %, +8.42e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q+s latency_p99_us | PG-CTE | K-CF-D | µs | 273,000 [257,000, 295,000] | 310 [303, 318] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q-l>s latency_p50_us | N4J-CY | K-CF-D | µs | 146 [144, 148] | 148 [147, 150] | -1.69 % | [-3.36 %, +0.68 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle R16 Q-l>s latency_p50_us | PG-BFS | K-CF-D | µs | 3,150 [2,680, 3,480] | 148 [147, 150] | +2.02e+03 % | [+1.7e+03 %, +2.27e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q-l>s latency_p50_us | PG-CTE | K-CF-D | µs | - - | 148 [147, 150] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q-l>s latency_p95_us | N4J-CY | K-CF-D | µs | 1,430 [1,390, 1,500] | 246 [245, 252] | +480 % | [+463 %, +496 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q-l>s latency_p95_us | PG-BFS | K-CF-D | µs | 67,200 [63,200, 74,600] | 246 [245, 252] | +2.69e+04 % | [+2.55e+04 %, +3.03e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q-l>s latency_p95_us | PG-CTE | K-CF-D | µs | - - | 246 [245, 252] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q-l>s latency_p99_us | N4J-CY | K-CF-D | µs | 5,460 [5,030, 5,810] | 308 [303, 319] | +1.68e+03 % | [+1.48e+03 %, +1.79e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q-l>s latency_p99_us | PG-BFS | K-CF-D | µs | 141,000 [130,000, 165,000] | 308 [303, 319] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q-l>s latency_p99_us | PG-CTE | K-CF-D | µs | - - | 308 [303, 319] | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q-s>l latency_p50_us | N4J-CY | K-CF-D | µs | 142 [140, 143] | 148 [147, 150] | -4.39 % | [-6.04 %, -2.72 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle R16 Q-s>l latency_p50_us | PG-BFS | K-CF-D | µs | 2,760 [2,400, 3,580] | 148 [147, 150] | +1.78e+03 % | [+1.51e+03 %, +2.34e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q-s>l latency_p50_us | PG-CTE | K-CF-D | µs | 758 [414, 3,020] | 148 [147, 150] | +397 % | [+176 %, +1.93e+03 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q-s>l latency_p95_us | N4J-CY | K-CF-D | µs | 1,420 [1,400, 1,470] | 246 [244, 252] | +479 % | [+463 %, +502 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q-s>l latency_p95_us | PG-BFS | K-CF-D | µs | 64,000 [59,600, 79,200] | 246 [244, 252] | +2.61e+04 % | [+2.4e+04 %, +3.13e+04 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q-s>l latency_p95_us | PG-CTE | K-CF-D | µs | 19,300 [12,900, 19,900] | 246 [244, 252] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle R16 Q-s>l latency_p99_us | N4J-CY | K-CF-D | µs | 5,380 [4,440, 5,810] | 309 [302, 318] | +1.63e+03 % | [+1.3e+03 %, +1.79e+03 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle R16 Q-s>l latency_p99_us | PG-BFS | K-CF-D | µs | 149,000 [144,000, 155,000] | 309 [302, 318] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-BFS |
| snap-webgoogle R16 Q-s>l latency_p99_us | PG-CTE | K-CF-D | µs | 24,100 [20,100, 31,100] | 309 [302, 318] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.426 [0.413, 0.446] | 0.0636 [0.0623, 0.0659] | +557 % | [+537 %, +616 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B1 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.0875 [0.0861, 0.0898] | 0.0636 [0.0623, 0.0659] | +37.5 % | [+33.3 %, +41.3 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.0014 [0.00134, 0.00146] | 0.000184 [0.00018, 0.000187] | +659 % | [+619 %, +711 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B1 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000318 [0.000299, 0.000336] | 0.000184 [0.00018, 0.000187] | +72.3 % | [+66.3 %, +79.8 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,000,000,000 [2,980,000,000, 3,030,000,000] | 422,000,000 [419,000,000, 424,000,000] | +609 % | [+603 %, +623 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B1 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 203,000,000 [202,000,000, 204,000,000] | 422,000,000 [419,000,000, 424,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 300 [294, 302] | 340 [340, 340] | -11.6 % | [-13.5 %, -11 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-B1 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 271 [259, 282] | 340 [340, 340] | -20.2 % | [-23.8 %, -17 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 300 [294, 302] | 340 [340, 340] | -11.6 % | [-13.5 %, -11 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-B1 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 271 [259, 282] | 340 [340, 340] | -20.2 % | [-23.8 %, -17 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 update latency_p50_us | N4J-CY | K-CF-D | µs | 3,040 [3,030, 3,070] | 3,000 [3,000, 3,000] | +1.43 % | [+1 %, +2.33 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-B1 update latency_p50_us | PG-CTE | K-CF-D | µs | 3,970 [3,950, 3,990] | 3,000 [3,000, 3,000] | +32.5 % | [+31.6 %, +33 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 update latency_p95_us | N4J-CY | K-CF-D | µs | 4,160 [4,130, 4,220] | 3,850 [3,810, 3,900] | +7.88 % | [+7.44 %, +8.63 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-B1 update latency_p95_us | PG-CTE | K-CF-D | µs | 4,980 [4,890, 4,990] | 3,850 [3,810, 3,900] | +29.5 % | [+26.2 %, +30.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B1 update latency_p99_us | N4J-CY | K-CF-D | µs | 4,880 [4,670, 5,160] | 4,080 [4,030, 4,130] | +19.4 % | [+14.7 %, +25.9 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| snap-webgoogle U-B1 update latency_p99_us | PG-CTE | K-CF-D | µs | 5,080 [5,050, 5,110] | 4,080 [4,030, 4,130] | +24.3 % | [+22.6 %, +26.6 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.594 [0.56, 0.617] | 0.134 [0.131, 0.141] | +348 % | [+304 %, +364 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B16 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.147 [0.143, 0.152] | 0.134 [0.131, 0.141] | +7.53 % | [+6.71 %, +12.1 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00211 [0.002, 0.0022] | 0.000448 [0.000433, 0.000477] | +378 % | [+330 %, +401 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B16 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.000662 [0.000651, 0.000706] | 0.000448 [0.000433, 0.000477] | +48.4 % | [+42.3 %, +52.4 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,020,000,000 [3,000,000,000, 3,060,000,000] | 444,000,000 [439,000,000, 473,000,000] | +578 % | [+541 %, +596 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B16 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 425,000,000 [415,000,000, 430,000,000] | 444,000,000 [439,000,000, 473,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 274 [271, 278] | 295 [287, 299] | -6.63 % | [-9.2 %, -3.38 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| snap-webgoogle U-B16 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 215 [210, 223] | 295 [287, 299] | -26.4 % | [-29.8 %, -24.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 4,390 [4,340, 4,440] | 4,720 [4,600, 4,780] | -6.63 % | [-9.2 %, -3.38 %] | 6/6 | 96.9 % | INCONCLUSIVE | - |
| snap-webgoogle U-B16 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 3,440 [3,360, 3,570] | 4,720 [4,600, 4,780] | -26.4 % | [-29.8 %, -24.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 batch latency_p50_us | N4J-CY | K-CF-D | µs | 3,950 [3,940, 3,960] | 3,120 [3,090, 3,380] | +26.4 % | [+17.1 %, +27.9 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-B16 batch latency_p50_us | PG-CTE | K-CF-D | µs | 4,940 [4,610, 4,970] | 3,120 [3,090, 3,380] | +49.2 % | [+46.9 %, +60.2 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 batch latency_p95_us | N4J-CY | K-CF-D | µs | 4,120 [4,110, 4,150] | 4,370 [4,340, 4,560] | -5.77 % | [-9.83 %, -4.34 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-B16 batch latency_p95_us | PG-CTE | K-CF-D | µs | 6,340 [6,050, 7,000] | 4,370 [4,340, 4,560] | +42.2 % | [+38.1 %, +61.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B16 batch latency_p99_us | N4J-CY | K-CF-D | µs | 5,050 [4,960, 5,120] | 6,210 [5,840, 6,440] | -18.6 % | [-21.8 %, -15 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-B16 batch latency_p99_us | PG-CTE | K-CF-D | µs | 8,000 [7,520, 8,980] | 6,210 [5,840, 6,440] | +32.1 % | [+16.9 %, +41.7 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 - stack_cores_mean | N4J-CY | K-CF-D | cores | 0.675 [0.663, 0.708] | 0.319 [0.317, 0.324] | +111 % | [+109 %, +122 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B256 - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.392 [0.389, 0.394] | 0.319 [0.317, 0.324] | +22.6 % | [+21.3 %, +24.5 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | 0.00418 [0.00414, 0.00445] | 0.00155 [0.00153, 0.00157] | +169 % | [+168 %, +182 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B256 - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.00242 [0.0023, 0.00247] | 0.00155 [0.00153, 0.00157] | +55.6 % | [+48.3 %, +58.7 %] | 6/6 | 96.9 % | LARGER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | 3,040,000,000 [3,020,000,000, 3,070,000,000] | 478,000,000 [459,000,000, 495,000,000] | +531 % | [+516 %, +569 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle U-B256 - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 574,000,000 [573,000,000, 575,000,000] | 478,000,000 [459,000,000, 495,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 157 [156, 160] | 202 [199, 203] | -21.9 % | [-22.4 %, -20.7 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-B256 - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 159 [156, 167] | 202 [199, 203] | -21.3 % | [-22 %, -17.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 40,200 [40,000, 41,000] | 51,700 [50,800, 51,900] | -21.9 % | [-22.4 %, -20.7 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-B256 - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 40,700 [39,800, 42,700] | 51,700 [50,800, 51,900] | -21.3 % | [-22 %, -17.6 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 batch latency_p50_us | N4J-CY | K-CF-D | µs | 6,120 [6,050, 6,440] | 4,840 [4,840, 4,920] | +26.4 % | [+24.2 %, +30.8 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-B256 batch latency_p50_us | PG-CTE | K-CF-D | µs | 5,960 [5,790, 5,990] | 4,840 [4,840, 4,920] | +22.2 % | [+19.6 %, +23.5 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 batch latency_p95_us | N4J-CY | K-CF-D | µs | 7,100 [7,090, 7,120] | 6,570 [6,500, 6,600] | +8.31 % | [+7.52 %, +9.05 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-B256 batch latency_p95_us | PG-CTE | K-CF-D | µs | 10,900 [10,400, 11,000] | 6,570 [6,500, 6,600] | +66.8 % | [+58.6 %, +68.4 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-B256 batch latency_p99_us | N4J-CY | K-CF-D | µs | 7,970 [7,730, 8,100] | 8,200 [7,770, 8,460] | -3.2 % | [-7.21 %, +4.27 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-B256 batch latency_p99_us | PG-CTE | K-CF-D | µs | 17,500 [17,000, 18,200] | 8,200 [7,770, 8,460] | +112 % | [+106 %, +130 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - rw_after_cut_us | N4J-CY | K-CF-D | µs | 123 [119, 134] | 78 [67.4, 87] | +65.1 % | [+41.3 %, +76.8 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-bridge - rw_after_cut_us | PG-CTE | K-CF-D | µs | 73 [70, 74.6] | 78 [67.4, 87] | -8.09 % | [-19.2 %, +8.53 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - rw_after_link_us | N4J-CY | K-CF-D | µs | 126 [117, 128] | 76.3 [67.8, 89.9] | +59.1 % | [+39.3 %, +87.1 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-bridge - rw_after_link_us | PG-CTE | K-CF-D | µs | 70.6 [66.4, 76.3] | 76.3 [67.8, 89.9] | -4.22 % | [-23.1 %, +8.28 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - stack_cores_mean | N4J-CY | K-CF-D | cores | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| snap-webgoogle U-bridge - stack_cores_mean | PG-CTE | K-CF-D | cores | 0.994 [0.994, 0.994] | - - | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - stack_cpu_s_per_ok | N4J-CY | K-CF-D | CPU s/request | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| snap-webgoogle U-bridge - stack_cpu_s_per_ok | PG-CTE | K-CF-D | CPU s/request | 0.188 [0.188, 0.191] | - - | - | - | 0/6 | - | INCOMPLETE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - stack_total_steady_bytes | N4J-CY | K-CF-D | bytes | - - | - - | - | - | 0/6 | - | INCOMPLETE | - |
| snap-webgoogle U-bridge - stack_total_steady_bytes | PG-CTE | K-CF-D | bytes | 683,000,000 [682,000,000, 683,000,000] | - - | - | - | 0/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - throughput_ok_per_s | N4J-CY | K-CF-D | requests/s | 671 [657, 684] | 662 [654, 685] | +1.73 % | [-4 %, +3.45 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-bridge - throughput_ok_per_s | PG-CTE | K-CF-D | requests/s | 5.16 [5.16, 5.16] | 662 [654, 685] | -99.2 % | [-99.2 %, -99.2 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge - update_ops_per_s | N4J-CY | K-CF-D | ops/s | 335 [329, 342] | 331 [327, 342] | +1.73 % | [-4 %, +3.45 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-bridge - update_ops_per_s | PG-CTE | K-CF-D | ops/s | 2.83 [2.83, 2.83] | 331 [327, 342] | -99.1 % | [-99.2 %, -99.1 %] | 6/6 | 96.9 % | SLOWER | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge Q-br latency_p50_us | N4J-CY | K-CF-D | µs | 122 [117, 131] | 77 [67, 87] | +63.8 % | [+42.2 %, +80.6 %] | 6/6 | 96.9 % | SLOWER | - |
| snap-webgoogle U-bridge Q-br latency_p50_us | PG-CTE | K-CF-D | µs | 70.5 [69, 75] | 77 [67, 87] | -6.88 % | [-19.5 %, +10.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge Q-br latency_p95_us | N4J-CY | K-CF-D | µs | 170 [163, 217] | 100 [87, 109] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle U-bridge Q-br latency_p95_us | PG-CTE | K-CF-D | µs | 158 [131, 167] | 100 [87, 109] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge Q-br latency_p99_us | N4J-CY | K-CF-D | µs | 697 [596, 844] | 117 [88, 128] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle U-bridge Q-br latency_p99_us | PG-CTE | K-CF-D | µs | 182 [164, 187] | 117 [88, 128] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge update latency_p50_us | N4J-CY | K-CF-D | µs | 2,880 [2,860, 2,890] | 2,920 [2,900, 2,940] | -1.6 % | [-1.91 %, -0.895 %] | 6/6 | 96.9 % | EQUIVALENT | - |
| snap-webgoogle U-bridge update latency_p50_us | PG-CTE | K-CF-D | µs | 3,030 [2,960, 3,350] | 2,920 [2,900, 2,940] | +3.38 % | [+1.86 %, +14.3 %] | 6/6 | 96.9 % | INCONCLUSIVE | BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge update latency_p95_us | N4J-CY | K-CF-D | µs | 3,250 [3,060, 3,800] | 3,320 [3,000, 3,940] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle U-bridge update latency_p95_us | PG-CTE | K-CF-D | µs | 4,470 [4,170, 4,900] | 3,320 [3,000, 3,940] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle U-bridge update latency_p99_us | N4J-CY | K-CF-D | µs | 3,750 [3,510, 3,890] | 3,900 [3,850, 3,980] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED |
| snap-webgoogle U-bridge update latency_p99_us | PG-CTE | K-CF-D | µs | 5,920 [4,660, 7,920] | 3,900 [3,850, 3,980] | - | - | 6/6 | - | TAIL_LIMITED | TAIL_LIMITED, BUDGET_UNRESOLVED:PG-CTE |
| snap-webgoogle observation - stack_total_peak_bytes | N4J-CY | K-CF-D | bytes | 4,140,000,000 [4,120,000,000, 4,180,000,000] | 640,000,000 [640,000,000, 640,000,000] | +546 % | [+543 %, +553 %] | 6/6 | 96.9 % | LARGER | - |
| snap-webgoogle observation - stack_total_peak_bytes | PG-CTE | K-CF-D | bytes | 30,700,000,000 [30,500,000,000, 31,000,000,000] | 640,000,000 [640,000,000, 640,000,000] | - | - | 6/6 | - | MEMORY_UNVALIDATED | MEMORY_UNVALIDATED, BUDGET_UNRESOLVED:PG-CTE |

## V, 1.9.0

| Cell | X | Y | Unit | X median [interval] | Y median [interval] | Change X vs Y | Interval | Rounds | Coverage | Class | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fragmented-100000 M1 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.166 [0.165, 0.167] | 0.173 [0.172, 0.174] | -4.08 % | [-4.84 %, -3.67 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 M1 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 3.35e-05 [3.33e-05, 3.36e-05] | 3.49e-05 [3.47e-05, 3.5e-05] | -4.08 % | [-4.86 %, -3.68 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 M1 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 79,300,000 [77,400,000, 81,900,000] | 69,100,000 [65,200,000, 71,900,000] | +14.4 % | [+10.4 %, +23.6 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 M1 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 4,910 [4,910, 4,910] | 4,910 [4,910, 4,910] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 M1 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 454 [426, 480] | 58 [57, 58] | +690 % | [+634 %, +728 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M1 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,670 [2,650, 2,730] | 81 [81, 81] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,050 [3,040, 3,260] | 97 [96, 98] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 482 [440, 510] | 59 [58, 59] | +721 % | [+646 %, +764 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M1 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,680 [2,660, 2,740] | 83 [82, 83] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,090 [3,070, 3,330] | 99 [98, 99] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 497 [464, 534] | 58 [58, 58] | +757 % | [+700 %, +821 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M1 Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,690 [2,670, 2,730] | 81.5 [81, 83] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,100 [3,070, 3,290] | 97 [96, 102] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p50_us | K-CF-D-180 | K-CF-D | µs | 480 [451, 520] | 59 [59, 60] | +713 % | [+664 %, +781 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M1 Q-ss latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,680 [2,660, 2,730] | 83 [83, 83] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 Q-ss latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,090 [3,060, 3,320] | 99 [98, 100] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,650 [3,590, 3,730] | 3,590 [3,570, 3,620] | +1.36 % | [-0.775 %, +4.65 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 M1 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 6,560 [6,490, 6,910] | 6,630 [6,520, 6,680] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M1 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 8,680 [8,460, 9,100] | 8,540 [8,260, 8,710] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.0227 [0.0221, 0.023] | 0.0217 [0.0215, 0.022] | +4.81 % | [+2.13 %, +5.56 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 M2 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 5.96e-05 [5.79e-05, 6.03e-05] | 5.69e-05 [5.64e-05, 5.76e-05] | +4.81 % | [+2.19 %, +5.61 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 M2 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 83,100,000 [79,800,000, 86,100,000] | 69,300,000 [65,400,000, 72,200,000] | +19.4 % | [+10.6 %, +29 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 M2 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 378 [378, 378] | 378 [378, 378] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 M2 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 194 [140, 223] | 89.5 [89, 91] | +115 % | [+57.3 %, +148 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M2 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,760 [2,640, 2,810] | 118 [115, 121] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,240 [3,090, 3,530] | 130 [127, 134] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 128 [124, 136] | 90 [89, 91] | +42 % | [+36.3 %, +49.5 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M2 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,690 [2,640, 2,790] | 119 [118, 120] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,250 [3,150, 3,360] | 134 [131, 140] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 121 [115, 129] | 90 [89, 91] | +33.7 % | [+28.9 %, +43.3 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M2 Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,690 [2,560, 2,940] | 118 [117, 123] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,250 [3,000, 3,400] | 134 [125, 142] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-ss latency_p50_us | K-CF-D-180 | K-CF-D | µs | 155 [133, 206] | 91 [91, 93] | +68.5 % | [+46.2 %, +124 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M2 Q-ss latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,780 [2,720, 2,860] | 120 [117, 121] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 Q-ss latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,290 [3,180, 3,400] | 133 [130, 137] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,490 [3,460, 3,520] | 3,520 [3,430, 3,570] | -1.41 % | [-2.7 %, +1.28 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 M2 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 6,480 [6,400, 6,620] | 6,800 [6,530, 7,000] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M2 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 8,280 [8,100, 8,490] | 8,730 [8,130, 8,930] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.0224 [0.0218, 0.0227] | 0.0217 [0.0214, 0.0221] | +2.28 % | [+0.589 %, +5.63 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 M3 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 7.01e-05 [6.83e-05, 7.09e-05] | 6.79e-05 [6.7e-05, 6.91e-05] | +2.26 % | [+0.616 %, +5.59 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 M3 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 84,600,000 [80,700,000, 86,600,000] | 69,100,000 [65,500,000, 72,300,000] | +21.3 % | [+11.7 %, +30.7 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 M3 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 316 [316, 316] | 316 [316, 316] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 M3 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 828 [739, 908] | 107 [103, 110] | +682 % | [+591 %, +725 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M3 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,960 [2,720, 3,020] | 135 [128, 139] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,410 [3,080, 3,520] | 148 [133, 158] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 662 [413, 816] | 109 [105, 110] | +510 % | [+293 %, +642 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M3 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,780 [2,690, 2,960] | 139 [135, 141] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,320 [3,000, 3,610] | 149 [144, 158] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,010 [805, 1,480] | 108 [104, 111] | +838 % | [+639 %, +1.28e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M3 Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,920 [2,620, 3,190] | 136 [131, 142] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,200 [3,060, 3,640] | 150 [141, 158] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-ss latency_p50_us | K-CF-D-180 | K-CF-D | µs | 944 [658, 986] | 108 [108, 113] | +756 % | [+509 %, +804 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 M3 Q-ss latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,760 [2,660, 3,080] | 137 [131, 142] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 Q-ss latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,360 [3,160, 3,450] | 151 [149, 159] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED, TAIL_DESCRIPTIVE |
| fragmented-100000 M3 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 4,170 [3,690, 4,270] | 4,190 [4,080, 4,320] | -0.282 % | [-11.3 %, +1.77 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 M3 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 7,500 [6,990, 7,640] | 7,550 [7,420, 8,330] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 M3 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 10,000 [9,260, 10,100] | 10,100 [9,910, 24,800] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.395 [0.392, 0.399] | 0.343 [0.342, 0.344] | +15.3 % | [+14.1 %, +16.4 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 MH - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 3e-05 [2.97e-05, 3.02e-05] | 2.6e-05 [2.59e-05, 2.61e-05] | +15.4 % | [+14.1 %, +16.4 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 MH - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 94,400,000 [92,600,000, 96,100,000] | 69,900,000 [66,300,000, 72,700,000] | +35.9 % | [+27.6 %, +41 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 MH - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 13,100 [13,100, 13,100] | 13,100 [13,100, 13,100] | 0 % | [-0.0574 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 MH Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,320 [1,060, 1,350] | 33 [32, 33] | +3.9e+03 % | [+3.11e+03 %, +4.03e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 MH Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,720 [2,700, 2,740] | 93.5 [93, 94] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 2,990 [2,940, 3,080] | 120 [119, 121] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,320 [1,060, 1,340] | 34 [34, 34] | +3.79e+03 % | [+3e+03 %, +3.84e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 MH Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,730 [2,700, 2,740] | 94 [93, 95] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,000 [2,950, 3,050] | 120 [118, 121] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,320 [1,060, 1,350] | 33 [33, 33] | +3.9e+03 % | [+3.13e+03 %, +3.99e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 MH Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,720 [2,700, 2,730] | 93.5 [93, 95] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 2,980 [2,950, 3,050] | 120 [117, 122] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-ss latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,330 [1,060, 1,360] | 34 [34, 34] | +3.8e+03 % | [+3.02e+03 %, +3.9e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| fragmented-100000 MH Q-ss latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,730 [2,700, 2,740] | 94 [93, 94] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH Q-ss latency_p99_us | K-CF-D-180 | K-CF-D | µs | 2,990 [2,950, 3,060] | 120 [119, 122] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 5,280 [4,280, 5,310] | 5,150 [5,120, 5,260] | +2.72 % | [-17.3 %, +3.67 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 MH update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 11,900 [9,580, 12,000] | 11,400 [11,100, 11,700] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 MH update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 16,500 [14,400, 17,200] | 15,900 [15,400, 16,300] | - | - | 8/8 | - | TAIL_DESCRIPTIVE | TAIL_DESCRIPTIVE |
| fragmented-100000 R1 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.812 [0.809, 0.814] | 0.81 [0.807, 0.817] | +0.26 % | [-0.522 %, +0.877 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 R1 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 2.58e-05 [2.56e-05, 2.61e-05] | 2.57e-05 [2.55e-05, 2.58e-05] | +0.412 % | [-0.456 %, +2.5 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 R1 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 49,500,000 [48,600,000, 51,900,000] | 39,000,000 [37,600,000, 40,300,000] | +26.6 % | [+20.8 %, +34.4 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 R1 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 31,100 [31,000, 31,300] | 31,200 [31,100, 31,400] | -0.511 % | [-1.12 %, +0.769 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 30 [30, 31] | 30 [30, 31] | 0 % | [-3.23 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 38 [38, 38] | 38 [37, 39] | 0 % | [-2.56 %, +2.7 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 47 [47, 48] | 48 [47, 48] | -2.08 % | [-2.08 %, +2.13 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 31 [31, 31] | 31 [31, 31] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 39 [38, 39] | 38.5 [38, 39] | 0 % | [-2.56 %, +2.63 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 48 [48, 49] | 48 [48, 49] | 0 % | [-2.04 %, +2.08 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q-ss latency_p50_us | K-CF-D-180 | K-CF-D | µs | 31 [31, 31] | 31 [31, 31] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q-ss latency_p95_us | K-CF-D-180 | K-CF-D | µs | 39 [39, 39] | 39 [38, 39] | 0 % | [0 %, +2.63 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R1 Q-ss latency_p99_us | K-CF-D-180 | K-CF-D | µs | 48 [48, 49] | 48 [48, 49] | 0 % | [-2.04 %, +2.08 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 4.42 [4.34, 4.48] | 4.42 [4.34, 4.51] | -0.0995 % | [-2.19 %, +2.13 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 R16 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 4.14e-05 [4.09e-05, 4.16e-05] | 4.12e-05 [4.06e-05, 4.17e-05] | +0.166 % | [-1.22 %, +1.43 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 R16 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 50,200,000 [49,600,000, 52,400,000] | 39,900,000 [38,500,000, 41,000,000] | +26 % | [+20.9 %, +31.5 %] | 8/8 | 99.2 % | LARGER | - |
| fragmented-100000 R16 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 105,000 [105,000, 107,000] | 106,000 [104,000, 107,000] | +0.228 % | [-1.88 %, +0.788 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 145 [143, 147] | 145 [143, 147] | +0.00472 % | [-1.38 %, +2.08 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 243 [240, 246] | 242 [239, 246] | -0.203 % | [-0.826 %, +2.93 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 306 [299, 316] | 306 [301, 309] | -0.164 % | [-1.94 %, +3.95 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 146 [144, 148] | 146 [143, 148] | -0.00235 % | [-1.37 %, +2.1 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 244 [240, 246] | 243 [240, 247] | -0.205 % | [-0.826 %, +2.5 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 307 [300, 316] | 306 [301, 310] | -0.324 % | [-1.94 %, +3.61 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q-ss latency_p50_us | K-CF-D-180 | K-CF-D | µs | 146 [144, 148] | 146 [143, 148] | -0.338 % | [-1.37 %, +2.1 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q-ss latency_p95_us | K-CF-D-180 | K-CF-D | µs | 244 [241, 246] | 243 [240, 247] | -0.411 % | [-0.81 %, +2.5 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 R16 Q-ss latency_p99_us | K-CF-D-180 | K-CF-D | µs | 306 [300, 315] | 306 [301, 310] | -0.33 % | [-1.94 %, +3.28 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B1 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.0695 [0.0656, 0.0768] | 0.0708 [0.0673, 0.0721] | +0.871 % | [-4.33 %, +6.52 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 U-B1 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 0.000206 [0.000192, 0.000223] | 0.000205 [0.000197, 0.000211] | +0.562 % | [-5.1 %, +6.53 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 U-B1 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 52,400,000 [51,600,000, 54,200,000] | 47,000,000 [44,300,000, 48,000,000] | +11.3 % | [+7.55 %, +18.9 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 U-B1 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 336 [329, 340] | 337 [332, 340] | +0.0589 % | [-3.09 %, +1.55 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B1 - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 336 [329, 340] | 337 [332, 340] | +0.0589 % | [-3.09 %, +1.55 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B1 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,000 [3,000, 3,000] | 3,000 [3,000, 3,000] | +0.0333 % | [-0.2 %, +0.267 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B1 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 3,980 [3,940, 4,010] | 3,970 [3,930, 4,000] | +0.481 % | [-1.3 %, +2.04 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B1 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 4,110 [4,060, 4,180] | 4,120 [4,080, 4,140] | +0.218 % | [-1.74 %, +1.65 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B16 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.103 [0.1, 0.106] | 0.101 [0.0961, 0.104] | +2.9 % | [-1.01 %, +5.95 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 U-B16 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 0.000331 [0.000321, 0.000348] | 0.000325 [0.000308, 0.000339] | +3.36 % | [-2.92 %, +7.87 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 U-B16 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 59,000,000 [57,100,000, 61,300,000] | 55,300,000 [54,000,000, 57,400,000] | +6.95 % | [-0.2 %, +13.6 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 U-B16 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 304 [298, 309] | 304 [300, 310] | -0.315 % | [-2.68 %, +1.91 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B16 - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 4,870 [4,760, 4,940] | 4,870 [4,810, 4,960] | -0.315 % | [-2.68 %, +1.91 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B16 batch latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,040 [3,020, 3,060] | 3,050 [3,030, 3,060] | -0.197 % | [-0.917 %, +0.526 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B16 batch latency_p95_us | K-CF-D-180 | K-CF-D | µs | 4,060 [4,050, 4,090] | 4,090 [4,080, 4,100] | -0.635 % | [-0.979 %, -0.0489 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B16 batch latency_p99_us | K-CF-D-180 | K-CF-D | µs | 4,210 [4,170, 4,280] | 4,280 [4,240, 4,380] | -1.45 % | [-3.75 %, -0.927 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B256 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.218 [0.213, 0.223] | 0.208 [0.206, 0.211] | +4.5 % | [+1.44 %, +6.33 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 U-B256 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 0.000954 [0.000887, 0.000964] | 0.000885 [0.000865, 0.000907] | +6.27 % | [-0.239 %, +11.5 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 U-B256 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 64,300,000 [62,800,000, 66,400,000] | 67,200,000 [62,500,000, 69,600,000] | -3.37 % | [-7.95 %, +0.847 %] | 8/8 | 99.2 % | SIMILAR | - |
| fragmented-100000 U-B256 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 226 [223, 231] | 230 [228, 232] | -1.68 % | [-2.77 %, +0.304 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B256 - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 57,800 [57,100, 59,000] | 58,800 [58,400, 59,400] | -1.68 % | [-2.77 %, +0.304 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B256 batch latency_p50_us | K-CF-D-180 | K-CF-D | µs | 4,050 [4,040, 4,110] | 4,050 [4,050, 4,060] | -0.0741 % | [-0.395 %, +1.28 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B256 batch latency_p95_us | K-CF-D-180 | K-CF-D | µs | 5,120 [5,090, 5,160] | 5,420 [5,360, 5,630] | -5.34 % | [-9.31 %, -4.24 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-B256 batch latency_p99_us | K-CF-D-180 | K-CF-D | µs | 5,980 [5,950, 6,040] | 6,020 [5,940, 6,040] | -0.896 % | [-1.2 %, +1.62 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-bridge - rw_after_cut_us | K-CF-D-180 | K-CF-D | µs | 98.5 [83.5, 115] | 84.4 [69.3, 104] | +8.3 % | [-5.48 %, +27 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 U-bridge - rw_after_link_us | K-CF-D-180 | K-CF-D | µs | 94.1 [82.7, 111] | 85.2 [69.4, 102] | +9.1 % | [-3.87 %, +28.1 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 U-bridge - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | - - | - - | - | - | 0/8 | - | INCOMPLETE | - |
| fragmented-100000 U-bridge - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | - - | - - | - | - | 0/8 | - | INCOMPLETE | - |
| fragmented-100000 U-bridge - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | - - | - - | - | - | 0/8 | - | INCOMPLETE | - |
| fragmented-100000 U-bridge - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 655 [634, 687] | 661 [637, 683] | -0.82 % | [-6.6 %, +5.12 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-bridge - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 327 [317, 344] | 331 [319, 341] | -0.82 % | [-6.6 %, +5.12 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-bridge Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 95.5 [82, 112] | 84.5 [69, 102] | +7.9 % | [-5.88 %, +26.1 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| fragmented-100000 U-bridge Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 118 [107, 273] | 106 [92, 146] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 159 [110, 285] | 124 [98, 167] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 2,910 [2,900, 2,920] | 2,920 [2,900, 2,940] | -0.274 % | [-0.958 %, +0.482 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| fragmented-100000 U-bridge update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 3,540 [2,990, 3,880] | 3,160 [2,970, 3,890] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 U-bridge update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,860 [3,440, 4,000] | 3,920 [3,330, 9,470] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| fragmented-100000 observation - stack_total_peak_bytes | K-CF-D-180 | K-CF-D | bytes | 94,900,000 [93,300,000, 96,400,000] | 71,000,000 [68,900,000, 74,400,000] | +34 % | [+25.5 %, +36.9 %] | 8/8 | 99.2 % | LARGER | - |
| sparse-d4-1000000 M1 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.133 [0.133, 0.134] | 0.138 [0.137, 0.139] | -3.25 % | [-3.88 %, -2.72 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 M1 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 3.76e-05 [3.74e-05, 3.77e-05] | 3.88e-05 [3.87e-05, 3.93e-05] | -3.34 % | [-4.42 %, -2.71 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 M1 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 461,000,000 [450,000,000, 465,000,000] | 430,000,000 [401,000,000, 435,000,000] | +7.17 % | [+6.03 %, +12.5 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M1 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 3,500 [3,500, 3,500] | 3,500 [3,500, 3,500] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M1 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 84 [83, 85] | 67 [67, 68] | +23.9 % | [+22.1 %, +26.9 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,620 [2,600, 2,680] | 89 [88, 90] | +2.84e+03 % | [+2.8e+03 %, +2.92e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,100 [3,070, 3,190] | 104 [101, 105] | +2.89e+03 % | [+2.84e+03 %, +3.01e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 85.5 [84, 88] | 67 [67, 68] | +27.6 % | [+25 %, +31.3 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,630 [2,610, 2,680] | 89 [88, 89] | +2.86e+03 % | [+2.83e+03 %, +2.92e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,100 [3,090, 3,220] | 104 [102, 106] | +2.88e+03 % | [+2.86e+03 %, +3e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 82 [80, 83] | 61 [61, 62] | +32.3 % | [+31.1 %, +36.1 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,640 [2,600, 2,710] | 86 [85, 86] | +2.99e+03 % | [+2.92e+03 %, +3.05e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,120 [3,070, 3,220] | 102 [100, 104] | +2.97e+03 % | [+2.92e+03 %, +3e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-l>s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 82 [81, 84] | 65.5 [65, 67] | +24.4 % | [+22.4 %, +29.2 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-l>s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,610 [2,600, 2,660] | 87 [86, 89] | +2.89e+03 % | [+2.83e+03 %, +3e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-l>s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,080 [3,040, 3,220] | 103 [100, 106] | +2.89e+03 % | [+2.77e+03 %, +3.12e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-s>l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 85 [83, 86] | 66 [65, 66] | +28.8 % | [+25.8 %, +32.3 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-s>l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,620 [2,600, 2,680] | 87.5 [86, 88] | +2.9e+03 % | [+2.87e+03 %, +2.94e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 Q-s>l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,100 [3,040, 3,230] | 103 [102, 104] | +2.89e+03 % | [+2.86e+03 %, +3.03e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M1 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,350 [3,330, 3,410] | 3,310 [3,300, 3,400] | +1.02 % | [-0.478 %, +1.82 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M1 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 6,020 [5,970, 6,330] | 6,220 [6,110, 6,530] | -3.15 % | [-4.04 %, -1.89 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M1 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 7,950 [7,860, 8,150] | 8,100 [7,980, 8,510] | -2.16 % | [-4.28 %, +0.544 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M2 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.0204 [0.02, 0.021] | 0.0201 [0.0199, 0.0204] | +1.44 % | [+0.141 %, +3.51 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 M2 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 6.46e-05 [6.32e-05, 6.65e-05] | 6.35e-05 [6.3e-05, 6.46e-05] | +1.46 % | [+0.217 %, +3.44 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 M2 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 462,000,000 [452,000,000, 469,000,000] | 431,000,000 [401,000,000, 436,000,000] | +7.67 % | [+5.72 %, +13.1 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M2 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 312 [312, 312] | 312 [312, 312] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M2 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 123 [119, 131] | 97 [96, 101] | +26.4 % | [+21.8 %, +32.3 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,690 [2,560, 3,250] | 127 [124, 132] | +2.04e+03 % | [+1.84e+03 %, +2.52e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,190 [3,000, 7,430] | 144 [135, 152] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 119 [116, 124] | 97 [96, 98] | +23.2 % | [+18.4 %, +26.5 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,700 [2,660, 3,040] | 128 [123, 128] | +2.08e+03 % | [+1.98e+03 %, +2.28e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,200 [3,100, 8,190] | 143 [141, 151] | +2.15e+03 % | [+2e+03 %, +5.51e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 120 [112, 122] | 96.5 [94, 97] | +24.2 % | [+15.5 %, +29.8 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,640 [2,560, 3,170] | 124 [123, 128] | +2.03e+03 % | [+1.98e+03 %, +2.48e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,170 [2,930, 10,500] | 140 [131, 148] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q-l>s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 125 [118, 130] | 95 [94, 97] | +31.6 % | [+21.6 %, +38.3 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-l>s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,790 [2,580, 2,970] | 128 [124, 131] | +2.07e+03 % | [+1.97e+03 %, +2.24e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-l>s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,220 [3,000, 9,850] | 146 [135, 177] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 Q-s>l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 120 [115, 127] | 95 [94, 95] | +27.5 % | [+21.1 %, +33.7 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-s>l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,760 [2,600, 3,110] | 124 [123, 131] | +2.09e+03 % | [+2e+03 %, +2.39e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M2 Q-s>l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,240 [3,090, 6,600] | 138 [135, 147] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M2 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,400 [3,360, 3,490] | 3,420 [3,380, 3,450] | -0.205 % | [-2.49 %, +2.11 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M2 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 6,300 [5,960, 8,940] | 6,420 [6,290, 6,570] | -1.47 % | [-7.86 %, +36.1 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M2 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 8,190 [8,090, 23,500] | 8,340 [7,940, 9,020] | -1.04 % | [-4.37 %, +160 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M3 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.0156 [0.0154, 0.0163] | 0.0155 [0.0153, 0.0158] | +0.646 % | [-1.76 %, +4.18 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 M3 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 8.12e-05 [8.04e-05, 8.53e-05] | 8.08e-05 [7.97e-05, 8.23e-05] | +0.645 % | [-1.76 %, +4.21 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 M3 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 463,000,000 [452,000,000, 470,000,000] | 432,000,000 [402,000,000, 436,000,000] | +7.74 % | [+5.98 %, +13.2 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M3 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 189 [189, 189] | 189 [189, 189] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M3 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 141 [128, 152] | 120 [115, 123] | +20.1 % | [+4.92 %, +26.7 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M3 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,700 [2,560, 2,970] | 151 [141, 160] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,280 [3,100, 3,460] | 170 [156, 239] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 152 [142, 177] | 119 [117, 121] | +27.3 % | [+18.3 %, +50 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M3 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,880 [2,720, 3,140] | 151 [148, 155] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,330 [3,280, 3,530] | 158 [156, 171] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,190 [790, 1,270] | 118 [112, 125] | +912 % | [+532 %, +1.04e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M3 Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 3,050 [2,850, 3,240] | 147 [134, 154] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,100 [3,040, 3,350] | 152 [144, 168] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-l>s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 190 [152, 892] | 119 [111, 124] | +54.5 % | [+32.5 %, +625 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 M3 Q-l>s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,760 [2,680, 3,250] | 148 [145, 152] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-l>s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,290 [3,210, 42,500] | 160 [151, 201] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-s>l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 132 [124, 139] | 120 [115, 122] | +9.45 % | [+2.48 %, +20.9 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 M3 Q-s>l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,680 [2,510, 3,330] | 149 [142, 167] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 Q-s>l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,480 [2,760, 52,000] | 170 [149, 229] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 M3 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,480 [3,430, 3,510] | 3,480 [3,440, 3,540] | +0.318 % | [-1.15 %, +0.872 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M3 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 6,660 [6,490, 6,830] | 6,690 [6,510, 6,810] | -1.36 % | [-2.99 %, +2.34 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 M3 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 8,340 [7,720, 9,210] | 8,190 [7,880, 8,480] | +2.68 % | [-5.16 %, +11.4 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 MH - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.242 [0.241, 0.243] | 0.263 [0.263, 0.264] | -7.91 % | [-8.36 %, -7.54 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 MH - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 3.29e-05 [3.27e-05, 3.3e-05] | 3.57e-05 [3.52e-05, 3.62e-05] | -7.93 % | [-9.24 %, -6.5 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 MH - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 483,000,000 [470,000,000, 486,000,000] | 432,000,000 [403,000,000, 437,000,000] | +11.8 % | [+10.1 %, +16.7 %] | 8/8 | 99.2 % | LARGER | - |
| sparse-d4-1000000 MH - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 7,270 [7,270, 7,270] | 7,270 [7,270, 7,270] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 MH Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 984 [928, 1,030] | 57 [57, 57] | +1.63e+03 % | [+1.53e+03 %, +1.71e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,720 [2,700, 2,800] | 83 [82, 84] | +3.18e+03 % | [+3.16e+03 %, +3.23e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,080 [3,050, 3,410] | 103 [101, 106] | +2.89e+03 % | [+2.8e+03 %, +3.12e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,010 [953, 1,060] | 57 [57, 57] | +1.67e+03 % | [+1.57e+03 %, +1.75e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,720 [2,700, 2,800] | 83 [82, 84] | +3.17e+03 % | [+3.15e+03 %, +3.24e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,080 [3,020, 3,400] | 104 [102, 105] | +2.87e+03 % | [+2.81e+03 %, +3.13e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 962 [911, 1,020] | 55 [55, 55] | +1.65e+03 % | [+1.56e+03 %, +1.75e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,720 [2,700, 2,770] | 80 [79, 81] | +3.28e+03 % | [+3.25e+03 %, +3.36e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,070 [3,020, 3,390] | 100 [98, 107] | +2.97e+03 % | [+2.78e+03 %, +3.22e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-l>s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 1,010 [961, 1,060] | 56 [56, 57] | +1.69e+03 % | [+1.62e+03 %, +1.78e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-l>s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,720 [2,710, 2,800] | 82.5 [81, 83] | +3.2e+03 % | [+3.16e+03 %, +3.27e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-l>s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,060 [3,030, 3,430] | 102 [100, 104] | +2.9e+03 % | [+2.81e+03 %, +3.27e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-s>l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 999 [959, 1,030] | 56 [56, 57] | +1.67e+03 % | [+1.61e+03 %, +1.74e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-s>l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 2,710 [2,700, 2,780] | 82 [81, 83] | +3.2e+03 % | [+3.15e+03 %, +3.3e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH Q-s>l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,060 [3,040, 3,410] | 103 [102, 104] | +2.89e+03 % | [+2.82e+03 %, +3.18e+03 %] | 8/8 | 99.2 % | SLOWER | - |
| sparse-d4-1000000 MH update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 4,300 [4,080, 4,440] | 4,270 [4,180, 4,290] | +1.19 % | [-3.82 %, +3.74 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 MH update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 7,700 [7,440, 7,930] | 7,630 [7,500, 7,750] | +0.839 % | [-3.93 %, +3.88 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 MH update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 10,200 [9,570, 10,700] | 10,200 [9,670, 10,300] | -0.741 % | [-5.98 %, +10.1 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.822 [0.82, 0.824] | 0.819 [0.817, 0.822] | +0.314 % | [-0.174 %, +0.713 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 R1 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 2.72e-05 [2.72e-05, 2.74e-05] | 2.7e-05 [2.7e-05, 2.75e-05] | +0.583 % | [-1.09 %, +1.33 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 R1 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 407,000,000 [406,000,000, 408,000,000] | 307,000,000 [306,000,000, 309,000,000] | +32.4 % | [+31.5 %, +33.2 %] | 8/8 | 99.2 % | LARGER | - |
| sparse-d4-1000000 R1 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 29,800 [29,700, 29,800] | 29,900 [29,900, 30,000] | -0.579 % | [-0.676 %, -0.383 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 33 [33, 33] | 33 [33, 33] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 41 [41, 42] | 41 [41, 42] | 0 % | [-2.38 %, +2.44 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 49.5 [49, 50] | 50 [49, 51] | 0 % | [-3.92 %, +2.04 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 33 [33, 33] | 33 [33, 33] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 41 [41, 41] | 41 [41, 42] | 0 % | [-2.38 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 49 [49, 50] | 50 [49, 51] | 0 % | [-3.92 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q-l>s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 32 [32, 32] | 32 [32, 32] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q-l>s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 41 [40, 41] | 41 [40, 41] | 0 % | [-2.44 %, +2.5 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q-l>s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 49 [49, 50] | 49.5 [49, 50] | 0 % | [-2 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q-s>l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 32 [32, 32] | 32 [32, 32] | 0 % | [0 %, 0 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q-s>l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 41 [40, 41] | 41 [40, 41] | 0 % | [-2.44 %, +2.5 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R1 Q-s>l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 49 [49, 50] | 49.5 [49, 50] | -1.01 % | [-2 %, +2.04 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 4.47 [4.45, 4.52] | 4.49 [4.44, 4.55] | +0.141 % | [-2.23 %, +1.22 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 R16 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 4.29e-05 [4.27e-05, 4.32e-05] | 4.28e-05 [4.24e-05, 4.33e-05] | +0.278 % | [-1.36 %, +1.45 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 R16 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 407,000,000 [406,000,000, 408,000,000] | 307,000,000 [307,000,000, 309,000,000] | +32.3 % | [+31.5 %, +33.1 %] | 8/8 | 99.2 % | LARGER | - |
| sparse-d4-1000000 R16 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 103,000 [103,000, 103,000] | 103,000 [103,000, 104,000] | -0.355 % | [-0.918 %, +0.121 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 150 [149, 150] | 149 [148, 150] | +0.335 % | [0 %, +1.35 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 249 [248, 250] | 248 [247, 250] | 0 % | [-0.4 %, +1.21 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 312 [311, 317] | 314 [307, 315] | -0.477 % | [-1.27 %, +3.26 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 150 [149, 150] | 149 [148, 150] | +0.335 % | [0 %, +1.35 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 249 [248, 250] | 248 [247, 250] | +0.201 % | [-0.4 %, +1.21 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q+s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 312 [309, 317] | 312 [307, 315] | 0 % | [-1.9 %, +3.26 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-l>s latency_p50_us | K-CF-D-180 | K-CF-D | µs | 149 [148, 149] | 148 [147, 149] | +0.337 % | [0 %, +1.36 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-l>s latency_p95_us | K-CF-D-180 | K-CF-D | µs | 248 [248, 249] | 248 [247, 249] | +0.202 % | [-0.402 %, +0.81 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-l>s latency_p99_us | K-CF-D-180 | K-CF-D | µs | 312 [309, 314] | 312 [306, 314] | +0.321 % | [-1.59 %, +2.61 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-s>l latency_p50_us | K-CF-D-180 | K-CF-D | µs | 149 [148, 149] | 149 [147, 150] | 0 % | [-0.667 %, +1.36 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-s>l latency_p95_us | K-CF-D-180 | K-CF-D | µs | 248 [247, 249] | 248 [246, 249] | +0.202 % | [-0.403 %, +1.22 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 R16 Q-s>l latency_p99_us | K-CF-D-180 | K-CF-D | µs | 311 [308, 315] | 312 [304, 315] | +0.16 % | [-2.22 %, +3.62 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.11 [0.107, 0.114] | 0.114 [0.11, 0.12] | -3.47 % | [-11.2 %, +0.867 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-B1 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 0.000343 [0.000327, 0.000357] | 0.000358 [0.000342, 0.000373] | -2.97 % | [-12.2 %, +1.34 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-B1 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 423,000,000 [421,000,000, 426,000,000] | 364,000,000 [335,000,000, 373,000,000] | +16.4 % | [+12.9 %, +26.7 %] | 8/8 | 99.2 % | LARGER | - |
| sparse-d4-1000000 U-B1 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 314 [313, 320] | 314 [310, 317] | +0.649 % | [-1.04 %, +1.71 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 314 [313, 320] | 314 [310, 317] | +0.649 % | [-1.04 %, +1.71 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,020 [3,010, 3,020] | 3,090 [3,060, 3,110] | -2.24 % | [-3.02 %, -1.69 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 4,070 [4,060, 4,080] | 4,250 [4,140, 4,300] | -4.09 % | [-5.44 %, -1.64 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B1 update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 5,020 [4,980, 5,040] | 5,020 [4,880, 5,160] | -0.279 % | [-2.17 %, +2.79 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.192 [0.183, 0.198] | 0.198 [0.193, 0.205] | -3.86 % | [-6.93 %, -0.382 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 U-B16 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 0.000712 [0.000661, 0.000748] | 0.000741 [0.000721, 0.000761] | -3.59 % | [-11.1 %, -0.571 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-B16 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 440,000,000 [437,000,000, 442,000,000] | 397,000,000 [366,000,000, 405,000,000] | +10.8 % | [+8.31 %, +20.9 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-B16 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 263 [259, 268] | 261 [258, 265] | +0.497 % | [-0.308 %, +2.45 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 4,210 [4,140, 4,290] | 4,180 [4,130, 4,230] | +0.497 % | [-0.308 %, +2.45 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 batch latency_p50_us | K-CF-D-180 | K-CF-D | µs | 3,980 [3,970, 3,980] | 3,910 [3,880, 3,930] | +1.76 % | [+1.02 %, +2.42 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 batch latency_p95_us | K-CF-D-180 | K-CF-D | µs | 4,990 [4,970, 5,020] | 4,950 [4,870, 5,040] | +0.646 % | [-0.555 %, +2.13 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B16 batch latency_p99_us | K-CF-D-180 | K-CF-D | µs | 6,000 [5,890, 6,160] | 6,000 [5,780, 6,360] | -1.27 % | [-3.21 %, +4.57 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | 0.351 [0.345, 0.356] | 0.343 [0.341, 0.346] | +2.46 % | [+0.679 %, +3.43 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 U-B256 - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | 0.0018 [0.00173, 0.00182] | 0.00175 [0.00173, 0.00177] | +2.92 % | [-1.7 %, +4.9 %] | 8/8 | 99.2 % | SIMILAR | - |
| sparse-d4-1000000 U-B256 - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | 459,000,000 [448,000,000, 466,000,000] | 428,000,000 [401,000,000, 433,000,000] | +7.58 % | [+6.09 %, +12.4 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-B256 - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 190 [189, 201] | 193 [191, 194] | -0.676 % | [-2.22 %, +5.23 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 48,700 [48,500, 51,500] | 49,400 [48,900, 49,600] | -0.676 % | [-2.22 %, +5.23 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 batch latency_p50_us | K-CF-D-180 | K-CF-D | µs | 5,020 [5,000, 5,030] | 5,100 [5,070, 5,140] | -1.49 % | [-2.72 %, -1.18 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 batch latency_p95_us | K-CF-D-180 | K-CF-D | µs | 6,970 [6,780, 6,980] | 6,630 [6,600, 6,720] | +5.01 % | [+2.23 %, +5.39 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-B256 batch latency_p99_us | K-CF-D-180 | K-CF-D | µs | 7,950 [7,110, 8,000] | 7,580 [7,390, 7,940] | +4.84 % | [-8.77 %, +8.34 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge - rw_after_cut_us | K-CF-D-180 | K-CF-D | µs | 91.5 [72.9, 102] | 97.6 [77.3, 108] | -10.2 % | [-23.3 %, +31.3 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-bridge - rw_after_link_us | K-CF-D-180 | K-CF-D | µs | 94.7 [73.9, 104] | 103 [78.2, 111] | -7.93 % | [-27.3 %, +29.6 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-bridge - stack_cores_mean | K-CF-D-180 | K-CF-D | cores | - - | - - | - | - | 0/8 | - | INCOMPLETE | - |
| sparse-d4-1000000 U-bridge - stack_cpu_s_per_ok | K-CF-D-180 | K-CF-D | CPU s/request | - - | - - | - | - | 0/8 | - | INCOMPLETE | - |
| sparse-d4-1000000 U-bridge - stack_total_steady_bytes | K-CF-D-180 | K-CF-D | bytes | - - | - - | - | - | 0/8 | - | INCOMPLETE | - |
| sparse-d4-1000000 U-bridge - throughput_ok_per_s | K-CF-D-180 | K-CF-D | requests/s | 642 [617, 676] | 654 [616, 680] | -0.239 % | [-8.77 %, +9.75 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge - update_ops_per_s | K-CF-D-180 | K-CF-D | ops/s | 321 [308, 338] | 327 [308, 340] | -0.239 % | [-8.77 %, +9.75 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge Q-br latency_p50_us | K-CF-D-180 | K-CF-D | µs | 93 [72, 101] | 100 [77, 109] | -8.83 % | [-27.3 %, +29.5 %] | 8/8 | 99.2 % | INCONCLUSIVE | - |
| sparse-d4-1000000 U-bridge Q-br latency_p95_us | K-CF-D-180 | K-CF-D | µs | 120 [92, 189] | 140 [93, 228] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge Q-br latency_p99_us | K-CF-D-180 | K-CF-D | µs | 176 [94, 452] | 196 [106, 302] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge update latency_p50_us | K-CF-D-180 | K-CF-D | µs | 2,930 [2,900, 2,940] | 2,910 [2,890, 2,930] | +0.377 % | [-0.275 %, +1.38 %] | 8/8 | 99.2 % | EQUIVALENT | - |
| sparse-d4-1000000 U-bridge update latency_p95_us | K-CF-D-180 | K-CF-D | µs | 3,800 [2,980, 3,920] | 3,830 [2,990, 3,900] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 U-bridge update latency_p99_us | K-CF-D-180 | K-CF-D | µs | 3,950 [3,390, 4,010] | 3,930 [3,020, 4,000] | - | - | 8/8 | - | TAIL_LIMITED | TAIL_LIMITED |
| sparse-d4-1000000 observation - stack_total_peak_bytes | K-CF-D-180 | K-CF-D | bytes | 535,000,000 [483,000,000, 535,000,000] | 433,000,000 [413,000,000, 438,000,000] | +23.4 % | [+11.1 %, +29.7 %] | 8/8 | 99.2 % | LARGER | - |

