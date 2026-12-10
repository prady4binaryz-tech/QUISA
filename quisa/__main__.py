"""Command line: python -m quisa {asm,run,disasm} file.qsa"""
import argparse, sys
from . import assemble, disassemble, Simulator, AssemblyError
from .assembler import qubits_used

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="quisa", description="QuISA assembler and simulator")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("asm", help="assemble to hexadecimal words").add_argument("file")
    sub.add_parser("disasm", help="assemble then disassemble (round trip)").add_argument("file")
    r = sub.add_parser("run", help="assemble and simulate")
    r.add_argument("file")
    r.add_argument("--shots", type=int, default=1024)
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--p1", type=float, default=0.0, help="single-qubit depolarising probability")
    r.add_argument("--p2", type=float, default=0.0, help="two-qubit depolarising probability")
    args = ap.parse_args(argv)
    try:
        with open(args.file) as fh:
            words = assemble(fh.read())
    except AssemblyError as exc:
        print(f"{args.file}: {exc}", file=sys.stderr)
        return 1
    if args.cmd == "asm":
        for word in words:
            print(f"0x{int(word):08x}")
    elif args.cmd == "disasm":
        print(disassemble(words))
    else:
        sim = Simulator(max(qubits_used(words), 1), seed=args.seed, p1=args.p1, p2=args.p2).run(words)
        print(f"qubits={sim.n} gates={sim.gate_count} depth={sim.depth}")
        for key, cnt in sim.sample(args.shots).items():
            print(f"{key}  {cnt}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
