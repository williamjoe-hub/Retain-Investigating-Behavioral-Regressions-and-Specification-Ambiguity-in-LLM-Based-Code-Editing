# Running generated Python

Each call to `sandbox.run(source)` starts a fresh CPython 3.12.0 interpreter in
WebAssembly. It returns stdout as UTF-8 text. A nonzero exit, a guest trap, or
excess output raises `RuntimeError`. The error includes up to the final 2,000
bytes of stderr when available. The host compiles the interpreter once per
process and serializes executions. No Python globals carry over between calls.

## Setup in PowerShell

Run these commands from the project root, skipping creation if `.venv` exists.

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv/Scripts/python.exe wasmtime==51.0.0
.venv/Scripts/python.exe -B setup_wasi.py
.venv/Scripts/python.exe -B -m unittest -v test_sandbox
```

The installer downloads the pinned [Python WASI package](https://github.com/nalgeon/python-wasi)
from npm, checks the archive's SHA-512 against the pinned registry digest,
then extracts only `package/dist/python.wasm`. The host checks its SHA-256
before compilation. Rerunning the installer verifies an existing module
offline. The project uses [Wasmtime's Python bindings](https://pypi.org/project/wasmtime/51.0.0/).

## Scope and limits

- Each complete source string gets 8 billion Wasmtime fuel units, including
  interpreter startup, imports, tracing and tests. This counts guest work
  and does not establish a wall-clock timeout.
- Linear memory is limited to 128 MiB. Stdout and stderr share a 1 MiB cap.
  Exceeding that cap signals an execution interrupt.
- No host files or directories are preopened. Stdin is empty. The only guest
  environment variable is `PYTHONHASHSEED=0`. Socket operations and blocking
  polling are disabled. Clocks and random bytes remain available.
- The embedded standard library supports line tracing with `sys.settrace`.
  The guest has a 32-bit address space and lacks host packages, including
  NumPy. Platform-specific errors and resource exhaustion need separate
  inspection before interpreting a test failure as a model regression.
- Tests and candidate code inside the same source string share one guest.
  Isolation protects the host under the capabilities above. It cannot stop a
  candidate from affecting its own guest's test harness or printing false
  results. Check output structure and review anomalous cases.
