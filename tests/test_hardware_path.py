"""IQM execution path, offline."""

from __future__ import annotations

import inspect
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from qec_pipeline.backends.iqm_hardware import (
    _check_layout_matches_mapping,
    circuit_compilation_options,
    physical_loci,
    prepare_iqm_request,
    run_iqm_hardware_batch_backend,
)
from qec_pipeline.codes import build_code_circuit
from qec_pipeline.measurements import (
    memory_to_measurement_array,
)
from qec_pipeline.sweeps import pin_sweep_mapping, run_rounds_sweep
from tests.helpers import NO_NOISE, grid_calibration, yaml_dump


class HardwarePathTests(unittest.TestCase):
    """IQM path robustness (ERRATA E6 and audit phase 6); runs offline."""

    def test_memory_conversion_keeps_shot_order(self) -> None:
        memory = ["01", "10", "11", "00"]  # little-endian: clbit 0 is the rightmost bit
        array = memory_to_measurement_array(memory, num_measurements=2)
        np.testing.assert_array_equal(
            array,
            np.array([[True, False], [False, True], [True, True], [False, False]], dtype=bool),
        )

    def test_moved_reset_options_fail_before_connecting(self) -> None:
        for option in ("omit_repeated_resets", "mid_circuit_reset"):
            backend = {"name": "iqm_hardware", "shots": 1, "options": {option: True}}
            with self.assertRaises(ValueError):
                run_iqm_hardware_batch_backend(backend, [])

    def test_compilation_options_enable_active_reset_and_native_dd(self) -> None:
        try:
            from iqm.iqm_client import DDMode
        except ImportError:
            self.skipTest("IQM client is not installed")
        options = circuit_compilation_options({"active_reset_cycles": 2, "dynamical_decoupling": True})
        self.assertEqual(options.active_reset_cycles, 2)
        self.assertEqual(options.dd_mode, DDMode.ENABLED)
        default = circuit_compilation_options({})
        self.assertIsNone(default.active_reset_cycles)
        self.assertEqual(default.dd_mode, DDMode.DISABLED)

    def test_sweep_pins_one_layout_for_all_round_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            calibration_path = Path(temp_dir) / "calibration.yaml"
            calibration_path.write_text(
                yaml_dump(grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=5)),
                encoding="utf-8",
            )
            config = {
                "experiment": {"name": "unit_pinned_sweep", "description": "", "seed": 1},
                "code": {
                    "family": "surface_code_iqm",
                    "distance": 3,
                    "rounds": 1,
                    "basis": "memory_z",
                },
                "backend": {"name": "simulator", "shots": 16, "options": {"seed": 1}},
                "noise": {"model": "iqm_calibration", "calibration_file": str(calibration_path), "options": {}},
                "decoder": {"name": "pymatching_calibrated", "options": {}},
                "mapping": {
                    "strategy": "calibration_best_patch",
                    "calibration_file": str(calibration_path),
                    "hardware_patch": None,
                },
                "artifacts": {"root": temp_dir},
            }

            pinned = pin_sweep_mapping(config)
            self.assertTrue(pinned["mapping"]["hardware_patch"]["stim_to_hardware"])
            self.assertIsNone(config["mapping"]["hardware_patch"])  # input is not mutated

            sweep_dir = run_rounds_sweep(config, rounds=[1, 3], output_root=Path(temp_dir))
            layouts = {
                json.dumps(json.loads(path.read_text(encoding="utf-8"))["mapping"]["stim_to_hardware"])
                for path in sweep_dir.glob("runs/*/*/memory_z/circuit_metadata.json")
            }
            self.assertEqual(len(layouts), 1)

    def test_physical_loci_follow_initial_layout_and_guard_rejects_mismatch(self) -> None:
        try:
            from iqm.qiskit_iqm.fake_backends.fake_garnet import IQMFakeGarnet
            from qiskit import QuantumCircuit, transpile
        except ImportError:
            self.skipTest("IQM qiskit packages are not installed")

        backend = IQMFakeGarnet()
        neighbours = sorted(backend.coupling_map.neighbors(13))
        layout = [13, neighbours[0]]
        circuit = QuantumCircuit(2, 2)
        circuit.h(0)
        circuit.cx(0, 1)
        circuit.measure([0, 1], [0, 1])
        transpiled = transpile(circuit, backend, initial_layout=layout, optimization_level=3, seed_transpiler=1)

        loci = physical_loci(transpiled, backend)
        expected = sorted(backend.index_to_qubit_name(index) for index in layout)
        self.assertEqual(sorted(loci["physical_qubits"]), expected)
        self.assertEqual(sorted(loci["measured_qubits"]), expected)

        matching = {"dense_to_hardware": {"0": expected[0], "1": expected[1]}}
        _check_layout_matches_mapping(loci, matching)
        wrong = {"dense_to_hardware": {"0": "QB1", "1": "QB2"}}
        with self.assertRaises(RuntimeError):
            _check_layout_matches_mapping(loci, wrong)

    def test_layout_follows_qubit_names_when_a_qubit_is_missing(self) -> None:
        """On 2026-12-25 QB16 was missing from the calibration, which shifted every later index by one."""
        try:
            from iqm.qiskit_iqm.fake_backends.iqm_fake_backend import IQMErrorProfile, IQMFakeBackend
            from iqm.station_control.interface.models import StaticQuantumArchitecture
        except ImportError:
            self.skipTest("IQM qiskit packages are not installed")

        qubits = [f"QB{number}" for number in (1, 3, 4, 5, 6, 7, 8, 9)]  # a line without QB2
        pairs = list(zip(qubits, qubits[1:], strict=False))
        architecture = StaticQuantumArchitecture(
            dut_label="M000_W0_A00_Z00", qubits=qubits, computational_resonators=[], connectivity=pairs
        )
        profile = IQMErrorProfile(
            t1s=dict.fromkeys(qubits, 3e4),
            t2s=dict.fromkeys(qubits, 2e4),
            single_qubit_gate_depolarizing_error_parameters={"prx": dict.fromkeys(qubits, 1e-3)},
            two_qubit_gate_depolarizing_error_parameters={"cz": dict.fromkeys(pairs, 1e-2)},
            single_qubit_gate_durations={"prx": 40.0},
            two_qubit_gate_durations={"cz": 80.0},
            readout_errors={name: {"0": 0.02, "1": 0.02} for name in qubits},
            name="line",
        )
        code = {"family": "repetition_code", "distance": 3, "rounds": 2, "mid_circuit_reset": "none"}
        circuit = build_code_circuit(code, NO_NOISE, "memory_z")
        chain = ["QB3", "QB4", "QB5", "QB6", "QB7"]
        circuit[3]["mapping"] = {
            "dense_to_hardware": {str(dense): name for dense, name in enumerate(chain)},
            "initial_layout": [int(name[2:]) - 1 for name in chain],  # wrong here by one
        }
        prepared = prepare_iqm_request(
            {"options": {"omit_initial_resets": True}},
            circuit,
            None,
            IQMFakeBackend(architecture, profile, name="line"),
        )
        self.assertEqual(prepared["physical_loci"]["physical_qubits"], chain)
        self.assertEqual(prepared["mapping_info"]["initial_layout"], [1, 2, 3, 4, 5])


class IqmClientApiTests(unittest.TestCase):
    """Every IQM client name the pipeline and scripts call; an upgrade that renames one must fail here."""

    def test_names_used_by_the_hardware_path_exist(self) -> None:
        try:
            from iqm.iqm_client import IQMClient
            from iqm.qiskit_iqm import IQMProvider
            from iqm.qiskit_iqm.iqm_provider import IQMBackend
            from iqm.qiskit_iqm.pulse_level_utils import qiskit_to_iqm
        except ImportError:
            self.skipTest("IQM packages are not installed")
        definition = inspect.signature(IQMBackend.create_circuit_job_definition).parameters
        self.assertLessEqual({"shots", "circuit_compilation_options"}, set(definition))
        self.assertIn("quantum_computer", inspect.signature(IQMProvider.__init__).parameters)
        for name in ("run", "retrieve_job", "index_to_qubit_name"):
            self.assertTrue(callable(getattr(IQMBackend, name)), name)
        for name in ("get_quality_metric_set", "get_chip_label", "get_standard_compiler"):
            self.assertTrue(callable(getattr(IQMClient, name)), name)
        self.assertTrue(callable(qiskit_to_iqm))


if __name__ == "__main__":
    unittest.main()
