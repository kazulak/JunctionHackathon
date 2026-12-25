# IQM Emerald, 2026-12-25: final readout, feed-forward reset, and a repetition code

- Provenance: **Post-hackathon development (not part of the submission)**
- QPU: IQM Emerald (chip M216_F0W102525_H03_F08), calibration set `09e67ddd-485b-4b7d-af15-6eed9560ebaf` (2026-12-24 05:16 UTC)
- Predictions were archived and pushed before submission: [`../hw_20261225_prediction`](../hw_20261225_prediction/) (commit `b5e1210`)
- Correlated matching with calibration priors, passive reset between shots, IQM dynamical decoupling

| Job | Circuits | Shots | QPU execution |
| --- | --- | ---: | ---: |
| `01a2aa9a-c09d…` | d = 3 surface code, three designs, r = 1 and 9, both bases | 12 × 2000 | 11.76 s |
| `01a2aaa0-808f…` | distance-9 repetition code, r = 1, 9 and 17, both bases | 6 × 1500 | 2.97 s |

## Surface code: three designs in one job

| LER | memory_z r=1 | memory_x r=1 | memory_z r=9 | memory_x r=9 |
| --- | ---: | ---: | ---: | ---: |
| Separate final readouts (design used until now) | 0.053 | 0.055 | 0.305 | 0.287 |
| **Merged final readout** | **0.030** | **0.023** | 0.283 | 0.304 |
| Feed-forward reset | 0.054 | 0.051 | 0.358 | 0.343 |

Differences averaged over both bases, ±1σ:

| | r = 1 | r = 9 |
| --- | ---: | ---: |
| separate − merged | **+0.028 ± 0.004** (6.3σ) | +0.003 ± 0.010 |
| feed-forward − separate | −0.001 ± 0.005 | **+0.055 ± 0.010** (5.2σ) |

1. **One final readout halves the error at r = 1.** The simulator's main prediction had no wait between the two readouts and so no difference (0.026 for both). Counting the wait as idle time predicted a gain of up to 0.025, which matches: data qubits idle 1.2 µs during the last ancilla readout. The last detectors fire less often at both round counts (r = 9: 0.21 → 0.15), so the readout effect is still there at r = 9, but any gain in LER is below the resolution of this run (±0.010). The hardware configs now use the merged readout.
2. **Feed-forward reset is worse than no reset**, as predicted (+0.06). Each round takes 1.93 instead of 1.47 µs.
3. **The job was stable.** At r = 1 the feed-forward circuit is identical to the separate one, and the two agree.
4. **At r = 9 all three designs are worse than predicted**, by 0.01–0.05 (separate: 0.25 / 0.27 predicted, 0.31 / 0.29 measured; feed-forward: 0.32 / 0.33 predicted, 0.36 / 0.34 measured). The model ranks the designs correctly but is optimistic.

## Repetition code: error against distance

Error per round from the LER after 17 rounds. Distances 3, 5 and 7 are averages over windows of the same chain and shots.

| Distance | memory_z (bit flips) | memory_x (phase flips) | Drop from the previous distance (Z / X) | Predicted drop |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 5.6e-3 ± 0.2e-3 | 5.1e-3 ± 0.2e-3 | | |
| 5 | 1.6e-3 ± 0.1e-3 | 1.5e-3 ± 0.1e-3 | 3.5 ± 0.3 / 3.4 ± 0.4 | 6.1 / 6.2 |
| 7 | 6.5e-4 ± 1.2e-4 | 6.3e-4 ± 1.2e-4 | 2.5 ± 0.5 / 2.4 ± 0.5 | 5.1 / 5.4 |
| 9 | 3.1e-4 ± 1.1e-4 | 3.5e-4 ± 1.2e-4 | 2.0 ± 0.8 / 1.8 ± 0.7 | 5.4 / 6.6 |

5. **More qubits give fewer errors** at every step and in both bases: about 18 (Z) and 14 (X) times fewer from distance 3 to 9.
6. **The gain per step is about half the prediction or less.** The noise model has only independent errors; see the next section for what is missing.

