# Noise model fitted to raw hardware shots, 2026-12-25

- Provenance: **Post-hackathon development (not part of the submission)**. No new hardware time was used.
- Question: which noise settings describe the no-reset circuits on Emerald at all round counts?
- Method: least-squares fit of the noise scales to every detector rate and every detector-pair correlation (`scripts/fit_noise_from_shots.py`). Logical outcomes are not used in the fit.
- Fit data: 2026-10-04 (`hw_d3_noreset_dd_20261004`, r = 1–7). Test data: 2026-10-12 (`hw_20261012/A_current_design`, r = 1–13), with that day's calibration.

"Mismatch" is the mean squared deviation in standard errors (1 = perfect up to shot noise). The last two columns are the mean absolute deviation between predicted and measured LER on the test run (correlated matching).

| Idle model | Scales (2q, readout, QND, idle) | Mismatch fit / test | LER deviation Z | LER deviation X |
| --- | --- | --- | ---: | ---: |
| **symmetric** (`depolarize`), not fitted | 1, 1, 0, 1 | 16.5 / 4.4 | 0.013 | 0.031 |
| symmetric, fitted | 0.63, 0.69, 0.09, 1.24 | 16.3 / 4.1 | 0.019 | 0.050 |
| T1/T2 (`pauli_twirl`), not fitted | 1, 1, 1, 1 | 22.5 / 8.5 | 0.062 | 0.053 |
| T1/T2, fitted | 0.68, 0.75, 0.00, 1.48 | 16.4 / 5.1 | 0.043 | 0.086 |

## Decision

The hardware configs use the first row: plain calibration values, symmetric idle errors, no separate QND error. Free scales improve the mismatch only slightly and predict the test run's LER worse, so they are not used. The earlier `two_qubit_scale: 1.5` is dropped.

## Limits

- The idle model was chosen after seeing both runs, so 2026-10-12 is an independent test of the scales but not of that choice. The next hardware run is the first real test.
- memory_x of 2026-10-12 is still predicted too high, and r = 1 of both runs too low (0.020–0.033 predicted, 0.035–0.061 measured).
- Without DD (`symmetric_idle_dd_off.json`, Ramsey T2) the model now predicts that both bases get worse, as measured, but by too much: 0.35 instead of 0.25 / 0.19 at r = 5.
- A mismatch well above 1 means that individual detectors deviate from any model with one scale per error type.
