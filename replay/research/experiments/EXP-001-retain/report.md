# EXP-001 Retain execution record

2026-12-21. Executed locally by AI assistants. No Git revision or human adjudication. This retrospective log links the successive internal protocols. No external preregistration. Results are specific to these constructed tasks, checkpoints, budgets and single trajectories. Neither task frequency nor edit frequency estimates production prevalence.

## Inputs and implementation

Host CPython 3.11.15, Windows, Wasmtime 51.0.0, guest CPython 3.12.0. Generation used llama.cpp b13360 on the local RTX 5080 Laptop through Vulkan0. The executable digest is 295aee0d4ca067b92d455e38a0d261426a3ff3c689f5d67010294ffba09d06d9. The six Q4_K_M checkpoint digests are in generate.py and expand.py. Each model folder in the seven data ZIPs includes an inference configuration, startup check and completion record. All controlled collection blocks together contain 1,428 first answers and 362,430 generated tokens excluding startup checks. Summed model start-to-completion intervals are about 35 minutes. That sum includes server startup and excludes separate CPU replay.

PROTOCOL.md predates pilot scoring. EXPANSION.md sets the additional stratum. The two controlled task sets were AI-authored. The initial implementations pass 502 initial checks. There are 1,523 distinct original cases over 40 tasks, four changes per task. Later versions may still be wrong even when all current tests pass. A frozen code chain always uses its preceding first answer. No repair output fed back into the original trajectories. Test count does not measure latency.

## Reproduction

From the project root run `python -B -m unittest discover -q`, then `python -B study.py verify --jobs 4`. For a clean packaged check use `python -B bundle.py --check`. Use the provisioned environment described in README.md. The verifier checks the committed task generators, checkpoint digests, request contents, case labels, arm membership and archived answers, reruns the guest, and compares the regenerated files byte for byte. It independently recomputes the four edit strata using audit.py. audit_repairs.py recomputes the 126 pairs and validates the raw prompts. Where the aggregate evidence does not establish every clean case, guest replay supplies the verdict. No candidate is imported on the host.

The following is the collection recipe for a separate workspace. Existing raw records must be preserved. Do not run it over an existing collection. The original workstation used overlapping CPU replay and sequential model collection. Use the amended scoring policy throughout when collecting anew.

```text
python -B build_cases.py
python -B replay.py data/tasks.json
python -B -u generate.py data/tasks.json runs/main --models 4b 8b 7b
python -B replay.py data/tasks.json runs/main runs/main-v2.json
python -B -u expand.py data/tasks.json runs/extend phi 9b 14b
python -B replay.py data/tasks.json runs/extend runs/extend.json
python -B build_holdout.py
python -B -u queue_holdout.py --after runs/extend/14b/complete.json
python -B study.py join
python -B study.py package
python -B summaries.py
python -B -u repair.py runs/all-tasks.json runs/all.json runs/repairs --collect
python -B study.py package-repairs
python -B study.py report-repairs
python -B -u clarify.py --generate
python -B -u input_only.py --generate
python -B probes.py --create --jobs 4
python -B -u diagnosis.py --generate
python -B audit.py runs/all-tasks.json runs/all.json results/all
python -B audit_repairs.py --originals runs/repairs
python -B study.py verify --jobs 4
```

## Results by protocol

