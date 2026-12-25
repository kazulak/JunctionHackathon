# Hardware runbook: d3 surface-code memory on IQM Emerald

How to run the pipeline on real hardware with a small credit budget (IQM Resonance Starter: 30 credits, about 30 QPU seconds per month).

## What was wrong in June, and what changed

The June hardware runs lost all logical information from round 2 onward (ERRATA E5). Compiling the June circuits with IQM's own pulse compiler (`scripts/pulla_schedule_report.py`, no credits) against the live Emerald calibration showed why:

| | Extra time per syndrome round |
| --- | ---: |
| June circuits: `measure, reset, measure, reset, ...` per ancilla | 7.6 µs |
| Readouts grouped into one multiplexed block, Qiskit `reset` | 5.8 µs |
| Grouped + feed-forward conditional X (`code.mid_circuit_reset: feedforward`) | 1.75 µs |
| Grouped + no reset (`code.mid_circuit_reset: none`) | **1.3 µs** |

- IQM only multiplexes measurements that are adjacent with nothing in between on the same qubits. The June converter interleaved `reset` after every measurement, so the readouts ran one after another.
- On IQM a Qiskit `reset` is a second measurement plus a feedback pulse (`reset_conditional`).
- During those 7.6 µs the data qubits idled without dynamical decoupling. Ramsey T2 is ~15 µs median, so they decohered.
- Between shots IQM waited ~400 µs for qubits to relax, which made each shot ~0.4 ms of paid QPU time.

The pipeline now:

1. Encodes the reset strategy in the Stim circuit. With no reset (or feed-forward), detectors compare ancilla outcomes two rounds apart and readout errors form two-round edges (Gehér et al., arXiv:2408.00758). The decoder model is correct for each strategy.
2. Groups every measurement layer between barriers, so IQM reads them out in one ~1 µs window.
3. Uses IQM's native dynamical decoupling (`dynamical_decoupling: true`), as Google did for data qubits during readout (arXiv:2207.06431).
4. Keeps IQM's passive reset between shots. Active reset (`active_reset_cycles`) is ~25× cheaper per shot, but on 2026-10-04 it left ~10–20% initialization error, so it is **off** (`baselines/post_hackathon/hw_controls_reset_dd_20261004`).
5. Uses today's calibration (`scripts/fetch_calibration.py`) and refuses to submit if the QPU has been recalibrated since, plus per-shot memory, recorded physical qubits, and a layout guard.

## Before spending credits (all free)

```bash
python scripts/fetch_calibration.py                              # current calibration -> configs/calibration/
python scripts/sweep_rounds.py configs/hw_d3_noreset_dd_iqm.yaml --rounds 1 3 2 --preflight
python scripts/pulla_schedule_report.py configs/hw_d3_noreset_dd_iqm.yaml --rounds 1 3 5 7 \
    --dd --shots 2000                                            # schedule length per shot
python scripts/sweep_rounds.py configs/hw_d3_noreset_dd_sim.yaml --rounds 1 9 5   # simulator twin
```

If the calibration file changes, update `calibration_file` in both `hw_d3_noreset_dd_*` configs and rerun the preflight. Patch selection on a new calibration:

```bash
python scripts/select_patch.py configs/hw_d3_noreset_dd_iqm.yaml --calibration configs/calibration/<file>.json
```

