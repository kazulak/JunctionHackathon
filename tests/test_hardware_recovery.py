"""A submitted (paid) IQM job must never be lost, and misspelled options must never reach the QPU."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from qec_pipeline.config import apply_overrides, load_experiment_config
from qec_pipeline.config_schema import DECODER_OPTIONS, check_config_keys
from qec_pipeline.decoders import DECODERS
from qec_pipeline.pipeline import run_experiments, run_pipeline
from qec_pipeline.recovery import recover
from qec_pipeline.sweeps import run_rounds_sweep

CONFIGS = Path(__file__).resolve().parents[1] / "configs"
JOB_ID = "01a00000-0000-7000-8000-000000000001"
IQM = "qec_pipeline.backends.iqm_hardware."


def bitstrings(circuit, shots: int) -> list[str]:
    samples = circuit.compile_sampler(seed=3).sample(shots)
    return ["".join("1" if bit else "0" for bit in row[::-1]) for row in samples]


class FakeQpu:
    """Stands in for the IQM backend; `drop` makes waiting for the result fail."""

    def __init__(self) -> None:
        self.submitted = 0
        self.memories: list[list[str]] = []
        self.drop = False

    def prepare(self, backend, requests):
        self.memories = [bitstrings(request["circuit"][0], int(backend["shots"])) for request in requests]
        return self, [{"circuit": request["circuit"], "transpiled_circuit": None} for request in requests], None

    def run(self, *_args, **_kwargs):
        self.submitted += 1
        return self

    def retrieve_job(self, job_id):
        assert job_id == JOB_ID
        return self

    def job_id(self):
        return JOB_ID

    def result(self):
        if self.drop:
            raise ConnectionError("network dropped")
        return SimpleNamespace(
            success=True,
            results=[SimpleNamespace(calibration_set_id="cal") for _ in self.memories],
            get_memory=lambda index: self.memories[index],
            get_counts=lambda index: {text: self.memories[index].count(text) for text in self.memories[index]},
        )


def fake_raw_info(backend, item, index, size):
    return {
        "backend": backend["name"],
        "shots": int(backend["shots"]),
        "batch_index": index,
        "batch_size": size,
        "num_measurements": item["circuit"][0].num_measurements,
    }


class HardwareRecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.qpu = FakeQpu()
        for name, replacement in (
            ("prepare_iqm_batch", self.qpu.prepare),
            ("_raw_info", fake_raw_info),
            ("connect_iqm_backend", lambda _options: self.qpu),
        ):
            patcher = patch(IQM + name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.config = load_experiment_config(CONFIGS / "hw_d3_noreset_dd_iqm.yaml")
        self.config["artifacts"]["root"] = str(self.root)
        self.config["backend"]["shots"] = 40
        self.config["backend"]["options"]["token"] = "secret-token"

    def sweep_dir(self) -> Path:
        return next(self.root.glob("*_rounds_sweep/*"))

    def test_dropped_connection_keeps_the_job_and_recovery_matches_a_normal_run(self) -> None:
        run_rounds_sweep(self.config, [1, 3], output_root=self.root / "normal")
        self.qpu.drop = True
        with self.assertRaisesRegex(RuntimeError, JOB_ID):
            run_rounds_sweep(self.config, [1, 3])
        self.assertEqual(self.qpu.submitted, 2)

        self.qpu.drop = False
        recovered = recover(self.sweep_dir())
        self.assertEqual(self.qpu.submitted, 2)  # nothing was resubmitted

        def rows(folder):
            data = json.loads((folder / "sweep_results.json").read_text(encoding="utf-8"))["rows"]
            return [{k: v for k, v in row.items() if k not in {"run_dir", "notes"}} for row in data]

        self.assertEqual(rows(recovered), rows(next((self.root / "normal").glob("*/*"))))

    def test_decoder_crash_keeps_the_raw_shots(self) -> None:
        broken = copy.deepcopy(self.config)
        with (
            patch("qec_pipeline.pipeline.get_decoder", side_effect=RuntimeError("decoder crashed")),
            self.assertRaisesRegex(RuntimeError, "decoder crashed"),
        ):
            run_pipeline(broken)
        run_dir = next(self.root.glob("*/*"))
        for basis in ("memory_z", "memory_x"):
            shots = np.load(run_dir / basis / "raw_measurements.npz")["measurements"]
            self.assertEqual(len(shots), 40)

        self.qpu.drop = True  # recovery must not need the network now
        recover(run_dir)
        self.assertTrue((run_dir / "memory_x" / "metrics.json").exists())
        self.assertTrue((run_dir / "summary.md").exists())

    def test_separate_jobs_are_each_recorded(self) -> None:
        self.config["backend"]["options"]["batch_submit"] = False
        run_dir = run_experiments([self.config])[0][0]
        self.assertEqual(self.qpu.submitted, 2)
        for basis in ("memory_z", "memory_x"):
            submission = json.loads((run_dir / basis / "submission.json").read_text(encoding="utf-8"))
            self.assertEqual((submission["job_id"], submission["batch_index"]), (JOB_ID, 0))

    def test_token_is_never_written_to_disk(self) -> None:
        run_rounds_sweep(self.config, [1, 3])
        for path in self.sweep_dir().rglob("*"):
            if path.is_file():
                self.assertNotIn(b"secret-token", path.read_bytes(), str(path))

    def test_recovering_a_run_that_was_never_submitted_is_refused(self) -> None:
        with (
            patch(IQM + "prepare_iqm_batch", side_effect=RuntimeError("preflight failed")),
            self.assertRaises(RuntimeError),
        ):
            run_rounds_sweep(self.config, [1, 3])
        with self.assertRaisesRegex(RuntimeError, "never submitted"):
            recover(self.sweep_dir())


class UnknownOptionTests(unittest.TestCase):
    def test_every_shipped_config_is_accepted(self) -> None:
        for path in sorted(CONFIGS.glob("*.yaml")):
            with self.subTest(path.name):
                load_experiment_config(path)

    def test_misspelled_keys_are_rejected_with_a_suggestion(self) -> None:
        config = load_experiment_config(CONFIGS / "hw_d3_noreset_dd_iqm.yaml")
        for override, hint in (
            ("backend.options.dynamical_decopling=true", "dynamical_decoupling"),
            ("backend.optoins.dynamical_decoupling=false", "options"),
            ("noise.options.two_qubit_scael=2.0", "two_qubit_scale"),
            ("decoder.options.enable_correlation=true", "enable_correlations"),
        ):
            with self.subTest(override), self.assertRaisesRegex(ValueError, f"did you mean `{hint}`"):
                apply_overrides(copy.deepcopy(config), [override])

    def test_a_misspelled_option_stops_a_run_before_anything_happens(self) -> None:
        config = load_experiment_config(CONFIGS / "demo_stim_no_noise.yaml")
        config["backend"]["options"]["sed"] = 1
        with tempfile.TemporaryDirectory() as root:
            config["artifacts"]["root"] = root
            with self.assertRaisesRegex(ValueError, "backend.options.sed"):
                run_pipeline(config)
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_schema_covers_every_decoder(self) -> None:
        self.assertEqual(set(DECODER_OPTIONS), set(DECODERS))
        check_config_keys(load_experiment_config(CONFIGS / "sweep_d3_decoder_kfold_sim.yaml"))


if __name__ == "__main__":
    unittest.main()
