import pathlib
import numpy as np
import pytest
from quisa import assemble, Simulator, circuits, quantize_angle, dequantize_angle
from quisa.simulator import SINGLE, rotation
import reference as ref

PROGRAMS = pathlib.Path(__file__).resolve().parents[1] / "programs"

def test_bell_state():
    s = Simulator(2).run(assemble("H q0\nCNOT q0, q1"))
    assert np.allclose(s.probabilities(), [0.5, 0, 0, 0.5])

def test_qubit_zero_is_least_significant_bit():
    s = Simulator(3).run(assemble("X q0"))
    assert s.probabilities()[1] == pytest.approx(1.0)

def test_normalisation_preserved():
    rng = np.random.default_rng(3)
    src = "\n".join(f"{g} q{rng.integers(4)}" for g in rng.choice(["H", "T", "S", "X", "Y"], 40))
    assert np.linalg.norm(Simulator(4).run(assemble(src)).state) == pytest.approx(1.0)

def test_matches_dense_reference_on_random_circuits():
    rng = np.random.default_rng(11)
    one = list(SINGLE) + ["RX", "RY", "RZ"]
    for _ in range(60):
        n = int(rng.integers(2, 6))
        psi = np.zeros(2 ** n, complex); psi[0] = 1
        lines = []
        for _ in range(25):
            if rng.random() < 0.6:
                g, q = one[rng.integers(len(one))], int(rng.integers(n))
                if g.startswith("R"):
                    ang = dequantize_angle(quantize_angle(rng.uniform(0, 2 * np.pi)))
                    lines.append(f"{g} q{q}, {ang!r}")
                    psi = ref.apply(n, psi, g, [q], gate=rotation(g, ang))
                else:
                    lines.append(f"{g} q{q}")
                    psi = ref.apply(n, psi, g, [q], gate=SINGLE[g])
            else:
                g = ["CNOT", "CZ", "SWAP"][rng.integers(3)]
                a, b = (int(x) for x in rng.choice(n, 2, replace=False))
                lines.append(f"{g} q{a}, q{b}")
                psi = ref.apply(n, psi, g, [a, b])
        got = Simulator(n).run(assemble("\n".join(lines))).state
        assert np.allclose(got, psi, atol=1e-12)

@pytest.mark.parametrize("oracle, expect_zero", [("", True), ("X q3\n", True),
                                                 ("CNOT q0, q3\n", False),
                                                 ("CNOT q0, q3\nCNOT q1, q3\nCNOT q2, q3\n", False)])
def test_deutsch_jozsa(oracle, expect_zero):
    s = Simulator(4).run(assemble(circuits.deutsch_jozsa(3, oracle)))
    p_zero = sum(p for i, p in enumerate(s.probabilities()) if i & 7 == 0)
    assert (p_zero > 0.999) if expect_zero else (p_zero < 1e-9)

@pytest.mark.parametrize("marked", range(8))
@pytest.mark.parametrize("k", range(4))
def test_grover_matches_closed_form(marked, k):
    s = Simulator(3).run(assemble(circuits.grover3(marked, k)))
    theory = np.sin((2 * k + 1) * np.arcsin(1 / np.sqrt(8))) ** 2
    assert s.probabilities()[marked] == pytest.approx(theory, abs=1e-9)

def test_teleportation_fidelity_for_all_outcomes():
    prog = assemble((PROGRAMS / "teleport.qsa").read_text())
    target = np.array([np.cos(0.5), np.sin(0.5)])
    for seed in range(40):
        s = Simulator(3, seed=seed).run(prog)
        base = int(np.argmax(np.abs(s.state)) & 3)
        out = np.array([s.state[base], s.state[base | 4]])
        assert abs(np.vdot(target, out)) ** 2 == pytest.approx(1.0, abs=1e-9)

def test_noise_is_reproducible_and_degrades_fidelity():
    prog = assemble(circuits.grover3(5, 2))
    a = Simulator(3, seed=7, p1=0.01, p2=0.05).run(prog).probabilities()
    b = Simulator(3, seed=7, p1=0.01, p2=0.05).run(prog).probabilities()
    assert np.array_equal(a, b)
    ideal = Simulator(3).run(prog).probabilities()[5]
    noisy = np.mean([Simulator(3, seed=i, p1=0.005, p2=0.05).run(prog).probabilities()[5] for i in range(100)])
    assert noisy < ideal - 0.2

def test_depth_and_gate_count():
    s = Simulator(3).run(assemble(circuits.grover3(5, 1)))
    assert s.gate_count == 43 and s.depth == 27

def test_qubit_out_of_range():
    with pytest.raises(IndexError):
        Simulator(2).run(assemble("H q2"))
