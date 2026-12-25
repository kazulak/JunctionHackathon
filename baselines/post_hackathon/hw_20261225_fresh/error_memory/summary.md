# Errors that persist over many rounds

## Detections of one check, three or more rounds apart

Covariance x 10^4. Independent errors that do not depend on the qubits' state give 0.

| Archive | Basis | Rounds | Hardware | Simulator |
| --- | --- | ---: | ---: | ---: |
| none | memory_z | 17 | 32.0 ± 1.4 | 0.8 |
| none | memory_x | 17 | 34.4 ± 1.4 | -0.4 |
| feedforward | memory_z | 17 | 26.3 ± 1.3 | -0.5 |
| feedforward | memory_x | 17 | 26.5 ± 1.3 | 0.3 |

## Which model describes unseen shots best

Gain in log-likelihood over the model without bad states, on shots not used for the fit.

| Model | Pair 1 | Pair 2 | Pair 3 | Pair 4 | Pair 5 | Pair 6 | Pair 7 | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| bad ancillas | 137 | 137 | 144 | 228 | 256 | 126 | 123 | 1151 |
| bad data qubits | 140 | 159 | 162 | 298 | 316 | 208 | 153 | 1436 |
| both | 211 | 224 | 174 | 309 | 312 | 213 | 157 | 1599 |
| both, ancillas scramble | 224 | 250 | 197 | 316 | 340 | 224 | 156 | 1707 |

## Logical error against distance

| Data | Basis | Rounds | LER d=3 | LER d=5 | LER d=7 | LER d=9 | Drop | Detections per shot, mean / variance |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hardware | memory_z | 17 | 0.1058 | 0.0340 | 0.0134 | 0.0057 | 21 | 12.6 / 32.5 |
| calibration model | memory_z | 17 | 0.0672 | 0.0134 | 0.0024 | 0.0006 | 120 | 12.7 / 20.9 |
| none | memory_z | 17 | 0.1024 | 0.0252 | 0.0060 | 0.0016 | 72 | 12.8 / 22.8 |
| bad ancillas | memory_z | 17 | 0.1040 | 0.0297 | 0.0093 | 0.0027 | 43 | 13.0 / 26.1 |
| bad data qubits | memory_z | 17 | 0.0959 | 0.0243 | 0.0063 | 0.0015 | 68 | 12.4 / 28.4 |
| both | memory_z | 17 | 0.1005 | 0.0289 | 0.0091 | 0.0032 | 35 | 12.6 / 29.1 |
| both, ancillas scramble | memory_z | 17 | 0.1098 | 0.0353 | 0.0125 | 0.0043 | 28 | 12.5 / 30.2 |
| hardware | memory_x | 17 | 0.1069 | 0.0380 | 0.0138 | 0.0050 | 24 | 12.7 / 34.0 |
| calibration model | memory_x | 17 | 0.0680 | 0.0141 | 0.0027 | 0.0003 | 224 | 12.8 / 20.9 |
| none | memory_x | 17 | 0.1036 | 0.0253 | 0.0060 | 0.0016 | 73 | 12.8 / 22.8 |
| bad ancillas | memory_x | 17 | 0.1052 | 0.0298 | 0.0092 | 0.0027 | 43 | 13.0 / 26.1 |
| bad data qubits | memory_x | 17 | 0.0972 | 0.0244 | 0.0063 | 0.0015 | 69 | 12.4 / 28.4 |
| both | memory_x | 17 | 0.1019 | 0.0290 | 0.0091 | 0.0032 | 36 | 12.6 / 29.1 |
| both, ancillas scramble | memory_x | 17 | 0.1117 | 0.0354 | 0.0125 | 0.0043 | 29 | 12.5 / 30.2 |
