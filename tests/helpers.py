"""Fixtures shared by the test modules."""

from __future__ import annotations

import stim

NO_NOISE = {"model": "no_noise", "parameters": {}}
SURFACE_D3_R1 = {
    "family": "surface_code",
    "distance": 3,
    "rounds": 1,
    "basis": "memory_z",
}


def stim_to_dense(stim_circuit: stim.Circuit) -> dict[int, int]:
    active = sorted(
        {
            target.value
            for instruction in stim_circuit.flattened()
            for target in instruction.targets_copy()
            if target.is_qubit_target
        }
    )
    return {stim_qubit: index for index, stim_qubit in enumerate(active)}


def grid_calibration(
    rows: int,
    cols: int,
    low_origin: tuple[int, int],
    low_size: int,
) -> dict:
    qubits = {}
    couplers = []
    low_row, low_col = low_origin
    for row in range(rows):
        for col in range(cols):
            label = f"QB{row * cols + col + 1}"
            low = low_row <= row < low_row + low_size and low_col <= col < low_col + low_size
            error = 0.001 if low else 0.1
            qubits[label] = {
                "row": row,
                "col": col,
                "index": row * cols + col,
                "errors": {
                    "one_qubit": error,
                    "measurement": error,
                    "reset": error,
                    "idle": error,
                },
            }

    for row in range(rows):
        for col in range(cols):
            current = f"QB{row * cols + col + 1}"
            if col + 1 < cols:
                right = f"QB{row * cols + col + 2}"
                couplers.append({"qubits": [current, right], "error": coupler_error(qubits, current, right)})
            if row + 1 < rows:
                down = f"QB{(row + 1) * cols + col + 1}"
                couplers.append({"qubits": [current, down], "error": coupler_error(qubits, current, down)})

    return {"qpu": "fake_grid", "qubits": qubits, "couplers": couplers}


def coupler_error(qubits: dict, left: str, right: str) -> float:
    left_error = qubits[left]["errors"]["one_qubit"]
    right_error = qubits[right]["errors"]["one_qubit"]
    return 0.001 if left_error < 0.01 and right_error < 0.01 else 0.1


def yaml_dump(data: dict) -> str:
    import yaml

    return yaml.safe_dump(data, sort_keys=False)
