"""Two-way assembler: source text <-> list of 32-bit instruction words."""
from __future__ import annotations
import ast, math, operator, re
import numpy as np
from .isa import OPCODES, MAX_REG, encode, decode

class AssemblyError(Exception):
    def __init__(self, line: int, message: str):
        super().__init__(f"line {line}: {message}")
        self.line = line

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}

def _eval_angle(text: str) -> float:
    """Evaluate a numeric expression that may contain `pi`; no other names are allowed."""
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id.lower() == "pi":
            return math.pi
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ValueError(text)
    return ev(ast.parse(text, mode="eval"))

_REG = re.compile(r"^[qc]?(\d+)$", re.IGNORECASE)
_CLASSICAL = ("MEAS", "CIFX", "CIFZ")

def assemble(source: str) -> np.ndarray:
    words = []
    for lineno, raw in enumerate(source.splitlines(), 1):
        line = raw.split("#")[0].strip()
        if not line:
            continue
        mnem, *args = re.split(r"[\s,]+", line)
        mnem = mnem.upper()
        if mnem not in OPCODES:
            raise AssemblyError(lineno, f"unknown mnemonic '{mnem}'")
        spec = OPCODES[mnem]
        expected = spec.n_operands + int(spec.has_angle)
        if len(args) != expected:
            raise AssemblyError(lineno, f"{mnem} expects {expected} operand(s), got {len(args)}")
        regs = []
        for tok in args[:spec.n_operands]:
            m = _REG.match(tok)
            if not m:
                raise AssemblyError(lineno, f"bad operand '{tok}'")
            idx = int(m.group(1))
            if idx > MAX_REG:
                raise AssemblyError(lineno, f"operand {idx} out of range 0..{MAX_REG}")
            regs.append(idx)
        if mnem in ("CNOT", "CZ", "SWAP") and regs[0] == regs[1]:
            raise AssemblyError(lineno, f"{mnem} needs two distinct qubits")
        theta = 0.0
        if spec.has_angle:
            try:
                theta = _eval_angle(args[-1])
            except (ValueError, SyntaxError, ZeroDivisionError):
                raise AssemblyError(lineno, f"bad angle '{args[-1]}'") from None
        words.append(encode(mnem, regs[0] if regs else 0, regs[1] if len(regs) > 1 else 0, theta))
    return np.array(words, dtype=np.uint32)

def qubits_used(words) -> int:
    """Smallest machine size (number of qubits) able to run the program."""
    top = -1
    for w in map(int, words):
        mnem, a, b, _ = decode(w)
        spec = OPCODES[mnem]
        if spec.n_operands >= 1:
            top = max(top, a)
        if spec.n_operands == 2 and mnem not in _CLASSICAL:
            top = max(top, b)
    return top + 1

def disassemble(words) -> str:
    lines = []
    for w in map(int, words):
        mnem, a, b, theta = decode(w)
        spec = OPCODES[mnem]
        ops = []
        if spec.n_operands >= 1:
            ops.append(f"q{a}")
        if spec.n_operands == 2:
            ops.append(f"c{b}" if mnem in _CLASSICAL else f"q{b}")
        if spec.has_angle:
            ops.append(f"{theta:.6f}")
        lines.append(mnem + (" " + ", ".join(ops) if ops else ""))
    return "\n".join(lines)
