"""Error versus distance for a repetition-code run, from the windows of its chain."""

from __future__ import annotations

from typing import Any

import numpy as np

from qec_pipeline.analysis.metrics import fit_per_round_error
from qec_pipeline.artifacts import circuit_tuple
from qec_pipeline.codes.repetition_code import window_circuit
from qec_pipeline.decoders import get_decoder
from qec_pipeline.syndromes import extract_detection_events


def distance_rows(
    runs: list[dict[str, Any]], decoder: dict[str, Any], distances: list[int] | None = None
) -> list[dict[str, Any]]:
    """LER per basis, round count and distance, averaged over every window of that distance.

    All windows share the same shots, so the standard error is taken over shots, not over windows.
    """
    rows = []
    for run in runs:
        info = run["circuit_info"]
        if info.get("code_family") != "repetition_code":
            raise ValueError(f"distance analysis needs a repetition_code run, got {info.get('code_family')}")
        full = int(info["distance"])
        for distance in distances or range(3, full + 1, 2):
            failures = []
            for start in range(full - distance + 1):
                circuit = circuit_tuple(window_circuit(run["circuit"], full, start, distance), info)
                syndromes = extract_detection_events(circuit, (run["measurements"], None, {}))
                failures.append(np.asarray(get_decoder(decoder["name"])(decoder, circuit, syndromes)[1], dtype=float))
            per_shot = np.mean(failures, axis=0)
            rows.append(
                {
                    "basis": run["basis"],
                    "rounds": int(info["rounds"]),
                    "distance": int(distance),
                    "windows": len(failures),
                    "shots": len(per_shot),
                    "ler": float(per_shot.mean()),
                    "uncertainty": float(per_shot.std() / np.sqrt(len(per_shot))),
                    "window_ler": [float(np.mean(window)) for window in failures],
                }
            )
    return rows


def suppression_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fitted error per round for each distance and its drop from the next smaller one (Lambda).

    Each fit counts the mean number of failures per window, as if one window had been run. That
    overstates the uncertainty for small distances, where many windows are averaged.
    """
    table = []
    for basis in sorted({row["basis"] for row in rows}, reverse=True):
        previous = None
        for distance in sorted({row["distance"] for row in rows if row["basis"] == basis}):
            points = [
                {"rounds": row["rounds"], "logical_failures": row["ler"] * row["shots"], "shots": row["shots"]}
                for row in rows
                if (row["basis"], row["distance"]) == (basis, distance)
            ]
            fit = fit_per_round_error(points)
            error, sigma = fit["fitted_logical_error_per_round"], fit["fitted_logical_error_per_round_uncertainty"]
            entry = {"basis": basis, "distance": distance, "error_per_round": error, "uncertainty": sigma}
            entry["suppression"] = previous / error if previous and error else None
            table.append(entry | {"note": fit.get("note")})
            previous = error
    return table
