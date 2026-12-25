"""Saturated logical error rates (coin flips) must never get a per-round number."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from qec_pipeline.analysis.metrics import fit_per_round_error, per_round_ler
from qec_pipeline.analysis.tables import read_sweep_csv

REPO_ROOT = Path(__file__).resolve().parents[1]
HW = REPO_ROOT / "baselines" / "post_hackathon" / "hw_20261012"


def rows(points: dict[int, float], shots: int = 1000) -> list[dict]:
    return [{"rounds": r, "logical_failures": round(p * shots), "shots": shots} for r, p in points.items()]


class SaturationTests(unittest.TestCase):
    def test_per_round_ler_is_blank_near_one_half(self) -> None:
        self.assertEqual(per_round_ler(0.514, 0.022, 5), (None, None))
        self.assertEqual(per_round_ler(0.48, 0.011, 3), (None, None))
        value, sigma = per_round_ler(0.203, 0.0127, 5)
        self.assertAlmostEqual(value, 0.0495, places=3)
        self.assertLess(sigma, 0.01)

    def test_no_fit_when_the_memory_is_gone(self) -> None:
        for points in ({1: 0.05, 3: 0.49, 5: 0.5}, {1: 0.014, 3: 0.446, 5: 0.514}):
            fit = fit_per_round_error(rows(points, 500))
            self.assertIsNone(fit["fitted_logical_error_per_round"])
            self.assertIn("saturated", fit["note"])

    def test_a_decaying_memory_with_a_saturated_tail_is_still_fitted(self) -> None:
        points = {r: 0.5 * (1 - 0.98 * 0.8**r) for r in (1, 3, 5, 15)}
        fit = fit_per_round_error(rows(points, 100_000))
        self.assertAlmostEqual(fit["fitted_logical_error_per_round"], 0.1, places=2)

    def test_runs_with_very_few_errors_are_fitted_with_unit_amplitude(self) -> None:
        fit = fit_per_round_error(rows({1: 0.0, 9: 0.001, 17: 0.002}, 10_000))
        self.assertEqual(fit["fit_amplitude"], 1.0)
        self.assertAlmostEqual(fit["fitted_logical_error_per_round"], 30 / 270_000, places=5)
        self.assertAlmostEqual(fit["fitted_logical_error_per_round_uncertainty"], 30**0.5 / 270_000, places=5)

    def test_archives_hold_no_per_round_value_for_saturated_rows(self) -> None:
        checked = 0
        for path in (REPO_ROOT / "baselines").rglob("sweep_results.csv"):
            for row in read_sweep_csv(path):
                sigma = row.get("logical_error_per_round_uncertainty")
                if sigma is not None:
                    checked += 1
                    self.assertLess(sigma, 0.05, f"{path} r={row['rounds']} {row['basis']}")
        self.assertGreater(checked, 50)

    def test_compare_common_rounds_uses_only_shared_rounds(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "out"
            subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts" / "compare_sweeps.py"),
                    f"on={HW / 'A_current_design'}",
                    f"off={HW / 'B_dd_off'}",
                    "--common-rounds",
                    "--output",
                    str(output),
                ],
                check=True,
                capture_output=True,
            )
            data = json.loads((output / "comparison_results.json").read_text(encoding="utf-8"))
        self.assertEqual({row["rounds"] for row in data["rows"]}, {1, 5, 9})
        fits = {(fit["label"], fit["basis"]): fit["fitted_logical_error_per_round"] for fit in data["fits"]}
        self.assertAlmostEqual(fits["on", "memory_z"], 0.0481, places=3)
        self.assertAlmostEqual(fits["off", "memory_z"], 0.0779, places=3)


if __name__ == "__main__":
    unittest.main()
