# QuISA

A minimal quantum instruction set architecture with an assembler, a disassembler and a
state-vector simulator, written in Python with NumPy. Course project for CS F316
(Quantum Architecture & Programming), BITS Pilani, Dubai Campus, 2026-27.

Authors: Akshat Saxena (2024A7PS0319U), Pradyun Kumar Sinha (2024A7PS0323U).

## Layout

| Path | Contents |
|---|---|
| `quisa/isa.py` | opcode table, 32-bit word encoding and decoding, angle quantisation |
| `quisa/assembler.py` | assembler with line-numbered errors, disassembler, `qubits_used` |
| `quisa/simulator.py` | state-vector simulator, measurement, classical feed-forward, depolarising noise |
| `quisa/circuits.py` | generators for Deutsch-Jozsa and Grover programs |
| `programs/` | sample `.qsa` assembly programs |
| `tests/` | pytest suite with an independent dense-matrix reference and an optional Qiskit cross-check |
| `benchmarks/run_experiments.py` | regenerates every number and figure in the report |
| `docs/ISA.md` | instruction set reference |

## Setup

Python 3.10 or newer is required.

```
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install qiskit                 # optional, enables the Qiskit cross-check test
```

## Usage

```
python -m quisa asm programs/bell.qsa             # print the encoded words
python -m quisa disasm programs/bell.qsa          # round trip back to text
python -m quisa run programs/bell.qsa --shots 1000
python -m quisa run programs/grover3_marked101_k2.qsa --p2 0.01   # with gate noise
```

From Python:

```python
from quisa import assemble, Simulator
sim = Simulator(2).run(assemble("H q0\nCNOT q0, q1"))
print(sim.probabilities())     # [0.5 0.  0.  0.5]
```

## Tests and experiments

```
python -m pytest                          # 56 tests, plus 1 Qiskit test if qiskit is installed
python benchmarks/run_experiments.py      # writes results/results.json and results/fig_*.png
```

## Conventions

Qubit 0 is the least-significant bit of the basis-state index, which matches Qiskit's
little-endian ordering. Printed bit strings read q(n-1) ... q0 from left to right.
Rotation angles are stored as 16-bit fractions of 2*pi (step about 9.6e-5 rad).

## Limitations

Programs are straight-line (no branches or loops). Noise is gate-level depolarising only.
The simulator stores the full state vector, so memory doubles with every qubit
(16 bytes per amplitude; 28 qubits is the enforced ceiling).