The October 2026 calibration still ranks the June patch (QB13–QB45) best among the native d=3 patches (15 distinct qubit sets with 4 orientations each; 5 sets remain after the config's `exclude_qubits`).

## Prediction (archived before any new hardware run)

`baselines/post_hackathon/hw_d3_noreset_dd_prediction_20261004` (simulator twin, 20k shots):

| Rounds | memory_z LER | memory_x LER |
| ---: | ---: | ---: |
| 1 | 0.015 | 0.027 |
| 3 | 0.082 | 0.127 |
| 5 | 0.148 | 0.214 |
| 9 | 0.246 | 0.329 |
| Error per round | 0.039 | 0.059 |

June hardware gave 0.49 at r = 3.

## What happened on 2026-10-04 (5 jobs, ~12.3 s of QPU execution in total)

| Job | What | Outcome |
| --- | --- | --- |
| Pilot | r = 1, 3, both bases, active reset + DD | Failed at r = 1 (LER 0.29): active reset leaves qubits excited |
| Controls A/B/C | r = 1, memory_z: active/passive × DD on/off | Passive reset fixes it: LER 0.027; DD neutral at r = 1 |
| **Main sweep** | r = 1, 3, 5, 7, both bases, passive reset + DD, 2000 shots | **ε = 0.033 (Z), 0.040 (X) per round**; r = 3 LER 0.089 / 0.112 vs 0.49 in June |

Archives: `hw_pilot_noreset_dd_activereset_20261004`, `hw_controls_reset_dd_20261004`, `hw_d3_noreset_dd_20261004`.

## What happened on 2026-10-12 (3 jobs, 16.1 s of QPU execution)

Fresh calibration (readout on the patch worse than on 2026-10-04), predictions pushed before submission.

| Job | What | Outcome |
| --- | --- | --- |
| A | current design, r = 1–13, 1000 shots | **ε = 0.049 (Z), 0.038 (X)**; no saturation to r = 13 |
| B | A with DD off, r = 1, 5, 9 | ε = 0.078 (Z), 0.050 (X): DD removes about a third of the error in both bases (the model predicted memory_x only) |
| C | June design on the same qubits, r = 1, 3, 5, 500 shots | LER 0.45–0.51 from r = 3: the June failure, reproduced side by side |

Archive: `baselines/post_hackathon/hw_20261012` (prediction: `hw_20261012_prediction`).

## Cost model (measured)

- Each job carries **~0.6–0.8 s of fixed QPU execution** and ~3 s end to end.
- With passive reset each shot costs ~0.41 ms of schedule (≈0.5 ms measured), so 16 000 shots ≈ 8 s of execution.
- **Long circuits can cost more than the schedule shows.** On 2026-10-12 the r = 1–13 sweep (14 circuits, up to 113 measurements each) cost 0.80 ms per shot, nearly twice the Pulla estimate. Budget ~1 ms per shot for circuits beyond ~7 rounds.
- Compare designs inside one job with `sweep_rounds.py --variant NAME:KEY=VALUE`: no drift between them and one job overhead.
- Prefer few large jobs. One sweep job (all rounds × both bases) is much cheaper than many small ones.
- Check the exact credits charged in the Resonance dashboard (Jobs).

## Suggested next experiments

| Experiment | Command | Shots | ~QPU s | Question |
| --- | --- | --- | ---: | --- |
| Does DD help one basis more? | DD on and off at r = 1, 5, 9 (two jobs: DD is a job-wide setting) | 12 × 4000 | 25–40 | On 2026-10-12 the Z/X difference was 1.7σ; this would give about 3σ if it is real |
| Do ancilla resets shorten the memory of errors? | repetition code, r = 17, `--variant none:code.mid_circuit_reset=none --variant feedforward:code.mid_circuit_reset=feedforward`, then `scripts/analyze_error_memory.py` | 4 × 3000 | 5–12 | Errors persist for 10+ rounds and limit the gain from distance (2026-12-25). Reset clears an ancilla left in 1, but not leakage |

Answered on 2026-12-25 (`baselines/post_hackathon/hw_20261225/`): one merged final readout halves the LER at r = 1 and is
now the default in the hardware configs; feed-forward reset is worse than no reset.

Always run `--preflight` (free) first, and `scripts/fetch_calibration.py` after IQM recalibrates.

## If a run is interrupted (free)

A submitted job is paid for even if the connection drops, so do not resubmit it. The job ID is printed and saved
in `submission.json` on submission, and the raw shots are saved before decoding. To finish the run:

```bash
python scripts/recover_iqm_job.py results/<sweep>/<ts>
```

## After each run (free)

```bash
python scripts/diagnose_hardware_rounds.py results/<sweep>/<ts> --output results/<sweep>/<ts>/diagnosis
python scripts/redecode_sweep.py results/<sweep>/<ts> --decoder pymatching --option enable_correlations=true
python scripts/redecode_sweep.py results/<sweep>/<ts> --decoder pymatching_pij      # Google's p_ij decoder
python scripts/archive_baseline.py results/<sweep>/<ts> --output-root baselines/post_hackathon \
    --name <name> --provenance post_hackathon --title "<title>"
python scripts/fit_noise_to_hardware.py export-targets --config configs/hw_d3_noreset_dd_sim.yaml \
    --run results/<sweep>/<ts>/runs/<..._rounds_1>/<ts> --output baselines/post_hackathon/<name>/targets_r1.json
```

- Correlated matching lowered the October error per round from 0.0331 to 0.0315 (memory_z) and from 0.0404 to 0.0364 (memory_x), as the simulator's k-fold study predicted.
- `pymatching_pij` re-estimates every matching-graph edge probability from the hardware detection events, cross-fitted on odd/even shots (Google, Nature 595 and 614). At 2000 shots per circuit it was slightly worse than calibrated matching; it needs more shots per circuit.
- Report the error per round from the summary's per-round fit (binomial maximum likelihood with free amplitude), with its 1σ.

## Known limits

- The noise model is still approximate: no leakage, crosstalk, or measurement-induced dephasing.
- Its settings come from the October shots at all rounds (`baselines/post_hackathon/noise_fit_shots_20261225/`). It still predicts r = 1 too low, the 2026-10-12 memory_x run too high, and the harm of switching DD off too large.
- A d=5 patch needs routing on Emerald and is above threshold in simulation, so it is not worth credits yet.
