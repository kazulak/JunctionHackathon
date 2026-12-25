# Rounds Sweep: hw_repetition_d9_iqm__shots=3000__none

- Code: `c69846e` on `main`, recorded 2026-12-25T13:14:08+00:00
- Config: `configs\hw_repetition_d9_iqm.yaml`
- Rounds: [17]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 17 | memory_z | 0.005667 | 0.004451–0.007211 | 0.0003351 | 0.08732 | 3000/3000 | 17 | 3000 | fixed / out-of-sample |
| 17 | memory_x | 0.005 | 0.003867–0.006463 | 0.0002955 | 0.08809 | 3000/3000 | 15 | 3000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 1 |  |  |  | need at least two distinct round values |
| memory_z | 1 |  |  |  | need at least two distinct round values |
