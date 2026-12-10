"""Instruction set definition and 32-bit word encoding.

Word layout (most significant bit first)::

    31      26 25     21 20     16 15                0
    +---------+---------+---------+------------------+
    | opcode  |   a     |   b     |      imm16       |
    +---------+---------+---------+------------------+

``a`` is the first qubit operand, ``b`` the second qubit operand (or the classical bit
for MEAS / CIFX / CIFZ), and ``imm16`` the rotation angle as an unsigned fraction of 2*pi.
"""
from __future__ import annotations
import math
from typing import NamedTuple

class Spec(NamedTuple):
    opcode: int
    n_operands: int      # register operands (qubits / classical bits)
    has_angle: bool
    summary: str

OPCODES: dict[str, Spec] = {
    "NOP":  Spec(0, 0, False, "no operation"),
    "H":    Spec(1, 1, False, "Hadamard"),
    "X":    Spec(2, 1, False, "Pauli-X"),
    "Y":    Spec(3, 1, False, "Pauli-Y"),
    "Z":    Spec(4, 1, False, "Pauli-Z"),
    "S":    Spec(5, 1, False, "phase gate, diag(1, i)"),
    "SDG":  Spec(6, 1, False, "inverse phase gate"),
    "T":    Spec(7, 1, False, "pi/8 gate, diag(1, e^{i pi/4})"),
    "TDG":  Spec(8, 1, False, "inverse pi/8 gate"),
    "RX":   Spec(9, 1, True,  "rotation about X by angle"),
    "RY":   Spec(10, 1, True, "rotation about Y by angle"),
    "RZ":   Spec(11, 1, True, "rotation about Z by angle"),
    "CNOT": Spec(12, 2, False, "controlled-NOT (control, target)"),
    "CZ":   Spec(13, 2, False, "controlled-Z"),
    "SWAP": Spec(14, 2, False, "swap two qubits"),
    "MEAS": Spec(15, 2, False, "measure qubit into classical bit"),
    "CIFX": Spec(16, 2, False, "X on qubit if classical bit is 1"),
    "CIFZ": Spec(17, 2, False, "Z on qubit if classical bit is 1"),
    "HALT": Spec(63, 0, False, "stop execution"),
}
MNEMONICS = {s.opcode: m for m, s in OPCODES.items()}

MAX_REG = 31
ANGLE_STEPS = 1 << 16

def quantize_angle(theta: float) -> int:
    """Map an angle in radians to the 16-bit immediate (round to nearest step)."""
    return int(round((theta % (2 * math.pi)) / (2 * math.pi) * ANGLE_STEPS)) % ANGLE_STEPS

def dequantize_angle(imm: int) -> float:
    return imm * 2 * math.pi / ANGLE_STEPS

def encode(mnemonic: str, a: int = 0, b: int = 0, theta: float = 0.0) -> int:
    spec = OPCODES[mnemonic]
    for r in (a, b):
        if not 0 <= r <= MAX_REG:
            raise ValueError(f"register index {r} outside 0..{MAX_REG}")
    word = spec.opcode << 26
    if spec.n_operands >= 1:
        word |= a << 21
    if spec.n_operands >= 2:
        word |= b << 16
    if spec.has_angle:
        word |= quantize_angle(theta)
    return word

def decode(word: int) -> tuple[str, int, int, float]:
    op = (word >> 26) & 0x3F
    if op not in MNEMONICS:
        raise ValueError(f"illegal opcode {op} in word 0x{word:08x}")
    return MNEMONICS[op], (word >> 21) & 0x1F, (word >> 16) & 0x1F, dequantize_angle(word & 0xFFFF)
