# IQM Emerald 2026-12-25: surface code, separate

- Provenance: **Post-hackathon development (not part of the submission)**
- Archived: 2026-12-25 00:37:11Z
- Source sweep: `results\hw_d3_noreset_dd_iqm__separate_rounds_sweep\20261225T002941_308771Z`
- Code that produced the sweep: `b5e1210`

## Results

| Rounds | Basis | LER | 68% Wilson interval | Kept/Original | Detector rate | Candidate |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | memory_x | 0.055 | 0.05012–0.06032 | 2000/2000 | 0.102437 |  |
| 1 | memory_z | 0.0525 | 0.04773–0.05771 | 2000/2000 | 0.12325 |  |
| 9 | memory_x | 0.287 | 0.277–0.2972 | 2000/2000 | 0.173424 |  |
| 9 | memory_z | 0.305 | 0.2948–0.3154 | 2000/2000 | 0.168229 |  |

## Hardware Metadata

- Jobs: 01a2aa9a-c09d-7355-852f-9cada63acd92 (submitted 2026-12-25T00:29:58+00:00 UTC)
- QPU: M216_F0W102525_H03_F08
- Max transpiled depth: 81
- Max transpiled two-qubit gates: 216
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
