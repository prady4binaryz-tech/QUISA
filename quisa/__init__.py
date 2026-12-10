"""QuISA: a minimal quantum instruction set architecture with an assembler and a state-vector simulator."""
from .isa import OPCODES, MNEMONICS, encode, decode, quantize_angle, dequantize_angle
from .assembler import assemble, disassemble, qubits_used, AssemblyError
from .simulator import Simulator

__all__ = ["OPCODES", "MNEMONICS", "encode", "decode", "quantize_angle", "dequantize_angle",
           "assemble", "disassemble", "qubits_used", "AssemblyError", "Simulator"]
__version__ = "0.1.0"
