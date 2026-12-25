# Rounds Sweep: hw_d3_noreset_dd_iqm__separate

- Code: `b5e1210` on `new-experiments`, recorded 2026-12-25T00:35:08+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.0525 | 0.04773–0.05771 | 0.0525 | 0.1232 | 2000/2000 | 105 | 2000 | fixed / out-of-sample |
| 1 | memory_x | 0.055 | 0.05012–0.06032 | 0.055 | 0.1024 | 2000/2000 | 110 | 2000 | fixed / out-of-sample |
| 9 | memory_z | 0.305 | 0.2948–0.3154 | 0.04967 | 0.1682 | 2000/2000 | 610 | 2000 | fixed / out-of-sample |
| 9 | memory_x | 0.287 | 0.277–0.2972 | 0.04523 | 0.1734 | 2000/2000 | 574 | 2000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.04399 | 0.002785 | 0.9759 |  |
| memory_z | 2 | 0.04931 | 0.00304 | 0.9929 |  |
