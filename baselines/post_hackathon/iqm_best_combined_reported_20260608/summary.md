# Rounds Sweep: sweep_d3_best_combined_iqm

- Rounds: [1, 3, 5, 7]
- Results CSV: `sweep_results.csv`
- Results JSON: `sweep_results.json`
- Plot: `ler_vs_rounds.png`
- Detector-rate plot: `detector_rate_vs_rounds.png`

## Results

| Rounds | Basis | LER | Uncertainty | Per-round LER | Mean detector rate | Kept fraction | Failures | Shots |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | memory_z | 0.0 | 0.0 | None | 0.15262499999999998 | 0.418 | 0 | 836 |
| 1 | memory_x | 0.0 | 0.0 | None | 0.121625 | 0.485 | 0 | 970 |
| 3 | memory_z | 0.5013440860215054 | 0.018330823145581297 |  | 0.3869583333333333 | 0.372 | 373 | 744 |
| 3 | memory_x | 0.46799431009957326 | 0.01881918287590191 |  | 0.39200000000000007 | 0.3515 | 329 | 703 |
| 5 | memory_z | 0.45694200351493847 | 0.02088322242381723 | 0.19381298628039878 | 0.4298 | 0.2845 | 260 | 569 |
| 5 | memory_x | 0.4807162534435262 | 0.018542934213723314 |  | 0.440125 | 0.363 | 349 | 726 |
| 7 | memory_z | 0.43661971830985913 | 0.019620138319807676 | 0.12775841869477222 | 0.45163392857142864 | 0.3195 | 279 | 639 |
| 7 | memory_x | 0.43283582089552236 | 0.020177034588481503 | 0.12466200142235984 | 0.4531071428571429 | 0.3015 | 261 | 603 |

Per-round values of saturated rows were removed on 2026-12-24 (ERRATA E7); measured counts are unchanged.
