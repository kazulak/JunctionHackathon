"""Fit the noise-model scales to raw hardware shots, and test them on another run.

Every error mechanism of rate r adds to the parity decay of each detector it flips:
-ln(1 - 2 P(detector fires)) / 2 = sum of the rates of the mechanisms that flip it. The same holds
for the correlation of two detectors and the mechanisms that flip both. Both are linear in the
noise scales, so the scales follow from one non-negative least-squares fit over all circuits.
Logical outcomes are not used for the fit; they are only reported.

Example (the fit behind the noise settings of configs/hw_d3_noreset_dd_*.yaml):

    python scripts/fit_noise_from_shots.py --config configs/hw_d3_noreset_dd_iqm.yaml \\
        --fit baselines/post_hackathon/hw_d3_noreset_dd_20261004 \\
        --test baselines/post_hackathon/hw_20261012/A_current_design --fix one_qubit=1
"""

from __future__ import annotations

import argparse
import copy
import sys
from pathlib import Path
from typing import Any

import numpy as np
import stim
from scipy.optimize import lsq_linear

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from qec_pipeline.artifacts import load_sweep_runs, write_json
from qec_pipeline.circuit_preparation import build_circuit
from qec_pipeline.config import load_experiment_config
from qec_pipeline.decoders.pymatching_decoder import decode_detection_events

KINDS = ("one_qubit", "two_qubit", "measurement", "qnd", "idle")
MAX_PARITY_ERROR = 0.3  # skip detector pairs whose correlation is measured too poorly to use


def model_circuit(config: dict[str, Any], run: dict[str, Any], scales: dict[str, float]) -> tuple:
    """The run's circuit with the noise scales `scales` and the calibration used for that run."""
    config = copy.deepcopy(config)
    config["code"]["rounds"] = run["circuit_info"]["rounds"]
    calibration = run["circuit_info"]["noise_calibration_file"]
    config["noise"]["calibration_file"] = config["mapping"]["calibration_file"] = calibration
    config["noise"]["options"].update({f"{kind}_scale": scales[kind] for kind in KINDS})
    return build_circuit(config, run["basis"])


def expected_rates(model: stim.DetectorErrorModel) -> dict[tuple[int, ...], float]:
    """Summed error rates per detector `(i,)` and per detector pair `(i, j)`."""
    rates: dict[tuple[int, ...], float] = {}
    for error in model.flattened():
        if error.type != "error":
            continue
        rate = -0.5 * np.log(1.0 - 2.0 * min(error.args_copy()[0], 0.499))
        flipped: set[int] = set()
        for target in error.targets_copy():
            if target.is_relative_detector_id():
                flipped ^= {target.val}
        ordered = sorted(flipped)
        for position, first in enumerate(ordered):
            for key in [(first,), *((first, second) for second in ordered[position + 1 :])]:
                rates[key] = rates.get(key, 0.0) + rate
    return rates


def measured_rates(events: np.ndarray, keys: list[tuple[int, ...]]) -> tuple[np.ndarray, np.ndarray]:
    """Measured counterpart of `expected_rates` with standard errors (NaN where unusable)."""
    signs = 1.0 - 2.0 * events
    means = signs.mean(axis=0)
    values, errors = np.full(len(keys), np.nan), np.full(len(keys), np.nan)
    for row, key in enumerate(keys):
        if len(key) == 1:
            mean = means[key[0]]
            samples = -0.5 * signs[:, key[0]] / mean
            value = -0.5 * np.log(mean) if mean > 0 else np.nan
        else:
            product = signs[:, key[0]] * signs[:, key[1]]
            first, second, joint = means[key[0]], means[key[1]], product.mean()
            if min(first, second, joint) <= 0:
                continue
            value = 0.25 * np.log(joint / (first * second))
            samples = 0.25 * (product / joint - signs[:, key[0]] / first - signs[:, key[1]] / second)
        error = samples.std() / np.sqrt(len(events))
        if np.isfinite(value) and error < MAX_PARITY_ERROR:
            values[row], errors[row] = value, max(error, 1e-4)
    return values, errors


