# Predictions for the hardware runs of 2026-12-25

- Provenance: **Post-hackathon development (not part of the submission)**
- Archived and pushed before any of these circuits was submitted. Simulator with calibration `emerald_2026-12-24T05_16_32Z.json`, 50,000 shots per circuit, round times from IQM Pulla (`round_times.csv`).
- Decoder for the main comparison: correlated matching. Error per round for the surface code at r = 9 assumes no preparation error; two round counts cannot test the decay law.

## Session 1: surface code, d = 3 (one job, 12 circuits × 2000 shots, r = 1 and 9)

| LER | memory_z r=1 | memory_x r=1 | memory_z r=9 | memory_x r=9 |
| --- | ---: | ---: | ---: | ---: |
| `separate`: current design | 0.025 | 0.028 | 0.253 | 0.272 |
| `separate`, if the data qubits idle during the last ancilla readout (1.22 µs) | 0.049 | 0.054 | | |
| `merged`: last ancilla readout together with the data readout | 0.025 | 0.028 | 0.254 | 0.267 |
| `feedforward`: conditional X after each readout | 0.033 | 0.037 | 0.316 | 0.332 |

1. **Merged readout.** The noise model has no waiting time between the two final readouts, so it predicts no difference. Counting that wait as idle time predicts up to 0.025 lower LER at r = 1. October's measured r = 1 LER (0.035–0.061) was above the model, which fits this explanation. Test: LER(separate) − LER(merged) at r = 1, both bases pooled.
2. **Feed-forward reset** is predicted to be worse than no reset at r = 9 by about 0.06, because each round takes 1.93 instead of 1.47 µs. Its r = 1 row only shows the model's longer round: at r = 1 the submitted circuit is identical to `separate`, so on hardware the two must agree. That is a repeatability check.

## Session 2: repetition code, distance 9 (one job, 6 circuits × 1500 shots, r = 1, 9 and 17)

Windows of the same chain give distances 3, 5 and 7 (`repetition_distances/`).

| Error per round | d = 3 | d = 5 | d = 7 | d = 9 |
| --- | ---: | ---: | ---: | ---: |
| memory_z (bit flips) | 3.7e-3 | 6.6e-4 | 1.0e-4 | 1.9e-5 |
| memory_x (phase flips) | 3.7e-3 | 7.4e-4 | (no fit) | 1.2e-5 |

3. The error per round is predicted to fall about 5–6 times for each step of 2 in distance. Leakage, crosstalk and correlated errors are not modelled and all make this worse, so a smaller factor is likely. With 1500 shots, d = 9 may show no failure at all; then only an upper limit can be given.
