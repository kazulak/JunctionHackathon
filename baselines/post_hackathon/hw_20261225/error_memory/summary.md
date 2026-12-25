# Errors that persist over many rounds

## Detections of one check, three or more rounds apart

Covariance x 10^4. Independent errors that do not depend on the qubits' state give 0.

| Archive | Basis | Rounds | Hardware | Simulator |
| --- | --- | ---: | ---: | ---: |
| repetition_d9 | memory_z | 9 | 43.8 ± 3.3 | 0.6 |
| repetition_d9 | memory_x | 9 | 41.0 ± 3.3 | -0.2 |
| repetition_d9 | memory_z | 17 | 35.3 ± 2.1 | 0.1 |
| repetition_d9 | memory_x | 17 | 36.2 ± 2.1 | -0.1 |
| surface_separate | memory_z | 9 | 85.5 ± 5.7 | -1.4 |
| surface_separate | memory_x | 9 | 99.0 ± 5.7 | -0.7 |
| surface_merged | memory_z | 9 | 73.2 ± 5.4 | -1.4 |
| surface_merged | memory_x | 9 | 88.8 ± 5.8 | -0.7 |
| surface_feedforward | memory_z | 9 | 65.4 ± 5.8 | -2.7 |
| surface_feedforward | memory_x | 9 | 69.2 ± 5.7 | -4.2 |
| A_current_design | memory_z | 5 | 115.2 ± 24.7 | -3.3 |
| A_current_design | memory_x | 5 | 94.4 ± 23.3 | -1.1 |
| A_current_design | memory_z | 7 | 89.1 ± 11.3 | -1.3 |
| A_current_design | memory_x | 7 | 67.8 ± 10.5 | 2.9 |
| A_current_design | memory_z | 9 | 81.2 ± 7.5 | -1.0 |
| A_current_design | memory_x | 9 | 73.2 ± 7.6 | -2.1 |
| A_current_design | memory_z | 11 | 87.6 ± 6.9 | -0.7 |
| A_current_design | memory_x | 11 | 82.1 ± 5.9 | -1.3 |
| A_current_design | memory_z | 13 | 90.4 ± 5.9 | -1.0 |
| A_current_design | memory_x | 13 | 84.4 ± 6.0 | -0.8 |
| B_dd_off | memory_z | 5 | 157.4 ± 27.0 | 2.3 |
| B_dd_off | memory_x | 5 | 110.7 ± 22.9 | 2.6 |
| B_dd_off | memory_z | 9 | 105.7 ± 8.0 | -1.7 |
| B_dd_off | memory_x | 9 | 96.1 ± 7.8 | 0.7 |
| hw_d3_noreset_dd_20261004 | memory_z | 5 | 78.4 ± 19.7 | 2.7 |
| hw_d3_noreset_dd_20261004 | memory_x | 5 | 74.3 ± 15.8 | -12.0 |
| hw_d3_noreset_dd_20261004 | memory_z | 7 | 97.1 ± 9.6 | 1.6 |
| hw_d3_noreset_dd_20261004 | memory_x | 7 | 86.8 ± 8.3 | -2.6 |

## Which model describes unseen shots best

Gain in log-likelihood over the model without bad states, on shots not used for the fit.

| Model | Pair 1 | Pair 2 | Pair 3 | Pair 4 | Pair 5 | Pair 6 | Pair 7 | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| bad ancillas | 161 | 199 | 104 | 180 | 179 | 139 | 211 | 1174 |
| bad data qubits | 237 | 222 | 130 | 200 | 195 | 156 | 241 | 1381 |
| both | 270 | 296 | 177 | 209 | 202 | 163 | 254 | 1571 |
| both, ancillas scramble | 305 | 339 | 187 | 195 | 203 | 172 | 245 | 1645 |

## Logical error against distance

