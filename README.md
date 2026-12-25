# QEC Pipeline

Surface-code memory experiments on IQM superconducting hardware: Stim circuits, a calibration-informed simulator, IQM execution, and matching decoders.

> **Hackathon vs. later work.** This project started as team *gate_crushers*' entry to the IQM QEC challenge at
> **Junction Quantum Hack 2026** (5–7 June 2026). The submission is frozen and is **not** what `main` contains today.
>
> | | Where |
> | --- | --- |
> | Hackathon submission (frozen) | tag `junction-quantum-hackathon-final-2026` and its [release](https://github.com/kazulak/JunctionHackathon/releases/tag/junction-quantum-hackathon-final-2026) (code + submitted zip and slides) |
> | Post-hackathon development | `main` (from 2026-06-08 onward) |
> | **Final report** (short) | [docs/FINAL_REPORT.md](docs/FINAL_REPORT.md) |
> | Results page | <https://kazulak.github.io/JunctionHackathon/> |
> | Timeline and verification | [PROVENANCE.md](PROVENANCE.md) |
> | Known issues in submitted and archived numbers | [ERRATA.md](ERRATA.md) |

Built on the challenge baseline provided by the organizers (see [NOTICE](NOTICE)). MIT licensed ([LICENSE](LICENSE)).

## Results: d = 3 surface-code memory on IQM Emerald

The [results page](https://kazulak.github.io/JunctionHackathon/) is built from `site/`; every number on it is read from
`site/data/`, which `scripts/build_site_data.py` generates from the archives in `baselines/` (a test fails if they disagree).

Logical error rate (LER) after r rounds, 2000 shots per point, calibrated MWPM decoder:

| Rounds | Hackathon (2026-06-07) memory_z / memory_x | Now (2026-10-04) memory_z | Now memory_x |
| ---: | ---: | ---: | ---: |
| 1 | 0.049 / 0.055 | 0.036 | 0.040 |
| 3 | 0.487 / 0.493 | 0.089 | 0.112 |
| 5 | 0.484 / 0.497 | 0.154 | 0.163 |
| 7 | 0.472 / 0.483 | 0.189 | 0.229 |
| Error per round | saturated (random output) | **0.033 ± 0.002** | **0.040 ± 0.002** |

In June the logical qubit was lost from round 2 onward. The cause was the circuit, not the decoder: readouts were not
multiplexed and each Qiskit `reset` added another measurement, so one round took 7.6 µs while the data qubits idled
without dynamical decoupling. The current design uses no mid-circuit reset (Gehér et al., arXiv:2408.00758),
grouped readout and IQM's native dynamical decoupling, which gives a 1.3 µs round. Details:
[docs/HARDWARE_RUNBOOK.md](docs/HARDWARE_RUNBOOK.md), data: [`baselines/post_hackathon/hw_d3_noreset_dd_20261004`](baselines/post_hackathon/hw_d3_noreset_dd_20261004/).

**Side by side on 2026-10-12** (same qubits, same calibration, jobs two minutes apart; [`hw_20261012`](baselines/post_hackathon/hw_20261012/)):

| | Error per round memory_z | memory_x | LER at r = 5 (Z / X) |
| --- | ---: | ---: | ---: |
| June design (Qiskit reset, ungrouped readout, no DD) | saturated | saturated | 0.51 / 0.49 |
| Current design without DD | 0.078 ± 0.005 | 0.050 ± 0.003 | 0.27 / 0.21 |
| **Current design** | **0.049 ± 0.002** | **0.038 ± 0.002** | 0.20 / 0.15 |
| Current design, correlated matching | 0.040 ± 0.002 | 0.034 ± 0.002 | |

The current design stays below random out to 13 rounds (LER 0.38 / 0.33).

**December 2026** ([`hw_20261225`](baselines/post_hackathon/hw_20261225/), predictions pushed first):

- Reading the last ancillas together with the data qubits halves the LER after one round (0.054 → 0.026, 6σ). At 9 rounds the gain is too small to see.
- Feed-forward reset is worse than no reset (LER at 9 rounds 0.35 vs 0.30, 5σ).
- A **repetition code** on 17 qubits gets better with distance: 0.55 % → 0.03 % bit-flip error per round from distance 3 to 9,
  and nearly the same for phase flips. That is about 14–18 times lower; the simulator predicted about 200 times. It corrects one
  error type only, so it is not a full quantum memory.
- **Why less than predicted:** errors on the chip persist for 10 rounds or more, which the simulator leaves out. Allowing
  qubits to go bad for several rounds brings the prediction down to about 36 times. The rest, and the physical cause, are open.
- **A decoder that uses this** (`scripts/decode_with_memory.py`) lowers the logical error of the same shots by 20 % at
  distance 5 (3.9σ) and 23 % at distance 7 (2.1σ). On fresh shots from another chain, with the criteria fixed in
  advance, it was 13 % (4.6σ) and 21 % (3.2σ) ([results](baselines/post_hackathon/hw_20261225_fresh/README.md)).

## Setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt   # tests + lint
```

IQM credentials are read from `.env` (`IQM_TOKEN`) or the environment. Never commit `.env`.

## Run

```bash
python main.py configs/demo_stim_no_noise.yaml                                    # smoke test, LER 0
python scripts/sweep_rounds.py configs/hw_d3_noreset_dd_sim.yaml --rounds 1 7 4   # simulator twin of the hardware run
```

Hardware (read the runbook first; the preflight and Pulla report are free):

```bash
python scripts/fetch_calibration.py
python scripts/sweep_rounds.py configs/hw_d3_noreset_dd_iqm.yaml --rounds 1 7 4 --preflight
python scripts/sweep_rounds.py configs/hw_d3_noreset_dd_iqm.yaml --rounds 1 7 4
python scripts/repetition_distances.py baselines/post_hackathon/hw_20261225/repetition_d9 --output results/distances   # free
```

All configs: [configs/README.md](configs/README.md). How the pipeline works and how to extend it: [docs/PIPELINE.md](docs/PIPELINE.md).

## Layout

```text
main.py          run one config
configs/         experiment YAMLs; IQM calibration dumps in configs/calibration/
qec_pipeline/    pipeline implementation
scripts/         sweeps, hardware tools, analysis, archiving
tests/           regression tests (python -m pytest -n auto)
docs/            final report, pipeline, simulator noise model, hardware runbook
baselines/       archived result summaries, split hackathon / post-hackathon
results/         generated outputs (ignored)
```

## Further results

[baselines/README.md](baselines/README.md) indexes every archived run with its date and provenance. Highlights:

- **Simulator.** The calibration-informed model predicted 0.039 (memory_z) / 0.059 (memory_x) error per round
  before the October hardware run ([`hw_d3_noreset_dd_prediction_20261004`](baselines/post_hackathon/hw_d3_noreset_dd_prediction_20261004/)).
- **Decoders.** On the simulator, choosing correlated matching by k-fold cross-validation lowers the error per round
  by 5–10 %; Google's p_ij decoder needs more than 2000 shots per circuit to help on hardware.
- **Postselection** keeps only 25–60 % of shots. It is a diagnostic, not a logical-memory result.
- **Hackathon simulator numbers** contain an idle-noise bug that overstates LER for r ≥ 3 ([ERRATA E1](ERRATA.md)).
