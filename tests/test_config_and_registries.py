"""Config loading, registries, and small shared helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import stim

from qec_pipeline.analysis.tables import read_sweep_csv, write_csv
from qec_pipeline.artifacts import utc_timestamp
from qec_pipeline.backends import get_backend_runner
from qec_pipeline.backends.simulator import run_simulator_backend
from qec_pipeline.codes import get_code_builder
from qec_pipeline.codes.surface_code import (
    build_iqm_surface_code_circuit,
    build_surface_code_circuit,
    build_unrotated_surface_code_circuit,
)
from qec_pipeline.config import apply_overrides, config_summary, load_experiment_config
from qec_pipeline.decoders import get_decoder
from qec_pipeline.decoders.pymatching_decoder import (
    decode_with_pymatching,
)
from qec_pipeline.provenance import uuid7_time
from qec_pipeline.stim_utils import ANNOTATIONS, NOISE_CHANNELS, qubits_used_later


class ConfigTests(unittest.TestCase):
    def test_load_config_and_summary(self) -> None:
        config_path = Path("configs/demo_stim_no_noise.yaml")

        config = load_experiment_config(config_path)

        self.assertEqual(config["experiment"]["name"], "demo_stim_no_noise")
        self.assertIn("backend: simulator", config_summary(config))

    def test_missing_config_section_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "bad.yaml"
            config_path.write_text("experiment:\n  name: bad\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Missing config section"):
                load_experiment_config(config_path)

    def test_removed_reset_mode_option_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "old.yaml"
            text = Path("configs/demo_stim_no_noise.yaml").read_text(encoding="utf-8")
            config_path.write_text(text.replace("code:\n", "code:\n  reset_mode: reset\n", 1), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "mid_circuit_reset"):
                load_experiment_config(config_path)


class RegistryTests(unittest.TestCase):
    def test_pipeline_registries_return_known_modules(self) -> None:
        self.assertIs(get_code_builder("surface_code"), build_surface_code_circuit)
        self.assertIs(get_code_builder("surface_code_iqm"), build_iqm_surface_code_circuit)
        self.assertIs(get_code_builder("surface_code_unrotated"), build_unrotated_surface_code_circuit)
        self.assertIs(get_decoder("pymatching"), decode_with_pymatching)
        self.assertIs(get_decoder("pymatching_calibrated"), decode_with_pymatching)
        self.assertIs(get_backend_runner("simulator"), run_simulator_backend)

    def test_pipeline_registries_fail_with_available_names(self) -> None:
        with self.assertRaisesRegex(ValueError, "Available"):
            get_code_builder("missing_code")
        with self.assertRaisesRegex(ValueError, "Available"):
            get_decoder("missing_decoder")
        with self.assertRaisesRegex(ValueError, "Available"):
            get_backend_runner("missing_backend")


class SharedHelperTests(unittest.TestCase):
    """Helpers shared by the pipeline stages and scripts."""

    def test_overrides_set_nested_values_and_keep_folder_names_valid(self) -> None:
        config = {"experiment": {"name": "run"}, "noise": {}}
        apply_overrides(
            config,
            ["noise.parameters={one_qubit_error: 0.002, two_qubit_error: 0.004}", "backend.shots=500"],
        )
        self.assertEqual(config["noise"]["parameters"], {"one_qubit_error": 0.002, "two_qubit_error": 0.004})
        self.assertEqual(config["backend"]["shots"], 500)
        # Structured values used to put '{', ':' and spaces into the results folder name.
        self.assertRegex(config["experiment"]["name"], r"^[A-Za-z0-9._=-]+$")
        self.assertTrue(config["experiment"]["name"].endswith("__shots=500"))

        apply_overrides(config, ["experiment.name=custom"])
        self.assertEqual(config["experiment"]["name"], "custom")
        options = {}
        apply_overrides(options, ["folds=3"], rename=False)
        self.assertEqual(options, {"folds": 3})

    def test_pymatching_correlated_option_and_calibrated_alias(self) -> None:
        self.assertIs(get_decoder("pymatching_calibrated"), get_decoder("pymatching"))
        noise = {"model": "simple_depolarizing", "parameters": {"one_qubit_error": 0.01, "measurement_error": 0.01}}
        circuit = build_surface_code_circuit({"distance": 3, "rounds": 3}, noise, "memory_z")
        sampler = circuit[0].compile_detector_sampler(seed=1)
        detections, observables = sampler.sample(500, separate_observables=True)
        syndromes = (detections, observables, {})

        for correlated in (False, True):
            decoder = {"name": "pymatching", "options": {"enable_correlations": correlated}}
            _predicted, failures, ler, _sigma, info = decode_with_pymatching(decoder, circuit, syndromes)
            self.assertIs(info["enable_correlations"], correlated)
            self.assertEqual(len(failures), 500)
            self.assertLess(ler, 0.2)

    def test_sweep_csv_round_trip_parses_numbers_and_blanks(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sweep_results.csv"
            write_csv(path, [{"rounds": 3, "basis": "memory_z", "ler": 0.1, "logical_error_per_round": None}])
            (row,) = read_sweep_csv(path)
        self.assertEqual(row["rounds"], 3)
        self.assertEqual(row["ler"], 0.1)
        self.assertIsNone(row["logical_error_per_round"])
        self.assertEqual(row["basis"], "memory_z")

    def test_qubits_used_later_can_ignore_noise_channels(self) -> None:
        instructions = list(stim.Circuit("M 0 1\nX_ERROR(0.1) 1\nH 0\nTICK").flattened())
        self.assertEqual(qubits_used_later(instructions)[0], {0, 1})
        self.assertEqual(qubits_used_later(instructions, ignored=ANNOTATIONS | NOISE_CHANNELS)[0], {0})


class ProvenanceTests(unittest.TestCase):
    def test_uuid7_time_decodes_iqm_job_submit_time(self) -> None:
        submitted = uuid7_time("019e9fa6-c559-77a0-821e-462fcebccfba")
        self.assertEqual(submitted.isoformat(timespec="seconds"), "2026-06-07T01:16:07+00:00")

    def test_utc_timestamp_includes_microseconds(self) -> None:
        self.assertRegex(utc_timestamp(), r"^\d{8}T\d{6}_\d{6}Z$")


if __name__ == "__main__":
    unittest.main()
