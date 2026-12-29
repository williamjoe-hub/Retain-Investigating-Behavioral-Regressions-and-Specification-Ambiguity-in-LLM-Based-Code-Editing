# Retain

**Behavioral regressions and ambiguous requirements in LLM code editing**

[Technical report (PDF)](docs/retain-technical-report.pdf) · [Read on GitHub](docs/research-report.md) · [Reproduce the results](study/README.md) · [Historical case study](docs/historical-pilot.md)

Did the edit implement the requested change? Did it preserve the behavior that should still work? Retain tracks these outcomes separately across seven phases of experiments with Python functions.

## A patch can preserve every old output and still be wrong

In one Python formatter, the old version returned `-,123` for `-123`. The selected answer passed all 18 checks for behavior that should stay the same. It also left the comma in place and failed all 12 checks for required changes. [See the inputs and four candidate outcomes](docs/historical-pilot.md#one-historical-edit).

We adapted **261 historical revisions from 30 Python repositories**. Qwen3-4B and Phi-4 Mini each generated four candidates per revision, giving 522 candidate pools. Each selector saw one new acceptance example and up to ten old checks. All visible inputs were excluded from the evaluation below.

| Selection rule | All held-out tests passed | At least one old behavior lost |
| --- | ---: | ---: |
| Prioritize the new acceptance example | 181 / 522 | 201 / 522 |
| Prioritize acceptance, then count failed old checks | 188 / 522 | 148 / 522 |
| RetainGuard | 187 / 522 | 151 / 522 |

RetainGuard avoided an old-behavior loss in 50 pools relative to acceptance alone. In **40 of those 50**, the chosen program reproduced the old output on every held-out input despite required changes. Eight selections became complete and two missed some changes. Two other pools lost complete passes, giving a net gain of six. Counting failed old checks performed at least as well on both measures.

All 40 cases came from pools where every candidate failed the visible example. In the 231 such pools, no candidate passed every held-out check. This distinction separates failures that could be fixed by choosing a different answer from those that need a new candidate. The pilot uses adapted functions and mostly study-designed inputs. [All 522 selections](docs/evidence/history-pools.csv) · [Source revisions](study/data/p7-revisions.csv)

## How far did a local edit spread?

On 30 constructed tasks, six models edited equivalent starting functions with either a shared return or separate returns in each branch. In 720 matched local edits, errors on the untouched branch fell from **123 to 54** on inputs that a global update would change. The 9.58 percentage point reduction had a task-bootstrap 95% interval of 5.42 to 14.03 points.

The gain in complete passes was 11.94 points for local requests and 0.56 points when both branches needed changes. A follow-up matching input token counts retained the direction of the local effect. The layouts can still differ in how much code a correct edit must change. We did not intervene on the structure of historical functions. [Design and controls](docs/research-report.md#2-which-behavior-should-change)

## Check the evidence

From the repository root, run the following with Python 3.11. The statistical checks use only the standard library and do not execute model-generated programs.

```bash
python -B study/analyze.py
python -B -m unittest discover -s study -v
```

| Research question | Evidence |
| --- | --- |
| How often do new tests hide broken behavior? | [Phases 1–2, 100 tasks and 2,400 sequential edits](replay/PHASE2.md) |
| How do clarifications change which convention a program follows? | [Phase 3 rescoring](study/data/p3-rescore.csv) and [phase 4 paired prompts](study/data/p4-dual.csv) |
| Which old assertions become obsolete as requirements change? | [Phase 5 rule switches](study/data/p5-switch.csv), [phase 6 filters](study/data/p6-filter.csv) and [retries](study/data/p6-retry.csv) |
| Which candidate should be selected, and when should it be retried? | [Phase 7 selector](study/selection.py), [eight ablations and paired intervals](study/results.json) and [replay instructions](study/README.md) |

The [study package](study/) includes executable replay for 6,462 constructed programs in the pinned WASI guest. Phases 3–6 and the historical pilot provide recorded data for statistical reanalysis. The [technical report](docs/research-report.md) explains limitations, prior work and disclosure of AI assistance. No human ratings are used in the reported findings.

## Original release · phases 1 and 2

The first two phases followed six local models through four successive edits on each of 100 constructed Python tasks. They examined regression detection, ambiguous requirements and repair feedback. [English brief](docs/brief-en.md) · [中文简报](docs/brief-zh.md) · [Interactive site files](docs/)

### Findings

- **Passing new tests can hide regressions.** In the original 40 tasks, 11 of 210 edits that passed all new checks lost a previously passing check. In the 60 additional tasks with deliberately underspecified first edits, this happened in 29 of 295 such edits. The cohorts have different designs.
- **Clarification changed which convention the code followed.** Across the same 288 paired first edits on 48 tasks, specifying one convention increased full-suite passes from 80 to 159. When we accepted either of two predefined conventions consistently across the entire suite, passes changed from 167 to 171. This diagnostic preserves every previous check. A program that follows only the alternative still fails an explicitly stated requirement.
- **The repair effect varied by cohort.** Adding actual output or exception text to an input and expected result increased strict restorations from 14 to 33 out of 126 original regressions. Dictionary attribute errors accounted for 14 of the 19 net gains. In a fresh sample of 55 tasks, restorations changed from 11 to 12. The task-level 95% bootstrap interval for this second difference was −7.27 to +10.91 percentage points.

A **strict restoration** recovers all passes lost in the edit and preserves every check still passing immediately before repair. Some other checks can still fail. [Phase 1 record](replay/research/experiments/EXP-001-retain/report.md) · [Phase 2 record](replay/research/experiments/EXP-002-retain/report.md)

### Explore the earlier results

| Goal | Entry point |
| --- | --- |
| Inspect the two interpretations of an edit | [Alternative scoring rules](replay/research/proposals/PROP-002-conventions.md) · [Results](replay/results/phase2/alternatives/summary.json) |
| Trace a regression or compare test budgets | [Analysis code](replay/analysis.py) · [Original edits](replay/results/all/edits.csv) · [Additional edits](replay/results/phase2/edits/edits.csv) |
| Compare feedback conditions | [Protocol](replay/research/proposals/PROP-002-retain.md) · [Original sample](replay/results/phase2/feedback/summary.json) · [Transfer sample](replay/results/phase2/transfer/summary.json) |
| Check counts and implementation | [Answer ledger](replay/results/phase2/ledger.json) · [Independent audit](replay/p2_audit.py) · [Sensitivity checks](replay/p2_sensitivity.py) |

To use the interactive bilingual site, download or clone the repository and open `docs/index.html` in a browser with its sibling files in place. The [English](docs/brief-en.md) and [Chinese](docs/brief-zh.md) Markdown briefs are readable directly on GitHub. The historical presentation notes refer to the original working directory as `presentation/`.

### Reproduce the earlier results

The [downloadable snapshot](dist/retain-phase2-replay.zip) and the [replay directory](replay/) contain the same files. Use either copy. Start in `replay/` if you cloned this repository, or in the extracted archive root. Use Python 3.11 and keep assertions enabled. The download has a [SHA-256 checksum](dist/retain-phase2-replay.sha256).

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

### Scope and provenance

This exploratory, AI-assisted study uses synthetic functions and single greedy responses. AI assistants helped construct tasks, implement and run experiments, and prepare the bilingual presentation. Human adjudication of the alternative conventions is pending. Results do not establish model intent or production failure rates. The [external feasibility check](replay/research/sr/README.md) is separate from the controlled totals of 2,400 ordinary edits and 4,896 responses across all conditions.

A replay correction fixed the guest random seed across all transfer repairs after three answers selected ties randomly. The identities of some passing checks changed. All endpoints and aggregate results remained unchanged. See the [correction record](replay/data/phase2/transfer-correction.json) and [verification details](replay/research/experiments/EXP-002-retain/report.md).
