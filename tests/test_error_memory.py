"""Persistent errors: the pair model must find planted bad states, and nothing when there are none."""

from __future__ import annotations

import unittest

import numpy as np
import stim

from qec_pipeline.analysis.error_memory import (
    MODELS,
    PairModel,
    chain_rates,
    lag_covariances,
    pair_records,
    simulate_chain,
)
from qec_pipeline.codes import build_code_circuit
from tests.helpers import NO_NOISE

DISTANCE, ROUNDS = 4, 12


def rates(distance: int = DISTANCE, **changed: float) -> dict[str, np.ndarray]:
    """Rates of a uniform chain without bad states, except for the ones given."""
    fit = PairModel("none").parameters(PairModel("none").start)
    return chain_rates([fit] * (distance - 2)) | {key: np.array(value) for key, value in changed.items()}


def circuit() -> stim.Circuit:
    code = {"family": "repetition_code", "distance": DISTANCE, "rounds": ROUNDS, "mid_circuit_reset": "none"}
    return build_code_circuit(code, NO_NOISE, "memory_z")[0]


def events(measurements: np.ndarray) -> np.ndarray:
    return circuit().compile_m2d_converter().convert(measurements=measurements, separate_observables=True)[0]


class ErrorMemoryTest(unittest.TestCase):
    def test_matrices_are_probabilities_and_gradient_is_exact(self) -> None:
        data = [pair_records(simulate_chain(rates(data_enter=0.01, data_leave=0.1), ROUNDS, 60), DISTANCE, 0)]
        for name in MODELS:
            model = PairModel(name)
            x = model.start + 0.3
            step, readout, parities, start = model.matrices(model.parameters(x))
            np.testing.assert_allclose(step.sum(axis=1), 1)
            np.testing.assert_allclose(readout.sum(axis=0), 1)
            np.testing.assert_allclose(parities.sum(axis=0), 1)
            self.assertGreaterEqual(min(step.min(), readout.min(), parities.min(), start.min()), 0)
            gradient = model.loss(x, data)[1]
            for index in range(0, len(x), 5):
                shift = 1e-4 * np.eye(len(x))[index]
                numeric = (model.loss(x + shift, data)[0] - model.loss(x - shift, data)[0]) / 2e-4
                self.assertAlmostEqual(gradient[index], numeric, places=3)

    def test_simulator_without_bad_states_matches_stim(self) -> None:
        flip, between, ancilla, read = 0.03, 0.02, 0.015, 0.01
        expected = stim.Circuit()
        data, ancillas = range(0, 2 * DISTANCE - 1, 2), range(1, 2 * DISTANCE - 1, 2)
        for _round in range(ROUNDS):
            expected.append("X_ERROR", data, flip)
            expected.append("CX", [qubit for q in ancillas for qubit in (q - 1, q)])
            expected.append("X_ERROR", data, between)
            expected.append("CX", [qubit for q in ancillas for qubit in (q + 1, q)])
            expected.append("X_ERROR", ancillas, ancilla)
            expected.append("M", ancillas, read)
        expected.append("M", data, read)
        uniform = rates(flip_before=np.full(DISTANCE, flip), flip_between=between, start_error=0, read_data=read)
        uniform |= {"flip_from_0": ancilla, "flip_from_1": ancilla, "read_0_as_1": read, "read_1_as_0": read}
        shots = 40000
        ours = events(simulate_chain(uniform, ROUNDS, shots, seed=1)).mean(axis=0)
        stims = events(expected.compile_sampler(seed=1).sample(shots)).mean(axis=0)
        self.assertLess(np.abs(ours - stims).max(), 5 * np.sqrt(2 * 0.1 / shots))

    def test_lag_covariance_sees_persistent_errors(self) -> None:
        def covariance(**changed: float) -> tuple[float, float]:
            return lag_covariances(circuit(), events(simulate_chain(rates(**changed), ROUNDS, 6000, seed=2)))

        value, error = covariance(flip_from_0=0.015, flip_from_1=0.015, read_0_as_1=0.01, read_1_as_0=0.01)
        self.assertLess(abs(value), 3 * error)  # nothing depends on the state
        decay, error = covariance()  # ancillas flip more often from 1: a weak effect
        self.assertGreater(decay, 3 * error)
        self.assertGreater(covariance(data_enter=0.01, data_leave=0.1)[0], 3 * decay)

    def check_best_model(self, truth: str, **planted: float) -> None:
        records = simulate_chain(rates(**planted), ROUNDS, 2400, seed=3)
        seen, unseen = ([pair_records(records, DISTANCE, 0, slice(k, None, 2))] for k in (0, 1))
        loss = {}
        for name in ("none", "bad data qubits", "bad ancillas"):
            model = PairModel(name)
            loss[name] = model.loss(model.fit(seen, max_iterations=20), unseen)[0]
        others = min(value for name, value in loss.items() if name != truth)
        # Without bad states the larger models may tie, but must not win clearly.
        self.assertGreater(others - loss[truth], -3 if truth == "none" else 5, loss)

    def test_held_out_shots_find_no_bad_state_without_one(self) -> None:
        self.check_best_model("none")

    def test_held_out_shots_find_bad_data_qubits(self) -> None:
        self.check_best_model("bad data qubits", data_enter=0.012, data_leave=0.1)

    def test_held_out_shots_find_bad_ancillas(self) -> None:
        self.check_best_model("bad ancillas", anc_enter=0.012, anc_leave=0.1, anc_bad_reads_1=0.9)


if __name__ == "__main__":
    unittest.main()
