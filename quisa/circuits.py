"""Generators that emit QuISA assembly for standard algorithms."""
from __future__ import annotations

def ccz(a: int, b: int, c: int) -> str:
    """Doubly-controlled Z from CNOT, T and TDG (13 gates, 7 of them T/TDG)."""
    return "\n".join([
        f"CNOT q{b}, q{c}", f"TDG q{c}", f"CNOT q{a}, q{c}", f"T q{c}", f"CNOT q{b}, q{c}",
        f"TDG q{c}", f"CNOT q{a}, q{c}", f"T q{b}", f"T q{c}", f"CNOT q{a}, q{b}",
        f"T q{a}", f"TDG q{b}", f"CNOT q{a}, q{b}",
    ]) + "\n"

def grover3(marked: int, iterations: int) -> str:
    """Grover search over 3 qubits for basis state ``marked`` (0..7)."""
    if not 0 <= marked < 8:
        raise ValueError("marked must be in 0..7")
    flip = lambda: "".join(f"X q{q}\n" for q in range(3) if not (marked >> q) & 1)
    all3 = lambda g: "".join(f"{g} q{q}\n" for q in range(3))
    src = f"# Grover search, 3 qubits, marked state {marked:03b}, {iterations} iteration(s)\n" + all3("H")
    for _ in range(iterations):
        src += flip() + ccz(0, 1, 2) + flip()
        src += all3("H") + all3("X") + ccz(0, 1, 2) + all3("X") + all3("H")
    return src + "HALT\n"

def deutsch_jozsa(n: int, oracle: str) -> str:
    """Deutsch-Jozsa with n input qubits and ancilla q_n. ``oracle`` is assembly for U_f."""
    src = f"X q{n}\n" + "".join(f"H q{i}\n" for i in range(n + 1)) + oracle
    src += "".join(f"H q{i}\n" for i in range(n))
    return src + "HALT\n"
