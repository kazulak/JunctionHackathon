# Rounds Sweep: hw_d3_noreset_dd_iqm__feedforward

- Code: `b5e1210` on `new-experiments`, recorded 2026-12-25T00:35:09+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.054 | 0.04917–0.05928 | 0.054 | 0.1177 | 2000/2000 | 108 | 2000 | fixed / out-of-sample |
| 1 | memory_x | 0.051 | 0.0463–0.05615 | 0.051 | 0.1046 | 2000/2000 | 102 | 2000 | fixed / out-of-sample |
| 9 | memory_z | 0.358 | 0.3474–0.3688 | 0.06526 | 0.2011 | 2000/2000 | 716 | 2000 | fixed / out-of-sample |
| 9 | memory_x | 0.343 | 0.3325–0.3537 | 0.06038 | 0.1982 | 2000/2000 | 686 | 2000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.06154 | 0.003754 | 1.024 |  |
| memory_z | 2 | 0.06665 | 0.004135 | 1.029 |  |
