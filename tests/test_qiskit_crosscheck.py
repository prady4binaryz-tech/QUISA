"""Cross-check against Qiskit. Skipped automatically when qiskit is not installed."""
import numpy as np
import pytest
qiskit = pytest.importorskip("qiskit")
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from quisa import assemble, Simulator, quantize_angle, dequantize_angle

_NAMES = {"CNOT": "cx", "CZ": "cz", "SWAP": "swap", "SDG": "sdg", "TDG": "tdg"}

def _qiskit_state(n, ops):
    qc = QuantumCircuit(n)
    for name, qs, ang in ops:
        getattr(qc, _NAMES.get(name, name.lower()))(*(([ang] if ang is not None else []) + list(qs)))
    return Statevector(qc).data

def test_random_circuits_agree_with_qiskit():
    rng = np.random.default_rng(5)
    for _ in range(40):
        n = int(rng.integers(2, 6)); ops, lines = [], []
        for _ in range(30):
            r = rng.random()
            if r < 0.5:
                g, q = ["H", "X", "Y", "Z", "S", "SDG", "T", "TDG"][rng.integers(8)], int(rng.integers(n))
                ops.append((g, [q], None)); lines.append(f"{g} q{q}")
            elif r < 0.75:
                g, q = ["RX", "RY", "RZ"][rng.integers(3)], int(rng.integers(n))
                ang = dequantize_angle(quantize_angle(rng.uniform(0, 2 * np.pi)))
                ops.append((g, [q], ang)); lines.append(f"{g} q{q}, {ang!r}")
            else:
                g = ["CNOT", "CZ", "SWAP"][rng.integers(3)]
                a, b = (int(x) for x in rng.choice(n, 2, replace=False))
                ops.append((g, [a, b], None)); lines.append(f"{g} q{a}, q{b}")
        mine = Simulator(n).run(assemble("\n".join(lines))).state
        assert np.allclose(mine, _qiskit_state(n, ops), atol=1e-10)
