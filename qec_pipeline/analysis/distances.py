"""Error versus distance for a repetition-code run, from the windows of its chain."""

from __future__ import annotations

from typing import Any

import numpy as np

from qec_pipeline.analysis.metrics import per_round_ler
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
            failures = window_failures(run, decoder, distance)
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


def window_failures(run: dict[str, Any], decoder: dict[str, Any], distance: int) -> np.ndarray:
    """Logical failures (0 or 1) per window of the given distance and shot."""
    info, failures = run["circuit_info"], []
    for start in range(int(info["distance"]) - distance + 1):
        circuit = circuit_tuple(window_circuit(run["circuit"], int(info["distance"]), start, distance), info)
        syndromes = extract_detection_events(circuit, (run["measurements"], None, {}))
        failures.append(np.asarray(get_decoder(decoder["name"])(decoder, circuit, syndromes)[1], dtype=float))
    return np.array(failures)


def suppression_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Error per round at the largest round count for each distance, and its drop from the next smaller one.

    Taken directly from the LER of the longest circuits: a decay fit over the round counts is not
    stable for the few failures of the larger distances. The uncertainty of the drop ignores that
    neighbouring distances share shots, which makes it slightly too large.
    """
    table = []
    for basis in sorted({row["basis"] for row in rows}, reverse=True):
        longest = max(row["rounds"] for row in rows if row["basis"] == basis)
        previous = None
        for row in sorted(rows, key=lambda row: row["distance"]):
            if (row["basis"], row["rounds"]) != (basis, longest):
                continue
            error, sigma = per_round_ler(row["ler"], row["uncertainty"], longest)
            entry = {"basis": basis, "distance": row["distance"], "rounds": longest, "ler": row["ler"]}
            entry |= {"error_per_round": error, "uncertainty": sigma, "suppression": None, "suppression_sigma": None}
            if previous and previous[0] and error:
                ratio = previous[0] / error
                entry["suppression"] = ratio
                entry["suppression_sigma"] = ratio * float(np.hypot(previous[1] / previous[0], sigma / error))
            table.append(entry)
            previous = (error, sigma)
    return table
