# Round-by-round hardware diagnostics

Raw observable = logical observable from the final data measurement with no correction.
If it is ~0.5, the data qubits were scrambled before decoding.

| Sweep | Basis | Rounds | Shots | Raw observable flip | Decoded LER | X-ancilla P(1) by round | Z-ancilla P(1) by round | Detector rate by layer |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| hw_d3_noreset_dd_iqm__feedforward_rounds_sweep | memory_x | 1 | 2000 | 0.173 | 0.051 | 0.06 | 0.49 | 0.06 0.15 |
| hw_d3_noreset_dd_iqm__feedforward_rounds_sweep | memory_x | 9 | 2000 | 0.430 | 0.343 | 0.06 0.17 0.23 0.28 0.33 0.36 0.38 0.40 0.41 | 0.49 0.49 0.48 0.49 0.49 0.50 0.49 0.50 0.49 | 0.06 0.17 0.19 0.21 0.21 0.22 0.21 0.22 0.22 0.21 |
| hw_d3_noreset_dd_iqm__feedforward_rounds_sweep | memory_z | 1 | 2000 | 0.143 | 0.054 | 0.49 | 0.06 | 0.06 0.17 |
| hw_d3_noreset_dd_iqm__feedforward_rounds_sweep | memory_z | 9 | 2000 | 0.445 | 0.358 | 0.49 0.49 0.48 0.48 0.48 0.48 0.48 0.48 0.49 | 0.07 0.19 0.27 0.33 0.37 0.39 0.41 0.43 0.44 | 0.07 0.17 0.20 0.20 0.21 0.21 0.22 0.23 0.22 0.23 |
