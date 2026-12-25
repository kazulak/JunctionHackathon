# Rounds Sweep: hw_repetition_d9_iqm__simulated

- Code: `a0473a3` (uncommitted changes) on `new-experiments`, recorded 2026-12-25T00:24:36+00:00
- Config: `configs\hw_repetition_d9_iqm.yaml`
- Rounds: [1, 9, 17]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0 | 0–2e-05 | 0 | 0.05278 | 50000/50000 | 0 | 50000 | fixed / out-of-sample |
| 1 | memory_x | 0 | 0–2e-05 | 0 | 0.05358 | 50000/50000 | 0 | 50000 | fixed / out-of-sample |
| 9 | memory_z | 0.00014 | 9.615e-05–0.0002038 | 1.556e-05 | 0.08263 | 50000/50000 | 7 | 50000 | fixed / out-of-sample |
| 9 | memory_x | 4e-05 | 2e-05–8e-05 | 4.445e-06 | 0.08357 | 50000/50000 | 2 | 50000 | fixed / out-of-sample |
| 17 | memory_z | 0.00036 | 0.0002846–0.0004554 | 2.118e-05 | 0.08591 | 50000/50000 | 18 | 50000 | fixed / out-of-sample |
| 17 | memory_x | 0.00028 | 0.0002145–0.0003655 | 1.647e-05 | 0.08706 | 50000/50000 | 14 | 50000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 3 |  |  |  | saturated: amplitude at its bound, the points do not follow an exponential decay |
| memory_z | 3 |  |  |  | saturated: amplitude at its bound, the points do not follow an exponential decay |
