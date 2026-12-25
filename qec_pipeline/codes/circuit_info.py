"""Metadata shared by all code builders."""

from __future__ import annotations

from typing import Any

import stim

from qec_pipeline.measurements import measurement_order_from_stim_circuit
from qec_pipeline.stim_utils import count_detector_model_errors, count_flattened_ticks

FINAL_READOUTS = ("separate", "merged")


def circuit_tuple_with_info(
    circuit: stim.Circuit, code: dict[str, Any], noise: dict[str, Any], basis: str, family: str, **extra: Any
) -> tuple:
    """(stim_circuit, detector_model, measurement_order, circuit_info) of a finished circuit."""
    final_readout = str(code.get("final_readout", "separate"))
    if final_readout not in FINAL_READOUTS:
        raise ValueError(f"code.final_readout must be one of {FINAL_READOUTS}, got {final_readout!r}")
    detector_model = circuit.detector_error_model(decompose_errors=True)
    info = {
        "basis": basis,
        "code_family": family,
        "distance": int(code["distance"]),
        "rounds": int(code["rounds"]),
        "mid_circuit_reset": str(code.get("mid_circuit_reset", "reset")),
        "final_readout": final_readout,
        "num_qubits": circuit.num_qubits,
        "num_measurements": circuit.num_measurements,
        "num_detectors": circuit.num_detectors,
        "num_observables": circuit.num_observables,
        "num_ticks": count_flattened_ticks(circuit),
        "noise_model": noise.get("model", "no_noise"),
        "noise_parameters": dict(noise.get("parameters", {})),
        "detector_model_num_errors": count_detector_model_errors(detector_model),
        **extra,
    }
    return circuit, detector_model, tuple(measurement_order_from_stim_circuit(circuit)), info
