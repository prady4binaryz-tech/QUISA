"""Independent dense-matrix reference simulator used only for testing.

It builds full 2**n x 2**n operators with Kronecker products and shares no code with
quisa.simulator.
"""
import numpy as np

I2 = np.eye(2)

def _lift1(n, u, q):
    m = np.array([[1.0]], dtype=complex)
    for k in range(n - 1, -1, -1):
        m = np.kron(m, u if k == q else I2)
    return m

def _perm(n, f):
    m = np.zeros((2 ** n, 2 ** n), dtype=complex)
    for i in range(2 ** n):
        m[f(i), i] = 1
    return m

def apply(n, psi, name, qubits, gate=None):
    if gate is not None:
        return _lift1(n, gate, qubits[0]) @ psi
    a, b = qubits
    if name == "CNOT":
        return _perm(n, lambda i: i ^ (1 << b) if (i >> a) & 1 else i) @ psi
    if name == "CZ":
        return np.array([-1 if (i >> a) & 1 and (i >> b) & 1 else 1 for i in range(2 ** n)]) * psi
    if name == "SWAP":
        def f(i):
            ba, bb = (i >> a) & 1, (i >> b) & 1
            return (i & ~(1 << a) & ~(1 << b)) | (ba << b) | (bb << a)
        return _perm(n, f) @ psi
    raise ValueError(name)