def linear_system(config: dict[str, Any], runs: list[dict[str, Any]]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(rates per unit scale, measured rates, standard errors) over all circuits."""
    matrix, values, errors = [], [], []
    for run in runs:
        unit = [
            expected_rates(model_circuit(config, run, {k: float(k == kind) for k in KINDS})[1]) for kind in KINDS
        ]
        keys = sorted(set().union(*unit))
        events, _flips = detection_events(run)
        value, error = measured_rates(events, keys)
        usable = np.isfinite(value)
        matrix.append(np.array([[rates.get(key, 0.0) for rates in unit] for key in keys])[usable])
        values.append(value[usable])
        errors.append(error[usable])
    return np.concatenate(matrix), np.concatenate(values), np.concatenate(errors)


def detection_events(run: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    converter = run["circuit"].compile_m2d_converter()
    return converter.convert(measurements=run["measurements"], separate_observables=True)


def fit_scales(system: tuple, fixed: dict[str, float]) -> dict[str, float]:
    matrix, values, errors = system
    free = [index for index, kind in enumerate(KINDS) if kind not in fixed]
    rest = values - matrix @ np.array([fixed.get(kind, 0.0) for kind in KINDS])
    fitted = lsq_linear(matrix[:, free] / errors[:, None], rest / errors, bounds=(0, np.inf)).x
    return {**fixed, **{KINDS[index]: float(value) for index, value in zip(free, fitted, strict=True)}}


def mismatch(system: tuple, scales: dict[str, float]) -> float:
    """Mean squared deviation in standard errors (1 = perfect up to shot noise)."""
    matrix, values, errors = system
    return float(np.mean(((matrix @ np.array([scales[kind] for kind in KINDS]) - values) / errors) ** 2))


def logical_rows(config: dict[str, Any], folder: Path, scales: dict[str, float], shots: int) -> list[dict[str, Any]]:
    """Per circuit: hardware LER decoded with this model, and the LER the model itself predicts."""
    rows = []
    for run in load_sweep_runs(folder):
        circuit, model, *_ = model_circuit(config, run, scales)
        events, flips = detection_events(run)
        simulated = circuit.compile_detector_sampler(seed=1).sample(shots, separate_observables=True)
        row = {"run": folder.name, "basis": run["basis"], "rounds": run["circuit_info"]["rounds"], "shots": len(events)}
        for name, correlated in (("mwpm", False), ("correlated", True)):
            row[f"hardware_{name}"] = float(decode_detection_events(model, events, flips, correlated)[2])
            row[f"model_{name}"] = float(decode_detection_events(model, *simulated, correlated)[2])
        rows.append(row)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--fit", type=Path, required=True, help="Folder with raw shots to fit.")
    parser.add_argument("--test", type=Path, default=None, help="Folder with raw shots to test the fit on.")
    parser.add_argument("--fix", nargs="*", default=[], metavar="KIND=SCALE", help=f"Scales not fitted: {KINDS}")
    parser.add_argument("--sim-shots", type=int, default=20000)
    parser.add_argument("--output", type=Path, default=None, help="Write the result as JSON.")
    args = parser.parse_args()

    config = load_experiment_config(args.config)
    fixed = {kind: float(value) for kind, value in (item.split("=", 1) for item in args.fix)}
    if set(fixed) - set(KINDS):
        parser.error(f"--fix accepts {KINDS}")
    options = config["noise"]["options"]
    configured = {kind: float(options.get(f"{kind}_scale", 1.0)) for kind in KINDS}

    fit_system = linear_system(config, load_sweep_runs(args.fit))
    models = {"config": configured, "fitted": fit_scales(fit_system, fixed)}
    test_system = linear_system(config, load_sweep_runs(args.test)) if args.test else None
    result: dict[str, Any] = {"fit": args.fit.as_posix(), "test": args.test and args.test.as_posix(), "fixed": fixed}
    result["idle_model"] = options.get("idle_model", "pauli_twirl")
    for name, scales in models.items():
        entry: dict[str, Any] = {"scales": scales, "mismatch_fit": mismatch(fit_system, scales)}
        if test_system:
            entry["mismatch_test"] = mismatch(test_system, scales)
        folders = [folder for folder in (args.fit, args.test) if folder]
        entry["logical"] = [row for folder in folders for row in logical_rows(config, folder, scales, args.sim_shots)]
        result[name] = entry
        print(f"{name}: " + ", ".join(f"{kind} {scales[kind]:.2f}" for kind in KINDS))
        tested = f", on test data {entry['mismatch_test']:.1f}" if test_system else ""
        print(f"  mismatch on fit data {entry['mismatch_fit']:.1f}{tested}")
        for row in entry["logical"]:
            print(
                f"  {row['run'][:26]:26} {row['basis']} r={row['rounds']:<2} LER hardware/model: MWPM "
                f"{row['hardware_mwpm']:.3f}/{row['model_mwpm']:.3f}, "
                f"correlated {row['hardware_correlated']:.3f}/{row['model_correlated']:.3f}"
            )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        write_json(args.output, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
