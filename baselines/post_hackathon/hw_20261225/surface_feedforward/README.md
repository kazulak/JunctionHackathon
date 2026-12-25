# IQM Emerald 2026-12-25: surface code, feedforward

- Provenance: **Post-hackathon development (not part of the submission)**
- Archived: 2026-12-25 00:37:11Z
- Source sweep: `results\hw_d3_noreset_dd_iqm__feedforward_rounds_sweep\20261225T002941_316625Z`
- Code that produced the sweep: `b5e1210`

## Results

| Rounds | Basis | LER | 68% Wilson interval | Kept/Original | Detector rate | Candidate |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | memory_x | 0.051 | 0.0463–0.05615 | 2000/2000 | 0.104625 |  |
| 1 | memory_z | 0.054 | 0.04917–0.05928 | 2000/2000 | 0.117688 |  |
| 9 | memory_x | 0.343 | 0.3325–0.3537 | 2000/2000 | 0.198236 |  |
| 9 | memory_z | 0.358 | 0.3474–0.3688 | 2000/2000 | 0.201104 |  |

## Hardware Metadata

- Jobs: 01a2aa9a-c09d-7355-852f-9cada63acd92 (submitted 2026-12-25T00:29:58+00:00 UTC)
- QPU: M216_F0W102525_H03_F08
- Max transpiled depth: 89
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
