"""The published hardware numbers must follow from the raw shots stored next to them."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from qec_pipeline.analysis.tables import read_sweep_csv
from qec_pipeline.artifacts import RAW_ARCHIVE, load_sweep_runs
from qec_pipeline.sweeps import redecode_sweep

POST = Path(__file__).resolve().parents[1] / "baselines" / "post_hackathon"
PLAIN = {"name": "pymatching", "options": {}}
CORRELATED = {"name": "pymatching", "options": {"enable_correlations": True}}
# (raw shots, decoder, archived result of decoding them)
REPRODUCED = [
    ("hw_d3_noreset_dd_20261004", PLAIN, "hw_d3_noreset_dd_20261004"),
    ("hw_pilot_noreset_dd_activereset_20261004", PLAIN, "hw_pilot_noreset_dd_activereset_20261004"),
    ("hw_20261012/A_current_design", PLAIN, "hw_20261012/A_current_design"),
    ("hw_20261012/A_current_design", CORRELATED, "hw_20261012/A_redecoded_correlated"),
    ("hw_20261012/B_dd_off", PLAIN, "hw_20261012/B_dd_off"),
    ("hw_20261012/B_dd_off", CORRELATED, "hw_20261012/B_redecoded_correlated"),
    ("hw_20261012/C_june_design", PLAIN, "hw_20261012/C_june_design"),
    ("hw_20261225/surface_separate", CORRELATED, "hw_20261225/surface_separate"),
    ("hw_20261225/surface_merged", CORRELATED, "hw_20261225/surface_merged"),
    ("hw_20261225/surface_feedforward", CORRELATED, "hw_20261225/surface_feedforward"),
    ("hw_20261225/repetition_d9", CORRELATED, "hw_20261225/repetition_d9"),
    ("hw_20261225_fresh/none", CORRELATED, "hw_20261225_fresh/none"),
    ("hw_20261225_fresh/feedforward", CORRELATED, "hw_20261225_fresh/feedforward"),
]


def failures(folder: Path) -> dict[tuple[int, str], tuple[int, int]]:
    rows = read_sweep_csv(folder / "sweep_results.csv")
    return {(row["rounds"], row["basis"]): (row["logical_failures"], row["shots"]) for row in rows}


class RawHardwareArchiveTests(unittest.TestCase):
    def test_archived_logical_failures_are_reproduced_from_raw_shots(self) -> None:
        for raw, decoder, archived in REPRODUCED:
            with self.subTest(archived), tempfile.TemporaryDirectory() as temp:
                output = redecode_sweep(POST / raw, decoder, Path(temp) / "out")
                self.assertEqual(failures(output), failures(POST / archived))

    def test_every_raw_archive_names_its_job_and_matches_its_circuit(self) -> None:
        archives = sorted(POST.rglob(RAW_ARCHIVE))
        self.assertGreaterEqual(len(archives), 10)
        for path in archives:
            for run in load_sweep_runs(path.parent):
                with self.subTest(f"{path.parent.name} {run['basis']} r={run['circuit_info']['rounds']}"):
                    self.assertEqual(run["measurements"].shape[1], run["circuit"].num_measurements)
                    self.assertTrue(run["raw_info"]["job_id"])


if __name__ == "__main__":
    unittest.main()
