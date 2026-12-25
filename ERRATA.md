# Errata

Issues found in an audit in October 2026, after the hackathon. They affect numbers in the frozen submission (tag `junction-quantum-hackathon-final-2026`) and in archived baselines.

The tag and the release are intentionally **not** changed. Corrections are made on `main` only; each entry says where it is fixed.

## E1. Calibrated simulator: idle noise grows with the square of the round count (critical)

`noise.model: iqm_calibration` spreads each qubit's per-round idle error over the TICKs of one round using `idle_tick_fraction = rounds / num_ticks`. `num_ticks` came from a helper that skips TICKs inside Stim `REPEAT` blocks, while idle noise is applied at every TICK of the flattened circuit. For r ≥ 3 each round therefore received r times its idle error, so total idle noise grew ~r² instead of ~r.

Effect, d=3 memory-Z, same config, 20 000 shots:

| | r=1 | r=3 | r=5 | r=7 |
| --- | ---: | ---: | ---: | ---: |
| Buggy: LER / error per round | 0.027 / 0.027 | 0.179 / 0.069 | 0.370 / 0.118 | 0.469 / 0.163 |
| Fixed: LER / error per round | 0.027 / 0.027 | 0.081 / 0.029 | 0.134 / 0.030 | 0.178 / 0.031 |

Consequences:

- The "simulator degrades gradually and saturates" curves in the submission and in `baselines/` are an artefact. With the fix the simulator is stationary (~3% per round).
- The real gap between hardware (≈0.49 at r=3) and the model is therefore much larger than reported, so the hardware failure is not "missing physics in the noise model" (see E5).
- Detector error models used to decode hardware data carried the same bug.

Status: **fixed on `main`** (audit phase 3, regression tests in `CalibratedNoiseScalingTests`). Corrected re-runs gave d3 error per round ≈0.028 (memory-Z) / ≈0.034 (memory-X), constant in r, and routed d5 ≈0.047–0.050 (folders `surface_d{3,5}_sim_idlefix_20261004`, superseded by the fitted-noise runs and removed on 2026-10-06; in git history at `f3c0b3d`).

## E2. The "calibrated" simulator was hand-tuned towards low LER

The best simulator configs used `qnd_scale: 0.0` and `idle_scale: 0.5`. These were chosen by `scripts/search_calibrated_sim.py`, which keeps the variant with the **lowest** LER, not the variant that best matches hardware. With the unscaled calibration values, r=1 LER is 0.17, far above hardware (0.05–0.06), mainly because `1 − qndness` (which already includes readout error) was added as an extra readout flip.

Other approximations: randomized-benchmarking infidelity was used directly as the depolarizing probability (under-counts by 1.5× for one-qubit and 1.25× for two-qubit gates); readout error is the maximum of several fields; reset error is not available in the calibration dump and is always 0; the round time is assumed to be 1 µs.

The simulator should be described as *calibration-informed*, not *calibrated*.

Status: **fixed on `main`** (audit phase 5). The model now converts RB infidelity to Pauli probabilities, uses the mean readout assignment error, models idle noise as Pauli-twirled T1/T2, applies QND only to qubits reused without reset, and its scales are fitted to r=1 hardware data rather than chosen for low LER (`two_qubit_scale: 2.0`; see `baselines/post_hackathon/noise_fit_targets_r1` and `docs/CALIBRATED_SIMULATION.md`). The fit is still poor in absolute terms, so the model remains approximate.

## E3. Decoder candidate selection was in-sample

