"""Errors that persist over many rounds: a direct test, and a model of qubits in a temporary bad state.

`lag_covariances` needs no fit: for errors that are independent of each other and of the qubits'
state, detections of one check three or more rounds apart are uncorrelated. Without reset, an
ancilla that flips more often from 1 than from 0 (energy decay) also correlates them, but weakly.

The model describes the no-reset repetition code (`codes/repetition_code.py`). Besides ordinary
errors, a qubit can enter a bad state and leave it some rounds later. A bad data qubit gives both
neighbouring checks random results. A bad ancilla reports 1 with a fixed probability, and can
flip ("scramble") its data qubits. `PairModel` is the exact likelihood of two neighbouring
ancillas, so models are compared on shots they were not fitted to; `simulate_chain` draws shots
of the whole chain from the fitted rates. Leakage out of the qubit states acts this way, but the
model only describes the effect, not its cause.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import stim
from scipy.optimize import minimize

ORDINARY = {  # start values of the fit, all probabilities per round
    "flip_left": 0.015, "flip_shared_before": 0.015, "flip_shared_between": 0.008, "flip_right": 0.02,
    "anc1_flip_from_0": 0.01, "anc1_flip_from_1": 0.02, "anc2_flip_from_0": 0.01, "anc2_flip_from_1": 0.02,
    "anc1_read_0_as_1": 0.005, "anc1_read_1_as_0": 0.01, "anc2_read_0_as_1": 0.005, "anc2_read_1_as_0": 0.01,
    "read_left": 0.01, "read_shared": 0.01, "read_right": 0.01, "start_error": 0.003,
}  # fmt: skip
BAD_ANCILLA = {
    "anc1_enter": 0.002, "anc2_enter": 0.002, "anc1_leave": 0.15, "anc2_leave": 0.15,
    "anc1_bad_reads_1": 0.9, "anc2_bad_reads_1": 0.9,
}  # fmt: skip
BAD_DATA = {"left_enter": 0.002, "shared_enter": 0.002, "right_enter": 0.002, "outer_leave": 0.08, "shared_leave": 0.08}
MODELS: dict[str, dict[str, float]] = {
    "none": ORDINARY,
    "bad ancillas": ORDINARY | BAD_ANCILLA,
    "bad data qubits": ORDINARY | BAD_DATA,
    "both": ORDINARY | BAD_ANCILLA | BAD_DATA,
    "both, ancillas scramble": ORDINARY | BAD_ANCILLA | BAD_DATA | {"scramble": 0.2},
}
OFF = dict.fromkeys(BAD_ANCILLA | BAD_DATA, 0.0) | {"scramble": 0.0}
UP_TO_ONE = ("leave", "reads_1")  # these probabilities may reach 1, all others at most 1/2
ENTER = ("left_enter", "shared_enter", "right_enter", "anc1_enter", "anc2_enter")

# Hidden state of a pair: which qubit is bad (0 none, 1 left data, 2 shared data, 3 right data,
# 4 ancilla 1, 5 ancilla 2; two at once are neglected), both check values, both ancilla values.
BAD, CHECK1, CHECK2, ANC1, ANC2 = (x.ravel() for x in np.indices((6, 2, 2, 2, 2)))
STATES = np.arange(96)


def lag_covariances(
    circuit: stim.Circuit, events: np.ndarray, separation: int = 0, min_lag: int = 3, max_lag: int | None = None
) -> tuple[float, float]:
    """Mean covariance (and standard error) of detections `min_lag` (at least 1) or more rounds apart.

    `separation` 0 compares each check with itself (any code); n > 0 compares checks n ancillas
    apart on a repetition-code chain. The first and last detector of each check are left out.
    """
    checks: dict[tuple, dict[float, int]] = {}
    for index, (*position, time) in circuit.get_detector_coordinates().items():
        checks.setdefault(tuple(position), {})[time] = index
    centred = events - events.mean(axis=0)
    products = []
    for position, times in checks.items():
        other = checks.get((position[0] + 2 * separation, *position[1:]), {}) if separation else times
        for first, second in ((times, other), (other, times)) if separation else ((times, times),):
            for time, index in list(first.items())[1:-1]:
                for later, partner in list(second.items())[1:-1]:
                    if min_lag <= later - time <= (max_lag or np.inf):
                        products.append(centred[:, index] * centred[:, partner])
    if not products:
        return float("nan"), float("nan")
    per_shot = np.mean(products, axis=0)
    return float(per_shot.mean()), float(per_shot.std() / np.sqrt(len(per_shot)))


def _flip(probability: np.ndarray | float, *bits: str) -> np.ndarray:
    """Transition matrix that flips the named bits together with the given probability."""
    values = {"check1": CHECK1, "check2": CHECK2, "anc1": ANC1, "anc2": ANC2}
    values |= {bit: 1 - values[bit] for bit in bits}
    matrix = np.diag(1.0 - probability * np.ones(96))
    matrix[STATES, _index(BAD, *values.values())] += probability * np.ones(96)
    return matrix


def _index(bad, check1, check2, anc1, anc2):
    return 16 * bad + 8 * check1 + 4 * check2 + 2 * anc1 + anc2


class PairModel:
    """Likelihood of the records of two neighbouring ancillas and their final data parities."""

    def __init__(self, name: str) -> None:
        self.names = list(MODELS[name])
        start = np.array(list(MODELS[name].values())) / self._limits()
        self.start = np.log(start / (1 - start))

    def _limits(self) -> np.ndarray:
        return np.array([1.0 if name.endswith(UP_TO_ONE) else 0.5 for name in self.names])

    def parameters(self, x: np.ndarray) -> dict[str, float]:
        values = OFF | dict(zip(self.names, (self._limits() / (1 + np.exp(-x))).tolist(), strict=True))
        excess = max(1.0, sum(values[name] for name in ENTER) / 0.3)  # keeps the chance of staying good positive
        return values | {name: values[name] / excess for name in ENTER}

    @staticmethod
    def matrices(p: dict[str, float]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """(one round, ancilla readout, final data parities, start state)."""
        step = np.zeros((96, 96))
        good = STATES[BAD == 0]
        step[good, good] = 1 - sum(p[name] for name in ENTER)
        leave = ("outer_leave", "shared_leave", "outer_leave", "anc1_leave", "anc2_leave")
        for bad, (enter, back) in enumerate(zip(ENTER, leave, strict=True), start=1):
            here = good + 16 * bad
            step[good, here] = p[enter]
            step[here, here] = 1 - p[back]
            if bad <= 3:  # the data qubit returns in a random state
                flipped = _index(0, CHECK1[good] ^ (bad < 3), CHECK2[good] ^ (bad > 1), ANC1[good], ANC2[good])
                step[here, good] += p[back] / 2
                step[here, flipped] += p[back] / 2
            else:  # the ancilla returns in state 1
                anc1, anc2 = (1, ANC2[good]) if bad == 4 else (ANC1[good], 1)
                step[here, _index(0, CHECK1[good], CHECK2[good], anc1, anc2)] += p[back]
        for probability, bits in (
            (p["flip_left"], ("check1",)),
            (p["flip_shared_before"], ("check1", "check2")),
            (p["flip_right"], ("check2",)),
            (np.where(BAD == 4, p["scramble"], 0.0), ("check1",)),
            (np.where(BAD >= 4, p["scramble"], 0.0), ("check1", "check2")),
            (np.where(BAD == 5, p["scramble"], 0.0), ("check2",)),
            (np.where((BAD == 2) | (BAD == 3), 0.5, CHECK2), ("anc2",)),  # ancilla 2 meets the shared qubit first
            (p["flip_shared_between"], ("check1", "check2")),
            (np.where((BAD == 1) | (BAD == 2), 0.5, CHECK1), ("anc1",)),
            (np.where(ANC1 == 1, p["anc1_flip_from_1"], p["anc1_flip_from_0"]), ("anc1",)),
            (np.where(ANC2 == 1, p["anc2_flip_from_1"], p["anc2_flip_from_0"]), ("anc2",)),
        ):
            step = step @ _flip(probability, *bits)

        ones = []
        for name, bad, value in (("anc1", 4, ANC1), ("anc2", 5, ANC2)):
            normal = np.where(value == 1, 1 - p[f"{name}_read_1_as_0"], p[f"{name}_read_0_as_1"])
            ones.append(np.where(BAD == bad, p[f"{name}_bad_reads_1"], normal))
        readout = np.array([first * second for first in (1 - ones[0], ones[0]) for second in (1 - ones[1], ones[1])])

        final = _flip(np.where(BAD == 1, 0.5, p["read_left"]), "check1")
        final = final @ _flip(np.where(BAD == 2, 0.5, p["read_shared"]), "check1", "check2")
        final = final @ _flip(np.where(BAD == 3, 0.5, p["read_right"]), "check2")
        parities = np.array([final[:, (CHECK1 == a) & (CHECK2 == b)].sum(axis=1) for a in (0, 1) for b in (0, 1)])

        start = np.zeros(96)
        start[0] = (1 - p["start_error"]) ** 2
        start[[1, 2]] = p["start_error"]
        return step, readout, parities, start

    def loss(self, x: np.ndarray, data: list[tuple[np.ndarray, np.ndarray]]) -> tuple[float, np.ndarray]:
        """Negative log-likelihood and its gradient (forward-backward pass)."""
        step, readout, parities, start = self.matrices(self.parameters(x))
        slopes = [np.zeros_like(matrix) for matrix in (step, readout, parities, start)]
        total = 0.0
        for records, final in data:
            before = [np.tile(start, (len(records), 1))]
            moved, norms = [], []
            for observed in records.T:
                moved.append(before[-1] @ step)
                joint = moved[-1] * readout[observed]
                norms.append(joint.sum(axis=1, keepdims=True))
                before.append(joint / norms[-1])
            last = (before[-1] * parities[final]).sum(axis=1, keepdims=True)
            total -= sum(np.log(norm).sum() for norm in (*norms, last))
            after = parities[final] / last
            for value in range(4):
                slopes[2][value] -= (before[-1] / last)[final == value].sum(axis=0)
            for round_index in range(records.shape[1] - 1, -1, -1):
                observed, weight = records[:, round_index], after / norms[round_index]
                for value in range(4):
                    slopes[1][value] -= (moved[round_index] * weight)[observed == value].sum(axis=0)
                weight = readout[observed] * weight
                slopes[0] -= before[round_index].T @ weight
                after = weight @ step.T
            slopes[3] -= after.sum(axis=0)

        gradient, shift = np.zeros(len(x)), 1e-5
        for index, unit in enumerate(np.eye(len(x))):
            up, down = (self.matrices(self.parameters(x + sign * shift * unit)) for sign in (1, -1))
            changes = (((a - b) * slope).sum() for a, b, slope in zip(up, down, slopes, strict=True))
            gradient[index] = sum(changes) / (2 * shift)
        return float(total), gradient

    @classmethod
    def bad_probabilities(
        cls, p: dict[str, float], records: np.ndarray, final: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Chance per shot, round and qubit that the qubit is bad, and that it has just recovered.

        Uses all rounds of the shot. Last axis: left, shared and right data qubit, ancilla 1, ancilla 2.
        """
        step, readout, parities, start = cls.matrices(p)
        before = [np.tile(start, (len(records), 1))]
        for observed in records.T:
            joint = (before[-1] @ step) * readout[observed]
            before.append(joint / joint.sum(axis=1, keepdims=True))
        bad = np.zeros((*records.shape, 5))
        recovered = np.zeros_like(bad)
        after = parities[final]
        for round_index in range(records.shape[1] - 1, -1, -1):
            joint = before[round_index + 1] * after
            joint /= joint.sum(axis=1, keepdims=True)
            bad[:, round_index] = joint.reshape(-1, 6, 16).sum(axis=2)[:, 1:]
            weight = readout[records[:, round_index]] * after
            weight /= ((before[round_index] @ step) * weight).sum(axis=1, keepdims=True)
            for qubit in range(5):
                here = slice(16 * (qubit + 1), 16 * (qubit + 2))
                arrived = before[round_index][:, here] @ step[here, :16]
                recovered[:, round_index, qubit] = (arrived * weight[:, :16]).sum(axis=1)
            after = weight @ step.T
        return bad, recovered

    def fit(self, data: list[tuple[np.ndarray, np.ndarray]], max_iterations: int = 120) -> np.ndarray:
        """Maximum likelihood with a weak pull towards the start values, which keeps unused rates finite."""

        def penalised(x: np.ndarray) -> tuple[float, np.ndarray]:
            value, gradient = self.loss(x, data)
            return value + 0.02 * float(np.sum((x - self.start) ** 2)), gradient + 0.04 * (x - self.start)

        bounds = [(-10, 8)] * len(self.start)
        options = {"maxiter": max_iterations}
        return minimize(penalised, self.start, jac=True, method="L-BFGS-B", bounds=bounds, options=options).x


