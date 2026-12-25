"""Does a decoder that knows errors persist beat ordinary matching on repetition-code shots?

    python scripts/decode_with_memory.py baselines/post_hackathon/hw_20261225/repetition_d9 --output <folder>

Compares four decoders on the same shots, for every distance and round count:

- current: matching with the calibration-based rates the pipeline uses,
- refitted: matching with rates fitted to raw shots (no bad states),
- memory-aware: `decoders/memory_aware.py`,
- control: memory-aware, but each shot gets the bad-state estimates of another shot. It must not help.

Cross-fitted: each half of the shots is decoded with rates fitted to the other half, and logical outcomes
are never used for fitting. About 3 minutes with 6 workers. No hardware access.
"""

from __future__ import annotations

import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _threads in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_threads, "1")  # the workers provide the parallelism

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from qec_pipeline.analysis.distances import window_failures
from qec_pipeline.analysis.error_memory import PairModel, pair_records
from qec_pipeline.analysis.tables import write_csv
from qec_pipeline.artifacts import load_sweep_runs, write_json
from qec_pipeline.decoders.memory_aware import MemoryAwareWindow

CURRENT = {"name": "pymatching", "options": {"enable_correlations": True}}
PLAIN, MEMORY = "none", "both, ancillas scramble"  # models of analysis/error_memory.py
DECODERS = ("current", "refitted", "memory-aware", "control")


def fit_pair(task: tuple[str, list]) -> dict[str, float]:
    name, data = task
    model = PairModel(name)
    return model.parameters(model.fit(data))


def decode_window(task: tuple[np.ndarray, int, int, int, int, list, list]) -> dict[str, np.ndarray]:
    measurements, chain, distance, start, rounds, plain, memory = task
    window = MemoryAwareWindow(chain, distance, start, rounds)
    return {
        "refitted": window.failures(measurements, plain, use_memory=False),
        "memory-aware": window.failures(measurements, memory),
        "control": window.failures(measurements, memory, estimate_shift=1),
    }


def compare(runs: list[dict], pool: ProcessPoolExecutor) -> list[dict]:
    chain = int(runs[0]["circuit_info"]["distance"])
    halves = [slice(k, None, 2) for k in (0, 1)]
    keys = [(name, half, pair) for name in (MEMORY, PLAIN) for half in (0, 1) for pair in range(chain - 2)]
    data = {
        (half, pair): [pair_records(run["measurements"], chain, pair, halves[half]) for run in runs]
        for half in (0, 1)
        for pair in range(chain - 2)
    }
    fits = dict(zip(keys, pool.map(fit_pair, [(name, data[half, pair]) for name, half, pair in keys]), strict=True))

    rows = []
    for rounds in sorted({run["circuit_info"]["rounds"] for run in runs}):
        same = [run for run in runs if run["circuit_info"]["rounds"] == rounds]
        for distance in range(3, chain + 1, 2):
            starts = range(chain - distance + 1)
            tasks = [
                (run["measurements"][halves[half]], chain, distance, start, rounds)
                + tuple([fits[name, 1 - half, pair] for pair in range(chain - 2)] for name in (PLAIN, MEMORY))
                for run in same
                for half in (0, 1)
                for start in starts
            ]
            results = list(pool.map(decode_window, tasks))
            per_shot = {}
            for name in DECODERS[1:]:  # mean over the windows of each shot
                groups = [results[k : k + len(starts)] for k in range(0, len(results), len(starts))]
                per_shot[name] = np.concatenate([np.mean([r[name] for r in group], axis=0) for group in groups])
            current = [window_failures(run, CURRENT, distance).mean(axis=0) for run in same]
            per_shot["current"] = np.concatenate([failed[half] for failed in current for half in halves])
            rows += [score(name, per_shot, rounds, distance) for name in DECODERS]
    return rows


def score(name: str, per_shot: dict[str, np.ndarray], rounds: int, distance: int) -> dict:
    failed = per_shot[name]
    row = {"rounds": rounds, "distance": distance, "decoder": name, "shots": len(failed), "ler": failed.mean()}
    row["ler_error"] = failed.std() / np.sqrt(len(failed))
    for reference in ("current", "refitted"):
        change = failed - per_shot[reference]
        row[f"change_vs_{reference}"] = change.mean() / (per_shot[reference].mean() or np.nan)
        row[f"sigma_vs_{reference}"] = change.mean() / (change.std() / np.sqrt(len(change)) or np.nan)
    return row


def report(rows: list[dict]) -> list[str]:
    distances = sorted({row["distance"] for row in rows})
    lines = ["# Decoding with a memory of errors", ""]
    lines += ["Cross-fitted, both bases together. In brackets: change from the current decoder, and its significance"]
    lines += ["from the same shots."]
    for rounds in sorted({row["rounds"] for row in rows}, reverse=True):
        shots = next(row["shots"] for row in rows if row["rounds"] == rounds)
        lines += ["", f"## {rounds} rounds, {shots} shots", ""]
        lines.append("| Decoder | " + " | ".join(f"LER d={distance}" for distance in distances) + " |")
        lines.append("| --- |" + " ---: |" * len(distances))
        for name in DECODERS:
            cells = []
            for row in (row for row in rows if (row["rounds"], row["decoder"]) == (rounds, name)):
                sigma = np.nan_to_num(abs(row["sigma_vs_current"]))  # identical failures: 0
                change = f" ({row['change_vs_current']:+.0%}, {sigma:.1f}σ)"
                cells.append(f"{row['ler']:.4f}" + ("" if name == "current" else change))
            lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run", type=Path, help="Archive or sweep of a no-reset repetition code.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    runs = [run for run in load_sweep_runs(args.run) if run["circuit_info"]["rounds"] >= 5]
    if not runs or any(
        run["circuit_info"].get("code_family") != "repetition_code"
        or run["circuit_info"].get("mid_circuit_reset") != "none"
        for run in runs
    ):
        parser.error("needs a no-reset repetition code run with at least 5 rounds")
    with ProcessPoolExecutor(args.workers) as pool:
        rows = compare(runs, pool)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "decoders.csv", rows)
    write_json(args.output / "decoders.json", {"source": args.run.as_posix(), "rows": rows})
    lines = report(rows)
    (args.output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
