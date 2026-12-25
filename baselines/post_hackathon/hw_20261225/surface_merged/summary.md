# Rounds Sweep: hw_d3_noreset_dd_iqm__merged

- Code: `b5e1210` on `new-experiments`, recorded 2026-12-25T00:35:09+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.03 | 0.02641–0.03406 | 0.03 | 0.08213 | 2000/2000 | 60 | 2000 | fixed / out-of-sample |
| 1 | memory_x | 0.0225 | 0.01941–0.02606 | 0.0225 | 0.08181 | 2000/2000 | 45 | 2000 | fixed / out-of-sample |
| 9 | memory_z | 0.283 | 0.273–0.2932 | 0.04429 | 0.1673 | 2000/2000 | 566 | 2000 | fixed / out-of-sample |
| 9 | memory_x | 0.3035 | 0.2933–0.3139 | 0.04928 | 0.1715 | 2000/2000 | 607 | 2000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.05253 | 0.002952 | 1.067 |  |
| memory_z | 2 | 0.04604 | 0.002674 | 1.035 |  |
