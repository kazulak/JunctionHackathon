"""Every config key the pipeline reads. Anything else is an error, not silently ignored.

A misspelled option (e.g. `dynamical_decopling: true`) used to run with the default value; on
hardware that spends credits on the wrong experiment (ERRATA E6 was a failure of this kind).
Add new options here when a component starts reading them.
"""

from __future__ import annotations

from difflib import get_close_matches
from typing import Any

IQM_BACKEND_OPTIONS = {
    "server_url",
    "quantum_computer",
    "token",
    "batch_submit",
    "omit_initial_resets",
    "group_measurements",
    "dynamical_decoupling",
    "active_reset_cycles",
    "max_circuit_duration_over_t2",
    "allow_stale_calibration",
    "optimization_level",
    "seed_transpiler",
    "layout_method",
    "routing_method",
    "translation_method",
    "scheduling_method",
    "approximation_degree",
}
BACKEND_OPTIONS = {"simulator": {"seed"}, "iqm_hardware": IQM_BACKEND_OPTIONS}

DECODER_OPTIONS = {
    "observable_rate": set(),
    "pymatching": {"enable_correlations", "noise_sweep_probabilities"},
    "pymatching_calibrated": {"enable_correlations", "noise_sweep_probabilities"},
    "pymatching_pij": {"folds"},
    "pymatching_auto": {
        "candidate_selection_mode",
        "candidate_selection_folds",
        "selection_fraction",
        "selection_seed",
        "include_no_correction",
        "include_correlated_matching",
        "include_matching_ensembles",
        "uniform_probabilities",
        "gated_no_correction_quantiles",
        "gated_no_correction_max_weights",
        "postselect_max_syndrome_weight",
        "postselect_weight_quantile",
    },
}

# Dotted path -> keys allowed there.
SECTION_KEYS = {
    "": {"experiment", "code", "backend", "noise", "decoder", "mapping", "artifacts", "_config_path"},
    "experiment": {"name", "description", "seed"},
    "code": {"family", "distance", "rounds", "basis", "mid_circuit_reset", "final_readout"},
    "backend": {"name", "shots", "options"},
    "noise": {"model", "parameters", "calibration_file", "options"},
    "noise.parameters": {"one_qubit_error", "two_qubit_error", "reset_error", "measurement_error", "idle_error"},
    "noise.options": {
        "apply_idle",
        "idle_model",
        "idle_t2",
        "idle_tick_fraction",
        "round_duration_s",
        "rb_to_pauli",
        "route_error_multiplier",
        "missing_coupler_error",
        "one_qubit_scale",
        "two_qubit_scale",
        "measurement_scale",
        "reset_scale",
        "idle_scale",
        "qnd_scale",
    },
    "decoder": {"name", "options"},
    "mapping": {"strategy", "calibration_file", "weights", "options", "hardware_patch", "pinned_from_strategy"},
    "mapping.weights": {
        "one_qubit",
        "two_qubit",
        "measurement",
        "reset",
        "idle",
        "qnd",
        "max_coupler",
        "route_distance",
        "disconnected",
    },
    "mapping.options": {"exclude_qubits", "allow_routing", "seed", "max_iterations", "beam_width"},
    "mapping.hardware_patch": {"stim_to_hardware"},
    "artifacts": {"root", "save_raw_measurements", "save_syndromes", "save_report"},
}


def check_config_keys(config: dict[str, Any]) -> None:
    """Raise ValueError naming every key the pipeline would ignore."""
    if "reset_mode" in config.get("code", {}):
        raise ValueError("code.reset_mode was removed; use code.mid_circuit_reset (reset | feedforward | none)")
    problems = []
    for path, allowed in SECTION_KEYS.items():
        problems += _unknown(path, _section(config, path), allowed)
    backend, decoder = config.get("backend") or {}, config.get("decoder") or {}
    if backend.get("name") in BACKEND_OPTIONS:
        if backend["name"] == "iqm_hardware":
            _check_moved_backend_options(backend.get("options") or {})
        problems += _unknown("backend.options", backend.get("options"), BACKEND_OPTIONS[backend["name"]])
    if decoder.get("name") in DECODER_OPTIONS:
        problems += _unknown("decoder.options", decoder.get("options"), DECODER_OPTIONS[decoder["name"]])
    _raise(problems)


def check_backend_options(options: dict[str, Any]) -> None:
    """IQM backend options only, for callers that have no full config."""
    _check_moved_backend_options(options)
    _raise(_unknown("backend.options", options, IQM_BACKEND_OPTIONS))


def check_decoder_options(decoder: dict[str, Any]) -> None:
    if decoder.get("name") in DECODER_OPTIONS:
        _raise(_unknown("decoder.options", decoder.get("options"), DECODER_OPTIONS[decoder["name"]]))


def _check_moved_backend_options(options: dict[str, Any]) -> None:
    for moved in ("omit_repeated_resets", "mid_circuit_reset"):
        if moved in options:
            raise ValueError(
                f"backend.options.{moved} is no longer supported: the reset strategy changes the "
                "circuit and its detector error model, so set `code.mid_circuit_reset` "
                "(reset | feedforward | none) instead."
            )
    if "dd_sequence" in options:
        raise ValueError("backend.options.dd_sequence is not supported; IQM's standard DD strategy is used.")


def _section(config: dict[str, Any], path: str) -> Any:
    node: Any = config
    for part in path.split(".") if path else []:
        node = (node or {}).get(part) if isinstance(node, dict) else None
    return node


def _unknown(path: str, section: Any, allowed: set[str]) -> list[str]:
    if section is None:
        return []
    if not isinstance(section, dict):
        return [f"{path} must be a mapping, got {section!r}"]
    problems = []
    for key in section:
        if key not in allowed:
            close = get_close_matches(str(key), sorted(allowed), n=1)
            hint = f" (did you mean `{close[0]}`?)" if close else ""
            problems.append(f"{f'{path}.' if path else ''}{key}{hint}")
    return problems


def _raise(problems: list[str]) -> None:
    if problems:
        raise ValueError("Unknown config option(s), which would be ignored: " + "; ".join(problems))
