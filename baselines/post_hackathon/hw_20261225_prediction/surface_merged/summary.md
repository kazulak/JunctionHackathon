# Rounds Sweep: hw_d3_noreset_dd_iqm__simulated__merged

- Code: `a0473a3` (uncommitted changes) on `new-experiments`, recorded 2026-12-25T00:24:46+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.02454 | 0.02386–0.02524 | 0.02454 | 0.09113 | 50000/50000 | 1227 | 50000 | fixed / out-of-sample |
| 1 | memory_x | 0.0277 | 0.02698–0.02844 | 0.0277 | 0.09419 | 50000/50000 | 1385 | 50000 | fixed / out-of-sample |
| 9 | memory_z | 0.2542 | 0.2523–0.2562 | 0.03793 | 0.1512 | 50000/50000 | 12710 | 50000 | fixed / out-of-sample |
| 9 | memory_x | 0.2673 | 0.2654–0.2693 | 0.04075 | 0.1507 | 50000/50000 | 13367 | 50000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.04235 | 0.0004947 | 1.032 |  |
| memory_z | 2 | 0.03958 | 0.0004636 | 1.033 |  |
