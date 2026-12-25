"""Calibration-informed noise model."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import stim

from qec_pipeline.backends.simulator import run_simulator_backend
from qec_pipeline.circuit_preparation import prepare_circuit_for_execution
from qec_pipeline.codes import get_code_builder
from qec_pipeline.codes.surface_code import (
    build_iqm_surface_code_circuit,
    build_surface_code_circuit,
)
from qec_pipeline.config import load_experiment_config
from qec_pipeline.decoders.pymatching_decoder import (
    decode_with_pymatching,
)
from qec_pipeline.mapping import parse_hardware_calibration
from qec_pipeline.mapping.calibration import _qnd_error
from qec_pipeline.noise.iqm_calibration import _IqmNoiseBuilder
from qec_pipeline.syndromes import extract_detection_events
from tests.helpers import NO_NOISE, grid_calibration, yaml_dump


class CalibratedNoiseScalingTests(unittest.TestCase):
    """Regression tests for the idle-noise scaling bug (ERRATA E1)."""

    def test_num_ticks_counts_ticks_inside_repeat_blocks(self) -> None:
        for rounds in [1, 3, 5, 7]:
            code = {"family": "surface_code", "distance": 3, "rounds": rounds, "basis": "memory_z"}
            stim_circuit, _model, _order, circuit_info = build_surface_code_circuit(code, NO_NOISE, "memory_z")
            flattened = sum(1 for item in stim_circuit.flattened() if item.name == "TICK")
            self.assertEqual(circuit_info["num_ticks"], flattened)

    def test_idle_noise_per_round_does_not_depend_on_round_count(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            calibration_path = Path(temp_dir) / "calibration.yaml"
            calibration_path.write_text(
                yaml_dump(grid_calibration(rows=6, cols=6, low_origin=(1, 1), low_size=5)),
                encoding="utf-8",
            )
            idle_per_round = []
            for rounds in [1, 3, 5, 7]:
                config = {
                    "code": {"family": "surface_code_iqm", "distance": 3, "rounds": rounds},
                    "noise": {
                        "model": "iqm_calibration",
                        "calibration_file": str(calibration_path),
                        # Only idle noise, so every DEPOLARIZE1 below is an idle location.
                        "options": {
                            "apply_idle": True,
                            "one_qubit_scale": 0.0,
                            "two_qubit_scale": 0.0,
                            "measurement_scale": 0.0,
                            "reset_scale": 0.0,
                            "qnd_scale": 0.0,
                        },
                    },
                    "mapping": {
                        "strategy": "calibration_best_patch",
                        "calibration_file": str(calibration_path),
                        "hardware_patch": None,
                    },
                }
                circuit = build_iqm_surface_code_circuit(config["code"], config["noise"], "memory_z")
                noisy, _model, _order, _info = prepare_circuit_for_execution(config, circuit)
                totals: dict[int, float] = {}
                for item in noisy.flattened():
                    if item.name == "DEPOLARIZE1":
                        probability = item.gate_args_copy()[0]
                        for target in item.targets_copy():
                            totals[target.value] = totals.get(target.value, 0.0) + probability
                idle_per_round.append({qubit: total / rounds for qubit, total in totals.items()})

            for per_round in idle_per_round[1:]:
                self.assertEqual(set(per_round), set(idle_per_round[0]))
                for qubit, value in per_round.items():
                    self.assertAlmostEqual(value, idle_per_round[0][qubit], places=12)

    def test_calibrated_simulator_error_per_round_is_stationary(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        base = load_experiment_config(repo_root / "configs" / "sweep_d3_baseline_sim.yaml")
        calibration_file = str(repo_root / base["noise"]["calibration_file"])
        error_per_round = {}
        for rounds in [3, 7]:
            config = json.loads(json.dumps(base))
            config["code"]["rounds"] = rounds
            config["noise"]["calibration_file"] = calibration_file
            config["mapping"]["calibration_file"] = calibration_file
            circuit = get_code_builder(config["code"]["family"])(config["code"], config["noise"], "memory_z")
            circuit = prepare_circuit_for_execution(config, circuit)
            raw = run_simulator_backend({"name": "simulator", "shots": 20000, "options": {"seed": 7}}, circuit)
            syndromes = extract_detection_events(circuit, raw)
            _predicted, _failures, ler, _sigma, _info = decode_with_pymatching(
                {"name": "pymatching_calibrated"}, circuit, syndromes
            )
            error_per_round[rounds] = (1.0 - (1.0 - 2.0 * ler) ** (1.0 / rounds)) / 2.0

        # Before the fix this difference was ~0.095 (0.069 -> 0.163); after it, ~0.002.
        self.assertLess(abs(error_per_round[7] - error_per_round[3]), 0.006)


class NoiseModelTests(unittest.TestCase):
    """Calibration-informed noise model (ERRATA E2)."""

    CALIBRATION = {
        "dut_label": "fake_iqm",
        "observations": [
            {"dut_field": "metrics.rb.prx.drag_crf_sx.QB1.fidelity:par=d2", "value": 0.999},
            {"dut_field": "metrics.rb.prx.drag_crf_sx.QB2.fidelity:par=d2", "value": 0.999},
            {"dut_field": "metrics.irb.cz.crf_crf.QB1__QB2.fidelity:par=d2", "value": 0.99},
            {"dut_field": "metrics.ssro.measure.constant.QB1.error_0_to_1", "value": 0.01},
            {"dut_field": "metrics.ssro.measure.constant.QB1.error_1_to_0", "value": 0.03},
            {"dut_field": "metrics.ssro.measure.constant.QB1.fidelity", "value": 0.5},
            {"dut_field": "metrics.ssro.measure.constant.QB2.error_0_to_1", "value": 0.01},
            {"dut_field": "metrics.ssro.measure.constant.QB2.error_1_to_0", "value": 0.03},
            {"dut_field": "metrics.qndness.measure.constant.QB1.qndness_0", "value": 0.9},
            {"dut_field": "characterization.model.QB1.t1_time", "value": 50e-6},
            {"dut_field": "characterization.model.QB1.t2_echo_time", "value": 40e-6},
        ],
    }

    def _noisy(self, circuit_text: str, options: dict | None = None) -> stim.Circuit:
        hardware = parse_hardware_calibration(self.CALIBRATION)
        builder = _IqmNoiseBuilder(
            hardware=hardware,
            mapping_info={"stim_to_hardware": {"0": "QB1", "1": "QB2"}},
            rounds=1,
            num_ticks=1,
            options=options or {},
        )
        return builder.noisy_copy(stim.Circuit(circuit_text))

    @staticmethod
    def _args(circuit: stim.Circuit, name: str) -> list[list[float]]:
        return [item.gate_args_copy() for item in circuit if item.name == name]

    def test_parser_uses_mean_assignment_error_for_readout(self) -> None:
        hardware = parse_hardware_calibration(self.CALIBRATION)
        self.assertAlmostEqual(hardware["qubits"]["QB1"]["errors"]["measurement"], 0.02)

    def test_rb_infidelity_is_converted_to_pauli_probability(self) -> None:
        noisy = self._noisy("H 0\nCX 0 1\nM 0 1")
        self.assertAlmostEqual(self._args(noisy, "DEPOLARIZE1")[0][0], 1.5 * 0.001)
        self.assertAlmostEqual(self._args(noisy, "DEPOLARIZE2")[0][0], 1.25 * 0.01)

        raw = self._noisy("H 0\nCX 0 1\nM 0 1", {"rb_to_pauli": False})
        self.assertAlmostEqual(self._args(raw, "DEPOLARIZE2")[0][0], 0.01)

    def test_idle_uses_pauli_twirled_t1_t2(self) -> None:
        noisy = self._noisy("TICK\nM 0")
        px, py, pz = self._args(noisy, "PAULI_CHANNEL_1")[0]
        decay_1 = 1 - np.exp(-1e-6 / 50e-6)
        decay_2 = 1 - np.exp(-1e-6 / 40e-6)
        self.assertAlmostEqual(px, decay_1 / 4)
        self.assertAlmostEqual(py, decay_1 / 4)
        self.assertAlmostEqual(pz, decay_2 / 2 - decay_1 / 4)

    def test_qnd_flip_only_when_measured_qubit_is_reused_without_reset(self) -> None:
        reused = self._noisy("M 0\nH 0\nM 0")
        # Readout is a classical flip on each measurement, M(0.02); the non-QND flip
        # acts on the qubit after the first M only, because it is reused. QNDness includes the
        # second readout's own error, so the flip is 0.1 - 0.02.
        readout = [args[0] for args in self._args(reused, "M")]
        self.assertEqual(len(readout), 2)
        for actual in readout:
            self.assertAlmostEqual(actual, 0.02)
        qnd = [args[0] for args in self._args(reused, "X_ERROR")]
        self.assertEqual(len(qnd), 1)
        self.assertAlmostEqual(qnd[0], 0.08)

        # MR resets the qubit, so the post-measurement state never matters.
        reset_mode = self._noisy("MR 0\nH 0\nM 0")
        self.assertEqual(self._args(reset_mode, "X_ERROR"), [])
        self.assertAlmostEqual(self._args(reset_mode, "MR")[0][0], 0.02)

    def test_qnd_error_is_averaged_over_both_states_without_the_readout_error(self) -> None:
        self.assertAlmostEqual(_qnd_error([0.96, 0.88], 0.03), 0.05)
        self.assertEqual(_qnd_error([0.99, 0.99], 0.03), 0.0)
        self.assertEqual(_qnd_error([], 0.03), 0.0)

    def test_new_rrc_qndness_is_read(self) -> None:
        observation = {"dut_field": "metrics.rrc.measure.constant.QB1.qndness", "value": 0.97}
        terminal = {"dut_field": "metrics.rrc.measure_fidelity.shelved_constant.QB1.qndness", "value": 0.8}
        hardware = parse_hardware_calibration({"dut_label": "fake", "observations": [observation, terminal]})
        self.assertAlmostEqual(hardware["qubits"]["QB1"]["errors"]["qnd"], 0.03)

    def test_terminal_and_mid_circuit_readout_use_their_own_calibration(self) -> None:
        calibration = {
            "dut_label": "fake_iqm",
            "observations": list(self.CALIBRATION["observations"])
            + [
                {"dut_field": "metrics.ssro.measure_fidelity.shelved_constant.QB1.error_0_to_1", "value": 0.004},
                {"dut_field": "metrics.ssro.measure_fidelity.shelved_constant.QB1.error_1_to_0", "value": 0.006},
            ],
        }
        hardware = parse_hardware_calibration(calibration)
        self.assertAlmostEqual(hardware["qubits"]["QB1"]["errors"]["measurement"], 0.02)
        self.assertAlmostEqual(hardware["qubits"]["QB1"]["errors"]["measurement_terminal"], 0.005)
        # IQM compiles every readout of our circuits to `measure`; `measure_fidelity` is opt-in.
        for options, terminal in (({}, 0.02), ({"terminal_readout": "measure_fidelity"}, 0.005)):
            builder = _IqmNoiseBuilder(
                hardware=hardware,
                mapping_info={"stim_to_hardware": {"0": "QB1", "1": "QB2"}},
                rounds=1,
                num_ticks=1,
                options=options,
            )
            noisy = builder.noisy_copy(stim.Circuit("M 0\nH 0\nM 0"))
            readout = [args[0] for args in self._args(noisy, "M")]
            self.assertAlmostEqual(readout[0], 0.02)  # mid-circuit
            self.assertAlmostEqual(readout[1], terminal)

    def test_fit_recovers_known_two_qubit_scale(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location(
            "fit_noise_to_hardware", repo_root / "scripts" / "fit_noise_to_hardware.py"
        )
        fit_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fit_module)

        config = load_experiment_config(repo_root / "configs" / "sweep_d3_baseline_sim.yaml")
        calibration_file = str(repo_root / config["noise"]["calibration_file"])
        config["noise"]["calibration_file"] = calibration_file
        config["mapping"]["calibration_file"] = calibration_file
        truth = {"two_qubit_scale": 2.0, "measurement_scale": 1.0, "idle_scale": 1.0}
        shots = 20000
        targets = {"bases": {}}
        for basis in ["memory_z", "memory_x"]:
            rates = fit_module.simulated_rates(config, basis, truth, shots, seed=11)
            counts = np.rint(rates * shots).astype(int)
            targets["bases"][basis] = {
                "shots": shots,
                "detector_counts": counts[:-1].tolist(),
                "observable_flip_count": int(counts[-1]),
            }

        grid = {"two_qubit_scale": [1.0, 2.0, 3.0], "measurement_scale": [1.0], "idle_scale": [1.0]}
        result = fit_module.fit_scales(config, targets, grid, shots=shots, seed=5)

        self.assertEqual(result["best"]["scales"]["two_qubit_scale"], 2.0)


if __name__ == "__main__":
    unittest.main()
