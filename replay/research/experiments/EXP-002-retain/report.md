# EXP-002 Retain execution record

Local execution on 21 December 2026 by Codex with AI-assisted task construction and independent programmatic cross-checks. No Git revision, external preregistration or human adjudication. The internal protocol is in research/proposals/PROP-002-retain.md, its addendum and PROP-002-conventions.md. The original 40 and the deliberately underspecified 60 tasks are separate strata. No data from the small external pilot enter the counts.

## Implementation and checks

The six local Q4_K_M checkpoints were Qwen3-4B-Instruct-2507, Qwen3-8B, Mistral-7B-Instruct-v0.3, Phi-4-mini-instruct, Qwen3.5-9B and Qwen3-14B. The names and digests in generate.py and expand.py match the stored configurations. Same Windows host with Python 3.11.15, Wasmtime 51.0.0, guest Python 3.12.0 and llama.cpp b13360 on Vulkan0, RTX 5080 Laptop as in EXP-001. One greedy first answer, seed 2027, temperature 0, top-k 1, 1,152 completion tokens maximum. Thinking was disabled in the chat template. No retries for bad answers. Candidate programs run only in the restricted guest described in SANDBOX.md.

A uses the original 126 eligible regressions across 35 tasks. Each prompt uses the original model, source version, warning and selected target. The 378 original answers for generic, input only and full feedback remain unchanged. They were collected earlier than the new arms. The original proposal's list of ten conditions missed the expected-plus-observed cell for the full factorial. The addendum recorded the correction during collection of A, before scoring. AX adds 126 answers to the 882 new answers in A, giving 1,386 paired-case evaluations. No re-selection or change in the primary contrast. I is the test input, E is its intended return and O is the actual return or exception text. Filler controls for Unicode character count. It does not control token count or instructions exactly. The earlier 27-case wording study remains separate.

The 60 new tasks use three domains with four instances per family in each domain. Each task has a unique ID and base instruction, a checked seed, four cumulative changes and a fixed reference. Cross-checks included correcting index examples before freezing so both interpretations have legal inputs. Guest preflight passed 722 initial checks on the seeds and all 2,207 distinct checks on the final references, including those 722. The 48 non-mapping tasks have precomputed alternatives differing on 246 first-edit inputs. An alternative must pass the entire suite under that convention. The initial seed already passed the intended first edit in three tasks and the alternative in six others. All nine remain in the primary tables. These checks do not establish semantic completeness or human agreement.

The original trajectory always uses the preceding first answer. No clarification or repair feeds back into later changes. A regression loses a previously passing check. Strict restoration requires recovering all such losses and preserving all passes present immediately before repair, including new ones. An active-suite pass additionally requires every other test. Task-block bootstrap intervals resample tasks 10,000 times at seed 2027, retaining paired versions and models in each sampled cluster. Differences are percentage points. They are descriptive on these synthetic tasks and have no multiplicity adjustment.

## A. Feedback on prior regressions

Of 126 versions, adding O to I+E changed strict restoration from 14 to 33. The full condition alone succeeded on 21 pairs, I+E alone on 2 and 103 tied. Difference +15.079 points with a 95% task interval of [3.738, 27.211]. Full feedback recovered the selected check in 39 versions, strictly restored 33, and passed every active check in 14. Across the 11 arms there were 13 length stops, 17 non-runnable answers and zero line-capped checks. The two adverse counts can overlap.

| Information available | Strictly restored | Selected check passed | Entire suite passed |
|---|---:|---:|---:|
| Generic warning | 14 | 18 | 10 |
| I | 15 | 18 | 10 |
| E | 9 | 15 | 5 |
| O | 27 | 31 | 12 |
| I+E | 14 | 15 | 9 |
| I+O | 30 | 33 | 11 |
| E+O | 25 | 32 | 11 |
| I+E+O | 33 | 39 | 14 |
| Failure category | 13 | 16 | 5 |
| Argument types | 21 | 24 | 15 |
| Length-matched reminder | 11 | 13 | 7 |

Each row has denominator 126. The average factorial effects across the four matched field settings were +3.373 for I [−0.573, 7.885], −0.992 for E [−3.214, 1.087], and +12.500 for O [1.351, 24.167]. Full versus I+O was +2.381 [−1.613, 6.557]. O alone versus failure category was +11.111 [1.869, 21.014], and O alone versus argument types was +4.762 [−2.679, 13.043]. Full versus the length-matched reminder was +17.460 [5.172, 30.719]. See results/phase2/feedback/summary.json for all contrasts, counts by model and both directions of each paired comparison.

