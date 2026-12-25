"""Memory-aware decoder: right matching graph, gain from planted bad states, and no gain from wrong estimates."""

from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np

from qec_pipeline.analysis.error_memory import MODELS, PairModel, pair_records, simulate_chain
from qec_pipeline.artifacts import load_sweep_runs
from qec_pipeline.decoders.memory_aware import MemoryAwareWindow
from tests.test_error_memory import rates

ARCHIVE = Path(__file__).resolve().parents[1] / "baselines/post_hackathon/hw_20261225/repetition_d9"
CHAIN, ROUNDS, SHOTS = 5, 12, 3000
PLANTED = {"enter": 0.01, "leave": 0.1}


def pair(bad: bool) -> dict[str, float]:
    """Pair probabilities of the chain that `tests.test_error_memory.rates` describes."""
    name = "bad data qubits" if bad else "none"
    model = PairModel(name)
    values = model.parameters(model.start)
    if bad:
        for key in MODELS[name]:
            if key.endswith(("_enter", "_leave")):
                values[key] = PLANTED[key.rsplit("_", 1)[1]]
    return values


class MemoryAwareDecoderTest(unittest.TestCase):
    def test_graph_and_events_match_the_hardware_circuit(self) -> None:
        run = next(run for run in load_sweep_runs(ARCHIVE) if run["circuit_info"]["rounds"] == 9)
        circuit = run["circuit"]
        coordinates = circuit.get_detector_coordinates()
        node = {index: int((q - 1) // 2 * 10 + t) for index, (q, t) in coordinates.items()}
        window = MemoryAwareWindow(chain=9, distance=9, start=0, rounds=9)

        events = circuit.compile_m2d_converter().convert(measurements=run["measurements"], append_observables=True)
        _ancilla, ours, raw = window.records(run["measurements"])
        np.testing.assert_array_equal(ours[:, [node[index] for index in range(len(node))]], events[:, :-1])
        np.testing.assert_array_equal(raw, events[:, -1])

        expected = set()
        for error in circuit.detector_error_model(approximate_disjoint_errors=True).flattened():
            if error.type == "error":
                nodes = tuple(sorted(node[t.val] for t in error.targets_copy() if t.is_relative_detector_id()))
                logical = any(t.is_logical_observable_id() for t in error.targets_copy())
                expected.add((nodes, logical))
        self.assertEqual({edge for edge in window.edges if edge not in expected}, set())
        self.assertEqual({edge for edge in expected if len(edge[0]) <= 2} - set(window.edges), set())

    def test_bad_probabilities_find_the_planted_state(self) -> None:
        clean, planted = (
            simulate_chain(rates(CHAIN, data_enter=enter, data_leave=0.1), ROUNDS, SHOTS, seed=4) for enter in (0, 0.01)
        )
        means = []
        for records in (clean, planted):
            bad, recovered = PairModel.bad_probabilities(pair(bad=True), *pair_records(records, CHAIN, 0))
            self.assertTrue(((bad >= 0) & (bad.sum(axis=2, keepdims=True) <= 1 + 1e-9)).all())
            self.assertTrue((recovered >= 0).all() and (recovered <= 1).all())
            means.append(bad[..., 1].mean())
        # Expected occupation after t rounds is p/(p+q) (1 - (1-p-q)^t), on average 0.041 here.
        self.assertAlmostEqual(means[1], 0.041, delta=0.015)
        self.assertGreater(means[1], 1.5 * means[0])

    def test_gain_needs_the_right_estimates(self) -> None:
        records = simulate_chain(rates(CHAIN, data_enter=0.01, data_leave=0.1), ROUNDS, SHOTS, seed=5)
        window = MemoryAwareWindow(CHAIN, CHAIN, 0, ROUNDS)
        ordinary = window.failures(records, [pair(bad=False)] * (CHAIN - 2), use_memory=False).mean()
        aware = window.failures(records, [pair(bad=True)] * (CHAIN - 2)).mean()
        shifted = window.failures(records, [pair(bad=True)] * (CHAIN - 2), estimate_shift=1).mean()
        self.assertLess(aware, 0.85 * ordinary)
        self.assertGreater(shifted, ordinary)


if __name__ == "__main__":
    unittest.main()
