# Rounds Sweep: redecode_pymatching

- Code: `6ed16da` on `december-hardware-results`, recorded 2026-12-25T00:37:14+00:00
- Config: `baselines\post_hackathon\hw_20261225\surface_merged`
- Rounds: [1, 9]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0.03 | 0.02641–0.03406 | 0.03 | 0.08213 | 2000/2000 | 60 | 2000 | fixed / out-of-sample |
| 1 | memory_x | 0.0225 | 0.01941–0.02606 | 0.0225 | 0.08181 | 2000/2000 | 45 | 2000 | fixed / out-of-sample |
| 9 | memory_z | 0.2865 | 0.2765–0.2967 | 0.04511 | 0.1673 | 2000/2000 | 573 | 2000 | fixed / out-of-sample |
| 9 | memory_x | 0.312 | 0.3017–0.3225 | 0.05149 | 0.1715 | 2000/2000 | 624 | 2000 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 2 | 0.05499 | 0.00309 | 1.073 |  |
| memory_z | 2 | 0.04696 | 0.002721 | 1.037 |  |