The I+E to full differences were 1 to 15 in 16 attribute errors from four tasks, 9 to 12 in 37 other exceptions from 20 tasks and 4 to 6 in 73 incorrect returns from 32 tasks. A task can appear in more than one stratum. The attribute cases account for 14 of the net 19 restorations. Considering only whole-suite passes, I+E to full yielded 9 to 14 of 126, a +3.968 point change [−0.781, 9.649]. The data distinguish the information shown to the model. They cannot identify its internal reasoning.

An additional diagnostic in p2_sensitivity.py was specified after seeing A and before scoring B or collecting C. Removing only the 16 attribute cases leaves 13 to 18 restorations out of 110. Removing every version of line-score, network-distance, peak-indices and sight-lines leaves 12 to 17 out of 100 across 31 tasks, +5.000 [0.000, 11.392]. Entire-suite passes then change from 8 to 10, +2.000 points [−1.786, 6.522]. These omissions are secondary and do not affect eligibility.

## B. Sixty new tasks

Six models produced 1,440 ordinary edits and 360 matched first-edit forks. On 1,359 edits with at least one prior pass, 267 regressed (19.65%). Of 1,440 edits, 295 passed the new tests, 218 passed all active checks, and 29 passed the new tests but lost an earlier pass. The 295 also include cases with outstanding earlier failures. Across 20,109 previously passing checks, 2,361 were lost. There were 43 invalid responses, four length stops and 41 line-capped checks across six edit pairs. Removing the six pairs leaves 267 regressions among 1,353 eligible edits. All these measurements concern the ordinary chain only.

With a three-test budget the diverse selector detected 222 of 267 regressions, including 19 of 29 with passing new tests. Uniform sampling without replacement would detect an expected 232.98 of 267 and 25.44 of 29. The difference in overall detection was −4.112 points [−10.831, 1.558]. The selector remains fixed for the repair study. See results/phase2/edits/summary.json for other budgets and controls.

### One additional sentence at the first edit

The 360 pairs include one pair for each task and checkpoint. Under the intended convention, 103 of 360 (28.61%) passed all active tests with the original request and 207 of 360 (57.50%) with the clarification. The paired change was +28.889 points [21.944, 35.833], with 113 gains, nine losses and 238 ties. All six models had positive net changes on these tasks. New-test success moved from 119 to 234. Loss of any old check moved from 94 to 83, −3.056 points [−8.611, 2.222]. The joint event of new tests passing and an old check failing moved from 16 to 27 out of 360, +3.056 points [0.833, 5.556]. Conditioning on new-test success changes the denominators to 16/119 and 27/234. Invalid replies were 4 and 7, length stops 0 and 0, line-capped checks 6 and 0. The original first edits are already included in the 1,440 ordinary edits.

| Convention, each 12 tasks × 6 models | All tests, original | All tests, clarified | Loss of an old pass, original | Loss of an old pass, clarified |
|---|---:|---:|---:|---:|
| Dictionary representation | 23 | 48 | 32 | 11 |
| Indexing | 29 | 42 | 10 | 13 |
| Threshold or boundary | 10 | 17 | 36 | 40 |
| Missing value | 27 | 56 | 10 | 5 |
| Ties | 14 | 44 | 6 | 14 |

The boundary family alone contributes 20 of the 27 clarified cases with new tests passing and prior losses. Gains in first-edit acceptance do not imply a uniform decrease in regression. These deliberately ambiguous synthetic instructions give the clarification additional task information. The comparison changes wording and length as well. It measures the effect of these particular sentences on the first reply. It does not measure the effect of intervening at every edit.

### Scoring the same replies under two complete interpretations

The 48 non-dictionary tasks contribute 288 paired first edits. A change to dictionary input representation would change the argument itself, so the 12 dictionary tasks have no alternate labels. The old checks are identical under both replays. An answer must preserve the old checks and match one convention on every new input. A match after explicit clarification under only the other convention still fails the stated request.

| Mutually exclusive classification | Original | Clarified |
|---|---:|---:|
| All intended tests | 80 | 159 |
| Only the alternate interpretation | 87 | 12 |
| Old checks retained, neither interpretation | 59 | 45 |
| Any old check lost | 62 | 72 |

