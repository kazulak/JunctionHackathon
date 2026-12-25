"""Repetition code, merged final readout, chain mapping and variants that share one IQM job."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import stim

from qec_pipeline.analysis.distances import distance_rows, suppression_table
from qec_pipeline.codes import build_code_circuit
from qec_pipeline.codes.repetition_code import window_circuit
from qec_pipeline.config import load_experiment_config
from qec_pipeline.conversion import stim_to_qiskit_minimal
from qec_pipeline.conversion_checks import sample_qiskit_measurements
from qec_pipeline.decoders.pymatching_decoder import detector_model_with_uniform_noise
from qec_pipeline.mapping.patch_selection import select_calibration_best_chain
from qec_pipeline.stim_utils import stim_to_dense
from qec_pipeline.sweeps import run_variant_sweeps
from tests.helpers import NO_NOISE, grid_calibration
from tests.test_hardware_recovery import IQM, FakeQpu, fake_raw_info

CONFIGS = Path(__file__).resolve().parents[1] / "configs"
BASES = ("memory_z", "memory_x")


def repetition(basis: str, distance: int = 5, rounds: int = 3, reset: str = "none") -> stim.Circuit:
    code = {"family": "repetition_code", "distance": distance, "rounds": rounds, "mid_circuit_reset": reset}
    return build_code_circuit(code, NO_NOISE, basis)[0]


def with_data_errors(circuit: stim.Circuit, basis: str, distance: int, probability: float) -> stim.Circuit:
    """Flip every data qubit with `probability` before each round, in the basis this code protects."""
    noisy, ticks = stim.Circuit(), 0
    for instruction in circuit.flattened():
        noisy.append(instruction)
        if instruction.name == "TICK":
            if ticks % 4 == 0:
                gate = "X_ERROR" if basis == "memory_z" else "Z_ERROR"
                noisy.append(gate, range(0, 2 * distance - 1, 2), probability)
            ticks += 1
    return noisy


class RepetitionCodeTests(unittest.TestCase):
    def test_noise_free_circuits_have_no_detection_events(self) -> None:
        for basis in BASES:
            for reset in ("reset", "feedforward", "none"):
                with self.subTest(basis=basis, reset=reset):
                    circuit = repetition(basis, reset=reset)
                    events, flips = circuit.compile_detector_sampler(seed=1).sample(200, separate_observables=True)
                    self.assertEqual(circuit.num_detectors, 4 * 4)
                    self.assertFalse(events.any() or flips.any())

    def test_code_and_every_window_have_the_stated_distance(self) -> None:
        for basis in BASES:
            noisy = with_data_errors(repetition(basis), basis, 5, 0.01)
            self.assertEqual(len(noisy.shortest_graphlike_error()), 5)
            for window in (2, 3, 4, 5):
                for start in range(5 - window + 1):
                    with self.subTest(basis=basis, window=window, start=start):
                        part = window_circuit(noisy, 5, start, window)
                        self.assertEqual(part.num_measurements, noisy.num_measurements)
                        self.assertEqual(part.num_detectors, (window - 1) * 4)
                        self.assertEqual(len(part.shortest_graphlike_error()), window)
            with self.assertRaises(ValueError):
                window_circuit(noisy, 5, 3, 3)

    def test_error_falls_with_distance_when_decoded_from_one_run(self) -> None:
        runs = []
        for rounds in (2, 6):
            code = {"family": "repetition_code", "distance": 7, "rounds": rounds, "mid_circuit_reset": "none"}
            clean, _model, _order, info = build_code_circuit(code, NO_NOISE, "memory_z")
            circuit = with_data_errors(clean, "memory_z", 7, 0.1)
            shots = circuit.compile_sampler(seed=2).sample(4000)
            runs.append({"basis": "memory_z", "circuit": circuit, "measurements": shots, "circuit_info": info})
        rows = distance_rows(runs, {"name": "pymatching", "options": {}})
        self.assertEqual([(row["distance"], row["windows"]) for row in rows[:3]], [(3, 5), (5, 3), (7, 1)])
        table = suppression_table(rows)
        self.assertGreater(table[1]["suppression"], 2.0)
        self.assertGreater(table[0]["error_per_round"], table[2]["error_per_round"])


class MergedFinalReadoutTests(unittest.TestCase):
    def test_merged_readout_keeps_outcomes_and_uses_one_block(self) -> None:
        for family in ("surface_code", "repetition_code"):
            for basis in BASES:
                with self.subTest(family=family, basis=basis):
                    code = {"family": family, "distance": 3, "rounds": 2, "mid_circuit_reset": "none"}
                    circuit = build_code_circuit(code, NO_NOISE, basis)[0]
                    separate, _dense, order = stim_to_qiskit_minimal(circuit)
                    merged, _dense, merged_order = stim_to_qiskit_minimal(circuit, merge_final_readout=True)
                    self.assertEqual(merged_order, order)
                    self.assertEqual(merged.count_ops()["barrier"], separate.count_ops()["barrier"] - 2)
                    names = [item.operation.name for item in merged.data]
                    last = names[len(names) - 1 - names[::-1].index("cx") :]
                    self.assertEqual(last.count("barrier"), 2)
                    self.assertEqual(last.count("measure"), len(set(order)))

                    samples = sample_qiskit_measurements(merged, shots=8, seed=5)
                    events, flips = circuit.compile_m2d_converter().convert(
                        measurements=samples, separate_observables=True
                    )
                    self.assertFalse(events.any() or flips.any())

    def test_unknown_final_readout_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_code_circuit({"distance": 3, "rounds": 1, "final_readout": "both"}, NO_NOISE, "memory_z")


class ChainMappingTests(unittest.TestCase):
    def test_chain_is_coupled_and_stays_on_the_good_qubits(self) -> None:
        circuit = repetition("memory_z", distance=4)
        calibration = grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=3)
        selected = select_calibration_best_chain(circuit, stim_to_dense(circuit), calibration)
        chain = [int(selected["stim_to_hardware"][str(qubit)][2:]) - 1 for qubit in range(7)]
        places = [divmod(index, 6) for index in chain]
        self.assertEqual(len(set(places)), 7)
        self.assertTrue(all(1 <= row < 4 and 1 <= col < 4 for row, col in places), places)
        for (row, col), (next_row, next_col) in zip(places, places[1:], strict=False):
            self.assertEqual(abs(row - next_row) + abs(col - next_col), 1)
        self.assertEqual(selected["missing_couplers"], [])

    def test_surface_code_is_not_a_chain(self) -> None:
        circuit = build_code_circuit({"distance": 3, "rounds": 1}, NO_NOISE, "memory_z")[0]
        with self.assertRaisesRegex(ValueError, "line"):
            select_calibration_best_chain(circuit, stim_to_dense(circuit), grid_calibration(6, 6, (0, 0), 6))


class VariantSweepTests(unittest.TestCase):
    def setUp(self) -> None:
        base = load_experiment_config(CONFIGS / "hw_d3_noreset_dd_iqm.yaml")
        base["backend"]["shots"] = 50
        merged = copy.deepcopy(base)
        merged["code"]["final_readout"] = "merged"
        base["experiment"]["name"], merged["experiment"]["name"] = "separate", "merged"
        self.configs = [base, merged]

    def test_variants_share_one_job_and_get_their_own_folders(self) -> None:
        qpu = FakeQpu()
        with (
            tempfile.TemporaryDirectory() as temp,
            patch(IQM + "prepare_iqm_batch", qpu.prepare),
            patch(IQM + "_raw_info", fake_raw_info),
        ):
            folders = run_variant_sweeps(self.configs, [1, 2], Path(temp))
            self.assertEqual(qpu.submitted, 1)
            self.assertEqual(len(qpu.memories), 8)
            for folder, name in zip(folders, ("separate", "merged"), strict=True):
                self.assertIn(name, folder.parts[-2])
                rows = json.loads((folder / "sweep_results.json").read_text(encoding="utf-8"))["rows"]
                self.assertEqual([row["rounds"] for row in rows], [1, 1, 2, 2])

    def test_variants_with_different_backend_settings_are_refused(self) -> None:
        self.configs[1]["backend"]["shots"] = 60
        with self.assertRaisesRegex(ValueError, "one job"):
            run_variant_sweeps(self.configs, [1])


class UniformPriorTests(unittest.TestCase):
    def test_repetition_code_decodes_with_uniform_priors(self) -> None:
        noisy = with_data_errors(repetition("memory_x"), "memory_x", 5, 0.01)
        self.assertEqual(detector_model_with_uniform_noise(noisy, 0.02).num_detectors, noisy.num_detectors)


if __name__ == "__main__":
    unittest.main()
