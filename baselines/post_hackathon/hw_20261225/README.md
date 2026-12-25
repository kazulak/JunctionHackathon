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
6. **The gain per step is about half the prediction or less.** The noise model has only independent errors. Correlated errors, leakage and single bad qubits would all reduce the gain; the detector rate also rises from r = 9 to r = 17 more than predicted, which is typical of leakage. These data do not separate the causes.

A repetition code corrects one type of error only. This is not evidence that a larger *surface* code would beat d = 3 on this chip.

## Deviation from the plan

The predictions listed fitted errors per round. With 8–9 failures at distance 9 that fit is unstable (no uncertainty for one point), so hardware and prediction are both compared at r = 17 instead. `../hw_20261225_prediction/repetition_distances/distances.csv` has the predicted LER for every distance and round count.

## Folders

- `surface_{separate,merged,feedforward}/`, `repetition_d9/`: results and raw shots; `*_plain_matching/`: the same shots without correlated matching; `*_diagnosis/`: round-by-round diagnosis
- `surface_comparison/`: the three designs against their predictions
- `repetition_distances/`: LER for every distance and round count
