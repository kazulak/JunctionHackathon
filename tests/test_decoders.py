"""Decoders, candidate selection and statistics."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pymatching
import stim

from qec_pipeline.analysis.metrics import binomial_standard_error, fit_per_round_error, wilson_interval
from qec_pipeline.decoders import get_decoder
from qec_pipeline.decoders.observable_decoder import decode_observable_rate
from qec_pipeline.decoders.pymatching_auto_decoder import _select_candidate, decode_with_pymatching_auto
from qec_pipeline.decoders.pymatching_decoder import (
    decode_with_pymatching,
    detector_model_with_uniform_noise,
    pymatching_noise_sweep,
)
from qec_pipeline.decoders.pymatching_pij_decoder import estimate_edge_probabilities
from qec_pipeline.pipeline import build_basis_metrics
from qec_pipeline.sweeps import redecode_sweep, run_rounds_sweep


class DecoderTests(unittest.TestCase):
    def test_observable_rate_decoder_counts_any_observable_flip(self) -> None:
        circuit = (None, None, None, {"num_observables": 2})
        syndromes = (
            np.zeros((3, 1), dtype=bool),
            np.array([[False, False], [True, False], [False, True]], dtype=bool),
            {},
        )

        _predicted, failures, ler, uncertainty, info = decode_observable_rate(
            {"name": "observable_rate"},
            circuit,
            syndromes,
        )

        self.assertEqual(failures.tolist(), [False, True, True])
        self.assertEqual(ler, 2 / 3)
        self.assertAlmostEqual(uncertainty, binomial_standard_error(2 / 3, 3))
        self.assertEqual(info["logical_failures"], 2)

    def test_pymatching_decoder_corrects_simple_detector_observable_pair(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        detector_model = stim_circuit.detector_error_model(decompose_errors=True)
        circuit = (
            stim_circuit,
            detector_model,
            (0,),
            {"basis": "unit", "num_observables": 1},
        )
        syndromes = (
            np.array([[False], [True]], dtype=bool),
            np.array([[False], [True]], dtype=bool),
            {},
        )

        _predicted, failures, ler, _uncertainty, info = decode_with_pymatching(
            {"name": "pymatching"},
            circuit,
            syndromes,
        )

        np.testing.assert_array_equal(failures, np.array([False, False], dtype=bool))
        self.assertEqual(ler, 0.0)
        self.assertEqual(info["logical_failures"], 0)

    def test_calibrated_pymatching_reports_calibration_model(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        detector_model = stim_circuit.detector_error_model(decompose_errors=True)
        circuit = (
            stim_circuit,
            detector_model,
            (0,),
            {
                "basis": "unit",
                "num_observables": 1,
                "noise_model": "iqm_calibration",
                "implemented_noise_model": "iqm_calibration_per_qubit",
            },
        )
        syndromes = (
            np.array([[False], [True]], dtype=bool),
            np.array([[False], [True]], dtype=bool),
            {},
        )

        _predicted, failures, ler, _uncertainty, info = decode_with_pymatching(
            {"name": "pymatching_calibrated"},
            circuit,
            syndromes,
        )

        np.testing.assert_array_equal(failures, np.array([False, False], dtype=bool))
        self.assertEqual(ler, 0.0)
        self.assertEqual(info["implemented_noise_model"], "iqm_calibration_per_qubit")

    def test_pymatching_noise_sweep_reports_ler_per_probability(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        detection_events = np.array([[False], [True]], dtype=bool)
        observable_flips = np.array([[False], [True]], dtype=bool)

        rows = pymatching_noise_sweep(
            stim_circuit,
            detection_events,
            observable_flips,
            probabilities=[0.01, 0.1],
        )
        detector_model = detector_model_with_uniform_noise(stim_circuit, 0.2)

        self.assertEqual([row["probability"] for row in rows], [0.01, 0.1])
        self.assertEqual(rows[0]["ler"], 0.0)
        self.assertEqual(detector_model.num_detectors, 1)

    def test_pymatching_auto_supports_full_shot_decoder_improvements(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        detector_model = stim_circuit.detector_error_model(decompose_errors=True)
        circuit = (
            stim_circuit,
            detector_model,
            (0,),
            {"basis": "unit", "num_observables": 1},
        )
        syndromes = (
            np.array([[False], [True], [True]], dtype=bool),
            np.array([False, True, True], dtype=bool),
            {},
        )

        _predicted, failures, ler, _uncertainty, info = decode_with_pymatching_auto(
            {
                "name": "pymatching_auto",
                "options": {
                    "include_correlated_matching": True,
                    "include_matching_ensembles": True,
                    "gated_no_correction_quantiles": [0.5],
                    "uniform_probabilities": [0.01, 0.1],
                },
            },
            circuit,
            syndromes,
        )

        candidate_names = {candidate["name"] for candidate in info["candidates"]}
        self.assertIn("correlated_calibrated_or_configured", candidate_names)
        self.assertIn("ensemble_all_mwpm", candidate_names)
        self.assertEqual(info["postselection_fraction"], 1.0)
        np.testing.assert_array_equal(failures, np.array([False, False, False], dtype=bool))
        self.assertEqual(ler, 0.0)

    def test_pymatching_auto_can_report_on_holdout_split(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        detector_model = stim_circuit.detector_error_model(decompose_errors=True)
        circuit = (
            stim_circuit,
            detector_model,
            (0,),
            {"basis": "unit", "num_observables": 1},
        )
        syndromes = (
            np.array([[False], [True], [False], [True]], dtype=bool),
            np.array([False, True, False, True], dtype=bool),
            {},
        )

        _predicted, failures, _ler, _uncertainty, info = decode_with_pymatching_auto(
            {
                "name": "pymatching_auto",
                "options": {
                    "candidate_selection_mode": "holdout",
                    "selection_fraction": 0.5,
                    "selection_seed": 1,
                    "include_correlated_matching": True,
                    "uniform_probabilities": [0.01],
                },
            },
            circuit,
            syndromes,
        )

        self.assertEqual(info["candidate_selection"], "holdout")
        self.assertEqual(info["selection_shots"], 2)
        self.assertEqual(info["evaluation_shots"], 2)
        self.assertEqual(info["shots"], 2)
        self.assertEqual(len(failures), 2)
        self.assertIn("selected_candidate_evaluation_ler", info)

    def test_pymatching_auto_can_report_with_kfold_selection(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        detector_model = stim_circuit.detector_error_model(decompose_errors=True)
        circuit = (
            stim_circuit,
            detector_model,
            (0,),
            {"basis": "unit", "num_observables": 1},
        )
        syndromes = (
            np.array([[False], [True], [False], [True], [False], [True]], dtype=bool),
            np.array([False, True, False, True, False, True], dtype=bool),
            {},
        )

        _predicted, failures, _ler, _uncertainty, info = decode_with_pymatching_auto(
            {
                "name": "pymatching_auto",
                "options": {
                    "candidate_selection_mode": "kfold",
                    "candidate_selection_folds": 3,
                    "selection_seed": 1,
                    "include_correlated_matching": True,
                    "uniform_probabilities": [0.01],
                },
            },
            circuit,
            syndromes,
        )

        self.assertEqual(info["candidate_selection"], "kfold")
        self.assertEqual(info["candidate_selection_folds"], 3)
        self.assertEqual(info["shots"], 6)
        self.assertEqual(len(failures), 6)
        self.assertEqual(len(info["fold_selected_candidates"]), 3)


class DecoderSelectionAndStatisticsTests(unittest.TestCase):
    """Regression tests for ERRATA E3/E6: selection leaks, defaults, and statistics."""

    @staticmethod
    def _candidate(name: str, failures: np.ndarray) -> dict:
        failures = np.asarray(failures, dtype=bool)
        return {
            "name": name,
            "predicted_observables": np.zeros((len(failures), 1), dtype=bool),
            "logical_failures": failures,
            "ler": float(failures.mean()),
            "uncertainty": 0.0,
        }

    def test_holdout_tie_break_does_not_use_evaluation_split(self) -> None:
        shots = 10
        rng = np.random.default_rng(1)
        indices = np.arange(shots)
        rng.shuffle(indices)
        evaluation_shot = indices[-1]  # selection uses the first half of the shuffled shots
        first = np.zeros(shots, dtype=bool)
        first[evaluation_shot] = True
        candidates = [self._candidate("first", first), self._candidate("second", np.zeros(shots))]

        reported, info = _select_candidate(
            candidates,
            {"candidate_selection_mode": "holdout", "selection_fraction": 0.5, "selection_seed": 1},
        )

        # Both tie on the selection split; the earlier candidate must win even though
        # the second one looks better on the evaluation split.
        self.assertEqual(reported["name"], "first")
        self.assertFalse(info["selection_is_in_sample"])

    def test_kfold_tie_break_does_not_use_evaluation_fold(self) -> None:
        shots = 10
        first = np.zeros(shots, dtype=bool)
        first[3] = True
        candidates = [self._candidate("first", first), self._candidate("second", np.zeros(shots))]

        reported, info = _select_candidate(
            candidates,
            {"candidate_selection_mode": "kfold", "candidate_selection_folds": 5, "selection_seed": 1},
        )

        # In the fold containing shot 3 both candidates tie on the other folds, so the
        # first candidate is chosen and its evaluation failure is reported honestly.
        self.assertEqual(int(reported["logical_failures"].sum()), 1)
        self.assertFalse(info["selection_is_in_sample"])

    def test_pymatching_auto_defaults_to_kfold_selection(self) -> None:
        stim_circuit = stim.Circuit(
            """
            X_ERROR(0.1) 0
            M 0
            DETECTOR rec[-1]
            OBSERVABLE_INCLUDE(0) rec[-1]
            """
        )
        circuit = (stim_circuit, stim_circuit.detector_error_model(), (0,), {"num_observables": 1})
        events = np.array([[False], [True]] * 5, dtype=bool)
        syndromes = (events, events[:, 0].copy(), {})

        _predicted, _failures, _ler, _sigma, info = decode_with_pymatching_auto(
            {"name": "pymatching_auto", "options": {"uniform_probabilities": [0.01]}},
            circuit,
            syndromes,
        )
        self.assertEqual(info["candidate_selection"], "kfold")
        self.assertFalse(info["selection_is_in_sample"])

        _predicted, _failures, _ler, _sigma, info = decode_with_pymatching_auto(
            {"name": "pymatching_auto", "options": {"candidate_selection_mode": "current_batch"}},
            circuit,
            syndromes,
        )
        self.assertTrue(info["selection_is_in_sample"])

    def test_wilson_interval_has_positive_upper_bound_at_zero_failures(self) -> None:
        low, high = wilson_interval(0, 1000)
        self.assertEqual(low, 0.0)
        self.assertGreater(high, 0.0)
        low, high = wilson_interval(50, 1000)
        self.assertLess(low, 0.05)
        self.assertGreater(high, 0.05)

    def test_per_round_fit_recovers_known_error(self) -> None:
        rng = np.random.default_rng(3)
        true_error, amplitude, shots = 0.03, 0.95, 20000
        rows = []
        for rounds in [1, 3, 5, 7, 9]:
            probability = 0.5 * (1 - amplitude * (1 - 2 * true_error) ** rounds)
            rows.append(
                {"rounds": rounds, "shots": shots, "logical_failures": int(rng.binomial(shots, probability))}
            )

        fit = fit_per_round_error(rows)

        self.assertEqual(fit["fit_points"], 5)
        sigma = fit["fitted_logical_error_per_round_uncertainty"]
        self.assertIsNotNone(sigma)
        self.assertLess(abs(fit["fitted_logical_error_per_round"] - true_error), 2 * sigma)

    def test_postselected_rows_have_no_per_round_ler_and_are_not_fitted(self) -> None:
        decoder_info = {
            "logical_failures": 10,
            "shots": 500,
            "original_shots": 1000,
            "kept_shots": 500,
            "postselection_fraction": 0.5,
        }
        syndrome_info = {
            "mean_detector_firing_rate": 0.1,
            "max_detector_firing_rate": 0.2,
            "mean_syndrome_weight": 1.0,
        }
        metrics = build_basis_metrics("memory_z", 5, (None, None, 0.02, 0.006, decoder_info), syndrome_info)
        self.assertIsNone(metrics["logical_error_per_round"])
        self.assertGreater(metrics["ler_ci_high"], metrics["ler"])

        fit = fit_per_round_error(
            [
                {"rounds": 1, "shots": 500, "logical_failures": 5, "postselection_fraction": 0.5},
                {"rounds": 3, "shots": 400, "logical_failures": 9, "postselection_fraction": 0.4},
            ]
        )
        self.assertEqual(fit["fit_points"], 0)
        self.assertEqual(len(fit["excluded_points"]), 2)
        # Failed and successful fits must share keys (they are written to one CSV).
        ok_fit = fit_per_round_error(
            [{"rounds": 1, "shots": 500, "logical_failures": 5}, {"rounds": 3, "shots": 500, "logical_failures": 15}]
        )
        self.assertEqual(set(fit), set(ok_fit))


class PijDecoderTests(unittest.TestCase):
    """p_ij edge estimation from detection events (Google, Nature 595/614)."""

    def test_edge_estimates_track_true_probabilities_and_fix_a_wrong_prior(self) -> None:
        truth = stim.Circuit.generated(
            "surface_code:rotated_memory_x",
            distance=3,
            rounds=3,
            after_clifford_depolarization=0.006,
            before_measure_flip_probability=0.01,
        )
        wrong = stim.Circuit.generated(
            "surface_code:rotated_memory_x",
            distance=3,
            rounds=3,
            after_clifford_depolarization=0.02,
            before_measure_flip_probability=0.001,
        )
        detections, _observables = truth.compile_detector_sampler(seed=2).sample(60000, separate_observables=True)
        prior = pymatching.Matching.from_detector_error_model(wrong.detector_error_model(decompose_errors=True))
        estimates, summary = estimate_edge_probabilities(prior, detections)
        exact = {
            (a, b): data["error_probability"]
            for a, b, data in pymatching.Matching.from_detector_error_model(
                truth.detector_error_model(decompose_errors=True)
            ).edges()
        }
        shared = [key for key in estimates if key in exact]
        estimated_mean = np.mean([estimates[key] for key in shared])
        exact_mean = np.mean([exact[key] for key in shared])
        prior_mean = summary["mean_prior_probability"]
        self.assertLess(abs(estimated_mean - exact_mean), 0.25 * exact_mean)
        self.assertGreater(abs(prior_mean - exact_mean), abs(estimated_mean - exact_mean))

    def test_pij_decoder_cross_fits_and_is_registered(self) -> None:
        circuit_stim = stim.Circuit.generated(
            "surface_code:rotated_memory_z", distance=3, rounds=3, after_clifford_depolarization=0.005
        )
        model = circuit_stim.detector_error_model(decompose_errors=True)
        detections, observables = circuit_stim.compile_detector_sampler(seed=3).sample(4000, separate_observables=True)
        circuit = (circuit_stim, model, (), {"num_observables": 1})
        _p, failures, ler, _sigma, info = get_decoder("pymatching_pij")(
            {"name": "pymatching_pij", "options": {"folds": 2}}, circuit, (detections, observables, {})
        )
        self.assertEqual(info["folds"], 2)
        self.assertEqual(len(info["fold_summaries"]), 2)
        self.assertEqual(info["fold_summaries"][0]["training_shots"], 2000)
        self.assertEqual(len(failures), 4000)
        self.assertLess(ler, 0.2)
        with self.assertRaises(ValueError):
            get_decoder("pymatching_pij")(
                {"name": "pymatching_pij", "options": {"folds": 1}}, circuit, (detections, observables, {})
            )

    def test_redecode_sweep_reuses_saved_raw_measurements(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config = {
                "experiment": {"name": "unit_redecode", "description": "", "seed": 1},
                "code": {
                    "family": "surface_code",
                    "distance": 3,
                    "rounds": 1,
                    "basis": "memory_z",
                },
                "backend": {"name": "simulator", "shots": 200, "options": {"seed": 1}},
                "noise": {
                    "model": "simple_depolarizing",
                    "parameters": {"one_qubit_error": 0.005, "measurement_error": 0.01},
                },
                "decoder": {"name": "pymatching", "options": {}},
                "mapping": {"strategy": "none", "hardware_patch": None},
                "artifacts": {"root": temp_dir, "save_raw_measurements": True},
            }
            sweep_dir = run_rounds_sweep(config, rounds=[1, 3], output_root=Path(temp_dir))
            decoder = {"name": "pymatching_pij", "options": {"folds": 2}}
            output = redecode_sweep(sweep_dir, decoder, Path(temp_dir) / "redo")
            payload = json.loads((output / "sweep_results.json").read_text(encoding="utf-8"))
            self.assertEqual(sorted(row["rounds"] for row in payload["rows"]), [1, 3])
            self.assertTrue(all(row["shots"] == 200 for row in payload["rows"]))


if __name__ == "__main__":
    unittest.main()
