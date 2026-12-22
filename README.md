# Retain

**Investigating behavioral regressions and specification ambiguity in LLM-based code editing**

[English research brief](docs/brief-en.md) · [中文简报](docs/brief-zh.md) · [Interactive site files](docs/) · [Reproduction archive](dist/retain-phase2-replay.zip) · [SHA-256](dist/retain-phase2-replay.sha256)

When a model passes the tests for a new feature, what happened to the behavior that worked before? Retain follows six local models through four successive edits on each of 100 constructed Python tasks. The project also studies how ambiguity affects evaluation and which forms of feedback help recover lost behavior.

## Findings

- **Passing new tests can hide regressions.** In the original 40 tasks, 11 of 210 edits that passed all new checks lost a previously passing check. In the 60 additional tasks with deliberately underspecified first edits, this happened in 29 of 295 such edits. The cohorts have different designs.
- **Clarification changed which convention the code followed.** Across the same 288 paired first edits on 48 tasks, specifying one convention increased full-suite passes from 80 to 159. When we accepted either of two predefined conventions consistently across the entire suite, passes changed from 167 to 171. This diagnostic preserves every previous check. A program that follows only the alternative still fails an explicitly stated requirement.
- **The repair effect varied by cohort.** Adding actual output or exception text to an input and expected result increased strict restorations from 14 to 33 out of 126 original regressions. Dictionary attribute errors accounted for 14 of the 19 net gains. In a fresh sample of 55 tasks, restorations changed from 11 to 12. The task-level 95% bootstrap interval for this second difference was −7.27 to +10.91 percentage points.

A **strict restoration** recovers all passes lost in the edit and preserves every check still passing immediately before repair. Some other checks can still fail. [Phase 1 record](replay/research/experiments/EXP-001-retain/report.md) · [Phase 2 record](replay/research/experiments/EXP-002-retain/report.md)

## Explore the project

| Goal | Entry point |
| --- | --- |
| Inspect the two interpretations of an edit | [Alternative scoring rules](replay/research/proposals/PROP-002-conventions.md) · [Results](replay/results/phase2/alternatives/summary.json) |
| Trace a regression or compare test budgets | [Analysis code](replay/analysis.py) · [Original edits](replay/results/all/edits.csv) · [Additional edits](replay/results/phase2/edits/edits.csv) |
| Compare feedback conditions | [Protocol](replay/research/proposals/PROP-002-retain.md) · [Original sample](replay/results/phase2/feedback/summary.json) · [Transfer sample](replay/results/phase2/transfer/summary.json) |
| Check counts and implementation | [Answer ledger](replay/results/phase2/ledger.json) · [Independent audit](replay/p2_audit.py) · [Sensitivity checks](replay/p2_sensitivity.py) |

To use the interactive bilingual site, download or clone the repository and open `docs/index.html` in a browser with its sibling files in place. The [English](docs/brief-en.md) and [Chinese](docs/brief-zh.md) Markdown briefs are readable directly on GitHub. The historical presentation notes refer to the original working directory as `presentation/`.

## Reproduce the results

The [downloadable snapshot](dist/retain-phase2-replay.zip) and the [replay directory](replay/) contain the same files. Use either copy. Start in `replay/` if you cloned this repository, or in the extracted archive root. Use Python 3.11 and keep assertions enabled.

**Treat model outputs as untrusted code.** Read the [sandbox notes](replay/SANDBOX.md) before replay. Only the pinned WASI interpreter runs candidates. Initial setup downloads Wasmtime and the checksum-verified Python guest. Offline replay requires no model weights, GPU or API key.

Run these commands in PowerShell from the chosen directory.

```powershell
py -3.11 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -B setup_wasi.py
.venv/Scripts/python.exe -B p2_bundle.py --manifest
.venv/Scripts/python.exe -B -m unittest discover -q
.venv/Scripts/python.exe -B p2_audit.py
.venv/Scripts/python.exe -B p2_sensitivity.py
.venv/Scripts/python.exe -B -u p2_run.py verify --jobs 4
```

The [cumulative guide](replay/PHASE2.md) covers both phases. The original [Phase 1 guide](replay/README.md) describes the smaller study. The published snapshot passed 75 unit tests and reproduced 23 Phase 1 and 12 Phase 2 result files byte for byte. This checks replay of the stored answers. Fresh model generation can vary. Optional generation scripts retain their original workstation defaults for integrity checks. Set `RETAIN_RUNTIME` to your own runtime directory if collecting new responses in a separate workspace.

## Scope and provenance

This exploratory, AI-assisted study uses synthetic functions and single greedy responses. AI assistants helped construct tasks, implement and run experiments, and prepare the bilingual presentation. Human adjudication of the alternative conventions is pending. Results do not establish model intent or production failure rates. The [external feasibility check](replay/research/sr/README.md) is separate from the controlled totals of 2,400 ordinary edits and 4,896 responses across all conditions.

A replay correction fixed the guest random seed across all transfer repairs after three answers selected ties randomly. The identities of some passing checks changed. All endpoints and aggregate results remained unchanged. See the [correction record](replay/data/phase2/transfer-correction.json) and [verification details](replay/research/experiments/EXP-002-retain/report.md).