`pymatching_auto` defaulted to `candidate_selection_mode: current_batch`: it evaluates many decoder variants and reports the best one **on the same shots**. This is optimistic (winner's curse). Measured over 30 independent batches of 2000 shots with the 83-candidate configuration:

| | Apparent gain vs plain MWPM | Out-of-sample gain (k-fold) |
| --- | ---: | ---: |
| r=3 | −0.0058 ± 0.0008 | −0.0018 ± 0.0011 |
| r=5 | −0.0103 ± 0.0014 | −0.0016 ± 0.0019 (not significant) |

This affects the submission's surface-code tables (best of ~11 candidates), the repetition-code tables (best of 7), and the post-hackathon `decoder_improvements` / `best_combined` baselines. Holdout and k-fold also broke ties using the evaluation LER (a small test-set leak, ~0.0003).

Status: **fixed on `main`** (audit phase 4): `pymatching_auto` defaults to k-fold selection, in-sample selection is flagged `selection_is_in_sample`, ties are broken by candidate order, and the baseline configs use plain calibrated MWPM. On the corrected simulator, k-fold selection still gives a genuine gain for memory_x (0.035 → 0.030 per round on the idle-fixed model; with the fitted model 0.092 → 0.083, `baselines/post_hackathon/decoder_and_postselection_fitted_noise_20261004`).

## E4. Repetition-code per-round LER on IQM Garnet is not supported by the data

The submission reports a d=3 repetition-code memory on Garnet with "per-round LER 0.000331 ± 0.000018" at r=50. The total LER is not monotonic in the number of rounds (0.033 at r=26, 0.0146 at r=42, 0.0163 at r=50), which a memory experiment cannot do, and hardware at r=1 (0.0026) beats the simulator (0.0096). A per-round error derived from such a curve is not meaningful.

A likely explanation (not verified on the Garnet data) is the same mid-circuit problem as E5: if mid-circuit records carry little information, the decoder relies mostly on the final readout and the LER stays roughly flat.

## E5. Surface-code hardware runs: data qubits are randomized by mid-circuit measure/reset

From the raw IQM Emerald data of the two post-hackathon sweeps (the hackathon sweep shows the same LER saturation; its raw data was not kept):

| | r=1 | r ≥ 3 |
| --- | ---: | ---: |
| Raw (uncorrected) logical flip, both bases | 0.12–0.14 | 0.48–0.52 |
| Z-type ancilla P(1) (should stay near 0 in memory-Z) | 0.14 | 0.40 in round 2, ~0.48 after |

r=1 circuits contain no mid-circuit operations; r ≥ 2 circuits contain mid-circuit measurements and `reset`s. Once those appear, the data qubits themselves are scrambled in both bases. No decoder, prior tuning, or postselection can recover this, so decoder-side "improvements" on these hardware runs are not meaningful. The submission's reading ("repeated reset/readout behaviour, timing, leakage, crosstalk") points in the right direction but understated how abrupt the failure is.

**Leading explanation (Oct 2026, from IQM's own compiler, no credits used).** Compiling the June circuits with IQM Pulla against the live Emerald calibration shows that each syndrome round took 7.6 µs instead of ~1.3 µs. Two things caused this. First, the converter emitted `measure, reset` per ancilla, which stops IQM from multiplexing the readouts. Second, every Qiskit `reset` is an extra measurement plus a feedback pulse. Meanwhile the data qubits idled without dynamical decoupling (Ramsey T2 ≈ 15 µs). The pipeline now groups readouts, encodes reset strategies faithfully (default for hardware: no reset, Gehér et al. arXiv:2408.00758), and enables IQM's native DD. See `docs/HARDWARE_RUNBOOK.md`. **Confirmed on hardware (2026-10-04):** with the corrected design and passive reset between shots, IQM Emerald gives r = 3 LER 0.089 (memory_z) / 0.112 (memory_x) and ε = 0.033 / 0.040 per round. The pre-registered prediction was 0.039 / 0.059: close for memory_z, clearly too pessimistic for memory_x (`baselines/post_hackathon/hw_d3_noreset_dd_20261004`). IQM's active reset between shots was found to leave qubits excited and is not used (`hw_controls_reset_dd_20261004`).

Status: **resolved** (2026-10-04). Offline diagnostics (audit phase 7): `scripts/diagnose_hardware_rounds.py` reproduces these numbers (`baselines/post_hackathon/midcircuit_diagnosis_20261004`). The probe experiment prepared at the time was not needed and was removed on 2026-10-06; the fix above was confirmed directly on hardware.

## E6. Statistics and reporting

- Postselected results were labelled by a target quantile ("postselect25") but kept 25–56% of shots, varying with r. They were reported as LER 0.000 ± 0 at r=1, and per-round fits were applied to them.
- Binomial standard errors are 0 when no failures are observed; a Wilson interval should be used.
- The per-round fit was an unweighted least-squares fit of log(1 − 2·LER) without an uncertainty.
- The IQM `dynamical_decoupling` option failed silently: the post-hackathon "combined" hardware run requested it, but it was never applied.

Status: postselection labelling, Wilson intervals, and the per-round fit (binomial maximum likelihood with uncertainty; postselected rows excluded) are **fixed on `main`** (audit phase 4). Dynamical decoupling: **fixed on `main`**: `backend.options.dynamical_decoupling: true` now enables IQM's native DD (since 2026-10-04), and a misspelled option is an error instead of being ignored (since 2026-12-24). The hardware path also records per-shot memory (shot order), the IQM calibration-set ID, the calibration-file age, and the physical qubits actually sent to the QPU, and refuses to submit if a native patch would run on other qubits. Sweeps pin one qubit layout for all round values.

## E7. Per-round numbers for saturated runs, and an unfair DD comparison (post-hackathon)

Found in a review on 2026-12-24. Both affect post-hackathon analysis only; no measured count changed.

- **Saturated rows had a per-round error.** The conversion from total LER to error per round diverges at LER 0.5. The archived June-design run listed, for example, 0.49 ± 40 693 per round, and its fit gave 0.27 with the amplitude stuck at its bound. Rows within 2σ of 0.5 now have no per-round value, and such runs have no fit.
- **DD on and off were fitted over different rounds** (r = 1–13 vs r = 1, 5, 9). This gave "+58% memory_z, +31% memory_x" and the conclusion that DD helps mostly memory_z. On the shared rounds the increases are 62 ± 15% and 52 ± 15%: DD clearly helps both, and the data do not show which it helps more.

Status: **fixed on `main`**. `scripts/compare_sweeps.py --common-rounds` compares sweeps on shared rounds only.

## E8. Noise model of the no-reset design: QND error and idle errors (post-hackathon)

Found on 2026-12-24 by fitting the model to the raw October shots. Affects the simulator predictions for `configs/hw_d3_noreset_dd_*.yaml` and the priors used to decode those runs, not any measured count.

- **QND error was overstated.** It used the worse of the two prepared states and also contained the readout error, which the model applies separately. The shots show almost no such error.
- **Idle errors were modelled as mostly dephasing.** That made memory_x too pessimistic and memory_z too optimistic, and a `two_qubit_scale` of 1.5 partly hid it.
- **"Uniform" decoder candidates were not uniform.** `uniform_p` in `pymatching_auto` and the noise sweep left readout flips and idle channels at their calibrated values.

With the corrections, the average deviation between predicted and measured LER on the 2026-10-12 run is 0.013 (memory_z) and 0.031 (memory_x), before 0.062 and 0.053 for the T1/T2 idle model with unscaled calibration values. memory_x of that run is still predicted too high.

Status: **fixed on `main`**. The archived predictions and decoded results keep the model that was in use when they were made.

## E9. Final readout used the wrong calibration values (post-hackathon)

Found on 2026-12-25. Affects simulator predictions and decoder priors, not any measured count.

- **Final readouts were modelled with `measure_fidelity` errors.** IQM's compiler uses the ordinary `measure` operation for every readout of our circuits, which has a higher error (mean 1.4 % instead of 0.9 % on the repetition-code chain).
- **Effect:** the predicted memory_z LER of the merged-readout surface code rises from 0.026 to 0.037 at r = 1 (hardware 0.030) and from 0.254 to 0.261 at r = 9 (hardware 0.283). The good agreement at r = 1 was therefore partly luck; another error in the model probably cancelled this one.

Status: **fixed on `main`**. `noise.options.terminal_readout: measure_fidelity` restores the old behaviour. Archived predictions keep the model that was in use when they were made.