| Data | Basis | Rounds | LER d=3 | LER d=5 | LER d=7 | LER d=9 | Drop | Detections per shot, mean / variance |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hardware | memory_z | 17 | 0.0864 | 0.0267 | 0.0109 | 0.0053 | 18 | 11.9 / 36.7 |
| calibration model | memory_z | 17 | 0.0569 | 0.0099 | 0.0017 | 0.0002 | 301 | 12.4 / 20.6 |
| none | memory_z | 17 | 0.0718 | 0.0123 | 0.0025 | 0.0007 | 106 | 11.5 / 21.9 |
| bad ancillas | memory_z | 17 | 0.0742 | 0.0164 | 0.0047 | 0.0015 | 54 | 11.9 / 25.9 |
| bad data qubits | memory_z | 17 | 0.0680 | 0.0125 | 0.0030 | 0.0007 | 104 | 11.2 / 29.7 |
| both | memory_z | 17 | 0.0742 | 0.0175 | 0.0052 | 0.0017 | 48 | 11.6 / 30.8 |
| both, ancillas scramble | memory_z | 17 | 0.0846 | 0.0242 | 0.0080 | 0.0026 | 36 | 11.5 / 32.3 |
| hardware | memory_x | 17 | 0.0802 | 0.0251 | 0.0107 | 0.0060 | 14 | 11.8 / 36.0 |
| calibration model | memory_x | 17 | 0.0586 | 0.0105 | 0.0018 | 0.0001 | 414 | 12.5 / 20.6 |
| none | memory_x | 17 | 0.0724 | 0.0123 | 0.0026 | 0.0007 | 107 | 11.5 / 21.9 |
| bad ancillas | memory_x | 17 | 0.0750 | 0.0163 | 0.0047 | 0.0015 | 55 | 11.9 / 25.9 |
| bad data qubits | memory_x | 17 | 0.0687 | 0.0125 | 0.0030 | 0.0007 | 105 | 11.2 / 29.7 |
| both | memory_x | 17 | 0.0753 | 0.0175 | 0.0052 | 0.0017 | 48 | 11.6 / 30.8 |
| both, ancillas scramble | memory_x | 17 | 0.0857 | 0.0242 | 0.0080 | 0.0026 | 36 | 11.5 / 32.3 |
| hardware | memory_z | 9 | 0.0405 | 0.0087 | 0.0029 | 0.0013 | 31 | 5.8 / 13.7 |
| calibration model | memory_z | 9 | 0.0299 | 0.0046 | 0.0007 | 0.0001 | 614 | 6.6 / 11.1 |
| none | memory_z | 9 | 0.0403 | 0.0067 | 0.0014 | 0.0003 | 120 | 6.1 / 11.1 |
| bad ancillas | memory_z | 9 | 0.0399 | 0.0073 | 0.0015 | 0.0003 | 127 | 6.1 / 11.7 |
| bad data qubits | memory_z | 9 | 0.0370 | 0.0061 | 0.0012 | 0.0001 | 255 | 5.8 / 12.8 |
| both | memory_z | 9 | 0.0392 | 0.0073 | 0.0015 | 0.0002 | 203 | 5.9 / 13.1 |
| both, ancillas scramble | memory_z | 9 | 0.0441 | 0.0094 | 0.0020 | 0.0004 | 123 | 5.8 / 13.3 |
| hardware | memory_x | 9 | 0.0426 | 0.0113 | 0.0033 | 0.0000 | nan | 5.7 / 13.7 |
| calibration model | memory_x | 9 | 0.0302 | 0.0048 | 0.0008 | 0.0001 | 620 | 6.7 / 11.1 |
| none | memory_x | 9 | 0.0406 | 0.0067 | 0.0014 | 0.0003 | 120 | 6.1 / 11.1 |
| bad ancillas | memory_x | 9 | 0.0403 | 0.0072 | 0.0016 | 0.0003 | 129 | 6.1 / 11.7 |
| bad data qubits | memory_x | 9 | 0.0374 | 0.0061 | 0.0012 | 0.0001 | 258 | 5.8 / 12.8 |
| both | memory_x | 9 | 0.0398 | 0.0073 | 0.0014 | 0.0002 | 206 | 5.9 / 13.1 |
| both, ancillas scramble | memory_x | 9 | 0.0447 | 0.0094 | 0.0020 | 0.0004 | 124 | 5.8 / 13.3 |
