# Reproducing the Retain technical report

[Report](../docs/research-report.md) · [Recorded results](results.json) · [Historical selections](../docs/evidence/history-pools.csv) · [Phase 1 and 2 archive](../replay/PHASE2.md)

Run the commands below from the root of a complete checkout. The statistical replay uses Python 3.11 and the standard library. It needs no network, model, GPU or access to an upstream checkout.

```bash
python -B study/analyze.py
python -B -m unittest discover -s study -v
```

Use `python -B study/analyze.py --json` for every calculated field. The program checks the [input hashes](SHA256SUMS), rebuilds candidate choices from visible observations, scores them on separate test verdicts and compares the output with [results.json](results.json). It also compares each of the 522 historical selections against the reader-facing table and checks the [formatter example](../docs/evidence/humanfriendly-format-number.json) input by input.

## What can be reproduced?

| Material | What the public files support |
| --- | --- |
| Phases 1 and 2 | [Original full replay](../replay/PHASE2.md) from stored responses. The fast command above also recounts edits and reads the published feedback summaries. |
| Phases 3–6 | Paired analyses of the supplied records. The files document selected comparisons and retain negative results. They omit private upstream source, review packets and raw sessions. |
| Phase 7 constructed tasks | All 6,462 code responses replayable as extracted Python programs, including 720 token-matched responses and 342 retry responses. The suite contains 80 inputs per program. |
| Phase 7 historical pilot | Recompute selection, per-input scores, cluster intervals and supplementary test counts. The release supplies [revision identifiers](data/p7-revisions.csv), visible observations and recorded verdicts. It omits third-party function bodies, model-generated historical patches and repository snapshots. |

A successful replay checks recorded answers. It cannot guarantee that fresh generation will reproduce those answers. Model judgments about obsolete tests are stored as positions, so the selector can replay their effect without asking a model again.

## Optional executable replay

Read the [sandbox notes](../replay/SANDBOX.md) first. Model outputs are untrusted. The runner passes program text to the checksum-verified CPython WASI guest. Never execute the extracted programs directly on the host. Setup requires network access for the pinned interpreter and dependency. Commands below use the Python interpreter of an activated virtual environment.

```bash
python -m pip install -r replay/requirements.txt
python -B replay/setup_wasi.py
python -B study/replay_synthetic.py --task t01 --model 9b --jobs 2
python -B study/replay_synthetic.py --jobs 4
```

The last command checks all 516,960 input verdicts, including comparisons against the old output on changed inputs. A fresh namespace is used for each input. A failed load yields failed checks. Fuel exhaustion splits the batch recursively, with an exhausted single check counted as failed. The runtime does not need a model server.

The [synthetic](synthetic/) directory contains gzip-compressed UTF-8 JSON Lines. Each line of `sources.jsonl.gz` stores `[task, scope, model, arm, prompt_id, extracted_source]`. Prompts are keyed by the first 20 hexadecimal characters of their SHA-256 in `prompts.jsonl.gz`. The [model metadata](data/p7-models.json) includes checkpoint hashes and generation settings. Each record in `inputs.jsonl.gz` pairs a task with its ordered inputs, old outputs and new outputs for a change to both branches. For a local request, the untouched branch uses the old output.

## How selection and scoring stay separate

1. [selection.py](selection.py) accepts only the records in [p7-visible.jsonl](data/p7-visible.jsonl). The first path is the old program's executed line set for the acceptance input. Remaining paths belong to the old checks. A candidate vector starts with its acceptance flag. Subsequent values use `0` for the old output, `-1` for an unavailable vote and positive integers for distinct non-old outputs. Equal positive numbers mean equal observed outputs **at the same input in the same pool**. The `own` and `peers` lists give zero-based old-check positions exempted by the individual or peer judges.
2. Candidate order is explicit in the code. A tie always goes to the earlier candidate. `keep_all` prioritizes acceptance and counts old failures. `guard` applies both the consensus and distance terms. The three ablation bits toggle acceptance priority, a majority exemption and distance in that order. `000` still counts old failures. `100` is the counting baseline and `111` is RetainGuard. These eight post-hoc combinations reuse all candidates.
3. [analyze.py](analyze.py) then reads [the verdicts](data/p7-verdicts.csv) and joins them to [the test roles](data/p7-tests.csv) by task and scope. A role string has one character per input. `U` requires an update, `R` retains the old output and `S` marks a retained input on the untouched branch that would change under a global update. Visible indices are zero-based with acceptance first. They are removed for candidate selection evaluation. Layout comparisons use all 80 inputs.
4. Verdict characters use `P` for both expectations, `N` for the new expectation alone, `O` for the old one alone and `X` for neither. An all-old result needs at least one required change and every evaluated mark in `PO`. Three Phi answers on `words-35` have missing execution verdicts and count as failures. The summary also drops both pools of this revision as a sensitivity check.
5. [paired.py](paired.py) draws 10,000 bootstrap samples with `Random(2027)` and zero-based percentile positions 249 and 9,749. Resample complete tasks or historical repositories in sorted cluster order. Each pool contributes equally within the sampled data. The two model pools for each revision always move together. Intervals describe this sample without multiplicity correction.

The [supplementary upstream checks](data/p7-upstream.csv) are per selected candidate and rule. The same candidate may appear under several rules. For the covered 71 revisions, append `lost_n` and `missed_n` failures to the original held-out evaluation without reselecting candidates.

## Earlier paired data

| Phase | Material | Reading the rows |
| --- | --- | --- |
| 3 | [Rescoring](data/p3-rescore.csv) and [three public issue calibrations](data/p3-calibration.csv) | Compare the same 288 first edits under two scoring rules. In the separate calibration, A used the issue, B added a rule and C added a neutral sentence. All nine solutions passed the original fixtures. Extra probes were retrospective. |
| 4 | [Dual prompts](data/p4-dual.csv), [questions](data/p4-questions.csv), [reminders](data/p4-reminders.csv) | A model-task pair passes both prompts if each response follows its assigned convention and retains old checks. Question columns `a/b/c/r` are original, intended, alternative and reflection. Only a distinguishing question unlocks its targeted rule. The reminder comparison was a follow-up on threshold tasks. |
| 5 | [Rule switches](data/p5-switch.csv) | The same initial solution forks into keep and switch conditions. `shared_loss` uses previously passing common checks. `naive_loss` also holds superseded assertions against the edit. |
| 6 | [Layouts](data/p6-layout.csv), [filters](data/p6-filter.csv), [retries](data/p6-retry.csv), [adapted functions](data/p6-transfer.csv) | Original and mirror requests reuse 18 tasks. A filter flag of 1 admits the candidate. Retry rows use one unchanged set of first attempts. The transfer study adds probes to the same answers from six separate historical edits. |

[Collection counts](data/collection.json) track fresh requests by batch for phases 4–7. In phase 7 the 8,550 code answers and 1,062 old-test judgments give 9,612 requests. Reusing a candidate in another analysis adds no generation. Only two models completed the historical pilot. The six-model constructed results and the two-model pilot must be interpreted separately.
