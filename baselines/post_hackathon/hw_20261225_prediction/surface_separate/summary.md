# Rounds Sweep: hw_d3_noreset_dd_iqm__simulated__separate

- Code: `a0473a3` (uncommitted changes) on `new-experiments`, recorded 2026-12-25T00:24:45+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.02516 | 0.02447–0.02587 | 0.02516 | 0.09217 | 50000/50000 | 1258 | 50000 | fixed / out-of-sample |
| 1 | memory_x | 0.02766 | 0.02694–0.0284 | 0.02766 | 0.09396 | 50000/50000 | 1383 | 50000 | fixed / out-of-sample |
| 9 | memory_z | 0.2532 | 0.2513–0.2552 | 0.03773 | 0.1507 | 50000/50000 | 12661 | 50000 | fixed / out-of-sample |
| 9 | memory_x | 0.272 | 0.2701–0.274 | 0.04179 | 0.1509 | 50000/50000 | 13602 | 50000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.04352 | 0.000506 | 1.035 |  |
| memory_z | 2 | 0.03928 | 0.0004617 | 1.031 |  |
