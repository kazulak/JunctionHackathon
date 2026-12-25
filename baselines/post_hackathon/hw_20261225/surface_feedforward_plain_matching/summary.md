# Rounds Sweep: redecode_pymatching

- Code: `6ed16da` on `december-hardware-results`, recorded 2026-12-25T00:37:14+00:00
- Config: `baselines\post_hackathon\hw_20261225\surface_feedforward`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.054 | 0.04917–0.05928 | 0.054 | 0.1177 | 2000/2000 | 108 | 2000 | fixed / out-of-sample |
| 1 | memory_x | 0.051 | 0.0463–0.05615 | 0.051 | 0.1046 | 2000/2000 | 102 | 2000 | fixed / out-of-sample |
| 9 | memory_z | 0.353 | 0.3424–0.3638 | 0.06359 | 0.2011 | 2000/2000 | 706 | 2000 | fixed / out-of-sample |
| 9 | memory_x | 0.348 | 0.3374–0.3587 | 0.06196 | 0.1982 | 2000/2000 | 696 | 2000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.06331 | 0.003872 | 1.028 |  |
| memory_z | 2 | 0.06477 | 0.004003 | 1.025 |  |
