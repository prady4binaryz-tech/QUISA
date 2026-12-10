"""State-vector simulator that executes QuISA instruction words."""
from __future__ import annotations
import numpy as np
from .isa import decode

_S2 = 1 / np.sqrt(2)
SINGLE = {
    "H": np.array([[1, 1], [1, -1]], dtype=complex) * _S2,
    "X": np.array([[0, 1], [1, 0]], dtype=complex),
    "Y": np.array([[0, -1j], [1j, 0]]),
    "Z": np.diag([1, -1]).astype(complex),
    "S": np.diag([1, 1j]),
    "SDG": np.diag([1, -1j]),
    "T": np.diag([1, np.exp(1j * np.pi / 4)]),
    "TDG": np.diag([1, np.exp(-1j * np.pi / 4)]),
}
TWO = {  # basis order |q_a q_b>, a = first operand
    "CNOT": np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=complex),
    "CZ": np.diag([1, 1, 1, -1]).astype(complex),
    "SWAP": np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=complex),
}

def rotation(kind: str, t: float) -> np.ndarray:
    c, s = np.cos(t / 2), np.sin(t / 2)
    if kind == "RX":
        return np.array([[c, -1j * s], [-1j * s, c]])
    if kind == "RY":
        return np.array([[c, -s], [s, c]], dtype=complex)
    return np.diag([np.exp(-1j * t / 2), np.exp(1j * t / 2)])

class Simulator:
    """Dense state vector of ``n`` qubits; qubit 0 is the least-significant bit of the index.

    Gates are applied by viewing the vector as an n-axis tensor of shape (2,)*n and
    contracting the gate with the target axes, so no 2**n x 2**n matrix is ever built.
    ``p1`` and ``p2`` are depolarising probabilities after one- and two-qubit gates; an error
    is a random Pauli on each qubit of the gate (Monte Carlo trajectory model).
    """

    def __init__(self, n_qubits: int, seed: int | None = 0, p1: float = 0.0, p2: float = 0.0):
        if not 1 <= n_qubits <= 28:
            raise ValueError("n_qubits must be between 1 and 28")
        self.n = n_qubits
        self.rng = np.random.default_rng(seed)
        self.p1, self.p2 = p1, p2
        self.reset()

    def reset(self) -> None:
        self.state = np.zeros(2 ** self.n, dtype=complex)
        self.state[0] = 1.0
        self.creg = [0] * 32
        self.gate_count = 0
        self._layer = [0] * self.n

    def _axis(self, q: int) -> int:
        if q >= self.n:
            raise IndexError(f"qubit q{q} does not exist in a {self.n}-qubit machine")
        return self.n - 1 - q

    def _apply1(self, u: np.ndarray, q: int) -> None:
        ax = self._axis(q)
        t = np.tensordot(u, self.state.reshape((2,) * self.n), axes=([1], [ax]))
        self.state = np.moveaxis(t, 0, ax).reshape(-1)

    def _apply2(self, u: np.ndarray, qa: int, qb: int) -> None:
        aa, ab = self._axis(qa), self._axis(qb)
        t = np.tensordot(u.reshape(2, 2, 2, 2), self.state.reshape((2,) * self.n), axes=([2, 3], [aa, ab]))
        self.state = np.moveaxis(t, [0, 1], [aa, ab]).reshape(-1)

    def _depolarise(self, qubits, p: float) -> None:
        if p > 0 and self.rng.random() < p:
            for q in qubits:
                self._apply1(SINGLE["XYZ"[self.rng.integers(3)]], q)

    def _measure(self, q: int, cbit: int) -> None:
        ax = self._axis(q)
        t = self.state.reshape((2,) * self.n)
        p1 = float(np.sum(np.abs(np.take(t, 1, axis=ax)) ** 2))
        bit = int(self.rng.random() < p1)
        keep = np.zeros(2)
        keep[bit] = 1 / np.sqrt(p1 if bit else 1 - p1)
        shape = [1] * self.n
        shape[ax] = 2
        self.state = (t * keep.reshape(shape)).reshape(-1)
        self.creg[cbit] = bit

    def run(self, words) -> "Simulator":
        for word in map(int, words):
            mnem, a, b, theta = decode(word)
            if mnem == "HALT":
                break
            if mnem == "NOP":
                continue
            self.gate_count += 1
            if mnem in SINGLE:
                self._apply1(SINGLE[mnem], a); self._depolarise([a], self.p1); self._layer[a] += 1
            elif mnem in ("RX", "RY", "RZ"):
                self._apply1(rotation(mnem, theta), a); self._depolarise([a], self.p1); self._layer[a] += 1
            elif mnem in TWO:
                self._apply2(TWO[mnem], a, b); self._depolarise([a, b], self.p2)
                self._layer[a] = self._layer[b] = max(self._layer[a], self._layer[b]) + 1
            elif mnem == "MEAS":
                self._measure(a, b)
            elif mnem == "CIFX" and self.creg[b]:
                self._apply1(SINGLE["X"], a)
            elif mnem == "CIFZ" and self.creg[b]:
                self._apply1(SINGLE["Z"], a)
        return self

    def probabilities(self) -> np.ndarray:
        return np.abs(self.state) ** 2

    def sample(self, shots: int) -> dict[str, int]:
        """Sample computational-basis outcomes from the current state (q_{n-1}...q_0)."""
        p = self.probabilities()
        idx = self.rng.choice(len(self.state), size=shots, p=p / p.sum())
        out: dict[str, int] = {}
        for i in idx:
            key = format(int(i), f"0{self.n}b")
            out[key] = out.get(key, 0) + 1
        return dict(sorted(out.items()))

    @property
    def depth(self) -> int:
        return max(self._layer)
