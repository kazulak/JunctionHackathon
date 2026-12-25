# Rounds Sweep: hw_repetition_d9_iqm__shots=1500

- Code: `6ed16da` (uncommitted changes) on `december-hardware-results`, recorded 2026-12-25T00:40:53+00:00
- Config: `configs\hw_repetition_d9_iqm.yaml`
- Rounds: [1, 9, 17]
- Results: `sweep_results.csv`, `sweep_results.json`
- Plots: `ler_vs_rounds.png`, `detector_rate_vs_rounds.png`

## Results

LER interval: Wilson score interval (~68%). Per-round LER is blank for postselected and saturated rows (saturated = within 2 sigma of 0.5).

| Rounds | Basis | LER | 68% interval | Per-round LER | Mean detector rate | Kept/original | Failures | Shots | Selection |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | memory_z | 0 | 0–0.0006662 | 0 | 0.04771 | 1500/1500 | 0 | 1500 | fixed / out-of-sample |
| 1 | memory_x | 0 | 0–0.0006662 | 0 | 0.04521 | 1500/1500 | 0 | 1500 | fixed / out-of-sample |
| 9 | memory_z | 0.001333 | 0.0006668–0.002664 | 0.0001483 | 0.07212 | 1500/1500 | 2 | 1500 | fixed / out-of-sample |
| 9 | memory_x | 0 | 0–0.0006662 | 0 | 0.07165 | 1500/1500 | 0 | 1500 | fixed / out-of-sample |
| 17 | memory_z | 0.005333 | 0.003754–0.007572 | 0.0003153 | 0.0824 | 1500/1500 | 8 | 1500 | fixed / out-of-sample |
| 17 | memory_x | 0.006 | 0.004309–0.008349 | 0.0003549 | 0.08207 | 1500/1500 | 9 | 1500 | fixed / out-of-sample |

## Per-round fit

Binomial maximum-likelihood fit of P(r) = (1 - A(1-2e)^r)/2; postselected rows excluded.

| Basis | Fit points | Error per round | 1-sigma | Amplitude A | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| memory_x | 3 | 0.001034 |  | 1.023 |  |
| memory_z | 3 | 0.000503 | 0.0002646 | 1.006 |  |
