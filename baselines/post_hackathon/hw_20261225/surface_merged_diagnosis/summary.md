# Round-by-round hardware diagnostics

Raw observable = logical observable from the final data measurement with no correction.
If it is ~0.5, the data qubits were scrambled before decoding.

| Sweep | Basis | Rounds | Shots | Raw observable flip | Decoded LER | X-ancilla P(1) by round | Z-ancilla P(1) by round | Detector rate by layer |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| hw_d3_noreset_dd_iqm__merged_rounds_sweep | memory_x | 1 | 2000 | 0.054 | 0.022 | 0.06 | 0.50 | 0.06 0.10 |
| hw_d3_noreset_dd_iqm__merged_rounds_sweep | memory_x | 9 | 2000 | 0.421 | 0.303 | 0.06 0.14 0.17 0.22 0.25 0.28 0.30 0.33 0.34 | 0.49 0.16 0.48 0.26 0.47 0.33 0.47 0.37 0.46 | 0.06 0.15 0.16 0.17 0.17 0.18 0.19 0.20 0.21 0.16 |
| hw_d3_noreset_dd_iqm__merged_rounds_sweep | memory_z | 1 | 2000 | 0.116 | 0.030 | 0.49 | 0.07 | 0.07 0.10 |
| hw_d3_noreset_dd_iqm__merged_rounds_sweep | memory_z | 9 | 2000 | 0.392 | 0.283 | 0.49 0.15 0.48 0.23 0.48 0.29 0.47 0.33 0.46 | 0.06 0.14 0.19 0.23 0.27 0.30 0.32 0.35 0.37 | 0.06 0.14 0.16 0.17 0.17 0.18 0.19 0.19 0.20 0.15 |
