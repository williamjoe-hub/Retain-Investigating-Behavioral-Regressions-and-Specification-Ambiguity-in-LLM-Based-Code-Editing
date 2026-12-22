# Retain 2 local replication guide

Use the Python 3.11 virtual environment from SANDBOX.md. Keep assertion checks enabled. Model answers are untrusted data and must only be evaluated with the isolated guest. No server, weights, GPU, network or human annotations are needed for offline replay once Python, Wasmtime and the pinned WASI guest are installed.

## Replay from a fresh extracted phase 2 archive

Use the phase 2 manifest for this archive. README.md describes the earlier, smaller phase 1 bundle. On Windows after the initial setup run these commands in the extracted root.

```powershell
.venv/Scripts/python.exe -B p2_bundle.py --manifest
.venv/Scripts/python.exe -B -m unittest discover -q
.venv/Scripts/python.exe -B p2_audit.py
.venv/Scripts/python.exe -B p2_sensitivity.py
.venv/Scripts/python.exe -B -u p2_run.py verify --jobs 4
```

On the original workspace use `python -B p2_bundle.py --check` to build the separate cumulative archive, install only the hash-checked guest into a temporary folder and run the same checks. Reduce the worker count with `--jobs 1` on machines with less memory. A clean verification replays both phases, checks prompt contents against the reconstructed task histories, recomputes eligible test rankings, repair case membership, all feedback and alternative verdicts, and compares 23 phase 1 and 12 phase 2 files byte for byte. p2_audit.py separately audits the published tables conditional on per-check verdicts.

## What is frozen

Read research/proposals/PROP-002-retain.md, its addendum and PROP-002-conventions.md together. The addendum completes the eight binary combinations over input (I), expected return (E) and actual outcome (O). O shows the actual return or exception message. A parallel control contains only the failure category, another only top-level argument types. Neutral feedback is matched to the full prompt in character count, not tokens. The first three prior response conditions are reused for exactly the same 126 original failures. Their deployment times differ from those of the follow-ups. Do not treat 11 responses per case as independent cases.

The fresh 60 tasks test 12 instances each of dictionary notation, index conventions, threshold inclusion, missing-value defaults and tie-breaking. They contain an intentionally underspecified first instruction and a single reference convention. A clarification appears only in a fork of that first edit. All later edits follow the unclarified first answer. The four-turn task success rates, one-step clarification comparisons, and conditional repair outcomes answer different questions. No reference, test cases or future edits are included in edit prompts. Repair prompts reveal only the assigned subset of information from one selected failure, or the prewritten convention in a separate condition. The alternatives allow a second coherent interpretation in 48 tasks. All expected outputs for a convention must be satisfied together with the previous tests. Per-input mixing would inflate the score.

## File locations

- data/phase2/tasks.json contains the new cases. alternatives.json holds one alternative rule per applicable task and seed-first.json records unchanged seed behavior.
- data/phase2/freezes.json collects the five local pre-collection records. Offline verification checks the frozen code and input hashes, the original and fresh trajectories, and the exact transfer case selection. The hashes document consistency. They provide no independent timestamp.
- data/phase2/transfer-correction.json preserves the original pass lists for three answers that selected ties randomly. Every C replay now seeds Python's standard random module to 2027 once per fresh guest, before candidate execution and outside its namespace. The manifest check reconstructs the original case file and verifies the initial summary checksum. This post-scoring correction leaves all primary and secondary estimates unchanged.
- data/phase2/A.zip and AX.zip contain the follow-up responses for the original failures. B.zip contains four-turn trajectories and first-edit forks. C.zip contains 12 conditions per represented fresh task.
- results/phase2/feedback contains the original-cohort feedback decomposition. cases.json uses previous_passes for the set passing immediately before the repair attempt. Restoring an edit requires all those passes and the lost passes.
- results/phase2/edits contains metrics for all four fresh turns. conventions and alternatives contain the paired first-edit measurements. transfer contains the new-task repairs. ledger.json counts only new answers in each block and lists the 378 reused answers separately.
- research/experiments/EXP-002-retain/report.md records the execution, limitations and engineering corrections. The local logs and human review files stay outside the package.

Task-block intervals are descriptive. Tasks are designed examples. Only one first answer per model and condition was retained. Exact replay measures reproducibility of the recorded answers, not variability of new GPU sampling.

The separate sensitivity script was added after reading the original-cohort results, during fresh collection and before scoring B or collecting C. It leaves out every A task with an attribute failure, checks entire-suite success, removes the mapping family on the new tasks, and repeats the alternative scoring after excluding tasks for which the unchanged seed already passes either convention. All omissions are for these additional diagnostics only. The primary tables retain all cases.
