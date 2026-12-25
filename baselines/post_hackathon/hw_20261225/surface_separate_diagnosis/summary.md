# Round-by-round hardware diagnostics

Raw observable = logical observable from the final data measurement with no correction.
If it is ~0.5, the data qubits were scrambled before decoding.

| Sweep | Basis | Rounds | Shots | Raw observable flip | Decoded LER | X-ancilla P(1) by round | Z-ancilla P(1) by round | Detector rate by layer |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| hw_d3_noreset_dd_iqm__separate_rounds_sweep | memory_x | 1 | 2000 | 0.167 | 0.055 | 0.06 | 0.50 | 0.06 0.15 |
| hw_d3_noreset_dd_iqm__separate_rounds_sweep | memory_x | 9 | 2000 | 0.456 | 0.287 | 0.06 0.14 0.17 0.22 0.25 0.28 0.30 0.32 0.34 | 0.48 0.16 0.48 0.26 0.48 0.31 0.47 0.36 0.47 | 0.06 0.15 0.16 0.17 0.18 0.18 0.19 0.20 0.21 0.21 |
| hw_d3_noreset_dd_iqm__separate_rounds_sweep | memory_z | 1 | 2000 | 0.158 | 0.052 | 0.50 | 0.07 | 0.07 0.18 |
| hw_d3_noreset_dd_iqm__separate_rounds_sweep | memory_z | 9 | 2000 | 0.398 | 0.305 | 0.49 0.14 0.48 0.23 0.47 0.29 0.47 0.33 0.47 | 0.06 0.15 0.19 0.23 0.27 0.29 0.33 0.33 0.36 | 0.06 0.14 0.16 0.16 0.17 0.17 0.19 0.19 0.19 0.21 |
