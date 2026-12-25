"""Repetition-code memory on a chain of 2d - 1 qubits (data and ancilla alternate).

`memory_z` protects |0...0> against bit flips with ZZ checks, `memory_x` protects |+...+>
against phase flips with XX checks. Each corrects one error type only, so this is not a full
quantum memory; it shows whether the error falls with distance on the same device.

A shorter code is a window of the longer chain, so one hardware run gives every smaller
distance from the same shots (`window_circuit`).
"""

from __future__ import annotations

from typing import Any

import stim

from qec_pipeline.codes.circuit_info import circuit_tuple_with_info
from qec_pipeline.codes.reset_strategies import apply_mid_circuit_reset


def build_repetition_code_circuit(code: dict[str, Any], noise: dict[str, Any], basis: str) -> tuple:
    """Noise-free circuit (calibration noise is injected after mapping); same output as the surface-code builder."""
    if basis not in {"memory_z", "memory_x"}:
        raise ValueError(f"Unsupported basis {basis!r}. Expected 'memory_z' or 'memory_x'.")
    if noise.get("model", "no_noise") not in {"none", "no_noise", "iqm_calibration"}:
        raise NotImplementedError("repetition_code supports noise.model no_noise and iqm_calibration")
    distance, rounds = int(code["distance"]), int(code["rounds"])
    if distance < 2 or rounds < 1:
        raise ValueError(f"repetition_code needs distance >= 2 and rounds >= 1, got {distance} and {rounds}")
    circuit = apply_mid_circuit_reset(_circuit(distance, rounds, basis), str(code.get("mid_circuit_reset", "reset")))
    return circuit_tuple_with_info(circuit, code, noise, basis, family="repetition_code")


def _circuit(distance: int, rounds: int, basis: str) -> stim.Circuit:
    data, ancillas = list(range(0, 2 * distance - 1, 2)), list(range(1, 2 * distance - 1, 2))
    phase_flip = basis == "memory_x"
    circuit = stim.Circuit()
    for qubit in range(2 * distance - 1):
        circuit.append("QUBIT_COORDS", [qubit], [qubit, 0])
    circuit.append("R", ancillas if phase_flip else data + ancillas)
    if phase_flip:
        circuit.append("RX", data)

    for round_index in range(rounds):
        circuit.append("TICK")
        if phase_flip:
            circuit.append("H", ancillas)
        circuit.append("TICK")
        for side in (-1, 1):
            pairs = [(q, q + side) if phase_flip else (q + side, q) for q in ancillas]
            circuit.append("CX", [qubit for pair in pairs for qubit in pair])
            circuit.append("TICK")
        if phase_flip:
            circuit.append("H", ancillas)
        circuit.append("MR", ancillas)
        for index, qubit in enumerate(ancillas):
            records = [stim.target_rec(index - len(ancillas))]
            if round_index:
                records.append(stim.target_rec(index - 2 * len(ancillas)))
            circuit.append("DETECTOR", records, [qubit, round_index])

    circuit.append("MX" if phase_flip else "M", data)
    for index, qubit in enumerate(ancillas):
        left = index - distance
        last_check = left - len(ancillas)
        circuit.append("DETECTOR", [stim.target_rec(k) for k in (left, left + 1, last_check)], [qubit, rounds])
    circuit.append("OBSERVABLE_INCLUDE", [stim.target_rec(-distance)], 0)
    return circuit


def window_circuit(circuit: stim.Circuit, distance: int, start: int, window: int) -> stim.Circuit:
    """The distance-`window` code on data qubits `start` ... `start + window - 1` of a distance-`distance` chain.

    Gates, noise and measurement records are unchanged. Only the window's detectors are kept, and
    the logical outcome is read from its first data qubit.
    """
    if window < 2 or start < 0 or start + window > distance:
        raise ValueError(f"window of distance {window} at {start} does not fit a distance-{distance} chain")
    output = stim.Circuit()
    for instruction in circuit.flattened():
        if instruction.name == "DETECTOR":
            if not 2 * start < instruction.gate_args_copy()[0] < 2 * (start + window - 1):
                continue
        elif instruction.name == "OBSERVABLE_INCLUDE":
            output.append("OBSERVABLE_INCLUDE", [stim.target_rec(start - distance)], 0)
            continue
        output.append(instruction)
    return output