1. The 192-edit pilot had 41 regressions over 176 eligible edits under the amended policy. The original global-fuel run had 40 over 173. See results/initial/fuel-only.json and data-policy.md. The second analysis uses exactly the same answers.
2. Development includes the pilot and three extra checkpoints. Of 384 edits, 361 had eligible history and 74 regressed. The 24 additional tasks produced 576 edits, 540 eligible and 93 regressions. At a budget of three, diversity minus exact random was +6.822 percentage points on development and −2.978 on the additional tasks. The latter task bootstrap interval was [−9.534, 2.582]. On this additional stratum the respective counts for diversity, changed-line overlap, newest first and expected random were 75, 82, 70 and 77.769 of 93.
3. In results/all, 167 of 901 edits with measurable history regressed. The other 59 of 960 edits had no previous pass to lose. Of 14,168 eligible old checks, 1,446 failed on the edited version. Under a three-check budget there were 2,652 selected executions per strategy. Detection counts were 137, 142, 121 and 134.721 respectively. Diversity minus random was +1.365 points with task interval [−3.904, 7.085]. The pilot did not establish an advantage. For exactly one lost test, both line-based strategies found 9 of 20 regressions. Among the 210 edits passing every newly introduced check, 11 lost earlier passes, 26 had only existing failures, and 173 passed all active checks. See results/sensitivity.json. With invalid answers, capped transitions and truncations excluded, 153 of 881 eligible edits regressed.
4. REPAIR.md defines the selected subset. The diverse ranking detected 137 regressions, 126 met the runnable and cap criteria. All 126 pairs across 35 tasks were scored. Generic warnings restored 14, and full feedback restored 33. There were 24 wins, 5 losses and 97 ties for full feedback. The paired difference was +15.079 points [1.852, 29.333]. Only 10 and 14 respectively passed every active check. Restoring earlier passes can leave other failures. Among 1,078 other lost checks, 211 and 313 respectively returned to passing. The input-only follow-up restored 15 of 126. The full effect is strongly concentrated in a subgroup described below.
5. The 36 matched edit prompts in results/clarified.json covered the first dotted option instruction in each of six tasks for each model. Adding an explicit dictionary clarification changed 14 regressions to 3, with 11 prevented and none newly observed. New-check success moved from 10 to 18 edits. This is a one-step, post-hoc contrast against the original pre-edit code.
6. DIAGNOSIS.md describes another 54 answers for all 27 repairs already exposed to dotted option notation. The generic, input-only and full conditions restored 1, 4 and 18. Adding a dictionary explanation to the generic and full prompts yielded 15 and 18. Thus a 17-case gap contracted to 3 within this subgroup. On the 99 unexposed prompts, full feedback restored 15 versus 13 for generic, +2.020 points [−5.405, 9.709]. Sixteen selected failures raised AttributeError. Full feedback restored 15 of those versus zero for generic. This is a data-dependent analysis of six exposed tasks. It cannot separate all sources of the effect or support a general repair claim. The paired intervals use 10,000 draws of task identities with seed 2027. They have no adjustment for the post-hoc comparisons.
7. PROBES.md describes 1,920 previously unused inputs, 48 per task. They generated 46,080 candidate checks on the 960 edits and 18,144 more on the 378 three-condition repairs. Of 837 transitions with a passing base probe, 148 lost at least one. Five such losses were absent from the original regression labels, spanning three tasks and 14 checks. None of the 173 entirely green edits failed these probes. Adding the retention criterion reduced the three restoration counts from 14, 15, 33 to 12, 14, 33. These probes test original behavior against the seed implementation. They do not check every later interaction or provide a separate oracle.
8. The SR-Eval feasibility run covered 3 of 142 tasks, two Qwen checkpoints, 16 edits, 12 with eligible history and two regressions. We validated 59 reference and test pairs. See research/sr/README.md for selection, retirements and upstream attribution. These counts are separate. Third-party material and the private pilot log are excluded from the archive.

## Failures, exclusions and local evidence

Two original generations were truncated. Twenty-eight edited versions failed the callable check. The global fuel limit first interrupted three workdays versions. Capping individual checks at 10,000 traced candidate lines recorded 72 failed checks across nine adjacent transitions and left no infrastructure loss in the final controlled scoring. Initial-domain probes encountered 64 capped checks. Repair arms in generic, input-only and full order had 2, 2 and 3 invalid versions and 1, 1 and 2 truncations. These flags can overlap. All 54 diagnostic replies were runnable and uncapped. No best-of selection. A failure to package one timing value was traced to a numeric substring matching the former path filter. That partial ZIP is quarantined in scratch. The first replay order sorted pilot IDs differently. Restoring the original suite order resolved the byte comparison without altering any model outputs.

Local raw evidence is in runs/main, runs/extend, runs/holdout, runs/repairs, runs/clarified, runs/input-only and runs/diagnosis. The main guest records are runs/all.json with runs/all-tasks.json. Stored logs include runs/main-v2.log, runs/holdout.log, runs/audit.log, runs/repair.log, runs/clarify.log, runs/input-only.log, runs/probes.log, runs/diagnosis.log, runs/preliminary-replay.log, runs/reproduction.log and runs/clean-replay.log. The first 21-file replay predates the diagnostic extension. The clean replay includes the two diagnostic files. The external pilot is under research/sr and is omitted except as described above. Human verdicts have not been entered.