def pair_records(
    measurements: np.ndarray, distance: int, pair: int, shots: slice = slice(None)
) -> tuple[np.ndarray, np.ndarray]:
    """Records of ancillas `pair` and `pair + 1` (2 bits per round) and their two final data parities."""
    bits = np.asarray(measurements)[shots].astype(int)
    ancillas = bits[:, :-distance].reshape(len(bits), -1, distance - 1)
    left, shared, right = bits[:, bits.shape[1] - distance + pair :][:, :3].T
    return 2 * ancillas[:, :, pair] + ancillas[:, :, pair + 1], 2 * (left ^ shared) + (shared ^ right)


def chain_rates(pairs: list[dict[str, float]]) -> dict[str, np.ndarray]:
    """Rates per qubit of the whole chain from the fits of all neighbouring ancilla pairs."""

    def data(left: str, shared: str, right: str) -> np.ndarray:
        return np.array([pairs[0][left], *(p[shared] for p in pairs), pairs[-1][right]])

    def ancilla(name: str) -> np.ndarray:  # inner ancillas belong to two pairs: average
        ones, twos = ([p[f"{anc}_{name}"] for p in pairs] for anc in ("anc1", "anc2"))
        return np.array([ones[0], *(np.add(ones[1:], twos[:-1]) / 2), twos[-1]])

    rates = {name: ancilla(name) for name in ("flip_from_0", "flip_from_1", "read_0_as_1", "read_1_as_0")}
    rates |= {f"anc_{name}": ancilla(name) for name in ("enter", "leave", "bad_reads_1")}
    between = [0.0, *(p["flip_shared_between"] for p in pairs), 0.0]
    return rates | {
        "flip_before": data("flip_left", "flip_shared_before", "flip_right"),
        "flip_between": np.array(between),
        "read_data": data("read_left", "read_shared", "read_right"),
        "data_enter": data("left_enter", "shared_enter", "right_enter"),
        "data_leave": data("outer_leave", "shared_leave", "outer_leave"),
        "scramble": np.array(np.mean([p["scramble"] for p in pairs])),
        "start_error": np.array(np.mean([p["start_error"] for p in pairs])),
    }


