# When a patch preserves old behavior and leaves the edit unfinished

[Technical report](research-report.md) · [Recorded selections](evidence/history-pools.csv) · [Reproduction guide](../study/README.md)

Retain asks whether testing old behavior helps select an AI-generated patch that also completes a new requirement. We studied 261 historical revisions of adapted Python functions from 30 repositories. Qwen3-4B-Instruct-2507 and Phi-4-mini-instruct each generated four candidates per revision, for a total of 522 candidate pools.

## What the selectors could see

Each pool shared one example whose output had to change and up to ten checks with the old output as the expected value. Some old checks could be obsolete under the new requirement.

- **Acceptance only** picks the first candidate that passes the new example. If all candidates fail it, the selector uses the first answer.
- **Count old failures** uses the same acceptance priority, then favors candidates with fewer failed old checks. If all candidates fail acceptance, it compares the entire pool on the old checks.
- **RetainGuard** also uses acceptance priority. Its ranking within that group weights old failures by execution-path distance and whether at least three candidates agree on a different output.

We removed every visible test input from the final evaluation. A complete pass means every held-out test passed, including changes and retained behaviors. An old-behavior loss means at least one held-out check for a behavior that should stay the same failed.

## What changed

| Selection rule | All held-out tests passed | Pools with old-behavior loss |
| --- | ---: | ---: |
| First answer | 140 | 223 |
| Acceptance only | 181 | 201 |
| Count old failures | 188 | 148 |
| RetainGuard | 187 | 151 |

All counts use 522 pools. Compared with acceptance only, RetainGuard gained eight complete passes and lost two, a net gain of six. It prevented old-behavior loss in 50 pools. In those pools, eight selected answers passed every held-out check, 40 reproduced the old output on every held-out input, and two made some changes while missing at least one new expectation. All 40 pools with fully preserved old outputs came from the 231 pools where none of the four candidates passed the visible acceptance example.

The historical pilot used adapted functions from ordinary Python libraries. Of the 11,703 original inputs, 114 came directly from upstream and the rest were study probes. Three candidates from one Phi revision failed to produce an execution verdict and counted as failures. The broader question is how a code-editing system should respond when none of its candidates passes acceptance.

## One historical edit

The `humanfriendly.format_number` revision asked the model to handle the minus sign separately from digit grouping while preserving fractional truncation. For example, the adapted old function gave `-,123` for the held-out input `-123`. The revised expectation was `-123`. All four Phi candidates failed the visible example, which used a different input. RetainGuard and the old-check count both selected the scope-review candidate. [Upstream commit](https://github.com/xolox/python-humanfriendly/commit/6f3d9803f3d258d3e51e33c5e0235cdcb08510f5)

| Candidate prompt | Required changes passed / 12 | Behaviors preserved / 18 |
| --- | ---: | ---: |
| Direct edit | 1 | 2 |
| Minimize the edit | 6 | 10 |
| Review the scope of the change | 0 | 18 |
| Check boundary cases | 0 | 2 |

The selected scope-review answer returned `-,123` on the example above and reproduced the old output on every other held-out input in this case.

## Evidence

- The [pool table](evidence/history-pools.csv) has one row per model and revision. For each selector it records the chosen candidate, full held-out pass status, old-behavior loss and whether every held-out output matched the old version in a pool with at least one required change.
- The [case record](evidence/humanfriendly-format-number.json) gives the inputs, old and new outputs, test roles and matching verdicts for the four candidates. You can count how many held-out labels in each category match the current expectation.
- The [analysis package](../study/) reconstructs the selector decisions from visible observations and recomputes the held-out scores from per-input verdicts. The [earlier reproduction archive](../dist/retain-phase2-replay.zip) covers the first two phases.
