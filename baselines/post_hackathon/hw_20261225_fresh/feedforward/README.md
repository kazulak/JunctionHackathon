# Repetition code, 17 rounds, mid-circuit reset: feedforward

- Provenance: **Post-hackathon development (not part of the submission)**
- Archived: 2026-12-25 13:15:05Z
- Source sweep: `results\hw_repetition_d9_iqm__shots=3000__feedforward_rounds_sweep\20261225T131338_115672Z`
- Code that produced the sweep: `c69846e`
- Notes: Job 01a2ad56-11ce-7061-9e2d-ac99008ae7d2. Predictions: ../../repetition_memory_prediction_20261225.

## Results

| Rounds | Basis | LER | 68% Wilson interval | Kept/Original | Detector rate | Candidate |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 17 | memory_x | 0.0153333 | 0.01325–0.01774 | 3000/3000 | 0.113495 |  |
| 17 | memory_z | 0.019 | 0.01666–0.02166 | 3000/3000 | 0.113845 |  |

## Hardware Metadata

- Jobs: 01a2ad56-11ce-7061-9e2d-ac99008ae7d2 (submitted 2026-12-25T13:13:48+00:00 UTC)
- QPU: M216_F0W102525_H03_F08
- Max transpiled depth: 101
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
