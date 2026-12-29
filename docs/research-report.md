# Retain — When an edit preserves old behavior but misses the change

Technical report · December 2026 · [Project repository](https://github.com/williamjoe-hub/Retain-Investigating-Behavioral-Regressions-and-Specification-Ambiguity-in-LLM-Based-Code-Editing)

## 1. What counts as a successful edit?

A developer asks a language model to fix how a formatter groups digits in negative numbers. On the input `-123`, the old code returns `-,123`. The selected patch keeps all 18 behaviors that should stay the same. It also keeps the misplaced comma and fails all 12 held-out checks that require a change.

This failure in an adapted version of [humanfriendly.format_number](https://github.com/xolox/python-humanfriendly/commit/6f3d9803f3d258d3e51e33c5e0235cdcb08510f5) illustrates a measurement problem. A patch selector can reduce regressions by favoring programs that reproduce old outputs, even when users have asked for different outputs. How often do the two goals diverge?

### Summary

We measured both goals in a pilot covering 261 historical Python function revisions from 30 repositories. Two models generated four candidates per revision. This produced 522 pools of candidates. Each selector saw the same candidates and the same small set of visible checks.

Compared with prioritizing a new acceptance example alone, adding a weighted penalty for failed old checks prevented an old-behavior loss in 50 pools. In 40 of those pools, the selected program reproduced every old output on the held-out inputs. Eight selections passed every held-out test and two missed some required changes. Elsewhere, two previously complete selections became incomplete. The net gain was **six complete passes out of 522 pools**.

A simpler rule that counted old failures achieved 188 complete passes, one more than the weighted method. The clearest result concerns how to evaluate a selector. Reporting preservation alone conceals many incomplete changes.

### The formatter example

| Candidate for the same Phi-4 Mini edit | Required changes passed | Old behaviors retained |
| --- | ---: | ---: |
| Direct edit | 1 / 12 | 2 / 18 |
| Minimize the edit | 6 / 12 | 10 / 18 |
| Review the scope of the change | 0 / 12 | 18 / 18 |
| Check boundary cases | 0 / 12 | 2 / 18 |

All four candidates failed the visible acceptance example. Both the weighted and counting rules chose the scope-review answer. The visible example used a different input from `-123`. The [case record](evidence/humanfriendly-format-number.json) contains all four sets of verdicts.

## 2. Which behavior should change?

For each tested input, we compare the old expectation with the current requirement. An input whose expected output changes is an **update**. All remaining inputs test **retained behavior**. A candidate incurs an old-behavior loss if it fails at least one retained check. A complete pass requires every check in the evaluation set to pass. A candidate can miss an update and lose retained behavior at the same time.

### A controlled change to code structure

We constructed 30 Python tasks in text processing, numerical computation and record handling. Each function has two branches. One version applies a final operation after the branches merge. The other applies it separately inside each branch. We checked that both starting programs produced the same old outputs on 80 inputs per task.

For example, the old rule in task `t01` appends a period to any headline or blurb that lacks one. A request changes only blurbs so they may end in a question mark or exclamation point. A headline ending in `?` must still receive a period under the original specification. Applying the new rule after the branches merge can silently change that headline.

Each of six models edited both versions for two local targets and two branch orders. That yields 720 matched pairs. We also requested a change to both branches, giving 360 global pairs. For local edits, we tracked failures on the untouched branch at inputs where applying the new rule would change the answer.

| Endpoint | Shared return | Separate returns | Difference in points, 95% interval |
| --- | ---: | ---: | ---: |
| Untouched branch error, local | 123 / 720 | 54 / 720 | −9.58 [−14.03, −5.42] |
| All 80 checks pass, local | 313 / 720 | 399 / 720 | +11.94 [+6.11, +18.33] |
| All 80 checks pass, global | 196 / 360 | 198 / 360 | +0.56 [−5.83, +7.50] |

The local gain in complete passes exceeded the global gain by 11.39 percentage points [0.97, 21.39]. In local pairs, 153 results went from incomplete to complete and 67 moved in the opposite direction.

### What the controls leave unresolved

In a post-hoc comparison matching prompt token counts, untouched-branch errors fell from 71 to 21 in 360 pairs. With the final operation extracted into a helper function, failures fell from 98 to 83 in 360 pairs, a smaller difference whose interval reached zero. These comparisons reuse the same tasks. The layouts can also differ in the control-flow changes required for a correct patch. This study does not isolate the cost of that edit. The historical pilot did not manipulate code structure.

## 3. How do old tests affect candidate selection?

For each model, revision and request, we fixed a pool of four candidates before ranking them. The first three prompts requested a direct answer, a minimal edit and a review of the change's scope. The fourth used the separate-return program on constructed tasks and a boundary-case prompt on historical tasks. The two datasets differ in both candidate construction and population.

### Information available at selection time

The generator saw the requirements and current code. After generation, the selector received one example with a known changed output and up to ten other inputs with their **old** expected outputs. We chose the acceptance example from changed inputs by a deterministic hash ordering. We took other eligible inputs in hash order without sorting by whether their expectations remained valid. The selector could observe execution results on these inputs. The evaluation excluded every visible input.

- **Acceptance first** chooses the first candidate passing the new example. If none passes, it chooses the first candidate.
- **Count old failures** uses the same acceptance priority and then minimizes the number of failed old checks. If none passes acceptance, all four enter the ranking.
- **RetainGuard** uses the same priority. Each failed old check costs one plus the Jaccard distance between its executed lines and those of the acceptance input in the old program. If at least three candidates agree on a particular non-old output, the base cost of one is waived. The distance remains. Exceptions cast no vote.

All ties resolve in the original candidate order. The [selection code](../study/selection.py) takes visible observations alone. Complete-pass labels enter only after the choices are fixed.

### Held-out outcomes

| Selection rule | Constructed complete | Constructed loss | Historical complete | Historical loss |
| --- | ---: | ---: | ---: | ---: |
| First candidate | 255 | 228 | 140 | 223 |
| Acceptance first | 347 | 170 | 181 | 201 |
| Count old failures | 381 | 101 | 188 | 148 |
| RetainGuard | 381 | 104 | 187 | 151 |

The constructed study has 540 pools, one per task, request scope and model. The historical pilot has 522 pools, one per revision and model. RetainGuard gained 6.30 percentage points [4.26, 8.52] in complete passes over acceptance first on constructed tasks. The historical difference was +1.15 points [0.00, 2.47]. Qwen3-4B lost one complete pass and Phi-4 Mini gained seven. Counting old failures matched or exceeded RetainGuard on both reported endpoints in both datasets.

## 4. What did the selector recover?

We compared the same candidate pools under two rules. A prevented loss means that acceptance first broke at least one retained behavior and the comparison rule broke none. We also counted transitions in the opposite direction. Neither RetainGuard nor the counting rule introduced an old-behavior loss in a pool where acceptance first had none.

### Outcomes among historical pools with a prevented loss

| Outcome after changing the selector | RetainGuard | Count old failures |
| --- | ---: | ---: |
| Complete on held-out inputs | 8 | 9 |
| Reproduces every old output despite required changes | 40 | 41 |
| Other incomplete update | 2 | 3 |
| Total with a prevented loss | 50 | 53 |

The same pool can appear in both columns. We checked matches to the old output on each held-out input explicitly. Failing the current test alone cannot establish that a program returned the old answer. Output agreement on a finite set also leaves open whether the code changed internally.

### When all four candidates fail acceptance

The historical reduction in loss was 9.58 percentage points [6.78, 12.31]. A retrospective breakdown by visible acceptance explains why this translated into relatively few complete passes.

| Visible acceptance | Pools | Pools with any complete candidate | Loss under acceptance first | Loss under RetainGuard |
| --- | ---: | ---: | ---: | ---: |
| No candidate passed | 231 | 0 | 122 | 80 |
| At least one passed | 291 | 197 | 79 | 71 |

The 231 pools account for 42 of the 50 prevented losses and all 40 cases that retained every old output. The zero in the third column is an empirical observation. The visible acceptance input had been excluded from the held-out tests, so failing it did not logically preclude a complete held-out pass. In those pools, changing the selector alone could not have produced one.

### Ablations and retries

We varied acceptance priority, majority exemption and distance weighting in all [eight combinations](../study/results.json) on fixed candidates. In the constructed sample, disabling acceptance priority while keeping the other two factors reduced complete passes from 381 to 297. Disabling only distance gave 375. Disabling only the exemption gave 381. These are conditional comparisons in a post-hoc analysis.

On the constructed tasks, 114 pools triggered a retry. Each received three independent follow-ups. Accepting every retry with a failing example yielded 386 complete passes and 120 losses. Requiring visible improvement with no newly broken, non-exempt old check yielded 383 and 102. Adding executed line numbers under the same gate yielded 382 and 103. No historical retries were collected.

## 5. Evidence from the earlier phases

The earlier phases tested different failure modes. Some analyses reuse tasks or answers. The denominators below stay separate because summing calls across phases would count multiple measurements of the same task.

### Passing new tests despite a regression (phases 1 and 2)

Six models made four successive edits to each of 100 constructed Python tasks, yielding 2,400 sequential edits. Among edits passing all new tests, 11 of 210 in the original cohort and 29 of 295 in a second cohort broke a previously passing check. The latter cohort deliberately underspecified the first edit. Differences in task design limit comparisons across cohorts.

Adding the observed output or exception to an input and expected result increased strict restorations from 14 to 33 in 126 regression cases. A strict restoration recovers all checks lost in that edit while preserving those still passing immediately before repair. Dictionary attribute errors accounted for 14 of the 19 net gains. On a new sample of 55 tasks, restorations changed from 11 to 12. This follow-up did not establish a general improvement.

### How clarification affects the score (phases 3 and 4)

Across 288 paired first edits on 48 tasks, explicit clarification raised complete passes under the intended rule from 80 to 159. A second diagnostic accepted either predefined convention if the program followed it consistently across all new inputs and retained all prior checks. Passes moved from 167 to 171, with 29 gains and 25 losses. A program following only the alternative still fails the explicit requirement.

In separate prompts asking for each convention, 131 of 288 model-task pairs met both targets on their respective attempts. Of those, 129 still passed after we added 355 inputs across the tasks. In a smaller study, only 13 of 72 model questions distinguished the two conventions. These diagnostics use AI-authored alternatives. Human validation of their plausibility remains open.

### When old assertions expire (phases 5 and 6)

We forked 144 first attempts. Both branches had to add the same feature, but one also had to switch a rule. Losses on still-valid, previously passing checks rose from 12 to 28. Applying every old expectation would have flagged 96 switch results, including all 22 complete solutions.

On 18 new tasks, a peer-vote policy triggered retries in 332 of 432 edits. The selected assertion was obsolete in 290 retries. Automatically adopting the retry reduced complete passes from 292 to 258. This experiment used unconditional replacement. The later selection study tested a separate acceptance gate.

## 6. Evidence, limits and open questions

### Sample and inference

The historical pilot covers 158 repository-function pairs from 30 repositories. Deduplicating 275 entries by repository and target commit left 261 revisions. Of 11,703 inputs, 114 came directly from upstream and 11,589 were study probes. Removing all visible examples left 8,836 inputs, including 3,715 required changes. Three revisions had no changed inputs left after that split. They count in the overall pass rate but cannot demonstrate an update on the held-out set.

We added 650 independently collected upstream assertions to 71 revisions after freezing selections. Across both models, 42 of the 43 previously complete RetainGuard selections in that subset remained complete. Three Phi candidates at `words-35` lacked an execution verdict. We scored them as failures. Excluding both models for that revision left the net complete-pass gain at six of 520 pools.

The constructed experiments used six locally quantized models with greedy decoding. The historical pilot covered Qwen3-4B-Instruct-2507 and Phi-4-mini-instruct only. [Model identifiers and settings](../study/data/p7-models.json) document the runs. We report paired percentile intervals from 10,000 bootstrap samples, drawing whole tasks or historical repositories with replacement, seed 2027. Each revision receives equal weight, with both models drawn together. The intervals omit model-sampling uncertainty and have no multiple-comparison adjustment. The work is exploratory and was not publicly preregistered.

### Related work

[Huang et al.](https://arxiv.org/abs/2607.01855) track regression accumulation across multi-turn programming conversations. [FeatureLoop](https://arxiv.org/abs/2610.35488) studies how coding agents handle evolving requirements. Our controlled comparisons isolate a single edit from a shared starting point. [Mahmud et al.](https://arxiv.org/abs/2608.18389) examine agent performance under semantics-preserving repository variations. Our layout study varies the location of a final operation and the scope of the request.

[Agentless](https://lingming.cs.illinois.edu/publications/fse2025.pdf) first minimizes failures on selected regression tests and then applies a generated reproduction test. [TestPrune](https://doi.org/10.1145/3808148) reuses regression tests for issue reproduction and validation. Our study assumes one accurate acceptance example, gives it priority and tracks old outputs on unseen inputs. We did not benchmark either system directly.

### Next test and reproducibility

A useful next comparison would equalize the size and control-flow cost of a correct edit across starting layouts. For pools with no accepted candidate, a separate experiment could compare abstention, requesting a new example and generating another candidate under a fixed budget.

AI assistants contributed to task construction, implementation, execution, analysis and writing. The [reproduction guide](../study/README.md) distinguishes re-execution of constructed programs from analysis of recorded historical verdicts. The historical estimates apply only to these adapted functions and tests.
