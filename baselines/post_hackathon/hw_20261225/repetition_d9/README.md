# IQM Emerald 2026-12-25: distance-9 repetition code

- Provenance: **Post-hackathon development (not part of the submission)**
- Archived: 2026-12-25 00:41:05Z
- Source sweep: `results\hw_repetition_d9_iqm__shots=1500_rounds_sweep\20261225T003553_981445Z`
- Code that produced the sweep: `6ed16da` (uncommitted changes)

## Results

| Rounds | Basis | LER | 68% Wilson interval | Kept/Original | Detector rate | Candidate |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | memory_x | 0 | 0–0.0006662 | 1500/1500 | 0.0452083 |  |
| 1 | memory_z | 0 | 0–0.0006662 | 1500/1500 | 0.0477083 |  |
| 9 | memory_x | 0 | 0–0.0006662 | 1500/1500 | 0.07165 |  |
| 9 | memory_z | 0.00133333 | 0.0006668–0.002664 | 1500/1500 | 0.0721167 |  |
| 17 | memory_x | 0.006 | 0.004309–0.008349 | 1500/1500 | 0.0820741 |  |
| 17 | memory_z | 0.00533333 | 0.003754–0.007572 | 1500/1500 | 0.0824028 |  |

## Hardware Metadata

- Jobs: 01a2aaa0-808f-75a9-b27d-aabdc5229b35 (submitted 2026-12-25T00:36:15+00:00 UTC)
- QPU: M216_F0W102525_H03_F08
- Max transpiled depth: 85
- Max transpiled two-qubit gates: 272
- Max SWAP count: 0
- Dynamical decoupling requested: True
- Active reset cycles between shots: none (passive reset)

Detailed per-basis rows are in `hardware_metadata.csv`.

## Files

- `sweep_results.csv`
- `sweep_results.json`
- `summary.md`
- `ler_vs_rounds.png`
- `detector_rate_vs_rounds.png`
- `raw_shots.npz`
- `hardware_metadata.csv`
- `README.md`
