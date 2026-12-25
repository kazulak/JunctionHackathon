# Rounds Sweep: hw_d3_noreset_dd_iqm__simulated__feedforward

- Code: `a0473a3` (uncommitted changes) on `new-experiments`, recorded 2026-12-25T00:24:46+00:00
- Config: `configs\hw_d3_noreset_dd_iqm.yaml`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.03264 | 0.03185–0.03344 | 0.03264 | 0.1071 | 50000/50000 | 1632 | 50000 | fixed / out-of-sample |
| 1 | memory_x | 0.03742 | 0.03658–0.03828 | 0.03742 | 0.108 | 50000/50000 | 1871 | 50000 | fixed / out-of-sample |
| 9 | memory_z | 0.3158 | 0.3137–0.3178 | 0.0525 | 0.1735 | 50000/50000 | 15788 | 50000 | fixed / out-of-sample |
| 9 | memory_x | 0.332 | 0.3299–0.3341 | 0.05706 | 0.1735 | 50000/50000 | 16600 | 50000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.05946 | 0.0006977 | 1.05 |  |
| memory_z | 2 | 0.05492 | 0.0006348 | 1.05 |  |