A repetition code corrects one type of error only. This is not evidence that a larger *surface* code would beat d = 3 on this chip.

## Why the gain is smaller than predicted

Analysis of the raw shots, no new hardware time ([`error_memory/`](error_memory/), `scripts/analyze_error_memory.py`).

![Memory of errors and error against distance](error_memory/error_memory.png)

7. **Errors on the chip have a memory.** After one detection, the same check is more likely to fire for at least 10–14 rounds. In the simulator this ends after two rounds. The same is seen in every surface-code run with 5 or more rounds since October (24 circuits on three dates, each at 4σ or more), so it is not specific to the repetition code.
8. **Wrong error rates are not enough to explain it.** With all rates refitted to these shots, and ancillas allowed to flip more often from 1 than from 0, the predicted drop from distance 3 to 9 is still about 106 times. Hardware gives 18 (Z) and 14 (X).
9. **Temporary bad states explain a large part.** A model in which a qubit can go bad for several rounds describes unseen shots better at all seven ancilla pairs. Its best version, where a bad ancilla also disturbs its data qubits, predicts a drop of 36 times. It was fitted to ancilla records and neighbouring data parities, not to logical outcomes.
10. **Part of the gap is still open.** At distance 9 that model expects 7.7 failures in 3000 shots; the hardware had 17 (probability 0.003). Hardware errors also stay correlated longer, and between qubits further apart, than in the model.
11. **Resetting ancillas removes only part of the memory:** the covariance is 92 without and 67 with feed-forward reset (x 10⁻⁴, mean of both bases, same job). So it is not only ancillas left in state 1.

The physical cause is not identified. Leakage out of the qubit states would act this way, but the records contain only 0 and 1 and cannot show a third state directly.

## A decoder that uses the memory

`scripts/decode_with_memory.py` estimates for every shot which qubits are probably in a bad state and makes the matching trust them less ([`memory_aware_decoder/`](memory_aware_decoder/)). Same shots, 17 rounds, both bases (3000 shots); each half is decoded with rates fitted to the other half, and logical outcomes are never used for fitting:

| Decoder | LER d = 3 | d = 5 | d = 7 | d = 9 |
| --- | ---: | ---: | ---: | ---: |
| Current (calibration rates) | 0.0833 | 0.0259 | 0.0108 | 0.0057 |
| Refitted rates | 0.0759 | 0.0258 | 0.0114 | 0.0040 |
| **Memory-aware** | 0.0751 (−10 %, 4.9σ) | **0.0207 (−20 %, 3.9σ)** | 0.0083 (−23 %, 2.1σ) | 0.0037 (−35 %, 1.6σ) |
| Control: estimates of another shot | 0.0803 | 0.0297 | 0.0140 | 0.0040 |

12. **Knowing which qubits are bad helps at distances 5 and 7.** With the estimates of another shot the gain becomes a loss. At distance 3 the better rates explain nearly all of the gain, and at distance 9 there are too few failures (17 and 11) to tell.
13. The bad-state model was developed on these same shots, so the gain needed a test on fresh ones. It passed: [`../hw_20261225_fresh`](../hw_20261225_fresh/). Predictions: [`../repetition_memory_prediction_20261225`](../repetition_memory_prediction_20261225/).

## Deviation from the plan

The predictions listed fitted errors per round. With 8–9 failures at distance 9 that fit is unstable (no uncertainty for one point), so hardware and prediction are both compared at r = 17 instead. `../hw_20261225_prediction/repetition_distances/distances.csv` has the predicted LER for every distance and round count.

## Folders

- `surface_{separate,merged,feedforward}/`, `repetition_d9/`: results and raw shots; `*_plain_matching/`: the same shots without correlated matching; `*_diagnosis/`: round-by-round diagnosis
- `surface_comparison/`: the three designs against their predictions
- `memory_aware_decoder/`: decoders compared on the same shots, for 9 and 17 rounds
- `error_memory/`: how long errors persist, fitted models and their predicted error against distance
- `repetition_distances/`: LER for every distance and round count
