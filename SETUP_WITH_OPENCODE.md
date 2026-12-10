# Setting up and testing QuISA with OpenCode

Open a terminal in the folder that contains this file (the project root), start `opencode`
there, and paste the prompt below.

## Prompt

```
You are setting up and verifying a Python project located in the current directory (QuISA).
Do not change any source file unless a step fails because of a genuine bug, and if you do,
tell me exactly what you changed and why.

1. Print the Python version (3.10 or newer is required) and the OS.
2. Create a virtual environment in .venv and install requirements.txt into it.
3. Run `python -m pytest -q`. Expected: 56 passed, 1 skipped (the Qiskit test is skipped
   because Qiskit is not installed yet).
4. Run `pip install qiskit`, then `python -m pytest -q` again. Expected: 57 passed. If the
   Qiskit cross-check fails, show me the full failure output and do NOT edit the test to
   make it pass.
5. Run `python benchmarks/run_experiments.py`. It should finish with "experiments finished"
   and rewrite results/results.json and results/fig_*.png. Report the run time of the
   22-qubit scaling point and the Grover success probability for k = 2 (expected 0.9453).
6. Run these and show the output of each:
     python -m quisa asm programs/bell.qsa
     python -m quisa run programs/bell.qsa --shots 1000
     python -m quisa run programs/teleport.qsa --shots 10
     python -m quisa run programs/grover3_marked101_k2.qsa --shots 1000
     python -m quisa run programs/grover3_marked101_k2.qsa --shots 1000 --p2 0.01
   The Bell run should give roughly half 00 and half 11. The Grover run should give 101
   about 94% of the time.
7. Write SETUP_REPORT.md containing: versions (Python, NumPy, pytest, Qiskit if installed),
   the pass/fail count from each pytest run, the key numbers from steps 5 and 6, and any
   problem you hit with how you resolved it.
```

## If something fails

Send the contents of `SETUP_REPORT.md` and the failing output back and the problem can be
fixed quickly. Do not edit the tests to make them pass.
