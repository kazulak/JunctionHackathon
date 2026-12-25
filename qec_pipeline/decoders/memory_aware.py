"""Matching decoder for the no-reset repetition code that knows errors can persist.

Ordinary matching uses the same edge weights in every shot. Here the pair models of
`analysis/error_memory.py` first estimate, for each shot, how likely each qubit is in a bad state in
each round. Edges next to such a qubit become cheap in those rounds, because its results are nearly
random. The estimates use the same records as the matching and never the logical outcome.

It needs rates fitted to raw shots of the same device, so it is not in the decoder registry; see
`scripts/decode_with_memory.py`.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import pymatching
from scipy.sparse import csc_matrix

from qec_pipeline.analysis.error_memory import PairModel, chain_rates, pair_records


class MemoryAwareWindow:
    """The distance-`distance` code on data qubits `start` ... of a chain run with `chain` data qubits."""

    def __init__(self, chain: int, distance: int, start: int, rounds: int) -> None:
        self.chain, self.distance, self.start, self.rounds = chain, distance, start, rounds
        edges: dict[tuple[tuple[int, ...], bool], int] = {}
        self.edge_of = np.array([edges.setdefault(key, len(edges)) for key in self._mechanisms()])
        self.edges = list(edges)
        rows = [(node, column) for column, (nodes, _logical) in enumerate(edges) for node in nodes]
        shape = ((distance - 1) * (rounds + 1), len(edges))
        self.checks = csc_matrix((np.ones(len(rows), np.uint8), tuple(zip(*rows, strict=True))), shape=shape)
        self.logical = csc_matrix(np.array([[logical for _nodes, logical in edges]], np.uint8))

    def _mechanisms(self) -> Iterator[tuple[tuple[int, ...], bool]]:
        """(detectors, flips the logical value) in the order of `_probabilities`."""
        ancillas, last = range(self.distance - 1), self.rounds

        def key(nodes: list[tuple[int, int]], logical: bool = False) -> tuple[tuple[int, ...], bool]:
            return tuple(sorted(a * (last + 1) + t for a, t in nodes if a in ancillas)), logical

        for t in range(last + 1):  # data flip before round t; t = rounds is the final data readout
            for q in range(self.distance):
                yield key([(q - 1, t), (q, t)], q == 0)
        for t in range(last):  # data flip after the left ancilla of the pair has seen it, before the right one has
            for q in range(self.distance):
                yield key([(q - 1, t), (q, t + 1)], q == 0)
        for t in range(last):  # ancilla flip
            for a in ancillas:
                yield key([(a, t), (a, t + 1)])
        for t in range(last):  # wrong ancilla readout: without reset it shows again two rounds later
            for a in ancillas:
                yield key([(a, t), (a, min(t + 2, last))])

    def records(self, measurements: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(ancilla outcomes, detection events, raw logical value) of this window."""
        bits = np.asarray(measurements).astype(np.uint8)
        first, count = self.start, self.distance
        ancilla = bits[:, : -self.chain].reshape(len(bits), self.rounds, -1)[:, :, first : first + count - 1]
        data = bits[:, bits.shape[1] - self.chain + first :][:, :count]
        padded = np.pad(ancilla, ((0, 0), (2, 0), (0, 0)))
        final = data[:, :-1] ^ data[:, 1:] ^ padded[:, -1] ^ padded[:, -2]
        events = np.concatenate([padded[:, 2:] ^ padded[:, :-2], final[:, None]], axis=1)
        return ancilla, events.transpose(0, 2, 1).reshape(len(bits), -1), data[:, 0]

    def failures(
        self, measurements: np.ndarray, pairs: list[dict[str, float]], use_memory: bool = True, estimate_shift: int = 0
    ) -> np.ndarray:
        """Logical failure per shot. `pairs`: fitted probabilities of every ancilla pair of the chain.

        `use_memory=False` is ordinary matching with the fitted rates. `estimate_shift` gives each shot
        the bad-state estimates of another one, a control that must remove the benefit.
        """
        pairs = pairs[self.start : self.start + self.distance - 2]
        ancilla, events, raw = self.records(measurements)
        if use_memory:
            weights = self._weights(self._probabilities(pairs, ancilla, self._bad(measurements, pairs, estimate_shift)))
            predicted = np.array(
                [self._matching(weight).decode(event)[0] for weight, event in zip(weights, events, strict=True)]
            )
        else:
            weights = self._weights(self._probabilities(pairs, None, None))
            predicted = self._matching(weights[0]).decode_batch(events)[:, 0]
        return predicted != raw

    def _matching(self, weights: np.ndarray) -> pymatching.Matching:
        return pymatching.Matching(self.checks, weights=weights, faults_matrix=self.logical)

    def _weights(self, probabilities: np.ndarray) -> np.ndarray:
        """Log-odds per edge; mechanisms with the same effect are combined."""
        logs = np.log1p(-2 * np.clip(probabilities, 1e-7, 0.49))
        total = np.zeros((len(logs), len(self.edges)))
        for mechanism, edge in enumerate(self.edge_of):
            total[:, edge] += logs[:, mechanism]
        combined = 0.5 * (1 - np.exp(total))
        return np.log((1 - combined) / combined)

    def _bad(self, measurements: np.ndarray, pairs: list[dict[str, float]], shift: int) -> list[np.ndarray]:
        """Chance per shot, round and qubit: data qubit bad, ancilla bad, data qubit recovered, ancilla recovered."""
        both = [
            PairModel.bad_probabilities(p, *pair_records(measurements, self.chain, self.start + index))
            for index, p in enumerate(pairs)
        ]
        result = []
        for values in zip(*both, strict=True):  # bad, then recovered; one array per pair
            data = [values[0][..., 0], *(value[..., 1] for value in values), values[-1][..., 2]]
            inner = [(right[..., 3] + left[..., 4]) / 2 for left, right in zip(values, values[1:], strict=False)]
            ancilla = [values[0][..., 3], *inner, values[-1][..., 4]]
            result += [np.roll(np.stack(columns, axis=-1), shift, axis=0) for columns in (data, ancilla)]
        return result

    def _probabilities(
        self, pairs: list[dict[str, float]], ancilla: np.ndarray | None, bad: list[np.ndarray] | None
    ) -> np.ndarray:
        """Probability per shot and mechanism."""
        rates = chain_rates(pairs)
        if ancilla is None or bad is None:  # same for all shots; ancillas are in 1 about a quarter of the time
            shape = (1, self.rounds, self.distance - 1)
            flip = np.broadcast_to(0.75 * rates["flip_from_0"] + 0.25 * rates["flip_from_1"], shape)
            read = np.broadcast_to(0.75 * rates["read_0_as_1"] + 0.25 * rates["read_1_as_0"], shape)
        else:  # an ancilla now read as 0 can only have flipped from 1, and the other way round
            shape = ancilla.shape
            flip = np.where(ancilla == 0, rates["flip_from_1"], rates["flip_from_0"])
            read = np.where(ancilla == 1, rates["read_0_as_1"], rates["read_1_as_0"])
        shots = shape[0]
        before = np.broadcast_to(rates["flip_before"], (shots, self.rounds, self.distance)).copy()
        between = np.broadcast_to(rates["flip_between"], before.shape)
        final = np.broadcast_to(rates["read_data"], (shots, 1, self.distance)).copy()
        if bad is not None:
            bad_data, bad_ancilla, data_back, ancilla_back = bad
            for random in (bad_data[..., :-1], bad_data[..., 1:], ancilla_back):
                flip = _either(flip, random / 2)
            read = read * (1 - bad_ancilla) + bad_ancilla / 2
            before = _either(before, data_back / 2)
            before[..., :-1] = _either(before[..., :-1], rates["scramble"] * bad_ancilla)
            before[..., 1:] = _either(before[..., 1:], rates["scramble"] * bad_ancilla)
            final[:, 0] = _either(final[:, 0], bad_data[:, -1] / 2)
        parts = (np.concatenate([before, final], axis=1), between, flip, read)
        return np.concatenate([part.reshape(shots, -1) for part in parts], axis=1)


def _either(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """Probability that exactly one of two independent flips happens."""
    return first * (1 - second) + second * (1 - first)
