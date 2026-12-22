# Retain reproduction instructions

Use CPython 3.11 from this directory with optimizations disabled. The collected responses are untrusted text. Replay runs them only in the pinned CPython WASI guest. Do not execute responses on the host. See SANDBOX.md for the limits. The experiment code, task text, and case generators should be inspected before running in a new environment.

## Replay a downloaded or copied experiment

The .venv and .runtime folders in the original workspace are already provisioned. For a fresh environment, use the following PowerShell commands. The initial installation requires access to the Python package index and the pinned WASI archive. No GPU, model weights or network access are needed during replay.

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.venv/Scripts/python.exe -B setup_wasi.py
.venv/Scripts/python.exe -B bundle.py --manifest
.venv/Scripts/python.exe -B -m unittest discover -q
.venv/Scripts/python.exe -B study.py verify --jobs 4
```

The manifest check applies to the unpacked reproduction archive. On the original workspace, run `python -B bundle.py --check` to build and test that archive in a temporary folder. Use `--jobs 1` for a lower peak memory footprint. Verification stops on a mismatched prompt, task, checkpoint, verdict or output byte. A successful run reproduces 23 current files. The archived first scoring policy and the separate external sample are excluded from this comparison.

## Experiment inputs

- PROTOCOL.md covers the 16-task pilot. EXPANSION.md covers the additional checkpoints and 24-task extension. data-policy.md documents the execution cap amendment.
- REPAIR.md defines the two original repair conditions. INPUT_ONLY.md and DIAGNOSIS.md cover follow-ups that were designed after seeing results. PROBES.md defines the additional base-domain replay.
- data/tasks.json and data/holdout.json hold the original requirements, starting programs and checks. data/probes.json was generated after the initial scoring. The ZIPs hold first answers and inference metadata with local weight paths removed. The original file digest in each record refers to the private source file before this substitution.
- results/main is the original three-model study. results/development includes those same edits with three more models. results/holdout uses the additional tasks. results/all combines development and holdout once. Never add main to all. The CSV fields at a given budget refer to whether a loss was detected. The random field is an exact probability. The all field is the full-suite reference, regardless of the displayed budget.
- Each probe ID indexes data/probes.json for that task. A recorded first failure may predate a regression. Use the lost list for new failures. results/repair, results/feedback and results/diagnosis reuse the same failed edits.
- research/experiments/EXP-001-retain/report.md gives execution details. The optional contract check is described in research/review/README.md. All data collection and replay commands are independent of any human verdict.

## Collection and scope

The exact stored requests and first responses are the reproducibility target. Generating new responses may vary across runtimes and devices even with a fixed seed. For a fresh GPU collection use a separate working copy without prior runs or output archives, and set RETAIN_RUNTIME to the machine's runtime folder with models/ and .work/llama-b13360/llama-server.exe. Model filenames and checksums are in generate.py and expand.py. The scripts retain the original workstation fallback for local reruns. Collection is optional.

The archive excludes model weights, inference servers, the interpreter binary, private logs, user verdicts, third-party test material, and presentation files. Only aggregate counts and adapter instructions accompany the SR-Eval feasibility check. No human validation or external publication is implied.
