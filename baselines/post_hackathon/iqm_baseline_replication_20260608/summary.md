# Rounds Sweep: sweep_d3_best_iqm

- Rounds: [1, 3, 5, 7]
- Results CSV: `sweep_results.csv`
- Results JSON: `sweep_results.json`
- Plot: `ler_vs_rounds.png`
- Detector-rate plot: `detector_rate_vs_rounds.png`

## Results

| Rounds | Basis | LER | Uncertainty | Per-round LER | Mean detector rate | Kept fraction | Failures | Shots |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | memory_z | 0.0585 | 0.0052477495176503994 | None | 0.15300000000000002 | 1.0 | 117 | 2000 |
| 1 | memory_x | 0.061 | 0.005351588549206675 | None | 0.1276875 | 1.0 | 122 | 2000 |
| 3 | memory_z | 0.494 | 0.01117953487404552 |  | 0.385 | 1.0 | 988 | 2000 |
| 3 | memory_x | 0.494 | 0.01117953487404552 |  | 0.3868125 | 1.0 | 988 | 2000 |
| 5 | memory_z | 0.497 | 0.011180138639569724 |  | 0.42977499999999996 | 1.0 | 994 | 2000 |
| 5 | memory_x | 0.4785 | 0.011169998880931009 |  | 0.430525 | 1.0 | 957 | 2000 |
| 7 | memory_z | 0.486 | 0.011175956334918278 |  | 0.4513660714285714 | 1.0 | 972 | 2000 |
| 7 | memory_x | 0.4935 | 0.01117939510885987 |  | 0.4519464285714285 | 1.0 | 987 | 2000 |

Per-round values of saturated rows were removed on 2026-12-24 (ERRATA E7); measured counts are unchanged.
