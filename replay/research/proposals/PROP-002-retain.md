# Retain phase 2 protocol, 2026-12-21

Internal protocol fixed before phase 2 inference. This is an exploratory continuation of Retain. The original attribute error observation motivated its design. No claim of external preregistration, blind benchmark development or completed human review.

## A. Decompose feedback on the 126 previously detected failures

Keep the original prompts, selected tests, greedy settings and 126 cases from REPAIR.md, including the 16 dictionary attribute failures. Reuse the exact generic, input-only and full answers, never resample them. Generate the seven missing arms, one first answer per model and case. All ten prompts include the same generic warning.

1. generic
2. input_only (I)
3. expected (E, expected return alone)
4. observed (O, actual return or full exception text alone)
5. kind (exception class only, or the wrong-return category)
6. types (ordered top-level argument type names only)
7. input_expected (I+E)
8. input_observed (I+O)
9. concrete (I+E+O)
10. neutral (non-diagnostic reminder matched to the full suffix in Unicode characters, not tokens)

The shared eight arms form the full factorial over the three fields. Use exactly the same fields wherever present. No selected test ID or future requirements. No correct source. Primary paired contrast is full minus I+E on strict restoration. Also report full minus I+O, O minus kind, O minus types, full minus neutral and average factorial effects. Compare attribute errors, other exceptions and wrong returns. Disclose the task counts behind each subgroup. Matched syntax can differ in length and wording. Treat small strata and multiple contrasts as exploratory. The earlier dictionary explanation on 27 cases is a separate intervention.

## B. Sixty new tasks across five conventions

Add 20 string/sequence, 20 numerical/data and 20 event/grid tasks. Each domain has four tasks each for dictionary notation, indexing, endpoints, missing values and tie-breaking. Each has a verified initial solve, four cumulative edits, retained old tests and a fixed reference with an explicit convention. The first instruction in each task leaves its convention underspecified. No post-hoc rewrites after freeze. Evaluate six original checkpoints on every task. Fork one matched first edit with a single extra convention sentence. Keep the original four-turn chain unchanged. Score the alternative at turn one only. The intended convention is used in both test suites. An unclarified failure may represent a valid alternative interpretation. The task mix is constructed and its rate is not a population estimate.

The primary fresh comparison is the paired change in the fraction passing all first-edit tests, old and new. Report first-edit regression and new-test-only success separately, plus all four original turns under the earlier metrics. Repeat by family. Keep this second set separate from the original 40-task rates.

## C. Transfer to new detected failures

Before seeing repair responses, choose at most one eligible failure per fresh task using the original diverse@3 rule. Prefer earliest turn, break ties by lexicographic SHA-256 of 2027|task|model. Include every represented task once, report excluded tasks. Collect the ten arms from A plus a separate clarification-only warning based on the prewritten convention sentence. No outcome-driven replacement. Compare the same primary contrast, with clarification versus generic secondary. Do not pool C into A.

## Common checks and boundaries

One strict restoration recovers every lost earlier pass and retains every current pass. Also report full active-suite success, target recovery and new losses. Retain malformed generations and per-case line cap failures. Any entire-guest loss must be logged and checked before reporting. Bootstrap task identities with replacement 10,000 times at seed 2027, recomputing the paired rate difference. Report paired counts, denominators and percentile intervals. No significance guarantee, no model-size inference, no repeats across decoding seeds. Use the same pinned guest and generation settings as phase 1. Guest only for candidate execution.

Planned local collection bound: 882 + 1,800 + up to 660 new completions, plus startup tests. Sequential local GPU sessions, retain all first answers. Recheck at block boundaries. CPU replay, isolated score audit, no paid API, publication or alteration of original artifacts. Separate owned files p2_text.py, p2_numbers.py, p2_events.py. The lead owns phase 2 runner, scores and records. Gemini handles presentation after the results have been checked. Human review stays with the user.