def simulate_chain(rates: dict[str, Any], rounds: int, shots: int, seed: int = 0) -> np.ndarray:
    """Measurement records of the no-reset repetition code, in the order of the hardware records."""
    rng = np.random.default_rng(seed)
    distance = len(rates["flip_before"])

    def chance(probability: Any, qubits: int) -> np.ndarray:
        return rng.random((shots, qubits)) < probability

    data = np.zeros((shots, distance), dtype=bool)
    bad_data = np.zeros_like(data)
    ancilla = chance(rates["start_error"], distance - 1)
    bad_ancilla = np.zeros_like(ancilla)
    records = []
    for _round in range(rounds):
        left = bad_data & chance(rates["data_leave"], distance)
        bad_data = np.where(bad_data, ~left, chance(rates["data_enter"], distance))
        data = np.where(left, chance(0.5, distance), data)
        left = bad_ancilla & chance(rates["anc_leave"], distance - 1)
        bad_ancilla = np.where(bad_ancilla, ~left, chance(rates["anc_enter"], distance - 1))
        ancilla = ancilla | left
        data ^= chance(rates["flip_before"], distance)
        data[:, :-1] ^= bad_ancilla & chance(rates["scramble"], distance - 1)
        data[:, 1:] ^= bad_ancilla & chance(rates["scramble"], distance - 1)
        ancilla ^= np.where(bad_data, chance(0.5, distance), data)[:, :-1]  # left neighbour first
        data ^= chance(rates["flip_between"], distance)
        ancilla ^= np.where(bad_data, chance(0.5, distance), data)[:, 1:]
        ancilla ^= chance(np.where(ancilla, rates["flip_from_1"], rates["flip_from_0"]), distance - 1)
        wrong = chance(np.where(ancilla, rates["read_1_as_0"], rates["read_0_as_1"]), distance - 1)
        records.append(np.where(bad_ancilla, chance(rates["anc_bad_reads_1"], distance - 1), ancilla ^ wrong))
    records.append(np.where(bad_data, chance(0.5, distance), data ^ chance(rates["read_data"], distance)))
    return np.column_stack(records)
