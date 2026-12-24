"""End-to-end pipeline runs, artifacts and sweeps."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import stim

from qec_pipeline.analysis.diagnostics import build_run_diagnostics
from qec_pipeline.analysis.measurement_diagnostics import build_measurement_diagnostics
from qec_pipeline.analysis.reports import write_run_artifacts
from qec_pipeline.circuit_preparation import prepare_circuit_for_execution
from qec_pipeline.codes.surface_code import (
    build_iqm_surface_code_circuit,
)
from qec_pipeline.pipeline import describe_pipeline, run_pipeline
from qec_pipeline.sweeps import round_values, run_rounds_sweep
from tests.helpers import NO_NOISE, grid_calibration, yaml_dump


class ReportingAndPipelineTests(unittest.TestCase):
    def test_write_run_artifacts_writes_expected_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = Path(temp_dir)
            stim_circuit = stim.Circuit("R 0\nM 0")
            circuit = (
                stim_circuit,
                None,
                (0,),
                {
                    "basis": "unit",
                    "num_qubits": 1,
                    "num_measurements": 1,
                    "num_detectors": 0,
                    "num_observables": 0,
                },
            )
            raw = (
                np.zeros((2, 1), dtype=bool),
                {"0": 2},
                {"backend": "unit", "qiskit_circuit_text": "qc"},
            )
            syndromes = (
                np.zeros((2, 0), dtype=bool),
                np.zeros((2, 0), dtype=bool),
                {"shots": 2},
            )
            metrics = {"basis": "unit", "ler": 0.0, "uncertainty": 0.0}

            write_run_artifacts(
                run_dir,
                circuit,
                raw,
                syndromes,
                metrics,
                {"save_raw_measurements": True, "save_syndromes": True},
            )

            self.assertTrue((run_dir / "circuit.stim").exists())
            self.assertTrue((run_dir / "metrics.json").exists())
            self.assertTrue((run_dir / "counts.json").exists())
            self.assertTrue((run_dir / "qiskit_circuit.txt").exists())
            self.assertTrue((run_dir / "measurement_diagnostics.json").exists())
            self.assertTrue((run_dir / "raw_measurements.npz").exists())
            self.assertTrue((run_dir / "syndromes.npz").exists())
            metrics_json = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
            self.assertEqual(metrics_json["ler"], 0.0)

    def test_run_pipeline_no_noise_memory_z(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config = {
                "experiment": {"name": "unit_pipeline", "description": "", "seed": 1},
                "code": {
                    "family": "surface_code",
                    "distance": 3,
                    "rounds": 1,
                    "basis": "memory_z",
                },
                "backend": {"name": "simulator", "shots": 8, "options": {"seed": 1}},
                "noise": NO_NOISE,
                "decoder": {"name": "pymatching", "options": {}},
                "mapping": {"strategy": "none", "hardware_patch": None},
                "artifacts": {"root": temp_dir},
            }

            run_dir, basis_results, notes = run_pipeline(config)

            self.assertEqual(len(basis_results), 1)
            self.assertIn("memory_z", notes[0])
            self.assertTrue((run_dir / "summary.md").exists())
            self.assertTrue((run_dir / "memory_z" / "metrics.json").exists())
            self.assertTrue((run_dir / "memory_z" / "diagnostics.json").exists())
            provenance = json.loads((run_dir / "provenance.json").read_text(encoding="utf-8"))
            self.assertIn("git_commit", provenance)
            self.assertIn("stim", provenance["packages"])
            self.assertIn("## Provenance", (run_dir / "summary.md").read_text(encoding="utf-8"))

    def test_describe_pipeline_mentions_selected_basis(self) -> None:
        config = {
            "code": {"basis": "both"},
            "mapping": {"strategy": "none"},
        }

        plan = describe_pipeline(config)

        self.assertIn("memory_z, memory_x", "\n".join(plan))

    def test_describe_pipeline_mentions_calibration_patch_mapping(self) -> None:
        config = {
            "code": {"basis": "memory_z"},
            "mapping": {"strategy": "calibration_best_patch"},
        }

        plan = describe_pipeline(config)

        self.assertIn("select native patch", "\n".join(plan))

    def test_describe_pipeline_mentions_routed_mapping(self) -> None:
        config = {
            "code": {"basis": "memory_z"},
            "mapping": {"strategy": "calibration_routed_layout"},
        }

        plan = describe_pipeline(config)

        self.assertIn("select routed layout", "\n".join(plan))

    def test_calibrated_simulator_pipeline_uses_qubit_level_noise(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            calibration_path = Path(temp_dir) / "calibration.yaml"
            calibration_path.write_text(
                yaml_dump(grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=5)),
                encoding="utf-8",
            )
            config = {
                "experiment": {"name": "unit_calibrated_sim", "description": "", "seed": 1},
                "code": {
                    "family": "surface_code_iqm",
                    "distance": 3,
                    "rounds": 1,
                    "basis": "memory_z",
                },
                "backend": {"name": "simulator", "shots": 16, "options": {"seed": 1}},
                "noise": {
                    "model": "iqm_calibration",
                    "calibration_file": str(calibration_path),
                    "options": {"apply_idle": True, "qnd_scale": 0.0, "idle_scale": 0.5},
                },
                "decoder": {"name": "pymatching_calibrated", "options": {}},
                "mapping": {
                    "strategy": "calibration_best_patch",
                    "calibration_file": str(calibration_path),
                    "hardware_patch": None,
                    "weights": {"one_qubit": 1.0, "two_qubit": 1.0, "measurement": 1.0},
                },
                "artifacts": {"root": temp_dir},
            }

            run_dir, basis_results, _notes = run_pipeline(config)

            _basis, circuit, raw, _syndromes, decoded, _metrics = basis_results[0]
            stim_circuit, detector_model, _measurement_order, circuit_info = circuit
            _measurements, _counts, raw_info = raw
            _predicted, _failures, _ler, _uncertainty, decoder_info = decoded

            self.assertIn("DEPOLARIZE", str(stim_circuit))
            self.assertGreater(circuit_info["detector_model_num_errors"], 0)
            self.assertEqual(circuit_info["implemented_noise_model"], "iqm_calibration_per_qubit")
            self.assertEqual(circuit_info["calibration_noise"]["error_scales"]["qnd"], 0.0)
            self.assertEqual(circuit_info["calibration_noise"]["error_scales"]["idle"], 0.5)
            self.assertEqual(raw_info["implemented_noise_model"], "iqm_calibration_per_qubit")
            self.assertEqual(decoder_info["implemented_noise_model"], "iqm_calibration_per_qubit")
            self.assertTrue((run_dir / "memory_z" / "circuit_metadata.json").exists())

    def test_prepare_circuit_requires_mapping_for_calibrated_noise(self) -> None:
        circuit = build_iqm_surface_code_circuit(
            {"family": "surface_code_iqm", "distance": 3, "rounds": 1},
            {"model": "iqm_calibration"},
            "memory_z",
        )
        config = {
            "noise": {"model": "iqm_calibration", "calibration_file": "missing.yaml"},
            "mapping": {"strategy": "none"},
        }

        with self.assertRaisesRegex(ValueError, "requires a selected mapping"):
            prepare_circuit_for_execution(config, circuit)

    def test_iqm_pipeline_batches_both_bases_before_decoding(self) -> None:
        def fake_batch(_backend: dict, requests: list[dict], on_submit=None) -> list[tuple]:
            raws = []
            for request in requests:
                stim_circuit = request["circuit"][0]
                measurements = np.zeros((4, stim_circuit.num_measurements), dtype=bool)
                raws.append(
                    (
                        measurements,
                        None,
                        {
                            "backend": "iqm_hardware",
                            "shots": 4,
                            "shape": tuple(measurements.shape),
                            "batch_size": len(requests),
                        },
                    )
                )
            return raws

        with tempfile.TemporaryDirectory() as temp_dir:
            config = {
                "experiment": {"name": "unit_iqm_batch", "description": "", "seed": 1},
                "code": {
                    "family": "surface_code",
                    "distance": 3,
                    "rounds": 1,
                    "basis": "both",
                },
                "backend": {
                    "name": "iqm_hardware",
                    "shots": 4,
                    "options": {"batch_submit": True},
                },
                "noise": NO_NOISE,
                "decoder": {"name": "pymatching", "options": {}},
                "mapping": {"strategy": "none", "hardware_patch": None},
                "artifacts": {"root": temp_dir},
            }

            with patch(
                "qec_pipeline.pipeline.run_iqm_hardware_batch_backend",
                side_effect=fake_batch,
            ) as batch_mock:
                _run_dir, basis_results, _notes = run_pipeline(config)

        self.assertEqual(len(basis_results), 2)
        self.assertEqual(batch_mock.call_count, 1)
        self.assertEqual(len(batch_mock.call_args.args[1]), 2)


class DiagnosticAndSweepTests(unittest.TestCase):
    def test_measurement_diagnostics_flags_unexpected_deterministic_measurements(self) -> None:
        stim_circuit = stim.Circuit("R 0\nM 0")
        measurements = np.ones((5, 1), dtype=bool)
        raw_info = {"meas_order": [0], "mapping": {"stim_to_hardware": {"0": "QB1"}}}

        rows = build_measurement_diagnostics(stim_circuit, measurements, raw_info)

        self.assertEqual(rows[0]["measurement_index"], 0)
        self.assertEqual(rows[0]["stim_qubit"], 0)
        self.assertEqual(rows[0]["hardware_qubit"], "QB1")
        self.assertEqual(rows[0]["deterministic_value"], 0)
        self.assertEqual(rows[0]["unexpected_rate"], 1.0)

    def test_diagnostics_warn_on_saturated_run(self) -> None:
        diagnostics = build_run_diagnostics(
            circuit_info={"num_measurements": 10, "num_qubits": 5},
            raw_info={
                "qiskit_depth": 25,
                "transpiled_depth": 592,
                "transpiled_ops": {"cz": 1410},
            },
            syndrome_info={
                "num_detectors": 4,
                "detector_firing_rate": np.array([0.45, 0.5, 0.55, 0.49]),
                "mean_syndrome_weight": 2.0,
                "observable_flip_rate": np.array([0.5]),
            },
            metrics={"basis": "memory_z", "ler": 0.51, "uncertainty": 0.02},
        )

        self.assertGreaterEqual(len(diagnostics["warnings"]), 3)
        self.assertEqual(diagnostics["two_qubit_ops_after_transpile"], 1410)

    def test_round_values_are_inclusive_and_unique(self) -> None:
        self.assertEqual(round_values(3, 15, 6), [3, 5, 8, 10, 13, 15])

        with self.assertRaisesRegex(ValueError, "duplicate"):
            round_values(1, 2, 5)

    def test_rounds_sweep_writes_csv_json_plot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config = {
                "experiment": {"name": "unit_sweep", "description": "", "seed": 1},
                "code": {
                    "family": "surface_code",
                    "distance": 3,
                    "rounds": 1,
                    "basis": "memory_z",
                },
                "backend": {"name": "simulator", "shots": 8, "options": {"seed": 1}},
                "noise": NO_NOISE,
                "decoder": {"name": "pymatching", "options": {}},
                "mapping": {"strategy": "none", "hardware_patch": None},
                "artifacts": {"root": temp_dir},
            }

            sweep_dir = run_rounds_sweep(
                config,
                rounds=[1, 2],
                output_root=Path(temp_dir),
            )

            self.assertTrue((sweep_dir / "sweep_results.csv").exists())
            self.assertTrue((sweep_dir / "sweep_results.json").exists())
            self.assertTrue((sweep_dir / "ler_vs_rounds.png").exists())
            self.assertTrue((sweep_dir / "summary.md").exists())
            sweep_json = json.loads((sweep_dir / "sweep_results.json").read_text(encoding="utf-8"))
            self.assertIn("provenance", sweep_json)


if __name__ == "__main__":
    unittest.main()
