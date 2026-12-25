# Rounds Sweep: redecode_pymatching

- Code: `6ed16da` on `december-hardware-results`, recorded 2026-12-25T00:37:14+00:00
- Config: `baselines\post_hackathon\hw_20261225\surface_separate`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.0525 | 0.04773–0.05771 | 0.0525 | 0.1232 | 2000/2000 | 105 | 2000 | fixed / out-of-sample |
| 1 | memory_x | 0.055 | 0.05012–0.06032 | 0.055 | 0.1024 | 2000/2000 | 110 | 2000 | fixed / out-of-sample |
| 9 | memory_z | 0.31 | 0.2998–0.3204 | 0.05097 | 0.1682 | 2000/2000 | 620 | 2000 | fixed / out-of-sample |
| 9 | memory_x | 0.298 | 0.2879–0.3083 | 0.0479 | 0.1734 | 2000/2000 | 596 | 2000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.047 | 0.002939 | 0.9823 |  |
| memory_z | 2 | 0.05077 | 0.00312 | 0.9962 |  |
