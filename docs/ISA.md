# QuISA instruction set reference (version 0.1)

## Machine state

- Up to 32 qubits `q0`-`q31`, initialised to |0>.
- 32 one-bit classical registers `c0`-`c31`, initialised to 0.
- Instructions execute in order until `HALT` or the end of the stream; there are no branches.

## Word format

```
 31      26 25     21 20     16 15                0
+---------+---------+---------+------------------+
| opcode  |    a    |    b    |      imm16       |
+---------+---------+---------+------------------+
```

`a` is the first operand (a qubit). `b` is the second operand: a qubit for two-qubit gates,
a classical bit for `MEAS`, `CIFX` and `CIFZ`. `imm16` holds a rotation angle as an unsigned
fraction of 2*pi: `theta = imm16 * 2*pi / 65536`. Unused fields are zero.

## Instructions

| Mnemonic | Opcode | Operands | Effect |
|---|---|---|---|
| NOP | 0 | none | no operation |
| H | 1 | q | Hadamard |
| X, Y, Z | 2, 3, 4 | q | Pauli gates |
| S, SDG | 5, 6 | q | diag(1, i) and its inverse |
| T, TDG | 7, 8 | q | diag(1, e^{i pi/4}) and its inverse |
| RX, RY, RZ | 9, 10, 11 | q, angle | rotation exp(-i theta P / 2) |
| CNOT | 12 | control, target | controlled-NOT |
| CZ | 13 | qa, qb | controlled-Z (symmetric) |
| SWAP | 14 | qa, qb | exchange two qubits |
| MEAS | 15 | q, c | measure q in the Z basis, store the result in c, collapse the state |
| CIFX | 16 | q, c | apply X to q if c = 1 |
| CIFZ | 17 | q, c | apply Z to q if c = 1 |
| HALT | 63 | none | stop |

## Assembly syntax

One instruction per line. Operands are separated by commas or spaces. Registers may be
written `q3`, `c0` or as bare numbers. `#` starts a comment. Angles are decimal numbers or
simple expressions using `pi`, for example `pi/2` or `-3*pi/4`.
