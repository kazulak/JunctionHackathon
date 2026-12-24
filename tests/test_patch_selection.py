"""Hardware patch selection and routing."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import stim

from qec_pipeline.codes.surface_code import (
    build_surface_code_circuit,
)
from qec_pipeline.mapping.patch_selection import (
    rank_calibration_best_patches,
    select_calibration_best_patch,
    select_calibration_routed_layout,
    select_mapping_from_config,
    surface_code_patch_coordinates,
)
from tests.helpers import NO_NOISE, grid_calibration, stim_to_dense, yaml_dump


class PatchSelectionTests(unittest.TestCase):
    def test_surface_code_patch_coordinates_match_rotated_patch_size(self) -> None:
        code = {
            "family": "surface_code",
            "distance": 3,
            "rounds": 1,
            "basis": "memory_z",
        }
        stim_circuit, _detector_model, _measurement_order, _info = build_surface_code_circuit(
            code,
            NO_NOISE,
            "memory_z",
        )
        dense = stim_to_dense(stim_circuit)

        patch_coords = surface_code_patch_coordinates(stim_circuit, dense)

        self.assertEqual(len(patch_coords), 17)
        self.assertEqual(max(row for row, _col in patch_coords.values()), 4)
        self.assertEqual(max(col for _row, col in patch_coords.values()), 4)

    def test_select_calibration_best_patch_uses_spatial_error_data(self) -> None:
        code = {
            "family": "surface_code",
            "distance": 3,
            "rounds": 1,
            "basis": "memory_z",
        }
        stim_circuit, _detector_model, _measurement_order, _info = build_surface_code_circuit(
            code,
            NO_NOISE,
            "memory_z",
        )
        dense = stim_to_dense(stim_circuit)
        calibration = grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=5)

        selected = select_calibration_best_patch(stim_circuit, dense, calibration)

        self.assertEqual(selected["origin"], {"row": 1, "col": 1})
        self.assertEqual(len(selected["initial_layout"]), len(dense))
        self.assertGreaterEqual(selected["num_candidates"], 2)

    def test_rank_calibration_best_patches_returns_sorted_candidates(self) -> None:
        code = {
            "family": "surface_code",
            "distance": 3,
            "rounds": 1,
            "basis": "memory_z",
        }
        stim_circuit, _detector_model, _measurement_order, _info = build_surface_code_circuit(
            code,
            NO_NOISE,
            "memory_z",
        )
        dense = stim_to_dense(stim_circuit)
        calibration = grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=5)

        candidates = rank_calibration_best_patches(stim_circuit, dense, calibration)

        scores = [candidate["score"] for candidate in candidates]
        self.assertGreaterEqual(len(candidates), 2)
        self.assertEqual(scores, sorted(scores))

    def test_select_mapping_from_config_reads_calibration_file(self) -> None:
        code = {
            "family": "surface_code",
            "distance": 3,
            "rounds": 1,
            "basis": "memory_z",
        }
        stim_circuit, _detector_model, _measurement_order, _info = build_surface_code_circuit(
            code,
            NO_NOISE,
            "memory_z",
        )
        dense = stim_to_dense(stim_circuit)

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.yaml"
            path.write_text(
                yaml_dump(grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=5)),
                encoding="utf-8",
            )

            selected = select_mapping_from_config(
                {"strategy": "calibration_best_patch", "calibration_file": str(path)},
                stim_circuit,
                dense,
            )

        self.assertEqual(selected["origin"], {"row": 1, "col": 1})

    def test_select_mapping_from_config_uses_fixed_stim_hardware_patch(self) -> None:
        stim_circuit = stim.Circuit(
            """
            QUBIT_COORDS(0, 0) 0
            QUBIT_COORDS(2, 0) 1
            CX 0 1
            M 0 1
            """
        )
        dense = {0: 0, 1: 1}
        calibration = {
            "dut_label": "fake_iqm_fixed",
            "observations": [
                {"dut_field": "metrics.rb.clifford.xy_sx.QB1.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB2.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB1__QB2.fidelity:par=d2", "value": 0.98},
            ],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "calibration.yaml"
            path.write_text(yaml_dump(calibration), encoding="utf-8")

            selected = select_mapping_from_config(
                {
                    "strategy": "calibration_best_patch",
                    "calibration_file": str(path),
                    "hardware_patch": {
                        "stim_to_hardware": {
                            "0": "QB2",
                            "1": "QB1",
                        }
                    },
                },
                stim_circuit,
                dense,
            )

        self.assertEqual(selected["selection"], "fixed_stim_to_hardware")
        self.assertEqual(selected["initial_layout"], [1, 0])
        self.assertEqual(selected["stim_to_hardware"], {"0": "QB2", "1": "QB1"})

    def test_select_calibration_best_patch_reads_iqm_observation_graph(self) -> None:
        stim_circuit = stim.Circuit(
            """
            QUBIT_COORDS(0, 0) 0
            QUBIT_COORDS(2, 0) 1
            QUBIT_COORDS(4, 0) 2
            CX 0 1
            CX 1 2
            M 0 1 2
            """
        )
        dense = {0: 0, 1: 1, 2: 2}
        calibration = {
            "dut_label": "fake_iqm",
            "observations": [
                {"dut_field": "metrics.rb.clifford.xy_sx.QB1.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB2.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB3.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.ssro.measure.constant.QB1.error_0_to_1", "value": 0.01},
                {"dut_field": "metrics.ssro.measure.constant.QB2.error_0_to_1", "value": 0.01},
                {"dut_field": "metrics.ssro.measure.constant.QB3.error_0_to_1", "value": 0.01},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB1__QB2.fidelity:par=d2", "value": 0.98},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB2__QB3.fidelity:par=d2", "value": 0.98},
            ],
        }

        selected = select_calibration_best_patch(stim_circuit, dense, calibration)

        self.assertEqual(selected["qpu"], "fake_iqm")
        self.assertEqual(selected["selection"], "native_graph")
        self.assertEqual(selected["source_schema"], "iqm_observation_set")
        self.assertEqual(len(selected["initial_layout"]), 3)
        self.assertEqual(selected["data_hardware"], ["QB1", "QB2", "QB3"])
        self.assertEqual(selected["ancilla_hardware"], [])
        self.assertGreaterEqual(selected["num_candidates"], 1)

    def test_select_calibration_routed_layout_allows_non_native_edges(self) -> None:
        stim_circuit = stim.Circuit(
            """
            QUBIT_COORDS(0, 0) 0
            QUBIT_COORDS(2, 0) 1
            QUBIT_COORDS(1, 2) 2
            CX 0 1
            CX 1 2
            CX 0 2
            M 0 1 2
            """
        )
        dense = {0: 0, 1: 1, 2: 2}
        calibration = {
            "dut_label": "fake_iqm_path",
            "observations": [
                {"dut_field": "metrics.rb.clifford.xy_sx.QB1.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB2.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB3.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB1__QB2.fidelity:par=d2", "value": 0.98},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB2__QB3.fidelity:par=d2", "value": 0.98},
            ],
        }

        selected = select_calibration_routed_layout(
            stim_circuit,
            dense,
            calibration,
            options={"seed": 1, "max_iterations": 100},
        )

        self.assertEqual(selected["strategy"], "calibration_routed_layout")
        self.assertEqual(selected["selection"], "routed_graph")
        self.assertEqual(len(selected["initial_layout"]), 3)
        self.assertEqual(selected["routing"]["routed_code_edges"], 1)

    def test_select_calibration_routed_layout_respects_excluded_qubits(self) -> None:
        stim_circuit = stim.Circuit(
            """
            QUBIT_COORDS(0, 0) 0
            QUBIT_COORDS(2, 0) 1
            CX 0 1
            M 0 1
            """
        )
        dense = {0: 0, 1: 1}
        calibration = {
            "dut_label": "fake_iqm_path",
            "observations": [
                {"dut_field": "metrics.rb.clifford.xy_sx.QB1.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB2.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.rb.clifford.xy_sx.QB3.fidelity:par=d2", "value": 0.99},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB1__QB2.fidelity:par=d2", "value": 0.98},
                {"dut_field": "metrics.irb.cz.slepian_crf.QB2__QB3.fidelity:par=d2", "value": 0.98},
            ],
        }

        selected = select_calibration_routed_layout(
            stim_circuit,
            dense,
            calibration,
            options={"exclude_qubits": ["QB2"], "seed": 1, "max_iterations": 20},
        )

        self.assertNotIn("QB2", selected["dense_to_hardware"].values())
        self.assertEqual(selected["excluded_qubits"], ["QB2"])


if __name__ == "__main__":
    unittest.main()
