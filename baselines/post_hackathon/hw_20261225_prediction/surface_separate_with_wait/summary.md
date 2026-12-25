# Rounds Sweep: hw_d3_noreset_dd_iqm__simulated__wait

- Code: `a0473a3` (uncommitted changes) on `new-experiments`, recorded 2026-12-25T00:24:27+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.04878 | 0.04783–0.04975 | 0.04878 | 0.1278 | 50000/50000 | 2439 | 50000 | fixed / out-of-sample |
| 1 | memory_x | 0.05372 | 0.05272–0.05474 | 0.05372 | 0.129 | 50000/50000 | 2686 | 50000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 1 |  |  |  | need at least two distinct round values |
| memory_z | 1 |  |  |  | need at least two distinct round values |
