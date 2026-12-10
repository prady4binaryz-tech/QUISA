import math
import numpy as np
import pytest
from quisa import assemble, disassemble, encode, decode, AssemblyError, quantize_angle, dequantize_angle

def test_encoding_fields():
    word = encode("CNOT", 1, 2)
    assert word == 0x30220000
    assert decode(word)[:3] == ("CNOT", 1, 2)

def test_angle_quantisation_error_bounded():
    step = 2 * math.pi / 65536
    for theta in np.linspace(0, 2 * math.pi, 1001):
        err = abs(dequantize_angle(quantize_angle(theta)) - theta % (2 * math.pi))
        assert min(err, 2 * math.pi - err) <= step / 2 + 1e-12

def test_assemble_disassemble_round_trip():
    src = "H q0\nRZ q1, pi/2\nCNOT q0, q1\nMEAS q1, c3\nCIFX q0, c3\nHALT"
    words = assemble(src)
    assert np.array_equal(assemble(disassemble(words)), words)

def test_comments_and_blank_lines_ignored():
    assert len(assemble("# header\n\nH q0   # trailing\n")) == 1

@pytest.mark.parametrize("bad, fragment", [
    ("FOO q0", "unknown mnemonic"),
    ("H q0, q1", "expects 1"),
    ("CNOT q0", "expects 2"),
    ("H q40", "out of range"),
    ("CNOT q1, q1", "distinct"),
    ("RX q0, __import__('os')", "bad angle"),
    ("H x", "bad operand"),
])
def test_assembler_rejects_bad_input(bad, fragment):
    with pytest.raises(AssemblyError) as exc:
        assemble("H q0\n" + bad)
    assert fragment in str(exc.value) and "line 2" in str(exc.value)

def test_illegal_opcode_rejected():
    with pytest.raises(ValueError):
        decode(40 << 26)
