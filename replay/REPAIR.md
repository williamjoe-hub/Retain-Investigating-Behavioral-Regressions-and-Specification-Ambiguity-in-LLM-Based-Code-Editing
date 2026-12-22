# Secondary experiment • a concrete failing input

Designed after the 192-edit pilot and before generating repairs. This experiment does not alter any edit chain. It is conditional on a failure and cannot estimate success for unselected edits.

Eligibility: take every controlled-suite transition where the edited program defines a callable solve, evaluation finished, and at least one of the first three tests from the greedy diversity ranking lost previously working behavior. Exclude transitions touching a version with an execution cap. Keep both small and large losses. Use only the first lost test in that ranking.

Fork the exact same edited program and the requirements through that edit. Ask the same model for one additional answer in each condition, using the main decoding settings. A generic warning says that previously passing tests broke. A concrete warning adds one input, expected return value, and observed outcome. Its length and specificity differ, so any contrast measures this entire feedback package. No other results from the suite are shown. Both conditions know that a regression exists.

* Primary: restore every lost prior pass while retaining every pass from the edited version (including any new behavior). This need not solve failures already present in both versions.
* Secondary: fix the selected check, solve every active check, pass the selected check but miss the primary endpoint, lose a pass from the edited version.
* Compare arms within the same failure. Report wins, ties, losses, percentage-point differences with paired 95% task bootstrap intervals (10,000 draws, seed 2027). Retain invalid responses as failures. Exclude either-arm infrastructure loss as a pair and disclose it. This is an exploratory extension, not a randomized clinical or production trial.

A line-limit failure in a proposed repair is a failed check. The exclusion for capped versions applies only to the original edit pair. Full-guest failures in either arm remove the pair.
