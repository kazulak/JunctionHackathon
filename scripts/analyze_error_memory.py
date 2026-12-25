"""Do errors persist over many rounds, and does that explain the repetition code's error against distance?

    python scripts/analyze_error_memory.py --repetition baselines/post_hackathon/hw_20261225/repetition_d9 \\
        --compare baselines/post_hackathon/hw_20261225/surface_separate --output <folder>

1. Every archive: covariance of a check's detections three or more rounds apart. It is 0 for errors that are
   independent of each other and of the qubits' state, as in the simulator.
2. Repetition code: models with and without temporary bad states (`analysis/error_memory.py`), fitted to
   every other shot and scored on the rest.
3. Whole chain: logical error against distance simulated from those fits. The fits see ancilla records and
   the parities of neighbouring data qubits, never a logical outcome or a decoder result.

About 5 minutes with 6 workers. No hardware access.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _threads in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_threads, "1")  # the workers provide the parallelism

import matplotlib
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qec_pipeline.analysis.distances import distance_rows, suppression_table
from qec_pipeline.analysis.error_memory import (
    MODELS,
    PairModel,
    chain_rates,
    lag_covariances,
    pair_records,
    simulate_chain,
)
from qec_pipeline.analysis.tables import write_csv
from qec_pipeline.artifacts import load_sweep_runs, write_json

DECODER = {"name": "pymatching", "options": {"enable_correlations": True}}
LAGS = ((1, 1), (2, 2), (3, 5), (6, 9), (10, 14))


def detections(run: dict, measurements: np.ndarray) -> np.ndarray:
    return run["circuit"].compile_m2d_converter().convert(measurements=measurements, separate_observables=True)[0]


def memory_rows(folders: list[Path]) -> list[dict]:
    rows = []
    for folder in folders:
        for run in load_sweep_runs(folder):
            events = detections(run, run["measurements"])
            covariance, error = lag_covariances(run["circuit"], events)
            if np.isnan(covariance):
                continue  # too few rounds
            sampled = run["circuit"].compile_detector_sampler(seed=1).sample(20000)
            row = {"archive": folder.name, "basis": run["basis"], "rounds": run["circuit_info"]["rounds"]}
            row |= {"covariance_e4": 1e4 * covariance, "error_e4": 1e4 * error}
            rows.append(row | {"simulator_e4": 1e4 * lag_covariances(run["circuit"], sampled)[0]})
    return rows


def fit_pair(task: tuple[str, int, list, list]) -> tuple[float, dict[str, float]]:
    """(negative log-likelihood of the unseen shots, fitted probabilities)."""
    name, _pair, seen, unseen = task
    model = PairModel(name)
    x = model.fit(seen)
    return model.loss(x, unseen)[0], model.parameters(x)


def simulated_rows(task: tuple[str, dict, dict, int]) -> dict:
    """Logical error against distance and lag covariances of one simulated circuit."""
    name, rates, run, shots = task
    measurements = simulate_chain(rates, run["circuit_info"]["rounds"], shots, seed=5)
    return summary(name, {**run, "measurements": measurements})


def summary(name: str, run: dict) -> dict:
    events = detections(run, run["measurements"]).astype(float)
    distances = suppression_table(distance_rows([run], DECODER))
    lags = [
        {"separation": separation, "lags": f"{low}-{high}", "covariance_e4": 1e4 * value, "error_e4": 1e4 * error}
        for separation in range(4)
        for low, high in LAGS
        for value, error in [lag_covariances(run["circuit"], events, separation, low, high)]
    ]
    row = {"model": name, "basis": run["basis"], "rounds": run["circuit_info"]["rounds"], "shots": len(events)}
    row |= {"events_mean": events.sum(1).mean(), "events_variance": events.sum(1).var()}
    drop = distances[0]["error_per_round"] / (distances[-1]["error_per_round"] or np.nan)
    return row | {"drop": drop, "distances": distances, "lags": lags}


def calibration_model(task: tuple[dict, int]) -> dict:
    run, shots = task
    return summary("calibration model", {**run, "measurements": run["circuit"].compile_sampler(seed=5).sample(shots)})


def plot(chains: list[dict], path: Path) -> None:
    rows = [row for row in chains if row["basis"] == "memory_z" and row["rounds"] == max(r["rounds"] for r in chains)]
    styles = {"hardware": ("#2a78d6", "o-"), "calibration model": ("#898781", "s:"), "none": ("#eb6834", "^--")}
    styles["both, ancillas scramble"] = ("#1baf7a", "D-.")
    labels = {"none": "refitted, no bad states", "both, ancillas scramble": "refitted, with bad states"}
    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4))
    for row in rows:
        if row["model"] not in styles:
            continue
        color, line = styles[row["model"]]
        style = {"color": color, "label": labels.get(row["model"], row["model"]), "capsize": 3}
        same = [lag for lag in row["lags"] if lag["separation"] == 0]
        left.errorbar(
            [lag["lags"] for lag in same], [lag["covariance_e4"] for lag in same], [lag["error_e4"] for lag in same],
            fmt=line, **style,
        )  # fmt: skip
        table = row["distances"]
        right.errorbar(
            [d["distance"] for d in table], [d["error_per_round"] for d in table], [d["uncertainty"] for d in table],
            fmt=line, **style,
        )  # fmt: skip
    left.set(xlabel="rounds between two detections of one check", ylabel="covariance x 10⁴", title="Memory of errors")
    right.set(xlabel="distance", ylabel="logical error per round", yscale="log", xticks=[3, 5, 7, 9])
    right.set_title(f"Error against distance (memory_z, {rows[0]['rounds']} rounds)")
    for axis in (left, right):
        axis.grid(alpha=0.3)
    right.legend()
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def report(memory: list[dict], scores: dict[str, list[float]], chains: list[dict]) -> list[str]:
    lines = ["# Errors that persist over many rounds", "", "## Detections of one check, three or more rounds apart", ""]
    lines += ["Covariance x 10^4. Independent errors that do not depend on the qubits' state give 0.", ""]
    lines += ["| Archive | Basis | Rounds | Hardware | Simulator |", "| --- | --- | ---: | ---: | ---: |"]
    for row in memory:
        values = f"{row['covariance_e4']:.1f} ± {row['error_e4']:.1f} | {row['simulator_e4']:.1f}"
        lines.append(f"| {row['archive']} | {row['basis']} | {row['rounds']} | {values} |")
    lines += ["", "## Which model describes unseen shots best", ""]
    lines += ["Gain in log-likelihood over the model without bad states, on shots not used for the fit.", ""]
    count = len(next(iter(scores.values())))
    lines.append("| Model | " + " | ".join(f"Pair {k + 1}" for k in range(count)) + " | Total |")
    lines.append("| --- |" + " ---: |" * (count + 1))
    for name, values in scores.items():
        gains = [base - value for base, value in zip(scores["none"], values, strict=True)]
        lines.append(f"| {name} | " + " | ".join(f"{gain:.0f}" for gain in gains) + f" | {sum(gains):.0f} |")
    lines += ["", "## Logical error against distance", ""]
    labels = [f"LER d={row['distance']}" for row in chains[0]["distances"]]
    lines.append(f"| Data | Basis | Rounds | {' | '.join(labels)} | Drop | Detections per shot, mean / variance |")
    lines.append("| --- | --- | ---: |" + " ---: |" * (len(labels) + 2))
    for row in sorted(chains, key=lambda row: (-row["rounds"], row["basis"] != "memory_z")):
        lers = " | ".join(f"{entry['ler']:.4f}" for entry in row["distances"])
        spread = f"{row['events_mean']:.1f} / {row['events_variance']:.1f}"
        lines.append(f"| {row['model']} | {row['basis']} | {row['rounds']} | {lers} | {row['drop']:.0f} | {spread} |")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repetition", type=Path, required=True, help="Run of a no-reset repetition code.")
    parser.add_argument("--compare", type=Path, nargs="*", default=[], help="More archives for part 1, any code.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--shots", type=int, default=40000, help="Simulated shots per circuit in part 3.")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    runs = [run for run in load_sweep_runs(args.repetition) if run["circuit_info"]["rounds"] >= 5]
    distance = int(runs[0]["circuit_info"]["distance"]) if runs else 0
    if not runs or runs[0]["circuit_info"].get("mid_circuit_reset") != "none":
        parser.error("--repetition needs a no-reset repetition code run with at least 5 rounds")
    pairs = range(distance - 2)
    halves = [
        [[pair_records(run["measurements"], distance, pair, slice(k, None, 2)) for run in runs] for k in (0, 1)]
        for pair in pairs
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        tasks = [(name, pair, *halves[pair]) for name in reversed(MODELS) for pair in pairs]
        fits = {(name, pair): fit for (name, pair, *_), fit in zip(tasks, pool.map(fit_pair, tasks), strict=True)}
        scores = {name: [fits[name, pair][0] for pair in pairs] for name in MODELS}
        rates = {name: chain_rates([fits[name, pair][1] for pair in pairs]) for name in MODELS}
        chains = [summary("hardware", run) for run in runs]
        chains += pool.map(calibration_model, [(run, args.shots) for run in runs])
        chains += pool.map(simulated_rows, [(name, rates[name], run, args.shots) for name in MODELS for run in runs])
    memory = memory_rows([args.repetition, *args.compare])

    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "error_memory.csv", memory)
    result = {"repetition": args.repetition.as_posix(), "memory": memory, "chains": chains}
    result["unseen_negative_log_likelihood"] = scores
    result["fitted_probabilities"] = {name: [fits[name, pair][1] for pair in pairs] for name in MODELS}
    write_json(args.output / "error_memory.json", result)
    plot(chains, args.output / "error_memory.png")
    lines = report(memory, scores, chains)
    (args.output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