On these same pairs the intended-only change was +27.431 points [19.444, 35.764]. Under the two-convention diagnostic the count changed from 167 to 171, +1.389 [−4.514, 7.639], with 29 gains and 25 losses. The difference between point estimates is 26.042 points. In 61 of the 87 original alternate matches, the clarified answer passed the intended suite. This is consistent with specification alignment accounting for a substantial part of the apparent gain. It does not establish intent, semantic validity beyond these tests, or equivalent program quality. The alternate labels are AI-authored and nonexhaustive.

For example, t2-insert-mark asks for insertion before position 1 of 'ab'. Counting from zero gives 'a*b', while counting from one gives '*ab'. All six original replies matched the zero-based tests, including all prior checks. When the prompt specified one-based positions, four replies matched the intended tests and two still matched the alternative. This illustration was selected after scoring.

The supplementary seed diagnostic removes all nine tasks where the unchanged seed already passed one convention. The remaining 39 tasks contribute 234 pairs. Intended matches change from 68 to 122, +23.077 points [14.103, 32.479]. Matches to either complete convention are 128 in both arms with 21 wins in each direction, 0.000 points [−6.410, 6.838]. Removing these tasks changes family composition. Eight of the nine are tie-breaking tasks. See results/phase2/conventions and results/phase2/alternatives.

## C. Transfer to newly detected failures

Of 222 detected losses, 199 met the runnable and uncapped-pair criteria. Before collecting any repair, the earliest eligible turn per task was chosen with the model tie broken by the predeclared hash. The resulting 55 distinct tasks contributed 34, 13, 3 and 5 versions at turns one through four respectively. No eligible case was found in e2-descent, n2-basket, n2-trip, t2-couples or t2-insert-mark. Mistral-7B supplied 29 of the 55 versions, Phi 10, Qwen3-8B 6, Qwen3-14B 5, Qwen3.5-9B 3 and Qwen3-4B 2. Selection is conditional on a detectable regression. The task and checkpoint mix differs from A.

| Information available | Strictly restored | Selected check passed | Entire suite passed |
|---|---:|---:|---:|
| Generic warning | 7 | 14 | 3 |
| I | 9 | 14 | 3 |
| E | 8 | 17 | 4 |
| O | 12 | 22 | 5 |
| I+E | 11 | 15 | 5 |
| I+O | 13 | 18 | 5 |
| E+O | 10 | 21 | 4 |
| I+E+O | 12 | 20 | 6 |
| Failure category | 9 | 11 | 2 |
| Argument types | 13 | 19 | 6 |
| Length-matched reminder | 7 | 10 | 3 |
| Convention sentence | 11 | 15 | 9 |

Each row has denominator 55. I+E to full yielded four gains, three losses and 48 ties for strict restoration, +1.818 points [−7.273, 10.909]. The whole-suite contrast was +1.818 [−5.455, 9.091]. Clarification versus generic yielded +7.273 [−3.636, 18.182] for strict restoration. The average O effect was +5.455 [−2.727, 14.091]. Full feedback versus generic was +9.091 [0.000, 20.000]. Complete secondary contrasts are stored in results/phase2/transfer/summary.json. No broad improvement from adding O to I+E was established on this cohort. The interval is compatible with both harm and benefit.

All six attribute errors were dictionary attribute lookups in six different tasks. On these cases I+E to full moved from 2 to 5, with three gains and no losses. Argument types alone and the convention sentence each restored all six. In 22 other exceptions the primary contrast went from 4 to 3. In 27 incorrect returns it went from 5 to 4. These small strata are exploratory. The additional diagnostic omitting the entire dictionary family leaves 43 tasks, with 7 strict restorations in both conditions, one win each and a 95% interval of [−6.977, 6.977] points. Entire-suite passes then equal 2 in both conditions on the same cases. There were five invalid replies, zero length stops and 22 capped checks across all 660 repairs.

## Collection accounting and reproduction

| Block | Fresh responses | Prompt tokens | Completion tokens | Length stops | Sum of model session seconds |
|---|---:|---:|---:|---:|---:|
| A | 882 | 438201 | 241773 | 9 | 1223.25 |
| AX | 126 | 62748 | 33205 | 0 | 201.48 |
| B | 1800 | 536680 | 293442 | 4 | 1470.77 |
| C | 660 | 237943 | 132373 | 0 | 601.05 |

