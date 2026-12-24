"""Code builders, reset strategies, measurements and syndromes."""

from __future__ import annotations

import unittest

import numpy as np
import stim

from qec_pipeline.backends.simulator import run_simulator_backend
from qec_pipeline.codes.surface_code import (
    build_iqm_surface_code_circuit,
    build_surface_code_circuit,
    build_unrotated_surface_code_circuit,
)
from qec_pipeline.measurements import (
    counts_to_measurement_array,
)
from qec_pipeline.syndrome_extraction import extract_syndromes
from tests.helpers import NO_NOISE, SURFACE_D3_R1


class MeasurementTests(unittest.TestCase):
    def test_counts_to_measurement_array_uses_clbit_order(self) -> None:
        measurements = counts_to_measurement_array(
            counts={"10": 2, "01": 1},
            num_measurements=2,
            total_shots=3,
        )

        expected = np.array(
            [
                [False, True],
                [False, True],
                [True, False],
            ],
            dtype=bool,
        )
        np.testing.assert_array_equal(measurements, expected)

    def test_counts_to_measurement_array_checks_shot_count(self) -> None:
        with self.assertRaisesRegex(ValueError, "expected 3"):
            counts_to_measurement_array({"0": 2}, num_measurements=1, total_shots=3)


class CircuitAndBackendTests(unittest.TestCase):
    def test_surface_code_builder_returns_consistent_metadata(self) -> None:
        stim_circuit, detector_model, measurement_order, info = build_surface_code_circuit(
            SURFACE_D3_R1,
            NO_NOISE,
            "memory_z",
        )

        self.assertEqual(info["basis"], "memory_z")
        self.assertEqual(info["num_measurements"], stim_circuit.num_measurements)
        self.assertEqual(info["num_detectors"], stim_circuit.num_detectors)
        self.assertEqual(len(measurement_order), stim_circuit.num_measurements)
        self.assertEqual(detector_model.num_detectors, stim_circuit.num_detectors)

    def test_simple_noise_adds_stim_noise_instructions(self) -> None:
        noise = {
            "model": "simple_depolarizing",
            "parameters": {
                "one_qubit_error": 0.01,
                "measurement_error": 0.02,
                "reset_error": 0.03,
                "idle_error": 0.04,
            },
        }

        stim_circuit, _detector_model, _measurement_order, _info = build_surface_code_circuit(
            SURFACE_D3_R1,
            noise,
            "memory_z",
        )

        circuit_text = str(stim_circuit)
        self.assertIn("DEPOLARIZE1", circuit_text)
        self.assertIn("X_ERROR", circuit_text)

    def test_simulator_backend_returns_raw_measurement_matrix(self) -> None:
        stim_circuit = stim.Circuit("R 0\nM 0")
        circuit = (stim_circuit, None, (0,), {"basis": "unit"})
        backend = {"name": "simulator", "shots": 5, "options": {"seed": 1}}

        measurements, counts, raw_info = run_simulator_backend(backend, circuit)

        self.assertIsNone(counts)
        self.assertEqual(measurements.shape, (5, 1))
        self.assertEqual(raw_info["shape"], (5, 1))

    def test_iqm_surface_code_builder_starts_clean_for_calibrated_noise(self) -> None:
        stim_circuit, _detector_model, _measurement_order, info = build_iqm_surface_code_circuit(
            {"family": "surface_code_iqm", "distance": 3, "rounds": 1},
            {"model": "iqm_calibration"},
            "memory_z",
        )

        self.assertNotIn("DEPOLARIZE", str(stim_circuit))
        self.assertEqual(info["code_family"], "surface_code_iqm")
        self.assertEqual(info["surface_code_variant"], "rotated")
        self.assertEqual(info["noise_model"], "iqm_calibration")

    def test_unrotated_surface_code_builder_is_selectable(self) -> None:
        stim_circuit, detector_model, measurement_order, info = build_unrotated_surface_code_circuit(
            {"family": "surface_code_unrotated", "distance": 3, "rounds": 1},
            NO_NOISE,
            "memory_z",
        )

        self.assertIn("unrotated_memory_z", info["stim_task"])
        self.assertEqual(len(measurement_order), stim_circuit.num_measurements)
        self.assertEqual(detector_model.num_detectors, stim_circuit.num_detectors)


class SyndromeTests(unittest.TestCase):
    def test_extract_syndromes_returns_detector_events_and_observables(self) -> None:
        stim_circuit = stim.Circuit(
            """
            R 0
            X 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        raw_measurements = np.zeros((4, 1), dtype=bool)

        result = extract_syndromes(raw_measurements, stim_circuit)

        np.testing.assert_array_equal(result["det_events"], np.ones((4, 1), dtype=bool))
        np.testing.assert_array_equal(result["obs_flips"], np.ones((4, 1), dtype=bool))
        self.assertEqual(result["num_detectors"], 1)
        self.assertEqual(result["num_shots"], 4)


class ResetStrategyTests(unittest.TestCase):
    """Mid-circuit reset strategies encoded in Stim (Gehér et al., arXiv:2408.00758)."""

    @staticmethod
    def _circuit(strategy: str, rounds: int = 5, basis: str = "memory_z") -> stim.Circuit:
        code = {"family": "surface_code", "distance": 3, "rounds": rounds, "mid_circuit_reset": strategy}
        return build_surface_code_circuit(code, NO_NOISE, basis)[0]

    def test_all_strategies_have_deterministic_detectors(self) -> None:
        for strategy in ["reset", "feedforward", "none"]:
            for basis in ["memory_z", "memory_x"]:
                for rounds in [1, 2, 4]:
                    circuit = self._circuit(strategy, rounds, basis)
                    circuit.detector_error_model()  # raises on non-deterministic detectors
                    detections, observables = circuit.compile_detector_sampler(seed=1).sample(
                        64, separate_observables=True
                    )
                    self.assertFalse(detections.any())
                    self.assertFalse(observables.any())

    def test_readout_classification_error_spans_two_rounds_without_unconditional_reset(self) -> None:
        def readout_edge_gaps(strategy: str) -> set[float]:
            circuit = stim.Circuit()
            for instruction in self._circuit(strategy).flattened():
                if instruction.name in {"M", "MR"}:
                    circuit.append(instruction.name, instruction.targets_copy(), [0.01])
                else:
                    circuit.append(instruction)
            coords = circuit.get_detector_coordinates()
            gaps = set()
            for error in circuit.detector_error_model(decompose_errors=True).flattened():
                if error.type != "error":
                    continue
                dets = [t.val for t in error.targets_copy() if t.is_relative_detector_id()]
                if len(dets) == 2 and coords[dets[0]][:2] == coords[dets[1]][:2]:
                    gaps.add(abs(coords[dets[0]][2] - coords[dets[1]][2]))
            return gaps

        self.assertEqual(readout_edge_gaps("reset"), {1.0})
        self.assertIn(2.0, readout_edge_gaps("feedforward"))
        self.assertIn(2.0, readout_edge_gaps("none"))

    def test_unknown_strategy_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self._circuit("sometimes")


if __name__ == "__main__":
    unittest.main()
