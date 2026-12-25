# Round-by-round hardware diagnostics

Raw observable = logical observable from the final data measurement with no correction.
If it is ~0.5, the data qubits were scrambled before decoding.

| Sweep | Basis | Rounds | Shots | Raw observable flip | Decoded LER | X-ancilla P(1) by round | Z-ancilla P(1) by round | Detector rate by layer |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| hw_repetition_d9_iqm__shots=1500_rounds_sweep | memory_x | 1 | 1500 | 0.022 | 0.000 | 0.02 |  | 0.02 0.07 |
| hw_repetition_d9_iqm__shots=1500_rounds_sweep | memory_x | 9 | 1500 | 0.123 | 0.000 | 0.03 0.06 0.08 0.11 0.13 0.16 0.17 0.19 0.20 |  | 0.03 0.06 0.07 0.07 0.07 0.08 0.08 0.08 0.08 0.09 |
| hw_repetition_d9_iqm__shots=1500_rounds_sweep | memory_x | 17 | 1500 | 0.206 | 0.006 | 0.03 0.07 0.09 0.11 0.13 0.15 0.17 0.19 0.21 0.22 0.24 0.25 0.27 0.27 0.29 0.29 0.31 |  | 0.03 0.07 0.07 0.07 0.08 0.07 0.08 0.08 0.08 0.08 0.09 0.09 0.09 0.10 0.09 0.09 0.10 0.10 |
| hw_repetition_d9_iqm__shots=1500_rounds_sweep | memory_z | 1 | 1500 | 0.029 | 0.000 |  | 0.03 | 0.03 0.07 |
| hw_repetition_d9_iqm__shots=1500_rounds_sweep | memory_z | 9 | 1500 | 0.134 | 0.001 |  | 0.03 0.06 0.08 0.12 0.13 0.15 0.17 0.19 0.20 | 0.03 0.06 0.07 0.08 0.07 0.07 0.08 0.08 0.09 0.08 |
| hw_repetition_d9_iqm__shots=1500_rounds_sweep | memory_z | 17 | 1500 | 0.212 | 0.005 |  | 0.03 0.06 0.08 0.11 0.13 0.16 0.17 0.19 0.20 0.22 0.23 0.25 0.26 0.27 0.28 0.29 0.31 | 0.03 0.06 0.07 0.07 0.07 0.08 0.08 0.08 0.09 0.08 0.09 0.09 0.09 0.09 0.10 0.10 0.10 0.10 |