The sum is 3,468 fresh first answers, 1,275,572 prompt tokens and 700,793 completion tokens. Counts exclude startup checks and the 378 reused answers. The full controlled collection now has 4,896 answers over 100 distinct tasks including the earlier 1,428. Model session times include startup and exclude separate CPU replay. No paid API calls, additional sampling or task substitutions. All planned eligible cases completed. No entire guest run was lost in scoring. The 13 length stops among fresh answers and all malformed or check-capped outcomes were retained.

The collection commands below were used with the existing workstation setup and original raw phase 1 data. The fresh suite was frozen during A. Scoring the original responses overlapped with fresh collection. Run collection only in a separate prepared workspace. PHASE2.md contains the offline replay instructions.

```powershell
.venv/Scripts/python.exe -B -u p2_feedback.py
.venv/Scripts/python.exe -B p2_design.py freeze
.venv/Scripts/python.exe -B p2_alternative.py
.venv/Scripts/python.exe -B -m unittest discover -q
.venv/Scripts/python.exe -B -u p2_design.py AX
.venv/Scripts/python.exe -B -u p2_run.py score-a --jobs 4
.venv/Scripts/python.exe -B -u p2_run.py collect-new --jobs 4
.venv/Scripts/python.exe -B -u p2_run.py rescore-transfer --jobs 4
.venv/Scripts/python.exe -B -u p2_audit.py --only-a
.venv/Scripts/python.exe -B -u p2_audit.py
.venv/Scripts/python.exe -B -u p2_sensitivity.py
.venv/Scripts/python.exe -B -u p2_bundle.py --check --jobs 4
```

The original local logs are runs/p2-A.log, runs/p2-AX.log, runs/p2-freeze.log, runs/p2-score-a.log, runs/p2-BC.log, runs/p2-audit-a.log, runs/p2-audit.log, runs/p2-sensitivity.log, runs/p2-tests.log and runs/p2-clean.log. The per-block model logs and records live in runs/phase2 under A, AX, B and C, including per-model config.json, smoke.json and complete.json. The four sanitized response archives are under data/phase2. Their SHA-256 digests are in results/phase2/ledger.json. data/phase2/freezes.json consolidates the five local block records with input hashes and the transfer sample. Checksums establish internal consistency only.

The original 74 unit tests and the separate JSON audit passed. The audit checks the tables conditional on exported verdicts. The package check additionally replays the saved programs inside the isolated guest from an extracted copy, reconstructs all five block records and requires exact agreement with 23 earlier outputs and 12 phase 2 outputs. The archive preserves all 89 original payload files unchanged. Repeating GPU generation was outside the design.

### Reproducibility correction after the first clean replay

The first package check failed on one of the 12 files, transfer/cases.json. A second diagnostic replay isolated three Mistral-7B repairs of t2-spelling at turn one, with observed, kind and observed_expected feedback. These programs imported random and used random.choice to break ties. The original failing edit had a missing import. Only the identities of passing new tests varied. None of the three variants entered the primary comparison.

Before rerunning, we set a single policy for every C response. Seed the standard Python random module with the study seed 2027 at the start of each fresh guest. The worker initializer in p2_run.py places this operation outside the candidate source and namespace. No model answer, test, request, sample, line budget or frozen scoring function changed. All 660 C responses were rescored. Only the three pass lists above changed. All endpoints, summary bytes and ledger were identical. Seeding provides a repeatable draw and cannot guarantee the correctness of a randomized solution on other draws. The archive stores the first pass lists and both hashes in data/phase2/transfer-correction.json so the original file can be reconstructed and checked. The additional test checks repeated guest calls, the sequence and isolation from a missing import. The updated 75 tests and independent JSON audit passed.

Local evidence includes runs/p2-clean-attempt1.log, runs/p2-before-seeding/, runs/p2-check-transfer.log, runs/p2-rescore.log, runs/p2-audit-corrected.log, runs/p2-tests-corrected.log and the final runs/p2-clean.log. The offline reproduction commands in PHASE2.md include the correction automatically.

## Interpretation and remaining work

Advance the specification-alignment question to human review. Keep the evidence on dictionary attribute lookups as a narrowly defined error family. A claim that richer error feedback reliably repairs all regression types is unsupported. The strongest evidence here is the difference between matching a specified convention and satisfying one of two coherent conventions on the same fixed inputs. The two-convention result depends on which alternatives the authors supplied. Further human assessment of ambiguity and plausibility is reserved for the user. No annotation, publication or adjudication is claimed.
