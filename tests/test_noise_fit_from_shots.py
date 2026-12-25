"""The shot-based noise fit must recover the noise that produced the shots."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import stim

from qec_pipeline.config import load_experiment_config
from qec_pipeline.decoders.pymatching_decoder import detector_model_with_uniform_noise

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_script():
    spec = importlib.util.spec_from_file_location("fit_shots", REPO_ROOT / "scripts" / "fit_noise_from_shots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class NoiseFitFromShotsTests(unittest.TestCase):
    def test_fit_recovers_known_scales(self) -> None:
        script = load_script()
        config = load_experiment_config(REPO_ROOT / "configs" / "hw_d3_noreset_dd_iqm.yaml")
        # Pinned: this calibration has a clear QND error, so that scale can be recovered.
        calibration = "configs/calibration/emerald_2026-10-12T05_18_50Z.json"
        truth = {"one_qubit": 1.0, "two_qubit": 1.5, "measurement": 2.0, "qnd": 0.5, "idle": 0.8}
        runs = []
        for basis in ("memory_z", "memory_x"):
            info = {"rounds": 4, "noise_calibration_file": calibration}
            run = {"basis": basis, "circuit_info": info}
            run["circuit"] = script.model_circuit(config, run, truth)[0]
            run["measurements"] = run["circuit"].compile_sampler(seed=5).sample(40000)
            runs.append(run)
        fitted = script.fit_scales(script.linear_system(config, runs), {"one_qubit": 1.0})
        self.assertEqual(fitted["one_qubit"], 1.0)
        for kind in ("two_qubit", "measurement", "qnd", "idle"):
            self.assertAlmostEqual(fitted[kind], truth[kind], delta=0.15, msg=f"{kind}: {fitted}")


class UniformNoiseTests(unittest.TestCase):
    def test_uniform_noise_covers_readout_and_idle_channels(self) -> None:
        def model(channel: str) -> stim.DetectorErrorModel:
            return detector_model_with_uniform_noise(stim.Circuit(f"R 0\n{channel}\nDETECTOR rec[-1]"), 0.1)

        self.assertTrue(model("M(0.01) 0").approx_equals(stim.DetectorErrorModel("error(0.1) D0"), atol=1e-9))
        idle = model("PAULI_CHANNEL_1(0.01, 0.02, 0.03) 0\nM 0")
        self.assertAlmostEqual(idle[0].args_copy()[0], 0.2 / 3, places=2)


if __name__ == "__main__":
    unittest.main()
